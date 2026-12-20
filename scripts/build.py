"""Build a reel project from an edit file, checking Connor's rules first.
Usage: build.py <edit.json> [--redo] [--force]
  --redo  rebuild the latest version in place (your own fixes before Connor has seen it: does not use up a version)
  --force allow a 4th+ version (only if Connor asked)
Edit file:
{ "name": "steelhead",
  "format": "story",                             # moment | story | youtube
  "hook": "700 miles from the ocean",            # "/" = new line; "" = no hook text (usual for moment/youtube)
  "clips": [ {"src": "IMG_0971", "in": 0.0, "out": 25.0, "audio": true,  "grade": "river"},
             {"src": "IMG_0970", "in": 1.5, "out": 7.0,  "audio": false, "grade": "underwater"} ],
  "music": {"file": "music/the-long-road.mp3", "from_clip": 1, "volume": 0.55}   # or null
}
"in"/"out" must be SAFE points from captions/<src>.lines.txt (or inside silence)."""
import json, sys, os, re, glob, shutil, subprocess
os.environ['PATH'] = '/opt/homebrew/bin:/usr/local/bin:' + os.environ.get('PATH', '')
REEL = os.environ.get('REEL_HOME', os.path.expanduser('~/reel-machine'))
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KIT, 'scripts')); from ev import emit
args = [a for a in sys.argv[1:] if not a.startswith('--')]; force = '--force' in sys.argv; redo = '--redo' in sys.argv
E = json.load(open(args[0])); name = E['name']
fmt = E.get('format', 'story')
if fmt not in ('moment', 'story', 'youtube'): sys.exit('format must be moment, story or youtube')
W, H = (1920, 1080) if fmt == 'youtube' else (1080, 1920)
errs, warns = [], []
try: OWNER = json.load(open(f'{REEL}/pipeline/brand.json'))['page'].get('owner') or 'Connor'
except Exception: OWNER = 'Connor'
emit('rules', 'say', f'Checking the {fmt} edit against {OWNER}\'s rules')
# --- rule checks ---------------------------------------------------------
BAD = re.compile(r'(pov|follow|subscribe|link in bio|wait for it|!|[\U0001F300-\U0001FAFF\u2600-\u27BF])', re.I)
if E.get('hook') and BAD.search(E['hook']): errs.append('hook breaks the style rules (no POV, emoji, "!" or calls to action)')
elif E.get('hook'): emit('rules', 'ok', f'Hook "{E["hook"].replace("/", " ")}" is tasteful: no POV, emoji or hype')
if len(E.get('hook', '')) > 60: warns.append('hook is long: keep it to one short line')
def silences(src):
    p = f'{REEL}/captions/{src}.silence'; s = []; cur = None
    if not os.path.exists(p): return None
    for ln in open(p):
        k, v = ln.split(':'); v = float(v)
        if 'start' in k: cur = v
        elif cur is not None: s.append((cur, v)); cur = None
    return s
def dur(p):
    return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],capture_output=True,text=True).stdout.strip() or 0)
def quiet(src, t):
    """True if the audio is a real micro-pause at t (every 20 ms window within +-60 ms under -30 dB)."""
    r = subprocess.run(['ffmpeg','-hide_banner','-ss',f'{max(t-0.06,0):.3f}','-t','0.12','-i',f'{REEL}/work/{src}.mp4','-af',
        'highpass=f=120,asetnsamples=960,astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level','-f','null','-'],
        capture_output=True, text=True).stderr
    v = [float(x.split('=')[1]) for x in r.split() if x.startswith('lavfi.astats.Overall.RMS_level=') and 'inf' not in x]
    return bool(v) and max(v) <= -30
total = 0
for i, c in enumerate(E['clips']):
    if not os.path.exists(f"{REEL}/work/{c['src']}.mp4"): errs.append(f"clip {i}: work/{c['src']}.mp4 missing (run prep.sh)")
    if c['out'] <= c['in']: errs.append(f'clip {i}: out must be after in')
    total += c['out'] - c['in']
    s = silences(c['src'])
    if c.get('audio', True) and s is not None:
        for edge, t in (('in', c['in']), ('out', c['out'])):
            if t == 0: continue
            if edge == 'out' and t >= dur(f"{REEL}/work/{c['src']}.mp4") - 0.05: continue   # the clip's own last frame is not a cut
            if not any(a - 0.15 <= t <= b + 0.15 for a, b in s) and not quiet(c['src'], t):
                sug = next((round(t + d, 2) for k in range(1, 16) for d in (k * 0.02, -k * 0.02) if quiet(c['src'], t + d)), None)
                errs.append(f"clip {i} ({c['src']}) {edge}={t}: not in a quiet spot, a word may be cut. " + (f"Nearest quiet point: {sug}" if sug is not None else f"Use a safe point from captions/{c['src']}.lines.txt"))
                emit('rules', 'error', f"Cut at {t:.2f}s in {c['src']} would clip a word" + (f", moving it to {sug}" if sug is not None else ''), clip=c['src'], at=t, cut=i, edge=edge, good=False)
            else: emit('rules', 'ok', f"Cut at {t:.2f}s in {c['src']} lands in silence", clip=c['src'], at=t, cut=i, edge=edge, good=True)
m = E.get('music')
if m and not os.path.exists(os.path.join(KIT, m['file'])) and not os.path.exists(m['file']):
    warns.append(f"music file {m['file']} not found, so this version has no music (download it free from mixkit.co, see the README)")
    emit('rules', 'warn', 'No music track on this Mac yet, so this version has no music. The no-music copy is still made for a trending song.')
    m = None; E['music'] = None
if m:
    if m['from_clip'] == 0 and fmt == 'story': errs.append('story: music must not start at the beginning, start it at the release')
    if fmt == 'moment': warns.append('moment: usually no music in the file, so Connor adds a trending song in Instagram')
    for j, c in enumerate(E['clips'][m['from_clip']:], m['from_clip']):
        if c.get('audio', True): warns.append(f'clip {j} has voices under the music: mute it if the talking is garbled')
LIM = {'moment': (8, 25), 'story': (45, 150), 'youtube': (360, 1500)}[fmt]
if not LIM[0] <= total <= LIM[1]: warns.append(f'{fmt} is {total:.0f}s: aim for {LIM[0]}-{LIM[1]}s')
vers = sorted(glob.glob(f'{REEL}/reels/{name}-v[0-9]*')); vers = [v for v in vers if not v.endswith('-nomusic')]
N = len(vers) + (0 if redo and vers else 1)
if N > 3: (warns if force else errs).append(f'this would be version {N}. The 3-version rule says stop: gather ALL of Connor\'s notes at once, or pass --force if he asked for it')
for w in warns: print('WARN ', w); emit('rules', 'warn', w)
if errs:
    for e in errs: print('ERROR', e)
    emit('rules', 'error', f'Not built: {len(errs)} problem(s) to fix first')
    sys.exit('Not built: fix the errors above.')
# --- build ---------------------------------------------------------------
proj = f'{REEL}/reels/{name}-v{N}'
if redo: shutil.rmtree(proj, ignore_errors=True); shutil.rmtree(proj + '-nomusic', ignore_errors=True)
shutil.copytree(f'{KIT}/template', proj)
os.makedirs(f'{proj}/assets', exist_ok=True)
# a creator's own hook look: <REEL_HOME>/hook/hook.html (+ any font files beside it) replaces the default black-box hook
if os.path.exists(f'{REEL}/hook/hook.html'):
    for fn in os.listdir(f'{REEL}/hook'):
        shutil.copy(f'{REEL}/hook/{fn}', f'{proj}/compositions/hook.html' if fn == 'hook.html' else f'{proj}/assets/fonts/{fn}')
F = 0.06; t = 0; vids = []; starts = []
for i, c in enumerate(E['clips']):
    src = f"assets/{c['src']}.mp4"
    if not os.path.exists(f'{proj}/{src}'): os.link(f"{REEL}/work/{c['src']}.mp4", f'{proj}/{src}') if os.stat(f"{REEL}/work").st_dev == os.stat(proj).st_dev else shutil.copy(f"{REEL}/work/{c['src']}.mp4", f'{proj}/{src}')
    du = round(c['out'] - c['in'], 2); starts.append(t)
    a = f'data-has-audio="true" data-volume="{c.get("volume", 1.0)}" data-fade-in="{F}" data-fade-out="{F}"' if c.get('audio', True) else 'muted'
    vids.append(f'<video id="c{i}" class="clip" src="{src}" data-start="{t:.2f}" data-duration="{du}" data-media-start="{c["in"]}" data-track-index="0" {a} playsinline style="position:absolute;left:0;top:0;width:{W}px;height:{H}px;object-fit:cover;z-index:1"></video>')
    t = round(t + du, 2)
TOTAL = t; music = ''
if m:
    mf = m['file'] if os.path.isabs(m['file']) else os.path.join(KIT, m['file'])
    shutil.copy(mf, f'{proj}/assets/music.mp3'); ms = round(starts[m['from_clip']] + 0.1, 2)
    music = f'<audio id="music" class="clip" src="assets/music.mp3" data-start="{ms}" data-duration="{round(TOTAL-ms,2)}" data-media-start="{m.get("music_in",0)}" data-track-index="1" data-volume="{m.get("volume",0.55)}" data-fade-in="0.8" data-fade-out="1.5"></audio>'
lines = ''.join(f'<div class="line">{x.strip()}</div>' for x in E.get('hook', '').split('/') if x.strip())
h = open(f'{proj}/compositions/hook.html').read().replace('__LINES__', lines)
h = h.replace('data-width="1080" data-height="1920"', f'data-width="{W}" data-height="{H}"')
if fmt == 'youtube': h = h.replace('top:430px', 'top:120px')
open(f'{proj}/compositions/hook.html', 'w').write(h)
fd0 = open(f'{proj}/compositions/fade.html').read().replace('data-width="1080" data-height="1920"', f'data-width="{W}" data-height="{H}"'); open(f'{proj}/compositions/fade.html', 'w').write(fd0)
HD = round(float(E.get('hook_secs', 4.4)), 2)
h = open(f'{proj}/compositions/hook.html').read().replace('data-duration="4.4"', f'data-duration="{HD}"').replace('__HOOKEND__', str(round(HD - 0.45, 2))).replace('__HOOKTOP__', str(int(E.get('hook_top', 360)))).replace('/*__HOOKSHADE__*/', '#hook-box .line{background:rgba(0,0,0,.34);border-radius:14px;padding:4px 18px;box-shadow:0 0 28px 14px rgba(0,0,0,.34)}' if E.get('hook_shade') else ''); open(f'{proj}/compositions/hook.html', 'w').write(h)
hook_div = (f'<div id="hook" data-composition-id="hook" data-composition-src="compositions/hook.html" data-start="0" data-duration="{HD}" data-track-index="2" data-track-kind="graphics" data-width="{W}" data-height="{H}" style="position:absolute;inset:0;z-index:10"></div>' if lines else '')
fs = round(TOTAL - 1.6, 2)
fade_div = '' if fmt == 'moment' else f'<div id="fade" data-composition-id="fade" data-composition-src="compositions/fade.html" data-start="{fs}" data-duration="1.6" data-track-index="3" data-track-kind="graphics" data-width="{W}" data-height="{H}" style="position:absolute;inset:0;z-index:20"></div>'
fd = open(f'{proj}/compositions/fade.html').read().replace('data-duration="1.8"', 'data-duration="1.6"').replace('duration:1.7', 'duration:1.5'); open(f'{proj}/compositions/fade.html', 'w').write(fd)
html = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width={W}, height={H}">
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>*{{margin:0;padding:0;box-sizing:border-box}}html,body{{width:{W}px;height:{H}px;overflow:hidden;background:#000}}#root{{position:relative;width:100%;height:100%}}</style>
</head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="{W}" data-height="{H}">
{chr(10).join(vids)}
{music}
{hook_div}
{fade_div}
</div>
<script>window.__timelines["main"] = gsap.timeline({{ paused: true }});</script>
</body></html>'''
open(f'{proj}/index.html', 'w').write(html)
json.dump({"name": f"{name}-v{N}", "private": True, "type": "module"}, open(f'{proj}/package.json', 'w'))
json.dump({"id": f"{name}-v{N}", "name": f"{name}-v{N}"}, open(f'{proj}/meta.json', 'w'))
json.dump(E, open(f'{proj}/edit.json', 'w'), indent=1)
json.dump({"starts": starts, "total": TOTAL, "music_start": (ms if m else None)}, open(f'{proj}/cuts.json', 'w'))
emit('rules', 'ok', f'{fmt.title()} is {TOTAL:.0f}s, inside the {LIM[0]}-{LIM[1]}s range' if LIM[0] <= TOTAL <= LIM[1] else f'{fmt.title()} is {TOTAL:.0f}s')
emit('rules', 'ok', f'Version {N} of 3' + (' (rebuilt, does not count)' if redo else ''))
emit('rules', 'plan', f'Timeline built: {len(E["clips"])} clips, {TOTAL:.1f}s', name=f'{name}-v{N}', format=fmt, W=W, H=H, total=TOTAL, version=N, hook=E.get('hook', ''),
     clips=[dict(src=c['src'], i=c['in'], o=c['out'], start=starts[k], dur=round(c['out']-c['in'], 2), audio=c.get('audio', True), grade=c.get('grade', 'river')) for k, c in enumerate(E['clips'])],
     music=(dict(start=ms, dur=round(TOTAL-ms, 2), file=os.path.basename(m['file'])) if m else None), fade=(None if fmt == 'moment' else fs))
print(f'BUILT {proj}  ({TOTAL:.1f}s, version {N})')
