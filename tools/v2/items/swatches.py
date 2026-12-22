"""Colour and finish swatches for the shop: one picture with a 72 px tile for every material a catalog item can be ordered in.
  python3 tools/v2/items/swatches.py      writes app/v2/catalog/swatches.webp and swatches.json {size, cols, at:{material:[n, "#average"]}}
Each tile is the real texture, cropped to about a hand's width, times the material colour. Run it after changing slots or materials."""
import json, os, math, glob
from PIL import Image, ImageDraw
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(HERE, '..', '..', '..', 'app', 'v2'); A = os.path.join(APP, 'assets'); S = 72; COLS = 12
mats = json.load(open(os.path.join(A, 'materials.json')))
for f in sorted(glob.glob(os.path.join(HERE, '*_materials.json'))): mats.update(json.load(open(f)))
names = []
for f in sorted(glob.glob(os.path.join(HERE, '*.json'))):
    if f.endswith('_materials.json'): continue
    js = json.load(open(f))
    if isinstance(js, list):
        for it in js:
            for s in it.get('slots') or []:
                for o in s['opts']:
                    if o[0] not in names: names.append(o[0])
names.sort(); missing = [n for n in names if n not in mats]; names = [n for n in names if n in mats]
rgb = lambda h: np.array([int(h.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)]) / 255.
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - .055)
out = Image.new('RGB', (COLS * S, math.ceil(len(names) / COLS) * S)); at = {}
for i, n in enumerate(names):
    m = mats[n]; col = lin(rgb(m.get('color', '#ffffff'))); t = m.get('tex'); img = np.ones((S, S, 3))
    if t:
        p = os.path.join(A, m.get('texBase', 'tex/'), t + '_a.webp')
        if os.path.exists(p):
            im = Image.open(p).convert('RGB'); tile = m.get('tile', [1, 1]); art = n.startswith('art_') or t in ('dc_bloom', 'dc_arches', 'dc_stripe', 'dc_runner', 'dc_orbit') or 'print' in n; ft = max(tile) if art else 1.0 if 'rug' in n or 'weave' in n else .75
            w = max(8, min(im.width, round(im.width * ft / tile[0]))); h = max(8, min(im.height, round(im.height * ft / tile[1]))); q = min(w, h) if art else None
            if q: w = h = q
            img = lin(np.asarray(im.crop((0, 0, w, h)).resize((S, S), Image.LANCZOS)) / 255.)
    c = img * col
    if m.get('metal'): g = np.linspace(-1, 1, S); x = np.add.outer(g, g) / 2; c = c * (.72 + .75 * np.exp(-((x + .25) / .22) ** 2) + .35 * np.exp(-((x - .55) / .18) ** 2))[..., None] * .82
    c = np.clip(srgb(np.clip(c, 0, 1)), 0, 1); out.paste(Image.fromarray((c * 255).astype('uint8')), (i % COLS * S, i // COLS * S)); at[n] = [i, '#%02x%02x%02x' % tuple(int(round(v * 255)) for v in c.reshape(-1, 3).mean(0))]
out.save(os.path.join(APP, 'catalog', 'swatches.webp'), quality=82, method=6); json.dump({'size': S, 'cols': COLS, 'rows': math.ceil(len(names) / COLS), 'at': at}, open(os.path.join(APP, 'catalog', 'swatches.json'), 'w'), separators=(',', ':'))
print(len(names), 'swatches', os.path.getsize(os.path.join(APP, 'catalog', 'swatches.webp')) // 1024, 'kB', 'no material yet: ' + ', '.join(missing) if missing else '')
