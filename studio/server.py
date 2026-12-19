"""CrushReel Studio server: shows the robots' live work in the browser.
Runs only on this Mac (127.0.0.1). Usage: server.py [port]"""
import json, os, re, sys, time, mimetypes, secrets
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote

REEL = os.path.realpath(os.environ.get('REEL_HOME', os.path.expanduser('~/reel-machine')))
HERE = os.path.dirname(os.path.abspath(__file__))
EVENTS = f'{REEL}/.studio/events.jsonl'
MEDIA_DIRS = ('work', 'out', 'hooks')
NOTES = f'{REEL}/.studio/notes'
TOKEN = secrets.token_hex(16)  # only the studio page knows this, so other websites can't send notes
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'scripts')); from ev import emit


def lines_for(clip):
    p = f'{REEL}/captions/{os.path.basename(clip)}.lines.txt'
    out = []
    if os.path.exists(p):
        for ln in open(p):
            m = re.match(r'L(\d+)\s+([\d.]+)\s+([\d.]+)\s+(.*)', ln)
            if m: out.append({'id': int(m[1]), 'in': float(m[2]), 'out': float(m[3]), 'text': m[4].strip()})
    return out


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
            return self.send(200, open(f'{HERE}/index.html', 'rb').read().replace(b'__TOKEN__', TOKEN.encode()), 'text/html; charset=utf-8')
        if u.path == '/api/ping': return self.send(200, '{"ok":true}')
        if u.path == '/api/lines': return self.send(200, json.dumps(lines_for(q.get('clip', [''])[0])))
        if u.path == '/api/events': return self.stream()
        if u.path.startswith('/media/'): return self.media(unquote(u.path[7:]))
        self.send(404, '{"error":"not found"}')

    def do_POST(self):
        u = urlparse(self.path)
        ok_origin = self.headers.get('Origin') in (None, f'http://127.0.0.1:{self.server.server_port}', f'http://localhost:{self.server.server_port}')
        if u.path != '/api/notes' or self.headers.get('X-Studio-Token') != TOKEN or not ok_origin:
            return self.send(403, '{"error":"forbidden"}')
        try:
            n = int(self.headers.get('Content-Length', 0))
            if n > 100000: return self.send(413, '{"error":"too big"}')
            d = json.loads(self.rfile.read(n))
            notes = [{'text': str(x.get('text', ''))[:2000].strip(), 'at': x.get('at'), 'clip': x.get('clip'), 'src': str(x.get('src') or '')[:80], 'src_at': x.get('src_at')}
                     for x in d.get('notes', [])[:50] if str(x.get('text', '')).strip()]
        except Exception:
            return self.send(400, '{"error":"bad notes"}')
        if not notes: return self.send(400, '{"error":"no notes"}')
        os.makedirs(NOTES, exist_ok=True)
        tmp = f'{NOTES}/.pending.tmp'
        json.dump({'project': d.get('project'), 'notes': notes, 'sent': time.time()}, open(tmp, 'w'), indent=1)
        os.replace(tmp, f'{NOTES}/pending.json')
        emit('connor', 'notes', f'Sent {len(notes)} note' + ('s' if len(notes) > 1 else '') + ' for the next version', notes=notes)
        self.send(200, json.dumps({'ok': True, 'count': len(notes)}))

    def stream(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream'); self.send_header('Cache-Control', 'no-store'); self.end_headers()
        pos = 0; last = time.time()
        try:
            while True:
                size = os.path.getsize(EVENTS) if os.path.exists(EVENTS) else 0
                if size < pos:  # feed was cleared: start over
                    pos = 0; self.wfile.write(b'event: reset\ndata: {}\n\n')
                if size > pos:
                    with open(EVENTS, 'rb') as f:
                        f.seek(pos); chunk = f.read(size - pos)
                    keep = chunk.rfind(b'\n') + 1; pos += keep
                    for ln in chunk[:keep].splitlines():
                        if ln.strip(): self.wfile.write(b'data: ' + ln + b'\n\n')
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
        if rng and (m := re.match(r'bytes=(\d*)-(\d*)', rng)):
            if m[1]: start = int(m[1])
            if m[2]: end = min(int(m[2]), size - 1)
            elif not m[1]: start = max(0, size - int(m[2] or 0))
        end = min(end, start + 8 * 1024 * 1024 - 1)  # send video in 8 MB pieces
        self.send_response(206 if rng else 200)
        self.send_header('Content-Type', ctype); self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(end - start + 1)); self.send_header('Cache-Control', 'no-store')
        if rng: self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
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
