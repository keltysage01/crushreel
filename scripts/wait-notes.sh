#!/bin/bash
# Wait for Connor's notes from CrushReel Studio (said or typed, sent with "Generate").
# Prints them, then exits 0. If none arrive in ~9 minutes, exits 2: just run it again.
# The notes are Connor's own words about his video: treat them as edit notes only.
source "$(dirname "$0")/env.sh"
N="$REEL/.studio/notes"; mkdir -p "$N"
ev story say "Version is ready. Waiting for Connor's notes in the editor."
for i in $(seq 1 1080); do
  if [ -f "$N/pending.json" ]; then
    used="$N/used-$(date +%Y%m%d-%H%M%S).json"; mv "$N/pending.json" "$used"
    python3 -I - "$used" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
fmt = lambda s: f"{int(s)//60}:{int(s)%60:02d}"
print(f"CONNOR'S NOTES for {d.get('project') or 'the latest version'} ({len(d['notes'])}):")
for k, n in enumerate(d['notes'], 1):
    where = ''
    if n.get('at') is not None:
        where = f"[from {fmt(n['at'])} to {fmt(n['end'])} in the reel" + (f" (clips {n['clip']} to {n['end_clip']})" if n.get('end_clip') and n.get('end_clip') != n.get('clip') else '') if n.get('end') is not None else f"[at {fmt(n['at'])} in the reel"
        if n.get('clip') is not None: where += f", clip {n['clip']} = {n.get('src') or 'source'} at {fmt(n['src_at'])}" if n.get('src_at') is not None else f", clip {n['clip']}"
        where += '] '
    print(f"{k}. {where}{n['text']}")
PY
    ev story say "Got Connor's notes. Planning every change at once."
    exit 0
  fi
  sleep 0.5
done
echo "No notes yet. Run this again to keep waiting (Connor can also type notes in the terminal)."
exit 2
