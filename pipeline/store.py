"""Trial Reels state: one JSON file, shared by the pipeline page (server.py) and the AI (pipeline.py).

Stages a reel moves through:
  making    the robots are building it in CrushReel Studio (read from ~/reel-machine/.studio/events.jsonl)
  review    a finished reel waiting for Connor's swipe (right = yes, left = no, down = tweaks)
  editing   Connor asked for tweaks (his note says what), or a re-render of a winner
  queue     approved. Each reel has targets (platforms). A target goes
            plan (robots picked a slot) > approved (Connor OK'd it) > scheduled (the AI put it in Metricool) > posted
  posted    every target is live; results come in here
  rejected  swiped no (can be brought back)
  replaced  an older version that a newer render took over
"""
import json, os, re, sys, time, glob
from datetime import datetime, timedelta

REEL = os.path.realpath(os.environ.get('REEL_HOME', os.path.expanduser('~/reel-machine')))
DIR = os.path.join(REEL, 'pipeline')
STATE = os.path.join(DIR, 'state.json')
EVENTS = os.path.join(REEL, '.studio', 'events.jsonl')
VER = re.compile(r'^(.*)-v(\d+)$')
PLATFORMS = {   # key: (name, what gets posted)
    'ig_trial': ('Instagram Trial Reel', 'share'),
    'ig':       ('Instagram Reel', 'share'),
    'tiktok':   ('TikTok', 'share'),
    'youtube':  ('YouTube Shorts', 'share'),
    'facebook': ('Facebook Reel', 'share'),
    'mine':     ('Connor posts it (trending song)', 'nomusic'),
}
LIVE = ('plan', 'approved', 'scheduled')
DEFAULTS = {'perDay': 4, 'times': ['08:30', '12:00', '16:30', '19:30', '21:30'], 'goal': 10, 'targets': ['ig_trial']}


def now(): return time.time()


def brand():
    """Optional <home>/pipeline/brand.json: {"page": {...SETTINGS overrides}, "defaults": {...}, "sources": {id: {...}}}"""
    try: return json.load(open(os.path.join(DIR, 'brand.json')))
    except (FileNotFoundError, ValueError): return {}


def load():
    try:
        s = json.load(open(STATE))
    except (FileNotFoundError, ValueError):
        s = {}
    s.setdefault('settings', {}); s.setdefault('reels', {}); s.setdefault('log', [])
    for k, v in {**DEFAULTS, **brand().get('defaults', {})}.items(): s['settings'].setdefault(k, v)
    return s


def save(s):
    os.makedirs(DIR, exist_ok=True)
    s['log'] = s['log'][-400:]
    tmp = STATE + '.tmp'
    json.dump(s, open(tmp, 'w'), indent=1)
    os.replace(tmp, STATE)


ACTOR = 'page'   # who acted: the page (server.py) or the terminal (pipeline.py sets 'terminal')
def log(s, rid, what, **extra): s['log'].append({'t': now(), 'id': rid, 'what': what, 'by': ACTOR, **extra})


def set_metricool(s, on):
    s['settings']['metricool'] = {'connected': bool(on), 't': now()}
    log(s, None, 'Metricool ' + ('connected' if on else 'disconnected'))


# Graduation: the page is training wheels. The more Connor asks the terminal instead of clicking, the higher he goes.
LEVELS = [('Watching', 'Learning what the robots do', 0),
          ('Asking', 'You have started asking the terminal', 3),
          ('Driving', 'The terminal does most of your work', 12),
          ('Graduated', 'You only need the terminal now', 30)]


def progress(s):
    cut = now() - 14 * 86400
    acts = [e for e in s['log'] if e.get('t', 0) > cut and e.get('by') in ('page', 'terminal') and e.get('id')]
    term = sum(1 for e in acts if e['by'] == 'terminal'); page = len(acts) - term
    share = term / len(acts) if acts else 0
    lvl = 0
    if term >= 3: lvl = 1
    if term >= 12 and share >= .5: lvl = 2
    if term >= 30 and share >= .8: lvl = 3
    nxt = LEVELS[lvl + 1] if lvl + 1 < len(LEVELS) else None
    need = None
    if nxt:
        want_share = [0, .5, .8][lvl] if lvl < 3 else 0
        need = {'terminal': max(0, nxt[2] - term), 'share': want_share}
    return {'level': lvl, 'name': LEVELS[lvl][0], 'line': LEVELS[lvl][1], 'terminal': term, 'page': page,
            'share': round(share, 2), 'next': nxt[0] if nxt else None, 'need': need, 'levels': [l[0] for l in LEVELS]}


def base_of(name):
    m = VER.match(name)
    return (m[1], int(m[2])) if m else (name, 1)


def discover():
    """Every finished reel in ~/reel-machine/out: <name>.mp4 plus its -share / -no-music / -check copies."""
    found = {}
    for p in glob.glob(os.path.join(REEL, 'out', '*.mp4')):
        name = os.path.basename(p)[:-4]
        if name.endswith(('-share', '-no-music', '-raw', '-nm-raw')): continue   # copies, or a render still in progress
        if not os.path.exists(os.path.join(REEL, 'out', name + '-share.mp4')): continue   # not finished yet
        f = {'video': f'out/{name}.mp4'}
        for k, suf in (('share', '-share.mp4'), ('nomusic', '-no-music.mp4'), ('check', '-check.jpg')):
            if os.path.exists(os.path.join(REEL, 'out', name + suf)): f[k] = f'out/{name}{suf}'
        found[name] = {'files': f, 'made': os.path.getmtime(p)}
    return found


def move(s, rid, stage, why, **extra):
    r = s['reels'][rid]
    r['stage'] = stage; r['moved'] = now()
    r.setdefault('history', []).append({'t': now(), 'stage': stage, 'why': why})
    log(s, rid, why, stage=stage, **extra)


def sync():
    """Pick up new renders, let a newer version take over an older one, and plan the posting slots."""
    s = load(); changed = False; found = discover()
    for rid in [k for k, r in s['reels'].items() if r['stage'] == 'review' and k not in found]:
        del s['reels'][rid]; changed = True   # its file is gone (a leftover from an unfinished render)
    for name, info in sorted(found.items(), key=lambda x: x[1]['made']):
        if name in s['reels']:
            if s['reels'][name]['files'] != info['files']: s['reels'][name]['files'] = info['files']; changed = True
            continue
        base, v = base_of(name)
        r = {'id': name, 'base': base, 'v': v, 'files': info['files'], 'made': info['made'], 'stage': 'review',
             'moved': now(), 'history': [], 'posts': [], 'targets': {}}
        older = sorted((x for x in s['reels'].values() if x['base'] == base and x['v'] < v), key=lambda x: x['v'])
        s['reels'][name] = r
        if older:
            o = older[-1]; r['parent'] = o['id']
            if (o.get('rerender') or {}).get('status') == 'waiting':
                r['fixes'] = o['rerender']['note'] or 'A fresh new version of a winner'; r['rerun'] = True
                o['rerender'].update(status='done', by=name)
            elif o['stage'] == 'editing':
                r['fixes'] = o.get('note', '')
            for x in older:
                if x['stage'] in ('review', 'editing'): move(s, x['id'], 'replaced', f'Replaced by {name}')
        r['history'].append({'t': now(), 'stage': 'review', 'why': 'New video, ready to watch'})
        log(s, name, 'New video, ready to watch', stage='review')
        changed = True
    changed |= plan_slots(s)
    if changed: save(s)
    return s


def plan_slots(s):
    """Each platform has its own perDay schedule. Targets that aren't scheduled yet take the next free slots, in queue order."""
    changed = False
    slots = upcoming_slots(s['settings'], 80)
    q = sorted((r for r in s['reels'].values() if r['stage'] == 'queue'), key=lambda r: (r.get('order', 1e12), r['moved']))
    for p in PLATFORMS:
        if p == 'mine': continue
        taken = {t['slot'] for r in s['reels'].values() for k, t in r.get('targets', {}).items() if k == p and t.get('slot') and (t['status'] in ('scheduled', 'posted') or t.get('pinned'))}
        free = iter(t for t in slots if t not in taken)
        for r in q:
            t = r['targets'].get(p)
            if t and t['status'] in ('plan', 'approved') and not t.get('pinned'):
                slot = next(free, None)
                if t.get('slot') != slot: t['slot'] = slot; changed = True
    return changed


def upcoming_slots(st, n):
    times = sorted(st['times'])[:max(1, min(len(st['times']), int(st['perDay'])))]
    out, day = [], datetime.now().replace(second=0, microsecond=0)
    cutoff = datetime.now() + timedelta(minutes=10)   # never plan a post less than 10 minutes out
    while len(out) < n:
        for hm in times:
            h, m = map(int, hm.split(':'))
            t = day.replace(hour=h, minute=m)
            if t > cutoff: out.append(t.timestamp())
        day += timedelta(days=1)
    return out[:n]


def decide(s, rid, choice, note=''):
    r = s['reels'][rid]
    if r['stage'] != 'review': raise ValueError(f'{rid} is not waiting for review')
    if choice == 'yes':
        r['targets'] = {p: {'status': 'plan'} for p in s['settings']['targets']}
        r['order'] = now(); move(s, rid, 'queue', 'Post it: the robots are planning where it goes')
    elif choice == 'tweak':
        if not note.strip(): raise ValueError('say what to tweak')
        r['note'] = note.strip(); move(s, rid, 'editing', 'Back to editing: ' + note.strip())
    elif choice == 'no':
        move(s, rid, 'rejected', 'Swiped no')
    else:
        raise ValueError('choice must be yes, tweak or no')


def set_targets(s, rid, plats):
    r = s['reels'][rid]
    plats = [p for p in plats if p in PLATFORMS]
    keep = {p: t for p, t in r['targets'].items() if p in plats or t['status'] in ('scheduled', 'posted')}
    for p in plats: keep.setdefault(p, {'status': 'plan'})
    r['targets'] = keep; log(s, rid, 'Platforms: ' + (', '.join(PLATFORMS[p][0] for p in plats) or 'none'))


def approve(s, ids):
    n = 0
    for rid in ids:
        for p, t in s['reels'][rid]['targets'].items():
            if t['status'] == 'plan': t['status'] = 'approved'; t['ok'] = now(); n += 1
        if n: log(s, rid, 'Schedule: yes')
    return n


def deny(s, rid, plat=None):
    r = s['reels'][rid]
    if plat:
        r['targets'].pop(plat, None); log(s, rid, f'Took it off {PLATFORMS[plat][0]}')
    else:
        r['targets'] = {p: t for p, t in r['targets'].items() if t['status'] in ('scheduled', 'posted')}
        if not r['targets']: move(s, rid, 'review', 'Not scheduled: back to Watch')
    settle(s, rid)


def settle(s, rid):
    """A reel is 'posted' once nothing is left waiting to go out."""
    r = s['reels'][rid]
    if r['stage'] == 'queue' and r['targets'] and not any(t['status'] in LIVE for t in r['targets'].values()):
        move(s, rid, 'posted', 'Live everywhere it was planned')


def reorder(s, ids):
    for k, rid in enumerate(ids):
        if rid in s['reels']: s['reels'][rid]['order'] = k


def repost(s, rid, plats=None):
    r = s['reels'][rid]
    if not r['posts']: raise ValueError('not posted yet')
    plats = plats or sorted({p['platform'] for p in r['posts']})
    r['targets'] = {p: {'status': 'plan'} for p in plats if p in PLATFORMS}
    r['order'] = now(); move(s, rid, 'queue', f'Posting again (post #{len(r["posts"]) + 1})')


def rerender(s, rid, note=''):
    s['reels'][rid]['rerender'] = {'note': note.strip(), 't': now(), 'status': 'waiting'}
    log(s, rid, 'New version asked for' + (': ' + note.strip() if note.strip() else ''), stage='editing')


def set_slot(s, rid, plat, at):
    """The owner picks this post's own day and time ("2026-12-21T09:00", local time), or "" to let the robots plan it again."""
    t = s['reels'][rid].get('targets', {}).get(plat)
    if not t or t['status'] not in ('plan', 'approved'): raise ValueError('only a planned post can get a new time')
    if not at:
        t.pop('pinned', None); log(s, rid, f'{PLATFORMS[plat][0]}: back to the planned time'); return
    ts = datetime.strptime(str(at)[:16], '%Y-%m-%dT%H:%M').timestamp()
    if ts < now() + 600: raise ValueError('pick a time at least 10 minutes from now')
    t['slot'] = ts; t['pinned'] = True
    log(s, rid, f'{PLATFORMS[plat][0]}: moved to ' + datetime.fromtimestamp(ts).strftime('%a %b %-d %-I:%M %p'))


def set_settings(s, d):
    st = s['settings']
    if 'perDay' in d: st['perDay'] = max(1, min(5, int(d['perDay'])))
    if 'times' in d:
        t = [x for x in d['times'] if re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d', str(x))]
        if t: st['times'] = sorted(set(t))[:5]
    if 'goal' in d: st['goal'] = max(1, min(100, int(d['goal'])))
    if 'targets' in d:
        t = [p for p in d['targets'] if p in PLATFORMS]
        if t: st['targets'] = t


def mark_scheduled(s, rid, plat, ref=''):
    t = s['reels'][rid]['targets'][plat]
    if t['status'] != 'approved': raise ValueError(f'{rid} on {plat} is {t["status"]}, not approved')
    t.update(status='scheduled', ref=ref); log(s, rid, f'Scheduled on {PLATFORMS[plat][0]}')


def record_post(s, rid, plat, url=''):
    r = s['reels'][rid]
    if plat not in PLATFORMS: raise ValueError('unknown platform ' + plat)
    t = r['targets'].setdefault(plat, {'status': 'approved'})
    t['status'] = 'posted'
    r['posts'].append({'t': now(), 'platform': plat, 'url': url, 'slot': t.get('slot'), 'stats': []})
    log(s, rid, f'Live on {PLATFORMS[plat][0]} (post #{len(r["posts"])})', stage='posted')
    if r['stage'] != 'queue': r['stage'] = 'queue'
    settle(s, rid)


def record_stats(s, rid, plat=None, post=None, **nums):
    r = s['reels'][rid]
    ps = [p for p in r['posts'] if plat in (None, p['platform'])]
    if not ps: raise ValueError(f'{rid} has no posts{" on " + plat if plat else ""} yet')
    p = ps[post] if post is not None else ps[-1]
    snap = {'t': now(), **{k: int(v) for k, v in nums.items() if v is not None}}
    p['stats'].append(snap)
    log(s, rid, f'{PLATFORMS[p["platform"]][0]}: {snap.get("views", 0):,} views', stage='posted')


def latest(p): return p['stats'][-1] if p.get('stats') else {}


def making():
    """The robots' live work, grouped by reel, from CrushReel Studio's feed."""
    jobs, cur = {}, None
    try:
        lines = open(EVENTS).read().splitlines()[-3000:]
    except FileNotFoundError:
        return []
    for ln in lines:
        try: e = json.loads(ln)
        except ValueError: continue
        d = e.get('data') or {}
        if d.get('session'): cur = None; jobs.pop('new reel', None)
        if e.get('kind') == 'plan' and d.get('name'):
            if cur is None and 'new reel' in jobs:   # the steps before the plan belong to this reel
                j = jobs.pop('new reel'); j['name'] = d['name']; old = jobs.get(d['name'])
                if old: j['first'] = old['first']; j['steps'] += old['steps']
                jobs[d['name']] = j
            cur = d['name']
        key = cur or 'new reel'
        j = jobs.setdefault(key, {'name': key, 'first': e['t'], 'steps': 0, 'bots': {}, 'done': False})
        j['last'] = e['t']; j['steps'] += 1; j['msg'] = e.get('msg', ''); j['who'] = e.get('who')
        j['bots'][e.get('who')] = e['t']
        if e.get('kind') == 'plan': j['version'] = d.get('version'); j['format'] = d.get('format')
        if e.get('kind') == 'progress': j['pct'] = d.get('pct'); j['pass'] = d.get('pass')
        if e.get('kind') == 'output': j['pct'] = 100; j['out'] = d.get('share') or d.get('video')
        if e.get('who') == 'qa' and d.get('done'): j['done'] = True
    return sorted(jobs.values(), key=lambda j: -j['last'])[:8]


KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def setup_checks(s):
    """The welcome screen's checklist. Each item: ok, what it is, and the plain-words way to fix it."""
    import shutil, subprocess, urllib.request
    out = []
    claude = bool(shutil.which('claude')) or os.path.exists(os.path.expanduser('~/.claude'))
    out.append({'id': 'terminal', 'ok': claude, 'name': 'Claude Code in your terminal', 'what': 'The robots. Everything on this page is Claude Code doing the work.',
                'fix': 'Install Claude Code, then open the Terminal app and type claude.', 'say': ''})
    mc = (s['settings'].get('metricool') or {}).get('connected')
    # the server refreshes this from Claude Code's own connector list in the background (it takes up to a minute)
    out.append({'id': 'metricool', 'ok': bool(mc), 'name': 'Metricool', 'what': 'Required. This is how your videos get posted to Instagram, TikTok, YouTube and Facebook.',
                'fix': 'Connect Metricool in Claude (Settings, Connectors), then say this in Claude Code so it checks the connection:', 'say': 'check my Metricool connection'})
    ph = s['settings'].get('photos') or {}
    out.append({'id': 'photos', 'ok': bool(ph.get('ok')), 'name': 'Camera roll', 'what': 'So you can say "find today\'s videos" instead of uploading anything.',
                'fix': 'Press Give access. Your Mac asks once whether Terminal may use Photos: click OK.', 'say': '', 'button': 'Give access', 'msg': ph.get('msg', '')})
    try:
        txt = subprocess.run(['bash', os.path.join(KIT, 'scripts', 'setup-check.sh')], capture_output=True, text=True, timeout=40).stdout
        missing = [l.split(None, 1)[1].strip() for l in txt.splitlines() if l.startswith('MISSING')]
    except Exception:
        missing = ['could not run the check']
    out.append({'id': 'tools', 'ok': not missing, 'name': 'Editing tools', 'what': 'Video, captions, voice and music tools the robots edit with.',
                'fix': 'Missing: ' + ', '.join(missing) + '. Say this in Claude Code:' if missing else '', 'say': 'set up my crushreel editing tools' if missing else ''})
    sk = os.path.expanduser('~/.claude/skills')
    want = ['crushreel', 'ffmpeg-skill', 'ghost-editor']
    have = [k for k in want if os.path.isdir(os.path.join(sk, k))]
    out.append({'id': 'skills', 'ok': len(have) == len(want), 'name': 'Editing skills', 'what': 'The know-how: your style rules, and how to cut, caption and make the video.',
                'fix': 'Missing: ' + ', '.join(k for k in want if k not in have) + '. Say this in Claude Code:', 'say': 'install my crushreel skills'})
    try:
        urllib.request.urlopen(f'http://127.0.0.1:{studio_port()}/api/ping', timeout=1); st = True
    except Exception:
        st = False
    out.append({'id': 'studio', 'ok': st, 'name': 'CrushReel Editor', 'what': 'Where you watch the robots and say your changes.',
                'fix': 'Press Start it, or say this in Claude Code:', 'say': '/crushreel open the editor', 'button': 'Start it'})
    return out


_CONN = {'t': 0, 'v': {}}
def connectors():
    """{'metricool': 'ok' | 'auth' | 'error'} from `claude mcp list` (cached 2 minutes; it pings every connector)."""
    import shutil, subprocess
    if time.time() - _CONN['t'] < 120: return _CONN['v']
    exe = shutil.which('claude') or next((p for p in [os.path.expanduser('~/.local/bin/claude'), '/opt/homebrew/bin/claude', '/usr/local/bin/claude'] if os.path.exists(p)), None)
    out = {}
    if exe:
        try:
            txt = subprocess.run([exe, 'mcp', 'list'], capture_output=True, text=True, timeout=150, cwd=os.path.expanduser('~')).stdout
            for line in txt.splitlines():
                if 'metricool' in line.lower():
                    out['metricool'] = 'auth' if 'authentication' in line.lower() else 'ok' if ('✔' in line or 'Connected' in line) else 'error'
            if txt and 'metricool' not in out: out['metricool'] = 'missing'
        except Exception:
            pass
    _CONN.update(t=time.time(), v=out)
    return out


def photos_check(s):
    import subprocess
    today = time.strftime('%Y-%m-%d')
    try:
        r = subprocess.run(['bash', os.path.join(KIT, 'scripts', 'camera-roll.sh'), '--count', today], capture_output=True, text=True, timeout=90)
        txt = (r.stdout.strip().splitlines() or [''])[-1]
        ok = r.returncode == 0 and 'videos' in txt
        msg = f'Connected. {txt} from today.' if ok else 'No access yet: ' + (r.stderr.strip().splitlines() or ['Photos said no'])[-1][:160]
    except subprocess.TimeoutExpired:
        ok, msg = False, 'Photos took too long to answer. Open Photos once, then try again.'
    s['settings']['photos'] = {'ok': ok, 'msg': msg, 't': now()}
    return ok


def studio_port():
    """Connor's studio is 4747. Any other reel folder uses its own (brand.json "studioPort", else 4752), and never
    borrows a studio that is serving a different folder: the ping says which folder it serves."""
    if REEL == os.path.realpath(os.path.expanduser('~/reel-machine')): return 4747
    return int(brand().get('studioPort', 4752))


def _studio_home(port):
    import urllib.request
    try: d = json.loads(urllib.request.urlopen(f'http://127.0.0.1:{port}/api/ping', timeout=1).read())
    except Exception: return None          # free port
    return d.get('home', '?') if d.get('studio') else '?'   # '?' = taken by something else (or an older studio)


def ensure_studio():
    """Start this folder's CrushReel Studio (the editor with the timeline) if it isn't running, so the pipeline can open
    a reel in it. If the usual port is taken by another folder's studio, use the next free port instead."""
    import subprocess
    mine = os.path.basename(REEL); port = studio_port()
    if port == 4747 and _studio_home(4747) is not None: return {'url': 'http://127.0.0.1:4747/'}   # Connor's, as before
    for p in range(port, port + 20):
        h = _studio_home(p)
        if h == mine: return {'url': f'http://127.0.0.1:{p}/'}
        if h is None: port = p; break
    kit = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(os.path.join(REEL, '.studio'), exist_ok=True)
    subprocess.Popen(['python3', '-I', os.path.join(kit, 'studio', 'server.py'), str(port)], env={**os.environ, 'REEL_HOME': REEL},
                     stdout=open(os.path.join(REEL, '.studio', 'server.log'), 'a'), stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(20):
        if _studio_home(port) == mine: break
        time.sleep(0.25)
    return {'url': f'http://127.0.0.1:{port}/'}


def stats_page():
    """The optional stats page at /stats: rebuild it with REEL/stats/make_stats.py when there is one, then return its bytes (None if none)."""
    import subprocess
    d = os.path.join(REEL, 'stats')
    mk = os.path.join(d, 'make_stats.py')   # a reel folder's own builder (Barley's), else the kit's CrushFishing one
    if not os.path.isfile(mk) and REEL == os.path.realpath(os.path.expanduser('~/reel-machine')):
        mk = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'stats', 'make_stats.py')
    if os.path.isfile(mk):
        os.makedirs(d, exist_ok=True)
        subprocess.run([sys.executable, '-I', mk], cwd=d, capture_output=True, timeout=30)
    p = os.path.join(d, 'index.html')
    return open(p, 'rb').read() if os.path.isfile(p) else None


# ===== Insights <-> Trial Reels: which posted reel a new video was made from, and where that video is now =====
def _stats():
    try: return json.load(open(os.path.join(REEL, 'stats', 'stats.json')))
    except (FileNotFoundError, ValueError): return {}


def prefix(ig):   # file names can't safely start with - or _, and some Instagram ids do
    return ig if ig[:1].isalnum() else 'ig' + ig


def source_of(r, ids):
    """The original reel's Instagram id: set by hand (pipeline.py link), else the start of the file name (<id>-hook-v1)."""
    if r.get('source'): return r['source']
    return next((i for i in sorted(ids, key=len, reverse=True) if r['id'].startswith(prefix(i) + '-')), None)


def link(s, rid, ig):
    m = re.search(r'/(?:reel|p)/([\w-]+)', ig); ig = m[1] if m else ig
    if not re.fullmatch(r'[\w-]{5,40}', ig): raise ValueError('give the original reel\'s Instagram id or link')
    s['reels'][rid]['source'] = ig; log(s, rid, 'Linked to its original reel')


def sources():
    """{instagram id: {views, caption, img}} for every original: the Insights numbers, with brand.json's own on top."""
    out = {}
    for x in _stats().get('reels', []):
        out[x['id']] = {'views': x.get('views', 0), 'caption': x.get('caption', '')}
        if os.path.isfile(os.path.join(REEL, 'stats', 'thumbs', x['id'] + '.jpg')): out[x['id']]['img'] = f'/stats/thumbs/{x["id"]}.jpg'
    for i, x in brand().get('sources', {}).items(): out[i] = {**out.get(i, {}), **{k: v for k, v in x.items() if v not in ('', None)}}
    return out


def links(s=None):
    """{instagram id: where its new version is}, for the Insights page. cls colors the chip; reel is the exact video to open."""
    s = s or load(); st = _stats(); ids = [x['id'] for x in st.get('reels', [])]; out, best = {}, {}
    for r in s['reels'].values():
        if r['stage'] == 'replaced': continue
        i = source_of(r, ids); key = (r['stage'] != 'rejected', r.get('made', 0))   # newest wins; a skipped one only counts if it's all there is
        if i and (i not in best or key > best[i][0]): best[i] = (key, r)
    ed = set(saved_sessions()) if best else set()
    for i, (_, r) in best.items():
        T = list(r.get('targets', {}).values()); on = [t['status'] for t in T]; stage = r['stage']
        d = {'reel': r['id'], 'editor': r['id'] in ed}
        soon = min((t['slot'] for t in T if t.get('slot') and t['status'] in LIVE), default=None)
        if stage == 'review': d.update(cls='make', label='Ready to watch')
        elif stage == 'editing': d.update(cls='make', label='Being edited')
        elif stage == 'rejected': d.update(cls='no', label='You passed on the remake')
        elif 'posted' in on or r['posts']: d.update(cls='posted', label='Posted, more scheduled' if 'scheduled' in on else 'Posted')
        elif 'scheduled' in on: d.update(cls='rot', label='Scheduled')
        elif 'approved' in on: d.update(cls='rot', label='Approved, not in Metricool yet')
        else: d.update(cls='rot', label='Waiting for your schedule yes')
        if soon and stage == 'queue': d['slot'] = soon
        v = sum(latest(p).get('views', 0) for p in r['posts'])
        if v: d['views'] = v
        out[i] = d
    names = {j['name'] for j in making() if not j['done'] and now() - j['last'] < 300 and j['name'] not in s['reels']}
    for i in ids:   # the robots are on it right now
        j = next((x for x in names if x.startswith(prefix(i) + '-')), None)
        if j: out[i] = {'cls': 'make', 'label': 'Being made now', 'making': True}
    try: asked = open(os.path.join(REEL, '.studio', 'asked.log')).read().splitlines()[-400:]
    except FileNotFoundError: asked = []
    for ln in asked:   # Re-edit was pressed; if nothing came of it in a day, the button comes back
        try: e = json.loads(ln); m = re.search(r'Remake my Instagram reel \S*/reel/([\w-]+)/', e['text'])
        except (ValueError, KeyError, TypeError): continue
        if m and m[1] in ids and m[1] not in out and now() - e.get('t', 0) < 86400: out[m[1]] = {'cls': 'make', 'label': 'Re-edit started', 'making': True}
    for i in st.get('reposted', []): out[i] = {**out.get(i, {}), 'cls': 'no', 'label': 'Reposted before'} if out.get(i, {}).get('cls', 'no') == 'no' else out[i]
    return out


def insights(s=None):
    """What the open Insights page asks for every few seconds. "stamp" changes when the numbers do."""
    try: stamp = os.path.getmtime(os.path.join(REEL, 'stats', 'stats.json'))
    except OSError: stamp = 0
    return {'links': links(s), 'stamp': stamp}


REMAKE = ("Remake my Instagram reel {url} (\"{caption}\", {views} views) as a new trial reel with /crushreel. Find my ORIGINAL raw clip "
          "for it in my camera roll (never use a download from Instagram). Keep the edit close to the original and give it a hook lightly "
          "reworded from the original reel's hook, in my hook look. Name it {name} (that exact start is how my Insights page knows which reel it came from), "
          "and render it so it shows up on my CrushReel page in Review. "
          "Don't schedule or post anything without my yes.") if REEL == os.path.realpath(os.path.expanduser('~/reel-machine')) else ''


def remake(rid):
    """The stats page's re-edit button: start Claude Code on brand.json page.remakePrompt for one posted reel.
    The prompt template may use {id}, {name}, {url}, {caption} and {views}, filled from REEL/stats/stats.json."""
    rid = str(rid)
    if not re.fullmatch(r'[\w-]{5,40}', rid): raise ValueError('which reel?')
    tpl = (brand().get('page') or {}).get('remakePrompt') or REMAKE
    if not tpl: raise ValueError('No remake prompt is set up in brand.json yet.')
    try: r = next((x for x in json.load(open(os.path.join(REEL, 'stats', 'stats.json')))['reels'] if x['id'] == rid), {})
    except Exception: r = {}
    text = tpl.format(id=rid, name=prefix(rid) + '-hook', url=f'https://www.instagram.com/reel/{rid}/', caption=' '.join(str(r.get('caption', '')).split())[:120], views=f"{r.get('views', 0):,}")
    return ask_terminal(text, slash=False)


def ask_terminal(text, slash=True):
    """The Make button: open a Terminal window and start Claude Code on Connor's own words, so he never copies or pastes.
    The words go in as one quoted argument (shell) and as an argv item (AppleScript), so nothing in them can run as a command."""
    import shlex, subprocess
    text = ' '.join(str(text).split())[:1000]
    if not text: raise ValueError('say what to make first')
    os.makedirs(os.path.join(REEL, '.studio'), exist_ok=True)
    # Terminal cuts long typed commands short, so the words go in a file and the command only reads it
    ask = os.path.join(REEL, '.studio', f'ask-{int(time.time() * 1000)}.txt')
    with open(ask, 'w') as f: f.write(("/crushreel " if slash else "") + text)
    cmd = f'cd {shlex.quote(REEL)} && claude "$(cat {shlex.quote(ask)})"'
    with open(os.path.join(REEL, '.studio', 'asked.log'), 'a') as f: f.write(json.dumps({'t': now(), 'text': text}) + '\n')
    if os.environ.get('CRUSH_DRYRUN'): return {'ok': True, 'cmd': cmd, 'dry': True}
    r = subprocess.run(['osascript', '-e', 'on run argv', '-e', 'tell application "Terminal"', '-e', 'activate', '-e',
                        'do script (item 1 of argv)', '-e', 'end tell', '-e', 'end run', cmd], capture_output=True, text=True, timeout=20)
    if r.returncode: raise ValueError('Could not open Terminal. Your Mac may ask once to let it: click OK, then press the button again.')
    return {'ok': True}


def saved_sessions():
    try:
        import sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
        import sessions; return sessions.names()
    except Exception:
        return []


def public(s):
    out = []; orig = sources(); used = {}
    for r in s['reels'].values():
        x = dict(r); i = source_of(r, orig); tot, per = {}, {}
        for p in r['posts']:
            for k, v in latest(p).items():
                if k == 't': continue
                tot[k] = tot.get(k, 0) + v
                per.setdefault(p['platform'], {}); per[p['platform']][k] = per[p['platform']].get(k, 0) + v
            per.setdefault(p['platform'], {}).setdefault('n', 0); per[p['platform']]['n'] += 1
        if i in orig: x['source'] = i; used[i] = orig[i]
        x['totals'] = tot; x['per'] = per; x['nposts'] = len(r['posts'])
        out.append(x)
    return {'settings': s['settings'], 'progress': progress(s), 'reels': out, 'log': s['log'][-80:], 'slots': upcoming_slots(s['settings'], 12),
            'platforms': {k: v[0] for k, v in PLATFORMS.items()}, 'making': making(), 'sources': {**brand().get('sources', {}), **used}, 'sessions': saved_sessions(), 'studio': ensure_studio()['url'], 'now': now()}
