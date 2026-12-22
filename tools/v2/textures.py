"""Texture generators for v2:  python3 tools/v2/textures.py [stem ...] [--mats]
Writes app/v2/assets/tex/<stem>_{a,n,r}.webp for every stem, all seamless, all measured in FEET (T.tw x T.th per repeat).
Image top is v = 1 (as Blender and three.js read it). Heights are real feet, so normalScale 1 is physical.
Roughness maps hold ABSOLUTE roughness (they replace `rough`, they do not multiply it).
Direction: wood grain, planks, metal seams run along v. On shingle and rooftile v INCREASES DOWN the slope (butt edges face +v).
Rugs and art map once over their `tile` size, with UV 0 at one corner. --mats rewrites only this file's keys in materials.json."""
import sys, os, json, time, io, zlib
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); OUT = os.path.join(ROOT, 'app', 'v2', 'assets', 'tex'); MJ = os.path.join(ROOT, 'app', 'v2', 'assets', 'materials.json')
TAU = 2 * np.pi

# ---------- helpers ----------
def lin(h):
    h = h.lstrip('#'); v = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]); return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
def enc(a): a = np.clip(a, 0, 1); return np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
def hexs(v): return '#' + ''.join('%02x' % int(round(float(c) * 255)) for c in enc(np.asarray(v)))
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): t = np.asarray(t); t = t[..., None] if t.ndim == 2 else t; return a * (1 - t) + b * t
class Tex:
    """A canvas of w x h pixels covering tw x th feet."""
    def __init__(s, w, h, tw, th, seed):
        s.w, s.h, s.tw, s.th, s.seed = w, h, tw, th, seed; s.k = 0; s.rng = np.random.default_rng(seed)
        s.U, s.V = np.meshgrid((np.arange(w) + .5) / w * tw, (1 - (np.arange(h) + .5) / h) * th)
        s.fu = np.fft.rfftfreq(w, tw / w)[None, :]; s.fv = np.fft.fftfreq(h, th / h)[:, None]
    def noise(s, lo, hi, beta=0., ax=1., ay=1.):
        """Periodic band-passed noise, unit variance. lo..hi in cycles per foot; ax, ay > 1 stretch it along u or v."""
        s.k += 1; r = np.random.default_rng(s.seed * 1000 + s.k); F = np.fft.rfft2(r.standard_normal((s.h, s.w)))
        f = np.sqrt((s.fu * ax) ** 2 + (s.fv * ay) ** 2) + 1e-9
        g = np.exp(-(f / hi) ** 4) * (1 - np.exp(-(f / max(lo, 1e-6)) ** 4)) * np.maximum(f, 1e-3) ** -beta; g[0, 0] = 0
        n = np.fft.irfft2(F * g, s=(s.h, s.w)); return n / (n.std() + 1e-12)
    def white(s): return s.rng.standard_normal((s.h, s.w))
    def blur(s, a, ft): return ndi.gaussian_filter(a, (ft * s.h / s.th, ft * s.w / s.tw), mode='wrap')
    def warp(s, a, du, dv):
        i, j = np.mgrid[0:s.h, 0:s.w].astype(float); return ndi.map_coordinates(a, [i - dv * s.h / s.th, j + du * s.w / s.tw], order=1, mode='grid-wrap')
    def cells(s, size, k=1, jit=1., pts=None, du=0, dv=0):
        """Periodic Worley cells about `size` feet across: distances (k nearest) and ids."""
        nu, nv = max(2, round(s.tw / size)), max(2, round(s.th / size)); g = np.stack(np.meshgrid(np.arange(nu), np.arange(nv)), -1).reshape(-1, 2) + .5
        p = (g + (s.rng.random(g.shape) - .5) * jit) * [s.tw / nu, s.th / nv]; p %= [s.tw, s.th]
        q = np.stack([(s.U + du) % s.tw, (s.V + dv) % s.th], -1).reshape(-1, 2); d, i = cKDTree(p, boxsize=[s.tw * (1 + 1e-12), s.th * (1 + 1e-12)]).query(q, k=k, workers=-1)
        sh = (s.h, s.w) if k == 1 else (s.h, s.w, k); return d.reshape(sh), i.reshape(sh), len(p)
    def tiles(s, a, b, bond=0., wav=0.):
        """Grid of a x b ft tiles, joints centred on 0. Returns distance to the nearest edge, tile id, local u, v (from tile centre), counts."""
        nu, nv = round(s.tw / a), round(s.th / b); U = s.U + (s.noise(0, 2) * wav if wav else 0); V = s.V + (s.noise(0, 2) * wav if wav else 0)
        r = np.floor(V / b).astype(int); U = U + bond * a * r; c = np.floor(U / a).astype(int); lu, lv = U - (c + .5) * a, V - (r + .5) * b
        return np.minimum(a / 2 - abs(lu), b / 2 - abs(lv)), (r % nv) * nu + c % nu, lu, lv, nu * nv
    def per(s, ids, n, lo=-1., hi=1.): return s.rng.uniform(lo, hi, n)[ids]
    def shuffle(s, a, ids, n):
        """Give every tile its own patch of a field, so neighbours never continue each other."""
        oi, oj = s.rng.integers(0, s.h, n)[ids], s.rng.integers(0, s.w, n)[ids]; i, j = np.mgrid[0:s.h, 0:s.w]; return a[(i + oi) % s.h, (j + oj) % s.w]
    def splat(s, n, L, W, curve=0., nl=16, nw=4, zfun=None, ang=None):
        """Strew n little strips (blades, chips), nearest on top. Returns z, id (-1 = bare), t along, c across."""
        r = s.rng; p = r.random((n, 2)) * [s.tw, s.th]; a = r.uniform(0, TAU, n) if ang is None else ang; L = L * r.uniform(.6, 1.3, n); W = W * r.uniform(.7, 1.3, n); cv = r.normal(0, 1, n) * curve
        t, c = [q.ravel() for q in np.meshgrid(np.linspace(0, 1, nl), np.linspace(-1, 1, nw))]
        T, C = t[None], c[None]; an = a[:, None] + cv[:, None] * T; al = L[:, None] * T; wd = W[:, None] / 2 * C * (1 if zfun is None else np.sqrt(np.clip(1.02 - T ** 3, 0, 1)))
        x = p[:, :1] + np.cos(an) * al - np.sin(an) * wd; y = p[:, 1:] + np.sin(an) * al + np.cos(an) * wd; base = r.random(n)[:, None]
        z = (base + (zfun(T) if zfun else 0) - .12 * C ** 2 + 0 * T); px = np.floor((x % s.tw) / s.tw * s.w).astype(int) % s.w; py = (s.h - 1 - np.floor((y % s.th) / s.th * s.h).astype(int)) % s.h
        k = (py * s.w + px).ravel(); o = np.argsort(z.ravel(), kind='stable'); k = k[o]; idn = np.broadcast_to(np.arange(n)[:, None], z.shape).ravel()[o]
        Z, I, TT, CC = np.zeros(s.w * s.h), np.full(s.w * s.h, -1), np.zeros(s.w * s.h), np.zeros(s.w * s.h)
        Z[k] = z.ravel()[o]; I[k] = idn; TT[k] = np.broadcast_to(T, z.shape).ravel()[o]; CC[k] = np.broadcast_to(C, z.shape).ravel()[o]
        return [q.reshape(s.h, s.w) for q in (Z, I, TT, CC)]
    def normal(s, h, maxs=1.0):
        gu = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * s.w / s.tw / 2; gv = -(np.roll(h, -1, 0) - np.roll(h, 1, 0)) * s.h / s.th / 2
        m = np.sqrt(gu * gu + gv * gv); q = 1 / np.sqrt(1 + (m / maxs) ** 2); n = np.stack([-gu * q, -gv * q, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True)
def webp(a, path, budget, q0=90):
    im = Image.fromarray(a); q = q0
    while True:
        b = io.BytesIO(); im.save(b, 'WEBP', quality=q, method=4, use_sharp_yuv=True); n = b.tell()
        if n <= budget * 1024 or q <= 22: break
        q = max(22, int(q - max(4, 14 * np.log2(n / budget / 1024))))
    open(path, 'wb').write(b.getvalue()); return n, q
MEAN = {}
def save(stem, s, alb, h, rough, kb=(45, 45, 12), maxs=1.0, mean=None, rdiv=2):
    """mean: hex the linear average is scaled to (true colour), or a float for a neutral map that gets tinted by `color`."""
    alb = np.broadcast_to(alb if alb.ndim == 3 else alb[..., None], (s.h, s.w, 3)).astype(float)
    if mean is not None: alb = alb * ((lin(mean) if isinstance(mean, str) else mean) / alb.reshape(-1, 3).mean(0))
    alb = np.clip(alb, .004, .9); MEAN[stem] = alb.reshape(-1, 3).mean(0)
    dither = s.rng.random((s.h, s.w, 1)) - .5
    u8 = lambda x: np.clip(np.round(x * 255), 0, 255).astype(np.uint8)
    r = np.clip(np.broadcast_to(rough, (s.h, s.w)), .03, 1); r = r[:s.h // rdiv * rdiv, :s.w // rdiv * rdiv].reshape(s.h // rdiv, rdiv, s.w // rdiv, rdiv).mean((1, 3))
    os.makedirs(OUT, exist_ok=True); p = os.path.join(OUT, stem)
    z = [webp(np.clip(np.round(enc(alb) * 255 + dither * .8), 0, 255).astype(np.uint8), p + '_a.webp', kb[0]), webp(u8(s.normal(h, maxs) * .5 + .5), p + '_n.webp', kb[1], 92), webp(np.repeat(u8(r)[..., None], 3, 2), p + '_r.webp', kb[2], 88)]
    print(f'{stem:12s}', ' '.join(f'{n // 1024}K q{q}' for n, q in z), 'mean', hexs(MEAN[stem]), flush=True)
G = {}
def gen(w, h, tw, th):
    def d(f): G[f.__name__[2:]] = (f, w, h, tw, th); return f
    return d

# ---------- interior surfaces ----------
@gen(512, 512, 2.5, 2.5)
def t_paint(s):
    """Rolled orange peel over smooth drywall."""
    a = s.noise(9, 26); b = s.noise(30, 80); h = .00055 * np.tanh(a * .9 + .3) + .00012 * b + .0004 * s.noise(0, 2)
    save('paint', s, .965 + .006 * s.noise(0, 1.5) + .006 * a, h, .62 + .03 * s.noise(1, 10) - .03 * np.tanh(a), (14, 34, 8), .5, .965)
@gen(512, 512, 4, 4)
def t_ceiling(s):
    """Knockdown: splatter that was flattened by a wide blade while wet, so flat islands with soft broken rims."""
    a = s.noise(1.2, 9, .6) + .35 * s.noise(9, 30); isl = ss(.15, .55, a + .35 * s.noise(0, 1)); fine = s.noise(30, 64)
    h = .0032 * isl * (1 + .05 * s.noise(4, 20)) + .0004 * s.noise(5, 25) + .00015 * fine
    save('ceiling', s, .97 - .03 * (s.blur(isl, .03) - isl).clip(0) + .005 * s.noise(0, 2), h, .88 + .03 * (1 - isl), (12, 34, 6), .5, .965)
def glazed(s, a, b, grout, bond, wav, edge, thick, tone, shift=.0, rag=.0004):
    d, i, lu, lv, n = s.tiles(a, b, bond, wav); d = d + rag * s.noise(4, 40); body = ss(grout / 2 - .0015, grout / 2 + .0035, d); pillow = ss(grout / 2, grout / 2 + edge, d)
    lip = np.sqrt(np.clip((d - grout / 2) / edge, 0, 1)); tilt = s.per(i, n) * lu + s.per(i, n) * lv
    h = body * thick * .6 + lip * thick * .4 + body * tilt * .0025
    return d, i, lu, lv, n, body, pillow, h, 1 + tone * s.per(i, n) + shift
@gen(1024, 1024, 5.417, 5.417)
def t_tile16(s):
    """16 in. cream glazed ceramic of 1995: soft clouded glaze, thin dark grout, faint traffic wear."""
    a = 5.417 / 4; d, i, lu, lv, n, body, pil, h, tone = glazed(s, a, a, .021, 0, .0012, .030, .0075, .040, rag=.0009)
    cl = s.shuffle(s.noise(.4, 3.5, 1.1), i, n); vein = s.shuffle(np.exp(-np.abs(s.warp(s.noise(.5, 2.5), .12 * s.noise(.5, 4), .12 * s.noise(.5, 4))) * 9), i, n); sp = s.shuffle(s.noise(20, 80), i, n)
    base, warm, cool = lin('#e0d9d0'), lin('#d4c6b8'), lin('#dedbd6')
    c = mix(mix(base, warm, .34 + .15 * cl + .12 * s.per(i, n)), cool, np.clip(.22 * vein + .15 * s.per(i, n), 0, 1)) * (tone + .012 * sp)[..., None]
    c *= (1 - .13 * (1 - pil))[..., None]; pin = (s.shuffle(s.noise(40, 95), i, n) > 3.5) & (body > .9); c[pin] *= .82
    g = mix(lin('#5d4f43'), lin('#7c6d5e'), ss(-1.2, 1.6, s.noise(.3, 5, .6))) * (1 + .14 * s.noise(30, 95))[..., None]
    h = h + (1 - body) * .0007 * s.noise(25, 90) + body * (.00009 * s.noise(4, 14) + .00002 * s.noise(20, 60)); wear = ss(-.5, 1.8, s.noise(.2, 1.5, .8))
    save('tile16', s, mix(g, c, body), h, np.where(body > .5, .17 + .09 * wear + .025 * sp + .10 * (1 - pil), .88), (190, 170, 45), .55)
@gen(512, 512, 4, 4)
def t_tilebath(s):
    """12 in. tan stone-look ceramic for the bath floors."""
    d, i, lu, lv, n, body, pil, h, tone = glazed(s, 1, 1, .022, 0, .001, .028, .007, .07)
    cl = s.shuffle(s.noise(.6, 14, .9), i, n); c = mix(lin('#d6c8b4'), lin('#b7a48c'), np.clip(.45 + .15 * cl + .1 * s.per(i, n), 0, 1)) * (tone + .03 * s.noise(15, 60))[..., None] * (1 - .12 * (1 - pil))[..., None]
    g = lin('#8d7e6d') * (1 + .12 * s.noise(.5, 6) + .1 * s.noise(20, 60))[..., None]
    save('tilebath', s, mix(g, c, body), h + body * .00012 * s.noise(6, 25), np.where(body > .5, .28 + .05 * cl * .5 + .08 * (1 - pil), .88), (60, 50, 14), .55)
@gen(1024, 1024, 6, 6)
def t_carpet(s):
    """Cut pile: tufts, twist fleck, and the light and dark swathes a vacuum leaves. Neutral, tinted by `color`."""
    wu, wv = .02 * s.noise(3, 14), .02 * s.noise(3, 14); d, i, n = s.cells(.0165, 1, .95, du=wu, dv=wv); tuft = np.clip(1 - d / .0115, 0, 1); ti = s.per(i, n)
    fr = .05 * s.noise(4, 22); sw = s.warp(s.noise(.25, 1.0, .2, 1, 3.4), fr + .10 * s.noise(.3, 1.5), 3 * fr); lay = .62 * np.tanh(.9 * sw) + .42 * s.warp(s.noise(.7, 4, .7, 1, 2.6), fr, 2 * fr); clump = s.noise(6, 26)
    c = 1 + .18 * lay + .11 * ti + .06 * clump + .62 * (tuft - tuft.mean()) + .08 * s.white(); warmth = .035 * ti + .02 * s.noise(2, 20)
    alb = np.stack([c * (1 + warmth), c, c * (1 - warmth)], -1).clip(.12)
    save('carpet', s, alb, .0062 * tuft ** .7 + .0014 * clump + .0022 * s.noise(1.5, 6) + .0012 * ti, .97 - .04 * tuft, (330, 260, 14), .75, .42)
@gen(1024, 640, 8, 5)
def t_quartz(s):
    """White engineered quartz with Calacatta veining: a few long diagonal gray veins that feather, break and branch."""
    q1, q2, q3 = s.noise(.12, 1.2, 1.4), s.noise(.8, 6, 1.1), s.noise(6, 40, .8)
    def veins(ku, kv, w1, w2, width, off):
        p = ku * s.U / s.tw + kv * s.V / s.th + off + w1 * q1 + w2 * q2 + (.004 * q3); f = p - np.floor(p); gu, gv = np.gradient(p); g = np.hypot(gu * s.h / s.th, gv * s.w / s.tw) + .02
        return np.minimum(f, 1 - f) / g, np.floor(p)     # distance in feet
    m = ss(-1.0, 1.0, s.noise(.1, .9, .6)); br = ss(-.7, .9, s.noise(.8, 7, .4)); w = 1 + .55 * s.noise(.4, 3)
    d1, _ = veins(1, 2, .085, .026, 0, .3); s1 = np.exp(-(d1 / (.019 * w.clip(.35))) ** 1.15) * (.6 + .4 * m) * (.62 + .38 * br); halo = np.exp(-d1 / .12) * m * (.6 + .4 * br)
    d2, _ = veins(2, -1, .10, .035, 0, .1); m2 = ss(-.5, 1.0, s.noise(.15, 1.2, .5)); s2 = np.exp(-(d2 / .0105) ** 1.0) * m2 * (.45 + .55 * br)
    n3 = s.warp(s.noise(.5, 2.4, .4), .12 * q2, .12 * q3); g = np.hypot(np.gradient(n3, axis=0) * s.h / s.th, np.gradient(n3, axis=1) * s.w / s.tw) + .3; d3 = np.abs(n3) / g; s3 = np.exp(-d3 / .005) * ss(.12, .9, halo - .05) * .55
    dash = ss(-.3, 1.2, s.noise(8, 40, .3, .7, 2)); v = np.clip(.95 * s1 * (.62 + .38 * dash) + .85 * s2 + .5 * s3 + .16 * halo, 0, 1)
    base = lin('#e8e6e1') * (1 + .008 * s.noise(.2, 2) + .006 * s.noise(20, 60))[..., None]; vc = mix(lin('#5c5f67'), lin('#7d736a'), ss(-1, 1.2, s.noise(.3, 2)))
    save('quartz', s, mix(base, vc, v * .9), .00002 * s.noise(3, 12), .11 + .015 * s.noise(1, 8) + .03 * v, (75, 8, 10), .3)
def wood_flat(s, rings, amp, light, dark, pore, fig=.0):
    """Straight, near-vertical grain for furniture: growth lines along v."""
    p = rings * s.U / s.tw + amp * s.noise(.05, .9, 1.2, 1, 3.5) + .10 * s.noise(1, 9, .6, 1, 14); f = p - np.floor(p); ring = ss(0, .72, f) * (1 - ss(.86, 1, f)); band = ss(-1, 1, s.noise(.4, 6, .8, 1, 40))
    fib = s.noise(18, 110, .2, 1, 30); por = ss(1.0, 2.1, s.noise(30, 120, 0, 1, 14)) * (.35 + .65 * (1 - ring))
    c = mix(lin(light), lin(dark), np.clip((.34 + .10 * s.noise(.3, 3, .5, 1, 8)) * ring + .42 * band + .07 * fib, 0, 1)); c = c * (1 - pore * por + fig * np.tanh(s.noise(1.2, 5, 0, .35, 1.6)))[..., None]
    return c, -.0006 * por - .0002 * ring + .00006 * fib, por, ring
@gen(512, 1024, 2, 4)
def t_oak(s): c, h, p, r = wood_flat(s, 62, 1.5, '#c6a67c', '#a07a50', .26); save('oak', s, c, h, .48 + .12 * p + .05 * r, (110, 70, 16), .5, '#b8946a')
@gen(512, 1024, 2, 4)
def t_walnut(s): c, h, p, r = wood_flat(s, 48, 1.7, '#76553d', '#4b3021', .26, .05); save('walnut', s, c, h, .42 + .12 * p + .04 * r, (90, 60, 14), .5, '#5f4230')
@gen(512, 1024, 2, 4)
def t_darkwood(s): c, h, p, r = wood_flat(s, 54, 1.4, '#44362d', '#2b201a', .25); save('darkwood', s, c, h, .4 + .14 * p, (60, 50, 14), .5, '#372a22')
@gen(512, 512, 2, 1)
def t_subway(s):
    """3 x 12 in. glossy white backsplash, running bond, gray grout."""
    d, i, lu, lv, n, body, pil, h, tone = glazed(s, 1, .25, .0125, .5, .0008, .018, .006, .012)
    c = lin('#e6e6e1') * (tone * (1 - .10 * (1 - pil)))[..., None]; g = lin('#8c8983') * (1 + .08 * s.noise(3, 60))[..., None]
    save('subway', s, mix(g, c, body), h + body * .00028 * s.shuffle(s.noise(1.5, 6), i, n), np.where(body > .5, .09 + .015 * s.noise(3, 20), .85), (24, 34, 8), .6)
@gen(512, 512, 1.3333, 1.3333)
def t_tile4(s):
    """4.25 in. class white wall tile with cushion edges and pale grout."""
    a = 1.3333 / 4; d, i, lu, lv, n, body, pil, h, tone = glazed(s, a, a, .009, 0, .0004, .022, .006, .012)
    c = lin('#e6e4db') * (tone * (1 - .06 * (1 - pil)))[..., None]; g = lin('#dcd8cd') * (1 + .07 * s.noise(2, 60))[..., None]
    save('tile4', s, mix(g, c, body), h + body * .00022 * s.shuffle(s.noise(1.5, 6), i, n), np.where(body > .5, .09 + .015 * s.noise(3, 20), .8), (24, 34, 8), .6)
@gen(512, 512, 2.4, 2.4)
def t_fptile(s):
    """Fireplace surround: pale warm-gray stone-look tile, matte, drifting linear veining."""
    d, i, lu, lv, n, body, pil, h, tone = glazed(s, 1.2, 1.2, .012, 0, .0005, .012, .005, .04)
    st = s.warp(s.noise(.8, 24, .8, 4, 1), 0, .035 * s.noise(.4, 3)); st = s.shuffle(st, i, n); cl = s.shuffle(s.noise(.4, 3, .8), i, n)
    c = mix(lin('#d9d4cb'), lin('#b3aba1'), np.clip(.36 + .13 * st + .08 * cl, 0, 1)) * (tone + .015 * s.noise(20, 90))[..., None] * (1 - .08 * (1 - pil))[..., None]; g = lin('#aea598') * (1 + .08 * s.noise(3, 60))[..., None]
    save('fptile', s, mix(g, c, body), h + body * .00015 * s.noise(5, 40), np.where(body > .5, .42 + .05 * st * .5, .88), (50, 34, 10), .5)
@gen(512, 512, 1, 1)
def t_linen(s):
    """Plain weave with slubs. Neutral, tinted by `color`."""
    n = 80; wu, wv = .0016 * s.noise(1, 14), .0016 * s.noise(1, 14); a, b = (s.U + wu) * n, (s.V + wv) * n; i, j = np.floor(a).astype(int), np.floor(b).astype(int); fa, fb = a - i - .5, b - j - .5; over = (i + j) % 2 == 0
    ta, tb = s.noise(2, 40, .3, 1, 9), s.noise(2, 40, .3, 9, 1); wa, wb = .47 + .05 * np.tanh(ta), .47 + .05 * np.tanh(tb)
    za = np.sqrt(np.clip(1 - (fa / wa) ** 2, 0, 1)) * (.62 + .38 * np.where(over, np.cos(np.pi * fb), -np.cos(np.pi * fb))); zb = np.sqrt(np.clip(1 - (fb / wb) ** 2, 0, 1)) * (.62 + .38 * np.where(over, -np.cos(np.pi * fa), np.cos(np.pi * fa)))
    z = np.maximum(za, zb); th = np.where(za > zb, s.rng.uniform(-1, 1, n)[i % n] + .8 * ta, s.rng.uniform(-1, 1, n)[j % n] + .8 * tb)
    c = (.45 + .55 * ss(.1, .85, z)) * (1 + .045 * th) * (1 + .03 * s.noise(60, 200)); save('linen', s, c, .0021 * z + .0004 * s.noise(3, 20), .93, (120, 95, 5), .75, .84)
@gen(512, 512, 1, 1)
def t_leather(s):
    d, i, n = s.cells(.022, 2, .95, du=.004 * s.noise(10, 40), dv=.004 * s.noise(10, 40)); e = d[..., 1] - d[..., 0]; g = ss(0, .006, e); w = s.noise(.8, 5, .8)
    save('leather', s, (.8 + .2 * g) * (1 + .07 * w), .0011 * g + .0006 * np.sqrt(np.clip(1 - d[..., 0] / .02, 0, 1)) + .001 * s.noise(1, 6), .5 - .06 * w + .1 * (1 - g), (30, 50, 8), .5, .8)

@gen(1024, 1024, 2, 2)
def t_leafglass(s):
    """Obscure window glass of the primary shower (shower.jpg): raised curling leaves, some with a midrib, and small beads on a finely rippled ground."""
    h = np.zeros((s.h, s.w)); r = s.rng; g = .0016 * s.noise(2, 7, 0, .45, 1.6) + .0005 * s.noise(10, 30, 0, .4, 2)
    def near(x, y, R):
        du = (s.U - x + s.tw / 2) % s.tw - s.tw / 2; dv = (s.V - y + s.th / 2) % s.th - s.th / 2; return du, dv
    n = 8
    for i in range(n * n):
        x, y = ((i % n + .5 + r.uniform(-.38, .38)) / n * s.tw, (i // n + .5 + r.uniform(-.38, .38)) / n * s.th); du, dv = near(x, y, .3); a = r.uniform(0, TAU)
        for k in range(r.integers(1, 3)):                                  # one or two leaves from the same stem
            b = a + k * r.uniform(.7, 1.3); L, W, c = r.uniform(.1, .19), r.uniform(.022, .042), r.uniform(-3.2, 3.2); p = du * np.cos(b) + dv * np.sin(b); q = -du * np.sin(b) + dv * np.cos(b) - c * p * p
            t = np.clip(p / L, 0, 1); w = W * np.sin(np.pi * t ** .75) + 1e-6; m = ((p > 0) & (p < L)); e = abs(q) / w
            h = np.maximum(h, m * (.011 * np.exp(-((e - .8) / .22) ** 2) + .008 * np.exp(-(q / .004) ** 2) * (t < .85)) * np.sin(np.pi * t) ** .4)     # rolled rim and midrib
    for _ in range(110): du, dv = near(*(r.random(2) * 2), .05); q = r.uniform(.006, .013); h = np.maximum(h, .007 * np.exp(-((du ** 2 + (dv * r.uniform(.7, 1.4)) ** 2) / q ** 2) ** 1.5))
    h = s.blur(h, .0016); l = np.clip(h / .007, 0, 1); save('leafglass', s, .56 + .34 * l - .04 * np.tanh(g / .0016), h + g, .3 - .12 * l, (60, 120, 14), 1.6)

# ---------- exterior surfaces ----------
@gen(1024, 1024, 8, 8)
def t_slab(s):
    """Garage slab: steel-troweled gray concrete, tyre scuffs, a few oil spots, hairline crazing."""
    cl = s.noise(.12, 3, 1.1); fi = s.noise(5, 60, .4); d, i, n = s.cells(1.1, 2, .9, du=.12 * s.noise(.5, 4), dv=.12 * s.noise(.5, 4)); e = d[..., 1] - d[..., 0]; cr = np.exp(-e / .004) * ss(.7, 1.5, s.noise(.15, .8))
    oil = np.zeros_like(cl)
    for k in range(9): p = s.rng.random(2) * 8; r = s.rng.uniform(.06, .28); du = (s.U - p[0] + 4) % 8 - 4; dv = (s.V - p[1] + 4) % 8 - 4; oil = np.maximum(oil, s.rng.uniform(.12, .42) * (1 - ss(.35, 1.1, np.hypot(du, dv) / r + .12 * s.noise(1, 8))))
    c = mix(lin('#9d9a95'), lin('#7d7a76'), np.clip(.45 + .14 * cl + .05 * fi, 0, 1)) * (1 - .45 * cr - .42 * oil)[..., None]; c *= (1 + .035 * s.white())[..., None]
    save('slab', s, c, .0011 * s.noise(.3, 3) + .00025 * fi - .0012 * cr, .60 - .05 * cl + .04 * fi - .25 * oil, (130, 70, 24), .5, '#918e89')
@gen(1024, 1024, 10, 10)
def t_concrete(s):
    """Thirty-year-old broom-finished driveway: sand showing, mildew shadows, rust and leaf stains."""
    br = s.noise(10, 45, 0, 22, 1); cl = s.noise(.1, 4, 1.); pat = .6 * ss(-1., 2.4, s.noise(.2, 5, .7)) + .4 * ss(-.8, 2, s.noise(1, 14, .5)); fi = s.noise(8, 50, .2); d, i, n = s.cells(.035, 1, 1.); ag = (d < .009) & (s.per(i, n) > .35)
    c = mix(lin('#a09b91'), lin('#847f76'), np.clip(.45 + .13 * cl + .08 * br, 0, 1)); c = mix(c, lin('#5a574f'), .42 * pat); c = mix(c, lin('#8a6a4c'), .12 * ss(1.4, 2.8, s.noise(.4, 3, .5))); c = mix(c, lin('#b9b0a2') * s.per(i, n, .35, 1.1)[..., None], .5 * ag) * (1 + .06 * s.white() + .05 * fi)[..., None]
    save('concrete', s, c, .0011 * br + .001 * s.noise(.4, 3) + .0008 * fi + .0006 * ag, .87 + .03 * fi - .05 * pat, (260, 170, 20), .65, '#8a857c')
@gen(1024, 1024, 5, 5)
def t_stucco(s):
    """Painted sand-and-dash stucco: raised torn blobs between smoother floats."""
    a = s.noise(4, 22, .5); a = s.warp(a, .012 * s.noise(4, 20), .012 * s.noise(4, 20)); zone = .55 + .45 * ss(-1.3, 1., s.noise(.2, 1.4)); bl = np.tanh(1.3 * np.clip(a + .25, -.6, 3)) * zone; sand = s.noise(35, 95)
    h = .0052 * bl + .0018 * s.noise(18, 45) * zone + .00055 * sand + .003 * s.noise(.4, 3); cav = np.clip(s.blur(h, .02) - h, 0, None) / .004
    c = (1 - .07 * np.clip(cav, 0, 1.6)) * (1 + .010 * s.noise(.2, 3, .8) + .008 * sand); alb = np.stack([c, c * (1 - .003 * cav), c * (1 - .012 * cav)], -1)
    save('stucco', s, alb, h, .84 + .05 * np.clip(cav, 0, 1), (130, 330, 14), .85, .95)
@gen(512, 512, 1, 1)
def t_soffit(s):
    """Vented aluminium soffit: V-grooves along v every 4 in., rows of small slots in every other panel."""
    x = (s.U * 3) % 1; dx = np.minimum(x, 1 - x) / 3; g = 1 - ss(.004, .020, dx); mid = np.abs(x - .5) / 3; sl = (s.V * 24) % 1; slot = ((mid % .034) < .006) * (mid < .11) * (np.abs(sl - .5) < .3); slot = s.blur(slot.astype(float), .0012)
    save('soffit', s, (1 - .4 * g ** 2) * (1 - .82 * slot), -.018 * g - .004 * slot + .0002 * s.noise(1, 5), .5, (22, 26, 5), .9, .9)
@gen(1024, 1024, 12, 7.5)
def t_shingle(s):
    """Laminated architectural shingles, 5 in. exposure: random dragon-tooth tabs, granules, shadow under each butt. v runs DOWN the slope."""
    nc = 18; e = s.th / nc; V = s.V + .006 * s.noise(.1, 1.2); c = np.floor(V / e).astype(int) % nc; y = V / e - np.floor(V / e); on = np.zeros((s.h, s.w)); tone = np.zeros((s.h, s.w)); side = np.full((s.h, s.w), 9.); joint = np.zeros((s.h, s.w))
    for k in range(nc):
        w = s.rng.uniform(.28, .85, 46); w[1::2] *= .75; m = np.searchsorted(np.cumsum(w), s.tw * .98); m -= m % 2; w = w[:m] * s.tw / w[:m].sum(); ed = np.concatenate([[0], np.cumsum(w)]); r = c == k
        lean = s.rng.uniform(-.05, .05, m + 1); lean[-1] = lean[0]; u = (s.U[r] + s.rng.random() * s.tw) % s.tw; yy = y[r]; j = np.clip(np.searchsorted(ed, u, 'right') - 1, 0, m - 1)
        l, rr = ed[j] + lean[j] * (yy - .5), ed[j + 1] + lean[j + 1] * (yy - .5); on[r] = j % 2; tone[r] = s.rng.normal(0, 1, m)[j]; side[r] = np.minimum(np.abs(u - l), np.abs(rr - u)); q = (u + .7) % 3; joint[r] = np.minimum(q, 3 - q) < .008
    on_s = on * ss(0, .012, side); px = 1 / (s.h / s.th * e); up = np.roll(on, round(s.h / s.th * -e), 0)   # butt above, which casts the shadow
    h = .004 + .011 * y + .013 * on_s + .0018 * s.noise(20, 60) + .003 * s.noise(.3, 3); h *= ss(0, 2.2 * px, y) * .75 + .25
    gr, g2 = s.white(), s.white(); lt, dk, bl = lin('#8d8f8f'), lin('#4d4f51'), lin('#6c7276')
    t = np.clip(.47 - .095 * tone - .07 * on + .16 * (1 - on) + .10 * s.noise(.3, 4) + .28 * gr, 0, 1); col = mix(mix(lt, dk, t), bl, np.clip(.2 + .25 * g2, 0, 1)); shadow = (1 - ss(.02, .20 + .10 * up, y)) * .70; drop = np.exp(-side / .018) * (1 - on) * .35
    wear = 1 - .10 * ss(0, 2, s.noise(.1, 1.2, .8, 1, 2)); col = col * ((1 - shadow) * (1 - drop) * (1 - .4 * joint) * wear * (1 - .22 * ss(.94, 1, y)))[..., None]
    save('shingle', s, col, h, .93, (360, 270, 4), .8, '#686a6b')
@gen(1024, 1024, 6, 6)
def t_kooldeck(s):
    """Painted knockdown pool deck: flattened lace over concrete, scuffs and a little algae in the lows."""
    a = s.noise(1.8, 13, .5) + .3 * s.noise(13, 40); isl = ss(-.1, .4, a); fi = s.noise(35, 85); wear = ss(.6, 2.2, s.noise(.3, 4, .7)); dirt = (1 - s.blur(isl, .008)) * ss(-1., 1.6, s.noise(.15, 1.5, .5))
    c = mix(lin('#dedbd3'), lin('#a9a598'), np.clip(.20 * dirt + .14 * wear, 0, 1)) * (1 + .012 * s.noise(.2, 3) + .02 * fi)[..., None]
    save('kooldeck', s, c, .0042 * isl + .0008 * s.noise(5, 25) + .0003 * fi, .72 + .1 * (1 - isl), (130, 190, 26), .7, '#d8d5cd')
@gen(512, 512, 8, 8)
def t_asphalt(s):
    d, i, n = s.cells(.04, 1, 1.); st = np.clip(1 - d / .022, 0, 1); q = s.per(i, n, .3, 1.7); cl = s.noise(.1, 3, .9)
    save('asphalt', s, mix(lin('#3c3c3c'), lin('#8a8782'), np.clip(st * q * .55 + .06 * s.white(), 0, 1)) * (1 + .12 * cl)[..., None], .008 * st * q, .93, (90, 75, 4), .7, '#56565a')
@gen(1024, 1024, 10, 10)
def t_grass(s):
    """St. Augustine lawn from above: broad curling blades over thatch, some tan runners."""
    z, i, t, c = s.splat(52000, .26, .034, .7, 22, 5, lambda T: .5 * T * (1.5 - T)); n = 52000; b = i < 0; r = s.rng; hue, val = r.normal(0, 1, n)[i], r.normal(0, 1, n)[i]; dead = (r.random(n) < .055)[i]; pat = np.tanh(s.noise(.12, 1.6, .7))
    g = mix(lin('#4e6829'), lin('#7f9048'), np.clip(.40 + .20 * hue + .18 * pat + .25 * t, 0, 1)); g = mix(g, lin('#a08c5a'), dead * .8); zz = np.clip(z / 1.35, 0, 1)
    g = g * ((.22 + 1.0 * zz ** 1.3) * (1 + .13 * val) * (1 - .15 * (np.abs(c) < .3)) )[..., None]; g[b] = lin('#3b3424') * .7
    save('grass', s, g, .035 * zz + .003 * (1 - c * c) * ~b, .82 - .12 * zz, (420, 230, 26), .9, '#5a6c33')
@gen(512, 512, 4, 4)
def t_mulch(s):
    z, i, t, c = s.splat(5200, .20, .05, .12, 34, 12); r = s.rng; n = 5200; b = i < 0; v, k = r.normal(0, 1, n)[i], r.random(n)[i]; fib = s.noise(12, 60)
    g = mix(lin('#5a3c2b'), lin('#8a6a52'), np.clip(k ** 2 + .12 * fib, 0, 1)) * ((.25 + .85 * z.clip(0, 1) ** 1.2) * (1 + .15 * v))[..., None]; g[b] = lin('#241a13')
    save('mulch', s, g, .05 * z.clip(0, 1) + .004 * fib * ~b, .92, (95, 70, 4), .9, '#573f31')
@gen(512, 512, 4, 4)
def t_plaster(s):
    cl = s.noise(.2, 4, 1.1); tr = s.noise(2, 16, .5, 1.8, 1); c = mix(lin('#e0e7e5'), lin('#b9c9c9'), np.clip(.34 + .2 * cl + .05 * tr, 0, 1)); c = mix(c, lin('#b8b09a'), .14 * ss(1, 2.4, s.noise(.4, 3)))
    save('plaster', s, c, .0012 * tr + .0006 * s.noise(10, 50), .6 + .04 * tr, (30, 26, 6), .5, '#d3dedc')
@gen(1024, 128, 4, .5)
def t_waterline(s):
    """6 in. dark slate-blue glazed pool tile with calcium haze along the water mark."""
    d, i, lu, lv, n, body, pil, h, tone = glazed(s, .5, .5, .012, 0, .0006, .02, .006, .22); cl = s.shuffle(s.noise(1.2, 14, .9), i, n)
    c = mix(lin('#263547'), lin('#47596a'), np.clip(.35 + .22 * cl + .2 * s.per(i, n), 0, 1)) * (tone * (1 - .15 * (1 - pil)))[..., None]; c = mix(c, lin('#b4bcbc'), .05 + .14 * ss(0, 1.8, s.noise(1, 12, .5)) * ss(-.05, .1, lv)); g = lin('#a7a8a2') * (1 + .1 * s.noise(3, 40))[..., None]
    save('waterline', s, mix(g, c, body), h + body * .0003 * s.shuffle(s.noise(3, 14), i, n), np.where(body > .5, .14 + .05 * np.abs(cl), .8), (24, 22, 6), .6)
@gen(512, 512, 3, 3)
def t_bark(s):
    a = s.warp(np.abs(s.noise(1.6, 9, .3, 1, 4)), .03 * s.noise(3, 14), .1 * s.noise(1, 6)); f = ss(0, 1.1, a) * (.8 + .2 * ss(-.5, .8, s.noise(4, 20, .3, 2, 1))); save('bark', s, (.35 + .65 * f) * (1 + .12 * s.noise(8, 60) + .1 * s.noise(.5, 3)), .03 * f + .005 * s.noise(10, 50), .95, (60, 60, 4), .9, .62)

# ---------- finish-swap surfaces ----------
def planks(s, nu, L, shades, light, dark, dens, bev, pore, var, warmth=.05):
    """Floor boards along v. Each board is cut from its own log: cathedral or straight grain from distance to a tilted pith."""
    W = s.tw / nu; k = round(s.th / L); U = s.U; col = np.floor(U / W).astype(int) % nu; off = (np.arange(nu) * .382 * L + s.rng.uniform(0, .25 * L, nu)) % L; V = s.V + off[col]; row = np.floor(V / L).astype(int); lx = U - (np.floor(U / W) + .5) * W; ly = V - (row + .5) * L; i = (row % k) * nu + col; n = nu * k
    P = lambda a, b: s.per(i, n, a, b); wa = s.shuffle(s.noise(.1, 1.2, 1., 1, 2.5), i, n); wb = s.shuffle(s.noise(1, 8, .8, 1, 8), i, n)
    cx = P(-1.1, 1.1) * W; dep = P(-.14, .14) + ly * P(-.09, .09) + .016 * wa; r = np.sqrt((lx - cx) ** 2 + dep ** 2 + .00008) + .0016 * wb; f = r * dens; f -= np.floor(f); ring = ss(0, .7, f) * (1 - ss(.84, 1, f))
    fib = s.shuffle(s.noise(15, 110, .2, 1, 30), i, n); por = ss(1., 2.1, s.shuffle(s.noise(30, 110, 0, 1, 14), i, n)); band = s.shuffle(s.noise(.6, 6, .7, 1, 25), i, n)
    c = mix(lin(light), lin(dark), np.clip(.42 * ring + .25 + .13 * band + .05 * fib + shades * P(-1, 1), 0, 1)) * ((1 + var * P(-1, 1)) * (1 - pore * por))[..., None]; w = warmth * P(-1, 1); c = c * np.stack([1 + w, 1 + 0 * w, 1 - w], -1)
    d = np.minimum(W / 2 - np.abs(lx), L / 2 - np.abs(ly)); e = ss(0, bev, d); return c * (.35 + .65 * ss(0, bev * .6, d))[..., None], .003 * e - .0005 * por - .00025 * ring + .0002 * s.noise(.5, 3), por, ring, e, i, n
@gen(1024, 1024, 4.6667, 8)
def t_planklvp(s): c, h, p, r, e, i, n = planks(s, 8, 4, .16, '#c39d6f', '#8c653f', 34, .010, .22, .06); save('planklvp', s, c, h, .42 + .10 * p + .04 * r + .1 * (1 - e), (230, 120, 34), .5, '#b08a5e')
@gen(1024, 1024, 5, 8)
def t_plankwal(s): c, h, p, r, e, i, n = planks(s, 12, 4, .2, '#86603f', '#43291b', 30, .009, .2, .10); save('plankwal', s, c, h, .33 + .12 * p + .04 * r + .12 * (1 - e), (200, 120, 34), .5, '#6e4a33')
@gen(1024, 1024, 8, 8)
def t_porcelain(s):
    """24 in. rectified porcelain, light-gray stone look, 1/8 in. joints."""
    d, i, lu, lv, n, body, pil, h, tone = glazed(s, 2, 2, .0125, 0, 0, .006, .004, .025); cl = s.shuffle(s.noise(.2, 5, 1.1), i, n); st = s.shuffle(s.warp(s.noise(.5, 24, .8, 3, 1), 0, .06 * s.noise(.3, 2)), i, n)
    c = mix(lin('#d4d6d3'), lin('#b2b5b3'), np.clip(.42 + .10 * cl + .13 * st, 0, 1)) * (tone + .012 * s.noise(20, 60))[..., None]; g = lin('#979995') * (1 + .06 * s.noise(3, 60))[..., None]
    save('porcelain', s, mix(g, c, body), h + body * .00008 * s.noise(4, 20), np.where(body > .5, .26 + .04 * cl * .6, .85), (90, 50, 24), .5, '#c9cbc8')
@gen(1024, 1024, 12, 12)
def t_polished(s):
    """Ground and polished concrete: cloudy cement, salt-and-pepper sand, hairline cracks. Neutral gray, tinted by `color`."""
    cl = s.noise(.08, 2.5, 1.2); d, i, n = s.cells(.03, 1, 1.); q = s.per(i, n, 0, 1); ag = 1 - ss(.006, .011, d); e, j, m = s.cells(3.6, 2, .9, du=.25 * s.noise(.2, 3, .8), dv=.25 * s.noise(.2, 3, .8)); e = e[..., 1] - e[..., 0]; cr = np.exp(-e / .006) * ss(.6, 1.4, s.noise(.1, .5))
    show = ss(-.6, 1.4, s.noise(.2, 2, .4)); c = (1 + .075 * cl + .045 * s.noise(4, 40, .5)) * (1 - .3 * cr) * (1 + show * ag * np.where(q > .6, .30 * q, -.42 * (1 - q))); save('polished', s, c, .0003 * s.noise(.2, 1.5) - .0006 * cr, .20 + .05 * np.abs(cl) + .3 * cr + .02 * s.noise(3, 30), (170, 20, 26), .3, .55)
@gen(512, 512, 3, 3)
def t_granite(s):
    """Polished dark granite: black and charcoal crystals, gray feldspar, bronze flecks."""
    du, dv = .012 * s.noise(6, 40), .012 * s.noise(6, 40); d, i, n = s.cells(.05, 1, 1., du=du, dv=dv); d2, i2, n2 = s.cells(.026, 1, 1., du=dv, dv=du); q, q2 = s.per(i, n, 0, 1), s.per(i2, n2, 0, 1)
    c = mix(lin('#232222'), lin('#474543'), q ** 1.5); c = np.where((q2 > .80)[..., None], lin('#8a8680') * (.5 + .6 * q)[..., None], c); c = np.where(((q2 > .72) & (q2 < .79))[..., None], lin('#6e5138'), c); c = np.where((q2 < .22)[..., None], lin('#121213'), c) * (1 + .12 * s.noise(.3, 2) + .1 * s.noise(30, 80))[..., None]
    save('granite', s, c, .00001 * s.noise(5, 20), .09 + .03 * q2, (110, 4, 12), .3, '#3d3b3a')
@gen(512, 1024, 2, 4)
def t_butcher(s):
    """Edge-grain maple and oak staves, oiled."""
    c, h, p, r, e, i, n = planks(s, 14, 1.3333, .24, '#cfa46c', '#9a6b3a', 44, .0022, .16, .09, .04); save('butcher', s, c, h * .12, .38 + .1 * p + .04 * r, (120, 40, 14), .4, '#b88b54')
@gen(512, 512, 4, 4)
def t_seam(s):
    """Standing-seam panels, 16 in., ribs along v, light oil-canning. Neutral, tinted by `color`."""
    x = (s.U + 4 / 6) % (4 / 3) - 2 / 3; a = np.abs(x); rib = 1 - ss(.030, .055, a); str_ = 1 - ss(.012, .03, np.abs(a - .33)); h = .085 * rib + .006 * str_ + .006 * s.noise(.2, 1.1, 0, 1, 1.4) * (1 - rib); ao = np.exp(-((a - .068) / .02) ** 2)
    save('seam', s, (1 - .32 * ao) * (1 + .012 * s.noise(.3, 4) + .02 * s.noise(4, 60, .3, 1, 9)), h, .38 + .03 * s.noise(.5, 8), (18, 26, 8), 1.3, .85)
@gen(1024, 1024, 8, 8.6667)
def t_rooftile(s):
    """Concrete S-tile, 12 x 13 in. exposure. v runs DOWN the slope."""
    b = 8.6667 / 8; V = s.V + .008 * s.noise(.2, 1); r = np.floor(V / b).astype(int) % 8; y = V / b - np.floor(V / b); U = s.U; c = np.floor(U).astype(int) % 8; x = U % 1; i = r * 8 + c; n = 64
    prof = np.where(x < .62, np.sin(np.pi * x / .62) ** 1, -.28 * np.sin(np.pi * (x - .62) / .38)); h = .22 * prof + (.055 * y + .02 * s.per(i, n) * (x - .5)) + .0012 * s.noise(15, 60); lap = np.exp(-np.minimum(x, 1 - x) / .012); sh = 1 - ss(.0, .13, y)
    q = s.per(i, n); k = mix(lin('#b8745a'), lin('#8a4c37'), np.clip(.5 + .30 * q + .10 * s.noise(.3, 8, .6), 0, 1)); k = mix(k, lin('#6b5a50'), .16 * ss(0, 2, s.noise(.4, 9, .4))) * ((1 - .62 * sh) * (1 - .45 * lap) * (.55 + .45 * ss(-.35, .7, prof)) * (1 + .06 * s.white()))[..., None]
    save('rooftile', s, k, h, .84, (190, 170, 6), 2.2, '#a8644a')

# ---------- rugs (map once) ----------
def pile(s, size, a): d, i, n = s.cells(size, 1, .9); t = np.clip(1 - d / (size * .7), 0, 1); return 1 + a * (t - t.mean()) + a * .3 * s.per(i, n), t
@gen(820, 1024, 8, 10)
def t_rug_diamond(s):
    """Cream shag with hand-drawn broken lozenge lines, some doubled."""
    X, Y = s.U + .022 * s.noise(.2, 1.6), s.V + .022 * s.noise(.2, 1.6); ln = np.zeros((s.h, s.w)); kn = s.noise(5, 24)
    for sg in (1, -1):
        p = (X * 1.35 + sg * Y) / 1.68; f = p - np.floor(p); k = np.floor(p).astype(int) % 24; o = s.rng.uniform(-.09, .09, 24)[k]; dbl = s.rng.random(24)[k] < .4; t = (Y * 1.0 - sg * X * .8); gap = np.sin(t * TAU / 2.1 + s.rng.uniform(0, 6, 24)[k]) > -.8; dash = (t * 9) % 1 < .74
        for q, use in ((.5, True), (.565, dbl)): ln = np.maximum(ln, (1 - ss(.010, .023, np.abs(f - q - o) + .004 * kn)) * gap * dash * use)
    pl, t = pile(s, .03, .30); c = mix(lin('#e2dccf') * (1 + .03 * s.noise(.3, 3))[..., None], lin('#77706a'), ln * .85) * pl[..., None]
    save('rug_diamond', s, c, .009 * t + .004 * s.noise(3, 14) - .004 * ln, .97, (170, 110, 4), .8)
def oriental(s, stem, pal, wear, mean, kb):
    """An original oriental layout: medallion, pendants, corner pieces, vine field, three-part border. Drawn on a knot grid, then worn."""
    kn = .021; X, Y = (np.floor(s.U / kn) + .5) * kn, (np.floor(s.V / kn) + .5) * kn; x, y = np.abs(X - 4), np.abs(Y - 5); bg, field, med, acc, lt, dk = [lin(c) for c in pal]
    def ros(px, py, R, m, a=.25): r = np.hypot(px, py); th = np.arctan2(py, px); e = R * (1 + a * np.cos(m * th)); return r / e
    c = np.broadcast_to(field, (s.h, s.w, 3)).copy()
    def put(mask, col): c[mask] = col
    def flower(px, py, R, m, a, b, d): q = ros(px, py, R, m); put(q < 1.18, dk); put(q < 1., a); put(q < .62, b); put(q < .3, d)
    # vine lattice in the field
    v1 = np.abs((x + .16 * np.sin(y * TAU / .9)) % .92 - .46); v2 = np.abs((y + .16 * np.sin(x * TAU / .92)) % .9 - .45); put((v1 < .021) | (v2 < .021), lt)
    lx, ly = x % .92 - .46, y % .9 - .45; flower(lx, ly, .155, 6, acc, lt, med); lf = np.hypot((np.abs(lx) - .27) / 1.6, np.abs(ly) - .17) < .045; put(lf, med); lf2 = np.hypot(np.abs(lx) - .17, (np.abs(ly) - .29) / 1.6) < .04; put(lf2, bg)
    lx, ly = (x + .46) % .92 - .46, (y + .45) % .9 - .45; flower(lx, ly, .115, 8, lt, acc, dk)
    # medallion, pendants, corners (scalloped lozenges)
    th = np.arctan2(y, x); r = np.hypot(x / 1.0, y / 1.42) * (1 + .055 * np.cos(16 * th))
    for R, col in ((1.62, dk), (1.57, lt), (1.51, med), (1.18, dk), (1.14, acc), (.80, lt), (.76, bg), (.44, dk), (.41, acc)): put(r < R, col)
    for R, m, k in ((1.34, 16, .085), (.95, 12, .075), (.6, 8, .07)):
        a = np.arctan2(y / 1.42, x) * m / TAU; a = np.abs(a - np.round(a)) * TAU / m; rr = np.hypot(x, y / 1.42); q = np.hypot((rr - R), a * R); put(q < k * 1.25, dk); put(q < k, lt); put(q < k * .5, acc)
    flower(x, y, .27, 8, lt, med, dk); py = y - 2.72; q = np.abs(x) / .30 + np.abs(py) / .48; put(q < 1.1, dk); put(q < 1., med); put(q < .55, lt); put(q < .3, acc)
    cx, cy = 3.05 - x, 4.05 - y; r = np.hypot(cx, cy / 1.25) * (1 + .06 * np.cos(14 * np.arctan2(cy, cx)))
    for R, col in ((1.42, dk), (1.37, lt), (1.31, bg), (.95, dk), (.92, med), (.55, lt), (.5, acc)): put(r < R, col)
    a = np.arctan2(cy / 1.25, cx) * 14 / TAU; a = np.abs(a - np.round(a)) * TAU / 14; q = np.hypot(np.hypot(cx, cy / 1.25) - 1.13, a * 1.13); put(q < .085, lt); put(q < .045, acc)
    # borders
    e = np.minimum(4 - x, 5 - y); along = np.where(4 - x < 5 - y, y, x); pitch = np.where(4 - x < 5 - y, 10 / 16, 8 / 13)
    for a, b, col in ((0, .95, dk), (.03, .92, acc), (.06, .20, lt), (.22, .74, bg), (.76, .89, lt)): put((e >= a) & (e < b), col)
    for mid in (.13, .825): q = np.hypot((along % .16) - .08, (e - mid)); put(q < .05, acc); put(q < .022, dk)
    B = (e > .23) & (e < .73); w = e - .48 - .12 * np.sin(along * TAU / pitch / 2); put(B & (np.abs(w) < .018), lt); l2 = along % pitch - pitch / 2; q = ros(l2, e - .48, .15, 6); put(B & (q < 1.15), dk); put(B & (q < 1), med); put(B & (q < .6), lt); put(B & (q < .3), acc)
    l3 = (along + pitch / 2) % pitch - pitch / 2; q = np.abs(l3) / .10 + np.abs(e - .48) / .17; put(B & (q < 1), lt); put(B & (q < .55), acc)
    ab = s.noise(.3, 2.5, .6, 4, 1); ab = np.repeat(ab[:, :1], s.w, 1) * .018 + .012 * ab; w0 = np.clip(wear + .20 * s.noise(.2, 3, .6) + .13 * s.noise(4, 20, 0, 1.5, 1) + .10 * s.noise(20, 60), 0, .96); c = mix(c, bg * .35 + lt * .65, w0) * (1 + ab)[..., None]
    pl, t = pile(s, .022, .26); rows = .5 + .5 * np.cos(s.V * TAU / .042); save(stem, s, c * (pl * (.96 + .04 * rows))[..., None], .0035 * t + .001 * rows - .003 * w0, .95, kb, .6, mean)
@gen(820, 1024, 8, 10)
def t_rug_persian(s): oriental(s, 'rug_persian', ('#565861', '#8d8780', '#86665a', '#9c8571', '#c0b7a9', '#38383c'), .40, '#8d8780', (190, 90, 4))
@gen(820, 1024, 8, 10)
def t_rug_faded(s): oriental(s, 'rug_faded', ('#a9a59f', '#c9c4ba', '#a8a39c', '#b9b0a2', '#ddd8ce', '#8f8c88'), .42, '#c8c3b9', (140, 80, 4))

# ---------- wall art: original abstract prints (map once) ----------
def canvas(s): return .00035 * np.cos(s.U * TAU * 38) * np.cos(s.V * TAU * 38)
def stroke(s, pts, w, seed, dry=.5):
    """One loaded brush stroke along a smooth path. Returns coverage and a bristle tone field."""
    r = np.random.default_rng(seed); p = np.array(pts, float); n = len(p); t = np.linspace(0, n - 1, 900); q = np.stack([ndi.map_coordinates(ndi.spline_filter1d(p[:, k], mode='nearest'), [t], order=3, prefilter=False, mode='nearest') for k in (0, 1)], -1)
    d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; A = np.stack([s.U, s.V], -1).reshape(-1, 2); _, i = cKDTree(q).query(A, workers=-1); o = A - q[i]; cr = (o[:, 0] * -d[i, 1] + o[:, 1] * d[i, 0]).reshape(s.h, s.w); al = np.hypot(o[:, 0], o[:, 1]).reshape(s.h, s.w); tt = (i / 899).reshape(s.h, s.w)
    b = ndi.gaussian_filter(r.standard_normal((40, 160)), (2.2, 1.0)); b /= b.std(); br = ndi.map_coordinates(b, [tt * 39, (cr / w * .5 + .5).clip(0, 1) * 159], order=1); edge = 1 - ss(.86, 1.0, al / (w * (1 + .10 * br))); cov = edge * ss(-1.2, -.3, br + 1.6 - 2.4 * dry * tt); return cov, br
def wash(s, cx, cy, rx, ry, rot, rough=.25):
    """A watercolour pool: irregular rim, pigment gathered at the edge."""
    u, v = s.U - cx, s.V - cy; a, b = np.cos(rot) * u + np.sin(rot) * v, -np.sin(rot) * u + np.cos(rot) * v; r = np.hypot(a / rx, b / ry) + rough * .45 * s.noise(.3, 3, 1.) + .006 * s.noise(4, 24); m = 1 - ss(.96, 1.0, r); return m, m * (.55 + .45 * ss(.72, .99, r) + .18 * s.noise(.6, 8, 1.))
def glaze(c, col, t): return c * mix(np.ones(3), lin(col) / .85, np.clip(t, 0, 1))
def paper(s, col='#e6e3dc'): return lin(col) * (1 + .012 * s.noise(10, 80) + .008 * s.noise(.3, 3))[..., None] * np.ones((s.h, s.w, 1))
@gen(512, 512, 3, 3)
def t_art_a(s):
    """Overlapping slate, navy and stone washes with ink contours."""
    c = paper(s)
    for x, y, rx, ry, ro, col, k in ((.85, 2.15, .75, .55, .5, '#8f9aa6', .8), (2.1, 1.9, .62, .85, -.4, '#c2b8aa', .8), (1.35, 1.05, .9, .48, .25, '#33435c', .85), (2.35, .75, .42, .55, .2, '#8c969c', .75), (.55, .75, .38, .6, -.3, '#bfae9c', .7), (1.75, 2.55, .4, .28, .1, '#232d3f', .85)): m, p = wash(s, x, y, rx, ry, ro); c = glaze(c, col, p * k)
    for k, (P, w) in enumerate((([(.2, 1.7), (.9, 1.45), (1.5, 1.75), (2.2, 1.35), (2.85, 1.6)], .013), ([(1.0, .2), (1.2, .9), (.9, 1.6), (1.25, 2.3), (1.1, 2.85)], .009), ([(1.9, .3), (2.5, 1.1), (2.0, 1.9), (2.45, 2.7)], .010))): m, b = stroke(s, P, w, 70 + k, .3); c = mix(c, lin('#1e2228'), m * .85)
    save('art_a', s, c, canvas(s), .72, (42, 10, 4), .3)
@gen(512, 512, 3, 3)
def t_art_b(s):
    """Plaster-white contour bands on oatmeal ground, combed relief."""
    p = s.warp(1.9 * s.U / 3 + .9 * s.V / 3 + .42 * s.noise(.1, .75, .6), .0, .0) * 4.2; f = np.abs(p - np.floor(p) - .5) * 2; m = ss(.42, .56, f + .05 * s.noise(2, 14)); rd = np.sqrt(np.clip((f - .42) / .58, 0, 1))
    c = mix(lin('#cdbfa8') * (1 + .06 * s.noise(3, 30))[..., None], lin('#e8e3d8') * (1 + .015 * s.noise(3, 40))[..., None], m); save('art_b', s, c, canvas(s) + .012 * rd * m + .0008 * s.noise(8, 40) * m, .8, (36, 40, 4), .6)
@gen(1024, 614, 5, 3)
def t_art_c(s):
    """Row of falling teal, ink and mist strokes on white, with a loose waterline."""
    c = paper(s, '#e8e7e2'); r = np.random.default_rng(5)
    for x, y, rx, ry, col, k in ((1.2, 1.25, 1.3, .30, '#c5d3d2', .6), (3.5, 1.35, 1.4, .34, '#cfd6d6', .6), (2.4, .85, 1.7, .16, '#b9c4c4', .5)): m, p = wash(s, x, y, rx, ry, 0, .3); c = glaze(c, col, p * k)
    cols = ['#1f6f73', '#2c8d8a', '#16343c', '#7fb3ae', '#3a4a50', '#9aa7a6', '#205a66', '#b79c62']; x = .5
    for k in range(17): x += r.uniform(.17, .32); top = 2.25 + r.uniform(-.35, .35); bot = top - r.uniform(.5, 1.35); w = r.uniform(.045, .125); m, b = stroke(s, [(x, top), (x + r.uniform(-.05, .05), top * .6 + bot * .4), (x + r.uniform(-.08, .08), bot)], w, k, .75); c = mix(c, lin(cols[r.integers(8)]) * (1 + .2 * b)[..., None].clip(.4), m * .9)
    m, b = stroke(s, [(.5, 1.05), (1.7, .98), (3.1, 1.1), (4.5, 1.0)], .022, 99, .95); c = mix(c, lin('#2a3336'), m * .7); save('art_c', s, c, canvas(s) + .0006 * s.noise(4, 20), .7, (70, 14, 5), .3)
@gen(512, 512, 3, 3)
def t_art_d(s):
    """Big looping charcoal and gray gestures with a blush field."""
    c = paper(s, '#e4e2dd'); m, p = wash(s, 1.0, 1.9, .85, .6, .4, .3); c = glaze(c, '#cbb3a6', p * .6); m, p = wash(s, 2.2, .9, .6, .5, 0, .3); c = glaze(c, '#c4c6c6', p * .7)
    for k, (P, w, col, dr) in enumerate((([(.25, .5), (1.0, 1.0), (1.3, 2.0), (2.0, 2.5), (2.6, 1.9), (2.1, 1.2), (1.2, 1.1)], .17, '#8d8f90', .6), ([(2.8, 2.7), (2.2, 2.1), (1.9, 1.2), (1.3, .6), (.5, .75)], .12, '#25262a', .75), ([(.4, 2.6), (.8, 2.2), (.7, 1.5), (1.1, .4)], .05, '#3d3f44', .7), ([(1.4, 2.8), (2.4, 2.75), (2.75, 1.5), (2.5, .4)], .035, '#6d6a68', .8))): m, b = stroke(s, P, w, 40 + k, dr); c = mix(c, lin(col) * (1 + .22 * b)[..., None].clip(.4), m * .92)
    save('art_d', s, c, canvas(s) + .0006 * s.noise(4, 20), .7, (46, 12, 4), .3)

# ---------- materials ----------
def mats():
    """Update only the keys this file owns; other authors' entries are left alone. Colours of tinted maps are solved so the average equals the target."""
    means = json.load(open(MEANS)); J = json.load(open(MJ))
    def put(k, stem=None, want=None, **kw):
        d = J.setdefault(k, {}); d.setdefault('rough', .6)
        if stem: _, _, _, tw, th = G[stem]; d['tex'] = stem; d['tile'] = [tw, th]; d['color'] = '#ffffff' if want is None else hexs(np.clip(lin(want) / np.array(means[stem]), 0, 1))
        elif want: d['color'] = want
        d.update(kw)
    for k, st in (('floor_tile', 'tile16'), ('floor_tile_bath', 'tilebath'), ('garage_slab', 'slab'), ('shingle', 'shingle'), ('driveway', 'concrete'), ('pool_deck', 'kooldeck'), ('asphalt', 'asphalt'), ('lawn', 'grass'), ('mulch', 'mulch'), ('pool_plaster', 'plaster'), ('pool_tile', 'waterline'), ('quartz', 'quartz'), ('subway', 'subway'), ('subway_bath4x4', 'tile4'), ('tile_fireplace', 'fptile'), ('wood_oak', 'oak'), ('wood_walnut', 'walnut'), ('wood_dark', 'darkwood'), ('rug_diamond', 'rug_diamond'), ('rug_persian', 'rug_persian'), ('rug_faded', 'rug_faded'), ('art_a', 'art_a'), ('art_b', 'art_b'), ('art_c', 'art_c'), ('art_d', 'art_d')): put(k, st)
    put('glass_obscure_leaf', 'leafglass', rough=.3, transmission=1, ior=1.45)
    for k, st, w in (('wall_paint', 'paint', '#c6cbc5'), ('ceiling', 'ceiling', '#e7e6e0'), ('carpet_brown', 'carpet', '#6a5b4c'), ('stucco_white', 'stucco', '#e6e7e3'), ('stucco_gray', 'stucco', '#a5abb0'), ('soffit', 'soffit', '#dcdcd7'), ('fabric_cream', 'linen', '#dcd6ca'), ('fabric_gray', 'linen', '#b3b2ae'), ('fabric_charcoal', 'linen', '#55504c'), ('fabric_taupe', 'linen', '#a0968a'), ('fabric_blue', 'linen', '#5d7488'), ('bedding_white', 'linen', '#e4e2dc'), ('leather_brown', 'leather', '#5a4236'), ('bark_palm', 'bark', '#8d7a63'), ('bark_oak', 'bark', '#6a5b4c'), ('neighbor_wall', 'stucco', '#cdbfab'), ('neighbor_roof', 'shingle', '#5b5550'), ('drywall_raw_yellow', 'paint', '#d3bb86')): put(k, st, w)
    for k, w in (('trim_white', '#e9e8e3'), ('door_white', '#e8e7e2'), ('fence_vinyl', '#e9e9e6'), ('cage_white', '#e8e9e9'), ('appliance_white', '#e8e9e7'), ('porcelain', '#ebe9e3'), ('tile_band_beige', '#d9c7a6')): put(k, want=w)
    S = lambda kind, i, st=None, w=None, **kw: put(f'swap_{kind}_{i}', st, w, **kw)
    S('floor', 'carpet', 'carpet', '#8b7a68', rough=.98); S('floor', 'lvp', 'planklvp', rough=.45); S('floor', 'wood', 'plankwal', rough=.38); S('floor', 'porcelain', 'porcelain', rough=.28); S('floor', 'concrete', 'polished', '#9a9c9b', rough=.22)
    for i, w in (('white', '#e8e5dd'), ('greige', '#cfc8ba'), ('sage', '#b7c2ad'), ('navy', '#3a4a5e')): S('walls', i, 'paint', w, rough=.65)
    S('counter', 'granite', 'granite', rough=.1); S('counter', 'butcher', 'butcher', rough=.4); S('counter', 'concrete', 'polished', '#8f918f', rough=.3)
    S('cab', 'white', None, '#e8e7e3', rough=.4); S('cab', 'navy', None, '#2f3e55', rough=.4); S('cab', 'oak', 'oak', '#bd935d', rough=.48)
    S('roof', 'charcoal', 'shingle', '#3a3c40', rough=.93); S('roof', 'metal', 'seam', '#aeb4b8', rough=.4, metal=.25); S('roof', 'tile', 'rooftile', rough=.85)
    for i, w in (('sand', '#d9cdb6'), ('slate', '#7f8f9c'), ('char', '#4a4d50')): S('exterior', i, 'stucco', w, rough=.86)
    t = MJ + '.tmp_tex'; open(t, 'w').write('{\n' + ',\n'.join(json.dumps(k) + ': ' + json.dumps(v) for k, v in J.items()) + '\n}\n'); os.replace(t, MJ)
MEANS = os.path.join(ROOT, 'tools', 'v2', 'data', 'texture_means.json')
if __name__ == '__main__':
    want = [a for a in sys.argv[1:] if not a.startswith('--')] or ([] if '--mats' in sys.argv else list(G)); t0 = time.time()
    for k in want: f, w, h, tw, th = G[k]; f(Tex(w, h, tw, th, zlib.crc32(k.encode()) % 100000))
    old = json.load(open(MEANS)) if os.path.exists(MEANS) else {}; old.update({k: [round(float(x), 5) for x in v] for k, v in MEAN.items()}); json.dump(old, open(MEANS, 'w'))
    if not want or len(want) == len(G): mats()
    print('%.0f s, tex/ %.2f MB' % (time.time() - t0, sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT)) / 1e6))
