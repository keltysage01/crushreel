"""CrushReel Content Generator: the pipeline page (review > edits > queue > posted > results).
Runs only on this Mac (127.0.0.1). State lives in ~/reel-machine/pipeline/state.json.
Usage: server.py [port]   (default 4748)"""
import json, os, re, sys, time, secrets, mimetypes, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, unquote

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import store  # noqa: E402

TOKEN = secrets.token_hex(16)   # only the pipeline page knows it, so other websites can't change anything
MEDIA_DIRS = ('out',)
LOCK = threading.Lock()


CONN_BUSY = threading.Event()
def refresh_connectors():
    """Ask Claude Code which connectors are signed in (slow), then save whether Metricool is there. Runs in the background."""
    if CONN_BUSY.is_set(): return
    CONN_BUSY.set()
    def run():
        try:
            store._CONN['t'] = 0; live = store.connectors()
            if 'metricool' in live:
                with LOCK:
                    t = store.load(); on = live['metricool'] == 'ok'
                    if bool((t['settings'].get('metricool') or {}).get('connected')) != on: store.set_metricool(t, on); store.save(t)
        finally:
            CONN_BUSY.clear()
    threading.Thread(target=run, daemon=True).start()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, body, ctype='application/json'):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(code); self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(b))); self.send_header('Cache-Control', 'no-store'); self.end_headers()
        self.wfile.write(b)

    def allowed(self):
        port = self.server.server_port
        return (self.headers.get('Origin') in (None, f'http://127.0.0.1:{port}', f'http://localhost:{port}')
                and self.headers.get('X-Pipe-Token') == TOKEN)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ('/', '/index.html'):
            page = open(f'{HERE}/index.html', 'rb').read().replace(b'__TOKEN__', TOKEN.encode())
            page = page.replace(b'/*__BRAND__*/', ('Object.assign(SETTINGS, ' + json.dumps(store.brand().get('page', {})).replace('</', '<\\/') + ');').encode())
            return self.send(200, page, 'text/html; charset=utf-8')
        if u.path == '/api/ping': return self.send(200, '{"ok":true}')
        if u.path == '/api/state':
            if not self.allowed(): return self.send(403, '{"error":"forbidden"}')
            with LOCK: s = store.sync()
            return self.send(200, json.dumps(store.public(s)))
        if u.path == '/api/insights':   # the open Insights page keeps itself up to date with this
            if not self.allowed(): return self.send(403, '{"error":"forbidden"}')
            with LOCK: s = store.sync()
            return self.send(200, json.dumps(store.insights(s)))
        if u.path.startswith('/media/'): return self.media(unquote(u.path[7:]))
        if u.path == '/stats':   # so the page's relative thumbs/ links resolve under /stats/
            self.send_response(301); self.send_header('Location', '/stats/'); self.send_header('Content-Length', '0'); self.end_headers(); return
        if u.path == '/stats/':   # optional stats page: REEL/stats/index.html, rebuilt by REEL/stats/make_stats.py
            page = store.stats_page()
            if page is None: return self.send(404, '{"error":"no stats page yet"}')
            return self.send(200, page.replace(b'__TOKEN__', TOKEN.encode()), 'text/html; charset=utf-8')
        if u.path.startswith('/stats/thumbs/'):
            f = os.path.basename(unquote(u.path[14:])); p = os.path.join(store.REEL, 'stats', 'thumbs', f)
            if not re.fullmatch(r'[\w.-]+\.jpg', f) or not os.path.isfile(p): return self.send(404, '{"error":"not found"}')
            return self.send(200, open(p, 'rb').read(), 'image/jpeg')
        self.send(404, '{"error":"not found"}')

    def do_POST(self):
        u = urlparse(self.path)
        if not u.path.startswith('/api/') or not self.allowed(): return self.send(403, '{"error":"forbidden"}')
        try:
            n = int(self.headers.get('Content-Length', 0))
            if n > 200000: return self.send(413, '{"error":"too big"}')
            d = json.loads(self.rfile.read(n) or b'{}')
        except Exception:
            return self.send(400, '{"error":"bad request"}')
        act = u.path[5:]
        if act in ('setup', 'photos', 'setupdone'):   # the welcome checklist (slow checks run outside the lock)
            if act == 'photos':
                with LOCK: s = store.load()
                store.photos_check(s)
                with LOCK: t = store.load(); t['settings']['photos'] = s['settings']['photos']; store.save(t)
            if act == 'setupdone':
                with LOCK: t = store.load(); t['settings']['setupDone'] = time.time(); store.save(t)
            if act == 'setup' and d.get('studio'): store.ensure_studio()
            refresh_connectors()
            with LOCK: s = store.load()
            checks = store.setup_checks(s)
            for c in checks:
                if c['id'] == 'metricool' and not c['ok'] and CONN_BUSY.is_set(): c['msg'] = 'Checking with Claude Code now. This can take up to a minute.'
            return self.send(200, json.dumps({'checks': checks, 'done': s['settings'].get('setupDone')}))
        try:
            with LOCK:
                s = store.load()
                rid = d.get('id')
                if act == 'decide': store.decide(s, rid, d['choice'], str(d.get('note', ''))[:2000])
                elif act == 'targets': store.set_targets(s, rid, list(d.get('platforms', [])))
                elif act == 'approve': store.approve(s, [x for x in d.get('ids', []) if x in s['reels']])
                elif act == 'deny': store.deny(s, rid, d.get('platform'))
                elif act == 'restore': store.move(s, rid, 'review', 'Brought back from the reject pile')
                elif act == 'unedit': store.move(s, rid, 'review', 'Back to review without changes')
                elif act == 'repost': store.repost(s, rid, d.get('platforms'))
                elif act == 'rerender': store.rerender(s, rid, str(d.get('note', ''))[:2000])
                elif act == 'settings': store.set_settings(s, d)
                elif act == 'slot': store.set_slot(s, rid, str(d.get('platform', '')), str(d.get('at', '')))
                elif act == 'reorder': store.reorder(s, d['ids'])
                elif act == 'studio': return self.send(200, json.dumps(store.ensure_studio()))
                elif act == 'remake': return self.send(200, json.dumps(store.remake(d.get('id', ''))))
                elif act == 'make': return self.send(200, json.dumps(store.ask_terminal(d.get('text', ''))))
                elif act == 'posted': store.record_post(s, rid, 'mine', str(d.get('url', ''))[:500])
                else: return self.send(404, '{"error":"unknown action"}')
                store.save(s)
                s = store.sync()
            return self.send(200, json.dumps(store.public(s)))
        except (KeyError, ValueError) as e:
            return self.send(400, json.dumps({'error': str(e)}))

    def media(self, rel):
        p = os.path.realpath(os.path.join(store.REEL, rel))
        if not any(p.startswith(os.path.join(store.REEL, d) + os.sep) for d in MEDIA_DIRS) or not os.path.isfile(p):
            return self.send(404, '{"error":"not found"}')
        size = os.path.getsize(p); ctype = mimetypes.guess_type(p)[0] or 'application/octet-stream'
        rng = self.headers.get('Range'); start, end = 0, size - 1
        if rng:
            m = re.match(r'bytes=(\d*)-(\d*)$', rng.strip())
            if not m: rng = None
            else:
                if m[1]:
                    start = int(m[1]); end = min(int(m[2]), size - 1) if m[2] else size - 1
                elif m[2]:
                    start = max(0, size - int(m[2]))
                if start >= size or start > end:
                    self.send_response(416); self.send_header('Content-Range', f'bytes */{size}'); self.send_header('Content-Length', '0'); self.end_headers(); return
                end = min(end, start + 8 * 1024 * 1024 - 1)   # range replies come in 8 MB pieces; a plain GET gets the whole file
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
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 4748
    with LOCK: store.sync()
    print(f'CrushReel Trial Reels on http://127.0.0.1:{port}')
    ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
