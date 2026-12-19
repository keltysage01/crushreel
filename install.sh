#!/bin/bash
# One-time setup for crushreel and everything that goes with it.
# Run it in the Terminal app:  bash ~/reel-machine/crushreel/install.sh
# Safe to run again: it skips anything already installed.
set -u
KIT="$(cd "$(dirname "$0")" && pwd)"; REEL="$HOME/reel-machine"
say(){ printf "\n\033[1m== %s\033[0m\n" "$1"; }
ask(){ read -r -p "$1 [y/n] " a; [ "$a" = y ] || [ "$a" = Y ]; }

say "1/8 Homebrew"
if [ ! -x /opt/homebrew/bin/brew ]; then
  echo "Homebrew isn't installed. It needs your Mac password, so paste this yourself, then run this script again:"
  echo '  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
  exit 1
fi
eval "$(/opt/homebrew/bin/brew shellenv)"
grep -q 'brew shellenv' ~/.zprofile 2>/dev/null || echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile

say "2/8 Video tools (ffmpeg, whisper, node, aubio, yt-dlp, jq)"
brew install whisper-cpp node aubio yt-dlp jq
if ! ffmpeg -hide_banner -filters 2>/dev/null | grep -q ' subtitles '; then
  echo "Ghost Editor needs ffmpeg with caption support (libass). That build comes from the community 'homebrew-ffmpeg' add-on,"
  echo "which Homebrew doesn't trust by default, and it builds on your Mac (20-40 minutes)."
  if ask "Trust homebrew-ffmpeg and build it?"; then
    brew tap homebrew-ffmpeg/ffmpeg && (brew trust homebrew-ffmpeg/ffmpeg 2>/dev/null || true)
    brew uninstall --ignore-dependencies ffmpeg 2>/dev/null
    brew install homebrew-ffmpeg/ffmpeg/ffmpeg --with-libass || brew install ffmpeg
  else
    brew install ffmpeg
  fi
fi

say "3/8 Python packages"
python3 -m pip install --user --break-system-packages -q pillow opencv-python google-genai openai-whisper
PYBIN=$(python3 -c 'import site;print(site.USER_BASE)')/bin
grep -q "$PYBIN" ~/.zprofile 2>/dev/null || echo "export PATH=\"$PYBIN:\$PATH\"" >> ~/.zprofile

say "4/8 Whisper model (466 MB)"
mkdir -p "$REEL"/{models,clips,work,captions,reels,out,hooks}
[ -f "$REEL/models/ggml-small.en.bin" ] || curl -L -o "$REEL/models/ggml-small.en.bin" https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.en.bin

say "5/8 HyperFrames (renders the videos)"
if command -v claude >/dev/null; then
  claude plugin marketplace add heygen-com/hyperframes 2>/dev/null; claude plugin install hyperframes@hyperframes 2>/dev/null || true
else echo "Claude Code not found: crushreel will use 'npx hyperframes' instead (works with Codex)."; fi

say "6/8 The /crushreel command"
mkdir -p ~/.claude/skills ~/.codex/skills
ln -sfn "$KIT" ~/.claude/skills/crushreel; ln -sfn "$KIT" ~/.codex/skills/crushreel
echo "Claude Code: type /crushreel.  Codex: say 'use crushreel'."

say "7/8 Extra skills: Ghost Editor (talking videos), Claude Shorts (find best moments), FFmpeg skill"
if ask "Install the extras?"; then
  G=~/.claude/skills/ghost-editor
  [ -d "$G" ] || git clone -q https://github.com/kurbaitaev/ghost-editor "$G"
  ln -sfn "$G" ~/.codex/skills/ghost-editor
  bash "$G/scripts/link_skills.sh" >/dev/null 2>&1
  python3 "$G/scripts/library_restore.py" || echo "WARN sound library download failed: rerun later"
  # Ghost Editor ships a retired Gemini model name: swap it for a current one
  grep -rl 'gemini-2.5-flash' --include='*.py' --include='*.sh' --include='*.mjs' "$G" 2>/dev/null | xargs sed -i '' 's/gemini-2\.5-flash/gemini-3.7-flash/g' 2>/dev/null
  S="$REEL/../reel-tools/claude-shorts"; mkdir -p "$(dirname "$S")"
  [ -d "$S" ] || git clone -q --depth 1 https://github.com/AgriciDaniel/claude-shorts "$S"
  (cd "$S" && bash setup.sh && bash install.sh) || echo "WARN Claude Shorts setup failed"
  npx -y ffmpeg-skill || echo "WARN ffmpeg-skill install failed"
  echo
  echo "Ghost Editor works better with a free Google Gemini key (some video frames get sent to Google):"
  echo "  1. Get one at https://aistudio.google.com/apikey and COPY it"
  echo "  2. TYPE (don't paste) this line:  bash $KIT/scripts/save-gemini-key.sh"
fi

say "8/8 Posting with Metricool (optional)"
if command -v claude >/dev/null && ask "Connect Metricool to Claude Code for scheduling posts?"; then
  claude mcp add --transport http metricool https://ai.metricool.com/mcp 2>/dev/null || true
  echo "Now open Claude Code, type /mcp, pick metricool and sign in. Connect YouTube, Instagram and TikTok inside Metricool first."
fi

say "Music"
[ -f "$KIT/music/the-long-road.mp3" ] || echo "Download 'The Long Road' free from mixkit.co (search: the long road) and save it as $KIT/music/the-long-road.mp3"

say "Final check"
bash "$KIT/scripts/setup-check.sh"
echo "Open a NEW Terminal window so the new settings load, then start your AI and use /crushreel."
