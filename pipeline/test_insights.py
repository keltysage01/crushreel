"""Insights <-> Trial Reels sync. Runs in a throwaway folder: no posting, no Terminal, no real reels.
Usage: python3 pipeline/test_insights.py"""
import atexit, json, os, shutil, subprocess, sys, tempfile, time
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = tempfile.mkdtemp(); atexit.register(shutil.rmtree, H, True); R = os.path.join(H, 'reel-machine'); os.environ.update(REEL_HOME=R, CRUSH_DRYRUN='1', HOME=H)
for d in ('out', 'pipeline', 'stats/thumbs', '.studio/sessions'): os.makedirs(os.path.join(R, d))
sys.path.insert(0, os.path.join(KIT, 'pipeline'))
import store

IDS = ['AAAAAAAAAA1', 'AAAAAAAAAA2', 'AAAAAAAAAA3', 'AAAAAAAAAA4', 'AAAAAAAAAA5', 'AAAAAAAAAA6', '_AAAAAAAAA7', 'AAAAAAAAAA8', 'AAAAAAAAAA9']
def w(p, t): open(os.path.join(R, p), 'w').write(t)
def render(n):
    for suf in ('.mp4', '-share.mp4'): w(f'out/{n}{suf}', 'x')
stats = {'updated': 'today', 'account': 'crushfishing', 'name': 'Connor', 'followers': 9, 'trialIds': [],
         'reels': [{'id': i, 't': '20261201', 'views': 1000 * (k + 1), 'likes': 5, 'comments': 1, 'caption': f'Reel {k + 1} </script>'} for k, i in enumerate(IDS)]}
w('stats/stats.json', json.dumps(stats)); w('stats/thumbs/AAAAAAAAAA1.jpg', 'x')

# names the remake button gives out lead back to the original, also for ids that start with _ or -
for i in IDS: assert store.source_of({'id': store.prefix(i) + '-hook-v1'}, IDS) == i
assert store.source_of({'id': 'steelhead-v1'}, IDS) is None

for i in IDS[:7]: render(store.prefix(i) + '-hook-v1')
render('other-v1')
s = store.sync(); n = lambda k: store.prefix(IDS[k]) + '-hook-v1'
L = store.links(s); assert L[IDS[0]]['label'] == 'Ready to watch' and L[IDS[0]]['reel'] == n(0) and not L[IDS[0]]['editor']
assert IDS[7] not in L and len(L) == 7
w(f'.studio/sessions/{n(1)}.jsonl', '{}\n')
store.decide(s, n(1), 'tweak', 'shorter'); store.decide(s, n(2), 'yes'); store.decide(s, n(3), 'yes'); store.decide(s, n(4), 'yes'); store.decide(s, n(5), 'no')
store.approve(s, [n(3), n(4)]); store.mark_scheduled(s, n(3), 'ig_trial'); store.record_post(s, n(4), 'ig_trial', 'https://www.instagram.com/reel/NEWNEWNEW11/')
store.record_stats(s, n(4), 'ig_trial', views=1234); store.save(s); s = store.sync(); L = store.links(s)
assert L[IDS[1]] == {'reel': n(1), 'editor': True, 'cls': 'make', 'label': 'Being edited'}
assert L[IDS[2]]['label'] == 'Waiting for your schedule yes' and L[IDS[2]]['slot']
assert L[IDS[3]]['label'] == 'Scheduled' and L[IDS[4]]['label'] == 'Posted' and L[IDS[4]]['views'] == 1234
assert L[IDS[5]]['cls'] == 'no'

# a newer version takes over the link
render(store.prefix(IDS[1]) + '-hook-v2'); s = store.sync(); assert store.links(s)[IDS[1]]['reel'].endswith('-v2')

# pressing Re-edit shows right away, lasts a day, then the button comes back; a finished video always wins
store.REMAKE = store.REMAKE or 'Remake my Instagram reel {url} ("{caption}", {views} views). Name it {name}.'
store.remake(IDS[7]); txt = json.loads(open(os.path.join(R, '.studio', 'asked.log')).read().splitlines()[-1]); assert IDS[7] + '-hook' in txt['text']
assert store.links(s)[IDS[7]]['label'] == 'Re-edit started'
w('.studio/asked.log', json.dumps({**txt, 't': time.time() - 90000}) + '\n'); assert IDS[7] not in store.links(s)
# the robots at work
w('.studio/events.jsonl', json.dumps({'t': time.time(), 'who': 'rules', 'kind': 'plan', 'msg': 'go', 'data': {'name': IDS[7] + '-hook-v1', 'version': 1}}) + '\n')
assert store.links(s)[IDS[7]]['label'] == 'Being made now'

# linked by hand, from a link
store.link(s, 'other-v1', 'https://www.instagram.com/reel/' + IDS[8] + '/?x=1'); store.save(s); assert store.links(s)[IDS[8]]['reel'] == 'other-v1'
src = store.sources(); assert src[IDS[0]]['img'].endswith('.jpg') and 'img' not in src[IDS[1]]

# the page builds from the same data, on whatever python this is
p = subprocess.run([sys.executable, '-I', os.path.join(KIT, 'stats', 'make_stats.py')], cwd=os.path.join(R, 'stats'), capture_output=True, text=True)
page = open(os.path.join(R, 'stats', 'index.html')).read()
assert p.returncode == 0 and not p.stderr, p.stderr
assert 'Ready to watch' in page and 'NEWNEWNEW11' not in page and page.count('</script>') == 1
w('stats/stats.json', 'broken'); assert list(store.links(store.load())) == [IDS[8]]   # a broken numbers file doesn't crash it; only the hand-made link is left
print('ok')
