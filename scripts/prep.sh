#!/bin/bash
# Step 1: clean copies of every clip + word-timed transcript + "lines" table with safe cut points.
# Usage: prep.sh            (does every new clip in ~/reel-machine/clips)
source "$(dirname "$0")/env.sh"
cd "$REEL"; mkdir -p work/thumbs captions
n=$(ls clips | grep -v '^\.' | wc -l | tr -d ' ')
ev prep say "Found $n clips in the clips folder. Getting them ready."
for f in clips/*; do
  [ -f "$f" ] || continue
  name=$(basename "${f%.*}")
  if [ ! -f "work/$name.mp4" ]; then
    trc=$(ffprobe -v error -select_streams v:0 -show_entries stream=color_transfer -of csv=p=0 "$f")
    vf="scale='if(gt(max(iw,ih),2160),if(gt(iw,ih),2160,-2),iw)':'if(gt(max(iw,ih),2160),if(gt(iw,ih),-2,2160),ih)':out_range=tv,fps=30,format=yuv420p"
    hdr=""; case "$trc" in arib-std-b67|smpte2084) vf="colorspace=all=bt709:iall=bt2020:fast=1:format=yuv420p,$vf"; hdr=" (iPhone HDR, fixing the colors)";; esac
    echo "converting $name ($trc)"
    ev prep status "Converting $name$hdr" "{\"clip\":\"$name\",\"state\":\"converting\"}"
    ffmpeg -v error -y -i "$f" -vf "$vf" -c:v libx264 -preset slow -crf 12 \
      -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
      -c:a aac -b:a 256k -ar 48000 -movflags +faststart "work/$name.mp4" || { echo "FAILED converting $name"; ev prep error "Could not convert $name"; continue; }
  fi
  dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "work/$name.mp4")
  [ -f "work/thumbs/$name.jpg" ] || ffmpeg -v error -y -i "work/$name.mp4" -vf "fps=1,scale=72:128:force_original_aspect_ratio=increase,crop=72:128,tile=$(python3 -c "import math;print(math.ceil($dur))")x1" -frames:v 1 -q:v 5 "work/thumbs/$name.jpg"
  ev prep clip "$name is ready ($(printf %.0f $dur)s)" "{\"clip\":\"$name\",\"dur\":$dur,\"thumb\":\"work/thumbs/$name.jpg\",\"video\":\"work/$name.mp4\",\"state\":\"ready\"}"
  if [ ! -f "captions/$name.lines.txt" ]; then
    ev prep status "Listening to $name: writing down every word" "{\"clip\":\"$name\",\"state\":\"listening\"}"
    ffmpeg -v error -y -i "work/$name.mp4" -ar 16000 -ac 1 -c:a pcm_s16le "captions/$name.wav"
    whisper-cli -m "$MODEL" -f "captions/$name.wav" -oj -of "captions/$name" -ml 1 -sow >/dev/null 2>&1
    ev prep status "Finding the quiet gaps in $name, so no word gets cut" "{\"clip\":\"$name\",\"state\":\"listening\"}"
    ffmpeg -hide_banner -i "work/$name.mp4" -af "highpass=f=120,silencedetect=noise=-32dB:d=0.12" -f null - 2>&1 \
      | grep -oE "silence_(start|end): [0-9.]+" > "captions/$name.silence"
    python3 -I "$KIT/scripts/lines.py" "captions/$name.json" "captions/$name.silence" "work/$name.mp4" > "captions/$name.lines.txt"
    rm -f "captions/$name.wav"
  fi
  nl=$(grep -c '^L' "captions/$name.lines.txt")
  ev prep lines "$name: $nl spoken lines, each with safe cut points" "{\"clip\":\"$name\",\"count\":$nl,\"state\":\"done\"}"
  echo "== $name: $(printf %.0f $dur)s  -> captions/$name.lines.txt"
done
ev prep ok "All clips ready. Handing over to the story robot."
