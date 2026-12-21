"""CrushFishing Insights: Connor's stats page, full screen, laid out like an Instagram profile + insights.
Every reel is a tile; tap one for a sheet with its numbers and the main button "Re-edit as a trial reel".
The top card suggests your best reel that hasn't been remade yet.
Where each reel's new version is comes from the pipeline (store.links), and the open page refreshes itself.
Usage: python3 make_stats.py   (run in the stats folder, ~/reel-machine/stats: writes index.html there). The CrushReel pipeline page serves it at http://127.0.0.1:4748/stats and
rebuilds it on every visit; the buttons only work there (opened as a file, it is read-only).
Data: stats.json (views/likes/comments the terminal saves: Metricool, or the public Instagram grid), thumbs/<reel id>.jpg covers, ../pipeline/state.json (what's been made)."""
import json, os, re, html, sys

# the data folder: where this runs (the page server runs it in REEL/stats), else ~/reel-machine/stats
HERE = os.getcwd() if os.path.isfile('stats.json') else os.path.join(os.path.expanduser(os.environ.get('REEL_HOME', '~/reel-machine')), 'stats')
os.makedirs(os.path.join(HERE, 'thumbs'), exist_ok=True)
try: S = json.load(open(os.path.join(HERE, 'stats.json')))
except (FileNotFoundError, ValueError):   # first run: an empty page that says how to fill it
    S = {'updated': 'not yet', 'account': 'crushfishing', 'name': 'Connor', 'followers': 0, 'reels': [], 'trialIds': []}
trial = set(S.get('trialIds', [])); LINKS = {}
os.environ['REEL_HOME'] = os.path.dirname(os.path.realpath(HERE))   # the pipeline that goes with this stats folder
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), 'pipeline'))
STAMP = 0
try:
    import store
    st = store.load(); I = store.insights(st); LINKS, STAMP = I['links'], I['stamp']
    for r in st['reels'].values():
        t = (r.get('targets') or {}).get('ig_trial') or {}
        m = next((m for m in (re.search(r'/reel/([\w-]+)', p.get('url') or '') for p in r['posts'] if p['platform'] == 'ig_trial') if m), None)
        if t.get('status') == 'posted' and m: trial.add(m[1])
except Exception as e:
    print('no pipeline links:', e, file=sys.stderr)
status = {i: (d['cls'], d['label']) for i, d in LINKS.items()}
for r in S['reels']: r['trial'] = r['id'] in trial

esc = html.escape
n = lambda x: f'{x:,}'
def k(x):
    if x >= 1e6: return f'{x/1e6:.1f}M'.replace('.0M', 'M')
    if x >= 1e4: return f'{x/1e3:.1f}K'.replace('.0K', 'K')
    return f'{x:,}'
def day(t): return f'{int(t[4:6])}/{int(t[6:8])}/{t[2:4]}'
def has_img(r): return os.path.exists(os.path.join(HERE, 'thumbs', r['id'] + '.jpg'))

days = S.get('days') or []
recent = [r for r in S['reels'] if not r.get('older')]
T = [r for r in recent if r['trial']]; M = [r for r in recent if not r['trial']]
tv, tr = sum(r['views'] for r in T), sum(r.get('reach', 0) for r in T)
mv, mr = sum(r['views'] for r in M), sum(r.get('reach', 0) for r in M)
allv = tv + mv or 1
gained = sum(d['gained'] or 0 for d in days); lost = sum(d['lost'] or 0 for d in days)
now = next((d['followers'] for d in reversed(days) if d['followers']), S.get('followers', 0))
first = next((d['followers'] for d in days if d['followers']), now)
net = now - first
allviews = sum(r['views'] for r in S['reels'])
ranked = sorted(S['reels'], key=lambda r: -r['views'])
avatar = next((f'thumbs/{r["id"]}.jpg' for r in ranked if has_img(r)), '')
pick = next((r for r in ranked if r['id'] not in status and not r.get('noOriginal') and not r.get('unsure') and has_img(r)), None)

keys = [d['d'] for d in days] or ['20260101']; g = [d['gained'] or 0 for d in days] or [0]
W, H = 800, 170; mg = max(g + [1]); step = W / max(len(g) - 1, 1)
pts = [(i * step, H - 18 - (H - 40) * v / mg) for i, v in enumerate(g)]
line = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
best = max(range(len(g)), key=lambda i: g[i])
spark = f'''<svg viewBox="0 0 {W} {H}" class="spark" role="img" aria-label="Followers gained each day">
<defs><linearGradient id="ga" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F06C1E" stop-opacity=".45"/><stop offset="1" stop-color="#F06C1E" stop-opacity="0"/></linearGradient>
<linearGradient id="gl" x1="0" x2="1"><stop offset="0" stop-color="#ffb067"/><stop offset=".5" stop-color="#F06C1E"/><stop offset="1" stop-color="#2A5A7E"/></linearGradient></defs>
<polygon points="0,{H-18} {line} {W},{H-18}" fill="url(#ga)"/><polyline points="{line}" fill="none" stroke="url(#gl)" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>
<circle cx="{pts[best][0]:.1f}" cy="{pts[best][1]:.1f}" r="5" fill="#fff"/>
<text x="{min(max(pts[best][0], 50), W-50):.1f}" y="{pts[best][1]-12:.1f}" text-anchor="middle" class="lbl">+{g[best]} on {int(keys[best][4:6])}/{int(keys[best][6:])}</text>
<text x="0" y="{H-2}" class="ax">{int(keys[0][4:6])}/{int(keys[0][6:])}</text><text x="{W}" y="{H-2}" text-anchor="end" class="ax">{int(keys[-1][4:6])}/{int(keys[-1][6:])}</text></svg>'''

# views by month (used when there's no daily follower history yet)
MON = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
bym = {}
for r in S['reels']: bym.setdefault(r['t'][:6], []).append(r['views'])
months = sorted(bym); mx = max([sum(v) for v in bym.values()] + [1])
bars = ''.join(f'<div class="mb"><i style="height:{max(4, 100*sum(bym[m])/mx):.0f}%"></i><b>{k(sum(bym[m]))}</b><span>{MON[int(m[4:])-1]}</span></div>' for m in months)
likes = sum(r.get('likes', 0) for r in S['reels']); comments = sum(r.get('comments', 0) for r in S['reels'])
avgv = allviews // max(len(S['reels']), 1)
since = f"{MON[int(min(r['t'] for r in S['reels'])[4:6])-1]} {min(r['t'] for r in S['reels'])[:4]}" if S['reels'] else ''
PLAY = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M7 4.5v15l13-7.5z" fill="#fff"/></svg>'
data = {r['id']: {'cap': r['caption'], 'views': r['views'], 'reach': r.get('reach', 0), 'likes': r.get('likes', 0), 'comments': r.get('comments', 0), 'day': day(r['t']), 'approx': bool(r.get('approx')),
                  'img': f'thumbs/{r["id"]}.jpg' if has_img(r) else '', 'trial': r['trial'], 'noOrig': bool(r.get('noOriginal')), 'why': r.get('why', '')} for r in S['reels']}
def tile(r):
    s = status.get(r['id'])
    img = f'<img src="thumbs/{esc(r["id"])}.jpg" alt="" loading="lazy">' if has_img(r) else f'<div class="noimg">{esc(r["caption"][:40])}</div>'
    chip = f'<span class="chip {s[0]}">{esc(s[1])}</span>' if s else ('<span class="chip hot">Top performer</span>' if r['views'] >= 30000 else '<span class="chip" hidden></span>')
    return f'''<button class="tile" data-id="{esc(r['id'])}" aria-label="{esc(r['caption'][:80])}">{img}{chip}
<span class="views">{PLAY}{k(r['views'])}{'+' if r.get('approx') else ''}</span></button>'''
grid_all = ''.join(tile(r) for r in sorted(S['reels'], key=lambda r: r['t'], reverse=True)) or '<div class="empty"><b>No numbers yet</b>Say <code>update my CrushFishing stats</code> in Claude Code and your reels show up here.</div>'
grid_top = ''.join(tile(r) for r in ranked)
grid_t = ''.join(tile(r) for r in sorted(T, key=lambda r: r['t'], reverse=True)) or '<div class="empty"><b>No trial reels posted yet</b>Tap any reel to re-edit it, or say <code>make trial reels from my top 5 reels</code> in Claude Code. They show up here once they post.</div>'

sug = ''
if pick:
    sug = f'''<section class="sug rv"><img src="thumbs/{esc(pick['id'])}.jpg" alt="">
<div class="sugt"><span class="eyebrow">✨ Suggested repost</span><h2>{esc(pick['caption'][:70])}</h2>
<p><b>{k(pick['views']) if pick.get('approx') else n(pick['views'])}</b> views{' · ' + n(pick.get('reach', 0)) + ' reached' if pick.get('reach', 0) else ''} · posted {day(pick['t'])}. Your best reel that hasn't been turned into a trial reel yet.</p>
<div class="acts"><button class="go mag" data-remake="{esc(pick['id'])}">Re-edit &amp; add to trial rotation</button><button class="ghost" data-open="{esc(pick['id'])}">See details</button></div></div></section>'''

hint1 = f"Last 30 days ({S['from'][5:].replace('-', '/')} to {S['to'][5:].replace('-', '/')})" if S.get('from') else f'Every reel since {since}'
foot = 'Numbers from Metricool.' if S.get('source') == 'metricool' else 'Numbers come from your public Instagram grid, so views over 10K are rounded the way Instagram shows them (76.4K). Connect Metricool to get exact views, reach and daily followers.'
reels_js = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')   # outside the f-string so Python 3.9 can run this
links_js = json.dumps(LINKS, ensure_ascii=False).replace('</', '<\\/')
fstep = (f'''<div class="step"><div class="ic">👤</div><div class="tx"><b>New followers</b><span>+{gained} gained · −{lost} lost</span></div><div class="big">{'+' if net >= 0 else ''}{net}</div></div>''' if days else f'''<div class="step"><div class="ic">👤</div><div class="tx"><b>Followers</b><span>whole account, right now</span></div><div class="big">{n(now)}</div></div>''')
card2 = (f'''<div class="card rv"><h3>Followers</h3><div class="hint">Gained each day</div>
<div class="ov"><div><b>{n(now)}</b><span>now</span></div><div><b class="up">+{gained}</b><span>gained</span></div><div><b class="dn">−{lost}</b><span>lost</span></div></div>{spark}</div>''' if days else f'''<div class="card rv"><h3>Views by month</h3><div class="hint">All reels posted that month</div>
<div class="ov"><div><b>{k(avgv)}</b><span>avg views</span></div><div><b>{k(likes)}</b><span>likes</span></div><div><b>{k(comments)}</b><span>comments</span></div></div><div class="months">{bars}</div></div>''')
page = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CrushFishing Insights</title>
<style>
:root{{--bg:#000;--card:#121212;--card2:#1c1c1e;--line:#262626;--text:#f5f5f5;--dim:#a8a8a8;--faint:#737373;
--grad:linear-gradient(45deg,#ffb067,#F06C1E,#c8452a,#2A5A7E,#184266);--acc:#F06C1E;--cream:#F0EADE}}
*{{box-sizing:border-box}}html{{background:var(--bg);scroll-behavior:smooth}}
body{{margin:0;background:var(--bg);color:var(--text);font:15px/1.4 -apple-system,BlinkMacSystemFont,"SF Pro Text","Helvetica Neue",Helvetica,Arial,sans-serif}}
button{{font:inherit;color:inherit}}
.bar{{position:sticky;top:0;z-index:20;background:rgba(0,0,0,.82);backdrop-filter:blur(14px) saturate(1.4);-webkit-backdrop-filter:blur(14px) saturate(1.4);border-bottom:1px solid var(--line)}}
.bar .in{{display:flex;align-items:center;justify-content:space-between;padding:16px 32px;transition:padding .25s}}.bar.small .in{{padding:9px 32px}}
.bar b{{font-size:22px;font-weight:700;letter-spacing:-.3px;transition:font-size .25s}}.bar.small b{{font-size:18px}}.bar span{{color:var(--dim);font-size:13px}}
.nav{{display:flex;align-items:center;gap:16px}}.back{{background:var(--grad);color:#fff;font-weight:700;font-size:14px;text-decoration:none;padding:9px 16px;border-radius:99px;white-space:nowrap}}.back:hover{{filter:brightness(1.1)}}
.chip[hidden]{{display:none}}.wrap{{padding:0 32px 60px;max-width:1800px;margin:0 auto}}
.prof{{display:flex;align-items:center;gap:48px;padding:36px 0 28px}}
.ring{{flex:none;width:150px;height:150px;border-radius:50%;padding:4px;background:var(--grad)}}
.ring img{{display:block;width:100%;height:100%;border-radius:50%;object-fit:cover;border:4px solid #000}}
.who h1{{margin:0 0 14px;font-size:24px;font-weight:600}}
.nums{{display:flex;gap:40px;margin-bottom:12px}}.nums b{{font-weight:700;font-size:17px}}
.who .bio{{color:var(--dim)}}
.sug{{display:flex;gap:28px;align-items:center;background:linear-gradient(120deg,rgba(240,108,30,.22),rgba(42,90,126,.22));border:1px solid rgba(255,255,255,.08);border-radius:22px;padding:22px;margin-bottom:28px}}
.sug img{{width:140px;aspect-ratio:9/16;object-fit:cover;border-radius:14px;flex:none}}
.eyebrow{{font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:#ffb067}}
.sug h2{{margin:6px 0 8px;font-size:26px;letter-spacing:-.3px}}.sug p{{margin:0 0 18px;color:var(--dim);max-width:640px}}.sug p b{{color:var(--text)}}
.acts{{display:flex;gap:10px;flex-wrap:wrap}}
.go{{border:0;border-radius:12px;padding:13px 22px;font-weight:700;color:#fff;background:var(--grad);background-size:160% 160%;cursor:pointer;box-shadow:0 8px 26px rgba(240,108,30,.35);transition:transform .2s,box-shadow .2s,background-position .4s}}
.go:hover{{background-position:100% 0;box-shadow:0 10px 32px rgba(240,108,30,.5)}}.go:disabled{{opacity:.5;cursor:default;box-shadow:none}}
.ghost{{border:1px solid #3a3a3c;background:#1c1c1e;border-radius:12px;padding:13px 18px;font-weight:600;cursor:pointer;transition:background .2s;color:var(--text)}}.ghost:hover{{background:#2c2c2e}}
.cards{{display:grid;grid-template-columns:1.3fr 1fr 1fr;gap:16px;margin-bottom:32px}}
.card{{position:relative;background:var(--card);border:1px solid var(--line);border-radius:18px;padding:20px;transition:transform .2s}}
.card::after{{content:'';position:absolute;inset:0;border-radius:inherit;pointer-events:none;padding:1px;background:radial-gradient(260px circle at var(--mx,-999px) var(--my,-999px),rgba(255,255,255,.5),transparent 60%);-webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude}}
.card h3{{margin:0 0 2px;font-size:16px}}.card .hint{{color:var(--dim);font-size:13px;margin-bottom:14px}}
.flow{{display:flex;flex-direction:column;gap:8px}}
.step{{display:flex;align-items:center;gap:12px;background:var(--card2);border-radius:14px;padding:11px 14px}}
.step .ic{{flex:none;width:38px;height:38px;border-radius:50%;display:grid;place-items:center;font-size:17px;background:#2c2c2e}}.step.t .ic{{background:var(--grad)}}
.step .tx{{flex:1}}.step .tx b{{display:block}}.step .tx span{{color:var(--dim);font-size:13px}}.step .big{{font-size:22px;font-weight:700}}
.down{{align-self:center;color:var(--faint);line-height:1;margin:-3px 0}}
.split{{height:8px;border-radius:99px;background:#2c2c2e;overflow:hidden;display:flex;margin:14px 0 6px}}.split i{{display:block;height:100%}}
.keys{{display:flex;justify-content:space-between;color:var(--dim);font-size:12px}}.keys em{{font-style:normal;color:var(--text);font-weight:600}}
.ov{{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}}.ov div{{background:var(--card2);border-radius:12px;padding:12px}}
.ov b{{display:block;font-size:22px;font-weight:700}}.ov span{{color:var(--dim);font-size:12px}}.up{{color:#58c322}}.dn{{color:#ff5b5b}}
.bar b .o{{color:var(--acc);font-size:inherit;font-weight:inherit;letter-spacing:inherit}}
.months{{display:flex;align-items:flex-end;gap:8px;height:150px;margin-top:14px}}.mb{{flex:1;height:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;gap:4px}}
.mb i{{display:block;width:100%;border-radius:8px 8px 3px 3px;background:var(--grad);min-height:4px}}.mb b{{font-size:12px}}.mb span{{color:var(--faint);font-size:11px}}
.empty code{{color:var(--text);background:var(--card2);padding:2px 6px;border-radius:6px}}
.spark{{width:100%;height:auto;margin-top:12px}}.spark .lbl{{fill:#fff;font:600 13px -apple-system,sans-serif}}.spark .ax{{fill:var(--faint);font:12px -apple-system,sans-serif}}
.row{{display:flex;align-items:center;gap:12px;padding:7px 8px;margin:0 -8px;border-radius:10px;cursor:pointer;background:none;border:0;width:calc(100% + 16px);text-align:left;transition:background .2s}}.row:hover{{background:var(--card2)}}
.row img{{width:40px;height:54px;border-radius:6px;object-fit:cover;background:#222}}.rt{{flex:1;min-width:0}}
.rt b{{display:block;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}.rt span{{color:var(--dim);font-size:12px}}.rv{{font-weight:700}}
.tabs{{display:flex;justify-content:center;gap:56px;border-top:1px solid var(--line);position:sticky;top:50px;z-index:10;background:rgba(0,0,0,.85);backdrop-filter:blur(10px)}}
.tabs button{{background:none;border:0;border-top:1px solid transparent;margin-top:-1px;color:var(--faint);padding:16px 0;font-weight:600;font-size:13px;letter-spacing:.06em;text-transform:uppercase;cursor:pointer;transition:color .2s}}
.tabs button:hover{{color:var(--text)}}.tabs button.on{{color:var(--text);border-top-color:var(--text)}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:4px;padding-top:4px}}.grid[hidden]{{display:none}}
.tile{{position:relative;aspect-ratio:9/16;background:#1a1a1a;overflow:hidden;border:0;padding:0;cursor:pointer;display:block;transition:transform .25s,filter .25s}}
.tile img{{width:100%;height:100%;object-fit:cover;display:block}}.tile:hover{{filter:brightness(1.12);z-index:2}}
.noimg{{display:grid;place-items:center;height:100%;padding:16px;color:var(--dim);font-size:13px;text-align:center;background:linear-gradient(160deg,#2a1a24,#121212)}}
.tile .views{{position:absolute;left:8px;bottom:8px;display:flex;align-items:center;gap:4px;color:#fff;font-weight:700;font-size:14px;text-shadow:0 1px 4px rgba(0,0,0,.8)}}
.chip{{position:absolute;top:8px;left:8px;max-width:calc(100% - 16px);font-size:11px;font-weight:700;padding:3px 8px;border-radius:99px;background:rgba(0,0,0,.6);backdrop-filter:blur(6px);color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.chip.hot{{background:var(--grad)}}.chip.rot{{background:#2e7d32}}.chip.posted{{background:#F06C1E}}.chip.make{{background:#2A5A7E}}.chip.no{{background:rgba(60,60,60,.85);color:#ccc}}
.empty{{grid-column:1/-1;padding:60px 24px;text-align:center;color:var(--dim)}}.empty b{{display:block;color:var(--text);font-size:16px;margin-bottom:4px}}
.foot{{padding:28px 0 0;color:var(--faint);font-size:12px}}.foot code{{color:var(--text);background:var(--card2);padding:2px 6px;border-radius:6px}}
.sheet{{position:fixed;inset:0;z-index:50;display:none;place-items:center;background:rgba(0,0,0,.7);backdrop-filter:blur(6px)}}.sheet.on{{display:grid}}
.box{{display:flex;background:#121212;border:1px solid #2c2c2e;border-radius:20px;overflow:hidden;width:min(880px,92vw);max-height:90vh;animation:pop .25s ease}}
@keyframes pop{{from{{transform:scale(.96);opacity:0}}}}
.box .pic{{flex:none;width:min(360px,40vw);aspect-ratio:9/16;background:#1a1a1a}}.box .pic img{{width:100%;height:100%;object-fit:cover;display:block}}
.box .info{{flex:1;padding:26px;display:flex;flex-direction:column;gap:14px;overflow:auto}}
.box h2{{margin:0;font-size:22px;letter-spacing:-.2px}}.box .meta{{color:var(--dim)}}
.box .st{{display:inline-block;font-size:12px;font-weight:700;padding:4px 10px;border-radius:99px;background:#2c2c2e;width:max-content}}
.box .big3{{display:grid;grid-template-columns:repeat(2,1fr);gap:8px}}.box .big3 div{{background:var(--card2);border-radius:12px;padding:12px}}.box .big3 b{{display:block;font-size:24px}}.box .big3 span{{color:var(--dim);font-size:12px}}
.box .what{{color:var(--dim);font-size:13px;line-height:1.5}}.box .go{{width:100%;padding:16px;font-size:16px}}
.x{{position:absolute;top:18px;right:22px;background:none;border:0;color:#fff;font-size:30px;cursor:pointer;line-height:1}}
.toast{{position:fixed;left:50%;bottom:28px;transform:translateX(-50%) translateY(20px);opacity:0;background:#fff;color:#000;font-weight:600;padding:12px 18px;border-radius:12px;z-index:60;transition:all .3s;max-width:90vw;pointer-events:none}}.toast.on{{opacity:1;transform:translateX(-50%)}}
.rv0{{opacity:0;transform:translateY(22px);transition:opacity .6s ease,transform .6s ease}}.rv1{{opacity:1;transform:none}}
.top{{position:fixed;right:24px;bottom:24px;width:48px;height:48px;border-radius:50%;border:0;background:var(--grad);color:#fff;font-size:20px;cursor:pointer;opacity:0;pointer-events:none;transition:opacity .3s,transform .2s;box-shadow:0 6px 20px rgba(240,108,30,.4);z-index:30}}.top.on{{opacity:1;pointer-events:auto}}
@media (max-width:600px){{.nav span{{display:none}}.nums{{gap:18px;flex-wrap:wrap}}.tabs{{gap:18px}}}}
@media (max-width:1000px){{.cards{{grid-template-columns:minmax(0,1fr)}}.prof{{gap:24px}}.ring{{width:96px;height:96px}}.wrap,.bar .in,.bar.small .in{{padding-left:14px;padding-right:14px}}.grid{{grid-template-columns:repeat(3,1fr);gap:2px}}.box{{flex-direction:column}}.box .pic{{width:100%;max-height:45vh}}.sug{{flex-direction:column;align-items:flex-start}}}}
@media (prefers-reduced-motion:reduce){{html{{scroll-behavior:auto}}.rv0{{opacity:1;transform:none;transition:none}}.tile,.card,.top,.go,.box{{transition:none;animation:none}}}}
</style></head><body>
<div class="bar"><div class="in"><b>CRUSH<span class="o">FISHING</span> Insights</b><div class="nav"><span>updated {esc(S['updated'])}</span><a class="back" id="back" href="/">Trial Reels →</a></div></div></div>
<div class="wrap">
<div class="prof"><div class="ring">{f'<img src="{avatar}" alt="">' if avatar else ''}</div>
<div class="who"><h1>{esc(S['account'])}</h1>
<div class="nums"><div><b>{len(S['reels'])}</b> reels</div><div><b>{n(now)}</b> followers</div><div><b>{k(allviews)}+</b> views</div></div>
<div class="bio"><b>{esc(S.get('name', ''))}</b> · Idaho fly fishing · steelhead &amp; bull trout<br>Tap any reel to re-edit it into a trial reel.</div></div></div>
{sug}
<div class="cards">
<div class="card rv"><h3>How people find you</h3><div class="hint">{hint1}</div>
<div class="flow">
 <div class="step t"><div class="ic">🧪</div><div class="tx"><b>Trial reels</b><span>{f'{len(T)} reels · {n(tr)} new people reached' if T else 'none posted yet · they reach people who don’t follow you'}</span></div><div class="big">{k(tv)}</div></div>
 <div class="down">↓</div>
 <div class="step"><div class="ic">▶</div><div class="tx"><b>Main feed reels</b><span>{len(M)} reels{f' · {n(mr)} people reached' if mr else f' · {k(avgv)} views each on average'}</span></div><div class="big">{k(mv)}</div></div>
 <div class="down">↓</div>
 {fstep}
</div>
<div class="split"><i style="width:{100*tv/allv:.1f}%;background:var(--grad)"></i><i style="width:{100*mv/allv:.1f}%;background:#8e8e93"></i></div>
<div class="keys"><span>Trial reels <em>{100*tv/allv:.0f}%</em> of views</span><span>Main feed <em>{100*mv/allv:.0f}%</em></span></div></div>
{card2}
<div class="card rv"><h3>Top reels</h3><div class="hint">All time, by views</div>
{''.join(f'<button class="row" data-open="{esc(r["id"])}"><img src="thumbs/{esc(r["id"])}.jpg" alt=""><div class="rt"><b>{esc(r["caption"][:44])}</b><span data-stat="{esc(r["id"])}">{esc(status[r["id"]][1]) if r["id"] in status else "Not remade yet"}</span></div><div class="rv">{k(r["views"])}</div></button>' for r in [x for x in ranked if has_img(x)][:6])}</div>
</div>
<div class="tabs"><button class="on" data-g="all">All reels</button><button data-g="top">Top performers</button><button data-g="trial">Trial reels</button></div>
<div class="grid" id="g-all">{grid_all}</div><div class="grid" id="g-top" hidden>{grid_top}</div><div class="grid" id="g-trial" hidden>{grid_t}</div>
<div class="foot">{foot}<br><br>Say this in Claude Code: <code>update my CrushFishing stats</code></div>
</div>
<div class="sheet" id="sheet" role="dialog" aria-modal="true"><button class="x" aria-label="Close">×</button><div class="box" id="box"></div></div>
<div class="toast" id="toast"></div>
<button class="top" id="top" aria-label="Back to top">↑</button>
<script>
const REELS = {reels_js};
const TOKEN = '__TOKEN__', LIVE = location.protocol.startsWith('http') && !TOKEN.startsWith('__');
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const $ = s => document.querySelector(s), esc = s => String(s).replace(/[&<>"]/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}})[c]);
const fmt = v => v.toLocaleString();
function toast(t) {{ const e = $('#toast'); e.textContent = t; e.classList.add('on'); clearTimeout(e._t); e._t = setTimeout(() => e.classList.remove('on'), 5200); }}
let LINKS = {links_js}, STAMP = {json.dumps(STAMP)}, openId = null;
if (!LIVE) $('#back').remove();
const when = t => new Date(t * 1000).toLocaleString([], {{weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit'}});
// the main button for a reel: start a re-edit, or open the exact new version it already has
function main(id) {{
  const r = REELS[id], l = LINKS[id];
  if (l && l.reel && l.cls !== 'no') {{
    if (l.label === 'Being edited' && l.editor) return {{text: 'Open in editor', href: '/?edit=' + encodeURIComponent(l.reel)}};
    return {{text: {{'Ready to watch': 'Watch it', 'Being edited': 'See it in Edit'}}[l.label] || (l.cls === 'posted' ? 'See how it’s doing' : 'See it in Schedule'), href: '/?reel=' + encodeURIComponent(l.reel)}};
  }}
  if (l) return {{text: l.label, off: true}};
  if (r && r.noOrig) return {{text: r.why || 'No original camera file found', off: true}};
  return {{text: 'Re-edit & add to trial rotation'}};
}}
function paint(b) {{ if (b._busy) return; const m = main(b.dataset.remake); if (b.textContent !== m.text) b.textContent = m.text; b.disabled = !!m.off; }}
function apply() {{
  document.querySelectorAll('.tile').forEach(t => {{ const c = t.querySelector('.chip'), l = LINKS[t.dataset.id], hot = REELS[t.dataset.id].views >= 30000;
    c.className = 'chip ' + (l ? l.cls : hot ? 'hot' : ''); c.textContent = l ? l.label : hot ? 'Top performer' : ''; c.hidden = !l && !hot; }});
  document.querySelectorAll('[data-stat]').forEach(e => e.textContent = LINKS[e.dataset.stat] ? LINKS[e.dataset.stat].label : 'Not remade yet');
  document.querySelectorAll('[data-remake]').forEach(paint);
}}
async function pull() {{
  if (!LIVE || document.hidden) return;
  try {{
    const r = await fetch('/api/insights', {{headers: {{'X-Pipe-Token': TOKEN}}}});
    if (r.status === 403) return location.reload();   // the page server restarted
    if (!r.ok) return;
    const j = await r.json(), sheet = $('#sheet').classList.contains('on');
    if (j.stamp !== STAMP && !sheet) return location.reload();   // new numbers
    if (JSON.stringify(j.links) === JSON.stringify(LINKS)) return;
    LINKS = j.links; apply(); if (sheet && openId) open_(openId);
  }} catch (_) {{}}   // server is off: try again next time
}}
async function remake(id, btn) {{
  if (!LIVE) return toast('Open this page from your CrushReel page (127.0.0.1:4748/stats) to use this button.');
  const m = main(id); if (m.href) {{ location.href = m.href; return; }} if (m.off) return;
  btn._busy = true; btn.disabled = true; btn.textContent = 'Starting…';
  try {{
    const r = await fetch('/api/remake', {{method: 'POST', headers: {{'Content-Type': 'application/json', 'X-Pipe-Token': TOKEN}}, body: JSON.stringify({{id}})}});
    const j = await r.json(); if (!r.ok || j.error) throw new Error(j.error || 'That did not work. Try again.');
    btn._busy = false; LINKS[id] = {{cls: 'make', label: 'Re-edit started', making: true}}; apply();
    toast('A Terminal window opened and Claude is re-editing it with a new hook. It lands in Review on your CrushReel page.');
  }} catch (e) {{ btn._busy = false; btn.disabled = false; btn.textContent = 'Try again'; toast(e.message); }}
}}
function open_(id) {{
  const r = REELS[id]; if (!r) return; openId = id;
  const l = LINKS[id], m = main(id);
  const note = !l ? '' : (l.slot ? ' · ' + when(l.slot) : '') + (l.views ? ' · ' + fmt(l.views) + ' views' : '');
  $('#box').innerHTML = `<div class="pic">${{r.img ? `<img src="${{r.img}}" alt="">` : ''}}</div><div class="info">
   ${{l ? `<span class="st">${{l.reel ? 'New version: ' : ''}}${{esc(l.label + note)}}</span>` : (r.views >= 30000 ? '<span class="st" style="background:linear-gradient(45deg,#ffb067,#F06C1E)">Did really well</span>' : '')}}
   <h2>${{esc(r.cap || 'Reel')}}</h2><div class="meta">Posted ${{r.day}}${{r.trial ? ' · trial reel' : ''}}</div>
   <div class="big3"><div><b>${{fmt(r.views)}}${{r.approx ? '+' : ''}}</b><span>views</span></div>${{r.reach ? `<div><b>${{fmt(r.reach)}}</b><span>people reached</span></div>` : `<div><b>${{fmt(r.likes)}}</b><span>likes</span></div><div><b>${{fmt(r.comments)}}</b><span>comments</span></div><div><b>${{r.views ? (100 * (r.likes + r.comments) / r.views).toFixed(1) + '%' : '—'}}</b><span>engagement</span></div>`}}</div>
   <button class="go mag" ${{m.off ? 'disabled' : ''}} data-remake="${{id}}">${{esc(m.text)}}</button>
   ${{l && l.editor && m.text !== 'Open in editor' ? `<a class="ghost" style="text-align:center;text-decoration:none" href="/?edit=${{encodeURIComponent(l.reel)}}">Open in editor</a>` : ''}}
   <div class="what">${{l && l.reel && l.cls !== 'no' ? 'This reel already has a new version. The button opens that exact video on your Trial Reels page. Nothing posts without your yes.' : l && l.making ? 'Claude is working on it in Terminal. This updates by itself when the video is ready to watch.' : 'Claude finds the original camera file, keeps your edit, gives it a lightly reworded hook, and puts it in Review on your CrushReel page. Approve it there and it joins the trial rotation. Nothing posts without your yes.'}}</div>
   <a class="ghost" style="text-align:center;text-decoration:none" href="https://www.instagram.com/reel/${{id}}/" target="_blank" rel="noopener">Open on Instagram</a></div>`;
  $('#sheet').classList.add('on'); magnet();
}}
document.addEventListener('click', e => {{
  const t = e.target.closest('[data-remake],[data-open],.tile,.tabs button,.x,#top');
  if (!t) {{ if (e.target.id === 'sheet') $('#sheet').classList.remove('on'); return; }}
  if (t.dataset.remake) return remake(t.dataset.remake, t);
  if (t.dataset.open) return open_(t.dataset.open);
  if (t.classList.contains('tile')) return open_(t.dataset.id);
  if (t.classList.contains('x')) return $('#sheet').classList.remove('on');
  if (t.id === 'top') return scrollTo({{top: 0}});
  if (t.dataset.g) {{ document.querySelectorAll('.tabs button').forEach(x => x.classList.toggle('on', x === t));
    ['all', 'top', 'trial'].forEach(g => $('#g-' + g).hidden = g !== t.dataset.g); }}
}});
addEventListener('keydown', e => {{ if (e.key === 'Escape') $('#sheet').classList.remove('on'); }});
apply(); setInterval(pull, 5000); document.addEventListener('visibilitychange', pull);
const bar = $('.bar'), topBtn = $('#top');
addEventListener('scroll', () => {{ bar.classList.toggle('small', scrollY > 40); topBtn.classList.toggle('on', scrollY > 900); }}, {{passive: true}});
const io = new IntersectionObserver(es => es.forEach(e => {{ if (e.isIntersecting) {{ e.target.classList.add('rv1'); io.unobserve(e.target); }} }}), {{threshold: .1}});
document.querySelectorAll('.rv').forEach(el => {{ el.classList.add('rv0'); io.observe(el); }});
function magnet() {{ if (still) return; document.querySelectorAll('.mag,#top').forEach(b => {{ if (b._m) return; b._m = 1;
  b.addEventListener('pointermove', e => {{ const r = b.getBoundingClientRect(); b.style.transform = `translate(${{(e.clientX - r.left - r.width/2) * .25}}px,${{(e.clientY - r.top - r.height/2) * .35}}px)`; }});
  b.addEventListener('pointerleave', () => b.style.transform = ''); }}); }}
if (!still) {{
  addEventListener('pointermove', e => document.querySelectorAll('.card').forEach(c => {{ const r = c.getBoundingClientRect();
    c.style.setProperty('--mx', (e.clientX - r.left) + 'px'); c.style.setProperty('--my', (e.clientY - r.top) + 'px'); }}), {{passive: true}});
  document.querySelectorAll('.tile,.card').forEach(c => {{
    const amt = c.classList.contains('card') ? 3 : 8;
    c.addEventListener('pointermove', e => {{ const r = c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
      c.style.transform = `perspective(900px) rotateY(${{x * amt}}deg) rotateX(${{-y * amt}}deg) scale(1.02)`; }});
    c.addEventListener('pointerleave', () => c.style.transform = ''); }});
  magnet();
}}
</script></body></html>'''
open(os.path.join(HERE, 'index.html'), 'w').write(page)
print(os.path.join(HERE, 'index.html'))
