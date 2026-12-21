#!/bin/bash
# Checks everything crushreel needs. Prints OK/MISSING lines and how to fix.
source "$(dirname "$0")/env.sh"
miss=0
chk(){ if eval "$2" >/dev/null 2>&1; then echo "OK      $1"; else echo "MISSING $1  ->  $3"; miss=1; fi; }
chk "Homebrew" "command -v brew" "run the Homebrew install in the Terminal app (it needs the Mac password)"
chk "ffmpeg"   "command -v ffmpeg" "brew install ffmpeg"
chk "whisper"  "command -v whisper-cli" "brew install whisper-cpp"
chk "node"     "command -v node" "brew install node"
chk "python Pillow" "python3 -c 'import PIL'" "python3 -m pip install --user --break-system-packages pillow"
chk "whisper model" "[ -f '$MODEL' ]" "mkdir -p $REEL/models && curl -L -o $MODEL https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.en.bin"
chk "hyperframes" "command -v hyperframes || [ -n '$HF_JS' ]" "npm install -g hyperframes"
chk "Wispr Flow (talk instead of type)" "[ -d '/Applications/Wispr Flow.app' ]" "brew install --cask wispr-flow, then open it once and sign in"
[ -f "$KIT/music/the-long-road.mp3" ] && echo "OK      music track" || echo "OPTIONAL music track  ->  download \"The Long Road\" free from mixkit.co (search: the long road) and save it as $KIT/music/the-long-road.mp3 (reels are made without music until then)"
mkdir -p "$REEL"/{clips,proxies,work,captions,reels,out,hooks}
echo "folders ready in $REEL (put raw clips in $REEL/clips)"
exit $miss
