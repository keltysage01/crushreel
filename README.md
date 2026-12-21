# crushreel

A video maker for **@crushfishing**: Instagram moments, story reels and YouTube films, that runs in your own terminal. You drop in raw iPhone fishing clips, and your AI (Claude Code or Codex) turns them into a calm, story-first vertical reel in the CrushFishing style, in **3 versions or fewer**.

Everything runs on your Mac. Nothing gets uploaded unless you ask it to post.

---

## How to use it (once it's set up)

1. Put your raw clips in `~/reel-machine/clips/`.
2. Open the Terminal and start your AI **inside the workshop folder**:
   - **Claude Code:** `cd ~/reel-machine && claude`, then type `/crushreel`
   - **Codex:** `cd ~/reel-machine && codex`, then say *"make a reel from my new clips"*. If Codex asks permission to run the video tools, say yes.
3. Answer its one question: a **moment** (8-25 s), a **story** (about a minute) or a **YouTube** film, plus any lines to keep or drop.
4. It shows you the story plan and **3 hook options** in one image. Pick one.
5. You get **version 1** as 3 files in `~/reel-machine/out/`:
   - `name-v1.mp4`: full quality
   - `name-v1-share.mp4`: smaller, for uploading
   - `name-v1-no-music.mp4`: for adding a trending song inside Instagram (your top reels all did this)
6. Tell it **everything** you'd change, all in one message. Version 2 fixes it all. Version 3 is final polish.

---

## CrushReel Studio (watch the robots edit)

When you run `/crushreel`, a page opens in your browser at `http://127.0.0.1:4747`. It shows the work live, with 8 robots (Prep, Caption, Story, Hook, Rules, Music, Render and QA) that light up and work at the same time, pass glowing handoffs to each other and cheer when their job is done: clips landing in the media bin, the transcript lines turning green (kept) or crossed out (cut), the timeline building itself with a check at every cut, render progress, and the finished reel in the viewer. **Watch it again** (under More) plays the whole edit again. The editor starts simple: the video, the timeline and three steps. **More** shows the robots, the clips and everything else. It only runs on your Mac.

**Giving notes by voice:** 1. **Pick the Part**: drag across the timeline over the part you mean. 2. **Say the Change**: hold **Hold to talk** and say it ("start the music a second later"). Add as many as you like. 3. Press **Generate**. The AI waiting in your terminal gets them all at once and builds the next version while you watch. No API keys: the notes go to a file on your Mac. The mic uses Chrome's speech to text, which goes through Google. For fully private, press Fn twice for Mac dictation in the same box.

**Hands-free voice mode:** click **🎙 Voice mode** once (Chrome). Then just talk: "go to 38 seconds", "show clip 4", "play", "stop", "back to the start", "undo", "read my notes". Anything else becomes a note at the spot on screen. Say "that's it, make the next version" to send. The robots answer out loud with the Mac's voice.

**Changing the studio:** ask your AI in plain words ("in the studio, make the robot feed wider"), or open `studio/index.html`: colors, robot names, labels and panel sizes are in the `SETTINGS` block at the top. Save and refresh.

Files: `studio/index.html` (the page), `studio/server.py` (the local server), `scripts/ev.py` (each script writes its steps to `~/reel-machine/.studio/events.jsonl`), `scripts/say.sh` (the AI narrates its choices), `scripts/studio.sh` (opens it).

## CrushFishing Insights (your numbers, laid out like Instagram)

Your reels in an Instagram-style grid with views, likes and comments, plus views by month and your best reel to turn into a trial reel next. Open it from the **Insights** button on the Trial Reels page, or go to http://127.0.0.1:4748/stats.

Say this in Claude Code to fill it or refresh it: `update my CrushFishing stats`. Tap any reel and press **Re-edit & add to trial rotation**: Claude finds the original clip, gives it a fresh hook, and puts it in Review. Insights and Trial Reels stay in sync: each reel shows where its new version is (being made, ready to watch, being edited, scheduled, posted), and its button opens that exact video or the editor. Trial Reels shows the original's cover and views next to the new one. Nothing posts without your yes.

## Install (one time, about 30 minutes)

**1. Homebrew.** Paste this in the **Terminal app** (it asks for your Mac password, and nothing shows as you type):
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

**2. Get crushreel.** No GitHub account needed. Pick one:
- **Download:** on [the crushreel page](https://github.com/keltysage01/crushreel), click the green **Code** button → **Download ZIP**, then double-click the ZIP in Downloads to unzip it. (A folder someone AirDrops or emails you works the same way.)
- **Or with git:** `git clone https://github.com/keltysage01/crushreel ~/reel-machine/crushreel`

**3. Run the installer.** In the Terminal, type `bash ` (with a space), drag `install.sh` from the crushreel folder into the Terminal window, and press Enter. It moves itself into `~/reel-machine/crushreel`, so you can delete the download afterwards.

It installs and connects, in order:
| # | What | Why |
|---|---|---|
| 1 | Homebrew check | the Mac's tool installer |
| 2 | ffmpeg, whisper-cpp, node, aubio, yt-dlp, jq | video, speech-to-text, beat finding, downloading reference reels |
| 3 | Python packages (Pillow, OpenCV, Gemini, Whisper) | hook images and Ghost Editor |
| 4 | The Whisper model (466 MB) | transcribes the clips on your Mac |
| 5 | HyperFrames | renders the videos (a normal command, so Codex and Claude Code both use it) |
| 6 | The `/crushreel` command | for Claude Code and Codex, plus a note in `~/reel-machine` that points either AI to it |
| 7 | *Optional:* Ghost Editor, Claude Shorts, FFmpeg skill | talking videos, finding the best moments, extra video tools |
| 8 | *Optional:* Metricool | schedule posts to YouTube, Instagram and TikTok |

**It asks before** two things: building the caption-ready ffmpeg (it trusts a community Homebrew add-on and takes 20-40 minutes), and installing the extras.

**4. Things only you can do:**
- **Music:** download "The Long Road" free from [mixkit.co](https://mixkit.co) and save it as `~/reel-machine/crushreel/music/the-long-road.mp3`. Its license doesn't allow sharing the file, so it isn't in this repo.
- **Gemini key** (optional, for Ghost Editor): get a free one at https://aistudio.google.com/apikey, copy it, then **type** (don't paste): `bash ~/reel-machine/crushreel/scripts/save-gemini-key.sh`. Never paste the key into the AI chat.
- **Metricool** (optional, Claude Code only): make an account, connect YouTube, Instagram and TikTok, then in Claude Code type `/mcp`, pick metricool and sign in.

Then open a **new** Terminal window and run `bash ~/reel-machine/crushreel/scripts/setup-check.sh`. Everything should say OK.

---

## How it works (the pieces)

The AI does the taste: it reads the story and picks the moments and the hook. The **scripts do everything that has to be exact**, so the rules can't be forgotten.

| File | What it does |
|---|---|
| `SKILL.md` | The instructions the AI follows, step by step, including the **3-version rule**. |
| `rules.md` | What works, from real view counts on his page, 5 big fly fishing Instagram accounts and 12 YouTube channels. The rules for each format, plus Connor's taste. **New notes get added here after every video.** |
| `install.sh` | One-time setup of everything: tools, model, HyperFrames, the command, and the optional extras. |
| `scripts/save-gemini-key.sh` | Saves a Gemini key from the clipboard without it ever showing on screen. |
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
