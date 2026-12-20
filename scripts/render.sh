#!/bin/bash
# Grade, check, render, even out loudness, make the 3 delivery files, then verify.
# Usage: render.sh <project folder from build.py>
source "$(dirname "$0")/env.sh"
P="$(cd "$1" && pwd)"; NAME=$(basename "$P"); cd "$P" || exit 1
G_RIVER='{"adjust":{"contrast":0.10,"blacks":-0.06,"highlights":-0.08,"shadows":0.04,"temperature":0.03,"vibrance":0.12},"details":{"vignette":0.10}}'
G_UNDER='{"adjust":{"contrast":0.14,"blacks":-0.08,"temperature":0.02,"tint":0.03,"vibrance":0.06,"saturation":-0.06},"details":{"vignette":0.10}}'
python3 -I -c "import json;[print(f'c{i}',c.get('grade','river')) for i,c in enumerate(json.load(open('edit.json'))['clips'])]" | while read id g; do
  [ "$g" = none ] && continue; G="$G_RIVER"; [ "$g" = underwater ] && G="$G_UNDER"
  ev render status "Color grading clip ${id#c} ($g look)" "{\"cut\":${id#c},\"grade\":\"$g\"}"
  hf media-treatment --selector "#$id" --grading "$G" --apply --json >/dev/null 2>&1 || echo "WARN grade failed on $id"
done
ev render status "Checking the project for errors"
hf check --json 2>/dev/null | python3 -I -c "import json,sys;d=json.load(sys.stdin);print('check ok' if d['ok'] else 'CHECK FAILED');sys.exit(0 if d['ok'] else 1)" || { ev render error "Project check failed: fixing needed"; hf check; exit 1; }
# no-music twin (only when there is music: without it the main render already is the no-music copy)
HASMUSIC=0; grep -q 'id="music"' "$P/index.html" && HASMUSIC=1
rm -rf "$P-nomusic"
[ $HASMUSIC = 1 ] && { cp -R "$P" "$P-nomusic"; rm -rf "$P-nomusic/.hyperframes"; }
[ $HASMUSIC = 1 ] && python3 -I -c "import re,sys;p=sys.argv[1]+'/index.html';s=open(p).read();open(p,'w').write(re.sub(r'<audio[^>]*id=\"music\"[^>]*></audio>','',s))" "$P-nomusic"
mkdir -p "$REEL/out"; OUT="$REEL/out/$NAME"
finish(){ # $1 raw  $2 final  $3 crf-or-copy
  if [ -z "$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$1")" ]; then
    if [ "$3" = copy ]; then cp "$1" "$2"; else ffmpeg -v error -y -i "$1" -c:v libx264 -preset slow -crf 17 -maxrate 16M -bufsize 32M -pix_fmt yuv420p -movflags +faststart "$2"; fi; return; fi
  J=$(ffmpeg -hide_banner -i "$1" -af "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json" -f null - 2>&1 | sed -n '/{/,/}/p')
  AF=$(echo "$J" | python3 -I -c "import json,sys;d=json.load(sys.stdin);print(f\"highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true\")")
  if [ "$3" = copy ]; then V="-c:v copy"; else V="-c:v libx264 -preset slow -crf 17 -maxrate 16M -bufsize 32M -pix_fmt yuv420p"; fi
  ffmpeg -v error -y -i "$1" $V -af "$AF" -ar 48000 -c:a aac -b:a 256k -movflags +faststart "$2"
}
progress(){ # read render output, send % to the studio
  local last=-5 pct
  tr '\r' '\n' | while IFS= read -r ln; do
    case "$ln" in *"rendered in"*|*rror*) echo "$ln";; esac
    pct=$(echo "$ln" | grep -oE '[0-9]{1,3}(\.[0-9]+)?%' | tail -1 | cut -d. -f1 | tr -d %)
    if [ -z "$pct" ]; then f=$(echo "$ln" | grep -oE '[0-9]+ ?/ ?[0-9]+' | tail -1 | tr -d ' '); [ -n "$f" ] && [ "${f#*/}" -gt 0 ] && pct=$(( ${f%/*} * 100 / ${f#*/} )); fi
    if [ -n "$pct" ] && [ "$pct" -le 100 ] && [ $((pct - last)) -ge 3 ]; then last=$pct; ev render progress "$1 $pct%" "{\"pct\":$pct,\"pass\":\"$2\"}"; fi
  done
}
echo "rendering $NAME ..."; ev render status "Rendering the reel frame by frame" '{"pass":"main"}'
hf render --quality delivery -o "$OUT-raw.mp4" 2>&1 | progress "Rendering" main
if [ $HASMUSIC = 1 ]; then
  ev render status "Rendering the no-music copy (for a trending song)" '{"pass":"nomusic"}'
  (cd "$P-nomusic" && hf render --quality delivery -o "$OUT-nm-raw.mp4" 2>&1 | progress "No-music copy" nomusic)
fi
ev render status "Evening out the loudness for phones (-14 LUFS)"
finish "$OUT-raw.mp4" "$OUT.mp4" copy
ev render status "Making the smaller share copy"
finish "$OUT.mp4" "$OUT-share.mp4" crf
if [ $HASMUSIC = 1 ]; then finish "$OUT-nm-raw.mp4" "$OUT-no-music.mp4" crf; else cp "$OUT-share.mp4" "$OUT-no-music.mp4"; fi
ev render output "3 files ready" "{\"video\":\"out/$NAME.mp4\",\"share\":\"out/$NAME-share.mp4\",\"nomusic\":\"out/$NAME-no-music.mp4\"}"
rm -f "$OUT-raw.mp4" "$OUT-nm-raw.mp4"
python3 -I "$KIT/scripts/verify.py" "$P" "$OUT.mp4"
ls -lh "$OUT.mp4" "$OUT-share.mp4" "$OUT-no-music.mp4" | awk '{print $5, $9}'
OWNER=$(python3 -I -c "import json,sys;print(json.load(open(sys.argv[1]))['page'].get('owner') or 'Connor')" "$REEL/pipeline/brand.json" 2>/dev/null || echo Connor)
ev qa ok "Checks passed. Version ready for $OWNER." "{\"done\":true,\"video\":\"out/$NAME.mp4\"}"
