#!/bin/bash
# Saves the Gemini key from your clipboard into Ghost Editor's settings. The key never appears on screen.
# Copy the key first, then TYPE this command (pasting it would replace the key on your clipboard).
K=$(pbpaste | tr -d '[:space:]'); F=~/.claude/skills/ghost-editor/.env
case "$K" in AIza*|AQ.*) ;; *) echo "That doesn't look like a Gemini key. Copy the key again, then type this command again."; exit 1;; esac
touch "$F"; chmod 600 "$F"; grep -v '^GEMINI_API_KEY=' "$F" > "$F.tmp"; mv "$F.tmp" "$F"; chmod 600 "$F"
echo "GEMINI_API_KEY=$K" >> "$F"; printf '' | pbcopy; echo "Saved ✅ (clipboard cleared)"
