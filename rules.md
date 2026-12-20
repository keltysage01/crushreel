# @CrushFishing rules

Connor fly fishes in Idaho for steelhead, trout and bull trout. His page is calm, honest fly fishing, Instagram first. These rules come from **real view counts**: his own page, 5 big fly fishing Instagram accounts and 12 fishing YouTube channels (researched 2026-12-19). Anything that reads as TikTok hype cheapens his page.
**Add every new note Connor gives to the bottom of this file, with the date.**

---

## Pick the format first

| Format | Where | Length | What it is |
|---|---|---|---|
| **moment** | Instagram, TikTok, YouTube Shorts | 8-25 s | One shot or moment you can't scroll past. Loops. |
| **story** | Instagram, YouTube Shorts | 45-150 s | A catch told by the real voices: hookup, reveal, why it matters, release. |
| **youtube** | YouTube (horizontal, 16:9) | 6-25 min | A trip film with a goal, the work, and the payoff. |

If Connor doesn't say, look at the footage. One great shot or a short clip makes a **moment**. A clip with people talking about the fish makes a **story**. A whole day or trip makes a **youtube** film, plus 1-2 moments cut from it.

---

## Rules for every format
- **No word-by-word captions.** No big TikTok text, no arrows, no shocked faces.
- **No hype:** no "POV", emoji, "!", ALL CAPS, "wait for it", "you won't believe".
- **No calls to action:** no "follow for more", "subscribe", "like and comment" or "welcome back".
- **Never cut a word in half.** Cut only at safe points (`captions/<clip>.lines.txt`, or the nearest quiet point build.py suggests).
- **Never claim what the footage doesn't show** (days, cast counts, sizes) unless Connor says it's true.
- **Stay on the water.** Off-water content (gear talk, promos, podcasts) is the lowest performer on every account studied.
- **The first second is the hook.** Open on the best thing you have: wild fish colors, a bent rod, the take, a live reaction, or a stunning place. Never open on setup, walking or someone saying hello.
- **One clear subject per video:** one fish, one place, one moment. Rare or beautiful beats general ("a bull trout", "a sockeye on a trout streamer").
- **Quality:** delivery render, a subtle grade (`river` / `underwater`), -14 LUFS. render.sh does this.

---

## moment (8-25 s)
The format behind the biggest fly fishing reels: tanner_fly_fishing's 13 s brook trout close-up got **9.9M** views, his 10 s cutthroat-in-the-net got **1.9M**, and dawsonschwarz's 22 s sockeye got **2.7M**.
- **The picture is the hook.** Start on the most beautiful or surprising frame: an extreme close-up of the colors, the fish in the net, the jump, the snow. Usually **no hook text**. If there is text, it's one quiet line.
- **One moment only:** no setup, no story arc. Cut everything else.
- **Make it loop:** end on a frame that flows back to the start (fish in hand → back to the close-up), with no fade to black.
- **Sound:** either (a) natural sound with a real reaction ("oh, look at the colors on that"), or (b) **no music in the file**, so Connor adds a trending song inside Instagram (tanner's hits used AURORA "Runaway"; Connor's own top reels used Bryan Martin, KALEO and Chris Stapleton). Deliver the no-music copy as the main file.
- **Caption (for Connor to post):** one honest sentence that adds what the picture can't. "I hooked this sockeye while stripping streamers for rainbows." Then 2-4 tags.

## story (45-150 s)
Connor's own best reel is a 142 s story (72.5K views).
- **Cold open on the real moment** with its natural sound, like the hookup call. Then the fight or net, the reveal, **why this fish matters** (where it came from, how rare it is, what it took), the release, and a quiet close. Fade to black.
- **Hook text:** one short line from the story that the reel pays off later. What wins on his page names **what the fish cost him, or something specific and rare**: "The fish of a thousand casts" (69.7K) and "POV: You take the day off work to catch a 30 inch Steelhead" (72.5K). "One of my favorite Idaho Steelhead that I've caught" got 4.8K. Keep the idea, skip the POV wording. Formulas: the cost, the journey ("700 miles from the ocean"), a specific fact, quiet tension ("One last swing before dark").
- **Read the whole transcript first,** because the best line is often minutes in.
- **Trim the waffling:** drop repeated numbers, hedges and "uh, I'd say, ballpark".
- **Mute garbled audio** (underwater, wind-muffled, slow-mo voices).
- **Music:** none until the emotional beat (usually the release), after the last spoken word. A 0.8 s fade-in, a steady level, a 1.5 s fade-out at the end only, and no dips. Default track: `music/the-long-road.mp3`. Always deliver the no-music copy too, for a trending song.
- **Ending:** cut before anyone stands still too long or a hand covers the lens. Short, never dragging.

## youtube (6-25 min, horizontal)
From 12 channels: hits get 10-25× a channel's typical views and keep earning for years (Todd Moen's 2013 Deschutes salmonfly film has 3.6M).
- **Title:** plain and specific, naming the **species + place + method**: "Swinging Flies for Wild Steelhead on the Clearwater". A calm discovery angle is fine: "Every fish in this creek was over 20 inches". No CAPS, no "!!". Give Connor 3 options.
- **The first 10 seconds** do one of three things: natural sound and the place with no talking; one spoken line that states the goal ("We came for a bull trout over 25 inches"); or a live reaction mid-fight. Then the story begins.
- **Quest structure:** the goal, the work (the hike, the cold, the misses), the payoff fish, and a calm close.
- **Thumbnail:** a wide shot of the river with a small angler, or one fish held close to the camera. At most one word of text, and no faces pulled for effect. Pull 3 candidate frames for Connor.
- **Music:** low under travel and scenery, out during the fishing and talking.
- **Cut 1-2 moments from every film** for Instagram and Shorts.

---

## Connor's notes (add new ones below, with the date)
- 2026-12-19 (steelhead test reel, 9 rounds with Kelty): rejected word-by-word captions, the "POV" hook, "Follow for more", the vague "December in the canyon" and a piano documentary track. Approved: a cold open on the buddy's call, "700 miles from the ocean", "The Long Road" at the release, muting the garbled underwater talk, ending on Connor walking away in the canyon, and trimming "seven hundred-ish… ballpark… five hundred, seven hundred" down to "700, yeah. A long ways."
- 2026-12-19: never more than 3 versions of a video. Get it right in version 1.
- 2026-12-19 (steelhead-studio v3, "fix ending"): end on the fish actually swimming away underwater, not on the fish still in hands. Let the release play out, then fade.
