"""Check a finished reel: words at every cut, music level, and a frame sheet to look at.
Usage: verify.py <project> <final.mp4>"""
import json, sys, os, subprocess, statistics
os.environ['PATH'] = '/opt/homebrew/bin:/usr/local/bin:' + os.environ.get('PATH', '')
proj, mp4 = sys.argv[1:3]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from ev import emit
emit('qa', 'say', 'Watching the finished reel back, listening at every cut')
REEL = os.environ.get('REEL_HOME', os.path.expanduser('~/reel-machine'))
C = json.load(open(f'{proj}/cuts.json')); base = mp4[:-4]
wav = base + '-check.wav'
has_audio = bool(subprocess.run(['ffprobe','-v','error','-select_streams','a','-show_entries','stream=index','-of','csv=p=0',mp4],capture_output=True,text=True).stdout.strip())
W = []
if not has_audio: print('\n== NO SOUND in this file (fine for a moment: Connor adds a song in Instagram) ==')
if has_audio: subprocess.run(['ffmpeg','-v','error','-y','-i',mp4,'-ar','16000','-ac','1','-c:a','pcm_s16le',wav],check=True)
if has_audio: subprocess.run(['whisper-cli','-m',f'{REEL}/models/ggml-small.en.bin','-f',wav,'-oj','-of',base+'-check','-ml','1','-sow'],capture_output=True)
if has_audio: W = [(x['offsets']['from']/1000, x['text'].strip()) for x in json.load(open(base+'-check.json'))['transcription'] if x['text'].strip()]
print('\n== WORDS AT EACH CUT (read these: every word must be whole, no half words) ==')
for t in C['starts'][1:]:
    near = [w for a, w in W if t - 2.5 <= a <= t + 2.0]
    print(f'cut @ {t:6.2f}s: ' + (' '.join(near) or '(no speech)'))
    emit('qa', 'ok', f'Cut at {t:.1f}s: "' + (' '.join(near)[:70] or 'no speech') + '"', at=t)
print('\n== FULL TRANSCRIPT ==\n' + ' '.join(w for a, w in W))
ms = C.get('music_start')
if ms:
    r = subprocess.run(['ffmpeg','-hide_banner','-ss',str(ms),'-i',mp4,'-af','astats=metadata=1:reset=15,ametadata=print:key=lavfi.astats.Overall.RMS_level','-f','null','-'],capture_output=True,text=True).stderr
    vals = []; t = None
    for ln in r.splitlines():
        if 'pts_time:' in ln: t = float(ln.split('pts_time:')[1].split()[0])
        if 'RMS_level=' in ln and t is not None:
            v = ln.split('=')[1]
            if v not in ('-inf', 'inf'): vals.append((ms + t, float(v)))
    body = [v for a, v in vals if ms + 1.0 < a < C['total'] - 1.6]
    if body:
        med = statistics.median(body); dips = sorted({round(a) for a, v in vals if ms + 1.0 < a < C['total'] - 1.6 and v < med - 6})
        print(f'\n== MUSIC == level {med:.0f} dB; ' + ('steady, no dips' if not dips else f'DIPS at {dips}s: fix before showing Connor'))
        emit('qa', 'ok' if not dips else 'warn', f'Music steady at {med:.0f} dB, no dips' if not dips else f'Music dips at {dips}s')
sheet = base + '-check.jpg'
tt = [0.5, 3.0] + [s + 0.3 for s in C['starts'][1:]] + [C['total'] - 2.5, C['total'] - 1.0]
tt = [x for x in tt if x < C['total'] - 0.05]
sel = '+'.join(f'eq(n\\,{int(round(x*30))})' for x in tt)
subprocess.run(['ffmpeg','-v','error','-y','-i',mp4,'-vf',f"select='{sel}',scale=180:-2,tile={len(tt)}x1",'-frames:v','1','-fps_mode','vfr',sheet])
emit('qa', 'output', 'Frame sheet ready to look over', sheet=os.path.relpath(sheet, REEL))
print(f'\n== FRAMES == look at {sheet} (start, hook, after each cut, ending): check crop, hands on lens, ending not dragging')
for f in (wav, base + '-check.json'):
    if os.path.exists(f): os.remove(f)
