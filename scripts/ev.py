"""Write one event to the CrushReel Studio feed (~/reel-machine/.studio/events.jsonl).
CLI: ev.py <robot> <kind> "<message>" ['{"json":"data"}']
Robots: prep, story, rules, render, qa (the studio also shows caption, hook and music bots: it hands them
transcript, hook and music steps by itself, or write those names directly).  Kinds: say, ok, warn, error, clip, lines, plan, progress, output, status"""
import json, os, sys, time
REEL = os.environ.get('REEL_HOME', os.path.expanduser('~/reel-machine'))
def emit(who, kind, msg='', **data):
    try:
        os.makedirs(f'{REEL}/.studio', exist_ok=True)
        with open(f'{REEL}/.studio/events.jsonl', 'a') as f:
            f.write(json.dumps({'t': round(time.time(), 3), 'who': who, 'kind': kind, 'msg': msg, 'data': data}) + '\n')
    except Exception:
        pass  # the studio is optional: never break an edit over it
if __name__ == '__main__':
    a = sys.argv[1:] + ['', '', '']
    emit(a[0], a[1], a[2], **(json.loads(a[3]) if a[3] else {}))
