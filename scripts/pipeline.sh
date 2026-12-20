#!/bin/bash
# Trial Reels pipeline. Usage: pipeline.sh open   (starts the page at http://127.0.0.1:4748 and opens it)
#                              pipeline.sh <command> ...   (status, edits, due, posted, stats, winners: see pipeline/pipeline.py)
source "$(dirname "$0")/env.sh"
PORT=4748
if [ "$1" = open ]; then
  if ! curl -s -o /dev/null "http://127.0.0.1:$PORT/api/ping"; then
    mkdir -p "$REEL/pipeline"
    nohup python3 -I "$KIT/pipeline/server.py" $PORT >"$REEL/pipeline/server.log" 2>&1 &
    for i in 1 2 3 4 5 6 7 8 9 10; do curl -s -o /dev/null "http://127.0.0.1:$PORT/api/ping" && break; sleep 0.3; done
  fi
  open "http://127.0.0.1:$PORT" 2>/dev/null || echo "Open http://127.0.0.1:$PORT"
else
  python3 -I "$KIT/pipeline/pipeline.py" "$@"
fi
