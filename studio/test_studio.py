"""Tests for the CrushReel Studio server (bugs 1 and 21-25 of the bug-fix pass).
Starts its own server on a spare port with a throwaway REEL_HOME, so Connor's real files are never touched.
Run: python3 studio/test_studio.py"""
import http.client, json, os, re, shutil, socket, stat, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
fails = []


def check(name, ok, detail=''):
    print(('PASS ' if ok else 'FAIL ') + name + (f'  ({detail})' if detail else ''))
    if not ok: fails.append(name)


def spare_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


def req(port, method, path, headers=None, body=None):
    c = http.client.HTTPConnection('127.0.0.1', port, timeout=20)
    c.request(method, path, body=body, headers=headers or {})
    r = c.getresponse(); data = r.read(); c.close()
    return r.status, dict(r.getheaders()), data


def sse(port, last_id=None, seconds=1.2):
    """Read the event stream for a moment and return its raw text."""
    s = socket.create_connection(('127.0.0.1', port), timeout=seconds)
    h = 'GET /api/events HTTP/1.1\r\nHost: 127.0.0.1\r\n' + (f'Last-Event-ID: {last_id}\r\n' if last_id is not None else '') + '\r\n'
    s.sendall(h.encode()); out = b''; end = time.time() + seconds
    try:
        while time.time() < end:
            b = s.recv(65536)
            if not b: break
            out += b
    except socket.timeout:
        pass
    s.close()
    return out.decode(errors='replace').split('\r\n\r\n', 1)[-1]


def main():
    home = tempfile.mkdtemp(prefix='studio-test-')
    for d in ('out', '.studio', 'bin'): os.makedirs(f'{home}/{d}')
    size = 20 * 1024 * 1024 + 123
    with open(f'{home}/out/test reel #1.mp4', 'wb') as f: f.write(os.urandom(size))
    events = f'{home}/.studio/events.jsonl'
    with open(events, 'w') as f:
        for k in range(3): f.write(json.dumps({'t': 1000 + k, 'who': 'prep', 'kind': 'say', 'msg': f'step {k}', 'data': {}}) + '\n')
    # a fake osascript that just stays open, like the real AirDrop window does
    fake = f'{home}/bin/osascript'
    open(fake, 'w').write('#!/bin/bash\necho $$ >> "' + home + '/airdrop-pids"\nsleep 60\n')
    os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
    port = spare_port()
    env = dict(os.environ, REEL_HOME=home, PATH=f'{home}/bin:' + os.environ.get('PATH', ''))
    srv = subprocess.Popen([sys.executable, '-I', f'{HERE}/server.py', str(port)], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for _ in range(50):
            try: req(port, 'GET', '/api/ping'); break
            except OSError: time.sleep(0.1)
        token = re.search(rb"const TOKEN = '([0-9a-f]+)'", req(port, 'GET', '/')[2])[1].decode()
        T = {'X-Studio-Token': token, 'Content-Type': 'application/json'}
        url = '/media/out/test%20reel%20%231.mp4'

        # 21: no Range = the whole file with 200
        st, h, body = req(port, 'GET', url)
        check('21 no Range: status 200', st == 200, st)
        check('21 no Range: whole file sent', len(body) == size and h.get('Content-Length') == str(size), f'{len(body)} of {size} bytes')
        st, h, body = req(port, 'GET', url, {'Range': 'bytes=0-99'})
        check('21 Range 0-99: 206 with 100 bytes', st == 206 and len(body) == 100 and h.get('Content-Range') == f'bytes 0-99/{size}', f'{st} {len(body)} {h.get("Content-Range")}')
        st, h, body = req(port, 'GET', url, {'Range': 'bytes=0-'})
        check('21 Range 0-: 206 capped at 8 MB', st == 206 and len(body) == 8 * 1024 * 1024 and h.get('Content-Range') == f'bytes 0-{8*1024*1024-1}/{size}', f'{st} {len(body)}')
        st, h, body = req(port, 'GET', url, {'Range': 'bytes=-100'})
        check('21 Range -100: last 100 bytes', st == 206 and len(body) == 100 and h.get('Content-Range') == f'bytes {size-100}-{size-1}/{size}', f'{st} {h.get("Content-Range")}')

        # 22: a Range past the end = 416 with bytes */size
        st, h, body = req(port, 'GET', url, {'Range': 'bytes=999999999-'})
        check('22 Range past the end: 416', st == 416 and h.get('Content-Range') == f'bytes */{size}', f'{st} {h.get("Content-Range")}')
        st, h, body = req(port, 'GET', url, {'Range': f'bytes={size}-'})
        check('22 Range starting at the size: 416', st == 416, st)
        st, h, body = req(port, 'GET', url, {'Range': f'bytes={size-10}-{size+5000}'})
        check('22 Range end past the end: clamped', st == 206 and len(body) == 10 and h.get('Content-Range') == f'bytes {size-10}-{size-1}/{size}', f'{st} {h.get("Content-Range")}')

        # 23: a second Send adds to the notes already waiting
        pending = f'{home}/.studio/notes/pending.json'
        st, _, b1 = req(port, 'POST', '/api/notes', T, json.dumps({'project': 'p-v1', 'notes': [{'text': 'first note', 'at': 3}]}))
        st2, _, b2 = req(port, 'POST', '/api/notes', T, json.dumps({'project': 'p-v1', 'notes': [{'text': 'second note', 'at': 9}, {'text': 'third note'}]}))
        saved = json.load(open(pending))
        texts = [n['text'] for n in saved['notes']]
        check('23 two Sends: all 3 notes kept, in order', texts == ['first note', 'second note', 'third note'], texts)
        j2 = json.loads(b2)
        check('23 second Send says it was added', st == 200 and st2 == 200 and j2.get('added') is True and j2.get('total') == 3 and json.loads(b1).get('added') is False, j2)
        os.remove(pending)

        # 24: bad at / src_at / clip become numbers or null, and wait-notes.sh can print them
        bad = [{'text': 'bad fields', 'at': 'abc', 'src_at': 'NaN', 'clip': '3x', 'src': 'IMG_1'},
               {'text': 'string numbers', 'at': '12.345', 'src_at': '1e999', 'clip': '2'},
               {'text': 'objects', 'at': {'x': 1}, 'src_at': [1], 'clip': True},
               {'text': 'negative', 'at': -5, 'src_at': 61.5, 'clip': 4.0}]
        st, _, _ = req(port, 'POST', '/api/notes', T, json.dumps({'project': 'p', 'notes': bad}))
        n = json.load(open(pending))['notes']
        got = [(x['at'], x['src_at'], x['clip']) for x in n]
        check('24 note fields saved as numbers or null', st == 200 and got == [(None, None, None), (12.35, None, 2), (None, None, None), (None, 61.5, 4)], got)
        r = subprocess.run(['bash', f'{KIT}/scripts/wait-notes.sh'], env=dict(os.environ, REEL_HOME=home), capture_output=True, text=True, timeout=30)
        check('24 wait-notes.sh prints them without crashing', r.returncode == 0 and '4. negative' in r.stdout and 'Traceback' not in r.stderr, (r.stdout + r.stderr).strip().replace('\n', ' | ')[:300])
        st, _, _ = req(port, 'POST', '/api/notes', {'Content-Type': 'application/json'}, json.dumps({'notes': [{'text': 'x'}]}))
        check('notes without the token are refused (403)', st == 403, st)

        # 25: only one AirDrop window at a time (fake osascript stays open like the real one)
        for _ in range(3):
            req(port, 'POST', '/api/airdrop', T, json.dumps({'path': 'out/test reel #1.mp4'}))
        time.sleep(0.5)
        pids = [int(x) for x in open(f'{home}/airdrop-pids').read().split()]
        alive = [p for p in pids if subprocess.run(['kill', '-0', str(p)], capture_output=True).returncode == 0]
        check('25 three AirDrop clicks: one osascript left running', len(pids) == 3 and len(alive) == 1 and alive[0] == pids[-1], f'started {len(pids)}, still running {len(alive)}')

        # 1: the event stream gives ids and resumes from Last-Event-ID
        count = lambda: sum(1 for ln in open(events) if ln.strip())   # the server and wait-notes.sh add events too
        first = sse(port)
        ids = [int(x) for x in re.findall(r'^id: (\d+)$', first, re.M)]
        check('1 fresh connection: reset first, then every event with an id',
              first.lstrip().startswith('event: reset') and len(ids) == first.count('data: {"t"') == count() and ids and ids[-1] == os.path.getsize(events), f'{len(ids)} ids, last {ids[-1] if ids else None}')
        again = sse(port, last_id=ids[-1], seconds=0.8)
        check('1 reconnect with Last-Event-ID: nothing replayed', '"msg"' not in again and 'reset' not in again, repr(again[:80]))
        with open(events, 'a') as f: f.write(json.dumps({'t': 2000, 'who': 'qa', 'kind': 'ok', 'msg': 'new one', 'data': {}}) + '\n')
        more = sse(port, last_id=ids[-1], seconds=0.8)
        check('1 reconnect gets only the new event', more.count('"msg"') == 1 and 'new one' in more, repr(more[:120]))
        bogus = sse(port, last_id=10 ** 9, seconds=0.8)
        check('1 Last-Event-ID past the file (feed was cleared): reset and start over', bogus.lstrip().startswith('event: reset') and bogus.count('"msg"') == count(), f'{bogus.count(chr(34) + "msg")} of {count()} events')
    finally:
        srv.terminate(); srv.wait(5)
        try:
            for p in open(f'{home}/airdrop-pids').read().split(): subprocess.run(['kill', p], capture_output=True)
        except OSError: pass
        shutil.rmtree(home, ignore_errors=True)
    print(f'\n{"ALL PASSED" if not fails else str(len(fails)) + " FAILED: " + ", ".join(fails)}')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
