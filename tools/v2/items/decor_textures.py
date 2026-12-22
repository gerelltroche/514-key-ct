"""Textures for the decor group:  python3 tools/v2/items/decor_textures.py [stem ...]
Same rules as tools/v2/textures.py (feet, seamless unless noted, absolute roughness), written to app/v2/assets/items/tex/.
All rugs, prints and leaves are our own designs, drawn here in code. Rugs and prints map once: UV 0..tile.
dc_leaf is an atlas, 4 x 4 cells of 0.25: see LEAF in decor.py. Averages go to stdout; decor_materials.json holds solved tints."""
import os, sys, math, time, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import textures as T
from textures import lin, mix, ss, TAU, Tex, stroke, wash, glaze, paper, canvas
from scipy import ndimage as ndi
T.OUT = os.path.join(T.ROOT, 'app', 'v2', 'assets', 'items', 'tex')
G = {}
def gen(w, h, tw, th):
    def d(f): G['dc_' + f.__name__] = (f, w, h, tw, th); return f
    return d
def save(s, *a, **k): T.save(s.stem, s, *a, **k)

# ---------- drawing board: flat colour in feet, y up ----------
class Board:
    def __init__(b, s, bg, ss_=2):
        b.s, b.k = s, ss_; b.im = Image.new('RGB', (s.w * ss_, s.h * ss_), bg); b.d = ImageDraw.Draw(b.im); b.sx = s.w * ss_ / s.tw; b.sy = s.h * ss_ / s.th
    def P(b, pts): return [(x * b.sx, (b.s.th - y) * b.sy) for x, y in pts]
    def poly(b, pts, col): b.d.polygon(b.P(pts), fill=col)
    def line(b, pts, w, col):
        q = b.P(pts); r = w * b.sx / 2; b.d.line(q, fill=col, width=max(1, round(w * b.sx)), joint='curve')
        for x, y in (q[0], q[-1]): b.d.ellipse((x - r, y - r, x + r, y + r), fill=col)
    def disc(b, x, y, r, col, ry=None):
        (X, Y), = b.P([(x, y)]); rx, ry = r * b.sx, (ry or r) * b.sy; b.d.ellipse((X - rx, Y - ry, X + rx, Y + ry), fill=col)
    def rect(b, x0, y0, x1, y1, col): b.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], col)
    def lin(b, knots=None):
        im = b.im.resize((b.s.w, b.s.h), Image.LANCZOS) if not knots else b.im.resize((round(b.s.tw / knots), round(b.s.th / knots)), Image.BOX).resize((b.s.w, b.s.h), Image.BICUBIC)
        a = np.asarray(im).astype(float) / 255; return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
def curve(pts, n=14):
    p = [np.array(q, float) for q in pts]; p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, n, endpoint=False): out.append(.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t * t + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    return [tuple(q) for q in out + [p[-2]]]
def petal(x, y, a, L, W, tip=.6, n=16):
    """Leaf or petal outline from its base at x, y pointing along a. tip > .5 puts the widest part further out."""
    r, l = [], []
    for i in range(n + 1):
        t = i / n; w = W / 2 * math.sin(math.pi * t ** (math.log(.5) / math.log(tip))) ** .8 if 0 < i < n else 0
        c, q = math.cos(a), math.sin(a); r.append((x + c * L * t - q * w, y + q * L * t + c * w)); l.append((x + c * L * t + q * w, y + q * L * t - c * w))
    return r + l[::-1]
def leafy(b, x, y, a, L, W, col, rib, side=5):
    b.poly(petal(x, y, a, L, W, .42), col); c, q = math.cos(a), math.sin(a); b.line([(x, y), (x + c * L * .92, y + q * L * .92)], L * .03, rib)
    for k in range(1, side + 1):
        t = k / (side + 1.4); h = W * .34 * math.sin(math.pi * t ** .8)
        for s in (-1, 1): b.line([(x + c * L * t, y + q * L * t), (x + c * L * (t + .16) - s * q * h, y + q * L * (t + .16) + s * c * h)], L * .016, rib)
def flower(b, x, y, R, cols, n=7, a0=0., layers=3, r=None):
    """Open bloom from rings of petals, darkest outside."""
    r = r or np.random.default_rng(int(x * 97 + y * 31))
    for k in range(layers):
        RR = R * (1 - .27 * k); m = max(5, n - k); da = a0 + k * .45
        for i in range(m):
            a = da + TAU * i / m + r.uniform(-.07, .07); L = RR * r.uniform(.92, 1.08); W = L * 1.45 * math.sin(math.pi / m) * 1.75
            b.poly(petal(x, y, a, L * 1.05, W * 1.08, .66), cols[-1]); b.poly(petal(x, y, a, L, W, .66), cols[min(k, len(cols) - 3)])
            c, q = math.cos(a), math.sin(a)
            for o in (-.16, 0, .16): b.line([(x + c * L * .3, y + q * L * .3), (x + math.cos(a + o) * L * .74, y + math.sin(a + o) * L * .74)], R * .018, cols[-1])
    b.disc(x, y, R * .20, cols[-1]); b.disc(x, y, R * .16, cols[-2])
    for i in range(9): b.disc(x + R * .105 * math.cos(i * .7), y + R * .105 * math.sin(i * .7), R * .022, cols[-1])

# ---------- rugs ----------
def woven(s, c, knot=.022, amp=.26, wear=.0, abr=.02, h0=.0035, kb=(170, 90, 4), rough=.95, mean=None, bright=1.):
    """Turn a flat design into knotted pile: tufts, weft rows, dye-lot bands, a little wear."""
    pl, t = T.pile(s, knot, amp); rows = .5 + .5 * np.cos(s.V * TAU / (knot * 2)); ab = np.repeat(s.noise(.3, 2.5, .6, 4, 1)[:, :1], s.w, 1) * abr + abr * .6 * s.noise(.3, 2.5, .6, 4, 1)
    if wear: g = c.reshape(-1, 3).mean(0); w = np.clip(wear * (1 + .7 * s.noise(.2, 3, .6) + .5 * s.noise(4, 22, 0, 1.5, 1)), 0, .9); c = mix(c, g * .4 + lin('#d9cdbb') * .6, w)
    save(s, (c * bright * (1 + ab)[..., None] * (pl * (.95 + .05 * rows))[..., None]), h0 * t + .0012 * rows, rough, kb, .65, mean)
@gen(1024, 1024, 4, 4)
def wool(s):
    """Plain loop-pile wool, slightly heathered, fine ribs across. Neutral, tinted."""
    pu, pv = 4 / 96, 4 / 128; r = np.floor(s.V / pv); u = s.U + .5 * pu * (r % 2) + .004 * s.noise(3, 14); lu, lv = (u / pu) % 1 - .5, (s.V / pv) % 1 - .5; bump = np.sqrt(np.clip(1 - (lu * 1.9) ** 2 - (lv * 1.75) ** 2, 0, 1)); i = (np.floor(u / pu) % 96 + 96 * (r % 128)).astype(int); ti = s.per(i, 96 * 128)
    lay = s.noise(.25, 1.6, .5); c = 1 + .16 * (bump - .6) + .06 * ti + .035 * lay + .05 * s.noise(30, 120, 0, 1, 3); w = .02 * ti
    save(s, np.stack([c * (1 + w), c, c * (1 - w)], -1), .008 * bump ** .8 + .0016 * ti + .003 * s.noise(1, 5), .96, (230, 170, 8), .8, .74)
@gen(1024, 1024, 3, 3)
def jute(s):
    """Hand-woven jute boucle: fat twisted cords passing over and under, uneven, with stray fibres."""
    nu, nv = 40, 60; pu, pv = 3 / nu, 3 / nv; w1, w2 = .007 * s.noise(.6, 4), .005 * s.noise(.6, 4); U, V = s.U + w1, s.V + w2; r = np.floor(V / pv); u = U + (r % 2) * pu / 2; lu, lv = (u / pu) % 1 - .5, (V / pv) % 1 - .5; i = (np.floor(u / pu) % nu + nu * (r % nv)).astype(int)
    b = np.sqrt(np.clip(1 - (lu * 1.75) ** 2 * .9 - (lv * 1.98) ** 2, 0, 1)); tw = np.sin((lu * pu + lv * pv * 1.1) * TAU / .015 + s.per(i, nu * nv, 0, 6)); fib = s.noise(40, 160, 0, 1, 4)
    ti = s.per(i, nu * nv); base, dk = lin('#b7986a'), lin('#4c3a25'); hue = mix(base, lin('#cfb58a'), np.clip(.35 + .4 * ti + .1 * s.noise(.2, 1.2), 0, 1)); c = mix(dk, hue, ss(.0, .62, b)) * (1 + .11 * tw + .09 * fib + .07 * ti)[..., None]
    save(s, c, .014 * b * (1 + .12 * ti) + .0012 * tw * b + .0008 * fib, .93, (330, 210, 8), 1.0)
@gen(1024, 1024, 3.5, 3.5)
def shag(s):
    """Long soft pile seen from above: locks that part and lean. Neutral, tinted."""
    z, i, t, c = s.splat(9500, .22, .030, curve=.9, nl=64, nw=11, zfun=lambda T_: .75 * np.sin(np.clip(T_, 0, 1) * 2.0)); lock = s.noise(2, 7); id_ = np.where(i < 0, 0, i); ti = s.rng.uniform(-1, 1, 9500)[id_]
    z = np.where(i < 0, 0, z); sh = ss(.15, 1.35, z); a = .30 + .62 * sh + .07 * ti + .10 * np.tanh(lock) - .06 * np.abs(c); save(s, a, .034 * z + .012 * lock, .97, (300, 240, 6), 1.0, .70)
@gen(820, 1024, 8, 10)
def bloom(s):
    """Maximalist garden: outsize blooms over ink, crowded with leaves, ringed by a scalloped border."""
    ink, plum = '#1c2438', '#4b1f3a'; b = Board(s, plum); r = np.random.default_rng(12)
    b.rect(0, 0, 8, 10, '#d9a441'); b.rect(.12, .12, 7.88, 9.88, '#7a2338')
    def border(L, f):
        n = round(L / .5)
        for k in range(n): f((k + .5) * L / n)
    def tile(x, y): b.disc(x, y, .2, '#e8b9a6'); b.disc(x, y, .135, '#1f5a5c'); b.disc(x, y, .06, '#e3b04b')
    border(8, lambda q: (tile(q, .37), tile(q, 9.63))); border(9.26, lambda q: (tile(.37, .37 + q), tile(7.63, .37 + q)))
    b.rect(.62, .62, 7.38, 9.38, '#e3b04b'); b.rect(.68, .68, 7.32, 9.32, ink)
    pal = [(['#b8323c', '#d9544d', '#ee8a72', '#f3c25a', '#4a1424'], 1.0), (['#c96a86', '#e39aa9', '#f3c9c6', '#e0a43a', '#6a2540'], .95), (['#d98a2b', '#ecab45', '#f5cf80', '#8b2e3a', '#6b3411'], .8), (['#e9dcc6', '#f3ead9', '#fbf6ea', '#d9973a', '#8a7560'], .78), (['#5f7fb0', '#86a4c9', '#b7cbe0', '#f0c765', '#243457'], .72), (['#7d3f8a', '#a067a8', '#caa0cc', '#f0c765', '#371a45'], .7)]
    pts = []; tries = 0
    while tries < 6000:
        tries += 1; k = 0 if len(pts) < 3 else int(r.integers(0, 6)); R = pal[k][1] * r.uniform(.72, 1.02) * (1 if len(pts) < 16 else .52); x, y = r.uniform(.72, 7.28), r.uniform(.72, 9.28)
        if all(math.hypot(x - a, y - c) > (R + q) * .93 for a, c, q, _ in pts): pts.append((x, y, R, k))
    gr = [('#2f6b4f', '#8fb27a'), ('#1f5a5c', '#7fb0a5'), ('#567a3a', '#b9c878'), ('#24503a', '#6f9a68')]
    def clip(f): f()
    for x, y, R, k in pts:                                           # stems and leaves first, so blooms sit on them
        for j in range(6 if R > .5 else 4): a = r.uniform(0, TAU); g = gr[r.integers(4)]; L = R * r.uniform(.8, 1.15); q0 = R * .62; leafy(b, x + math.cos(a) * q0, y + math.sin(a) * q0, a + r.uniform(-.5, .5), L, L * .42, *g)
    for _ in range(90):
        x, y = r.uniform(.8, 7.2), r.uniform(.8, 9.2)
        if all(math.hypot(x - a, y - c) > q * .9 for a, c, q, _ in pts): b.disc(x, y, r.uniform(.03, .06), ['#e3b04b', '#ee8a72', '#b7cbe0'][r.integers(3)])
    for x, y, R, k in sorted(pts, key=lambda p: p[2]): flower(b, x, y, R, pal[k][0], n=9 if R > .7 else 7, a0=r.uniform(0, 1), layers=4 if R > .6 else 3)
    im = np.asarray(b.im).copy(); m = Image.new('L', b.im.size, 0); q = b.P([(.68, .68), (7.32, 9.32)]); ImageDraw.Draw(m).rectangle((q[0][0], q[1][1], q[1][0], q[0][1]), fill=255)   # keep leaves inside the border
    b2 = Board(s, '#d9a441'); b2.rect(.12, .12, 7.88, 9.88, '#7a2338'); b = b2; border(8, lambda q: (tile(q, .37), tile(q, 9.63))); border(9.26, lambda q: (tile(.37, .37 + q), tile(7.63, .37 + q))); b2.rect(.62, .62, 7.38, 9.38, '#e3b04b')
    b2.im.paste(Image.fromarray(im), (0, 0), m); woven(s, b2.lin(.021), .024, .24, .05, .02, kb=(230, 90, 4), bright=.92)
@gen(820, 1024, 8, 10)
def arches(s):
    """Midcentury geometry: quarter rounds and half rounds on a 2 ft grid, warm and muted."""
    pal = ['#d7c6a5', '#c9772f', '#8b4a2b', '#5d6b45', '#e0a93f', '#2f4a4e', '#efe6d3']; b = Board(s, pal[0]); r = np.random.default_rng(31)
    last = None
    for j in range(5):
        for i in range(4):
            x, y = i * 2, j * 2; c = [int(v) for v in r.permutation(7)[:4]]; bg = c[0] if c[0] != last else c[3]; last = bg; b.rect(x, y, x + 2, y + 2, pal[bg]); k = int(r.integers(0, 4)); q = int(r.integers(0, 4)); o = [v for v in c if v != bg]
            cx, cy = [(x, y), (x + 2, y), (x + 2, y + 2), (x, y + 2)][q]; tmp = Board(s, '#000000')
            def ring(X, Y, rs, cs):
                box = b.P([(x, y + 2), (x + 2, y)]); lay = b.im.crop((int(round(box[0][0])), int(round(box[0][1])), int(round(box[1][0])), int(round(box[1][1])))); d = ImageDraw.Draw(lay); ox, oy = box[0]
                for R, col in zip(rs, cs): (px, py), = b.P([(X, Y)]); d.ellipse((px - ox - R * b.sx, py - oy - R * b.sy, px - ox + R * b.sx, py - oy + R * b.sy), fill=pal[col])
                b.im.paste(lay, (int(round(ox)), int(round(oy))))
            if k == 0: ring(cx, cy, (2, 1.5, 1.0, .5), (o[0], bg, o[1], bg))
            elif k == 1: ring(cx, cy, (2, 1.0), (o[0], o[1]))
            elif k == 2: ring(x + 1, (y, y + 2)[q % 2], (1, .66, .33), (o[0], bg, o[1]))
            else: ring(x + 1, y + 1, (.86, .52, .2), (o[0], o[1], bg))
    woven(s, b.lin(.022), .025, .25, .06, .03, kb=(190, 90, 4))
@gen(820, 1024, 8, 10)
def stripe(s):
    """Coastal flatweave: uneven sea-blue and sand stripes on natural white, with thin ticking lines."""
    b = Board(s, '#ece6d9'); y = .25; r = np.random.default_rng(4); seq = [('#3f6680', .62), ('#8fb0bd', .22), ('#c8b48e', .10), ('#8fb0bd', .10), ('#3f6680', .16)]
    while y < 9.6:
        for c, w in seq: b.rect(0, y, 8, y + w, c); y += w + .14
        for _ in range(3): b.rect(0, y, 8, y + .025, '#3f6680'); y += .10
        y += .42
    X, V = s.U, s.V; n = .031; r_ = np.floor(V / n); lu, lv = ((X + r_ % 2 * .026) / .052) % 1 - .5, (V / n) % 1 - .5; bmp = np.sqrt(np.clip(1 - (lu * 1.8) ** 2 - (lv * 1.9) ** 2, 0, 1)); wob = b.lin(); dv = .007 * s.noise(.3, 6); wob = np.stack([s.warp(wob[..., k], 0, dv) for k in range(3)], -1)
    ab = np.repeat(s.noise(.6, 9, .3, 4, 1)[:, :1], s.w, 1); save(s, wob * (1 + .20 * (bmp - .6) + .03 * ab + .05 * s.noise(20, 48, 0, 1, 4))[..., None], .006 * bmp, .94, (190, 130, 4), .8)
@gen(384, 1024, 3, 8)
def runner(s):
    """Tribal-feeling runner of our own: stepped lozenges down the middle, comb borders, madder and indigo."""
    ink, red, sand, gold, teal = '#26304a', '#8e3a2e', '#dccaa8', '#c58a3a', '#3f6a6a'; b = Board(s, ink)
    b.rect(.10, .10, 2.90, 7.90, sand); b.rect(.14, .14, 2.86, 7.86, red); b.rect(.44, .44, 2.56, 7.56, sand); b.rect(.48, .48, 2.52, 7.52, ink)
    for k in range(26):
        y = .29 + k * 7.42 / 25; q = .085
        for x in (.29, 2.71): b.poly([(x - q, y), (x, y + q), (x + q, y), (x, y - q)], (gold, sand)[k % 2])
    for k in range(9):
        x = .29 + k * 2.42 / 8; q = .085
        for y in (.29, 7.71): b.poly([(x - q, y), (x, y + q), (x + q, y), (x, y - q)], (gold, sand)[k % 2])
    st = .062
    def step(cx, cy, n, col, kx=1., ky=1.3):
        for i in range(-n, n + 1): w = (n - abs(i) + .5) * st * kx; b.rect(cx - w, cy + (i - .5) * st * ky, cx + w, cy + (i + .52) * st * ky, col)
    for k in range(4):
        cy = 1.36 + k * 1.76; a, c = ((red, gold), (teal, sand))[k % 2]
        for n, col in ((13, sand), (12, a), (9, ink), (8, c), (5, a), (3, sand), (1, ink)): step(1.5, cy, n, col, .92, 1.04)
        for sx in (-1, 1):
            for n, col in ((5, sand), (4, (gold, red)[k % 2]), (2, ink)): step(1.5 + sx * .70, cy + .88, n, col)
            for j in range(3): b.rect(1.5 + sx * (.80 + j * .07) - .014, cy - .25 + j * .07, 1.5 + sx * (.80 + j * .07) + .014, cy + .25 - j * .07, gold)
    woven(s, b.lin(.021), .024, .26, .17, .06, kb=(110, 50, 4))
@gen(1024, 1024, 6, 6)
def braid(s):
    """Round braided rug, drawn once over 6 x 6 ft: one long plait wound outward. Neutral, tinted."""
    x, y = s.U - 3, s.V - 3; r = np.hypot(x, y) + .006 * s.noise(.4, 3); th = np.arctan2(y, x); p = 3 / 24; sp = r / p + th / TAU; row = np.floor(sp); f = sp - row - .5; L = np.maximum((row + .5 - th / TAU) * p, .05); n = np.maximum(5, np.round(TAU * (row + .5) * p / .115))
    ph = th * n / TAU + np.abs(f) * 1.25 + row * .37 + .5 * (f > 0); k = np.floor(ph); lu = ph - k - .5; e = np.hypot((np.abs(f) - .24) * 3.5, lu * 1.75); b = np.sqrt(np.clip(1 - e * e, 0, 1)); hsh = np.sin(k * 12.9898 + row * 78.233 + (f > 0) * 37.7) * 43758.5; hsh = hsh - np.floor(hsh)
    fib = np.sin((r * np.sign(f) * .8 + th * L) * TAU / .022); gr = ss(.5, .40, np.abs(f)); c = (.30 + .70 * ss(0, .7, b)) * (.72 + .28 * gr) * (1 + .20 * (hsh - .5) + .06 * fib + .05 * s.noise(20, 80)); save(s, c, .020 * b + .012 * gr + .001 * fib * b, .94, (300, 210, 6), 1.0, .64)
@gen(820, 1024, 8, 10)
def orbit(s):
    """Space-age rug: a low sun and its rings cropped off-centre, in tangerine, plum and cream."""
    b = Board(s, '#efe3cd')
    for cx, cy, seq in ((2.6, 3.4, [(3.6, '#5a2742'), (3.2, '#a63a35'), (2.8, '#dd6b2c'), (2.4, '#f0a03c'), (2.0, '#f6cf7c'), (1.6, '#efe3cd'), (1.2, '#dd6b2c')]), (6.6, 8.4, [(1.5, '#2d5560'), (1.2, '#6fa3a0'), (.9, '#efe3cd'), (.6, '#dd6b2c')])):
        for R, c in seq: b.disc(cx, cy, R, c)
    for k in range(3): b.line([(-.2, 8.7 - k * .3), (8.2, 6.0 - k * .3)], .11, ('#5a2742', '#dd6b2c', '#6fa3a0')[k])
    for x, y, q in ((7.1, 1.1, .32), (6.3, 1.9, .16), (1.0, 9.1, .24)): b.disc(x, y, q, '#5a2742')
    woven(s, b.lin(.02), .026, .26, .0, .015, h0=.006, kb=(170, 110, 4))

# ---------- leaves: atlas of 4 x 4 cells, base at the bottom, tip at the top, no holes ----------
LEAFCELL = {'fig': (0, 0), 'fig2': (1, 0), 'mon': (2, 0), 'mon2': (3, 0), 'snake': (0, 1), 'snake2': (1, 1), 'pothos': (2, 1), 'pothos2': (3, 1), 'palm': (0, 2), 'palm2': (1, 2), 'succ': (2, 2), 'succ2': (3, 2), 'olive': (0, 3), 'olive2': (1, 3), 'grass': (2, 3), 'dry': (3, 3)}
@gen(1024, 1024, 4, 4)
def leaf(s):
    n = 256; A = np.zeros((1024, 1024, 3)); H = np.zeros((1024, 1024)); R = np.zeros((1024, 1024)) + .5; u = (np.arange(n) + .5) / n * 2 - 1; v = 1 - (np.arange(n) + .5) / n; U, V = np.meshgrid(u, v); X = np.abs(U)
    def veins(k, slope, wd, bend=.35, wav=.0): p = (V - slope * X - bend * X * X * .4 + wav) * k; f = np.abs(p - np.round(p)); return np.exp(-(f / (k * wd)) ** 2) * ss(-.02, .06, V) * ss(1.02, .9, X), np.sin(np.pi * (p - np.floor(p)))
    for name, (cx, cy) in LEAFCELL.items():
        rr = zlib.crc32(name.encode()); N = lambda lo, hi, b=.5: np.asarray(s.noise(lo, hi, b))[(rr % 700):(rr % 700) + n, (rr // 7 % 700):(rr // 7 % 700) + n]; two = name.endswith('2'); mid = np.exp(-(X / .030) ** 2)
        blot = .5 + .22 * N(1, 6); edge = ss(.86, 1, X)
        if name[:3] == 'fig':
            v1, w1 = veins(8.5, .42, .010); v2, _ = veins(8.5 * 3, -.1, .004); a = mix(lin('#2c4f22'), lin('#4c7a34') if not two else lin('#6a9a44'), blot); a = mix(a, lin('#a8bf72'), np.clip(v1 * .75 + mid, 0, 1)); a = mix(a, lin('#6d9550'), v2 * .22); h = .016 * w1 ** .5 - .010 * v1 - .012 * mid - .002 * v2; ro = .36 + .1 * blot
        elif name[:3] == 'mon':
            v1, w1 = veins(6, .5, .009); a = mix(lin('#1c4a24'), lin('#2f6a30') if not two else lin('#58933f'), blot); a = mix(a, lin('#8db86a'), np.clip(v1 * .6 + mid * .9, 0, 1)); h = .012 * w1 ** .5 - .008 * v1 - .012 * mid; ro = .30 + .1 * blot
        elif name[:5] == 'snake':
            bd = np.sin((V * 21 + .42 * N(1, 4) + .16 * N(8, 24) + .30 * np.sin(U * 4 + 1)) * 6.283); a = mix(lin('#2d4c36'), lin('#8fa98a'), ss(-.1, .8, bd + .40 * N(3, 14))); a = a * (1 + .07 * N(2, 18))[..., None]
            if not two: a = mix(a, lin('#cfc36c'), ss(.70, .78, X + .02 * N(2, 10)))
            h = .003 * N(3, 30) - .02 * (1 - X ** 2); ro = .42 + 0 * V
        elif name[:3] == 'pot':
            v1, w1 = veins(6, .55, .009); a = mix(lin('#3c7330'), lin('#79a644') if two else lin('#4f8a38'), blot); sp = ss(.75 if two else 1.7, 1.2 if two else 2.2, N(2, 9, .7) + .4 * N(8, 22)); a = mix(a, lin('#dfe0a0'), sp * .85); a = mix(a, lin('#a9c578'), np.clip(v1 * .3 + mid * .8, 0, 1)); h = .010 * w1 ** .5 - .005 * v1 - .010 * mid; ro = .34 + 0 * V
        elif name[:4] == 'palm':
            st = np.cos(U * np.pi * 7); a = mix(lin('#38602a'), lin('#6c9441') if not two else lin('#8ea851'), np.clip(blot + .25 * ss(.3, 1, V), 0, 1)); a = a * (1 + .10 * st)[..., None]; a = mix(a, lin('#a88f52'), ss(.93, 1.0, V + .03 * N(2, 8))); a = mix(a, lin('#a9bd6d'), mid * .8); h = .006 * st - .014 * mid; ro = .46 + 0 * V
        elif name[:4] == 'succ':
            a = mix(lin('#6f9a86') if not two else lin('#7f9a5a'), lin('#a9c4ae') if not two else lin('#b9c88a'), np.clip(blot, 0, 1)); a = mix(a, lin('#b5596a') if not two else lin('#c9803f'), ss(.72, 1.0, np.maximum(V, X * .92)) * .75); h = .02 * np.sqrt(np.clip(1 - X * X, 0, 1)) + .001 * N(8, 40); ro = .55 + 0 * V
        elif name[:5] == 'olive':
            a = mix(lin('#66784f'), lin('#8b9a6c') if not two else lin('#b4bba0'), np.clip(blot, 0, 1)); a = mix(a, lin('#c3cba4'), mid); h = -.012 * mid + .002 * N(6, 30); ro = .55 + 0 * V
        else:
            g = name == 'grass'; st = np.cos(U * np.pi * 5); a = mix(lin('#7c8a4a') if g else lin('#b89d6d'), lin('#a5a868') if g else lin('#d8c79c'), np.clip(blot + .3 * V, 0, 1)) * (1 + .1 * st)[..., None]; h = .004 * st; ro = .7 + 0 * V
        a = a * (1 + .035 * N(12, 60))[..., None]; a = a * (1 - .18 * edge)[..., None] if name[:5] != 'snake' else a; y0, x0 = (3 - cy) * n, cx * n; A[y0:y0 + n, x0:x0 + n] = a; H[y0:y0 + n, x0:x0 + n] = h; R[y0:y0 + n, x0:x0 + n] = ro
    save(s, A, H, R, (150, 90, 10), .8)

# ---------- cloth, weave, stone ----------
@gen(512, 512, .5, .5)
def weave(s):
    """Basket weave: flat rush strands over round stakes, pairs alternating. Neutral, tinted."""
    nu, nv = 6, 12; pu, pv = .5 / nu, .5 / nv; r = np.floor(s.V / pv); u = s.U + pu * (r % 2) * 1.0 + .002 * s.noise(4, 20); lu = (u / (2 * pu)) % 1 - .5; lv = (s.V / pv) % 1 - .5; over = np.cos(lu * TAU); b = np.sqrt(np.clip(1 - (lv * 2.02) ** 2, 0, 1)); i = (np.floor(u / (2 * pu)) % (nu // 2) + (nu // 2) * (r % nv)).astype(int); ti = s.per(i, nu // 2 * nv); fib = s.noise(60, 300, 0, 1, 7)
    d = b * (.55 + .45 * over); c = .26 + .85 * ss(-.05, .85, d) + .13 * ti * b + .10 * fib; save(s, np.stack([c, c * (1 - .02 * ti), c * (1 - .05 * ti - .02)], -1), .010 * d + .0006 * fib, .78, (70, 60, 6), 1.1, .42)
@gen(512, 512, .8, .8)
def knit(s):
    """Chunky stockinette knit: columns of V stitches with plied yarn. Neutral, tinted."""
    nu, nv = 10, 12; pu, pv = .8 / nu, .8 / nv; lu = (s.U / pu) % 1 - .5; sg = np.sign(lu); V = s.V + np.abs(lu) * pu * 1.15 + .001 * s.noise(3, 20); lv = (V / pv) % 1 - .5; e = np.hypot((np.abs(lu) - .25) * 3.7, lv * 1.75 - .0); b = np.sqrt(np.clip(1 - e * e, 0, 1)); ply = np.sin((s.V * 1.0 + sg * s.U * 1.6) * TAU / .02); fz = s.noise(40, 220)
    c = .34 + .70 * ss(0, .75, b) + .05 * ply * b + .06 * fz; save(s, c, .018 * b + .001 * ply * b + .0006 * fz, .97, (60, 60, 4), 1.1, .70)
@gen(512, 512, 1, 1)
def boucle(s):
    """Teddy fleece: small round tufts, each a swirl of fine curled fibre. Low contrast. Neutral, tinted."""
    du, dv = .011 * s.noise(4, 18), .011 * s.noise(4, 18); d, i, n = s.cells(.040, 2, 1, du=du, dv=dv); a = d[..., 0]; b = np.sqrt(np.clip(1 - (a / .034) ** 2, 0, 1)); gap = ss(0, .012, d[..., 1] - a); ti = s.per(i[..., 0], n)
    w = .008 * s.noise(10, 40), .008 * s.noise(10, 40); cur = 1 - np.abs(np.tanh(1.1 * s.warp(s.noise(28, 70), *w))); cur2 = 1 - np.abs(np.tanh(1.1 * s.warp(s.noise(18, 44), *w)))
    f = .55 * cur + .45 * cur2; c = .80 + .10 * b + .10 * gap + .20 * (f - .5) + .05 * ti + .04 * s.noise(2, 10); save(s, c, .007 * b * (.6 + .4 * gap) + .0045 * f + .004 * s.noise(3, 12), .98, (90, 75, 4), .9, .55)
@gen(512, 512, 2, 2)
def marble(s):
    """White stone with soft gray clouds and a few thin crossing veins."""
    w = .16 * s.noise(.5, 4, .8); a = s.noise(.5, 3, .8); v = np.exp(-np.abs(s.warp(a, w, w)) * 16); v2 = np.exp(-np.abs(s.warp(s.noise(.5, 4, .6), w, -w)) * 22); c = mix(lin('#e9e7e2'), lin('#c9c8c5'), np.clip(.35 + .2 * s.noise(.5, 3, 1), 0, 1)); c = mix(c, lin('#83817f'), np.clip(.65 * v + .4 * v2, 0, .8)); save(s, c, .00002 * s.noise(8, 40), .16 + .02 * s.noise(2, 20), (40, 6, 6), .3)
@gen(512, 512, 1.5, 1.5)
def terrazzo(s):
    """Stone chips in pale binder, for planters and tops."""
    c = np.ones((s.h, s.w, 3)) * lin('#e6dfd3') * (1 + .03 * s.noise(4, 60))[..., None]; cols = [lin(x) for x in ('#b86b4b', '#5f7a76', '#c9a25a', '#8d8579', '#40454a', '#f4efe6')]
    for size, keep in ((.085, .62), (.045, .5)):
        d, i, n = s.cells(size, 2, .95); m = ss(.10, .16, (d[..., 1] - d[..., 0]) / size + .05 * s.noise(10, 40)) * (s.rng.random(n)[i[..., 0]] < keep) * ss(.62, .55, d[..., 0] / size); k = s.rng.integers(0, 6, n)[i[..., 0]]; c = mix(c, np.array(cols)[k] * (1 + .06 * s.noise(10, 60))[..., None], m)
    save(s, c, .0001 * s.noise(20, 80), .42, (75, 8, 4), .3)
@gen(512, 512, .5, .5)
def grille(s):
    """Speaker cloth, fine and slightly heathered. Neutral, tinted."""
    a = np.sin(s.U * TAU * 60) * np.sin(s.V * TAU * 60); save(s, 1 + .22 * a + .10 * s.noise(20, 120) + .05 * s.noise(4, 20), .0012 * a, .92, (45, 40, 4), .8, .5)

# ---------- prints ----------
def prt(s, c, kb=60, rough=.6): save(s, c, canvas(s) * .6, rough, (kb, 8, 3), .3)
@gen(576, 768, 2.25, 3)
def art_shapes(s):
    """Balanced stones: warm flat forms with soft brush edges."""
    c = paper(s, '#ece4d6')
    for (x, y, rx, ry, a, col) in ((1.12, .62, .74, .34, .05, '#2e3a3d'), (1.02, 1.12, .52, .24, -.12, '#c46a3f'), (1.24, 1.50, .36, .20, .15, '#d9b48a'), (1.06, 2.02, .33, .33, 0, '#7f8f78'), (1.62, 2.42, .17, .17, 0, '#c9963d')): m, p = wash(s, x, y, rx, ry, a, .05); c = mix(c, lin(col) * (1 + .05 * s.noise(2, 30) + .05 * s.noise(.5, 5))[..., None], m)
    m, b = stroke(s, [(.42, 2.72), (.60, 1.8), (.46, .8), (.52, .28)], .012, 3, .3); prt(s, mix(c, lin('#2e3a3d'), m * .9), 45)
@gen(1024, 768, 4, 3)
def art_color(s):
    """Big expressive abstract: hot fields, cool scrapes, ink marks."""
    c = paper(s, '#efe7da'); r = np.random.default_rng(8)
    for x, y, rx, ry, a, col, k in ((.9, 2.0, 1.0, .75, .3, '#e08a7a', .85), (2.6, 2.1, 1.1, .7, -.2, '#e9b44c', .85), (3.3, .9, .8, .7, .4, '#2f7f86', .8), (1.6, .8, 1.1, .5, 0, '#8a3357', .8), (.45, .7, .5, .6, 0, '#f0c9b8', .7)): m, p = wash(s, x, y, rx, ry, a, .35); c = glaze(c, col, p * k)
    pal = ['#1c2438', '#d8492f', '#f3ead9', '#176b6b', '#f0b03c', '#e58fa0', '#7b2a4d', '#f3ead9']
    for k in range(26):
        x, y, a, L = r.uniform(.3, 3.7), r.uniform(.3, 2.7), r.normal(.3, .7), r.uniform(.4, 1.3); w = r.uniform(.05, .2); q = [(x + math.cos(a) * L * (t - .5), y + math.sin(a) * L * (t - .5) + r.normal(0, .09)) for t in (0, .33, .66, 1)]; m, b = stroke(s, q, w, 200 + k, r.uniform(.5, .95)); c = mix(c, lin(pal[k % 8]) * (1 + .16 * b)[..., None].clip(.5), m * .93)
    for k, P in enumerate(([(.5, .4), (1.2, 1.4), (2.0, 1.0), (2.6, 2.3), (3.5, 2.5)], [(3.7, .5), (3.0, 1.3), (3.3, 1.9), (2.4, 2.7)])): m, b = stroke(s, P, .022, 300 + k, .5); c = mix(c, lin('#1c2438'), m)
    prt(s, c, 110)
@gen(480, 640, 1.5, 2)
def art_leaf1(s):
    """Botanical study: arching fern frond, ink-green on cream."""
    b = Board(s, '#efe8d8', 3); g = ['#3f5f3c', '#54784a', '#6f8f58']; st = curve([(.72, .22), (.70, .7), (.80, 1.2), (1.02, 1.62), (1.18, 1.76)], 14); N_ = len(st)
    for k in range(5, N_ - 1):
        t = k / N_; (x, y), (x2, y2) = st[k], st[min(k + 1, N_ - 1)]; a = math.atan2(y2 - y, x2 - x); L = .50 * math.sin(math.pi * (.10 + .88 * t) ** .85) ** .8
        for sd in (-1, 1): aa = a + sd * (1.12 - .35 * t); b.poly(petal(x, y, aa, L, .058, .4), g[(k + (sd > 0)) % 3]); b.line([(x, y), (x + math.cos(aa) * L * .9, y + math.sin(aa) * L * .9)], .004, '#2c4630')
    b.line(st, .013, '#4b4a2c'); c = b.lin() * (1 + .05 * s.noise(3, 30) + .03 * s.noise(.6, 5))[..., None]; prt(s, c, 45)
@gen(480, 640, 1.5, 2)
def art_leaf2(s):
    """Botanical study: a poppy-like bloom, a bud and a seed head."""
    b = Board(s, '#efe8d8', 3)
    for P in ([(.74, .22), (.70, .8), (.78, 1.34)], [(.76, .24), (1.02, .7), (1.10, 1.02)], [(.72, .24), (.46, .7), (.40, 1.12)]): b.line(curve(P), .012, '#55683c')
    for x, y, a, L in ((.73, .55, 2.5, .46), (.75, .48, .5, .44), (.71, .82, 2.2, .34), (.90, .55, .1, .30), (.52, .62, 3.0, .3)): leafy(b, x, y, a, L, L * .34, '#6b8551', '#46603a', 6)
    r = np.random.default_rng(5)
    for k, (R, col) in enumerate(((.33, '#b9402f'), (.27, '#cf5a3e'), (.20, '#e0795a'))):
        for i in range(5): a = .3 + k * .6 + TAU * i / 5; b.poly(petal(.78, 1.42, a, R * r.uniform(.95, 1.05), R * 1.25, .72), '#8f2c22'); b.poly(petal(.78, 1.42, a, R * .965, R * 1.18, .72), col)
    b.disc(.78, 1.42, .06, '#2b2a24'); [b.disc(.78 + .085 * math.cos(i * .52), 1.42 + .085 * math.sin(i * .52), .010, '#2b2a24') for i in range(12)]
    b.disc(1.10, 1.09, .062, '#7f8d5a', .08); b.poly([(1.04, 1.16), (1.16, 1.16), (1.14, 1.19), (1.06, 1.19)], '#5b6238'); b.poly(petal(.40, 1.10, 1.7, .17, .10, .45), '#8a9a5e'); b.line([(.40, 1.12), (.385, 1.25)], .006, '#b9402f')
    c = b.lin() * (1 + .05 * s.noise(3, 30) + .035 * s.noise(.6, 5))[..., None]; prt(s, c, 45)
@gen(640, 960, 2, 3)
def art_space(s):
    """Retro travel-poster space: ringed giant over a striped desert, two moons."""
    b = Board(s, '#1b2447', 3); r = np.random.default_rng(3)
    for k, (R, col) in enumerate(((2.35, '#27315c'), (1.95, '#3a3a6e'), (1.58, '#5b4079'), (1.24, '#8a4a7c'))): b.disc(1.0, 1.15, R, col, R * .88)
    for _ in range(150): x, y = r.uniform(0, 2), r.uniform(1.4, 3); b.disc(x, y, r.choice([.004, .005, .009], p=[.6, .3, .1]), '#f6ead0')
    b.disc(1.02, 1.80, .60, '#e8743b')
    for k, (dy, h, col) in enumerate(((.44, .09, '#f0a24a'), (.26, .12, '#f6c876'), (.06, .08, '#d9542f'), (-.12, .13, '#f0a24a'), (-.34, .10, '#b93d33'), (-.50, .12, '#8e2f38'))):
        q = [(1.02 + math.sqrt(max(0, .36 - (dy + e) ** 2)) * sg, 1.80 + dy + e) for sg, es in ((-1, (0, h * .25, h * .5, h * .75, h)), (1, (h, h * .75, h * .5, h * .25, 0))) for e in es if abs(dy + e) <= .6]
        if len(q) > 2: b.poly(q, col)
    ring = lambda R0, a0, a1: [(1.02 + math.cos(t) * R0 * math.cos(-.32) - math.sin(t) * R0 * .20 * math.sin(-.32), 1.80 + math.cos(t) * R0 * math.sin(-.32) + math.sin(t) * R0 * .20 * math.cos(-.32)) for t in np.linspace(a0, a1, 60)]
    for R0, w, col in ((.96, .034, '#f6dfb0'), (.86, .020, '#e58a6a'), (.79, .012, '#f6dfb0')): b.line(ring(R0, math.pi, TAU), w, col); [b.line(q, w, col) for q in (ring(R0, -.02, .80 * (.62 / R0) + .1), ring(R0, math.pi - .80 * (.62 / R0) - .1, math.pi + .02))]
    b.disc(.36, 2.62, .12, '#f6dfb0'); b.disc(.41, 2.65, .105, '#1b2447'); b.disc(1.70, 2.50, .055, '#8fc4c0')
    hor = lambda y0, amp, sd: [(x, y0 + amp * math.sin(x * 2.1 + sd) + amp * .4 * math.sin(x * 5.3 + sd * 2)) for x in np.linspace(-.1, 2.1, 40)]
    for y0, amp, sd, col in ((1.02, .07, .4, '#c8523c'), (.86, .06, 2.2, '#a03a44'), (.68, .07, 3.6, '#6e2c4a'), (.44, .08, 5.2, '#40204a'), (.22, .05, 1.0, '#251838')): b.poly(hor(y0, amp, sd) + [(2.1, -.1), (-.1, -.1)], col)
    for x, y, h in ((.40, .84, .24), (.50, .80, .15), (1.62, .66, .30)): b.poly([(x - .030, y), (x + .030, y), (x + .006, y + h), (x - .006, y + h)], '#251838'); b.disc(x, y + h, .022, '#f6c876')
    c = b.lin() * (1 + .07 * s.noise(30, 150) + .03 * s.noise(1, 8))[..., None]; prt(s, c, 80)
@gen(480, 640, 1.5, 2)
def art_line(s):
    """One-line drawing of a dog asleep, nose on paws."""
    c = paper(s, '#f0ebe1'); m0, p0 = wash(s, .78, .86, .60, .30, .05, .12); c = mix(c, lin('#d8a98a'), m0 * .55)
    L = [[(.16, .70), (.24, .66), (.42, .655), (.50, .69), (.44, .735), (.33, .74), (.24, .75), (.17, .80), (.15, .86), (.20, .90), (.30, .925), (.36, .99), (.45, 1.04), (.54, 1.03), (.60, .97), (.70, 1.05), (.86, 1.13), (1.04, 1.13), (1.20, 1.05), (1.30, .91), (1.32, .78), (1.26, .69), (1.12, .665), (.94, .675), (.78, .69), (.64, .67), (.52, .665)],
         [(.46, 1.03), (.41, .95), (.405, .85), (.46, .79), (.53, .83), (.56, .92), (.545, 1.02)], [(1.00, .69), (.95, .78), (.98, .90), (1.08, .97), (1.18, .94)], [(1.31, .80), (1.38, .72), (1.36, .63), (1.22, .605), (1.02, .615), (.86, .61)], [(.27, .865), (.30, .85), (.335, .862)]]
    for k, P in enumerate(L): m, b = stroke(s, P, .0085, 60 + k, .08); c = mix(c, lin('#26282b'), m * .95)
    m, _ = wash(s, .165, .835, .022, .017, 0, .05); c = mix(c, lin('#26282b'), m); m, b = stroke(s, [(.10, .58), (.7, .572), (1.42, .585)], .005, 77, .4); c = mix(c, lin('#26282b'), m * .6); prt(s, c, 30)
def ridge(s, y0, amp, sd, rough=1.): r = np.random.default_rng(sd); x = s.U[0] / s.tw; f = sum(r.normal() * 2. ** (-k * rough) * np.sin(TAU * (x * 1.35 * 2 ** k * r.uniform(.8, 1.2) + r.random())) for k in range(9)); return y0 + amp * f
@gen(1024, 700, 3.33, 2.276)
def art_hills(s):
    """Photo-like: ridgelines in morning mist, pines on the near slope."""
    y = s.V / s.th; sky = mix(lin('#f0d9bf'), lin('#9fb4c4'), ss(.45, 1.0, y)); c = sky * (1 + .02 * s.noise(.3, 2, 1))[..., None]; sun = np.exp(-(((s.U - 2.35) / .42) ** 2 + ((s.V - 1.52) / .34) ** 2)); c = c + sun[..., None] * lin('#ffd9a0') * .35
    L = 7
    for k in range(L):
        t = k / (L - 1); top = ridge(s, .66 - .09 * k, .035 + .012 * k, 50 + k, .95 - .12 * t); bare = top
        if k >= 4:                                                    # tree tips on the nearer ridges
            r = np.random.default_rng(k); n = 520 - 90 * (k - 4); px = np.sort(r.random(n)); hh = r.gamma(4, .0022 + .0026 * (k - 4), n); w = .0028 + .0016 * (k - 4); xx = s.U[0] / s.tw
            tip = np.zeros(s.w)
            for a, h in zip(px, hh): tip = np.maximum(tip, h * np.clip(1 - np.abs(xx - a) / w / (h / .03 + .4), 0, 1))
            top = top + tip
        d = (top[None, :] - y); m = ss(0, .0022, d); col = mix(lin('#c3c3bd'), lin('#1d2b2b'), t ** 1.15); fog = ss(0, .22, bare[None, :] + .02 - y) * (1 - t * .75) * .8; tex = 1 + (.03 + .10 * t) * s.noise(6, 60, .4, 1, .6) + .06 * t * s.noise(1, 8)
        c = mix(c, mix(col * tex[..., None], lin('#dccdbb'), np.clip(fog, 0, 1)), m)
    c = c * (1 + .018 * s.white())[..., None]; v = 1 - .25 * (((s.U / s.tw - .5) * 1.5) ** 2 + ((y - .5) * 1.4) ** 2); prt(s, c * v[..., None], 90, .45)
@gen(1024, 700, 3.33, 2.276)
def art_shore(s):
    """Photo-like: the sea edge from straight above, foam lace over turquoise and wet sand."""
    e = s.V + .20 * (s.U - 1.6) + .11 * s.noise(.12, .8, 1) + .030 * s.noise(.8, 5, .8) - 1.10; sand = lin('#cdb48f') * (1 + .035 * s.noise(3, 40) + .03 * s.noise(40, 150))[..., None]; wet = lin('#927857') * (1 + .03 * s.noise(3, 60))[..., None]; deep = mix(lin('#4fa8a6'), lin('#0f5c74'), ss(.1, 1.25, e + .08 * s.noise(.4, 3, .6))); rip = s.noise(2, 14, .4, 1, 2.2); deep = deep * (1 + .06 * rip)[..., None]
    c = mix(sand, wet, ss(-.36, -.20, e + .02 * s.noise(1, 8))); c = mix(c, mix(lin('#a9cdbf'), deep, ss(.02, .55, e)), ss(-.10, .16, e)); w = .05 * s.noise(1, 6, .5)
    cell, _, _ = s.cells(.10, 2, 1, du=w, dv=.05 * s.noise(1, 6, .5)); lace = 1 - ss(.0, .020, cell[..., 1] - cell[..., 0]); cell2, _, _ = s.cells(.042, 2, 1, du=w * .5, dv=w * .5); lace2 = 1 - ss(0, .012, cell2[..., 1] - cell2[..., 0]); f = np.zeros_like(e)
    for p, wd, k in ((-.10, .055, 1.15), (.20, .085, .95), (.62, .10, .75)): q = e + .05 * s.noise(.4, 3, .6) - p; f = np.maximum(f, k * np.where(q > 0, np.exp(-q / (wd * 2.6)), np.exp(-(q / (wd * .22)) ** 2)))
    foam = np.clip(ss(.62, .95, f + .10 * s.noise(4, 40)) + lace * ss(.12, .6, f) * .85 + lace2 * ss(.35, .85, f) * .6, 0, 1); sh = np.roll(np.roll(foam, 3, 0), 2, 1); c = c * (1 - .25 * sh * (1 - foam))[..., None]; c = mix(c, np.ones(3) * .84 * (1 + .04 * s.noise(8, 60))[..., None], foam * .95); prt(s, c * (1 + .012 * s.white())[..., None], 120, .45)
@gen(576, 768, 2.25, 3)
def art_bouquet(s):
    """Moody painted bouquet for a gilt frame."""
    b = Board(s, '#1f2a26', 3); r = np.random.default_rng(21); b.rect(0, 0, 2.25, .62, '#4a2f22')
    b.poly(curve([(.84, 1.12), (.74, .86), (.80, .52), (1.0, .36), (1.26, .36), (1.46, .52), (1.52, .86), (1.42, 1.12), (.84, 1.12)]), '#2f5f6a'); b.poly(curve([(.86, .98), (.82, .80), (.88, .58), (.94, .55), (.92, .8), (.93, 1.0)]), '#6fa0a4')
    for _ in range(44): a = r.uniform(.1, 3.04); q = r.uniform(.25, .8); g = [('#33563a', '#7f9b62'), ('#4d6b38', '#a3ae66'), ('#24453a', '#5f8a72')][r.integers(3)]; leafy(b, 1.13 + q * math.cos(a) * .8, 1.45 + q * math.sin(a) * .95, a + r.normal(0, .5), r.uniform(.22, .42), .13, *g, 4)
    P = [(.70, 1.42, .27, 0), (1.50, 1.50, .30, 1), (1.10, 1.22, .24, 3), (1.12, 1.80, .32, 2), (.60, 1.90, .21, 1), (1.66, 1.98, .21, 0), (1.10, 2.30, .20, 3), (1.45, 1.16, .16, 2), (.84, 2.22, .13, 2), (1.44, 2.30, .13, 1)]
    pal = [['#a83238', '#c9504a', '#e58a78', '#e9b850', '#4a1520'], ['#d98f9c', '#e9b3b4', '#f6dcd3', '#d9973a', '#8a4256'], ['#e6d3b6', '#f1e4cd', '#fbf4e4', '#c9862f', '#96805f'], ['#d98a2b', '#ecab45', '#f5cf80', '#7a2c2c', '#7a4413']]
    for x, y, R, k in P: flower(b, x, y, R, pal[k], 9, r.uniform(0, 1), 4)
    c = b.lin(); g1, g2 = .014 * s.noise(3, 14), .014 * s.noise(3, 14); c = np.stack([s.warp(c[..., k], g1, g2) for k in range(3)], -1); vg = 1 - .5 * (((s.U - 1.125) / 1.5) ** 2 + ((s.V - 1.55) / 2) ** 2); br = s.noise(8, 60, .2, 1, 3); save(s, c * vg[..., None] * (1 + .09 * br)[..., None], .0008 * br, .42, (85, 24, 3), .5)
@gen(384, 512, 1.5, 2)
def art_ink(s):
    """Small brush study: three arcs and a dot."""
    c = paper(s, '#efe9dc')
    for k, (P, w, col) in enumerate((([(.25, .45), (.40, 1.15), (.85, 1.45), (1.25, 1.1), (1.28, .5)], .105, '#28343a'), ([(.48, .42), (.58, .95), (.85, 1.14), (1.03, .92), (1.05, .48)], .055, '#b5673f'))): m, b = stroke(s, P, w, 90 + k, .85); c = mix(c, lin(col) * (1 + .15 * b)[..., None].clip(.5), m * .95)
    m, _ = wash(s, 1.16, 1.66, .10, .10, 0, .06); prt(s, mix(c, lin('#c9963d'), m), 26)

if __name__ == '__main__':
    want = sys.argv[1:] or list(G); t0 = time.time()
    for k in want:
        k = k if k in G else 'dc_' + k; f, w, h, tw, th = G[k]; s = Tex(w, h, tw, th, zlib.crc32(k.encode()) % 100000); s.stem = k; f(s)
    print('%.0f s, items/tex %.2f MB' % (time.time() - t0, sum(os.path.getsize(os.path.join(T.OUT, f)) for f in os.listdir(T.OUT)) / 1e6))
