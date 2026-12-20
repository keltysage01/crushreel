#!/bin/bash
# Open CrushReel Studio: a live view of the robots editing. Usage: studio.sh [--new]  (--new clears the old feed)
source "$(dirname "$0")/env.sh"
mkdir -p "$REEL/.studio"
[ "$1" = --new ] && python3 -I "$KIT/scripts/sessions.py" archive >/dev/null 2>&1   # keep every reel openable later
[ "$1" = --new ] && : > "$REEL/.studio/events.jsonl"
# this folder's own studio (Connor's is 4747; Barley's and others get their own port, never Connor's)
URL=$(REEL_HOME="$REEL" python3 -I -c "import sys;sys.path.insert(0,sys.argv[1]);import store;print(store.ensure_studio()['url'])" "$KIT/pipeline")
PORT=$(echo "$URL" | sed -E 's#.*:([0-9]+)/.*#\1#')
[ "$1" = --new ] && ev story status "New session" '{"session":true}'
open "http://127.0.0.1:$PORT" 2>/dev/null || echo "Open http://127.0.0.1:$PORT"
