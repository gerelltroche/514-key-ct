"""Catalog thumbnails, drawn from the shipped GLB itself with numpy: a few seconds each, no Blender renderer, no render lock, the same picture every time.
  python3 tools/v2/items/snap.py id [id ...] [--out DIR] [--size 400] [--view a|front|back|side|close|top] [--slots fabric=name]
Studio light: soft key from the left with a real shadow, fill from the right, sky light dimmed by the baked shading, a studio to mirror in metal and glass.
Transparent background with a soft shadow on the floor, so it sits on any light page."""
import os, sys, json, math, re, struct, subprocess, tempfile
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.abspath(os.path.join(HERE, '..', '..', '..', 'app', 'v2', 'assets')); OUT = os.path.join(A, 'items'); VERSION = 3      # raise VERSION when the look changes: every thumbnail is redrawn
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
enc = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - .055)
hexs = lambda h: lin(np.array([int(h.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)]) / 255.)
nrm = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
DOUBLE = re.compile(r'leaf|frond|hedge|curtain|lamp_shade|screen_mesh|glass|lawn_blade|fabric|bedding|rug|art_|label|cardboard|water|mirror')
def materials():
    m = json.load(open(os.path.join(A, 'materials.json')))
    for f in sorted(os.listdir(HERE)):
        if f.endswith('_materials.json'):
            try: m.update(json.load(open(os.path.join(HERE, f))))
            except ValueError: pass
    return m
def load(path):
    """Triangles of a GLB in plan axes (x, y back, z up): P, N, U, O (shading) per corner, M = index into names [(slot, material)]."""
    with tempfile.TemporaryDirectory() as t: q = os.path.join(t, 'a.glb'); subprocess.run(['node', os.path.join(HERE, 'unpack.mjs'), path, q], check=True); b = open(q, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); B = b[28 + n:]; T = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; K = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)
    def acc(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; k = K[a['type']]; ty = T[a['componentType']]; e = k * ty().nbytes; st = v.get('byteStride', 0) or e; raw = np.frombuffer(B, np.uint8, count=(a['count'] - 1) * st + e, offset=v.get('byteOffset', 0) + a.get('byteOffset', 0))
        r = np.lib.stride_tricks.as_strided(raw, (a['count'], e), (st, 1)).copy().view(ty).reshape(a['count'], k).astype(float); return r / float(np.iinfo(ty).max) if a.get('normalized') else r
    P, N, U, O, M, names = [], [], [], [], [], []; f = lambda v: np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
    for nd in J['nodes']:
        if 'mesh' not in nd: continue
        s = np.array(nd.get('scale', [1, 1, 1])); tr = np.array(nd.get('translation', [0, 0, 0])); ex = nd.get('extras', {})
        for p in J['meshes'][nd['mesh']]['primitives']:
            at = p['attributes']; ix = acc(p['indices']).astype(int).ravel(); P.append(f(acc(at['POSITION']) * s + tr)[ix].reshape(-1, 3, 3)); N.append(f(acc(at['NORMAL']))[ix].reshape(-1, 3, 3)); uv = acc(at['TEXCOORD_0'])[ix].reshape(-1, 3, 2); uv[..., 1] = 1 - uv[..., 1]; U.append(uv); O.append(acc(at['COLOR_0'])[ix][:, 0].reshape(-1, 3)); M.append(np.full(len(ix) // 3, len(names))); names.append((ex.get('slot', ''), J['materials'][p['material']]['name']))
    return dict(P=np.concatenate(P), N=np.concatenate(N), U=np.concatenate(U), O=np.concatenate(O), M=np.concatenate(M), names=names)
def raster(x, y, iw, W, H, tris=None, cull=None, zmin=None):
    """Nearest triangle per pixel; x, y, iw (1/depth) are (n, 3). Returns triangle id (-1 none), screen barycentrics b1, b2, and 1/depth."""
    zb = np.zeros((H, W)) if zmin is None else zmin.copy(); idb = np.full((H, W), -1); B1 = np.zeros((H, W)); B2 = np.zeros((H, W)); X0, X1 = np.maximum(0, np.floor(x.min(1) - .5)).astype(int), np.minimum(W - 1, np.ceil(x.max(1) - .5)).astype(int); Y0, Y1 = np.maximum(0, np.floor(y.min(1) - .5)).astype(int), np.minimum(H - 1, np.ceil(y.max(1) - .5)).astype(int)
    ar = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0]); ok = (np.abs(ar) > 1e-7) & (X0 <= X1) & (Y0 <= Y1)
    if cull is not None: ok &= (ar < 0) | ~cull
    if tris is not None: ok &= tris
    gx, gy = np.arange(W) + .5, np.arange(H) + .5
    for f in np.nonzero(ok)[0]:
        xa, xb, ya, yb = X0[f], X1[f] + 1, Y0[f], Y1[f] + 1; ax, bx, cx = x[f]; ay, by, cy = y[f]; q = iw[f]; k = 1 / ar[f]; dx = gx[xa:xb] - ax; dy = (gy[ya:yb] - ay)[:, None]; b1 = (dx * (cy - ay) - (cx - ax) * dy) * k; b2 = ((bx - ax) * dy - dx * (by - ay)) * k; z = q[0] + b1 * (q[1] - q[0]) + b2 * (q[2] - q[0]); s = zb[ya:yb, xa:xb]; m = (b1 >= -1e-6) & (b2 >= -1e-6) & (b1 + b2 <= 1.000001) & (z > s)
        if m.any(): s[m] = z[m]; idb[ya:yb, xa:xb][m] = f; B1[ya:yb, xa:xb][m] = b1[m]; B2[ya:yb, xa:xb][m] = b2[m]
    return idb, B1, B2, zb
def studio(r, rough):
    """Light seen in a mirror direction: pale room, a window-like softbox on the left, a strip on the right, darker floor."""
    z = r[:, 2]; k = 1 / (1 + 2.2 * rough); s = .03 + rough * .5
    def box(d, w, h): u = nrm(np.cross([0, 0, 1.], d)); v = np.cross(d, u); return ss(w + s, w - s, np.abs(r @ u)) * ss(h + s, h - s, np.abs(r @ v)) * (r @ d > 0)
    return .34 + .3 * ss(-.2, .9, z) - .16 * ss(.05, -.7, z) + 1.9 * k * box(nrm(np.array([-.75, -.6, .5])), .42, .34) + k * box(nrm(np.array([.95, -.2, .3])), .1, .5) - .22 * k * ss(.12, 0, np.abs(z + .02))
_tex = {}
def texture(d, kind, ppf):
    """Texture brought to about one texel per picture point, so fine weaves do not sparkle."""
    p = os.path.join(A, d.get('texBase', 'tex/'), f"{d['tex']}_{kind}.webp"); t = d.get('tile', [1, 1])
    if not os.path.exists(p): return None
    im = Image.open(p).convert('RGB'); w = max(8, min(im.width, int(t[0] * ppf * 1.1))); h = max(8, min(im.height, int(t[1] * ppf * 1.1))); key = (p, w, h)
    if key not in _tex: a = np.asarray(im, float) / 255; a = lin(a) if kind == 'a' else a; _tex[key] = np.stack([np.asarray(Image.fromarray(a[..., c].astype(np.float32)).resize((w, h), Image.BOX)) for c in range(3)], -1)
    return _tex[key]
def sample(t, uv, tile):
    h, w = t.shape[:2]; x = uv[:, 0] / tile[0] * w - .5; y = (1 - uv[:, 1] / tile[1]) * h - .5; x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = (x - x0)[:, None], (y - y0)[:, None]; g = lambda j, i: t[j % h, i % w]; return (g(y0, x0) * (1 - fx) + g(y0, x0 + 1) * fx) * (1 - fy) + (g(y0 + 1, x0) * (1 - fx) + g(y0 + 1, x0 + 1) * fx) * fy
def draw(it, size=400, view='a', over=None, mats=None, bg=None):
    """RGBA picture of a catalog item (RGB over bg if given)."""
    mats = mats or materials(); G = load(os.path.join(OUT, it['id'] + '.glb')); P, N, U, O, M = (G[k] for k in 'PNUOM'); names = [(over or {}).get(s, m) if s else m for s, m in G['names']]; D = [mats.get(m, dict(color='#ff00ff')) for m in names]; W = H = size * 2; pl = it.get('place', 'floor')
    V = P.reshape(-1, 3); lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2; R = np.linalg.norm(hi - lo) / 2; flat = pl != 'wall' and (hi - lo)[2] < .28 * max((hi - lo)[:2])
    az, el, fov = dict(a=(-32, 17, 24), front=(0, 8, 24), back=(150, 18, 24), side=(-90, 10, 24), close=(-28, 24, 45), top=(-20, 55, 24))[view]
    if view == 'a': az, el = {'rug': (-32, 40), 'ceiling': (-32, -8), 'wall': (-26, 6)}.get(pl, (az, 32 if flat else el))
    a, e = math.radians(az), math.radians(el); d = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)]); right = np.array([math.cos(a), math.sin(a), 0]); up = np.cross(d, right); tx = math.tan(math.radians(fov) / 2); X, Y, Z = (V - c) @ right, (V - c) @ up, (V - c) @ d; cx, cy = (X.min() + X.max()) / 2, (Y.min() + Y.max()) / 2
    need = lambda: max((np.abs(X - cx) / (tx * .9) + Z).max(), (np.abs(Y - cy) / (tx * .9) + Z).max())
    if view == 'close': dist = max(1.6, R * .95); cx = 0; cy = .12 * (hi - lo)[2]
    else:
        for _ in range(12): dist = need(); u, v = (X - cx) / (dist - Z), (Y - cy) / (dist - Z); cx += (u.max() + u.min()) / 2 * dist; cy += (v.max() + v.min()) / 2 * dist
        dist = need()
    w = np.maximum(.05, dist - Z).reshape(-1, 3); f = W / 2 / tx; sx = (X.reshape(-1, 3) - cx) / w * f + W / 2; sy = H / 2 - (Y.reshape(-1, 3) - cy) / w * f; eye = c + right * cx + up * cy + d * dist; ppf = f / dist
    ck = np.array([not (DOUBLE.search(m) or q.get('doubleSided')) for m, q in zip(names, D)])[M]; op = np.array([.24 if q.get('transmission') else q.get('opacity', 1) for q in D]); tr = (op < 1)[M]
    # key light with a soft shadow map
    L = nrm(np.array([-.62, -.62, .82])); lr = nrm(np.cross([0, 0, 1.], L)); lu = np.cross(L, lr); SM = 420; sc = SM / (R * 2.9); q3 = np.stack([(V - c) @ lr, (V - c) @ lu, (V - c) @ L], 1).reshape(-1, 3, 3); sm = raster(q3[..., 0] * sc + SM / 2, SM / 2 - q3[..., 1] * sc, 1 / (R * 3 - q3[..., 2]), SM, SM, ~tr)[3]; smd = np.where(sm > 0, R * 3 - 1 / np.maximum(sm, 1e-9), -99.)
    def shadow(p, bias, wid=.07, k=20):
        q = p - c; x, y, z = (q @ lr) * sc + SM / 2, SM / 2 - (q @ lu) * sc, q @ L; s = 0
        for i in range(k): r_ = math.sqrt((i + .5) / k) * wid * R * sc; g = i * 2.4; s = s + (smd[np.clip((y + r_ * math.sin(g)).astype(int), 0, SM - 1), np.clip((x + r_ * math.cos(g)).astype(int), 0, SM - 1)] < z + bias + .02 * R)
        return s / k
    F = nrm(np.array([.85, -.5, .35])); outc = np.zeros((H, W, 3)); outa = np.zeros((H, W))
    def shade(sel, idb, b1, b2):
        t = idb[sel]; b1, b2 = b1[sel], b2[sel]; iw = 1 / w[t]; k0, k1, k2 = (1 - b1 - b2) * iw[:, 0], b1 * iw[:, 1], b2 * iw[:, 2]; s = k0 + k1 + k2; B = np.stack([k0 / s, k1 / s, k2 / s], 1); mix = lambda q: (q[t] * B.reshape(B.shape + (1,) * (q.ndim - 2))).sum(1); p, n, uv, ao = mix(P), nrm(mix(N)), mix(U), mix(O); m = M[t]; vd = nrm(eye - p); n = np.where((((n * vd).sum(1) < 0) & ~ck[t])[:, None], -n, n)
        e1, e2 = P[t, 1] - P[t, 0], P[t, 2] - P[t, 0]; u1, u2 = U[t, 1] - U[t, 0], U[t, 2] - U[t, 0]; det = u1[:, 0] * u2[:, 1] - u2[:, 0] * u1[:, 1]; det = np.where(np.abs(det) < 1e-12, 1e-12, det)[:, None]; Tn = (e1 * u2[:, 1:] - e2 * u1[:, 1:]) / det; Tn = nrm(Tn - n * (Tn * n).sum(1, keepdims=True)); Bt = (e2 * u1[:, :1] - e1 * u2[:, :1]) / det; Bt = nrm(Bt - n * (Bt * n).sum(1, keepdims=True))
        col = np.zeros((len(t), 3)); rough, metal, shn = np.zeros(len(t)), np.zeros(len(t)), np.zeros(len(t)); em = np.zeros((len(t), 3))
        for i, q in enumerate(D):
            g = m == i
            if not g.any(): continue
            al = np.repeat(hexs(q.get('color', '#ffffff'))[None], g.sum(), 0); rough[g] = q.get('rough', .6); metal[g] = q.get('metal', 0); shn[g] = q.get('sheen', 0)
            if q.get('tex'):
                tl = q.get('tile', [1, 1]); ta, tn = texture(q, 'a', ppf), texture(q, 'n', ppf)
                if ta is not None: al = al * sample(ta, uv[g], tl)
                if tn is not None: v = sample(tn, uv[g], tl) * 2 - 1; k = q.get('normalScale', 1) * 1.15; n[g] = nrm(n[g] * np.maximum(.2, v[:, 2:]) + k * (Tn[g] * v[:, :1] + Bt[g] * v[:, 1:2]))
            if q.get('emissive'): em[g] = hexs(q['emissive']) * min(1.1, .55 * q.get('emissiveStrength', 1)) * .8
            col[g] = al
        nv = np.clip((n * vd).sum(1), 0, 1); lit = shadow(p, .012) * np.clip(n @ L, 0, 1); E = np.array([1, .965, .91]) * lit[:, None] + np.array([.93, .96, 1.]) * (.2 * np.clip(n @ F, 0, 1) * ao)[:, None] + np.array([.97, .985, 1.]) * ((.40 + .2 * n[:, 2]) * ao ** 1.15)[:, None]
        r = 2 * (n * vd).sum(1, keepdims=True) * n - vd; F0 = .04 * (1 - metal)[:, None] + col * metal[:, None]; fr = F0 + (np.maximum(1 - rough[:, None], F0) - F0) * ((1 - nv) ** 5)[:, None]; env = studio(r, rough) * (.35 + .65 * ao); sh = np.minimum(2 / np.maximum(.03, rough) ** 3, 900); sp = np.clip((n * nrm(L + vd)).sum(1), 0, 1) ** sh * lit * np.minimum(3, .18 * (sh + 8) / 25)
        return col * (1 - metal)[:, None] * E * .98 + fr * (env * (1 + .55 * metal) + sp)[:, None] + em * (.5 + .4 * nv ** .7 + .1 * n[:, 2])[:, None] + col * (shn * 1.3 * (1 - nv) ** 3)[:, None] * E, fr.mean(1), m
    ids, b1, b2, zb = raster(sx, sy, 1 / w, W, H, ~tr, ck); sel = ids >= 0
    if sel.any(): outc[sel], _, _ = shade(sel, ids, b1, b2); outa[sel] = 1
    # shadow on the floor (or the wall) wherever the picture is empty
    if pl != 'ceiling':
        gy, gx = np.nonzero(~sel); rd = -d[None] + right * ((gx + .5 - W / 2) / f)[:, None] + up * ((H / 2 - gy - .5) / f)[:, None]; ax, o1, o2 = (1, 0, 2) if pl == 'wall' else (2, 0, 1); t = -eye[ax] / np.where(np.abs(rd[:, ax]) < 1e-6, 1e-6, rd[:, ax]); hit = (t > 0) & (t < dist * 3); g = eye + rd * np.clip(t, 0, dist * 3)[:, None]; key = 1 - shadow(g, .004, .13, 64); GN = 160; ex = R * 1.7; hm = np.full((GN, GN), 9.)
        ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1); rng = np.random.default_rng(0); big = rng.choice(len(P), 90000, p=ar / ar.sum()); r1 = np.sqrt(rng.random(90000))[:, None]; r2 = rng.random((90000, 1)); q = np.concatenate([V, P[big, 0] * (1 - r1) + P[big, 1] * r1 * (1 - r2) + P[big, 2] * r1 * r2]); cell = lambda v, o: ((v[:, o] - c[o]) / ex + 1) * GN / 2
        np.minimum.at(hm, (np.clip(cell(q, o2), 0, GN - 1).astype(int), np.clip(cell(q, o1), 0, GN - 1).astype(int)), -q[:, 1] if pl == 'wall' else q[:, 2]); occ = sum(wt * ndi.gaussian_filter((hm < h0).astype(float), max(.8, h0 * .375 * GN / ex)) for h0, wt in ((.06, .34), (.25, .26), (.8, .22), (2.2, .16)))
        co = ndi.map_coordinates(occ, [cell(g, o2) - .5, cell(g, o1) - .5], order=1, mode='constant'); outa[gy, gx] = np.clip(.62 * co + .17 * key, 0, .8) * hit * ss(ex, ex * .7, np.hypot(g[:, o1] - c[o1], g[:, o2] - c[o2])); outc[gy, gx] = [.03, .028, .026]
    if tr.any():
        ids, b1, b2, _ = raster(sx, sy, 1 / w, W, H, tr, None, zb); s2 = ids >= 0
        if s2.any(): cg, fr, m = shade(s2, ids, b1, b2); al = np.clip(op[m] + fr, 0, 1); a0 = outa[s2]; na = al + a0 * (1 - al); outc[s2] = (cg * al[:, None] + outc[s2] * (a0 * (1 - al))[:, None]) / np.maximum(na, 1e-6)[:, None]; outa[s2] = na
    outc = outc * 1.1; x = np.where(outc > .7, .7 + .3 * (1 - np.exp(-(outc - .7) / .3)), outc); pm = np.concatenate([x * outa[..., None], outa[..., None]], 2).reshape(size, 2, size, 2, 4).mean((1, 3)); im = np.concatenate([np.clip(enc(pm[..., :3] / np.maximum(pm[..., 3:], 1e-5)), 0, 1), pm[..., 3:]], 2); pic = Image.fromarray((im * 255 + .5).astype(np.uint8), 'RGBA')
    if bg: b = Image.new('RGBA', pic.size, bg); b.alpha_composite(pic); return b.convert('RGB')
    return pic
def main():
    a = sys.argv[1:]; opt = ('out', 'size', 'view', 'slots'); g = lambda n, d=None: a[a.index('--' + n) + 1] if '--' + n in a else d; skip = {a.index('--' + n) + 1 for n in opt if '--' + n in a}; items = {}
    for f in os.listdir(HERE):
        if f.endswith('.json') and not f.endswith('_materials.json'): items.update({i['id']: i for i in json.load(open(os.path.join(HERE, f)))})
    out = g('out', '.'); os.makedirs(out, exist_ok=True)
    for i, k in enumerate(a):
        if not k.startswith('--') and i not in skip: draw(items[k], int(g('size', 400)), g('view', 'a'), dict(q.split('=') for q in g('slots', '').split(',') if q), bg='#f4f2ee').save(os.path.join(out, f"{k}_{g('view', 'a')}.png"))
if __name__ == '__main__': main()
