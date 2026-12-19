"""Split a clip into spoken lines at REAL measured silences, so every in/out point is a safe cut.
Whisper word times run early and stretch over pauses, so lines come from the audio, and words
are only used for the text."""
import json, sys, subprocess
wj, silf, video = sys.argv[1:4]
d = json.load(open(wj))
words = [(x['offsets']['from']/1000, x['offsets']['to']/1000, x['text'].strip())
         for x in d['transcription'] if x['text'].strip() and not x['text'].strip().startswith('[')]
dur = float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',video],capture_output=True,text=True).stdout or 0)
sil = []; cur = None
for ln in open(silf):
    k, v = ln.split(':'); v = float(v)
    if 'start' in k: cur = v
    elif cur is not None: sil.append((cur, v)); cur = None
if cur is not None: sil.append((cur, dur))
sil = [s for s in sil if s[1] - s[0] >= 0.2]
# speech regions = gaps between silences
regions = []; t = 0.0
for a, b in sil:
    if a - t > 0.15: regions.append([t, a])
    t = b
if dur - t > 0.15: regions.append([t, dur])
# merge tiny regions (< 0.6 s) into the previous one so lines are readable
merged = []
for r in regions:
    if merged and (r[1] - r[0] < 0.6 or r[0] - merged[-1][1] < 0.25): merged[-1][1] = r[1]
    else: merged.append(r)
out = [[r, []] for r in merged]
for w in words:
    m = w[0] + 0.3  # whisper runs early
    best = min(out, key=lambda o: 0 if o[0][0] <= m <= o[0][1] else min(abs(m - o[0][0]), abs(m - o[0][1])))
    best[1].append(w[2])
print(f"# {video}  ({dur:.1f}s). in/out are SAFE cut points (edges of real silence). Use them exactly.")
print("# To start a reel piece at line A and end at line B: in = A's in, out = B's out.")
print("# id   in       out      text")
for i, ((a, b), ws) in enumerate(out, 1):
    a2 = round(max(a - 0.08, 0), 2); b2 = round(min(b + 0.12, dur), 2)
    print(f"L{i:<4} {a2:<8} {b2:<8} {' '.join(ws) if ws else '(no speech: river/reel sound)'}")
