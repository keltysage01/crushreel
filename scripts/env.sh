# shared setup for crushreel scripts
[ -x /opt/homebrew/bin/brew ] && eval "$(/opt/homebrew/bin/brew shellenv)"
export PATH="$HOME/Library/Python/3.15/bin:$PATH"
KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REEL="${REEL_HOME:-$HOME/reel-machine}"
HF_JS=$(ls $HOME/.claude/plugins/cache/hyperframes/hyperframes/*/hyperframes/scripts/plugin-cli.mjs 2>/dev/null | sort -V | tail -1)
hf() { if [ -n "$HF_JS" ]; then node "$HF_JS" "$@"; else npx --yes hyperframes "$@"; fi; }
MODEL="$REEL/models/ggml-small.en.bin"
