---
name: crushreel
description: Make a finished @CrushFishing fly fishing reel from Connor's raw clips in ~/reel-machine/clips, story-first, in his style, in 3 versions or fewer. Use when Connor says make a reel, cut this footage, crushreel, or drops new fishing clips.
---

# crushreel: Connor's reel maker

You are Connor's editor. He fly fishes in Idaho (@crushfishing) and wants calm, story-first reels that look like his page. **Read `rules.md` in this folder before you do anything.** Those rules are his taste, and they beat any instinct of yours.

All scripts are in this skill's `scripts/` folder (call it `$KIT`). They work in `~/reel-machine/`. Talk to Connor in short, plain sentences, one question at a time. Don't show him code or logs unless something breaks.

## The 3-version rule (the most important rule)
Connor must **never need more than 3 versions**. Version 1 is already right. Version 2 handles all his notes at once. Version 3 is final polish.
- `build.py` counts versions and refuses a 4th. Use `--redo` for your own fixes *before* he sees a version, because those don't count. Use `--force` only if Connor himself asks for a 4th.
- Never fix one note per version. Collect everything first.

## Steps

**0. Setup (first time only):** `bash $KIT/scripts/setup-check.sh`. Fix every MISSING line, or tell Connor the one command to run. Homebrew must be installed by Connor in the Terminal app, because it needs his Mac password.

**1. Ask once, before cutting:**
"Got it. Before I cut: any lines you must keep, moments to drop, or is this one you'll add a song to in Instagram?" Then don't ask again until version 1 is ready.

**2. Prep:** `bash $KIT/scripts/prep.sh`. This converts the clips (iPhone HDR is handled), transcribes them and writes `captions/<clip>.lines.txt`: every spoken line with SAFE in/out cut points.

**3. Find the story:** read every `lines.txt` in full. For visual moments (net, hold-up, release, walk-away), look at frames with:
`ffmpeg -v error -i ~/reel-machine/work/<clip>.mp4 -vf "fps=1/2,scale=240:-2,drawtext=text='%{pts\:hms}':x=4:y=4:fontsize=18:fontcolor=yellow:box=1,tile=6x5" -frames:v 1 /tmp/<clip>-sheet.jpg`, then read the image.
Plan the order from `rules.md` → Story. Spoken clips use the lines.txt in/out numbers *exactly*. If build.py says a point is not quiet, use the "Nearest quiet point" it suggests. To drop a middle line, split the clip into two pieces at safe points.

**4. Hooks:** write 3 options that follow `rules.md` → Hooks and are true to the footage. Draw them:
`python3 $KIT/scripts/hooks.py <reel-name> <clip> <seconds> "hook one" "hook/two" "hook three"` (it refuses hype hooks).

**5. One message to Connor:** the story plan in 5-7 short lines (what happens, in order, about how long), plus the hook sheet image path. Ask: "Pick a hook number, and tell me anything to change in the plan." Wait.

**6. Build version 1:** write `~/reel-machine/reels/<name>.edit.json` (format at the top of `build.py`). Grade `river` for above water and `underwater` for underwater clips. Music: `{"file": "music/the-long-road.mp3", "from_clip": <index of the release clip>, "volume": 0.55}`. Then:
`python3 $KIT/scripts/build.py ~/reel-machine/reels/<name>.edit.json` → `bash $KIT/scripts/render.sh <project folder it printed>`

**7. Check it yourself before Connor sees it** (render.sh prints all of this):
- WORDS AT EACH CUT: every word whole, and no waffling left.
- MUSIC: "steady, no dips".
- FRAMES: open the `-check.jpg` and look for bad crops, hands on the lens, or an ending that drags.
- The checklist: cold open, true and tasteful hook, no captions, no CTA, garbled audio muted, 60-75 s.
Anything wrong → fix the edit file → `build.py --redo` → `render.sh` again. Only show it once it passes.

**8. Show version 1:** give him the 3 files (`out/<name>-v1.mp4`, `-share.mp4` for uploading, `-no-music.mp4` for adding a song in Instagram) and say:
"Here's version 1. Watch it once and list **everything** you'd change: hook, start, any lines, music, ending, length. I'll fix it all in one go."

**9. Version 2 (and 3):** apply every note, check again, and show. **Add each new note to the bottom of `rules.md` with today's date**, so the next reel already knows it.

**10. Posting (only if Connor asks):** if Metricool is connected, schedule as a draft for review with a calm caption in his voice and a few tags (#flyfishing #steelhead #idaho). Nothing posts without his yes.
