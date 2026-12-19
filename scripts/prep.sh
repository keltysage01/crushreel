#!/bin/bash
# Step 1: clean copies of every clip + word-timed transcript + "lines" table with safe cut points.
# Usage: prep.sh            (does every new clip in ~/reel-machine/clips)
source "$(dirname "$0")/env.sh"
cd "$REEL"; mkdir -p work captions
for f in clips/*; do
  [ -f "$f" ] || continue
  name=$(basename "${f%.*}")
  if [ ! -f "work/$name.mp4" ]; then
    trc=$(ffprobe -v error -select_streams v:0 -show_entries stream=color_transfer -of csv=p=0 "$f")
    vf="scale='if(gt(max(iw,ih),2160),if(gt(iw,ih),2160,-2),iw)':'if(gt(max(iw,ih),2160),if(gt(iw,ih),-2,2160),ih)':out_range=tv,fps=30,format=yuv420p"
    case "$trc" in arib-std-b67|smpte2084) vf="colorspace=all=bt709:iall=bt2020:fast=1:format=yuv420p,$vf";; esac
    echo "converting $name ($trc)"
    ffmpeg -v error -y -i "$f" -vf "$vf" -c:v libx264 -preset slow -crf 12 \
      -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
      -c:a aac -b:a 256k -ar 48000 -movflags +faststart "work/$name.mp4" || { echo "FAILED converting $name"; continue; }
  fi
  if [ ! -f "captions/$name.lines.txt" ]; then
    ffmpeg -v error -y -i "work/$name.mp4" -ar 16000 -ac 1 -c:a pcm_s16le "captions/$name.wav"
    whisper-cli -m "$MODEL" -f "captions/$name.wav" -oj -of "captions/$name" -ml 1 -sow >/dev/null 2>&1
    ffmpeg -hide_banner -i "work/$name.mp4" -af "highpass=f=120,silencedetect=noise=-32dB:d=0.12" -f null - 2>&1 \
      | grep -oE "silence_(start|end): [0-9.]+" > "captions/$name.silence"
    python3 -I "$KIT/scripts/lines.py" "captions/$name.json" "captions/$name.silence" "work/$name.mp4" > "captions/$name.lines.txt"
    rm -f "captions/$name.wav"
  fi
  echo "== $name: $(ffprobe -v error -show_entries format=duration -of csv=p=0 work/$name.mp4 | cut -d. -f1)s  -> captions/$name.lines.txt"
done
