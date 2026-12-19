# crushreel

A reel maker for **@crushfishing** that runs in your own terminal. You drop in raw iPhone fishing clips, and your AI (Claude Code or Codex) turns them into a calm, story-first vertical reel in the CrushFishing style, in **3 versions or fewer**.

Everything runs on your Mac. Nothing gets uploaded unless you ask it to post.

---

## How to use it (once it's set up)

1. Put your raw clips in `~/reel-machine/clips/`.
2. Open your terminal and start your AI:
   - **Claude Code:** type `claude`, then `/crushreel`
   - **Codex:** type `codex`, then say *"use crushreel to make a reel from my new clips"*
3. Answer its one question (lines to keep, moments to drop, or a song you'll add in Instagram).
4. It shows you the story plan and **3 hook options** in one image. Pick one.
5. You get **version 1** as 3 files in `~/reel-machine/out/`:
   - `name-v1.mp4`: full quality
   - `name-v1-share.mp4`: smaller, for uploading
   - `name-v1-no-music.mp4`: for adding a trending song inside Instagram (your top reels all did this)
6. Tell it **everything** you'd change, all in one message. Version 2 fixes it all. Version 3 is final polish.

---

## Install (one time)

```bash
# 1. Homebrew: run this in the Terminal app (it asks for your Mac password)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile && eval "$(/opt/homebrew/bin/brew shellenv)"

# 2. The tools
brew install ffmpeg whisper-cpp node
python3 -m pip install --user --break-system-packages pillow

# 3. This kit
git clone https://github.com/keltysage01/crushreel ~/reel-machine/crushreel

# 4. Turn it into a command
ln -s ~/reel-machine/crushreel ~/.claude/skills/crushreel                          # Claude Code
mkdir -p ~/.codex/skills && ln -s ~/reel-machine/crushreel ~/.codex/skills/crushreel  # Codex

# 5. HyperFrames (the video renderer)
claude plugin marketplace add heygen-com/hyperframes && claude plugin install hyperframes@hyperframes

# 6. Check everything. It tells you the exact fix for anything missing (the Whisper model, the music track)
bash ~/reel-machine/crushreel/scripts/setup-check.sh
```

The music track isn't in this repo because its license doesn't allow sharing the file. Download **"The Long Road"** free from [mixkit.co](https://mixkit.co) and save it as `~/reel-machine/crushreel/music/the-long-road.mp3`.

---

## How it works (the pieces)

The AI does the taste: it reads the story and picks the moments and the hook. The **scripts do everything that has to be exact**, so the rules can't be forgotten.

| File | What it does |
|---|---|
| `SKILL.md` | The instructions the AI follows, step by step, including the **3-version rule**. |
| `rules.md` | Connor's taste: no captions, no cheesy hooks, no "follow for more", music only at the release, and what hooks get views on his page. **New notes get added here after every reel.** |
| `scripts/setup-check.sh` | Checks that every tool is installed and prints the fix for anything missing. |
| `scripts/prep.sh` | Converts iPhone clips (including HDR) into clean, high-quality copies, transcribes them with Whisper, and finds the real silences. |
| `scripts/lines.py` | Makes `captions/<clip>.lines.txt`: every spoken line with **safe cut points**, measured from the audio so no word gets cut in half. |
| `scripts/hooks.py` | Draws hook options on a real frame in the Instagram style, and refuses "POV", emoji and hype. |
| `scripts/build.py` | Turns an edit file (which clips, in/out times, hook, music) into a HyperFrames video project. **It checks the rules first:** words not cut, hook style, music not at the start, length, and the version count. If a cut isn't quiet, it suggests the nearest quiet point. |
| `scripts/render.sh` | Color grades, renders at top quality, evens the sound to Instagram's -14 LUFS, and writes the 3 files. |
| `scripts/verify.py` | Re-listens to the finished reel: the words at every cut, the music level (no dips), and a frame sheet to look at. |
| `template/` | The look: the hook box (Sofia Sans Condensed, a free lookalike of Instagram's font) and the fade to black. |

### The flow
```
clips/ ──prep.sh──▶ work/ (clean copies) + captions/ (lines with safe cuts)
                         │
              AI reads the story, writes 3 hooks (hooks.py) ──▶ you pick
                         │
              AI writes reels/<name>.edit.json
                         │
            build.py (rule checks) ──▶ reels/<name>-v1/ (HyperFrames project)
                         │
            render.sh ──▶ out/<name>-v1.mp4, -share.mp4, -no-music.mp4
                         │
            verify.py ──▶ AI checks words, music and frames before you see it
```

### An edit file looks like this
```json
{ "name": "steelhead",
  "hook": "700 miles from the ocean",
  "clips": [
    {"src": "IMG_0971", "in": 0.0,  "out": 25.0, "audio": true,  "grade": "river"},
    {"src": "IMG_0970", "in": 1.5,  "out": 7.0,  "audio": false, "grade": "underwater"}
  ],
  "music": {"file": "music/the-long-road.mp3", "from_clip": 1, "volume": 0.55}
}
```

---

## Built with
- [HyperFrames](https://github.com/heygen-com/hyperframes) (HeyGen): renders HTML into video
- [whisper.cpp](https://github.com/ggerganov/whisper.cpp): speech to text on your Mac
- [FFmpeg](https://ffmpeg.org): video conversion, loudness and checks
- [Sofia Sans Condensed](https://fonts.google.com/specimen/Sofia+Sans+Condensed) (SIL Open Font License)
