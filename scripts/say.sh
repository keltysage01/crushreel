#!/bin/bash
# The editing AI narrates its decisions to CrushReel Studio.
# Usage: say.sh "what you're doing or deciding"  [clip seconds]   (clip+seconds makes the player jump there)
source "$(dirname "$0")/env.sh"
if [ -n "$2" ]; then ev story say "$1" "{\"clip\":\"$2\",\"at\":${3:-0}}"; else ev story say "$1"; fi
