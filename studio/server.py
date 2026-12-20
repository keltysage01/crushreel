"""CrushReel Studio server: shows the robots' live work in the browser.
Runs only on this Mac (127.0.0.1). Usage: server.py [port]"""
import html, json, math, os, re, sys, time, mimetypes, secrets, subprocess, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote

REEL = os.path.realpath(os.environ.get('REEL_HOME', os.path.expanduser('~/reel-machine')))
HERE = os.path.dirname(os.path.abspath(__file__))
EVENTS = f'{REEL}/.studio/events.jsonl'
MEDIA_DIRS = ('work', 'out', 'hooks')
NOTES = f'{REEL}/.studio/notes'
TOKEN = secrets.token_hex(16)  # only the studio page knows this, so other websites can't send notes
KIT = os.path.dirname(HERE)
OUT = os.path.join(REEL, 'out')
sys.path.insert(0, os.path.join(KIT, 'scripts')); from ev import emit
import sessions
_health = {'t': 0, 'data': None}
_notes_lock = threading.Lock()      # two Sends at once must not overwrite each other
_airdrop = {'proc': None, 'lock': threading.Lock()}   # only one AirDrop window at a time


def health():
    """Run setup-check.sh (read-only checks) and turn its OK/MISSING lines into lights. Cached 20 s."""
    if _health['data'] and time.time() - _health['t'] < 20: return _health['data']
    items = []
    try:
        r = subprocess.run(['bash', os.path.join(KIT, 'scripts', 'setup-check.sh')], capture_output=True, text=True, timeout=40)
        for ln in r.stdout.splitlines():
            m = re.match(r'(OK|MISSING)\s+(.+?)(?:\s+->\s+(.*))?$', ln.strip())
            if m: items.append({'name': m[2].strip(), 'ok': m[1] == 'OK', 'fix': (m[3] or '').strip()})
    except Exception as e:
        items.append({'name': 'setup check', 'ok': False, 'fix': f'could not run setup-check.sh ({e.__class__.__name__})'})
    _health.update(t=time.time(), data=items)
    return items


def out_file(rel):
    """Only files inside ~/reel-machine/out are allowed."""
    p = os.path.realpath(os.path.join(REEL, str(rel or '')))
    return p if p.startswith(OUT + os.sep) and os.path.isfile(p) else None


AIRDROP_JXA = '''
ObjC.import('AppKit');
function run(argv) {
  $.NSApplication.sharedApplication.setActivationPolicy($.NSApplicationActivationPolicyAccessory);
  var svc = $.NSSharingService.sharingServiceNamed($.NSSharingServiceNameSendViaAirDrop);
  var items = $([$.NSURL.fileURLWithPath(argv[0])]);
  if (!svc.canPerformWithItems(items)) return 'no';
  $.NSApplication.sharedApplication.activateIgnoringOtherApps(true);
  svc.performWithItems(items);
  $.NSRunLoop.currentRunLoop.runUntilDate($.NSDate.dateWithTimeIntervalSinceNow(180));
  return 'ok';
}'''


def num(v, whole=False):
    """A note's time or clip number: a real number, or None (so wait-notes.sh can always print it)."""
    if isinstance(v, bool): return None
    try: f = float(v)
    except (TypeError, ValueError): return None
    if not math.isfinite(f) or f < 0: return None
    return int(f) if whole else round(f, 2)


def lines_for(clip):
    p = f'{REEL}/captions/{os.path.basename(clip)}.lines.txt'
    out = []
    if os.path.exists(p):
        for ln in open(p):
            m = re.match(r'L(\d+)\s+([\d.]+)\s+([\d.]+)\s+(.*)', ln)
            if m: out.append({'id': int(m[1]), 'in': float(m[2]), 'out': float(m[3]), 'text': m[4].strip()})
    return out



def branded(page):
    """A folder's own editor look: "studio" in <REEL_HOME>/pipeline/brand.json (title, logo, theme, robots, labels, fonts)
    is merged over the SETTINGS in index.html. Connor's folder has none, so his CrushReel editor stays as it is."""
    try: b = json.load(open(f'{REEL}/pipeline/brand.json')).get('studio')
    except Exception: b = None
    if not b: return page
    for a, z in (b.get('colorSwap') or {}).items(): page = page.replace(a.encode(), z.encode())   # hard-coded CSS colors
    if b.get('pageTitle'): page = page.replace(b'<title>CrushReel Editor</title>', ('<title>' + html.escape(b['pageTitle']) + '</title>').encode())
    if b.get('fontsCss'): page = page.replace(b'</head>', ('<link rel="stylesheet" href="' + html.escape(b['fontsCss']) + '"></head>').encode(), 1)
    js = ('(function m(t,s){for(const k in s){if(s[k]&&typeof s[k]==="object"&&!Array.isArray(s[k])&&t[k]&&typeof t[k]==="object")m(t[k],s[k]);else t[k]=s[k];}})(SETTINGS,'
          + json.dumps(b).replace('</', '<\\/') + ');')
    return page.replace(b'/*__STUDIO_BRAND__*/', js.encode(), 1)

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, body, ctype='application/json'):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(code); self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(b))); self.send_header('Cache-Control', 'no-store'); self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path in ('/', '/index.html'):
            return self.send(200, branded(open(f'{HERE}/index.html', 'rb').read().replace(b'__TOKEN__', TOKEN.encode())), 'text/html; charset=utf-8')
        if u.path == '/api/ping': return self.send(200, json.dumps({'ok': True, 'studio': True, 'home': os.path.basename(REEL)}))
        if u.path in ('/api/health', '/api/fileinfo'):
            if not self.allowed(): return self.send(403, '{"error":"forbidden"}')
            if u.path == '/api/health': return self.send(200, json.dumps(health()))
            p = out_file(q.get('path', [''])[0])
            if not p: return self.send(404, '{"error":"not found"}')
            return self.send(200, json.dumps({'size': os.path.getsize(p), 'name': os.path.basename(p), 'folder': OUT}))
        if u.path == '/api/lines': return self.send(200, json.dumps(lines_for(q.get('clip', [''])[0])))
        if u.path == '/api/events':
            name = q.get('session', [''])[0]
            return self.stream_saved(name) if name else self.stream()
        if u.path == '/api/sessions': return self.send(200, json.dumps(sessions.names()))
        if u.path == '/api/learned':   # how many of Connor's own notes have become rules (rules.md lines that start with a date)
            try: n = sum(1 for l in open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'rules.md')) if re.match(r'\s*-\s*20\d\d-\d\d-\d\d', l))
            except OSError: n = 0
            return self.send(200, json.dumps({'learned': n}))
        if u.path.startswith('/media/'): return self.media(unquote(u.path[7:]))
        self.send(404, '{"error":"not found"}')

    def do_POST(self):
        u = urlparse(self.path)
        if u.path not in ('/api/notes', '/api/reveal', '/api/airdrop', '/api/copy') or not self.allowed():
            return self.send(403, '{"error":"forbidden"}')
        if u.path != '/api/notes': return self.file_action(u.path[5:])
        try:
            n = int(self.headers.get('Content-Length', 0))
            if n > 100000: return self.send(413, '{"error":"too big"}')
            d = json.loads(self.rfile.read(n))
            notes = [{'text': str(x.get('text', ''))[:2000].strip(), 'at': num(x.get('at')), 'clip': num(x.get('clip'), True), 'src': str(x.get('src') or '')[:80], 'src_at': num(x.get('src_at')), 'end': num(x.get('end')), 'end_clip': num(x.get('end_clip'), True)}
                     for x in d.get('notes', [])[:50] if isinstance(x, dict) and str(x.get('text', '')).strip()]
        except Exception:
            return self.send(400, '{"error":"bad notes"}')
        if not notes: return self.send(400, '{"error":"no notes"}')
        os.makedirs(NOTES, exist_ok=True)
        pending, tmp, waiting = f'{NOTES}/pending.json', f'{NOTES}/.pending.tmp', []
        project = str(d.get('project'))[:200] if d.get('project') is not None else None
        with _notes_lock:
            # notes not picked up yet by wait-notes.sh: add the new ones after them instead of overwriting
            try:
                old = json.load(open(pending))
                waiting = [x for x in old.get('notes', []) if isinstance(x, dict)]
                project = project or old.get('project')
            except FileNotFoundError: pass
            except Exception: waiting = []
            with open(tmp, 'w') as f:
                json.dump({'project': project, 'notes': (waiting + notes)[:200], 'sent': time.time()}, f, indent=1)
            os.replace(tmp, pending)
        msg = f'Sent {len(notes)} note' + ('s' if len(notes) > 1 else '') + ' for the next version'
        if waiting: msg += f' (added to the {len(waiting)} already waiting)'
        emit('connor', 'notes', msg, notes=notes)
        self.send(200, json.dumps({'ok': True, 'count': len(notes), 'added': bool(waiting), 'total': len(waiting) + len(notes)}))

    def allowed(self):
        ok_origin = self.headers.get('Origin') in (None, f'http://127.0.0.1:{self.server.server_port}', f'http://localhost:{self.server.server_port}')
        return ok_origin and self.headers.get('X-Studio-Token') == TOKEN

    def file_action(self, act):
        """Open in Finder, AirDrop or copy the path of a finished reel (only files in ~/reel-machine/out)."""
        try:
            n = int(self.headers.get('Content-Length', 0))
            d = json.loads(self.rfile.read(min(n, 10000)) or b'{}')
        except Exception:
            return self.send(400, '{"error":"bad request"}')
        p = out_file(d.get('path'))
        if not p: return self.send(404, '{"error":"only finished reels in ~/reel-machine/out"}')
        try:
            if act == 'reveal':
                subprocess.run(['open', '-R', p], timeout=10)
            elif act == 'copy':
                subprocess.run(['pbcopy'], input=p, text=True, timeout=5)
            elif act == 'airdrop':
                with _airdrop['lock']:   # close the last AirDrop window first, so old ones don't pile up for 180 s each
                    old = _airdrop['proc']
                    if old and old.poll() is None:
                        old.kill()
                        try: old.wait(timeout=2)
                        except subprocess.TimeoutExpired: pass
                    pr = _airdrop['proc'] = subprocess.Popen(['osascript', '-l', 'JavaScript', '-e', AIRDROP_JXA, p], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
                try:
                    out = pr.communicate(timeout=1.5)[0].strip()   # 'no' comes back at once; 'ok' keeps the AirDrop window open
                    if out != 'ok':
                        subprocess.run(['open', '-R', p], timeout=10)
                        return self.send(200, json.dumps({'ok': True, 'fallback': True}))
                except subprocess.TimeoutExpired:
                    pass   # still running = the AirDrop window is open
        except Exception as e:
            return self.send(500, json.dumps({'error': e.__class__.__name__}))
        self.send(200, json.dumps({'ok': True, 'path': p}))

    def stream_saved(self, name):
        """One reel's saved session (scripts/sessions.py), sent once from the start, so the studio can show it again."""
        lines = sessions.load(name)
        if lines is None: return self.send(404, '{"error":"no saved session for that reel"}')
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream'); self.send_header('Cache-Control', 'no-store'); self.end_headers()
        try:
            self.wfile.write(b'event: reset\ndata: {}\n\n')
            for k, ln in enumerate(lines): self.wfile.write(b'id: s%d\ndata: ' % k + ln.strip().encode() + b'\n\n')
            self.wfile.flush()
            while True: time.sleep(15); self.wfile.write(b': ping\n\n'); self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def stream(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream'); self.send_header('Cache-Control', 'no-store'); self.end_headers()
        # each event's id is its byte offset in events.jsonl. A reconnect (Mac sleep, blip, server restart) sends
        # Last-Event-ID, so we carry on from there. A new page, or a feed that was cleared, starts with a reset.
        size = os.path.getsize(EVENTS) if os.path.exists(EVENTS) else 0
        try: pos = int(self.headers.get('Last-Event-ID') or -1)
        except ValueError: pos = -1
        last = time.time()
        try:
            if not 0 <= pos <= size:
                pos = 0; self.wfile.write(b'event: reset\ndata: {}\n\n'); self.wfile.flush()
            while True:
                size = os.path.getsize(EVENTS) if os.path.exists(EVENTS) else 0
                if size < pos:  # feed was cleared: start over
                    pos = 0; self.wfile.write(b'event: reset\ndata: {}\n\n')
                if size > pos:
                    with open(EVENTS, 'rb') as f:
                        f.seek(pos); chunk = f.read(size - pos)
                    keep = chunk.rfind(b'\n') + 1; at = pos; pos += keep
                    for ln in chunk[:keep].split(b'\n'):
                        at += len(ln) + 1
                        if ln.strip(): self.wfile.write(b'id: %d\ndata: ' % min(at, pos) + ln.strip() + b'\n\n')
                    self.wfile.flush(); last = time.time()
                elif time.time() - last > 15:
                    self.wfile.write(b': ping\n\n'); self.wfile.flush(); last = time.time()
                time.sleep(0.2)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def media(self, rel):
        p = os.path.realpath(os.path.join(REEL, rel))
        if not any(p.startswith(os.path.join(REEL, d) + os.sep) for d in MEDIA_DIRS) or not os.path.isfile(p):
            return self.send(404, '{"error":"not found"}')
        size = os.path.getsize(p); ctype = mimetypes.guess_type(p)[0] or 'application/octet-stream'
        rng = self.headers.get('Range'); start, end = 0, size - 1
        m = re.match(r'\s*bytes=(\d*)-(\d*)\s*$', rng or '')
        part = bool(m and (m[1] or m[2]))   # no Range (or one we can't read) = the whole file with 200
        if part:
            if m[1]: start = int(m[1]); end = min(int(m[2]), size - 1) if m[2] else size - 1
            else: start = max(0, size - int(m[2]))   # bytes=-500 = the last 500 bytes
            if start >= size or start > end:   # asks for bytes past the end
                self.send_response(416); self.send_header('Content-Range', f'bytes */{size}')
                self.send_header('Content-Length', '0'); self.end_headers(); return
            end = min(end, start + 8 * 1024 * 1024 - 1)  # send video in 8 MB pieces (range replies only)
        self.send_response(206 if part else 200)
        self.send_header('Content-Type', ctype); self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(end - start + 1)); self.send_header('Cache-Control', 'no-store')
        if part: self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.end_headers()
        try:
            with open(p, 'rb') as f:
                f.seek(start); left = end - start + 1
                while left > 0:
                    b = f.read(min(262144, left))
                    if not b: break
                    self.wfile.write(b); left -= len(b)
        except (BrokenPipeError, ConnectionResetError):
            pass


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 4747
    os.makedirs(f'{REEL}/.studio', exist_ok=True)
    print(f'CrushReel Studio on http://127.0.0.1:{port}')
    ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
