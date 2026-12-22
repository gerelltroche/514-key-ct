"""Fabrics for the seating group:  python3 tools/v2/items/seating_textures.py [stem ...]
Same rules as tools/v2/textures.py (feet, seamless, absolute roughness), written to app/v2/assets/items/tex/. All patterns are our own drawings."""
import os, sys, math, zlib
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import textures as T
from textures import lin, mix, ss, TAU, Tex
T.OUT = os.path.join(T.ROOT, 'app', 'v2', 'assets', 'items', 'tex')
G = {}
def gen(w, h, tw, th):
    def d(f): G['st_' + f.__name__] = (f, w, h, tw, th); return f
    return d
def weave(s, n, rough=1.0):
    """Plain weave heights: n threads per foot, 0..1, plus thread id noise."""
    N = round(n * s.tw); a, b = (s.U + .0018 * s.noise(1, 14)) * n, (s.V + .0018 * s.noise(1, 14)) * n; i, j = np.floor(a).astype(int), np.floor(b).astype(int); fa, fb = a - i - .5, b - j - .5; over = (i + j) % 2 == 0
    za = np.sqrt(np.clip(1 - (fa / .48) ** 2, 0, 1)) * (.6 + .4 * np.where(over, np.cos(np.pi * fb), -np.cos(np.pi * fb))); zb = np.sqrt(np.clip(1 - (fb / .48) ** 2, 0, 1)) * (.6 + .4 * np.where(over, -np.cos(np.pi * fa), np.cos(np.pi * fa))); r = s.rng.uniform(-1, 1, (2, N)); return np.maximum(za, zb), np.where(za > zb, r[0][i % N], r[1][j % N]), za > zb
@gen(1024, 1024, 2, 2)
def velvet(s):
    """Short pile that has been sat on and brushed: soft light and dark patches, almost no weave. Neutral, tinted."""
    nap = np.tanh(.9 * s.noise(.5, 2.4, .6, 1.5, .8)) * .055 + .03 * s.noise(2, 9, .4, 2.2, .7); fib = s.noise(90, 260, 0, 1.6, .7)
    T.save('st_velvet', s, 1 + nap + .035 * fib, .0011 * s.noise(.8, 4) + .00022 * fib, .74 - .5 * nap, (70, 70, 14), .5, .84)
@gen(512, 512, .75, .75)
def tweed(s):
    """Chunky two-tone basket weave with flecks. Neutral, tinted."""
    z, t, warp = weave(s, 32); c = (.42 + .58 * ss(.08, .8, z)) * (1 + .1 * t) * np.where(warp, 1.04, .9) * (1 + .06 * s.noise(40, 160)); T.save('st_tweed', s, c, .0036 * z + .0004 * s.noise(3, 20), .95, (90, 90, 5), .8, .82)
@gen(1024, 1024, 1, 1)
def boucle(s):
    """Looped yarn: small curls lying every way, soft shadows between them. Neutral, tinted."""
    w = [s.noise(6, 30) * .010 for _ in range(4)]; r1 = 1 - np.abs(np.tanh(1.5 * s.warp(s.noise(14, 34), w[0], w[1]))); r2 = 1 - np.abs(np.tanh(1.5 * s.warp(s.noise(16, 40), w[2], w[3]))); z = np.maximum(r1 ** 1.5, .92 * r2 ** 1.5); z = s.blur(z, .0022); fib = s.noise(120, 320)
    T.save('st_boucle', s, (.76 + .24 * ss(.15, .75, z)) * (1 + .02 * fib) * (1 + .02 * s.noise(1, 5)), .0075 * z + .0002 * fib + .0008 * s.noise(3, 12), .97, (150, 170, 5), .9, .84)
@gen(512, 512, 1, 1)
def ticking(s):
    """Woven stripe, cream with sea blue."""
    z, t, _ = weave(s, 80); x = (s.U * 4) % 1; k = np.clip(ss(.30, .31, x) - ss(.52, .53, x) + ss(.14, .145, x) - ss(.18, .185, x) + ss(.64, .645, x) - ss(.68, .685, x), 0, 1)
    c = mix(lin('#efe8d9'), lin('#55788f'), k * (.94 + .06 * t)) * ((.5 + .5 * ss(.1, .85, z)) * (1 + .05 * t))[..., None]; T.save('st_ticking', s, c, .002 * z, .93, (90, 60, 5), .75, '#c5c6c0')
@gen(1024, 1024, 3, 3)
def garden(s):
    """Dark botanical print: big loose peonies, fern sprays and berries on deep ink, printed on velvet-soft cotton."""
    ss_ = 2; W = s.w * ss_; k = W / s.tw; im = Image.new('RGB', (W, W), '#1d2b33'); d = ImageDraw.Draw(im); r = np.random.default_rng(12)
    def poly(pts, col):
        P = np.array(pts) * k; lo, hi = P.min(0), P.max(0)
        for ox in (-W, 0, W):
            for oy in (-W, 0, W):
                if hi[0] + ox > 0 and lo[0] + ox < W and hi[1] + oy > 0 and lo[1] + oy < W: d.polygon([tuple(q) for q in P + [ox, oy]], fill=col)
    def leafp(x, y, a, L, w, col, vein):
        t = np.linspace(0, 1, 12); hw = w / 2 * np.sin(np.pi * t ** .8); bend = .18 * L * np.sin(np.pi * t * .5) ** 2; c, q = math.cos(a), math.sin(a); f = lambda u, v: (x + c * u - q * v, y + q * u + c * v)
        poly([f(L * a_, b + h) for a_, h, b in zip(t, hw, bend)] + [f(L * a_, b - h) for a_, h, b in zip(t[::-1], hw[::-1], bend[::-1])], col); poly([f(L * a_, b + .004) for a_, b in zip(t, bend)] + [f(L * a_, b - .004) for a_, b in zip(t[::-1], bend[::-1])], vein)
    def fern(x, y, a, L, col, vein):
        for i in range(9):
            t = (i + 1) / 10; px, py = x + math.cos(a + .3 * t) * L * t, y + math.sin(a + .3 * t) * L * t
            for sg in (-1, 1): leafp(px, py, a + .3 * t + sg * (1.1 - .5 * t), L * .34 * (1 - .65 * t), L * .09, col, vein)
        leafp(x + math.cos(a + .28) * L * .85, y + math.sin(a + .28) * L * .85, a + .35, L * .25, L * .08, col, vein)
    def bloom(x, y, R, cols, a0):
        for ring, (rr, n) in enumerate(((1, 9), (.82, 8), (.63, 7), (.44, 6), (.26, 5))):
            for i in range(n):
                a = a0 + ring * .4 + TAU * i / n; cx, cy = x + math.cos(a) * R * rr * .5, y + math.sin(a) * R * rr * .5; th = np.linspace(0, TAU, 26); q = R * rr * .52 * (1 + .07 * np.sin(5 * th + i) + .04 * np.sin(9 * th + ring))
                for g, col in ((1.05, cols[3]), (1, cols[ring % 3])): poly([(cx + g * q[m] * math.cos(th[m]), cy + g * q[m] * .92 * math.sin(th[m])) for m in range(26)], col)
        for i in range(16): a = i * 2.4; rr = R * .012 * i ** .9; poly([(x + math.cos(a) * rr + .012 * math.cos(b), y + math.sin(a) * rr + .012 * math.sin(b)) for b in np.linspace(0, TAU, 8)], '#e2b25a')
    gr = [('#3f6b57', '#628c72'), ('#2f5550', '#4e7a70'), ('#6b7a45', '#8f9d63'), ('#27474a', '#3f6566')]
    spots = [(.75, .7, .56), (2.2, .45, .46), (1.55, 1.55, .6), (.35, 1.95, .44), (2.65, 1.75, .5), (1.05, 2.62, .5), (2.15, 2.62, .4)]; pal = [('#c9604e', '#d97a62', '#b14a42', '#7c2c30'), ('#e3b9a0', '#efd0b8', '#d49a83', '#9c6354'), ('#8d3f5a', '#a9576f', '#742f4a', '#4b1c33'), ('#d99a3e', '#e8b463', '#c17f2c', '#8a5419')]
    for i in range(30): g = gr[i % 4]; fern(r.uniform(0, 3), r.uniform(0, 3), r.uniform(0, TAU), r.uniform(.5, .85), *g)
    for x, y, R in spots:
        for i in range(9): a = TAU * i / 9 + r.uniform(-.2, .2); leafp(x + math.cos(a) * R * .5, y + math.sin(a) * R * .5, a, R * r.uniform(.7, .95), R * .36, *gr[(i + int(R * 100)) % 3])
    for i, (x, y, R) in enumerate(spots): bloom(x, y, R * .82, pal[(0, 1, 2, 3, 0, 1, 2)[i]], i)
    for i in range(26):
        x, y = r.uniform(0, 3), r.uniform(0, 3)
        if min(math.hypot((x - a + 1.5) % 3 - 1.5, (y - b + 1.5) % 3 - 1.5) - R for a, b, R in spots) > -.05:
            for j in range(3): b = j * 2.1 + i; poly([(x + .06 * math.cos(b) + .033 * math.cos(q), y + .06 * math.sin(b) + .033 * math.sin(q)) for q in np.linspace(0, TAU, 14)], ('#d9b45e', '#c65b4b', '#8fb0b5')[i % 3])
    im = np.asarray(im.resize((s.w, s.h), Image.LANCZOS), float) / 255; c = np.where(im <= .04045, im / 12.92, ((im + .055) / 1.055) ** 2.4); nap = 1 + .06 * np.tanh(s.noise(.6, 3)) + .05 * s.noise(80, 240)
    T.save('st_garden', s, c * nap[..., None], .0006 * s.noise(80, 200) + .0008 * s.noise(1, 5), .85, (190, 50, 5), .5)
@gen(1024, 1024, 2, 2)
def hide(s):
    """Soft aniline leather: fine grain, a few creases, gentle colour pull-up. Neutral, tinted."""
    d, i, n = s.cells(.026, 2, .95, du=.004 * s.noise(10, 40), dv=.004 * s.noise(10, 40)); g = ss(0, .007, d[..., 1] - d[..., 0]); w = s.noise(.5, 3, .8); cr = np.clip(1 - 22 * abs(s.noise(.6, 2.6, .5)) / 3, 0, 1) * ss(.2, 1.1, s.noise(.4, 1.4))
    T.save('st_hide', s, (.86 + .14 * g) * (1 + .045 * w) * (1 - .08 * cr), .0008 * g - .0016 * cr + .0012 * s.noise(1, 6), .46 - .05 * w + .1 * (1 - g) + .06 * cr, (80, 110, 16), .5, .82)
if __name__ == '__main__':
    for k in (sys.argv[1:] or G): f, *a = G[k]; f(Tex(*a, zlib.crc32(k.encode()) % 9999))
