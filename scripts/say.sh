#!/bin/bash
# The editing AI narrates its decisions to CrushReel Studio (and, in voice mode, says them out loud).
# Usage: say.sh "message"                    just talk
#        say.sh "message" <clip> <seconds>   and show that moment of the raw clip
#        say.sh "message" --reel <seconds>   and jump the finished reel + timeline there
source "$(dirname "$0")/env.sh"
if [ "$2" = --reel ]; then ev story say "$1" "{\"reel_at\":${3:-0}}"
elif [ -n "$2" ]; then ev story say "$1" "{\"clip\":\"$2\",\"at\":${3:-0}}"
else ev story say "$1"; fi
