"""Saved studio sessions, so any reel can be opened in CrushReel Studio again (timeline, transcript, notes).

The live feed (~/reel-machine/.studio/events.jsonl) is cleared when a new session starts. Before that, `archive()`
copies each reel's part of it to ~/reel-machine/.studio/sessions/<reel>.jsonl: from the start of its session up to
the robots' last step for that version (the next version's plan starts the next part).
CLI: sessions.py archive   |   sessions.py list"""
import json, os, re, sys

REEL = os.path.realpath(os.environ.get('REEL_HOME', os.path.expanduser('~/reel-machine')))
EVENTS = os.path.join(REEL, '.studio', 'events.jsonl')
DIR = os.path.join(REEL, '.studio', 'sessions')
SAFE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,120}$')


def split(lines):
    """{reel name: [lines]} for every version that has a plan in this feed."""
    out, sess, names, ends = {}, [], [], {}
    def close():
        for n in names: out[n] = sess[:ends.get(n, len(sess))]
    for ln in lines:
        try: e = json.loads(ln)
        except ValueError: continue
        d = e.get('data') or {}
        if d.get('session') and sess: close(); sess, names, ends = [], [], {}
        if e.get('kind') == 'plan' and d.get('name') and SAFE.match(str(d['name'])):
            if names and names[-1] != d['name']: ends[names[-1]] = len(sess)   # the previous version ends where this plan starts
            if d['name'] not in names: names.append(d['name'])
        sess.append(ln)
    if sess: close()
    return out


def read_live():
    try: return [l for l in open(EVENTS).read().splitlines() if l.strip()]
    except FileNotFoundError: return []


def archive():
    os.makedirs(DIR, exist_ok=True); n = 0
    for name, lines in split(read_live()).items():
        tmp = os.path.join(DIR, '.' + name + '.tmp')
        open(tmp, 'w').write('\n'.join(lines) + '\n'); os.replace(tmp, os.path.join(DIR, name + '.jsonl')); n += 1
    return n


def load(name):
    """The lines for one reel: from the live feed if it's there (newest), else from the archive."""
    if not SAFE.match(name or ''): return None
    live = split(read_live())
    if name in live: return live[name]
    p = os.path.join(DIR, name + '.jsonl')
    return [l for l in open(p).read().splitlines() if l.strip()] if os.path.exists(p) else None


def names():
    saved = {f[:-6] for f in os.listdir(DIR) if f.endswith('.jsonl')} if os.path.isdir(DIR) else set()
    return sorted(saved | set(split(read_live())))


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'list'
    if cmd == 'archive': print('saved', archive(), 'reel session(s)')
    else: print('\n'.join(names()) or 'no sessions yet')
