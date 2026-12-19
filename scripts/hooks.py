"""Draw hook options on one frame in Connor's Instagram style, side by side, numbered.
Usage: hooks.py <reel-name> <clip-name> <seconds> "hook one" "hook/two lines" "hook three"
Use "/" for a line break. Writes ~/reel-machine/hooks/<reel-name>-hooks.png"""
import sys, os, subprocess, re
os.environ['PATH'] = '/opt/homebrew/bin:/usr/local/bin:' + os.environ.get('PATH', '')
from PIL import Image, ImageDraw, ImageFont
REEL = os.environ.get('REEL_HOME', os.path.expanduser('~/reel-machine'))
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name, clip, t, *hooks = sys.argv[1:]
BAD = re.compile(r'(pov|follow|subscribe|link in bio|wait for it|!|[\U0001F300-\U0001FAFF\u2600-\u27BF])', re.I)
for h in hooks:
    if BAD.search(h): sys.exit(f'REFUSED hook "{h}": no POV, no emoji, no "!", no calls to action (Connor style rules).')
os.makedirs(f'{REEL}/hooks', exist_ok=True)
bg = f'{REEL}/hooks/_{name}_bg.png'
subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',f'{REEL}/work/{clip}.mp4','-vf',
    'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920','-frames:v','1',bg],check=True)
font = f'{KIT}/template/assets/fonts/SofiaSansCondensed-VF.ttf'
f = ImageFont.truetype(font, 76)
try: f.set_variation_by_axes([470])
except Exception: pass
big = ImageFont.truetype(font, 140)
tiles = []
for i, h in enumerate(hooks, 1):
    im = Image.open(bg).convert('RGB'); d = ImageDraw.Draw(im); y = 430
    for ln in [x.strip() for x in h.split('/')]:
        l, tp, r, b = d.textbbox((0, 0), ln, font=f); w = r - l
        x0 = (1080 - (w + 60)) // 2
        d.rounded_rectangle([x0, y, x0 + w + 60, y + 111], radius=20, fill=(0, 0, 0))
        d.text((x0 + 30 - l, y + 20 - tp), ln, font=f, fill=(255, 255, 255)); y += 111
    d.rounded_rectangle([40, 1650, 240, 1850], radius=30, fill=(255, 212, 0)); d.text((95, 1660), str(i), font=big, fill=(0, 0, 0))
    tiles.append(im.resize((360, 640)))
sheet = Image.new('RGB', (370 * len(tiles) + 10, 660), (20, 20, 20))
for i, tl in enumerate(tiles): sheet.paste(tl, (10 + i * 370, 10))
out = f'{REEL}/hooks/{name}-hooks.png'; sheet.save(out); os.remove(bg); print(out)
