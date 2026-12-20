#!/bin/bash
# Open CrushReel Studio: a live view of the robots editing. Usage: studio.sh [--new]  (--new clears the old feed)
source "$(dirname "$0")/env.sh"
mkdir -p "$REEL/.studio"
[ "$1" = --new ] && python3 -I "$KIT/scripts/sessions.py" archive >/dev/null 2>&1   # keep every reel openable later
[ "$1" = --new ] && : > "$REEL/.studio/events.jsonl"
PORT=4747
if ! curl -s -o /dev/null "http://127.0.0.1:$PORT/api/ping"; then
  nohup python3 -I "$KIT/studio/server.py" $PORT >"$REEL/.studio/server.log" 2>&1 &
  for i in 1 2 3 4 5 6 7 8 9 10; do curl -s -o /dev/null "http://127.0.0.1:$PORT/api/ping" && break; sleep 0.3; done
fi
[ "$1" = --new ] && ev story status "New session" '{"session":true}'
open "http://127.0.0.1:$PORT" 2>/dev/null || echo "Open http://127.0.0.1:$PORT"
