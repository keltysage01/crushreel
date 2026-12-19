#!/bin/bash
# Grade, check, render, even out loudness, make the 3 delivery files, then verify.
# Usage: render.sh <project folder from build.py>
source "$(dirname "$0")/env.sh"
P="$(cd "$1" && pwd)"; NAME=$(basename "$P"); cd "$P" || exit 1
G_RIVER='{"adjust":{"contrast":0.10,"blacks":-0.06,"highlights":-0.08,"shadows":0.04,"temperature":0.03,"vibrance":0.12},"details":{"vignette":0.10}}'
G_UNDER='{"adjust":{"contrast":0.14,"blacks":-0.08,"temperature":0.02,"tint":0.03,"vibrance":0.06,"saturation":-0.06},"details":{"vignette":0.10}}'
python3 -I -c "import json;[print(f'c{i}',c.get('grade','river')) for i,c in enumerate(json.load(open('edit.json'))['clips'])]" | while read id g; do
  [ "$g" = none ] && continue; G="$G_RIVER"; [ "$g" = underwater ] && G="$G_UNDER"
  hf media-treatment --selector "#$id" --grading "$G" --apply --json >/dev/null 2>&1 || echo "WARN grade failed on $id"
done
hf check --json 2>/dev/null | python3 -I -c "import json,sys;d=json.load(sys.stdin);print('check ok' if d['ok'] else 'CHECK FAILED');sys.exit(0 if d['ok'] else 1)" || { hf check; exit 1; }
# no-music twin
rm -rf "$P-nomusic"; cp -R "$P" "$P-nomusic"; rm -rf "$P-nomusic/.hyperframes"
python3 -I -c "import re,sys;p=sys.argv[1]+'/index.html';s=open(p).read();open(p,'w').write(re.sub(r'<audio[^>]*id=\"music\"[^>]*></audio>','',s))" "$P-nomusic"
mkdir -p "$REEL/out"; OUT="$REEL/out/$NAME"
finish(){ # $1 raw  $2 final  $3 crf-or-copy
  if [ -z "$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$1")" ]; then
    if [ "$3" = copy ]; then cp "$1" "$2"; else ffmpeg -v error -y -i "$1" -c:v libx264 -preset slow -crf 17 -maxrate 16M -bufsize 32M -pix_fmt yuv420p -movflags +faststart "$2"; fi; return; fi
  J=$(ffmpeg -hide_banner -i "$1" -af "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json" -f null - 2>&1 | sed -n '/{/,/}/p')
  AF=$(echo "$J" | python3 -I -c "import json,sys;d=json.load(sys.stdin);print(f\"highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true\")")
  if [ "$3" = copy ]; then V="-c:v copy"; else V="-c:v libx264 -preset slow -crf 17 -maxrate 16M -bufsize 32M -pix_fmt yuv420p"; fi
  ffmpeg -v error -y -i "$1" $V -af "$AF" -ar 48000 -c:a aac -b:a 256k -movflags +faststart "$2"
}
echo "rendering $NAME ..."; hf render --quality delivery -o "$OUT-raw.mp4" 2>&1 | grep -E "rendered in|rror"
(cd "$P-nomusic" && hf render --quality delivery -o "$OUT-nm-raw.mp4" 2>&1 | grep -E "rendered in|rror")
finish "$OUT-raw.mp4" "$OUT.mp4" copy
finish "$OUT.mp4" "$OUT-share.mp4" crf
finish "$OUT-nm-raw.mp4" "$OUT-no-music.mp4" crf
rm -f "$OUT-raw.mp4" "$OUT-nm-raw.mp4"
python3 -I "$KIT/scripts/verify.py" "$P" "$OUT.mp4"
ls -lh "$OUT.mp4" "$OUT-share.mp4" "$OUT-no-music.mp4" | awk '{print $5, $9}'
