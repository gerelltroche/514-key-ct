"""Catalog group `decor`: lamps, rugs, art, mirrors, plants, small things, media, instruments, outdoor, pets and kids.
All designs, prints and patterns are our own. Sizes come from decor.json: each item is modelled close to them and `fit` trues it up.
Local frame as in itemkit.py. Textures: decor_textures.py. Leaves use one atlas, cells named in LEAF."""
import os, json, math, random
import numpy as np
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
import bpy
import itemkit as IK
from itemkit import *
HERE = os.path.dirname(os.path.abspath(__file__))
SIZE = {i['id']: (i['w'], i['d'], i['h'], i['place']) for i in json.load(open(os.path.join(HERE, 'decor.json')))} if os.path.exists(os.path.join(HERE, 'decor.json')) else {}
ITEMS = {}
def item(id_):
    def d(f):
        def run(): return fit(flatten(f()), *SIZE[id_])
        run.__name__ = f.__name__; run.src = f; ITEMS[id_] = run; return f
    return d
def flatten(r): return [r] if isinstance(r, bpy.types.Object) else [] if r is None else [o for q in r for o in flatten(q)]
def fit(obs, w, d, h, place):
    """Centre on the origin the way the catalog wants and stretch by the last percent to the size in the JSON."""
    C = [np.empty(len(o.data.vertices) * 3) for o in obs]
    for c, o in zip(C, obs): o.data.vertices.foreach_get('co', c)
    A = np.concatenate([c.reshape(-1, 3) for c in C]); lo, hi = A.min(0), A.max(0); s = np.array([w, d, h]) / 12 / (hi - lo)
    if (abs(s - 1) > .04).any(): print('   fit: modelled at', np.round((hi - lo) * 12, 1), 'in, JSON says', w, d, h)
    a = (lo + hi) / 2; a[2] = lo[2] if place in ('floor', 'rug', 'top') else hi[2] if place == 'ceiling' else a[2]; a[1] = hi[1] if place == 'wall' else a[1]
    T = Matrix.Diagonal((*s, 1)) @ Matrix.Translation(Vector(-a))
    for o in obs: o.data.transform(T)
    return obs
N = lambda x, y, z=0.: noise.noise(Vector((x, y, z)))

# ================================================================ helpers
def rim(name, outline, prof, mat, sharp_deg=32):
    """Frame moulding round an outline in the x-z plane (rect, circle, arch, blob). prof: [(inset from the outline, distance off the wall), ...], back outer edge first, over the front, to the back inner edge."""
    Q = [(p[0], p[1]) for p in outline]; A = np.array(Q)
    if (A[:, 0] * np.roll(A[:, 1], -1) - np.roll(A[:, 0], -1) * A[:, 1]).sum() < 0: Q = Q[::-1]
    R = [IK._inset(Q, i) if abs(i) > 1e-9 else np.array(Q) for i, _ in prof]; P = [[(R[k][j][0], -prof[k][1], R[k][j][1]) for k in range(len(prof))] for j in range(len(Q))]
    o = surface(name, P, mat, closeu=True); me = o.data                               # grain along each side
    uv = me.uv_layers['UVMap'].data; cum = np.concatenate([[0], np.cumsum([math.dist(prof[k], prof[k + 1]) for k in range(len(prof) - 1)])]); m = len(prof); n = len(Q)
    L = np.concatenate([[0], np.cumsum([math.dist(Q[j], Q[(j + 1) % n]) for j in range(n)])])
    for p in me.polygons:
        vs = [me.loops[li].vertex_index for li in p.loop_indices]; js = [v // m for v in vs]; wrap = max(js) - min(js) > 1
        for li, v in zip(p.loop_indices, vs):
            j, k = divmod(v, m)
            if n == 4: q = me.vertices[v].co; e = min(js) if not wrap else 3; a, b = Q[e], Q[(e + 1) % 4]; t = (q.x * (b[0] - a[0]) + q.z * (b[1] - a[1])) / math.dist(a, b); uv[li].uv = (cum[k] + e * .37, t + e * 1.3)
            else: uv[li].uv = (cum[k], L[n if wrap and j == 0 else j])
    return sharp(o, sharp_deg)
def rect(w, h): return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
def sheet(name, outline, y, mat, tile=None, box=None):
    """Flat face in the x-z plane looking to -y. tile + box (x0, x1, z0, z1): map one picture across the box."""
    P = np.array(outline); o = K.mesh(name, [(x, -y, z) for x, z in outline], [tuple(range(len(outline)))], mat)
    if o.data.polygons[0].normal.y > 0: o.data.flip_normals()
    if tile:
        x0, x1, z0, z1 = box or (P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max()); uv = o.data.uv_layers['UVMap'].data
        for li in o.data.polygons[0].loop_indices: c = o.data.vertices[o.data.loops[li].vertex_index].co; uv[li].uv = ((c.x - x0) / (x1 - x0) * tile[0], (c.z - z0) / (z1 - z0) * tile[1])
    return o
PROF = {'thin': [(0, 0), (0, .085), (.006, .092), (.040, .092), (.046, .086), (.046, .035)],
        'deep': [(0, 0), (0, .125), (.007, .132), (.053, .132), (.060, .125), (.060, .02)],
        'gilt': [(0, 0), (0, .06), (.02, .105), (.05, .135), (.085, .145), (.115, .125), (.14, .092), (.165, .088), (.18, .10), (.20, .102), (.215, .085), (.225, .05)]}
def picture(name, w, h, art, frame='wood_oak', prof='thin', mat_w=0., frame_slot=None, crop=None):
    """Framed print, w x h over the frame, centred, back at y=0. mat_w: white mount width. crop: part of the picture to show (u0, u1, v0, v1)."""
    p = PROF[prof]; fw = p[-1][0]; f = rim(name + '_frame', rect(w, h), p, frame); iw, ih = w - 2 * fw + .004, h - 2 * fw + .004; ft = K.MATS[art]['tile']; out = [slot(f, frame_slot, 'Frame') if frame_slot else label(f, 'Frame')]
    aw, ah = iw - 2 * mat_w, ih - 2 * mat_w; pic = sheet(name + '_print', rect(aw, ah), p[-1][1] + .004, art, ft)
    if crop is None:                                                                 # fill the opening, never stretch
        k = (aw / ah) / (ft[0] / ft[1]); crop = (0, 1, .5 - .5 / k, .5 + .5 / k) if k > 1 else (.5 - k / 2, .5 + k / 2, 0, 1)
    for l in pic.data.uv_layers['UVMap'].data: l.uv = ((crop[0] + l.uv[0] / ft[0] * (crop[1] - crop[0])) * ft[0], (crop[2] + l.uv[1] / ft[1] * (crop[3] - crop[2])) * ft[1])
    out.append(label(pic, 'Print'))
    if mat_w:
        o = rim(name + '_mount', rect(iw, ih), [(0, p[-1][1] + .010), (mat_w - .004, p[-1][1] + .010), (mat_w + .004, p[-1][1] + .003)], 'label_white', 20); out.append(label(o, 'Mount'))
    return out
def ball(name, x, y, z, r, mat, n=20, sq=1.): m = max(6, n // 2); return lathe(name, [(r * math.sin(a), -r * sq * math.cos(a)) for a in np.linspace(0, PI, m)], mat, n, x, y, z, sharp_deg=100)
def cord(name, pts, r, mat, res=6, k=6): return pipe(name, pts, r, mat, res=res, bend=k)
def disc(name, x, y, z, r, mat, n=32, dome=.0): return lathe(name, [(r, 0), (r * .66, dome * .55), (r * .33, dome * .9), (.003, dome)], mat, n, x, y, z, sharp_deg=80)
def onsurf(obj):
    t = BVHTree.FromPolygons([v.co[:] for v in obj.data.vertices], [p.vertices[:] for p in obj.data.polygons]); return lambda o, d: t.ray_cast(Vector(o), Vector(d))[0]
def pebbles(name, x, y, z, r, n, size, mat, seed=0, w=None, d=None, h=.02):
    """Scattered irregular bits (kibble, glass, gravel) over a disc r or a w x d rectangle."""
    rnd = random.Random(seed); V, F = [], []; ico = [(0, 0, 1), (.94, 0, .33), (-.47, .82, .33), (-.47, -.82, .33), (0, 0, -1)]
    base = [(0, 0, .8), (1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, -.8)]; fc = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)]
    for _ in range(n):
        if w: px, py = rnd.uniform(-w / 2, w / 2), rnd.uniform(-d / 2, d / 2); q = 0
        else: a, q = rnd.uniform(0, TAU), math.sqrt(rnd.random()); px, py = r * q * math.cos(a), r * q * math.sin(a)
        R = Matrix.Rotation(rnd.uniform(0, 6), 3, 'X') @ Matrix.Rotation(rnd.uniform(0, 6), 3, 'Z'); s = size * rnd.uniform(.7, 1.2); b = len(V); c = Vector((x + px, y + py, z + h * (1 - q * q) * rnd.random())); V += [tuple(c + R @ Vector(v) * s) for v in base]; F += [tuple(b + i for i in f) for f in fc]
    return sharp(K.mesh(name, V, F, mat, smooth=True), 50)

# ================================================================ plants: leaf templates stamped along bending midribs
LEAF = {'fig': (0, 0), 'fig2': (1, 0), 'mon': (2, 0), 'mon2': (3, 0), 'snake': (0, 1), 'snake2': (1, 1), 'pothos': (2, 1), 'pothos2': (3, 1), 'palm': (0, 2), 'palm2': (1, 2), 'succ': (2, 2), 'succ2': (3, 2), 'olive': (0, 3), 'olive2': (1, 3), 'grass': (2, 3), 'dry': (3, 3)}
def tpl(width, rows=6, cols=(-1, -.5, 0, .5, 1), off=None):
    """Leaf template: (x in half widths, t along, u across). width(t) 0..1 = half width; off(t, u) moves a point along the midrib (heart lobes)."""
    V, F = [], []; m = len(cols)
    for i in range(rows + 1):
        t = i / rows; w = width(t)
        for u in cols: V.append((u * w, t + (off(t, u) if off else 0), u, t))
    for i in range(rows):
        for j in range(m - 1): F.append((i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j))
    return np.array(V), F
def interp(pts): a = np.array(pts); return lambda t: float(np.interp(t, a[:, 0], a[:, 1]))
def smooth(pts): s = np.array(spline(pts, 6)); return lambda t: float(max(.025, np.interp(t, s[:, 0], s[:, 1])))
T_FIG = tpl(smooth([(0, .03), (.10, .30), (.28, .62), (.5, .82), (.72, 1.0), (.88, .82), (.97, .38), (1, .02)]), 8)
T_POT = tpl(smooth([(0, .30), (.10, .82), (.24, 1.0), (.45, .88), (.7, .52), (.9, .16), (1, .0)]), 6, off=lambda t, u: -.17 * abs(u) ** 1.5 * (1 - t) ** 3)
T_SNAKE = tpl(smooth([(0, .55), (.2, .78), (.5, 1.0), (.75, .92), (.92, .5), (1, .0)]), 9)
T_BLADE = tpl(smooth([(0, .35), (.25, 1.0), (.6, .8), (1, 0)]), 4, (-1, 0, 1))
T_OLIVE = tpl(smooth([(0, .1), (.3, .85), (.55, 1.0), (.85, .6), (1, 0)]), 3, (-1, 0, 1))
T_SUCC = tpl(smooth([(0, .45), (.35, .8), (.68, 1.0), (.88, .7), (1, 0)]), 5)
def t_split(lobes=5, seed=0):
    """Split leaf: heart-shaped, slashed between the side veins, with a few holes by the midrib."""
    out = smooth([(0, .45), (.08, .86), (.25, 1.0), (.5, .92), (.75, .60), (.92, .24), (1, 0)]); r = random.Random(seed); V, F = [], []
    def add(p): V.append(p); return len(V) - 1
    for s in (-1, 1):
        core = [(.0, -.0), *[(k / 10, k / 10) for k in range(1, 11)]]; mid = [add((0, t, 0, t)) for t in np.linspace(0, 1, 11)]; inn = [add((s * .34 * out(t), t - .05 * (1 - t) ** 3, s * .34, t)) for t in np.linspace(0, 1, 11)]
        for i in range(10): F.append((mid[i], inn[i], inn[i + 1], mid[i + 1]) if s > 0 else (mid[i], mid[i + 1], inn[i + 1], inn[i]))
        edges = np.linspace(-.02, .97, lobes + 1)
        for k in range(lobes):
            a, b = edges[k], edges[k + 1]; gap = (b - a) * (.10 if k else .0); ws = 4
            rows = []
            for q in range(ws + 1):
                f = .34 + .66 * q / ws; sweep_ = .16 * (f - .34) ** 1.2; g = gap + (b - a) * .30 * (q / ws) ** 1.6 * (1 if k < lobes - 1 else .3); lo, hi = max(0, a + g), b - g * (1.0 if k < lobes - 1 else 0); row = []
                for t in np.linspace(lo, max(lo + .004, hi), 3):
                    wd = out(min(1, max(0, t))); heart = -.17 * f ** 1.5 * max(0, 1 - t * 1.4) ** 3; round_ = 1 - .10 * (abs((t - (lo + hi) / 2) / max(.01, hi - lo)) * 2) ** 2 * (q / ws) ** 3; row.append(add((s * f * wd * round_, min(1.04, t + sweep_ + heart), s * f, min(1, max(0, t)))))
                rows.append(row)
            for q in range(ws):
                for j in range(2): c = (rows[q][j], rows[q + 1][j], rows[q + 1][j + 1], rows[q][j + 1]); F.append(c if s > 0 else c[::-1])
    return np.array(V), F
class Foliage:
    """Collects thousands of leaves into one mesh wearing the leaf atlas."""
    def __init__(s, seed=0): s.V, s.F, s.U, s.n = [], [], [], 0; s.r = random.Random(seed)
    def add(s, T, kind, L, W, base, az, el, droop=.6, cup=.15, wave=.0, twist=0., roll=0., hook=1.3):
        """L long, W half width; az, el = heading of the midrib at the base; droop = how far it turns down by the tip; cup > 0 folds up."""
        P, F = T; k = 14; ts = np.linspace(0, 1.06, k); e = el - droop * ts ** hook; dx = np.stack([np.cos(e) * math.cos(az), np.cos(e) * math.sin(az), np.sin(e)], 1); S = np.concatenate([[[0, 0, 0]], np.cumsum((dx[1:] + dx[:-1]) / 2 * (ts[1] * L), 0)]) + np.array(base)
        t = np.clip(P[:, 1], -.25, 1.06); tc = np.clip(t, 0, 1.06); c = np.stack([np.interp(tc, ts, S[:, i]) for i in range(3)], 1); d = np.stack([np.interp(tc, ts, dx[:, i]) for i in range(3)], 1); d /= np.linalg.norm(d, axis=1, keepdims=True); c = c + d * ((t - tc) * L)[:, None]
        sd = np.array([-math.sin(az), math.cos(az), 0]); up = np.cross(d, sd); up *= np.where(up[:, 2:3].sum() < 0, -1, 1); a = roll + twist * tc; ca, sa = np.cos(a)[:, None], np.sin(a)[:, None]; side = sd * ca + up * sa; nor = up * ca - sd * sa
        x = P[:, 0] * W; z = cup * W * P[:, 0] ** 2 + wave * W * np.sin(P[:, 1] * 17 + s.r.uniform(0, 6)) * np.abs(P[:, 0]) ** 2; V = c + side * x[:, None] + nor * z[:, None]; cx, cy = LEAF[kind]
        s.V.append(V); s.U.append(np.stack([(cx + .5 + P[:, 2] * .485) / 4, (cy + .015 + .97 * np.clip(P[:, 3], 0, 1)) / 4], 1)); s.F += [tuple(i + s.n for i in f) for f in F]; s.n += len(V); return c[-1]
    def mesh(s, name, mat='leaf_dc'):
        V, U = np.concatenate(s.V), np.concatenate(s.U); o = K.mesh(name, V.tolist(), s.F, mat, uv=False, smooth=True); uv = o.data.uv_layers.new(name='UVMap').data
        for l in o.data.loops: uv[l.index].uv = U[l.vertex_index]
        return label(sharp(o, 100), 'Leaves')
def pot(name, r, h, mat, kind='taper', soil=.9, feet=0):
    """Planter with a rolled rim and a real inside down to the soil. Returns [pot, soil]."""
    P = {'taper': [(.01, 0), (r * .70, 0), (r * .74, .02), (r * .97, h * .93), (r, h * .96), (r, h), (r * .965, h + .006), (r * .92, h), (r * .90, h * .8)],
         'round': [(.01, 0), (r * .55, 0), (r * .62, .02), (r * .93, h * .3), (r, h * .55), (r * .93, h * .85), (r * .86, h * .97), (r * .84, h), (r * .80, h), (r * .80, h * .8)],
         'cyl': [(.01, 0), (r * .95, 0), (r * .985, .02), (r, .06), (r, h - .02), (r * .985, h), (r * .93, h), (r * .92, h * .8)],
         'belly': [(.01, 0), (r * .60, 0), (r * .66, .03), (r * .92, h * .22), (r, h * .42), (r * .90, h * .68), (r * .72, h * .88), (r * .74, h * .97), (r * .78, h), (r * .73, h + .004), (r * .68, h * .96), (r * .70, h * .8)]}[kind]
    k = {'taper': .93, 'round': .81, 'cyl': .925, 'belly': .70}[kind]; return [lathe(name, P, mat, 44, z=feet, sharp_deg=55, smooth_k=4 if kind in ('round', 'belly') else 0), label(disc(name + '_soil', 0, 0, feet + h * soil, r * k, 'mulch', 28, .03), 'Soil')]
def bough(P, r0, r1, mat='bark_oak', res=7): return pipe('stem', P, r0, mat, res=res, r1=r1)

@item('plant-fig-tree')
def fig_tree():
    f = Foliage(4); r = f.r; out = pot('pot', .56, 1.0, 'glaze_white', 'taper'); slot(out[0], 'pot', 'Pot'); wood = []
    trunk = spline([(.02, 0, .9), (.06, .02, 1.7), (-.03, .05, 2.6), (.04, .02, 3.5), (.02, -.04, 4.35), (.0, -.02, 5.0)], 6); wood.append(bough(trunk, .050, .018))
    B = [(trunk, 1.95, 5.0, 23)]
    for z, a, L, n in ((2.5, .5, 1.75, 15), (2.9, 2.6, 1.7, 15), (3.3, 4.6, 1.5, 13)):
        b = min(trunk, key=lambda p: abs(p[2] - z)); q = spline([b, (b[0] + .17 * math.cos(a), b[1] + .17 * math.sin(a), b[2] + .35), (b[0] + .33 * math.cos(a), b[1] + .33 * math.sin(a), b[2] + L * .6), (b[0] + .42 * math.cos(a + .1), b[1] + .42 * math.sin(a + .1), b[2] + L)], 6); wood.append(bough(q, .026, .012)); B.append((q, b[2] + .35, q[-1][2], n))
    for q, z0, z1, n in B:
        Z = [p[2] for p in q]
        for k in range(n):
            t = k / (n - 1); z = z0 + (z1 - z0) * t; p = [float(np.interp(z, Z, [c[i] for c in q])) for i in range(3)]; az = k * 2.4 + r.uniform(-.3, .3) + z0 * 3; el = .15 + 1.0 * t ** 2 + r.uniform(-.15, .2); L = r.uniform(.72, 1.02) * (1 - .32 * t ** 3); st = .10; tip = (p[0] + st * math.cos(az) * math.cos(el), p[1] + st * math.sin(az) * math.cos(el), p[2] + st * math.sin(el))
            wood.append(pipe('petiole', [p, tip], .009, 'stem_green', res=5)); f.add(T_FIG, 'fig2' if t > .82 or r.random() < .12 else 'fig', L, L * .33, tip, az, el, r.uniform(.5, 1.1) * (1 - .4 * t), .22, .10, r.uniform(-.3, .3), r.uniform(-.25, .25))
    pet = [o for o in wood if o.data.materials[0].name == 'stem_green']; w = join([o for o in wood if o not in pet], 'trunk'); g = join(pet, 'petioles'); return out + [label(g, 'Stems'), label(w, 'Trunk'), f.mesh('leaves')]
@item('plant-snake')
def snake_plant():
    f = Foliage(7); r = f.r; p = pot('pot', .46, .72, 'glaze_oat', 'cyl', feet=.0); slot(p[0], 'pot', 'Pot')
    for k in range(17):
        q = math.sqrt(k / 17) * .27; a = k * 2.4; L = r.uniform(1.5, 2.35) * (1 - .42 * (q / .27) ** 3 * r.random()); lean = 1.55 - q * r.uniform(.5, 1.15); f.add(T_SNAKE, 'snake' if k % 4 else 'snake2', L, r.uniform(.085, .118), (q * math.cos(a), q * math.sin(a), .62), a + r.uniform(-.6, .6), lean, r.uniform(-.06, .16), .85, .05, r.uniform(-.9, .9), r.uniform(-1.2, 1.2))
    return p + [f.mesh('leaves')]
@item('plant-split-leaf')
def split_leaf():
    f = Foliage(3); r = f.r; p = pot('pot', .52, .86, 'glaze_clay', 'round'); slot(p[0], 'pot', 'Pot'); st = []; T1, T2, T3 = t_split(5, 1), t_split(6, 2), T_POT
    L = [(0.1, 1.95, .55, 1.02), (1.35, 1.75, .85, .95), (2.5, 1.9, .62, 1.05), (3.6, 1.5, 1.0, .92), (4.7, 1.75, .80, 1.0), (5.6, 1.45, 1.0, .88), (.75, 1.05, 1.08, .80), (2.0, .95, 1.05, .74), (3.1, .9, .98, .70), (4.2, 1.0, 1.12, .78), (5.2, .85, .95, .66), (1.0, 2.15, .18, .78), (3.9, 2.2, .22, .72)]
    for k, (az, h, o, s) in enumerate(L):
        c, q = math.cos(az), math.sin(az); b = (.08 * c, .08 * q, .78); e = (o * c, o * q, .78 + h); st.append(pipe('stalk', spline([b, (o * .25 * c, o * .25 * q, .78 + h * .5), (o * .68 * c, o * .68 * q, .78 + h * .90), e], 5), .020, 'stem_green', res=6, r1=.011)); small = s < .72
        f.add(T3 if small else (T1, T2)[k % 2], 'mon2' if k in (11, 12) or small else 'mon', s, s * (.44 if not small else .36), e, az + r.uniform(-.35, .35), r.uniform(-1.0, -.55) if h > 1.1 and k < 11 else r.uniform(-.4, -.1) if k < 11 else r.uniform(-.35, -.05), r.uniform(.25, .6), .10, .05, r.uniform(-.2, .2), r.uniform(-.3, .3))
    return p + [label(join(st, 'stalks'), 'Stems'), f.mesh('leaves')]
@item('plant-palm')
def palm():
    f = Foliage(9); r = f.r; p = pot('pot', .60, 1.02, 'rush_natural', 'belly'); slot(p[0], 'pot', 'Pot'); st = []; turn_uv(p[0])
    for k in range(12):
        az = k * 2.4; t = k / 11; H = 4.9 - 2.4 * t ** 1.3; R = .75 + 1.0 * t ** .7; c, q = math.cos(az), math.sin(az); b = .07 + .07 * t; P = spline([(b * c, b * q, .9), (.22 * R * c, .22 * R * q, .9 + H * .45), (.60 * R * c, .60 * R * q, .9 + H * .88), (R * c, R * q, .9 + H * (1.0 - .02 * k)), (R * 1.42 * c, R * 1.42 * q, .9 + H * (.93 - .16 * t))], 9); st.append(pipe('rachis', P, .026, 'stem_green', res=6, r1=.007)); n = len(P); m = 19
        for j in range(m):
            u = .40 + .60 * j / (m - 1); i = min(n - 2, int(u * (n - 1))); g = u * (n - 1) - i; a, bb = np.array(P[i]), np.array(P[i + 1]); pt = a + (bb - a) * g; d = bb - a; d /= np.linalg.norm(d); L = 1.12 * math.sin(PI * (.16 + .80 * (j / (m - 1)))) ** .7 * (1 - .15 * t)
            for sd in (-1, 1):
                fw = .85 - .45 * j / m; aa = az + sd * (1.12 - .62 * j / m) + r.uniform(-.06, .06); el = math.asin(max(-1, min(1, d[2]))) * .55 + r.uniform(.05, .25); f.add(T_BLADE, 'palm2' if r.random() < .18 else 'palm', L * r.uniform(.92, 1.05), .044, tuple(pt), aa, el, r.uniform(.9, 1.5), .5, 0, 0, sd * .3)
        f.add(T_BLADE, 'palm', .55, .035, P[-1], az, -.2, .7, .5)
    return p + [label(join(st, 'stalks'), 'Stems'), f.mesh('leaves')]
def vine(f, P, r, s0=.20, gap=.105, st=None):
    """Heart leaves alternating along a stem P."""
    Q = np.array(P); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); n = int(L[-1] / gap); st.append(pipe('vine', P, .0085, 'stem_green', res=5, r1=.004))
    for k in range(1, n + 1):
        t = k / n; p = [float(np.interp(t * L[-1], L, Q[:, i])) for i in range(3)]; i = min(len(Q) - 2, int(np.searchsorted(L, t * L[-1]) - 1)); d = Q[i + 1] - Q[i]; az = math.atan2(d[1], d[0]) if abs(d[2]) < np.linalg.norm(d) * .9 else math.atan2(p[1], p[0]); az += (1 if k % 2 else -1) * r.uniform(.5, 1.25); S = s0 * (1.12 - .5 * t) * r.uniform(.85, 1.15); e = (p[0] + .05 * math.cos(az), p[1] + .05 * math.sin(az), p[2] + .03)
        st.append(pipe('petiole', [tuple(p), e], .0045, 'stem_green', res=4)); f.add(T_POT, 'pothos2' if r.random() < .45 else 'pothos', S, S * .44, e, az, r.uniform(-.5, .1), r.uniform(.5, 1.0), .20, .04, 0, r.uniform(-.4, .4))
@item('plant-trailing-hanging')
def trailing_hanging():
    f = Foliage(5); r = f.r; z = -2.35; h = .55; R = .44; p = pot('pot', R, h, 'glaze_white', 'round'); [moved(o, z=z) for o in p]; slot(p[0], 'pot', 'Pot'); st, c = [], []
    for k in range(3): a = k * TAU / 3 + .3; c.append(cord('cord', [(0, 0, -.12), (R * .55 * math.cos(a), R * .55 * math.sin(a), -1.0), (R * .99 * math.cos(a), R * .99 * math.sin(a), z + h * .62), (R * .72 * math.cos(a), R * .72 * math.sin(a), z + .06), (0, 0, z - .03)], .011, 'rope_cotton', 6))
    c += [ball('knot', 0, 0, z - .05, .045, 'rope_cotton', 12), lathe('tassel', [(.01, -.42), (.05, -.40), (.035, -.1), (.02, 0)], 'rope_cotton', 12, z=z - .05), pipe('hook', [(.0, 0, -.12), (.045, 0, -.09), (.045, 0, -.045), (0, 0, -.02), (0, 0, -.004)], .009, 'brass', res=6, bend=4)]; hook = c.pop(); cup = K.cyl('cup', 0, 0, -.02, 0, .06, 'brass', n=20, bevel=.004)
    for k in range(13):
        a = k * 2.4 + .4; ln = r.uniform(.5, 2.15) if k < 9 else r.uniform(.2, .5); o = R * 1.06; top = z + h + .05; P = [(R * .35 * math.cos(a), R * .35 * math.sin(a), top - .06), (R * .75 * math.cos(a), R * .75 * math.sin(a), top + .06), (o * 1.10 * math.cos(a), o * 1.10 * math.sin(a), top - .10)]
        for j in range(1, 6): w = .05 * j; P.append((o * 1.12 * math.cos(a + r.uniform(-.1, .1) * j * .5), o * 1.12 * math.sin(a + r.uniform(-.1, .1) * j * .5), top - .10 - ln * j / 5))
        vine(f, spline(P, 5), r, .25, .125, st)
    for k in range(16): a = k * 2.4; q = R * .7 * math.sqrt(k / 16); f.add(T_POT, 'pothos' if k % 3 else 'pothos2', r.uniform(.24, .32), .125, (q * math.cos(a), q * math.sin(a), z + h + r.uniform(.03, .16)), a, r.uniform(.0, .7), .9, .2, .04)
    return p + [label(join(c, 'hanger'), 'Hanger'), label(join([hook, cup], 'hook'), 'Hook'), label(join(st, 'vines'), 'Stems'), f.mesh('leaves')]
@item('plant-trailing-shelf')
def trailing_shelf():
    f = Foliage(15); r = f.r; R, h = .27, .44; p = pot('pot', R, h, 'glaze_sage', 'taper'); slot(p[0], 'pot', 'Pot'); st = []
    for k in range(9):
        a = k * 2.4 + .2; o = R * 1.05; ln = r.uniform(.15, .42); P = [(.08 * math.cos(a), .08 * math.sin(a), h - .02), (R * .7 * math.cos(a), R * .7 * math.sin(a), h + .13), (o * 1.12 * math.cos(a), o * 1.12 * math.sin(a), h + .03), (o * 1.22 * math.cos(a + .1), o * 1.22 * math.sin(a + .1), h - ln * .7), (o * 1.40 * math.cos(a + .2), o * 1.40 * math.sin(a + .2), max(.05, h - ln * 1.1))]; vine(f, spline(P, 5), r, .19, .095, st)
    for k in range(12): a = k * 2.4; q = R * .6 * math.sqrt(k / 12); f.add(T_POT, 'pothos' if k % 3 else 'pothos2', r.uniform(.18, .24), .092, (q * math.cos(a), q * math.sin(a), h + r.uniform(.04, .22)), a, r.uniform(.1, .8), .9, .2, .04)
    return p + [label(join(st, 'vines'), 'Stems'), f.mesh('leaves')]
@item('plant-succulents')
def succulents():
    f = Foliage(6); r = f.r; out = []; ps = []
    tray = slab('tray', rrect(1.0, .40, .06), 0, .035, 'wood_walnut', r=.01); lip = rim('lip', rrect(1.0, .40, .06, 4), [(0, 0), (0, .052), (.008, .058), (.018, .052), (.018, .02)], 'wood_walnut'); moved(lip, rx=-PI / 2); out.append(label(join([tray, lip], 'tray'), 'Tray'))
    for i, (x, R, h) in enumerate(((-.31, .145, .20), (0, .135, .25), (.31, .145, .19))):
        q = pot('pot', R, h, 'glaze_white', ('round', 'cyl', 'taper')[i]); [moved(o, x, 0, .035) for o in q]; ps.append(q[0]); out.append(q[1]); z = .035 + h * .92
        if i == 0:
            for k in range(26): t = k / 26; f.add(T_SUCC, 'succ', .07 + .115 * t, .026 + .024 * t, (x + .01 * math.cos(k * 2.4), .01 * math.sin(k * 2.4), z + .045 - .035 * t), k * 2.4, 1.35 - 1.15 * t, -.35, .75)
        elif i == 1:
            for k in range(22): t = k / 22; f.add(T_BLADE, 'snake2', .23 - .05 * t, .020, (x + .045 * t * math.cos(k * 2.4), .045 * t * math.sin(k * 2.4), z), k * 2.4, 1.5 - .95 * t, -.25, .7)
        else:
            for k in range(30): t = (k % 10) / 10; c = (k // 10) * 2.1; cx, cy = x + .055 * math.cos(c), .055 * math.sin(c); f.add(T_SUCC, 'succ2', .05 + .055 * t, .020 + .012 * t, (cx, cy, z + .045 - .025 * t), k * 2.4, 1.3 - 1.0 * t, -.3, .8)
    return out + [slot(join(ps, 'pots'), 'pot', 'Pots'), f.mesh('leaves')]
def branches(f, st, r, n, z, H, spread, leaf_l=.19, kind=('olive', 'olive2'), pairs=15, wood='stem_wood', x=0, y=0, tw=2):
    """Cut branches standing in a vase, with side twigs."""
    def dress(P, k0, m):
        Q = np.array(P); L = np.linspace(0, 1, len(Q))
        for k in range(m):
            t = k0 + (1 - k0) * k / (m - 1); p = [float(np.interp(t, L, Q[:, i])) for i in range(3)]; i = min(len(Q) - 2, int(t * (len(Q) - 1))); d = Q[i + 1] - Q[i]; az = math.atan2(d[1], d[0]); el = math.atan2(d[2], math.hypot(d[0], d[1]))
            for sd in (-1, 1): f.add(T_OLIVE, kind[r.random() < .35], leaf_l * r.uniform(.75, 1.15), leaf_l * .15, p, az + sd * r.uniform(.6, 1.3) + r.uniform(-.3, .3), el * .5 + r.uniform(-.2, .3), .35, .3, 0, 0, r.uniform(-.6, .6))
    for k in range(n):
        a = k * 2.4 + r.uniform(-.3, .3); o = spread * r.uniform(.45, 1); h = H * r.uniform(.78, 1.0); P = spline([(x - .03 * math.cos(a), y - .03 * math.sin(a), z), (x + .10 * o * math.cos(a), y + .10 * o * math.sin(a), z + h * .4), (x + .45 * o * math.cos(a + .2), y + .45 * o * math.sin(a + .2), z + h * .75), (x + o * math.cos(a + .3), y + o * math.sin(a + .3), z + h)], 6); st.append(pipe('branch', P, .013, wood, res=5, r1=.004)); dress(P, .38, pairs)
        for j in range(tw):
            i = int(len(P) * (.42 + .2 * j)); b = P[i]; aa = a + (1 if j % 2 else -1) * r.uniform(.6, 1.1); q = o * .55; T = spline([b, (b[0] + q * .5 * math.cos(aa), b[1] + q * .5 * math.sin(aa), b[2] + h * .15), (b[0] + q * math.cos(aa), b[1] + q * math.sin(aa), b[2] + h * .26)], 4); st.append(pipe('twig', T, .007, wood, res=4, r1=.003)); dress(T, .2, pairs // 2)
@item('vase-branches')
def vase_branches():
    f = Foliage(8); r = f.r; st = []; v = vase('vase', [(.01, 0), (.20, 0), (.24, .03), (.33, .25), (.345, .48), (.26, .74), (.13, .90), (.11, 1.0), (.135, 1.05), (.115, 1.055), (.09, .98), (.09, .85), (.003, .84)], 'glaze_white', 44); branches(f, st, r, 6, .75, 2.1, .72); return [slot(v, 'glaze', 'Vase'), label(join(st, 'stems'), 'Branches'), f.mesh('leaves')]

# ================================================================ lamps
def plug_base(name, r, mat, h=.06): return lathe(name, [(.003, 0), (r * .96, 0), (r, .012), (r, h * .55), (r * .97, h * .8), (r * .5, h), (.003, h)], mat, 48, sharp_deg=60)
@item('lamp-floor-arc')
def lamp_arc():
    base = lathe('base', [(.003, 0), (.60, 0), (.625, .02), (.625, .20), (.60, .225), (.003, .225)], 'marble_white', 56, x=1.15, sharp_deg=40); met = 'brass'
    P = spline([(1.15, 0, .2), (1.15, 0, 2.2), (1.12, 0, 4.2), (.86, 0, 5.75), (.20, 0, 6.42), (-.62, 0, 6.35), (-1.12, 0, 5.78)], 9); o = [pipe('arc', P, .034, met, res=12), K.cyl('collar', 1.15, 0, .22, .36, .06, met, n=20, bevel=.01), lathe('neck', [(.003, 5.80), (.035, 5.80), (.05, 5.72), (.06, 5.58), (.05, 5.40), (.003, 5.40)][::-1], met, 20, x=-1.16)]
    dome = lathe('shade', [(.655, 4.98), (.665, 4.985), (.655, 5.10), (.60, 5.28), (.46, 5.46), (.26, 5.575), (.06, 5.61), (.05, 5.60), (.25, 5.555), (.44, 5.44), (.585, 5.265), (.64, 5.10), (.645, 4.985), (.655, 4.98)], met, 56, x=-1.16, sharp_deg=60, smooth_k=3)
    return [slot(base, 'stone', 'Base'), slot(join(o + [dome], 'metal'), 'metal', 'Metal'), label(ball('bulb', -1.16, 0, 5.22, .16, 'bulb_opal', 24), 'Bulb')]
@item('lamp-floor-tripod')
def lamp_tripod():
    o = []; h = 4.35
    for k in range(3):
        a = k * TAU / 3 + PI / 2; c, s = math.cos(a), math.sin(a); o.append(bar('leg', (.88 * c, .88 * s, 0), (.10 * c, .10 * s, h), .085, .085, 'wood_ash', .02, .062, .062, roll=0))
    br = []
    for k in range(3): a, b = k * TAU / 3 + PI / 2, (k + 1) * TAU / 3 + PI / 2; r = .60; br.append(pipe('brace', [(r * math.cos(a), r * math.sin(a), 1.55), (r * math.cos(b), r * math.sin(b), 1.55)], .014, 'black_metal', res=8))
    hub = lathe('hub', [(.003, h - .16), (.15, h - .16), (.165, h - .14), (.165, h - .02), (.15, h), (.03, h + .02), (.022, h + .3), (.003, h + .3)], 'black_metal', 28); sh = shade('shade', .82, .72, 3.98, 5.0, 'lamp_shade_linen', 48, spider='black_metal')
    return [slot(join(o, 'legs'), 'wood', 'Legs'), label(join(br + [hub, sh[1], pipe('st', [(0, 0, h + .2), (0, 0, 4.93)], .018, 'black_metal', res=8)], 'metal'), 'Fittings'), slot(sh[0], 'shade', 'Shade'), label(ball('bulb', 0, 0, 4.72, .12, 'bulb_opal', 18), 'Bulb')]
@item('lamp-floor-reading')
def lamp_reading():
    m = 'black_metal'; o = [plug_base('base', .42, m, .07), pipe('pole', [(.0, .30, .05), (0, .30, 4.35)], .021, m, res=12)]; o += [pipe('arm', [(0, .34, 4.18), (0, -.42, 4.50)], .016, m, res=10), moved(K.cyl('knob', 0, 0, -.045, .045, .045, m, n=20, bevel=.008), 0, .30, 4.2, ry=PI / 2)]
    cone = lathe('head', [(.255, 0), (.262, .004), (.215, .18), (.135, .30), (.085, .335), (.085, .42), (.07, .44), (.003, .44), (.003, .43), (.07, .33), (.12, .295), (.203, .18), (.248, .004), (.255, 0)], m, 44, sharp_deg=60, smooth_k=3); moved(cone, 0, -.52, 4.18, rx=-.22); b = moved(ball('bulb', 0, 0, .235, .10, 'bulb_opal', 16), 0, -.52, 4.18, rx=-.22); return [slot(join(o + [cone], 'metal'), 'metal', 'Metal'), label(b, 'Bulb')]
@item('lamp-floor-orbs')
def lamp_orbs():
    m = 'chrome'; o = [plug_base('base', .54, m, .10)]; z = .10; gl = []
    for k, r in enumerate((.50, .46, .41, .35, .29)): o.append(lathe('cup', [(.003, z), (.055, z), (.055, z + .10), (r * .52, z + .155), (r * .55, z + .17), (r * .5, z + .175), (.003, z + .15)], m, 32)); gl.append(ball('orb', 0, 0, z + .14 + r * .93, r, 'bulb_opal', 40)); z += .14 + r * 1.90
    o.append(lathe('cap', [(.075, z - .025), (.08, z), (.05, z + .04), (.02, z + .055), (.003, z + .058)], m, 24)); return [slot(join(o, 'metal'), 'metal', 'Metal'), label(join(gl, 'orbs'), 'Glass globes')]
def table_lamp(prof, mat, z1, sh, ribs=(0, 0), n=56, harp='brass', shade_mat='lamp_shade_linen', pleat=0, trim=None):
    """Body of revolution up to z1 plus a shade (r0, r1, z0, z1)."""
    b = lathe('body', prof, mat, n, smooth_k=5, rib=ribs[0], ribn=ribs[1], sharp_deg=70); r0, r1, a, c = sh; s = shade('shade', r0, r1, a, c, shade_mat, 48, trim=trim, pleat=pleat, spider=harp); m = [lathe('socket', [(.003, z1 - .02), (.05, z1 - .02), (.05, z1 + .06), (.03, z1 + .10), (.022, c - .05), (.003, c - .05)], harp, 16), s[1], K.cyl('finial', 0, 0, c - .06, c + .06, .018, harp, n=10), ball('fin', 0, 0, c + .075, .03, harp, 12)]; return b, s[0], join(m, 'harp'), ball('bulb', 0, 0, (a + c) / 2 - .02, .11, 'bulb_opal', 16)
@item('lamp-table-ribbed')
def lamp_ribbed():
    b, s, m, u = table_lamp([(.01, 0), (.30, 0), (.33, .03), (.41, .25), (.44, .52), (.38, .82), (.22, 1.02), (.11, 1.10), (.10, 1.16), (.05, 1.18)], 'glaze_sea', 1.18, (.62, .50, 1.18, 1.94), ribs=(.030, 22), n=132, harp='nickel'); warp(b, lambda v: (v.x, v.y, v.z) if v.z > .05 else tuple(q * (.315 + .3 * v.z) / max(1e-6, math.hypot(v.x, v.y)) if math.hypot(v.x, v.y) > .05 else q for q in (v.x, v.y)) + (v.z,)); return [slot(b, 'glaze', 'Base'), slot(s, 'shade', 'Shade'), label(m, 'Fittings'), label(u, 'Bulb')]
@item('lamp-table-turned')
def lamp_turned():
    b, s, m, u = table_lamp([(.01, 0), (.25, 0), (.27, .03), (.25, .07), (.14, .13), (.12, .22), (.20, .38), (.215, .50), (.14, .68), (.08, .82), (.095, .88), (.06, .92), (.05, .93)], 'wood_walnut', .93, (.50, .30, .92, 1.60), n=40); grain(b, 2); return [slot(b, 'wood', 'Base'), slot(s, 'shade', 'Shade'), label(m, 'Fittings'), label(u, 'Bulb')]
@item('lamp-table-pleated')
def lamp_pleated():
    b, s, m, u = table_lamp([(.01, .10), (.18, .10), (.26, .14), (.40, .34), (.40, .56), (.24, .76), (.15, .84), (.21, .94), (.22, 1.02), (.12, 1.14), (.08, 1.22), (.05, 1.23)], 'glaze_emerald', 1.23, (.68, .40, 1.22, 2.04), shade_mat='lamp_shade_color', pleat=44, trim=None); f = lathe('foot', [(.003, 0), (.27, 0), (.28, .02), (.26, .05), (.19, .085), (.19, .11), (.003, .11)], 'brass', 40); return [slot(b, 'glaze', 'Base'), slot(s, 'shade', 'Shade'), label(join([m, f], 'brass'), 'Fittings'), label(u, 'Bulb')]
@item('lamp-table-capsule')
def lamp_capsule():
    r = .30; b = lathe('body', [(.003, 0), (.33, 0), (.36, .02), (.36, .13), (.33, .17), (.305, .19), (.305, .30), (.003, .30)], 'enamel_tangerine', 48, sharp_deg=45); g = lathe('glass', [(r, .27), (r, .70), (r * .985, .78), (r * .90, .90), (r * .70, 1.0), (r * .4, 1.065), (.003, 1.085)], 'bulb_opal', 48, sharp_deg=80, smooth_k=4); band = lathe('band', [(.301, .29), (.318, .295), (.318, .335), (.301, .34)], 'chrome', 48); sw = lathe('dial', [(.003, 0), (.045, 0), (.045, .03), (.035, .04), (.003, .04)], 'chrome', 20); moved(sw, 0, -.355, .085, rx=PI / 2)
    return [slot(b, 'enamel', 'Base'), label(g, 'Glass'), label(join([band, sw], 'trim'), 'Trim')]
@item('lamp-desk')
def lamp_desk():
    m = 'enamel_sage'; o = [plug_base('base', .30, m, .075)]; met = []; A, B, C = Vector((0, .42, .10)), Vector((0, .82, .92)), Vector((0, -.22, 1.38)); moved(o[0], y=.42)
    for s in (-1, 1): met += [pipe('a', [A + Vector((s * .032, 0, 0)), B + Vector((s * .032, 0, 0))], .010, 'brass', res=8), pipe('b', [B + Vector((s * .02, 0, 0)), C + Vector((s * .02, 0, 0))], .009, 'brass', res=8)]
    for p in (A + Vector((0, 0, .03)), B, C): met.append(moved(K.cyl('pin', 0, 0, -.055, .055, .036, 'brass', n=20, bevel=.006), *p, ry=PI / 2))
    met.append(K.cyl('post', 0, .42, .05, .13, .035, 'brass', n=16)); h = lathe('head', [(.23, 0), (.237, .004), (.225, .09), (.16, .20), (.075, .245), (.065, .33), (.045, .345), (.003, .345), (.003, .33), (.06, .24), (.15, .19), (.215, .09), (.224, .004), (.23, 0)], m, 44, sharp_deg=60, smooth_k=3); moved(h, 0, -.24, 1.06, rx=-.12); b = moved(ball('bulb', 0, 0, .165, .085, 'bulb_opal', 16), 0, -.24, 1.06, rx=-.12); return [slot(join(o + [h], 'enamel'), 'enamel', 'Shade and base'), label(join(met, 'brass'), 'Arms'), label(b, 'Bulb')]
def drop(m, z, r=.0085): return [lathe('canopy', [(.003, 0), (.22, 0), (.22, -.03), (.20, -.055), (.04, -.075), (.003, -.075)][::-1], m, 32), pipe('cord', [(0, 0, -.07), (0, 0, z)], r, m, res=6)]
@item('pendant-paper')
def pendant_paper():
    R, H, z = 1.08, 1.30, -2.55; n, m = 64, 81; P = []
    for i in range(n):
        a = TAU * i / n; row = []
        for j in range(m): t = j / (m - 1); v = -.94 + 1.88 * t; r = R * (1 - abs(v) ** 2.5) ** .5; r *= 1 - .016 * (1 - abs(math.sin(PI * t * 20))) ** 1.6; row.append((r * math.cos(a), r * math.sin(a), z + v * H / 2 * (1 + .012 * math.sin(a * 3))))
        P.append(row)
    s = sharp(surface('lantern', P, 'lamp_shade_paper', closeu=True), 80); top = z + .94 * H / 2; rr = P[0][-1][0]; o = drop('black_metal', z + .1) + [pipe('ring', [(rr * math.cos(a), rr * math.sin(a), q) for a in np.linspace(0, TAU, 28, endpoint=False)], .010, 'black_metal', res=5, cyclic=True) for q in (top, 2 * z - top)] + [pipe('x', [(-rr, 0, top), (0, 0, top + .06), (rr, 0, top)], .008, 'black_metal', res=5, bend=3)]
    return [label(s, 'Paper shade'), label(join(o, 'fit'), 'Cord and ring'), label(ball('bulb', 0, 0, z, .15, 'bulb_opal', 16), 'Bulb')]
@item('pendant-woven')
def pendant_woven():
    z = -3.15; prof = lambda t: (.93 * (1 - .84 * t ** 2.6) ** .62 + .02 * math.sin(t * 9), 1.0 * t); n = 38; o = []; w = .011
    for k in range(n):
        a = TAU * k / n
        for sg in (-1, 1): o.append(pipe('w', [(prof(t)[0] * math.cos(a + sg * t * 1.15), prof(t)[0] * math.sin(a + sg * t * 1.15), z + prof(t)[1] + sg * .004) for t in np.linspace(0, 1, 10)], w, 'rush_natural', res=4))
    for t in (.0, .03, .34, .37, .68, .71, .97, 1.0): r, zz = prof(t); o.append(pipe('h', [(r * math.cos(a), r * math.sin(a), z + zz) for a in np.linspace(0, TAU, 44, endpoint=False)], w * 1.5, 'rush_natural', res=5, cyclic=True))
    r = prof(1)[0]; met = drop('black_metal', z + .7) + [lathe('cap', [(.003, z + .97), (r + .01, z + .97), (r + .01, z + 1.03), (.06, z + 1.08), (.003, z + 1.08)], 'black_metal', 32)]; return [slot(join(o, 'weave'), 'weave', 'Shade'), label(join(met, 'metal'), 'Cord'), label(ball('bulb', 0, 0, z + .55, .17, 'bulb_opal', 20), 'Bulb')]
@item('chandelier-burst')
def chandelier():
    m = 'brass'; z = -1.65; o = [lathe('canopy', [(.003, 0), (.24, 0), (.24, -.03), (.21, -.06), (.05, -.085), (.003, -.085)][::-1], m, 32), pipe('stem', [(0, 0, -.08), (0, 0, z)], .022, m, res=10), ball('hub', 0, 0, z, .17, m, 28)]; g = []; n = 14
    for k in range(n):
        y = 1 - 2 * (k + .5) / n; a = k * 2.39996; r = math.sqrt(1 - y * y); d = Vector((r * math.cos(a), r * math.sin(a), y * .86)); L = (1.10, .86, 1.0)[k % 3]; e = Vector((0, 0, z)) + d * L; o.append(pipe('arm', [Vector((0, 0, z)) + d * .1, e], .012, m, res=8)); q = d.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
        cup = lathe('cup', [(.003, -.06), (.03, -.06), (.055, -.01), (.058, .02), (.003, .02)], m, 14); cup.data.transform(Matrix.Translation(e) @ q); o.append(cup); b = ball('globe', 0, 0, .10, .115, 'bulb_opal', 16); b.data.transform(Matrix.Translation(e) @ q); g.append(b)
    return [slot(join(o, 'metal'), 'metal', 'Metal'), label(join(g, 'globes'), 'Glass globes')]

# ================================================================ rugs
def rug(w, d, mat, th=.032, tile=None, edge=None, fringe=0, lift=.006, seed=1):
    """Flat rug. tile None = map the picture once across it, else repeat in feet and make it a colour slot. edge: material of a bound edge. fringe: tassel length on the two short ends (inside d)."""
    ft = K.MATS[mat]['tile']; dd = d - 2 * fringe; nx, ny = 14, 18; xs = [-w / 2, -w / 2] + list(np.linspace(-w / 2 + .03, w / 2 - .03, nx)) + [w / 2, w / 2]; ys = [-dd / 2, -dd / 2] + list(np.linspace(-dd / 2 + .03, dd / 2 - .03, ny)) + [dd / 2, dd / 2]; P, UV = [], []
    for i, x in enumerate(xs):
        P.append([]); UV.append([])
        for j, y in enumerate(ys):
            low = i in (0, len(xs) - 1) or j in (0, len(ys) - 1); rimv = i in (1, len(xs) - 2) or j in (1, len(ys) - 2); z = 0 if low else th * .62 if rimv else th + lift * (.5 + .5 * N(x * .8, y * .8, seed)); P[-1].append((x, y, z)); UV[-1].append(((x / w + .5) * ft[0], (y / dd + .5) * ft[1]) if tile is None else (x + w / 2, y + dd / 2))
    o = [slot(sharp(surface('rug', P, mat, uv=UV), 80), 'rug', 'Rug')] if tile else [label(sharp(surface('rug', P, mat, uv=UV), 80), 'Rug')]
    if edge: o.append(label(pipe('bind', [(x, y, th * .55) for x, y in rrect(w - .03, dd - .03, .04, 2)], .017, edge, res=6, cyclic=True), 'Edge'))
    if fringe:
        r = random.Random(3); V, F = [], []; n = int(w / .085)
        for s in (-1, 1):
            for i in range(n):
                x = (i + .5) / n * w - w / 2; dx = r.uniform(-.022, .022); L = fringe * r.uniform(.86, 1) if i else fringe; b = len(V); y0 = s * (dd / 2 - .02); y1 = s * (dd / 2 + L); ym = (y0 + y1) / 2; z = r.uniform(.003, .009)
                V += [(x - .012, y0, .012), (x + .012, y0, .012), (x + dx * .4 - .02, ym, .003), (x + dx * .4, ym, .016 + z), (x + dx * .4 + .02, ym, .003), (x + dx - .015, y1, .002), (x + dx, y1, .009), (x + dx + .015, y1, .002)]; q = [(b, b + 3, b + 2), (b, b + 1, b + 3), (b + 1, b + 4, b + 3), (b + 2, b + 3, b + 6, b + 5), (b + 3, b + 4, b + 7, b + 6)]; F += q if s < 0 else [t[::-1] for t in q]
        f = K.mesh('fringe', V, F, 'fabric_cream', smooth=True)
        if sum(p.normal.z for p in f.data.polygons) < 0: f.data.flip_normals()
        o.append(label(f, 'Fringe'))
    return o
item('rug-wool')(lambda: rug(8, 10, 'rug_wool_oat', .040, 1, edge='fabric_beige'))
item('rug-jute')(lambda: rug(8, 10, 'rug_jute', .036, 1))
item('rug-bloom')(lambda: rug(8, 10, 'rug_bloom', .036))
item('rug-arches')(lambda: rug(8, 10, 'rug_arches', .036))
item('rug-stripe')(lambda: rug(8, 10, 'rug_stripe', .020, fringe=.22))
item('rug-orbit')(lambda: rug(8, 10, 'rug_orbit', .045))
item('rug-runner')(lambda: rug(2.5, 8, 'rug_runner', .028, fringe=.20))
@item('rug-round')
def rug_round():
    R = 3.0; n, m = 108, 16; P, UV = [], []
    for i in range(n):
        a = TAU * i / n; rr = R - .035 + .012 * math.sin(a * 54); prof = [(rr, 0), (rr + .012, .022), (rr - .02, .044)] + [((R - .06) * (1 - j / m), .045 + .006 * N(math.cos(a) * (1 - j / m) * 2, math.sin(a) * (1 - j / m) * 2)) for j in range(m + 1)]; P.append([(max(.004, r) * math.cos(a), max(.004, r) * math.sin(a), z) for r, z in prof]); UV.append([(3 + r * math.cos(a) * .985, 3 + r * math.sin(a) * .985) for r, z in prof])
    return slot(sharp(surface('rug', P, 'rug_braid_sand', closeu=True, uv=UV, fix=False), 80), 'rug', 'Rug')
@item('rug-shag')
def rug_shag():
    w, d = 7.86, 9.86; r = random.Random(2); nx, ny = 46, 58; P, UV = [], []
    for i in range(nx + 1):
        P.append([]); UV.append([])
        for j in range(ny + 1): x, y = (i / nx - .5) * w, (j / ny - .5) * d; e = min(i, j, nx - i, ny - j); z = 0 if e == 0 else .075 + .020 * N(x * 3.2, y * 3.2) + .016 * N(x * 7, y * 7, 4); P[-1].append((x + (.03 * N(y * 5, 0, 2) if e < 2 else 0), y + (.03 * N(x * 5, 0, 6) if e < 2 else 0), z)); UV[-1].append((x + 4, y + 5))
    base = sharp(surface('pile', P, 'rug_shag_cream', uv=UV), 100); V, F, U = [], [], []; peri = 2 * (w + d)
    for k in range(2500):
        if k < 1200:
            q = k / 1200 * peri; s, t = (0, q) if q < w else (1, q - w) if q < w + d else (2, q - w - d) if q < 2 * w + d else (3, q - 2 * w - d); x, y, a = [(t - w / 2, -d / 2, -PI / 2), (w / 2, t - d / 2, 0), (w / 2 - t, d / 2, PI / 2), (-w / 2, d / 2 - t, PI)][s]; a += r.uniform(-.7, .7); x -= .10 * math.cos(a); y -= .10 * math.sin(a); z, L, up = r.uniform(.008, .035), r.uniform(.12, .18), .55
        else: x, y, a, z, L, up = r.uniform(-w / 2 + .1, w / 2 - .1), r.uniform(-d / 2 + .1, d / 2 - .1), r.uniform(0, TAU), .066, r.uniform(.09, .16), .75
        c, s = math.cos(a), math.sin(a); wd = r.uniform(.010, .017); b = len(V); u0 = r.uniform(0, 3)
        for t, z2, ww in ((0, z, 1), (.5, z + L * .30 * up + .012, .9), (1, max(.006, z + L * (.10 * up - .10)), .35)): px, py = x + c * L * t, y + s * L * t; V += [(px - s * wd * ww, py + c * wd * ww, z2), (px + s * wd * ww, py - c * wd * ww, z2)]; U += [(u0, t * .12 + u0), (u0 + .03, t * .12 + u0)]
        F += [(b, b + 1, b + 3, b + 2), (b + 2, b + 3, b + 5, b + 4)]
    t = K.mesh('tufts', V, F, 'rug_shag_cream', uv=False, smooth=True); uv = t.data.uv_layers.new(name='UVMap').data
    for l in t.data.loops: uv[l.index].uv = U[l.vertex_index]
    for p in t.data.polygons:
        if p.normal.z < 0: p.flip()
    return slot(join([base, sharp(t, 100)], 'rug'), 'rug', 'Rug')

# ================================================================ art, mirrors, shelf, clock
item('art-stones')(lambda: picture('art', 30 / 12, 40 / 12, 'art_shapes', 'wood_oak', frame_slot='frame'))
item('art-bold')(lambda: picture('art', 48 / 12, 36 / 12, 'art_color', 'wood_oak', 'deep', frame_slot='frame'))
item('art-space')(lambda: picture('art', 24 / 12, 36 / 12, 'art_space', 'black_metal', frame_slot='frame'))
item('art-dog-line')(lambda: picture('art', 18 / 12, 24 / 12, 'art_line', 'wood_oak', frame_slot='frame'))
item('art-hills')(lambda: picture('art', 42 / 12, 30 / 12, 'art_hills', 'black_metal', mat_w=.22, frame_slot='frame'))
item('art-shore')(lambda: picture('art', 48 / 12, 33 / 12, 'art_shore', 'label_white', frame_slot='frame'))
item('art-bouquet')(lambda: picture('art', 30 / 12, 38 / 12, 'art_bouquet', 'gilt', 'gilt', frame_slot='frame'))
@item('art-botanical-pair')
def art_pair():
    a, b = picture('a', 1.5, 2.0, 'art_leaf1', mat_w=.16, frame_slot='frame'), picture('b', 1.5, 2.0, 'art_leaf2', mat_w=.16, frame_slot='frame'); moved(a, x=-.875); moved(b, x=.875); return [slot(join([a[0], b[0]], 'frames'), 'frame', 'Frames'), a[1], b[1], label(join([a[2], b[2]], 'mounts'), 'Mounts')]
@item('art-gallery')
def gallery():
    L = [(-1.93, -.02, 1.85, 2.45, 'art_shapes', .0), (-.18, .88, 1.35, 1.75, 'art_line', .0), (-.18, -.86, 1.35, 1.35, 'art_color', .14), (1.72, .92, 2.15, 1.55, 'art_hills', .16), (1.13, -.80, .98, 1.32, 'art_ink', .0), (2.28, -.80, 1.02, 1.32, 'art_leaf2', .0)]; fr, mo, pr = [], [], []
    for x, z, w, h, a, m in L: p = picture(a, w, h, a, mat_w=m, frame_slot='frame'); moved(p, x=x, z=z); fr.append(p[0]); pr.append(p[1]); mo += p[2:]
    return [slot(join(fr, 'frames'), 'frame', 'Frames'), *pr, label(join(mo, 'mounts'), 'Mounts')]
def glass(name, outline, y): return label(sheet(name, outline, y, 'mirror'), 'Mirror')
@item('mirror-round')
def mirror_round():
    o = ellipse(32 / 12, 32 / 12, 72); return [slot(rim('frame', o, [(0, 0), (0, .10), (.008, .112), (.055, .112), (.065, .10), (.065, .05)], 'wood_oak'), 'frame', 'Frame'), glass('glass', IK._inset(o, .064), .055)]
@item('mirror-arch')
def mirror_arch():
    w, h = 30 / 12, 70 / 12; r = w / 2; o = [(-w / 2, -h / 2), (w / 2, -h / 2)] + [(r * math.cos(a), h / 2 - r + r * math.sin(a)) for a in np.linspace(0, PI, 40)]; return [slot(rim('frame', o, [(0, 0), (0, .10), (.006, .108), (.032, .108), (.038, .10), (.038, .05)], 'black_metal'), 'frame', 'Frame'), glass('glass', IK._inset(o, .037), .055)]
@item('mirror-wavy')
def mirror_wavy():
    o = [(.93 * (1 + .085 * math.cos(9 * a)) * math.cos(a), 1.32 * (1 + .062 * math.cos(9 * a)) * math.sin(a)) for a in np.linspace(0, TAU, 144, endpoint=False)]; prof = [(0, 0), (-.004, .03)] + [(.07 - .074 * math.cos(b), .05 + .07 * math.sin(b)) for b in np.linspace(.1, PI - .1, 9)] + [(.144, .03)]; return [slot(rim('frame', o, prof, 'enamel_tangerine', 60), 'frame', 'Frame'), glass('glass', [(.89 * x, .92 * z) for x, z in o], .04)]
@item('shelf-wall')
def wall_shelf():
    s = wbox('board', -1.5, 1.5, -.72, 0, .32, .42, 'wood_oak', .014, 3); lip = wbox('lip', -1.5, 1.5, -.721, -.68, .40, .47, 'wood_oak', .010); b = []
    for x in (-1.05, 1.05): b += [pipe('b', [(x, -.03, .30), (x, -.60, .30)], .018, 'brass', res=8), pipe('b', spline([(x, -.02, .02), (x, -.14, .16), (x, -.42, .29)], 6), .014, 'brass', res=8), wbox('p', x - .05, x + .05, -.018, 0, -.10, .32, 'brass', .005)]
    return [slot(join([s, lip], 'board'), 'wood', 'Shelf'), slot(join(b, 'brackets'), 'metal', 'Brackets')]
@item('clock-wall')
def clock():
    R = 7 / 12; fr = moved(lathe('case', [(R * .5, 0), (R, 0), (R, .10), (R - .012, .13), (R - .03, .135), (R - .042, .12), (R - .045, .09)], 'wood_walnut', 72, sharp_deg=40), rx=PI / 2); fa = moved(disc('face', 0, 0, .092, R - .044, 'enamel_cream', 64), rx=PI / 2); t = []
    for k in range(12): a = k * TAU / 12; t.append(moved(K.cyl('dot', 0, 0, 0, .006, .017 if k % 3 else .030, 'brass', n=16), .455 * math.sin(a), -.091, .455 * math.cos(a), rx=PI / 2))
    for L, w, a in ((.25, .030, -1.02), (.37, .020, .95)):
        q = loft('h', [[(x * w / 2, y, z) for x, y in ((-f, 0), (f, 0), (f, -.006), (-f, -.006))] for z, f in ((-.06, .5), (0, .8), (L * .75, 1.0), (L, .12))], 'plastic_black'); moved(q, ry=a); moved(q, y=-.100 - (.008 if L > .3 else 0)); t.append(q)
    c = moved(K.cyl('c', 0, 0, .09, .124, .026, 'brass', n=20), rx=PI / 2); hands = [q for q in t if q.data.materials[0].name == 'plastic_black']
    return [slot(fr, 'case', 'Case'), slot(fa, 'face', 'Face'), label(join(hands, 'hands'), 'Hands'), label(join([q for q in t if q not in hands] + [c], 'marks'), 'Hour dots')]

# ================================================================ small things
@item('vase-trio')
def vase_trio():
    a = vase('a', [(.01, 0), (.17, 0), (.20, .03), (.255, .28), (.21, .56), (.085, .74), (.075, .92), (.115, 1.0), (.10, 1.004), (.06, .92), (.06, .8), (.003, .78)], 'glaze_sea', 44, -.27, .05); b = vase('b', [(.01, 0), (.13, 0), (.19, .06), (.225, .19), (.17, .34), (.09, .39), (.105, .43), (.09, .434), (.07, .38), (.07, .3), (.003, .29)], 'glaze_oat', 44, .27, -.10); c = lathe('c', [(.003, 0), (.115, 0), (.13, .015), (.13, .60), (.122, .615), (.112, .61), (.11, .4), (.003, .39)], 'glaze_clay', 72, .05, .19, rib=.035, ribn=18, sharp_deg=60); return [slot(a, 'one', 'Tall vase'), slot(b, 'two', 'Round vase'), slot(c, 'three', 'Ribbed vase')]
@item('book-stack')
def book_stack():
    r = random.Random(4); o, pg = [], []; z = 0
    for k, (w, d, t, m) in enumerate(((1.0, .78, .115, 'bk_ink'), (.92, .72, .085, 'bk_rust'), (.80, .62, .10, 'bk_cream'))):
        a = (.03, -.10, .16)[k]; b = [slab('c', rrect(w, d, .012, 2), z, z + .014, m, r=.004), slab('c', rrect(w, d, .012, 2), z + t - .014, z + t, m, r=.004), loft('sp', [[(x, -d / 2 + .003 - .022 * math.sin(q) if s else -d / 2 + .010, z + t / 2 - t / 2 * math.cos(q)) for s in (1, 0) for q in (np.linspace(.0, PI, 7) if s else np.linspace(PI, 0, 3))] for x in (-w / 2, w / 2)], m)]; p = wbox('p', -w / 2 + .02, w / 2 - .02, -d / 2 + .006, d / 2 - .025, z + .013, z + t - .013, 'label_white', 0); moved(b + [p], rz=a); o.append((m, join(b, 'cover'))); pg.append(p); z += t + .002
    bl = lathe('bowl', [(.003, 0), (.10, 0), (.11, .01), (.20, .06), (.235, .115), (.225, .118), (.19, .075), (.10, .025), (.003, .02)], 'brass', 40, x=.05, y=.02, z=z); return [slot(o[0][1], 'one', 'Bottom book'), label(o[1][1], 'Book'), slot(o[2][1], 'top', 'Top book'), label(join(pg, 'pages'), 'Pages'), label(bl, 'Dish')]
def candle(x, y, z, r, h, mat='wax_ivory'): return [lathe('candle', [(.003, 0), (r, 0), (r, h - .015), (r * .93, h), (r * .6, h - .014), (.003, h - .02)], mat, 28, x, y, z, sharp_deg=60), K.cyl('wick', x, y, z + h - .02, z + h + .035, .005, 'plastic_black', n=6)]
@item('tray-coffee-table')
def tray():
    R = .70; t = lathe('tray', [(.003, 0), (R - .02, 0), (R, .015), (R, .105), (R - .012, .115), (R - .028, .105), (R - .032, .035), (.003, .030)], 'wood_walnut', 72, sharp_deg=45)
    for l, lp in zip(t.data.uv_layers['UVMap'].data, t.data.loops):
        c = t.data.vertices[lp.vertex_index].co
        if math.hypot(c.x, c.y) < R - .031 and c.z < .04: l.uv = (c.x, c.y)
    v = vase('v', [(.01, 0), (.10, 0), (.14, .04), (.165, .15), (.11, .29), (.055, .36), (.07, .40), (.055, .40), (.04, .33), (.003, .32)], 'glaze_white', 32, -.20, .30, .03); f = Foliage(3); st = []; branches(f, st, f.r, 3, .30, .62, .26, .10, ('grass', 'dry'), 9, x=-.20, y=.30, tw=1); c = candle(.27, .14, .034, .10, .26); g = lathe('gl', [(.125, 0), (.13, .01), (.13, .30), (.122, .30), (.122, .012), (.125, 0)], 'glass_vase', 36, .27, .14, .034, sharp_deg=60); bd = []
    for k in range(17): q = k / 17 * TAU; bd.append(ball('b', .02 + .235 * math.cos(q) * (1 + .1 * math.sin(3 * q)), -.33 + .16 * math.sin(q), .066, .033, 'wood_ash', 10))
    return [slot(t, 'wood', 'Tray'), slot(v, 'glaze', 'Vase'), label(join([c[0]], 'candle'), 'Candle'), label(join(bd, 'beads'), 'Wood beads'), label(join(st, 'st'), 'Stems'), f.mesh('sprigs'), label(g, 'Glass')]
@item('candle-holders')
def candles():
    o, w = [], []
    for x, y, h in ((-.33, .03, .82), (0, -.08, .58), (.33, .05, .40)):
        o.append(lathe('h', [(.003, 0), (.15, 0), (.158, .012), (.145, .035), (.05, .055), (.024, .085), (.022, h * .45), (.042, h * .5), (.022, h * .55), (.02, h - .09), (.055, h - .055), (.058, h - .045), (.035, h - .04), (.042, h), (.030, h), (.003, h - .01)], 'brass', 36, x, y, sharp_deg=60)); L = .62 - .06 * (x > 0); w.append(lathe('c', [(.003, h - .02), (.036, h - .02), (.032, h + L * .8), (.024, h + L - .02), (.010, h + L), (.003, h + L)], 'wax_ivory', 20, x, y, sharp_deg=60))
    return [slot(join(o, 'holders'), 'metal', 'Holders'), slot(join(w, 'candles'), 'wax', 'Candles')]
def cushion_up(w, h, mat, x, y, face, lean, thick=1., kind=0, welt=None, fringe=None, roll=0):
    p = pillow('pillow', w, h, mat, thick, kind, welt, fringe); L = p if isinstance(p, list) else [p]; leaning(L, 0, 0, 0, 0, lean, roll); z = min(v.co.z for v in L[0].data.vertices); moved(L, z=-z + .0, rz=face); moved(L, x, y); return L
@item('pillow-pair')
def pillow_pair():
    a = cushion_up(1.67, 1.67, 'fabric_cream', -.36, .20, .06, .34, 1.02, 0, 'fabric_cream', roll=.03); b = cushion_up(1.75, 1.10, 'cloth_terracotta', .22, -.36, -.10, .42, 1.0, 1, 'cloth_terracotta'); return [slot(join(a, 'a'), 'back', 'Square pillow'), slot(join(b, 'b'), 'front', 'Long pillow')]
@item('pillow-mix')
def pillow_mix():
    a = cushion_up(1.75, 1.75, 'cloth_plum', -.42, .27, .10, .30, 1.0, 0, 'cloth_mustard'); b = cushion_up(1.6, 1.6, 'cloth_indigo', .52, .20, -.14, .36, 1.0, 1); c = cushion_up(1.42, .92, 'cloth_mustard', .02, -.46, .04, .46, 1.05, 0, None, 'cloth_mustard'); return [slot(a[0], 'one', 'Back pillow'), slot(b[0], 'two', 'Second pillow'), slot(join(c + a[1:], 'c'), 'three', 'Long pillow and piping')]
def folded(w, d, h, mat, layers=4, fringe=.0):
    """Folded blanket: stacked soft folds that share a rounded front edge."""
    o = []; t = h / layers
    for k in range(layers):
        ww, dd = w - .02 * k * (1 + .3 * N(k, 1)), d - .03 * k; P = []; 
        for i in range(17):
            x = (i / 16 - .5) * ww; ring = []; e = .72 + .28 * min(1, min(i, 16 - i) / 1.5)
            for q in np.linspace(0, TAU, 26, endpoint=False): cx, sx = math.cos(q), math.sin(q); y = dd / 2 * math.copysign(abs(cx) ** .22, cx); z = t * .54 * math.copysign(abs(sx) ** .62, sx) * e; ring.append((x + .012 * N(y * 3, k), y + .012 * N(x * 3, k * 2), z + .010 * N(x * 2.3 + k, y * 2.3)))
            P.append(ring)
        o.append(moved(surface('fold', P, mat, closev=True, cap0=True, cap1=True), .012 * math.sin(k * 2), .012 * math.cos(k * 3), t * (k + .5) + .01))
    return sharp(join(o, 'folded'), 80)
@item('throw-folded')
def throw_folded(): return slot(folded(1.65, 1.2, .40, 'knit_cream', 4), 'knit', 'Throw')
def basket(R, r0, h, mat='rush_natural', band=None, handles=True, lid=False):
    b = lathe('basket', [(.003, .0), (r0 - .02, 0), (r0, .02), (r0 + (R - r0) * .6, h * .4), (R, h * .75), (R - .01, h), (R - .035, h + .012), (R - .055, h), (R - .045, h * .75), (r0 - .02, .06), (.003, .05)], mat, 64, sharp_deg=60); o = [b, pipe('rim', [((R - .03) * math.cos(a), (R - .03) * math.sin(a), h) for a in np.linspace(0, TAU, 56, endpoint=False)], .035, mat, res=8, cyclic=True)]
    if handles:
        for s in (-1, 1): o.append(pipe('handle', spline([(s * (R - .02), -.24, h - .06), (s * (R + .03), -.18, h + .10), (s * (R + .03), 0, h + .20), (s * (R + .03), .18, h + .10), (s * (R - .02), .24, h - .06)], 6), .026, mat, res=8))
    return join(o, 'basket')
@item('basket-throw')
def basket_throw():
    b = basket(.70, .56, 1.15); f = pillow('p', 1.3, 1.3, 'cloth_white', 1, 0); leaning(f, -.10, .20, 1.10, .3, .25, .1); n, m = 26, 34; P = []
    for i in range(n):                                                                # throw hanging over the front rim
        u = (i / (n - 1) - .5) * .95; P.append([])
        for j in range(m): t = j / (m - 1); s = 1.35 * t; x = u * (1 - .25 * math.exp(-((s - .45) / .3) ** 2)) + .05; y0 = -.05 - s if s < .62 else -.67 - .13 * math.sin(min(1, (s - .62) / .16) * PI / 2); z = 1.13 + .13 * math.sin(min(1, s / .62) * PI) ** .8 if s < .62 else 1.18 - (s - .62) * 1.02; k = .045 * math.sin(u * 21 + .6 * math.sin(s * 3)) * (.35 + .65 * min(1, max(0, s - .5) * 2)); curve_ = -.16 * (u * 1.5) ** 2; P[-1].append((x, y0 - curve_ - k if s > .5 else y0 - k * .3 - curve_ * min(1, s * 2), z + (k * .7 if s < .62 else 0)))
    t = surface('throw', P, 'knit_rust')
    if sum(p.normal.y * p.area for p in t.data.polygons) > 0: t.data.flip_normals()
    t = sharp(twosided(t, .016), 80); return [slot(b, 'weave', 'Basket'), slot(t, 'knit', 'Throw'), label(f, 'Pillow')]

# ================================================================ media
def tv(w, h, stand=True, wall=False):
    d = .15; o = [wbox('back', -w / 2, w / 2, -.045, 0, -h / 2, h / 2, 'plastic_black', .010, 2), wbox('hump', -w * .36, w * .36, -.002, d - .045, -h * .42, h * .12, 'plastic_black', .03, 2)]; s = sheet('screen', rect(w - .035, h - .055), .0475, 'screen_off', (3.33, 3.33 / ((w - .035) / (h - .055))))
    moved(s, z=.010)
    if wall: moved(o + [s], y=-.110); o.append(wbox('plate', -.7, .7, -.02, 0, -.5, .3, 'black_metal', .004)); return [label(join(o, 'body'), 'TV'), slot(s, 'screen', 'Screen')]
    z = .235; moved(o + [s], z=z + h / 2); o += [wbox('neck', -.42, .42, .02, .075, .03, .55, 'plastic_black', .012), slab('foot', rrect(w * .36, .76, .05), 0, .035, 'plastic_black', r=.01)]; return [label(join(o, 'body'), 'TV'), slot(s, 'screen', 'Screen')]
TVS = {'55': (48.2, 27.8), '65': (56.7, 32.5), '77': (67.6, 38.8)}
for _k, (_w, _h) in TVS.items():
    def _mk(w, h, wall):
        def f(): return tv(w / 12, h / 12, wall=wall)
        return f
    item('tv-' + _k)(_mk(_w, _h, False)); item(f'tv-{_k}-wall')(_mk(_w, _h, True))
def driver(x, z, r, y, metal='black_metal'):
    """Speaker cone facing -y."""
    s = lathe('ring', [(r, 0), (r * 1.08, .004), (r * 1.08, .014), (r * .98, .018)][::-1], metal, 36); s2 = lathe('surround', [(r * .98, .016), (r * .90, .030), (r * .80, .014)][::-1], 'rubber', 36, sharp_deg=80); c = lathe('cone', [(r * .80, .014), (r * .30, -.035), (r * .28, -.030), (r * .18, -.008), (.003, .0)][::-1], 'plastic_black', 36, sharp_deg=50); o = [s, s2, c]; [moved(q, x, y, z, rx=PI / 2) for q in o]
    for q in o: recalc_front(q)
    return o
def recalc_front(q):
    if sum(p.normal.y * p.area for p in q.data.polygons) > 0: q.data.flip_normals()
@item('speaker-shelf')
def speaker_shelf():
    w, d, h = 7.5 / 12, 10 / 12, 13 / 12; b = wbox('box', -w / 2, w / 2, -d / 2 + .02, d / 2, .02, h, 'wood_walnut', .018, 3, along=2); f = wbox('baffle', -w / 2 + .02, w / 2 - .02, -d / 2 + .006, -d / 2 + .03, .04, h - .02, 'plastic_black', .008); o = driver(0, .36, .235, -d / 2 + .004) + [q for q in driver(0, .80, .075, -d / 2 + .004, 'brass')]; ft = [K.cyl('f', x, y, 0, .03, .035, 'rubber', n=14) for x in (-.22, .22) for y in (-.28, .28)]; return [slot(b, 'wood', 'Cabinet'), label(join([f] + ft + o, 'front'), 'Drivers')]
@item('speaker-tower')
def speaker_tower():
    w, d, h = 8 / 12, 11.4 / 12, 38.5 / 12; b = wbox('box', -w / 2, w / 2, -d / 2 + .03, d / 2, .10, h + .10, 'wood_walnut', .02, 3, along=2); g = softbox('grille', w - .05, .05, h - .10, 'grille_black', r=.018, n=(4, 2, 8), wob=0, z=.15); moved(g, y=-d / 2 + .026); p = slab('plinth', rrect(w + .14, d + .06, .04), .03, .075, 'plastic_black', r=.012); ft = [K.cyl('f', x, y, 0, .035, .03, 'black_metal', n=12) for x in (-.30, .30) for y in (-.40, .40)] + [wbox('neck', -w / 2 + .05, w / 2 - .05, -d / 2 + .08, d / 2 - .05, .07, .11, 'plastic_black', .005)]; return [slot(b, 'wood', 'Cabinet'), slot(g, 'grille', 'Grille'), label(join([p] + ft, 'base'), 'Base')]
@item('turntable')
def turntable():
    w, d = 16.5 / 12, 14 / 12; b = slab('plinth', rrect(w, d - .04, .03, 4), .07, .24, 'wood_walnut', r=.012); ft = [K.cyl('f', x, y, 0, .075, .075, 'plastic_black', n=20, bevel=.01) for x in (-.55, .55) for y in (-.42, .42)]; px, py = -.12, 0; pl = K.cyl('platter', px, py, .245, .30, .49, 'steel_brushed', n=64, bevel=.006); rec = lathe('record', [(.485, .302), (.485, .309), (.478, .311), (.17, .309), (.165, .309)], 'appliance_black', 64, x=px, y=py, sharp_deg=30); lb = lathe('label', [(.166, .309), (.165, .3105), (.003, .3105)], 'enamel_tangerine', 40, x=px, y=py); sp = K.cyl('sp', px, py, .31, .345, .010, 'chrome', n=10)
    ax, ay = .52, .36; arm = [K.cyl('ab', ax, ay, .24, .28, .095, 'plastic_black', n=32, bevel=.006), K.cyl('ap', ax, ay, .28, .37, .035, 'steel_brushed', n=20, bevel=.004), pipe('arm', spline([(ax, ay + .16, .375), (ax, ay, .375), (ax, ay - .45, .37), (ax - .06, ay - .60, .355), (ax - .15, ay - .70, .338)], 5), .012, 'steel_brushed', res=8), moved(K.cyl('cw', 0, 0, -.05, .05, .042, 'steel_brushed', n=22, bevel=.006), ax, ay + .16, .375, rx=PI / 2), bar('shell', (ax - .13, ay - .67, .342), (ax - .19, ay - .755, .332), .05, .018, 'plastic_black', .003), K.cyl('knob', .55, -.44, .24, .275, .045, 'steel_brushed', n=24, bevel=.004)]
    lid = [(-w / 2 + .02, d / 2 - .035), (w / 2 - .02, d / 2 - .035)]; L = moved(join([wbox('lid', -w / 2 + .015, w / 2 - .015, 0, d - .06, .0, .012, 'glass_vase', .004)] + [wbox('l', *q, 'glass_vase', .003) for q in ((-w / 2 + .015, w / 2 - .015, d - .072, d - .06, -.12, .0), (-w / 2 + .015, -w / 2 + .027, 0, d - .06, -.12, 0), (w / 2 - .027, w / 2 - .015, 0, d - .06, -.12, 0))], 'lid'), 0, 0, 0); moved(L, z=.14, rx=0); 
    moved(L, 0, d / 2 - .05, .235, rx=1.18); return [slot(b, 'wood', 'Plinth'), label(join(ft + [rec], 'dark'), 'Record'), label(join([pl, sp] + arm, 'metal'), 'Tonearm'), slot(lb, 'label', 'Record label'), label(L, 'Dust cover')]
@item('game-console')
def console():
    b = [sharp(softbox('c', .46, .78, .86, 'enamel_teal', r=.13, puff=(.01, .01, .01), n=(7, 10, 10), wob=0, z=.05), 80)]; st = slab('stand', rrect(.36, .60, .10), 0, .06, 'plastic_black', r=.01); led = moved(lathe('led', [(.016, -.004), (.016, .004), (.003, .006)], 'bulb_opal', 14), .0, -.402, .20, rx=PI / 2); vents = [wbox('v', -.13, .13, y - .008, y + .008, .912, .922, 'plastic_black', .003) for y in np.linspace(-.20, .20, 9)]; nk = wbox('slot', -.010, .010, -.412, -.38, .38, .74, 'plastic_black', .003)
    P = closed_spline([(-.27, .10), (-.12, .13), (.12, .13), (.27, .10), (.33, -.06), (.31, -.22), (.23, -.22), (.12, -.10), (-.12, -.10), (-.23, -.22), (-.31, -.22), (-.33, -.06)], 5); pad = slab('pad', P, .0, .125, 'enamel_teal', r=.028, seg=3); pp = [K.cyl('s', x, y, .12, .165, .040, 'plastic_black', n=18, bevel=.008) for x, y in ((-.10, -.03), (.10, -.03))] + [K.cyl('b', .20 + .035 * math.cos(a), .05 + .035 * math.sin(a), .12, .135, .014, 'plastic_black', n=12) for a in (0, PI / 2, PI, 1.5 * PI)] + [wbox('d', -.24, -.16, .038, .062, .12, .136, 'plastic_black', .004), wbox('d', -.212, -.188, .01, .09, .12, .135, 'plastic_black', .004)]; ctl = [pad] + pp; moved(ctl, .55, -.10, 0, rz=.25)
    return [slot(join([b[0], pad], 'shell'), 'shell', 'Console and pad'), label(join([st, nk] + vents + pp, 'black'), 'Trim'), label(led, 'Light')]
def plate(name, outline, crown, y, mat, rings=7, flip=1, uvk=1.0):
    """Arched or flat front/back plate of an instrument: outline in x-z, face at y looking to -y (flip=-1: looking back)."""
    Q = np.array(outline); c = Q.mean(0); m = len(Q); V, F = [], []
    for k in range(rings):
        f = 1 - k / rings; h = crown * (1 - f ** 2.6) ** .9 - .006 * math.exp(-((f - .93) / .03) ** 2) * (crown > .03)
        for q in Q: V.append((c[0] + (q[0] - c[0]) * f, y - flip * h, c[1] + (q[1] - c[1]) * f))
    V.append((c[0], y - flip * crown, c[1]))
    for k in range(rings - 1):
        for j in range(m): F.append((k * m + j, k * m + (j + 1) % m, (k + 1) * m + (j + 1) % m, (k + 1) * m + j))
    F += [((rings - 1) * m + j, (rings - 1) * m + (j + 1) % m, len(V) - 1) for j in range(m)]; o = K.mesh(name, V, F, mat, smooth=True)
    if sum(p.normal.y * p.area for p in o.data.polygons) * flip > 0: o.data.flip_normals()
    for l, lp in zip(o.data.uv_layers['UVMap'].data, o.data.loops): p = o.data.vertices[lp.vertex_index].co; l.uv = (p.x * uvk + .3, p.z * uvk)
    return sharp(o, 60)
def ribs(name, outline, y0, y1, mat): Q = list(outline); o = surface(name, [[(q[0], y0, q[1]), (q[0], (y0 + y1) / 2, q[1]), (q[0], y1, q[1])] for q in Q], mat, closeu=True, fix=True); return sharp(turn_uv(o), 60)
def lean_back(L, a, x=0, y=0, z=0): return moved(L, x, y, z, rx=-a)
@item('guitar-classical')
def guitar():
    H = [(0, 0), (.33, .015), (.56, .14), (.607, .38), (.54, .64), (.405, .84), (.395, .96), (.455, 1.15), (.455, 1.34), (.34, 1.51), (.13, 1.575), (0, 1.58)]; O = closed_spline(H + [(-x, z) for x, z in H[-2:0:-1]], 5); dp = .33; top = plate('top', O, .004, 0, 'wood_spruce', 4, 1); back = plate('back', O, .015, dp, 'wood_walnut', 4, -1); rb = ribs('ribs', O, 0, dp, 'wood_walnut'); bind = [pipe('bind', [(x, y, z) for x, z in O], .009, 'wood_ebony', res=6, cyclic=True) for y in (.004, dp - .004)]
    dark = [moved(disc('hole', 0, 0, 0, .142, 'wood_ebony', 36), 0, -.0062, 1.05, rx=PI / 2)]; ros = [moved(lathe('ros', [(a, .0), (b, .0)][::-1], m, 48), 0, -.0075, 1.05, rx=PI / 2) for a, b, m in ((.147, .158, 'wood_ebony'), (.158, .185, 'wood_cherry'), (.185, .192, 'wood_ebony'))]; [recalc_front(q) for q in ros + dark]
    z0, zn = 1.20, 3.02; nk = loft('neck', [[(hw * math.cos(a), .012 + dd * math.sin(a), z) for a in np.linspace(0, PI, 10)] for z, hw, dd in ((1.50, .10, .26), (1.60, .098, .13), (1.75, .096, .085), (2.6, .088, .075), (zn, .085, .072))], 'wood_cherry', sharp_deg=60); fb = loft('board', [[(-hw, .012, z), (-hw, -.018, z), (hw, -.018, z), (hw, .012, z)] for z, hw in ((z0, .102), (zn, .086))], 'wood_ebony'); fr = [];  sc = 650 / 304.8; nut = zn
    for k in range(1, 19): z = nut - sc * (1 - 2 ** (-k / 12)); hw = .086 + .016 * (nut - z) / (nut - z0); fr.append(pipe('f', [(-hw, -.0185, z), (hw, -.0185, z)], .0035, 'nickel', res=4))
    hd = [loft('head', [[(x, y, z) for x, y in ((-hw, -.004 + (z - nut) * .22), (hw, -.004 + (z - nut) * .22), (hw, .056 + (z - nut) * .22), (-hw, .056 + (z - nut) * .22))] for z, hw in ((nut - .01, .088), (nut + .10, .118), (nut + .52, .122), (nut + .60, .085))], 'wood_cherry')]; pegs = []
    for s in (-1, 1):
        y = lambda z: (z - nut) * .22; hd.append(moved(wbox('sl', -.018, .018, -.008, .001, 0, .32, 'wood_ebony', 0), s * .058, y(nut + .16) - .003, nut + .16, rx=-.217))
        for k in range(3): z = nut + .21 + .115 * k; pegs += [pipe('p', [(s * .115, y(z) + .03, z), (s * .175, y(z) + .03, z)], .008, 'nickel', res=6), moved(softbox('b', .028, .045, .06, 'label_white', r=.013, n=(3, 3, 3), wob=0), s * .187, y(z) + .03, z - .03)]
    br = [wbox('bridge', -.30, .30, -.030, -.004, .385, .475, 'wood_ebony', .006), wbox('saddle', -.12, .12, -.044, -.028, .455, .465, 'label_white', .001), wbox('nut', -.086, .086, -.030, .01, nut - .004, nut + .012, 'label_white', .002)]; st = [pipe('s', [(-.095 + .038 * k, -.034, .42), (-.095 + .038 * k, -.045, .46), (-.070 + .028 * k, -.031, nut + .004), ((-.058 if k < 3 else .058) + .006 * (k % 3 - 1), .02, nut + .24 + .06 * (k % 3))], .0032 if k < 3 else .0036, 'nickel' if k < 3 else 'label_white', res=4) for k in range(6)]
    G = [top, back, rb, *bind, *dark, *ros, nk, fb, *fr, *hd, *pegs, *br, *st]; lean_back(G, .20, 0, -.02, .40); S = []; m = 'wood_walnut'
    for s in (-1, 1): S += [bar('leg', (s * .34, -.42, 0), (s * .20, .36, 1.62), .06, .06, m, .012), bar('rear', (s * .20, .62, 0), (s * .20, .30, 1.45), .05, .05, m, .012), bar('arm', (s * .305, .02, .37), (s * .305, -.42, .33), .055, .055, m, .012), moved(wbox('lip', -.0275, .0275, -.0275, .0275, 0, .10, m, .010), s * .305, -.41, .34)]
    S += [bar('x', (-.24, .09, 1.05), (.24, .09, 1.05), .05, .05, m, .012), bar('x', (-.20, .52, .50), (.20, .52, .50), .045, .045, m, .012), bar('x', (-.31, -.02, .36), (.31, -.02, .36), .05, .05, m, .012)]; by = {}
    for o in G + S: by.setdefault(o.data.materials[0].name, []).append(o)
    return [slot(join(v, k), 'top', 'Soundboard') if k == 'wood_spruce' else label(join(v, k), 'Classical guitar') for k, v in by.items()]
@item('cello')
def cello():
    H = [(0, 0), (.32, .015), (.60, .14), (.715, .42), (.70, .68), (.615, .86), (.625, .93), (.52, .98), (.40, 1.10), (.375, 1.26), (.43, 1.42), (.525, 1.50), (.515, 1.57), (.555, 1.72), (.56, 1.98), (.45, 2.28), (.24, 2.44), (0, 2.475)]; O = closed_spline(H + [(-x, z) for x, z in H[-2:0:-1]], 5); dp = .40; m = 'wood_varnish'; top = plate('top', O, .105, 0, 'wood_varnish', 9, 1, .8); back = plate('back', O, .09, dp, m, 8, -1); rb = ribs('ribs', O, 0, dp, m); hit = onsurf(top); G = [top, back, rb] + [pipe('edge', [(x * 1.012, y, z) for x, z in O], .016, m, res=8, cyclic=True) for y in (.002, dp - .002)]
    def on(x, z, up=.0035): p = hit((x, -1, z), (0, 1, 0)); return (x, (p.y if p else 0) - up, z)
    G.append(pipe('purf', [on(x * .955, 1.24 + (z - 1.24) * .968, .0015) for x, z in O[::2]], .0045, 'wood_ebony', res=4, cyclic=True))
    for s in (-1, 1):                                                                  # f-holes laid on the arch
        c = spline([(s * .235, 1.47), (s * .20, 1.53), (s * .165, 1.46), (s * .20, 1.30), (s * .255, 1.10), (s * .285, .96), (s * .245, .90), (s * .21, .955)], 6); P = []
        for i, (x, z) in enumerate(c): t = i / (len(c) - 1); w = .006 + .019 * math.sin(PI * t) ** 1.2; a, b = np.array(c[max(0, i - 1)]), np.array(c[min(len(c) - 1, i + 1)]); d = b - a; d /= np.linalg.norm(d); P.append([on(x - d[1] * w, z + d[0] * w, .0075), on(x + d[1] * w, z - d[0] * w, .0075)])
        f = surface('fh', P, 'plastic_black'); recalc_front(f); G.append(f)
        for x, z in ((s * .225, 1.455), (s * .228, .965)): p = on(x, z, .007); q = moved(disc('e', 0, 0, 0, .026, 'plastic_black', 14), *p, rx=PI / 2); recalc_front(q); G.append(q)
    zb = 1.19; yb = on(0, zb)[1]; bo = [(-.155, 0), (-.10, 0), (-.085, .06), (.085, .06), (.10, 0), (.155, 0), (.145, .07), (.085, .14), (.125, .20), (.10, .275), (.0, .30), (-.10, .275), (-.125, .20), (-.085, .14), (-.145, .07)]; br = loft('bridge', [[(x, yb - y, zb + w) for x, y in bo] for w in (-.018, .018)], 'wood_ash'); G.append(br); ytop = yb - .30
    fbz0, nut = 1.62, 3.22; arc = lambda hw, y, th: [(hw * math.sin(a), y + .035 * (1 - math.cos(a)) * 1.6, 0) for a in np.linspace(-1.1, 1.1, 9)] + [(hw * .85, y + th, 0), (-hw * .85, y + th, 0)]; G.append(loft('board', [[(p[0], p[1], z) for p in arc(hw, y, .06)] for z, hw, y in ((fbz0, .125, -.255), (nut, .072, -.075))], 'wood_ebony', sharp_deg=50)); G.append(loft('neck', [[(hw * math.cos(a), y0 + dd * math.sin(a), z) for a in np.linspace(0, PI, 10)] for z, hw, y0, dd in ((2.40, .085, -.04, .40), (2.48, .072, -.07, .22), (2.62, .066, -.105, .115), (2.95, .062, -.065, .10), (nut, .062, -.025, .095))], m, sharp_deg=60)); G.append(wbox('nut', -.066, .066, -.088, -.02, nut, nut + .016, 'wood_ebony', .003))
    G.append(loft('box', [[(-hw, y, z), (hw, y, z), (hw, y + dd, z + dd * .25), (-hw, y + dd, z + dd * .25)] for z, hw, y, dd in ((nut + .01, .058, -.03, .11), (nut + .22, .052, .035, .125), (nut + .42, .042, .11, .115), (nut + .52, .032, .15, .09))], m)); sp = [((.105 * (1 - t) ** .75 + .012) * math.cos(-1.5 + t * 4.4 * PI), (.105 * (1 - t) ** .75 + .012) * math.sin(-1.5 + t * 4.4 * PI)) for t in np.linspace(0, 1, 50)]
    c0 = (.125, nut + .60)
    for s in (-1, 1): G.append(pipe('scroll', [(s * (.018 + .046 * i / 49), c0[0] - a, c0[1] + b) for i, (a, b) in enumerate(sp)], .034, m, res=8, r1=.016))
    G.append(moved(K.cyl('eye', 0, 0, -.068, .068, .030, m, n=16, bevel=.006), 0, c0[0], c0[1], ry=PI / 2))
    for k in range(4):
        s = 1 if k % 2 else -1; z = nut + .13 + .085 * k; y = .045 + .032 * k; G.append(pipe('peg', [(-s * .07, y, z), (s * .13, y, z)], .012, 'wood_ebony', res=8)); G.append(moved(softbox('ph', .10, .030, .085, 'wood_ebony', r=.014, n=(4, 3, 4), wob=0), s * .18, y, z - .042))
    ty = on(0, .62)[1] - .035; G.append(loft('tail', [[(hw * math.sin(a), y + .02 * (1 - math.cos(a)), z) for a in np.linspace(-1.3, 1.3, 7)] + [(hw * .8, y + .035, z), (-hw * .8, y + .035, z)] for z, hw, y in ((.12, .045, -.04), (.45, .07, ty - .04), (.80, .10, ty - .10))], 'wood_ebony', sharp_deg=50)); G.append(pipe('gut', [(0, .20, -.045), (0, .02, -.035), (0, -.05, .01), (0, -.045, .14)], .008, 'plastic_black', res=5))
    for k in range(4): x = -.081 + .054 * k; G.append(pipe('string', [(x * .8, ty - .115, .78), (x, ytop - .004 + .25 * x * x, zb), (x * .55, -.090 + .5 * x * x, nut + .008), (x * .4, .03 + .03 * k, nut + .13 + .08 * k)], .0042, 'nickel', res=4))
    G += [lathe('button', [(.045, -.06), (.05, -.02), (.05, 0), (.003, 0)][::-1], 'wood_ebony', 16, y=dp / 2), pipe('pin', [(0, dp / 2, -.05), (0, dp / 2, -.40)], .015, 'nickel', res=8)]; lean_back(G, .16, 0, -.10, .50); S = []; b = 'black_metal'
    for a in (-2.35, -.79, PI / 2): S.append(pipe('leg', [(0, .30, .30), (.72 * math.cos(a), .22 + .62 * math.sin(a), .03)], .022, b, res=8)); S.append(ball('ft', .72 * math.cos(a), .22 + .62 * math.sin(a), .035, .035, 'rubber', 10))
    S += [pipe('post', [(0, .30, .22), (0, .56, 1.0), (0, .74, 2.05), (0, .88, 2.85)], .022, b, res=10), K.cyl('hub', 0, .30, .20, .36, .05, b, n=18, bevel=.01), pipe('yoke', spline([(-.16, .34, 2.86), (-.15, .55, 2.86), (0, .86, 2.86), (.15, .55, 2.86), (.16, .34, 2.86)], 6), .024, 'rubber', res=8)]
    for s in (-1, 1): S.append(pipe('cradle', spline([(0, .44, .62), (s * .30, .36, .60), (s * .46, .12, .60), (s * .47, -.10, .66)], 6), .026, 'rubber', res=8))
    S.append(pipe('stay', [(0, .34, .5), (0, .44, .62)], .02, b, res=6)); by = {}
    for o in G + S: by.setdefault(o.data.materials[0].name, []).append(o)
    return [label(join(v, k), 'Stand' if k in (b, 'rubber') else 'Cello') for k, v in by.items()]

# ================================================================ outdoor
def stem_frame(name, pts, a, b, mat): return [bar(name, p, q, a, b, mat, .012) for p, q in pts]
@item('patio-sofa')
def patio_sofa():
    W, D, m = 82 / 12, 33 / 12, 'wood_teak'; o = []; hw, hd = W / 2 - .12, D / 2 - .12
    for s in (-1, 1):
        o += [wbox('leg', s * hw - .11, s * hw + .11, y - .11, y + .11, 0, h, m, .016, along=2) for y, h in ((-hd, 1.98), (hd, 2.0))]; o.append(wbox('arm', s * hw - .16, s * hw + .16, -D / 2, D / 2 - .02, 1.98, 2.075, m, .018, along=1)); o += [wbox('side', s * hw - .045, s * hw + .045, -hd + .1, hd - .1, z, z + .16, m, .010, along=1) for z in (.72, 1.12, 1.50)]
    o += [wbox('rail', -hw + .1, hw - .1, y - .05, y + .05, .62, .92, m, .012, along=0) for y in (-hd + .02, hd - .02)] + [wbox('slat', -hw + .1, hw - .1, y - .13, y + .13, .92, .98, m, .008, along=0) for y in np.linspace(-hd + .2, hd - .22, 6)]
    T = wbox('back', -hw + .1, hw - .1, hd - .06, hd + .03, 1.62, 1.90, m, .012, along=0); o += [T, wbox('back2', -hw + .1, hw - .1, hd - .06, hd + .03, 1.10, 1.32, m, .012, along=0)]; cu = []; iw = 2 * hw - .28; n = 3; cw = iw / n
    for i in range(n):
        x = -iw / 2 + cw * (i + .5); cu.append(moved(cushion('seat', cw - .02, 2.18, .34, 'outdoor_canvas', crown=.09, rc=.12, sag=.02, seed=i, n=(14, 14)), x, -.09, .98)); cu.append(stood(cushion('bk', cw - .05, 1.42, .34, 'outdoor_canvas', crown=.11, rc=.16, seed=7 + i, n=(14, 12), wrinkle=.02), x, .90, 1.36, .24))
    return [slot(join(o, 'frame'), 'wood', 'Frame'), slot(join(cu, 'cushions'), 'fabric', 'Cushions')]
def slat_seat(o, m, w, y0, y1, z0, z1, n, t=.055, gap=.03):
    """Slats across the width, from (y0, z0) to (y1, z1)."""
    L = math.hypot(y1 - y0, z1 - z0); sw = L / n - gap; a = math.atan2(z1 - z0, y1 - y0)
    for k in range(n): u = (k + .5) / n; q = wbox('slat', -w / 2, w / 2, -sw / 2, sw / 2, -t / 2, t / 2, m, .010, along=0); o.append(moved(q, 0, y0 + (y1 - y0) * u, z0 + (z1 - z0) * u, rx=a))
@item('patio-dining-set')
def dining_set():
    m = 'wood_teak'; L, W, H = 76 / 12, 36 / 12, 29.5 / 12; o = []; sw = W / 7
    for k in range(7): o.append(wbox('top', -L / 2, L / 2, -W / 2 + sw * k + .012, -W / 2 + sw * (k + 1) - .012, H - .085, H, m, .012, along=0))
    for s in (-1, 1): o += [bar('leg', (s * (L / 2 - .42), y * (W / 2 - .18), 0), (s * (L / 2 - .55), y * (W / 2 - .32), H - .085), .22, .22, m, .018) for y in (-1, 1)]; o.append(wbox('ap', s * (L / 2 - .55) - .06, s * (L / 2 - .55) + .06, -W / 2 + .3, W / 2 - .3, H - .36, H - .075, m, .01, along=1))
    o += [wbox('ap', -L / 2 + .6, L / 2 - .6, y - .05, y + .05, H - .36, H - .075, m, .01, along=0) for y in (-W / 2 + .35, W / 2 - .35)]
    def chair():
        c = []; f = 'enamel_white'; w, d = 1.62, 1.5; r = .040
        for s in (-1, 1): c.append(pipe('c', spline([(s * w / 2, -d / 2 + .06, .02), (s * w / 2, -d / 2 + .02, .8), (s * w / 2, -d / 2 + .02, 1.98), (s * w / 2, -d / 2 + .20, 2.15), (s * w / 2, d / 2 - .22, 2.17), (s * w / 2, d / 2 - .02, 2.22)], 3), r, f, res=6)); c.append(pipe('c', [(s * w / 2, d / 2 + .20, .02), (s * w / 2, d / 2 - .10, 1.35), (s * w / 2, d / 2 + .06, 2.2), (s * (w / 2 - .02), d / 2 + .18, 2.78)], r, f, res=6, bend=3)); c.append(pipe('c', [(s * w / 2, -d / 2 + .03, 1.36), (s * w / 2, d / 2 - .10, 1.36)], r * .8, f, res=6))
        c += [pipe('c', [(-w / 2, y, z), (w / 2, y, z)], r * .8, f, res=6) for y, z in ((-d / 2 + .03, 1.36), (d / 2 - .10, 1.36), (d / 2 + .18, 2.76))]; rp = []
        for k in range(15): x = -w / 2 + w * (k + .5) / 15; rp.append(pipe('r', [(x, -d / 2 + .02, 1.40), (x, 0, 1.375), (x, d / 2 - .12, 1.40)], .032, 'rope_cotton', res=4)); rp.append(pipe('r', [(x, d / 2 - .13, 1.42), (x, d / 2 + .03, 2.0), (x * .98, d / 2 + .16, 2.77)], .028, 'rope_cotton', res=4))
        return join(c, 'cf'), join(rp, 'cr')
    a, b = chair(); fr, ro = [], []
    for s in (-1, 1):
        for x in (-1.98, 0, 1.98): z = 0 if s < 0 else PI; fr.append(copy(a, x, s * (W / 2 + .52), 0, rz=PI if s < 0 else 0)); ro.append(copy(b, x, s * (W / 2 + .52), 0, rz=PI if s < 0 else 0))
    bpy.data.objects.remove(a); bpy.data.objects.remove(b); return [slot(join(o, 'table'), 'wood', 'Table'), slot(join(fr, 'chairs'), 'metal', 'Chair frames'), label(join(ro, 'rope'), 'Rope seats')]
@item('lounger-wood')
def lounger_wood():
    m = 'wood_teak'; w, L = 26.4 / 12, 76 / 12; o = []; y0, y1 = -L / 2, L / 2; hy = .55; a = .62
    for s in (-1, 1): o.append(wbox('rail', s * (w / 2 - .07) - .055, s * (w / 2 - .07) + .055, y0 + .02, y1 - .02, .78, 1.0, m, .014, along=1)); o += [wbox('leg', s * (w / 2 - .09) - .09, s * (w / 2 - .09) + .09, y - .10, y + .10, 0, .79, m, .016, along=2) for y in (y0 + .55, y1 - .85)]
    o += [wbox('x', -w / 2 + .1, w / 2 - .1, y - .05, y + .05, .80, .96, m, .01, along=0) for y in (y0 + .06, hy, y1 - .06)]; slat_seat(o, m, w - .30, y0 + .02, hy - .02, 1.02, 1.02, 13); Lb = 2.05; slat_seat(o, m, w - .32, hy + .03, hy + .03 + Lb * math.cos(a), 1.04, 1.04 + Lb * math.sin(a), 8); wh = [moved(K.cyl('w', 0, 0, -.045, .045, .20, 'rubber', n=28, bevel=.012), s * (w / 2 - .0), y1 - .55, .20, ry=PI / 2) for s in (-1, 1)]; [moved(q, x=-s * .045) for q, s in zip(wh, (-1, 1))]
    for s in (-1, 1): o += [bar('b', (s * .75, hy + .03, .96), (s * .75, hy + .03 + Lb * math.cos(a), .96 + Lb * math.sin(a)), .06, .09, m, .01), bar('p', (s * .70, hy + 1.30, .90), (s * .70, hy + 1.05, .96 + 1.02 * math.tan(a)), .05, .05, m, .01)]
    cu = [cushion('c', w - .26, hy - y0 - .08, .20, 'outdoor_canvas', crown=.07, rc=.10, seed=1, n=(12, 20))]; moved(cu[0], 0, (y0 + hy) / 2, 1.05); q = cushion('c2', w - .26, Lb, .20, 'outdoor_canvas', crown=.07, rc=.10, seed=2, n=(12, 14)); moved(q, y=Lb / 2); moved(q, 0, hy + .0, 1.07, rx=a); h = moved(softbox('h', w - .55, .62, .26, 'outdoor_canvas', r=.12, puff=(0, .02, .04), n=(10, 6, 4)), 0, Lb - .45, .24); moved(h, 0, hy, 1.07, rx=a); return [slot(join(o, 'frame'), 'wood', 'Frame'), slot(join(cu + [q, h], 'cushion'), 'fabric', 'Cushion'), label(join(wh, 'wheels'), 'Wheels')]
@item('lounger-sling')
def lounger_sling():
    m = 'enamel_white'; w, L = 25 / 12, 74 / 12; hx = w / 2 - .05; pr = [(-L / 2, .92), (-.3, .86), (.55, .92), (L / 2 - .30, 2.15)]; Y = [(y, z) for y, z in spline(pr[:3], 6)] + [(y, z) for y, z in spline(pr[2:], 6)][1:]; o = []
    for s in (-1, 1): o.append(pipe('side', [(s * hx, y, z) for y, z in Y], .055, m, res=10)); o.append(pipe('leg', spline([(s * hx, -L / 2 + .75, .86), (s * hx, -L / 2 + .55, .45), (s * hx, -L / 2 + .60, .055), (s * hx, 0, .055), (s * hx, L / 2 - .95, .055), (s * hx, L / 2 - .80, .45), (s * hx, L / 2 - 1.05, 1.40)], 6), .045, m, res=10))
    o += [pipe('x', [(-hx, y, z), (hx, y, z)], .045, m, res=10) for y, z in (Y[0], Y[-1], (-L / 2 + .60, .055), (L / 2 - .95, .055))]; P = [[(x, y, z - .10 * (1 - (x / hx) ** 2) * math.sin(PI * j / (len(Y) - 1)) ** .5 + .02) for j, (y, z) in enumerate(Y)] for x in np.linspace(-hx + .02, hx - .02, 9)]; s = surface('sling', P, 'outdoor_navy')
    if sum(p.normal.z * p.area for p in s.data.polygons) < 0: s.data.flip_normals()
    s = twosided(s, .022); h = softbox('h', w - .5, .62, .22, 'outdoor_navy', r=.10, puff=(0, .02, .04), n=(10, 6, 4)); y, z = Y[-1]; a = math.atan2(Y[-1][1] - Y[-3][1], Y[-1][0] - Y[-3][0]); moved(h, 0, y - .34, z - .24, rx=a); return [slot(join(o, 'frame'), 'metal', 'Frame'), slot(join([sharp(s, 80), h], 'sling'), 'fabric', 'Sling')]
@item('patio-umbrella')
def umbrella():
    R, H, zr = 4.5, 8.05, 6.55; g = 8; P = []; n = 12; m = 'outdoor_sage'
    for i in range(g * 8):
        a = TAU * i / (g * 8); f = (i % 8) / 8; ch = math.cos(PI / g) / math.cos((f - .5) * TAU / g); row = []
        for j in range(n + 1): t = .035 + .965 * j / n; r = R * t * ch; sag = .16 * math.sin(PI * f) * t * (1 - .35 * t); row.append((r * math.cos(a), r * math.sin(a), H - .10 - (H - zr) * t ** 1.18 - sag))
        x, y, z = row[-1]; row.append((x * .998, y * .998, z - .34 + .05 * abs(math.sin(PI * f)))); P.append(row)
    c = surface('canopy', P, m, closeu=True)
    if sum(p.normal.z * p.area for p in c.data.polygons) < 0: c.data.flip_normals()
    c = sharp(twosided(c, .02), 50); vt = twosided(surface('vent', [[(r * math.cos(a), r * math.sin(a), H + .02 - .42 * (r / .85) ** 1.2) for r in (.03, .3, .6, .85)] for a in np.linspace(0, TAU, 33)[:-1]], m, closeu=True), .015)
    if sum(p.normal.z for p in vt.data.polygons[:90]) < 0: vt.data.flip_normals()
    o = [pipe('pole', [(0, 0, .2), (0, 0, H - .02)], .062, 'wood_teak', res=16), lathe('fin', [(.05, H - .04), (.075, H + .01), (.05, H + .07), (.003, H + .12)], 'wood_teak', 20)]; mt = [K.cyl('hub', 0, 0, z, z + .12, .11, 'black_metal', n=24, bevel=.01) for z in (H - .30, 5.75)] + [K.cyl('crank', 0, 0, 3.95, 4.35, .085, 'black_metal', n=20, bevel=.01), pipe('cr', [(0, -.08, 4.15), (0, -.22, 4.15), (0, -.22, 3.92), (0, -.36, 3.92)], .016, 'black_metal', res=6)]
    for k in range(g): a = TAU * k / g; ca, sa = math.cos(a), math.sin(a); z = lambda t: H - .10 - (H - zr) * t ** 1.18 - .055; o.append(pipe('rib', [(R * .985 * t * ca, R * .985 * t * sa, z(t)) for t in np.linspace(.03, 1, 7)], .026, 'wood_teak', res=5)); o.append(pipe('st', [(.09 * ca, .09 * sa, 5.82), (R * .48 * ca, R * .48 * sa, z(.48) - .02)], .022, 'wood_teak', res=5))
    b = [lathe('base', [(.003, 0), (.80, 0), (.83, .03), (.83, .13), (.79, .17), (.18, .22), (.12, .25), (.10, 1.10), (.003, 1.10)], 'concrete_char', 48, sharp_deg=45), moved(K.cyl('kn', 0, 0, 0, .10, .06, 'black_metal', n=14, bevel=.01), 0, -.09, .85, rx=PI / 2)]; return [slot(join([c, vt], 'canopy'), 'fabric', 'Canopy'), label(join(o, 'pole'), 'Pole and ribs'), label(join(mt + b[1:], 'metal'), 'Crank'), label(b[0], 'Base')]
@item('grill-gas')
def grill():
    b = 'enamel_black' if 'enamel_black' in K.MATS else 'appliance_black'; o, m, st = [], [], []; W, D = 2.45, 1.75; o.append(wbox('cab', -W / 2 + .05, W / 2 - .05, -D / 2 + .1, D / 2 - .05, .42, 2.55, 'equip_charcoal', .02)); dr = [wbox('d', s * .585 - .55, s * .585 + .55, -D / 2 + .065, -D / 2 + .11, .52, 2.42, 'equip_charcoal', .014) for s in (-1, 1)]; o += dr
    m += [pipe('h', [(s * .13, -D / 2 + .06, 1.5), (s * .13, -D / 2 - .0, 1.5), (s * .13, -D / 2 - .0, 2.1), (s * .13, -D / 2 + .06, 2.1)], .020, 'stainless', res=8) for s in (-1, 1)]; o.append(wbox('box', -W / 2, W / 2, -D / 2 + .05, D / 2, 2.52, 2.98, b, .03)); m.append(wbox('panel', -W / 2, W / 2, -D / 2 - .03, -D / 2 + .10, 2.50, 2.92, 'stainless', .02))
    for k in range(4): x = -.83 + .55 * k; st += [moved(lathe('k', [(.003, 0), (.105, 0), (.105, .03), (.085, .05), (.078, .11), (.003, .115)], b, 28), x, -D / 2 - .03, 2.71, rx=PI / 2), wbox('i', x - .008, x + .008, -D / 2 - .15, -D / 2 - .143, 2.71, 2.78, 'label_white', 0)]
    N_ = 16; sec = lambda x, e=1.: [(x, D / 2 - .02, 2.98), (x, D / 2 - .02, 3.18)] + [(x, .02 + (D / 2 - .04) * math.cos(a) * e, 3.16 + .66 * math.sin(a) * e) for a in np.linspace(.18, PI - .28, N_)] + [(x, -D / 2 + .07, 3.12), (x, -D / 2 + .07, 2.98)]; hw = W / 2 - .02; o.append(sharp(loft('lid', [[(x, .0 + (p[1]) * s, 2.98 + (p[2] - 2.98) * s) for p in sec(x)] for x, s in ((-hw, .955), (-hw + .02, .985), (-hw + .06, 1), (hw - .06, 1), (hw - .02, .985), (hw, .955))], b), 32))
    m += [pipe('lh', [(-.95, -D / 2 - .10, 3.34), (.95, -D / 2 - .10, 3.34)], .036, 'stainless', res=12)] + [pipe('lb', [(s * .85, -D / 2 - .10, 3.34), (s * .85, -D / 2 + .12, 3.40)], .022, 'stainless', res=8) for s in (-1, 1)]; lh = onsurf(o[-1])(Vector((0, -2, 4.6)), Vector((0, 1.3, -.95))); ga = [lathe('gauge', [(.003, -.02), (.13, -.02), (.13, .03), (.11, .04), (.003, .04)], 'stainless', 28), disc('gf', 0, 0, .041, .105, 'label_white', 24)]; moved(ga, *lh, rx=PI / 2 - .62); g, fc = ga; m.append(g); st.append(fc)
    for s in (-1, 1): m.append(slab('shelf', rrect(.86, D - .12, .06), 2.86, 2.96, 'stainless', r=.02)); moved(m[-1], s * (W / 2 + .39), .04, 0); o.append(wbox('br', s * (W / 2 + .05) - .04, s * (W / 2 + .75), -.05, .05, 2.76, 2.87, 'equip_charcoal', .01) if s > 0 else wbox('br', -(W / 2 + .75), -(W / 2 + .01), -.05, .05, 2.76, 2.87, 'equip_charcoal', .01))
    wh = []
    for s in (-1, 1): wh += [moved(K.cyl('w', 0, 0, -.06, .06, .23, 'rubber', n=28, bevel=.02), s * (W / 2 - .18), y, .23, ry=PI / 2) for y in (-.55, .55)]; o.append(wbox('ch', s * (W / 2 - .18) - .09, s * (W / 2 - .18) + .09, -.7, .7, .30, .44, 'equip_charcoal', .015))
    by = {}
    for q in o + m + st + wh: by.setdefault(q.data.materials[0].name, []).append(q)
    return [slot(join(v, k), 'lid', 'Lid') if k == b else label(join(v, k), 'Grill') for k, v in by.items()]
@item('fire-table')
def fire_table():
    W, D, H = 44 / 12, 24 / 12, 24.5 / 12; b = slab('body', rrect(W - .30, D - .30, .05), .06, H - .16, 'concrete_gray', r=.02); ft = wbox('ft', -W / 2 + .3, W / 2 - .3, -D / 2 + .3, D / 2 - .3, 0, .07, 'plastic_black', .01); R = rect(W, D); iw, id_ = 2.35, .72; I_ = rect(iw, id_); t = .16; V = [(x, y, z) for z in (H - t, H) for q in (R, I_) for x, y in q]; F = []
    for j in range(4): k = (j + 1) % 4; F += [(j, k, 8 + k, 8 + j), (8 + j, 8 + k, 12 + k, 12 + j), (12 + j, 12 + k, 4 + k, 4 + j), (4 + j, 4 + k, k, j)]
    tp = K.mesh('top', V, F, 'concrete_gray'); recalc(tp); bm = IK.bmesh.new(); bm.from_mesh(tp.data); K.bevel_bm(bm, .022, 3); bm.to_mesh(tp.data); bm.free(); K.box_uv(tp.data); tp.data.shade_smooth(); pan = slab('pan', rrect(iw + .02, id_ + .02, .02), H - .15, H - .10, 'plastic_black', r=.005); edge = rim('e', rect(iw + .01, id_ + .01), [(0, 0), (0, .012), (.03, .012), (.03, -.06)], 'stainless'); moved(edge, rx=-PI / 2); moved(edge, z=H); gl = pebbles('glass', 0, 0, H - .10, 0, 620, .036, 'fire_glass', 3, iw - .1, id_ - .08, .045); fl = []; r = random.Random(8)
    for k in range(13):
        x = -.95 + .158 * k + r.uniform(-.03, .03); h = r.uniform(.30, .62) * (1 - .3 * abs(x)); w = r.uniform(.05, .085); ph = r.uniform(0, 6); P = [[(x + w * f * math.cos(a) + .06 * h * math.sin(t * 5 + ph), r.uniform(-.0, .0) + .8 * w * f * math.sin(a) + .05 * h * math.cos(t * 4 + ph), H - .07 + h * t) for t, f in ((0, .5), (.12, .95), (.28, 1), (.5, .72), (.75, .34), (1, .02))] for a in np.linspace(0, TAU, 10)[:-1]]; fl.append(sharp(surface('fl', P, 'flame', closeu=True), 80))
    kn = moved(K.cyl('kn', 0, 0, 0, .06, .07, 'stainless', n=20, bevel=.01), .9, -D / 2 + .15, 1.1, rx=PI / 2); return [slot(join([b, sharp(tp, 38)], 'body'), 'body', 'Table'), label(join([ft, pan], 'pan'), 'Burner pan'), label(join([edge, kn], 'steel'), 'Trim'), label(gl, 'Fire glass'), label(join(fl, 'flames'), 'Flames')]
@item('planter-trio')
def planters():
    f = Foliage(12); r = f.r; ps, so = [], []
    for x, y, s, h in ((-1.10, .10, 1.16, 1.75), (.10, -.12, 1.0, 1.32), (1.12, .05, .86, .98)):
        t = .07; q = rrect(s, s, .05, 3); V = loft('p', [[(a * k, b * k, z) for a, b in q] for k, z in ((.80, 0), (.99, h - .012), (1.0, h), (1 - 2 * t / s, h), (1 - 2 * t / s, h - .20))], 'concrete_char', caps=False, sharp_deg=40); ps.append(moved(V, x, y)); so.append(moved(slab('s', rrect(s - 2 * t + .02, s - 2 * t + .02, .02), h - .19, h - .12, 'mulch'), x, y))
    for k in range(95): a = r.uniform(0, TAU); q = .28 * math.sqrt(r.random()); L = r.uniform(1.3, 2.3); f.add(T_BLADE, 'grass' if k % 7 else 'dry', L, .017, (-1.10 + q * math.cos(a), .10 + q * math.sin(a), 1.60), a + r.uniform(-.5, .5), r.uniform(1.15, 1.52), r.uniform(.8, 2.1), .4, 0, 0, 0, 2.2)
    c = np.array((.10, -.12, 1.32 + .24))
    for k in range(560): y = 1 - 2 * (k + .5) / 560; a = k * 2.39996; q = math.sqrt(1 - y * y); d = np.array((q * math.cos(a), q * math.sin(a), y)); f.add(T_OLIVE, 'fig' if k % 3 else 'fig2', r.uniform(.12, .16), .045, tuple(c + d * r.uniform(.362, .374)), a + r.uniform(-1.3, 1.3), math.asin(y) * .4 + r.uniform(-.5, .7), .7, .2)
    core = ball('core', *c, .37, 'leaf_dark', 24)
    for k in range(34): t = k / 34; f.add(T_SUCC, 'succ', .26 + .42 * t, .060 + .035 * t, (1.12 + .03 * math.cos(k * 2.4), .05 + .03 * math.sin(k * 2.4), .845 + .08 * (1 - t)), k * 2.4, 1.42 - 1.05 * t, -.45, .55)
    return [slot(join(ps, 'pots'), 'pot', 'Planters'), label(join(so, 'soil'), 'Soil'), f.mesh('plants'), label(core, 'Leaves')]

# ================================================================ pets and kids
def dog_bed(w, d, h, mat):
    """Bolster bed: a fat U of stuffed tube, low at the front, round a thick mattress."""
    r = h * .46; o = outline = None; x, y = w / 2 - r, d / 2 - r; c = .32; P = [(-x + .02, -y - .02), (-x, -y * .4), (-x, y - c), (-x + c * .3, y - c * .3), (-x + c, y), (0, y), (x - c, y), (x - c * .3, y - c * .3), (x, y - c), (x, -y * .4), (x - .02, -y - .02)]; Q = np.array(spline(P, 5)); n = len(Q); S = []
    def ring(p, t, k, i, push=0): a = np.array([t[1], -t[0]]); return [(p[0] + a[0] * r * k * math.cos(q) + t[0] * push, p[1] + a[1] * r * k * math.cos(q) + t[1] * push, r * 1.02 + r * k * 1.05 * math.sin(q) * (1 if math.sin(q) > 0 else .97) + .018 * N(p[0] * 2.6 + math.cos(q), p[1] * 2.6 + math.sin(q), 1)) for q in np.linspace(0, TAU, 18, endpoint=False)]
    for i in range(n): t = Q[min(n - 1, i + 1)] - Q[max(0, i - 1)]; t /= np.linalg.norm(t); S.append(ring(Q[i], t, 1 + .02 * N(i * .6, 3), i)); T = t; T0 = t if i == 0 else T0
    S = [ring(Q[0], T0, k, 0, -p * r) for k, p in ((.2, .52), (.6, .44), (.88, .24))] + S + [ring(Q[-1], T, k, 0, p * r) for k, p in ((.88, .24), (.6, .44), (.2, .52))]; b = sharp(surface('bolster', S, mat, closev=True, cap0=True, cap1=True), 100); pi = [pipe('seam', [s[4] for s in S[3:-3]], .012, mat, res=5)]
    m = cushion('mat', w - 2.9 * r, d - 1.75 * r, h * .44, mat, crown=.09, rc=.14, sag=.03, seed=3, n=(16, 14), wrinkle=.02); moved(m, 0, -r * .62, .03); base = slab('base', rrect(w - .30, d - .30, .30, 5), 0, .10, 'cloth_charcoal', r=.03); moved(base, z=.016); return [slot(join([b, m] + pi, 'bed'), 'fabric', 'Bed'), label(base, 'Base')]
item('dog-bed-small')(lambda: dog_bed(28 / 12, 22 / 12, 7 / 12, 'teddy_oat'))
item('dog-bed-large')(lambda: dog_bed(42 / 12, 32 / 12, 8.5 / 12, 'teddy_gray'))
@item('dog-bed-round')
def dog_donut():
    R = 1.25; n, k = 72, 22; P = []
    for i in range(n):
        a = TAU * i / n; g = .020 * abs(math.sin(a * 13)) ** .6; row = []
        for q in np.linspace(-2.3, PI + .5, k): row.append(((R - .33 + (.33 - g) * math.cos(q)) * math.cos(a), (R - .33 + (.33 - g) * math.cos(q)) * math.sin(a), max(0, .27 + (.30 - g) * math.sin(q)) + .012 * N(a * 5, q * 2)))
        for f in (.85, .55, .28, .004): row.append(((R - .60) * f * math.cos(a), (R - .60) * f * math.sin(a), .20 + .07 * (1 - f * f) + .02 * N(f * 4 * math.cos(a), f * 4 * math.sin(a), 2)))
        P.append(row)
    b = surface('bed', P, 'teddy_white', closeu=True); return [slot(sharp(b, 100), 'fabric', 'Bed'), label(disc('under', 0, 0, .0, R - .3, 'cloth_charcoal', 40, .01), 'Base')]
@item('dog-crate')
def crate():
    m, b = 'wood_walnut', 'black_metal'; W, D, H = 32 / 12, 22 / 12, 26 / 12; o = [slab('top', rrect(W, D, .03, 3), H - .09, H, m, r=.012), wbox('floor', -W / 2 + .06, W / 2 - .06, -D / 2 + .075, D / 2 - .075, .16, .22, m, .006, along=0)]; hw, hd = W / 2 - .10, D / 2 - .09
    for sx in (-1, 1): o += [wbox('post', sx * hw - .07, sx * hw + .07, sy * hd - .07, sy * hd + .07, 0, H - .09, m, .012, along=2) for sy in (-1, 1)]; o += [wbox('r', sx * hw - .04, sx * hw + .04, -hd + .06, hd - .06, z, z + .16, m, .008, along=1) for z in (.10, H - .27)]
    o += [wbox('r', -hw + .06, hw - .06, hd - .04, hd + .04, z, z + .16, m, .008, along=0) for z in (.10, H - .27)] + [wbox('r', -hw + .06, hw - .06, -hd - .04, -hd + .04, z, z + t, m, .008, along=0) for z, t in ((.10, .10), (H - .19, .10))]; br = []; z0, z1 = .24, H - .25
    for sx in (-1, 1): br += [pipe('b', [(sx * hw, y, z0), (sx * hw, y, z1)], .014, b, res=6) for y in np.linspace(-hd + .18, hd - .18, 10)]
    br += [pipe('b', [(x, hd, z0), (x, hd, z1)], .014, b, res=6) for x in np.linspace(-hw + .2, hw - .2, 14)]; dx = .56; y = -hd - .015; br += [pipe('d', [(-dx, y, .24), (dx, y, .24), (dx, y, z1 + .02), (-dx, y, z1 + .02)], .020, b, res=6, cyclic=True)] + [pipe('b', [(x, y, .24), (x, y, z1 + .02)], .013, b, res=6) for x in np.linspace(-dx + .11, dx - .11, 9)]
    br += [pipe('b', [(s * x, -hd, .20), (s * x, -hd, H - .18)], .014, b, res=6) for s in (-1, 1) for x in (.68, .83, .98, 1.12)]; br += [wbox('latch', dx - .05, dx + .16, y - .04, y - .01, 1.02, 1.10, b, .006)] + [K.cyl('hinge', -dx - .015, y, z, z + .14, .026, b, n=10) for z in (.5, 1.45)]; pad = cushion('pad', W - .40, D - .36, .14, 'teddy_oat', crown=.07, rc=.12, seed=2, n=(14, 12)); moved(pad, 0, .02, .225); return [slot(join(o, 'wood'), 'wood', 'Frame and top'), label(join(br, 'bars'), 'Bars and door'), slot(pad, 'fabric', 'Pad')]
@item('dog-bowls')
def bowls():
    W, D, H = 17 / 12, 8.5 / 12, .36; tp = sharp(grain(K.prism('top', rrect(W, D, .06, 4), H - .075, H - .015, 'wood_ash', bevel=.010, holes=[[(s * .345 + .275 * math.cos(a), .275 * math.sin(a)) for a in np.linspace(0, TAU, 41)[:-1]] for s in (-1, 1)]), 0), 30); o = [tp] + [wbox('leg', s * (W / 2 - .10) - .035, s * (W / 2 - .10) + .035, -D / 2 + .05, D / 2 - .05, 0, H - .07, 'wood_ash', .012, along=1) for s in (-1, 1)]; st = []
    for s in (-1, 1): st.append(lathe('bowl', [(.003, .10), (.20, .10), (.255, .20), (.27, H - .014), (.315, H - .012), (.318, H - .003), (.30, H + .006), (.262, H - .004), (.245, H - .04), (.21, .15), (.18, .125), (.003, .125)], 'stainless', 48, x=s * .345, sharp_deg=60))
    w = disc('water', .345, 0, H - .075, .232, 'water_bowl', 32); k = [disc('heap', -.345, 0, H - .12, .222, 'kibble', 28, .07), pebbles('kib', -.345, 0, H - .105, .205, 150, .026, 'kibble', 5, h=.075)]; return [slot(join(o, 'stand'), 'wood', 'Stand'), label(join(st, 'bowls'), 'Steel bowls'), label(w, 'Water'), label(join(k, 'food'), 'Food')]
@item('dog-toy-basket')
def toy_basket():
    b = lathe('b', [(.003, 0), (.50, 0), (.54, .03), (.58, .35), (.60, .66), (.585, .70), (.56, .66), (.53, .30), (.50, .06), (.003, .05)], 'rush_natural', 56, sharp_deg=60); r = [pipe('rm', [(.58 * math.cos(a), .58 * math.sin(a), .68) for a in np.linspace(0, TAU, 48, endpoint=False)], .035, 'rush_natural', res=8, cyclic=True)]
    fill = disc('fill', 0, 0, .46, .55, 'cloth_charcoal', 32, .09); t = []; ball_ = ball('ball', -.24, -.18, .60, .155, 'toy_yellow', 24); stripe = moved(lathe('s', [(.157, -.02), (.159, 0), (.157, .02)], 'toy_blue', 32), 0, 0, 0, rx=.6, ry=.3); moved(stripe, -.24, -.18, .60); t.append((ball_, stripe)); rp = [pipe('rope', spline([(.36, .30, .55), (.18, .20, .72), (-.05, .28, .78), (-.28, .26, .66), (-.40, .22, .56)], 7), .048, 'rope_cotton', res=8)]
    for s, p in ((1, (.31, .275, .60)), (-1, (-.33, .245, .625))): rp.append(ball('kn', *p, .085, 'rope_cotton', 14)); 
    rp += [pipe('fr', [(.36, .30, .56), (.36 + .10 * math.cos(a), .30 + .09 * math.sin(a), .60 + .03 * math.cos(3 * a))], .011, 'rope_cotton', res=4) for a in np.linspace(-.6, 2.2, 7)]; bn = [pipe('bone', [(-.02, -.02, .74), (.32, -.16, .80)], .052, 'toy_red', res=12)] + [ball('e', x + dx, y + dy, z, .078, 'toy_red', 16) for x, y, z in ((-.03, -.02, .74), (.33, -.16, .80)) for dx, dy in ((.02, .055), (-.02, -.055))]; dk = [ball('body', .20, -.32, .60, .135, 'toy_blue', 20, .85), ball('hd', .32, -.36, .72, .085, 'toy_blue', 16)]
    return [slot(join([b] + r, 'basket'), 'weave', 'Basket'), label(fill, 'Inside'), label(join(rp, 'rope'), 'Rope toy'), label(join(bn, 'bone'), 'Chew bone'), label(join([ball_], 'ball'), 'Ball'), label(join([stripe] + dk, 'plush'), 'Squeaky toy')]
@item('crib')
def crib():
    m = 'enamel_white'; W, D, H = 54 / 12, 30.5 / 12, 36 / 12; hw, hd = W / 2 - .07, D / 2 - .07; o, l = [], []
    for sx in (-1, 1):
        for sy in (-1, 1): o.append(wbox('post', sx * hw - .07, sx * hw + .07, sy * hd - .07, sy * hd + .07, .42, H, m, .03, 3)); l.append(leg('leg', sx * hw, sy * hd, .43, 'wood_ash', 'taper', .072, .045, (0, 0)))
        o += [wbox('e', sx * hw - .045, sx * hw + .045, -hd + .06, hd - .06, z, z + t, m, .02) for z, t in ((.66, .16), (H - .17, .12))] + [wbox('s', sx * hw - .025, sx * hw + .025, y - .035, y + .035, .80, H - .15, m, .010, 1) for y in np.linspace(-hd + .22, hd - .22, 9)]
    for sy in (-1, 1): o += [wbox('r', -hw + .06, hw - .06, sy * hd - .045, sy * hd + .045, z, z + t, m, .02) for z, t in ((.66, .16), (H - .17, .12))] + [wbox('s', x - .035, x + .035, sy * hd - .025, sy * hd + .025, .80, H - .15, m, .010, 1) for x in np.linspace(-hw + .22, hw - .22, 18)]
    o.append(wbox('deck', -hw + .05, hw - .05, -hd + .05, hd - .05, .72, .80, m, .01)); mt = cushion('mat', W - .36, D - .34, .42, 'bedding_white', crown=.04, rc=.12, seed=2, n=(18, 12), wrinkle=.008); moved(mt, 0, 0, .81); bl = moved(folded(1.15, .85, .16, 'knit_sea', 2), 1.25, 0, 1.27, rz=PI / 2); return [slot(join(o, 'frame'), 'paint', 'Frame'), slot(join(l, 'legs'), 'wood', 'Legs'), label(mt, 'Mattress'), label(bl, 'Blanket')]
@item('play-mat')
def play_mat():
    R = 2.0; n = 96; sc = 16; P, UV = [], []
    for i in range(n): a = TAU * i / n; e = R - .06 + .06 * abs(math.cos(a * sc / 2)) ** .7; row = [(.003, 0), (e, 0), (e + .004, .03), (e - .03, .062)] + [(e * f, .062 + .030 * abs(math.sin(PI * f * 7)) ** .5 * (1 if j else .6)) for j, f in enumerate(np.linspace(.96, .002, 43))]; P.append([(r * math.cos(a), r * math.sin(a), z) for r, z in row]); UV.append([(r * math.cos(a) + 2, r * math.sin(a) + 2) for r, z in row])
    return slot(sharp(surface('mat', P, 'cloth_sea', closeu=True, uv=UV, fix=False), 60), 'fabric', 'Mat')
