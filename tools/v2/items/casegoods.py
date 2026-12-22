"""Casegoods for the owner catalog: beds, nightstands, dressers, tables, shelves, desks. All designs are our own.
ITEMS[id]() builds one piece and returns its objects (feet, front = -y, origin = centre of the footprint on the floor).
Everything below is written in INCHES; out() turns it into feet. META holds the catalog facts, so tops and seats sit next to the geometry:
    python3 tools/v2/items/casegoods.py --json      writes casegoods.json (sizes measured from the built model)
Bed covers and pillows are cloth simulations cached in casegoods_soft.npz; delete a key there (or the file) to run it again."""
import bpy, bmesh, math, os, sys, json, zlib
import numpy as np
from mathutils import Vector, Matrix, noise
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import kit as K
_mats = os.path.join(HERE, 'casegoods_materials.json')
if os.path.exists(_mats):
    for _k, _v in json.load(open(_mats)).items(): K.MATS.setdefault(_k, _v)
PI = math.pi; sin, cos = math.sin, math.cos

# ================================================================ parts: points, faces and feet UVs
class Part:
    def __init__(s, V, F, UV): s.V = np.asarray(V, float).reshape(-1, 3); s.F = F; s.UV = UV; s.thr = 40
    def at(s, x=0, y=0, z=0): s.V = s.V + np.array((x, y, z), float); return s
    def rot(s, ax, deg):
        a = math.radians(deg); c, q = cos(a), sin(a)
        R = {'x': [[1, 0, 0], [0, c, -q], [0, q, c]], 'y': [[c, 0, q], [0, 1, 0], [-q, 0, c]], 'z': [[c, -q, 0], [q, c, 0], [0, 0, 1]]}[ax]
        s.V = s.V @ np.array(R).T; return s
    def mir(s, ax=0): s.V = s.V.copy(); s.V[:, ax] *= -1; return s.flip()
    def flip(s): s.F = [f[::-1] for f in s.F]; s.UV = [u[::-1] for u in s.UV]; return s
    def copy(s): p = Part(s.V.copy(), list(s.F), list(s.UV)); p.thr = s.thr; return p
    def bend(s, fn): s.V = np.array([fn(*v) for v in s.V]); return s
    def outward(s):
        v = 0
        for f in s.F:
            a = s.V[f[0]]
            for i in range(1, len(f) - 1): v += np.dot(a, np.cross(s.V[f[i]], s.V[f[i + 1]]))
        return s.flip() if v < 0 else s
def cat(*ps):
    V, F, UV, n = [], [], [], 0
    for p in ps: V.append(p.V); F += [tuple(i + n for i in f) for f in p.F]; UV += p.UV; n += len(p.V)
    return Part(np.concatenate(V), F, UV)
def jit(*a): return (zlib.crc32(repr([round(float(q), 2) for q in a]).encode()) % 1000) / 1000 * 1.9

def rbox(x0, x1, y0, y1, z0, z1, r=.06, g='x', j=None, skip=''):
    """Board with eased edges. g: which way the grain runs. skip: faces nobody can see, e.g. '-z+y'."""
    lo, hi = np.array((x0, y0, z0), float), np.array((x1, y1, z1), float); r = min(r, .49 * (hi - lo).min()); G = 'xyz'.index(g); V, F, UV = [], [], []
    j = jit(x0, y0, z0, x1) if j is None else j
    for ax in range(3):
        a, b = (ax + 1) % 3, (ax + 2) % 3
        for s in (-1, 1):
            if '+-'[s < 0] + 'xyz'[ax] in skip: continue
            ca = [lo[a], hi[a]] if r <= 0 else [lo[a], lo[a] + r, hi[a] - r, hi[a]]; cb = [lo[b], hi[b]] if r <= 0 else [lo[b], lo[b] + r, hi[b] - r, hi[b]]; n0, m = len(V), len(cb)
            for p in ca:
                for q in cb:
                    c = np.zeros(3); c[ax] = hi[ax] if s > 0 else lo[ax]; c[a] = p; c[b] = q
                    if r > 0: inn = np.clip(c, lo + r, hi - r); e = c - inn; c = inn + e / np.linalg.norm(e) * r
                    V.append(c)
            for i in range(len(ca) - 1):
                for k in range(m - 1):
                    f = [n0 + i * m + k, n0 + (i + 1) * m + k, n0 + (i + 1) * m + k + 1, n0 + i * m + k + 1]; f = f if s > 0 else f[::-1]
                    if ax != G: o = 3 - ax - G; uv = [(V[t][o] / 12 + j, V[t][G] / 12 + j) for t in f]
                    else: o = [t for t in (2, 1, 0) if t != G]; uv = [(V[t][o[0]] / 12 * 1.3 + j, V[t][o[1]] / 12 * .15 + j) for t in f]
                    F.append(tuple(f)); UV.append(uv)
    return Part(V, F, UV)
def _clean(V, F, UV):
    """Drop repeated corners (poles of a lathe)."""
    f2, u2 = [], []
    for f, u in zip(F, UV):
        k = [i for i in range(len(f)) if np.abs(V[f[i]] - V[f[i - 1]]).max() > 1e-6]
        if len(k) > 2: f2.append(tuple(f[i] for i in k)); u2.append([u[i] for i in k])
    return f2, u2
def grid(P, cu=False, cv=False, uv=None, swap=False, j=0.):
    """Surface from P[i][k]. Texture v runs along k (grain along the second index)."""
    P = np.asarray(P, float); n, m = P.shape[:2]; F, UV = [], []
    if uv is None:
        du = np.linalg.norm(np.diff(P, axis=0, append=P[:1]), axis=2).max(1); dv = np.linalg.norm(np.diff(P, axis=1, append=P[:, :1]), axis=2).max(0)
        a, b = np.concatenate([[0], np.cumsum(du)]) / 12 + j, np.concatenate([[0], np.cumsum(dv)]) / 12 + j; f_ = (lambda i, k: (b[k], a[i])) if swap else (lambda i, k: (a[i], b[k]))
    else: f_ = lambda i, k: tuple(uv[i % n][k % m])
    for i in range(n if cu else n - 1):
        for k in range(m if cv else m - 1):
            q = [(i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1)]; F.append(tuple((s % n) * m + t % m for s, t in q)); UV.append([f_(s, t) for s, t in q])
    V = P.reshape(-1, 3); F, UV = _clean(V, F, UV); return Part(V, F, UV)
def ngon(pts, g='x', j=0., up=None):
    """Flat face through 3D points (planar in z), grain along g."""
    uv = [((p[1] if g == 'x' else p[0]) / 12 + j, (p[0] if g == 'x' else p[1]) / 12 + j) for p in pts]; return Part(pts, [tuple(range(len(pts)))], [uv])
# ---- outlines (counterclockwise plan loops)
def circle(r, n=48, x=0, y=0): return [(x + r * cos(2 * PI * i / n), y + r * sin(2 * PI * i / n)) for i in range(n)]
def rrect(w, d, r, n=6, x=0, y=0):
    r = min(r, w / 2 - 1e-3, d / 2 - 1e-3); o = []
    for cx, cy, a in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180), (w / 2 - r, -d / 2 + r, 270)): o += [(x + cx + r * cos(math.radians(a + 90 * i / n)), y + cy + r * sin(math.radians(a + 90 * i / n))) for i in range(n + 1)]
    return o
def superell(w, d, p=2.6, n=64):
    o = []
    for i in range(n): a = 2 * PI * i / n; c, s = cos(a), sin(a); o.append((w / 2 * math.copysign(abs(c) ** (2 / p), c), d / 2 * math.copysign(abs(s) ** (2 / p), s)))
    return o
def reeds(r, k, dep=.28, per=5):
    """Round outline made of k upright half-round reeds."""
    return [((r - dep * (1 - abs(sin(PI * i / per)))) * cos(2 * PI * i / (k * per)), (r - dep * (1 - abs(sin(PI * i / per)))) * sin(2 * PI * i / (k * per))) for i in range(k * per)]
def miters(O, closed=True):
    O = np.asarray(O, float); a, b = O - np.roll(O, 1, 0), np.roll(O, -1, 0) - O
    if not closed: a[0] = b[0]; b[-1] = a[-1]
    na, nb = [np.stack([t[:, 1], -t[:, 0]], 1) / (np.linalg.norm(t, axis=1)[:, None] + 1e-9) for t in (a, b)]; m = na + nb; m /= np.linalg.norm(m, axis=1)[:, None] + 1e-9
    return m / np.maximum(.35, (m * nb).sum(1))[:, None]
def edge(z0, z1, rb=.06, rt=.06, n=2):
    """Side profile of a slab: eased bottom and top. Pairs of (out, z)."""
    p = [(-rb + rb * sin(t), z0 + rb - rb * cos(t)) for t in np.linspace(0, PI / 2, n + 1)] if rb else [(0, z0)]
    return p + ([(-rt + rt * cos(t), z1 - rt + rt * sin(t)) for t in np.linspace(0, PI / 2, n + 1)] if rt else [(0, z1)])
def slab(O, prof, g='x', side='h', j=None, caps='tb'):
    """Solid with plan outline O and side profile prof (bottom to top). side: grain on the edge, h = round it, v = upright."""
    O = np.asarray(O, float); M = miters(O); j = jit(*O[0], prof[0][1]) if j is None else j; n = len(O)
    R = np.array([[(*(O[i] + M[i] * o), z) for o, z in prof] for i in range(n)]); ps = [grid(R, cu=True, swap=side == 'h', j=j)]
    if 't' in caps: ps.append(ngon(R[:, -1], g, j))
    if 'b' in caps: ps.append(ngon(R[::-1, 0], g, j))
    return cat(*ps).outward() if caps == 'tb' else cat(*ps)
def lathe(pts, n=32, g='v', j=0.):
    P = [[(r * cos(2 * PI * i / n), r * sin(2 * PI * i / n), z) for r, z in pts] for i in range(n)]; p = grid(P, cu=True, swap=g == 'h', j=j); return p.outward() if pts[0][0] < .01 and pts[-1][0] < .01 else p
def spl(pts, k=5):
    p = [np.array(q, float) for q in pts]; p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; o = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, k, endpoint=False): o.append(.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t * t + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    return [tuple(q) for q in o + [p[-2]]]
def turned(pts, n=24, k=4): return lathe([(max(0, r), z) for r, z in spl(pts, k)], n)
def prism(O, y0, y1, r=.06, g='x', j=0.):
    """Front-view outline [(x, z)] pushed back from y0 to y1, eased edges. Concave shapes are fine."""
    p = slab(O, [(o, z) for o, z in edge(0, y1 - y0, r, r)], 'x' if g == 'x' else 'y', 'h', j); p.V = np.stack([p.V[:, 0], y1 - p.V[:, 2], p.V[:, 1]], 1); return p.outward()
def ring_ext(Oo, Oi, y0, y1, r=.06, j=0.):
    """Bent-wood loop: outer and inner front outlines with the same point count, depth y0..y1; grain follows the loop."""
    n = len(Oo); a, b = np.asarray(Oo, float), np.asarray(Oi, float); d = b - a; d /= np.linalg.norm(d, axis=1)[:, None]
    P = [[(a[i][0] + d[i][0] * r, y0, a[i][1] + d[i][1] * r), (b[i][0] - d[i][0] * r, y0, b[i][1] - d[i][1] * r), (b[i][0], y0 + r, b[i][1]), (b[i][0], y1, b[i][1]), (a[i][0], y1, a[i][1]), (a[i][0], y0 + r, a[i][1])] for i in range(n)]
    return grid(P, cu=True, cv=True, swap=True, j=j).outward()
def stick(p, q, s0, s1=None, r=None, n=None, g=0, up=(0, 1, 0), bow=None, steps=1):
    """Tapered leg or rail from p to q. s = diameter (round) or (width, depth) with corner radius r. bow(t) -> sideways offset (x, y, z)."""
    p, q = Vector(p), Vector(q); s1 = s0 if s1 is None else s1; d = (q - p).normalized(); u = Vector(up).cross(d)
    u = (u if u.length > .01 else Vector((1, 0, 0)).cross(d)).normalized(); w = d.cross(u); T = np.linspace(0, 1, steps + 1); rings = []
    def sec(t):
        if not isinstance(s0, tuple): return circle((s0 + (s1 - s0) * t) / 2, n or 14)
        a, b = s0[0] + (s1[0] - s0[0]) * t, s0[1] + (s1[1] - s0[1]) * t; return rrect(a, b, min(r or .15, a / 2.01, b / 2.01), n or 2)
    for t in T:
        c = p + (q - p) * t + (Vector(bow(t)) if bow else Vector()); rings.append([tuple(c + u * x + w * y) for x, y in sec(t)])
    P = np.array(rings).transpose(1, 0, 2); j = jit(*p, *q); return cat(grid(P, cu=True, j=j), Part(P[::-1, 0], [tuple(range(len(P)))], [[(a[0] / 12, a[1] / 80) for a in P[::-1, 0]]]), Part(P[:, -1], [tuple(range(len(P)))], [[(a[0] / 12, a[1] / 80) for a in P[:, -1]]])).outward()
def tube(pts, r, n=8, cyclic=False, caps=True):
    P = [Vector(p) for p in pts]; m = len(P); T = [((P[(i + 1) % m] if cyclic or i < m - 1 else P[i]) - (P[i - 1] if cyclic or i > 0 else P[i])).normalized() for i in range(m)]
    u = T[0].orthogonal().normalized(); R = []
    for i in range(m):
        if i: u = (T[i - 1].rotation_difference(T[i])) @ u
        w = T[i].cross(u); R.append([tuple(P[i] + (u * cos(2 * PI * k / n) + w * sin(2 * PI * k / n)) * r) for k in range(n)])
    P2 = np.array(R).transpose(1, 0, 2); g = grid(P2, cu=True, cv=cyclic)
    if caps and not cyclic: g = cat(g, Part(P2[::-1, 0], [tuple(range(n))], [[(0, 0)] * n]), Part(P2[:, -1], [tuple(range(n))], [[(0, 0)] * n]))
    return g.outward()
def path(pts, rad, n=5):
    """Polyline with rounded corners."""
    P = [Vector(p) for p in pts]; o = [P[0]]
    for i in range(1, len(P) - 1):
        a, b = (P[i - 1] - P[i]), (P[i + 1] - P[i]); h = a.angle(b) / 2; L = min(rad / math.tan(h), a.length * .49, b.length * .49); A, B = P[i] + a.normalized() * L, P[i] + b.normalized() * L
        for k in range(n + 1): t = k / n; o.append(A.lerp(P[i], t).lerp(P[i].lerp(B, t), t))
    return o + [P[-1]]
def soft(w, d, h, r=1.2, puff=(0, 0, 0), n=(10, 10, 4), wob=.12, seed=0, shape=None):
    """Upholstered block, centred on x and y, base at z = 0: round edges, crowned faces, slight unevenness."""
    half = np.array((w, d, h), float) / 2; r = min(r, *(half * .98)); V, F, UV = [], [], []
    T = lambda i, k: math.copysign(abs(i / k * 2 - 1) ** .72, i / k * 2 - 1) if k > 3 else i / k * 2 - 1
    for ax in range(3):
        a, b = (ax + 1) % 3, (ax + 2) % 3
        for s in (-1, 1):
            n0 = len(V); m = n[b] + 1
            for i in range(n[a] + 1):
                for k in range(m):
                    c = np.zeros(3); c[ax] = s; c[a] = T(i, n[a]); c[b] = T(k, n[b]); p = c * half; inn = np.clip(p, r - half, half - r); e = p - inn; L = np.linalg.norm(e); q = inn + e / L * r if L > 1e-6 else p.copy()
                    for t in range(3):
                        if puff[t]: q[t] += c[t] * puff[t] * (1 - abs(c[(t + 1) % 3]) ** 2.4) * (1 - abs(c[(t + 2) % 3]) ** 2.4)
                    if wob: v = Vector(q / 7) + Vector((seed * 7.3, seed * 3.1, seed)); q += np.array([noise.noise(v), noise.noise(v + Vector((9, 0, 0))), noise.noise(v + Vector((0, 9, 0)))]) * wob
                    q[2] += h / 2; V.append(np.array(shape(q)) if shape else q)
            for i in range(n[a]):
                for k in range(n[b]):
                    f = [n0 + i * m + k, n0 + (i + 1) * m + k, n0 + (i + 1) * m + k + 1, n0 + i * m + k + 1]; f = f if s > 0 else f[::-1]; F.append(tuple(f)); UV.append([(V[t][a] / 12, V[t][b] / 12) if ax != 0 else (V[t][1] / 12, V[t][2] / 12) for t in f])
    p = Part(V, F, UV); p.thr = 80; return p
def cane(x0, x1, z0, z1, y, pitch=.62, sw=.13, both=False, hole=None):
    """Woven cane: two upright and two level strands per cell plus both diagonals, as flat ribbons. hole(x, z) -> keep?"""
    ps = []; W, H = x1 - x0, z1 - z0; nx, nz = max(2, round(W / pitch)), max(2, round(H / pitch)); px, pz = W / nx, H / nz
    def rib(a, b, w, yy):
        a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d)
        if L < pitch * .6: return
        if hole:
            t = [s for s in np.linspace(0, 1, int(L / pitch * 3) + 2) if hole(*(a + d * s))]
            if len(t) < 2: return
            a, b = a + d * t[0], a + d * t[-1]
        o = np.array((-d[1], d[0])) / L * w / 2; q = [a - o, b - o, b + o, a + o]; ps.append(Part([(t[0], yy, t[1]) for t in q], [(0, 1, 2, 3)], [[(t[0] / 12, t[1] / 12) for t in q]]))
        if both: ps.append(Part([(t[0], yy + .1, t[1]) for t in q], [(3, 2, 1, 0)], [[(t[0] / 12, t[1] / 12) for t in q[::-1]]]))
    for i in range(nx + 1):
        for e in (-.14, .14): rib((x0 + i * px + e * px, z0), (x0 + i * px + e * px, z1), sw * .8, y)
    for i in range(nz + 1):
        for e in (-.14, .14): rib((x0, z0 + i * pz + e * pz), (x1, z0 + i * pz + e * pz), sw * .8, y - .02)
    for s in (1, -1):
        for i in range(-nz, nx + 1):
            c = i + .5; t0, t1 = max(0, -c), min(nz, nx - c)
            if t1 <= t0: continue
            a, b = (c + t0, t0), (c + t1, t1); f = (lambda q: (x0 + q[0] * px, z0 + q[1] * pz)) if s > 0 else (lambda q: (x1 - q[0] * px, z0 + q[1] * pz)); rib(f(a), f(b), sw, y - .04 - .02 * (s < 0))
    r = cat(*ps); nrm = [np.cross(r.V[f[1]] - r.V[f[0]], r.V[f[2]] - r.V[f[0]])[1] for f in r.F]
    for i, f in enumerate(r.F):                                                          # front sheet faces -y, back sheet +y
        back = both and r.V[f[0]][1] > y + .03
        if (nrm[i] > 0) != back: r.F[i] = f[::-1]; r.UV[i] = r.UV[i][::-1]
    return r

# ================================================================ builder: one mesh per slot and material, weighted normals
class Build:
    def __init__(s, ID): s.ID = ID; s.names = {q['slot']: q['n'] for q in META.get(ID, {}).get('slots', [])}; s.g = {}; s.tops = []; s.seats = []
    def __call__(s, p, mat, slot=''): s.g.setdefault((slot, mat, p.thr), []).append(p); return s
    def top(s, x, y, w, d, h): s.tops.append((x, y, w, d, h))
    def seat(s, x, y, w, d, h, rot=0): s.seats.append((x, y, w, d, h, rot))
    def out(s):
        """Meshes in feet, centred on the footprint. Also leaves the measured size in s.size (inches)."""
        A = np.concatenate([p.V for ps in s.g.values() for p in ps]); lo, hi = A.min(0), A.max(0); c = np.array(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 0)); s.size = hi - lo; s.size[2] = hi[2]; s.c = c; obs = []
        for (slot, mat, thr), ps in s.g.items():
            Vs, Fs, UVs, Ns, n = [], [], [], [], 0
            for p in ps: Ns.append(normals(p)); Vs.append((p.V - c) / 12); Fs += [tuple(i + n for i in f) for f in p.F]; UVs += [q for u in p.UV for q in u]; n += len(p.V)
            nm = f'{s.ID}_{slot or "fix"}_{mat}'; me = bpy.data.meshes.new(nm); me.from_pydata(np.concatenate(Vs).tolist(), [], Fs); ul = me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv', np.asarray(UVs, 'f').ravel())
            me.shade_smooth(); me.normals_split_custom_set(np.concatenate(Ns).tolist()); me.materials.append(K.M(mat)); o = K.link(bpy.data.objects.new(nm, me)); o['slot'] = slot; o['l'] = s.names.get(slot, ''); o['sharp'] = float(min(thr, 175) if thr != 40 else 38); o['g'] = 'furn'; o['c'] = ''; obs.append(o)
        return obs
def normals(p):
    """Area-weighted corner normals; edges sharper than p.thr stay crisp. Big flat faces stay flat next to small eased edges."""
    V = p.V; fn = np.zeros((len(p.F), 3)); fid, vid = [], []
    for i, f in enumerate(p.F):
        q = V[list(f)]; fn[i] = np.cross(q, np.roll(q, -1, 0)).sum(0); fid += [i] * len(f); vid += f
    fid, vid = np.array(fid), np.array(vid); _, w = np.unique(np.round(V, 4), axis=0, return_inverse=True); w = w.ravel()[vid]; un = fn / (np.linalg.norm(fn, axis=1)[:, None] + 1e-12)
    o = np.argsort(w, kind='stable'); ws = w[o]; st = np.flatnonzero(np.r_[True, ws[1:] != ws[:-1]]); cnt = np.diff(np.r_[st, len(ws)]); L = np.repeat(np.arange(len(ws)), np.repeat(cnt, cnt)); base = np.repeat(np.repeat(st, cnt), np.repeat(cnt, cnt)); R = base + np.arange(len(L)) - np.repeat(np.r_[0, np.cumsum(np.repeat(cnt, cnt))[:-1]], np.repeat(cnt, cnt))
    a, b = fid[o][L], fid[o][R]; keep = (un[a] * un[b]).sum(1) > cos(math.radians(p.thr)); out = np.zeros((len(ws), 3)); np.add.at(out, L[keep], fn[b[keep]]); res = np.zeros_like(out); res[o] = out; ln = np.linalg.norm(res, axis=1)
    bad = ln < 1e-9; res[bad] = un[fid[bad]]; ln[bad] = 1; return res / ln[:, None]

# ================================================================ cloth (metres inside, cached)
SOFT_F = os.path.join(HERE, 'casegoods_soft.npz'); SOFT = dict(np.load(SOFT_F)) if os.path.exists(SOFT_F) else {}
def _cloth(verts, faces, frames, pressure=0, shrink=0, colliders=(), mass=.3, tension=15, bend=.5, grav=1):
    sc = bpy.context.scene; col = sc.collection; me = bpy.data.meshes.new('sim'); me.from_pydata([tuple(v) for v in verts], [], faces); me.update(); o = bpy.data.objects.new('sim', me); col.objects.link(o); extra = []
    for lo, hi in colliders:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts: v.co = Vector([lo[k] + (v.co[k] + .5) * (hi[k] - lo[k]) for k in range(3)])
        if hi[2] > .1: K.bevel_bm(bm, min(.045, .3 * min(hi[k] - lo[k] for k in range(3))), 3)
        m2 = bpy.data.meshes.new('col'); bm.to_mesh(m2); bm.free(); c = bpy.data.objects.new('col', m2); col.objects.link(c); extra.append(c); c.modifiers.new('C', 'COLLISION'); c.collision.thickness_outer = .012; c.collision.cloth_friction = 25
    m = o.modifiers.new('Cloth', 'CLOTH'); s = m.settings; s.quality = 8; s.mass = mass; s.tension_stiffness = s.compression_stiffness = tension; s.shear_stiffness = tension / 2; s.bending_stiffness = bend; s.effector_weights.gravity = grav; s.shrink_min = shrink; s.air_damping = 2
    if pressure: s.use_pressure = True; s.uniform_pressure_force = pressure
    m.collision_settings.use_collision = bool(colliders); m.collision_settings.distance_min = .008; m.point_cache.frame_end = frames; f0 = sc.frame_current
    for f in range(1, frames + 1): sc.frame_set(f)
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); em = ev.to_mesh(); out = np.array([tuple(v.co) for v in em.vertices]); ev.to_mesh_clear()
    for q in [o] + extra: bpy.data.objects.remove(q)
    sc.frame_set(f0); return out
def cached(key, fn):
    if key not in SOFT:
        print('   cloth', key, flush=True); SOFT[key] = fn().astype(np.float32); old = dict(np.load(SOFT_F)) if os.path.exists(SOFT_F) else {}; old[key] = SOFT[key]; np.savez_compressed(SOFT_F, **old)
    return SOFT[key].astype(float)
PN = 16
def pillow(w, d, t, kind=0):
    """Stuffed pillow lying flat, centred, inches. Corners pull in and the seam puckers (simulated)."""
    asp = 'sq' if w / d < 1.2 else 'std' if w / d < 1.6 else 'long'; g = PN + 1; ids, k, F = {}, 0, []
    for s in (1, -1):
        for i in range(g):
            for j in range(g):
                if s < 0 and (i in (0, PN) or j in (0, PN)): ids[s, i, j] = ids[1, i, j]
                else: ids[s, i, j] = k; k += 1
    for s in (1, -1):
        for i in range(PN):
            for j in range(PN): q = [ids[s, i, j], ids[s, i + 1, j], ids[s, i + 1, j + 1], ids[s, i, j + 1]]; F.append(tuple(q if s > 0 else q[::-1]))
    def run():
        W, D = {'sq': (.5, .5), 'std': (.66, .5), 'long': (.9, .5)}[asp]; V = np.zeros((k, 3)); rnd = np.random.default_rng(kind + 5)
        for (s, i, j), a in ids.items(): u, v = i / PN * 2 - 1, j / PN * 2 - 1; V[a] = (u * W / 2, v * D / 2, s * .03 * (1 - u ** 4) * (1 - v ** 4) + rnd.uniform(-.002, .002))
        return _cloth(V, F, 42, pressure=(5.5, 4)[kind], shrink=-.04 * kind, grav=0, tension=12, bend=.15)
    P = cached(f'pillow_{asp}{kind}', run); S = [0, 1, 2, 4, 6, 7, 8, 9, 10, 12, 14, 15, 16]; use, F = {}, []      # ship every other inner row
    for s in (1, -1):
        for i, i2 in zip(S, S[1:]):
            for j, j2 in zip(S, S[1:]): q = [use.setdefault(ids[s, a, b], len(use)) for a, b in ((i, j), (i2, j), (i2, j2), (i, j2))]; F.append(tuple(q if s > 0 else q[::-1]))
    P = P[list(use)]; P = P / np.abs(P).max(0); P[:, :2] *= (1 - .09 * (np.abs(P[:, 0]) * np.abs(P[:, 1])) ** 5)[:, None]; P = P / np.abs(P).max(0) * np.array((w, d, t)) / 2; p = Part(P, F, [[(P[i][0] / 12, P[i][1] / 12) for i in f] for f in F]); p.thr = 180; return p
def stand(p, x, y, z, lean=25, turn=0, roll=0): return p.rot('z', roll).rot('x', 90 - lean).rot('z', turn).at(x, y, z)
DN = (64, 56); DV = (48, 42)      # simulated grid, and the lighter one that ships
def _smooth(A, k):
    for _ in range(k):
        for ax in (0, 1): B = np.concatenate([np.take(A, [0], ax), A, np.take(A, [-1], ax)], ax); n = A.shape[ax]; A = (np.take(B, range(n), ax) + 2 * A + np.take(B, range(2, n + 2), ax)) / 4
    return A
class Cover:
    """A duvet dropped on a mattress. mat = (width, length), foot at y = 0, head +y; z of the mattress top; boxes = other things it lands on."""
    def __init__(s, key, bw, bl, zt, mz, side, foot, reach, boxes=(), puff=1., bend=2.2, stitch=None):
        m = .0254; nx, ny = DN; W, L = (bw + 2 * side) * m, (reach + foot) * m
        def run():
            V = []; sd = zlib.crc32(key.encode()) % 97
            for i in range(nx + 1):
                for j in range(ny + 1): x, y = (i / nx - .5) * W, -foot * m + j / ny * L; V.append((x, y, zt * m + .05 + .022 * noise.noise(Vector((x * 5, y * 5, sd)))))
            F = [(i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1) for i in range(nx) for j in range(ny)]
            return _cloth(V, F, 75, colliders=[((-bw / 2 * m, 0, mz * m), (bw / 2 * m, bl * m, zt * m)), ((-3, -3, -.2), (3, 3, .012))] + [([q * m for q in b[::2]], [q * m for q in b[1::2]]) for b in boxes], mass=.5, tension=14, bend=bend)
        P = cached(key, run).reshape(nx + 1, ny + 1, 3) / m
        for ax in (0, 1): n0 = P.shape[ax] - 1; t = np.linspace(0, n0, DV[ax] + 1); i = np.minimum(n0 - 1, t.astype(int)); f = (t - i).reshape((-1, 1, 1) if ax == 0 else (1, -1, 1)); P = np.take(P, i, ax) * (1 - f) + np.take(P, i + 1, ax) * f
        nx, ny = DV
        N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9; s.Ns = _smooth(N, 4); s.Ns /= np.linalg.norm(s.Ns, axis=2, keepdims=True)
        z = np.zeros((1, ny + 1)); U = np.concatenate([z, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), axis=0)]); Vv = np.concatenate([np.zeros((nx + 1, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), axis=1)], axis=1); lo = np.zeros_like(U); Uc = U - U[nx // 2]; sd = zlib.crc32(key.encode()) % 53
        for i in range(nx + 1):
            for j in range(ny + 1):
                a, b = U[i, j] / 12 + sd * 3.7, Vv[i, j] / 12 + sd * 1.3; q = .6 + 1.0 * noise.noise(Vector((a * .95, b * .8, 3))) - .9 * max(0, 1 - 4.5 * abs(noise.noise(Vector((a * .75 + .5 * b, b * .55 - .3 * a, 8))))) + .3 * noise.noise(Vector((a * 2.6 + b, b * 1.5, 5)))
                q *= puff
                if stitch: e = [min(1, abs(((t + c / 2) % c) - c / 2) / 1.6) for t, c in zip((Uc[i, j], Vv[i, j]), stitch) if c]; q = q * .35 + .75 * (min(e) ** .5) * puff + .1
                e = min(i, nx - i, j) ; lo[i, j] = max(-.1, q) * min(1, .35 + .33 * e) + .35
        s.P = P + N * lo[..., None]; s.P[..., 2] = np.maximum(s.P[..., 2], .5)
        X = max([bw / 2] + [b_[1] for b_ in boxes]) + 1.3; Y = min([0] + [b_[2] for b_ in boxes]) - 1.3; soft_ = lambda e: np.where(e > 0, 1.2 * np.tanh(e / 2.5), e)   # hanging corners stay close to the frame
        s.P[..., 0] = np.sign(s.P[..., 0]) * (X + soft_(np.abs(s.P[..., 0]) - X)); s.P[..., 1] = Y - soft_(Y - s.P[..., 1]); s.uv = np.stack([U, Vv], 2) / 12; s.ny = ny; s.th = 1.0
    def _hem(s, P, uv, ins):
        """Turn the four sides under so the edge shows its thickness."""
        n, m = P.shape[:2]; Q = np.zeros((n + 4, m + 4, 3)); T = np.zeros((n + 4, m + 4, 2)); I = np.clip(np.arange(n + 4) - 2, 0, n - 1); J = np.clip(np.arange(m + 4) - 2, 0, m - 1); Q[:] = P[np.ix_(I, J)]; T[:] = uv[np.ix_(I, J)]; Ns = s.Nb[np.ix_(I, J)]
        for r, (dn, inn) in {0: (1.0, 1.3), 1: (.55, -.12)}.items():
            for ax, side in ((0, 0), (0, 1), (1, 0), (1, 1)):
                k = r if not side else (n if ax == 0 else m) + 3 - r; sl = (k, slice(None)) if ax == 0 else (slice(None), k); o = 2 if not side else -3; o2 = o + (1 if not side else -1); a = (o, slice(None)) if ax == 0 else (slice(None), o); a2 = (o2, slice(None)) if ax == 0 else (slice(None), o2)
                d = Q[a2] - Q[a]; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; Q[sl] = Q[sl] + d * ins * inn - Ns[sl] * ins * dn
        return Q, T
    def duvet(s, thick=1.0): s.Nb = s.Ns; Q, T = s._hem(s.P, s.uv, thick); Q[..., 2] = np.maximum(Q[..., 2], .1); p = grid(Q, uv=T); p.thr = 75; return p
    def band(s, j0, j1, lift, thick=.5, tuck=False, wob=.25, seed=1):
        """A strip lying over the cover, following it: a turned-back sheet or a folded throw. j counts rows from the foot."""
        q = s.ny / DN[1]; j0, j1 = round(j0 * q), round(j1 * q) + (j1 > DN[1]); P = s.P[:, j0:j1].copy(); N = s.Ns[:, j0:j1]; h = np.array([[lift + wob * noise.noise(Vector((i * .23, j * .3, seed * 5))) for j in range(P.shape[1])] for i in range(P.shape[0])]); P = P + N * h[..., None]; P[..., 2] = np.maximum(P[..., 2], thick + .2); s.Nb = N; Q, T = s._hem(P, s.uv[:, j0:j1], thick); p = grid(Q, uv=T); p.thr = 75; return p
def mattress(bw, bl, z0, z1): return cat(soft(bw, bl, z1 - z0, 2.2, n=(8, 8, 3), wob=0).at(0, bl / 2, z0), tube([(x, y, z1 - .5) for x, y in rrect(bw - .3, bl - .3, 2.2, 3, 0, bl / 2)], .22, 5, True), tube([(x, y, z0 + .6) for x, y in rrect(bw - .3, bl - .3, 2.2, 3, 0, bl / 2)], .22, 5, True))
def dress(b, cv, bw, bl, zt, mz, ps, throw=None, fold=9, accent=None, sheet='bedding_white', cover='bedding_white', acc='bed_clay'):
    """The usual made bed: mattress, cover, turned-back sheet, sleeping pillows ps, optional throw and accent pillow."""
    b(mattress(bw, bl, mz, zt), sheet, 'sheets'); b(cv.duvet(), cover, 'bedding')
    if fold: b(cv.band(DN[1] - fold, DN[1] + 1, .75, .45, seed=3), sheet, 'sheets')
    for p in ps: b(p, sheet, 'sheets')
    if throw: b(cv.band(*throw, 1.0, .6, wob=.35), acc, 'accent')
    for p in accent or []: b(p, acc, 'accent')

# ================================================================ joinery helpers
def fronts(b, cells, y, mat, slot='wood', g='x', gap=.12, t=.75, r=.05, j=.3, inset=0):
    """Drawer and door fronts with a real gap between them; the grain runs on from one to the next."""
    for x0, x1, z0, z1 in cells: b(rbox(x0 + gap / 2, x1 - gap / 2, y + inset, y + inset + t, z0 + gap / 2, z1 - gap / 2, r, g, j, skip='+y'), mat, slot)
def dark(b, x0, x1, z0, z1, y): b(Part([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2, 3)], [[(0, 0)] * 4]), 'gap_dark')
def case(b, W, D, z0, z1, mat, slot='wood', t=.8, r=.06, back=True, top=True, setback=0):
    """Cabinet box, front edge at -D/2. Top runs over the sides, back panel let in."""
    zt = z1 - t if top else z1; x = W / 2
    for s in (-1, 1): b(rbox(*sorted((s * x, s * (x - t))), -D / 2 + setback, D / 2, z0, zt, r, 'z'), mat, slot)
    if top: b(rbox(-x, x, -D / 2, D / 2, zt, z1, r, 'x'), mat, slot)
    b(rbox(-x + t, x - t, -D / 2 + setback, D / 2 - .4, z0, z0 + t, .03, 'x'), mat, slot)
    if back: b(rbox(-x + t, x - t, D / 2 - .65, D / 2 - .4, z0 + t, zt, 0, 'z'), mat, slot)
def knob(r=.6, L=1.1): return lathe([(0, 0), (.32 * r, 0), (.3 * r, L * .45), (.55 * r, L * .55), (r * .95, L * .7), (r, L * .82), (r * .85, L * .97), (0, L)], 16).rot('x', 90)
def pull(L, r=.17, off=1.1): return cat(tube(path([(-L / 2, 0, 0), (-L / 2, -off, 0), (L / 2, -off, 0), (L / 2, 0, 0)], .35, 3), r, 8), *[lathe([(0, 0), (r * 1.9, 0), (r * 1.9, .12), (0, .12)], 10).rot('x', 90).at(s * L / 2) for s in (-1, 1)])
def foot_pad(x, y, r=.45): return lathe([(0, 0), (r, 0), (r, .18), (0, .18)], 10).at(x, y, 0)
def book(t, h, d, lean=0):
    """Upright book, spine to the front (-y), standing at x = 0..t. Returns (cover, pages)."""
    c = .09; sp = [(t / 2 - t / 2 * cos(a), -.16 * sin(a) * min(1, t)) for a in np.linspace(0, PI, 5)]; O = sp + [(t, d), (t - c, d), (t - c, .3), (c, .3), (c, d), (0, d)]
    cov = slab([(x, y) for x, y in O], [(0, 0), (0, h)], 'y', 'v', 0.); pg = rbox(c, t - c, .25, d - .18, .12, h - .12, 0, skip='-y-z-x+x'); return cov.rot('y', lean), pg.rot('y', lean)
BOOKS = ['book_red', 'leaf_dark', 'book_navy', 'book_ochre', 'paper']
def shelf_books(b, x0, x1, y, z, hmax, d, rnd, dens=1.0):
    """Fill a run with upright books; the last one may lean."""
    x = x0; last = -1
    while True:
        t = rnd.uniform(.6, 1.9); h = min(hmax - .4, rnd.choice([7.4, 8.2, 8.6, 9.3, 9.6, 10.4]) + rnd.uniform(-.15, .15)); dd = min(d, h * .7)
        if x + t > x1: break
        k = int(rnd.integers(len(BOOKS))); k = (k + 1) % len(BOOKS) if k == last else k; last = k; c, p = book(t, h, dd); yy = y + rnd.uniform(0, .5); b(c.at(x, yy, z), BOOKS[k]); b(p.at(x, yy, z), 'paper')
        if t > .9:
            for zz in (h * .82, h * .18): b(rbox(x + .06, x + t - .06, yy - .19 * min(1, t), yy, z + zz, z + zz + .1, 0, skip='+y-z+z'), 'brass' if k != 4 else 'book_navy')
        x += t + .03
    return x
def stack(b, x, y, z, n, rnd):
    for i in range(n):
        w, d, t = rnd.uniform(8, 10.5), rnd.uniform(6, 7.5), rnd.uniform(.7, 1.5); c, p = book(t, w, d); k = BOOKS[int(rnd.integers(len(BOOKS)))]; a = rnd.uniform(-6, 6)
        for q, m in ((c, k), (p, 'paper')): b(q.rot('y', 90).at(-w / 2, 0, t).rot('z', a).at(x, y, z), m)
        z += t + .02
    return z
def bottle(h, r, neck=.42): return lathe(spl([(0, 0), (r * .93, 0), (r, .25), (r, h * .55), (r * .92, h * .63), (neck * r + .1, h * .74), (neck * r, h * .82), (neck * r, h * .97), (neck * r + .12, h * .98), (neck * r + .1, h), (0, h)], 2), 26)

# ================================================================ the pieces
ITEMS, META = {}, {}
def item(ID, **meta):
    def deco(fn):
        def run():
            b = Build(ID); fn(b); obs = b.out(); run.b = b; return obs
        ITEMS[ID] = run; META[ID] = meta; return run
    return deco
WOODS = [['wood_oak', 'Natural oak'], ['wood_walnut', 'Walnut'], ['wood_dark', 'Dark stain'], ['lac_white', 'White paint']]
def woods(first): return [w for w in WOODS if w[0] == first] + [w for w in WOODS if w[0] != first]
LACS = dict(lac_white='Warm white', lac_tomato='Tomato', lac_mustard='Mustard', lac_sage='Sage', lac_forest='Forest green', lac_navy='Navy', lac_plum='Plum', lac_butter='Butter', lac_powder='Powder blue', lac_black='Black')
def lacs(*k): return [[q, LACS[q]] for q in k]
VELV = dict(velvet_emerald='Emerald velvet', velvet_rust='Rust velvet', velvet_ink='Ink blue velvet', velvet_rose='Dusty rose velvet', velvet_ochre='Ochre velvet', fabric_cream='Cream linen', fabric_gray='Gray linen', fabric_charcoal='Charcoal linen', fabric_taupe='Taupe linen')
def velv(*k): return [[q, VELV[q]] for q in k]
BEDC = dict(bedding_white='White', bed_oat='Oat', bed_sage='Sage', bed_ink='Ink blue', bed_clay='Clay', bed_blush='Blush', bed_sky='Sky blue', bed_moss='Moss', bed_ochre='Ochre')
def bedc(*k): return [[q, BEDC[q]] for q in k]
def slots(**k): return [dict(slot=a, n=n, opts=o) for a, (n, o) in k.items()]
BEDDING = lambda cover, accent: dict(bedding=('Bed cover', bedc(*cover)), sheets=('Sheets and pillows', bedc('bedding_white', 'bed_oat', 'bed_sky')), accent=('Throw and small pillows', bedc(*accent)))
def two(bw, zt, bl, w=26, d=19, t=7, lean=30, flat=True, gap=1):
    """Two sleeping places: pillows leaning on the headboard, and optionally a second pair in front of them."""
    x = min(bw / 4, w / 2 + gap) if bw > 50 else 0; ps = []
    for s in ((-1, 1) if x else (0,)):
        ps.append(stand(pillow(w, d, t, 1), s * x, bl - 9.2, zt + 8.6, lean, s * 1.5, s * 1.2))
        if flat: ps.append(stand(pillow(w, d, t * .95, 0), s * (x + .4), bl - 15.2, zt + 7.9, lean + 10, s * -2.5, s * -1.5))
    return ps

@item('bed-twin-slat', n='Slatted twin bed', cat='beds', styles=['minimal', 'coastal'], blurb='A light, simple twin with an open slatted headboard. Good for a small room.',
      slots=slots(wood=('Wood', woods('wood_oak')), **BEDDING(('bed_sky', 'bedding_white', 'bed_sage', 'bed_oat'), ('bed_oat', 'bed_ink', 'bed_clay'))), clear={'front': 24, 'side': 24}, price=[200, 450])
def _(b):
    bw, bl, mz, zt = 38, 75, 11.5, 20; W, x, yh, m = bw + 3.2, 19.7, bl + 1.6, 'wood_oak'
    for s in (-1, 1):
        b(stick((s * x, yh, 0), (s * x, yh + 1.6, 38), (1.8, 1.8), (1.5, 1.5), .5, 3, steps=2), m, 'wood'); b(stick((s * x, -.9, 0), (s * x, -.9, 14.5), (1.5, 1.5), (1.8, 1.8), .5, 3), m, 'wood'); b(rbox(*sorted((s * 19.2, s * 20.2)), 0, yh - .8, 7.5, 12.5, .2, 'y'), m, 'wood')
    b(rbox(-x + .8, x - .8, -1.4, -.4, 7.5, 13, .2, 'x'), m, 'wood')
    lean = lambda z: yh + 1.6 * z / 38
    for z0, h in ((35, 2.6), (17.5, 2.6)): b(rbox(-x + .7, x - .7, -.45, .45, 0, h, .25, 'x').rot('x', -2.4).at(0, lean(z0), z0), m, 'wood')
    for i in range(11): b(stick((-16.5 + 3.3 * i, lean(20), 20), (-16.5 + 3.3 * i, lean(35.2), 35.2), (1.5, .5), r=.2), m, 'wood')
    for i in range(9): b(rbox(-19.2, 19.2, 3 + i * 8.6, 6 + i * 8.6, 10.6, 11.4, .1, 'x', skip='-x+x'), m, 'wood')
    cv = Cover('twin', bw, bl, zt, mz, 11, 9, 54, [(-20.2, 20.2, -1.5, bl, 7, 12.5)], .9)
    dress(b, cv, bw, bl, zt, mz, [stand(pillow(26, 19, 7, 1), 0, bl - 8.5, zt + 8.4, 30, 2, 1)], (7, 17), cover='bed_sky', acc='bed_oat', accent=[stand(pillow(17, 11, 5, 0), 1.5, bl - 14.5, zt + 6, 32, -4, 3)])
    b.seat(0, 26, 32, 40, zt + 1.6)

@item('bed-full-spindle', n='Spindle-back full bed', cat='beds', styles=['midcentury'], blurb='A walnut platform on splayed legs with a row of turned spindles at the head.',
      slots=slots(wood=('Wood', woods('wood_walnut')), **BEDDING(('bed_ochre', 'bedding_white', 'bed_oat', 'bed_moss', 'bed_clay'), ('bed_clay', 'bed_ink', 'bed_oat'))), clear={'front': 28, 'side': 24}, price=[400, 1100])
def _(b):
    bw, bl, mz, zt, m = 54, 75, 11, 21, 'wood_walnut'; W, L = 58, 78.5
    b(slab(rrect(W, L, 3.2, 6, 0, bl / 2 + .4), edge(8.2, 11.2, .7, .25, 3), 'x'), m, 'wood')
    for s in (-1, 1):
        for y, e in ((7, -1), (bl - 7, 1)): b(stick((s * (W / 2 - 5), y, 8.6), (s * (W / 2 - 2.6), y + e * 2.6, .1), 2.1, 1.05, n=18), m, 'wood')
    b(stick((0, bl / 2, 8.4), (0, bl / 2, 0), 1.8, 1.4), m, 'wood'); yh = bl + .6; crest = lambda t: 37.5 + 3.2 * (1 - t * t); back = lambda z: yh + (z - 11) * .1
    P = [];                                                                               # crest rail: a gently bowed, crowned board
    for u in np.linspace(-1, 1, 25): x = u * 27.6; z = crest(u); y = back(z) - 1.0 * (1 - u * u); hh = 2.5 - .9 * abs(u) ** 3; P.append([(x, y + a, z + c * hh) for a, c in rrect(1.5, 1, .45, 3)])
    P = np.array(P).transpose(1, 0, 2); b(cat(grid(P, cu=True), ngon(P[:, 0], 'y'), ngon(P[::-1, -1], 'y')).outward(), m, 'wood')
    b(stick((-26.4, back(17.5) - .5, 17.5), (26.4, back(17.5) - .5, 17.5), (2.2, 1.2), r=.4, n=3), m, 'wood')
    for s in (-1, 1): b(stick((s * 26, back(10), 10), (s * 26.2, back(38.4), 38.4), 1.9, 1.3, n=16), m, 'wood')
    for i in range(15):
        u = (i - 7) / 7.6; x = u * 26.2; z1 = crest(x / 27.6) - .6; y0, y1 = back(17.5) - .5, back(z1) - 1.0 * (1 - (x / 27.6) ** 2); H = z1 - 18
        b(turned([(.3, 0), (.34, H * .12), (.5, H * .35), (.42, H * .6), (.3, H * .85), (.28, H)], 10, 2).rot('x', -math.degrees(math.atan2(y1 - y0, H))).at(x, y0, 18), m, 'wood')
    cv = Cover('full', bw, bl, zt, mz, 10.5, 10.5, 54, [(-W / 2, W / 2, -1.9, bl, 8, 11.2)], 1.0)
    dress(b, cv, bw, bl, zt, mz, two(bw, zt, bl, 25, 18), (5, 15), cover='bed_ochre', acc='bed_clay', accent=[stand(pillow(20, 12, 5.5, 0), 0, bl - 20, zt + 6.3, 38, 2, -2)])
    b.seat(0, 26, 46, 40, zt + 1.7)

@item('bed-queen-low', n='Low platform queen bed', cat='beds', styles=['minimal'], blurb='A low floating platform with a plain leaning headboard and a ledge all round.',
      slots=slots(wood=('Wood', woods('wood_oak')), **BEDDING(('bed_oat', 'bedding_white', 'bed_sage', 'bed_ink'), ('bed_oat', 'bed_clay', 'bed_moss'))), clear={'front': 28, 'side': 24}, price=[250, 1200])
def _(b):
    bw, bl, mz, zt, m = 60, 80, 8.2, 18.2, 'wood_oak'; W = 69
    y0, y1 = -4.5, bl + 1.2
    for s in (-1, 1): b(rbox(*sorted((s * (W / 2 - 5.2), s * W / 2)), y0, y1, 5.6, 8, .12, 'y'), m, 'wood')
    b(rbox(-W / 2 + 5.22, W / 2 - 5.22, y0, y0 + 5.2, 5.6, 8, .12, 'x'), m, 'wood'); b(rbox(-W / 2 + 5, W / 2 - 5, 0, bl, 5.8, 7.6, 0, 'x'), m, 'wood')
    b(rbox(-26, 26, 5, bl - 3, 0, 5.8, .05, skip='-z+z'), 'gap_dark')
    b(rbox(-W / 2, W / 2, -.65, .65, 0, 26, .14, 'x').rot('x', -8).at(0, bl + 2.2, 6), m, 'wood')
    for s in (-1, 1): b(rbox(s * 22 - 1, s * 22 + 1, bl + 1.4, bl + 3, 0, 8, .1, 'z'), m, 'wood')
    cv = Cover('queen_low', bw, bl, zt, mz, 8.5, 8.5, 58, [(-W / 2, W / 2, y0, bl, 5, 8)], 1.05)
    dress(b, cv, bw, bl, zt, mz, two(bw, zt, bl, 28, 18.5, 7.5, 34), None, fold=10, cover='bed_oat', accent=[stand(pillow(26, 12, 6, 0), 0, bl - 22.5, zt + 6.3, 40, 1.5, 0)], acc='bed_oat')
    b.seat(0, 27, 52, 44, zt + 1.8)

@item('bed-queen-cane', n='Arched cane queen bed', cat='beds', styles=['coastal', 'midcentury'], blurb='A pale frame with an arched, woven cane headboard and turned feet.',
      slots=slots(wood=('Frame', woods('wood_oak')), cane=('Cane', [['cane_natural', 'Natural cane'], ['cane_white', 'White cane'], ['cane_dark', 'Dark cane']]), **BEDDING(('bedding_white', 'bed_sky', 'bed_sage', 'bed_oat'), ('bed_sky', 'bed_ink', 'bed_ochre'))), clear={'front': 28, 'side': 24}, price=[500, 1600])
def _(b):
    bw, bl, mz, zt, m = 60, 80, 12, 22.5, 'wood_oak'; X, yh = 31.6, bl + 1.4
    top = lambda x: 40 + 10 * math.sqrt(max(0, 1 - (x / X) ** 2)) ** 1.15
    A = [(X * -cos(a), 40 + 10 * sin(a) ** 1.15) for a in np.linspace(0, PI, 41)]; line = [(-X, 9)] + [(-X, 40)] + A[1:-1] + [(X, 40), (X, 9)]; Q = np.array(line)
    def frame(off, w, d, y):                                                              # one bent rail following the arch
        M = miters(Q[::-1], False)[::-1]; R = [[(Q[i][0] + M[i][0] * (o - off), y + e, Q[i][1] + M[i][1] * (o - off)) for o, e in rrect(w, d, .45, 3)] for i in range(len(Q))]
        P = np.array(R).transpose(1, 0, 2); return cat(grid(P, cu=True), ngon(P[:, 0], 'y'), ngon(P[::-1, -1], 'y')).outward()
    b(frame(1.1, 2.2, 1.9, yh), m, 'wood'); b(frame(4.2, .7, .9, yh), m, 'wood')
    for z, h in ((16, 3), (33.5, 1.2)): b(rbox(-X + 2, X - 2, yh - .7, yh + .7, z, z + h, .2, 'x'), m, 'wood')
    for x in (-10.2, 10.2): b(rbox(x - .6, x + .6, yh - .65, yh + .65, 18.8, top(x) - 4.2, .2, 'z'), m, 'wood')
    b(cane(-X + 4.2, X - 4.2, 19, 49, yh, 1.1, .21, False, lambda x, z: z < top(x * 1.02) - 4.3), 'cane_natural', 'cane')
    for s in (-1, 1): b(rbox(*sorted((s * 30.6, s * 31.8)), -.6, yh - .8, 8.5, 14, .3, 'y'), m, 'wood'); b(turned([(1.15, 9), (1.15, 5.4), (.7, 4.8), (1.1, 3.9), (1.0, 2.4), (.6, .5), (.6, 0)][::-1], 18, 3).at(s * 30.6, yh, 0), m, 'wood')
    b(rbox(-31.8, 31.8, -1.8, -.6, 8.5, 14, .3, 'x'), m, 'wood')
    for s in (-1, 1): b(cat(turned([(.6, 0), (.6, .5), (1.05, 2.4), (1.2, 3.9), (.75, 5), (1.2, 5.6), (1.2, 8.6)], 18, 3)).at(s * 30, -.3, 0), m, 'wood')
    cv = Cover('queen_cane', bw, bl, zt, mz, 13, 13, 58, [(-31.8, 31.8, -1.8, bl, 8, 14)], 1.1)
    dress(b, cv, bw, bl, zt, mz, two(bw, zt, bl, 27, 19), (6, 17), cover='bedding_white', acc='bed_sky', accent=[stand(pillow(18, 18, 6.5, 1), s * 11, bl - 21, zt + 8, 36, s * -4, s * 3) for s in (-1, 1)])
    b.seat(0, 27, 52, 42, zt + 1.8)

@item('bed-king-scallop', n='Scalloped velvet king bed', cat='beds', styles=['maximal'], blurb='A tall padded headboard in upright channels, each with a rounded top, on small brass feet.',
      slots=slots(fabric=('Upholstery', velv('velvet_emerald', 'velvet_rust', 'velvet_ink', 'velvet_rose', 'fabric_cream', 'fabric_charcoal')), **BEDDING(('bed_blush', 'bedding_white', 'bed_moss', 'bed_ink', 'bed_clay'), ('bed_clay', 'bed_ochre', 'bed_ink', 'bed_blush'))), clear={'front': 30, 'side': 24}, price=[700, 2400])
def _(b):
    bw, bl, mz, zt, m = 76, 80, 13, 25, 'velvet_emerald'; W = 81; n = 9; cw = W / n
    for i in range(n):
        u = (i - (n - 1) / 2) / ((n - 1) / 2); H = 59 - 15 * u * u - 2.2 * abs(u) ** 6
        def shp(q, H=H): k = max(0, (q[2] - (H - 4 - cw / 2)) / (cw / 2)); q[0] *= math.sqrt(max(.02, 1 - min(.98, k) ** 2)) if k > 0 else 1; return q
        p = soft(cw - .06, 4.6, H - 4, 1.5, (0, .9, .1), (6, 3, 12), .06, i, shp).at((i - (n - 1) / 2) * cw, bl + 3.2, 4); b(p, m, 'fabric')
    b(rbox(-W / 2 + .8, W / 2 - .8, bl + 3.4, bl + 5.2, 5, 40, .3, 'z'), m, 'fabric')
    for s in (-1, 1): b(soft(2.6, bl + 1.5, 9.5, .9, (.12, 0, .1), (3, 14, 4), .05, s + 3).at(s * (bw / 2 + 1.3), bl / 2 - .2, 5), m, 'fabric')
    b(soft(W, 2.6, 9.5, .9, (0, .12, .1), (14, 3, 4), .05, 9).at(0, -1.5, 5), m, 'fabric'); b(rbox(-W / 2 + 2, W / 2 - 2, 0, bl, 5, 7, 0), 'gap_dark')
    for x in (-37, 37):
        for y in (1.2, bl + 1.5): b(lathe([(0, 0), (.75, 0), (.8, .15), (1.25, 4.6), (1.25, 5.2), (0, 5.2)], 18).at(x, y), 'brass')
    b(stick((0, bl / 2, 6), (0, bl / 2, 0), 2), 'gap_dark')
    cv = Cover('king_scallop', bw, bl, zt, mz, 13.5, 13.5, 57, [(-W / 2, W / 2, -2.8, bl, 5, 14.5)], 1.25)
    ps = two(bw, zt, bl, 35, 19, 8, 26); e = [stand(pillow(21, 21, 7.5, 0), s * 12, bl - 21.5, zt + 9.4, 32, s * -5, s * 4) for s in (-1, 1)] + [stand(pillow(24, 12, 6.5, 0), 0, bl - 27.5, zt + 6.4, 38, 1, 2)]
    dress(b, cv, bw, bl, zt, mz, ps, (4, 17), cover='bed_blush', acc='bed_clay', accent=e); b.seat(0, 26, 66, 40, zt + 2)

@item('bed-king-canopy', n='Four-poster king bed', cat='beds', styles=['minimal', 'coastal', 'midcentury'], blurb='Slim square posts and an open frame overhead, with a soft panel to lean on. Needs a ceiling over 8 feet.',
      slots=slots(wood=('Frame', [['wood_walnut', 'Walnut'], ['wood_oak', 'Natural oak'], ['wood_dark', 'Dark stain'], ['black_metal', 'Black metal']]), fabric=('Headboard panel', velv('fabric_cream', 'fabric_gray', 'fabric_taupe', 'velvet_ink', 'velvet_rust')), **BEDDING(('bedding_white', 'bed_oat', 'bed_ink', 'bed_moss', 'bed_clay'), ('bed_moss', 'bed_clay', 'bed_ink', 'bed_oat'))), clear={'front': 30, 'side': 24}, price=[900, 2600])
def _(b):
    bw, bl, mz, zt, m = 76, 80, 12, 24, 'wood_walnut'; X, ya, yb, H = 40, -2.6, bl + 3, 84
    for x in (-X, X):
        for y in (ya, yb): b(stick((x, y, 0), (x, y, H), (1.45, 1.45), (1.9, 1.9), .22, 2, steps=1), m, 'wood')
    for x in (-X, X): b(rbox(x - .7, x + .7, ya + .96, yb - .96, H - 1.7, H - .1, .15, 'y'), m, 'wood'); b(rbox(x - .65, x + .65, ya + .8, yb - .8, 8, 13.5, .2, 'y'), m, 'wood')
    for y in (ya, yb): b(rbox(-X + .96, X - .96, y - .7, y + .7, H - 1.7, H - .1, .15, 'x'), m, 'wood')
    b(rbox(-X + .8, X - .8, ya - .65, ya + .65, 8, 13.5, .2, 'x'), m, 'wood')
    for z, h in ((15, 2), (45.4, 2.2)): b(rbox(-X + .8, X - .8, yb - .65, yb + .65, z, z + h, .2, 'x'), m, 'wood')
    for i in range(3): b(soft(25.7, 2.4, 28.2, .7, (0, .5, 0), (8, 3, 8), .06, i).at((i - 1) * 25.95, yb - .5, 17.1), 'fabric_cream', 'fabric'); 
    for i in range(3): b(tube([((i - 1) * 25.95 + x, yb - 1.55, 31.2 + z) for x, z in rrect(25.2, 27.7, .9, 2)], .14, 5, True), 'fabric_cream', 'fabric')
    for i in range(10): b(rbox(-X + .3, X - .3, 3 + i * 8.2, 6.4 + i * 8.2, 11, 11.8, .1, 'x', skip='-x+x'), m, 'wood')
    cv = Cover('king_canopy', bw, bl, zt, mz, 13, 13, 57, [(-X - .7, X + .7, ya - .7, bl, 8, 13.5)], 1.15)
    dress(b, cv, bw, bl, zt, mz, two(bw, zt, bl, 34, 19, 8, 27), (6, 16), cover='bedding_white', acc='bed_moss', accent=[stand(pillow(32, 13, 6.5, 0), 0, bl - 22.5, zt + 6.8, 38, -1, 0)]); b.seat(0, 26, 66, 40, zt + 2)

@item('bed-king-orbit', n='Wraparound king bed', cat='beds', styles=['retrofuture'], blurb='A low glossy base with round corners. The padded headboard curves forward into a small table on each side.',
      slots=slots(lacquer=('Base', lacs('lac_white', 'lac_black', 'lac_tomato', 'lac_butter', 'lac_powder')), fabric=('Headboard', velv('velvet_rust', 'velvet_ochre', 'velvet_ink', 'velvet_emerald', 'fabric_cream')), **BEDDING(('bed_oat', 'bedding_white', 'bed_ochre', 'bed_clay', 'bed_ink'), ('bed_clay', 'bed_ochre', 'bed_moss', 'bed_oat'))), clear={'front': 30, 'side': 20}, price=[1200, 3200])
def _(b):
    bw, bl, mz, zt, m = 76, 80, 9, 19.5, 'lac_white'; W = 84
    O = rrect(W, 86, 13, 12, 0, 39.5); b(slab(O, [(-7, 3.4), (-4.2, 3.6), (-1.6, 4.4)] + [(o - 0, z) for o, z in edge(4.4, 9.4, 1.6, 1.0, 5)][1:], 'x'), m, 'lacquer'); b(slab(rrect(W - 20, 66, 8, 8, 0, 39.5), edge(0, 3.8, 0, 0)), 'chrome')
    X = 51; r = 13.; yb = bl + 6.2; n = 21                                              # headboard path: from one side table round the head to the other
    pth = path([(-X, bl - 25, 0), (-X, yb, 0), (X, yb, 0), (X, bl - 25, 0)], r, 14); L = np.r_[0, np.cumsum([(pth[i + 1] - pth[i]).length for i in range(len(pth) - 1)])]
    def on(s):
        i = min(len(pth) - 2, max(0, int(np.searchsorted(L, s) - 1))); t = (s - L[i]) / (L[i + 1] - L[i]); d = (pth[i + 1] - pth[i]).normalized(); return pth[i].lerp(pth[i + 1], t), Vector((d.y, -d.x, 0))
    R = []; seg = L[-1] / n
    for i in range(n * 6 + 1):
        s = i / (n * 6) * L[-1]; c, nn = on(min(L[-1] - 1e-3, max(1e-3, s))); k = abs(s / seg - round(s / seg)) * 2; bul = .95 * math.sqrt(max(0, 1 - (1 - k) ** 2)); u = min(1, min(s, L[-1] - s) / 34); H = 21.5 + 12.5 * (u * u * (3 - 2 * u)); ro = []
        for a, z in [(-2.2, 6), (-2.4 - bul * .4, 9), (-2.5 - bul * .5, H * .6)] + [(-.2 + (2.3 + bul * .6) * cos(t), H - 2.6 + (2.6 + bul * .3) * sin(t)) for t in np.linspace(PI, 0, 9)] + [(2.5 + bul, H * .6), (2.4 + bul * .8, 9), (2.2, 6)]: ro.append(tuple(c + nn * a + Vector((0, 0, z))))
        R.append(ro)
    R = np.array(R); g = grid(R, cv=True); g.thr = 70; b(cat(g, Part(R[0], [tuple(range(R.shape[1]))], [[(q[0] / 12, q[2] / 12) for q in R[0]]]), Part(R[-1][::-1], [tuple(range(R.shape[1]))], [[(q[0] / 12, q[2] / 12) for q in R[-1][::-1]]])).outward(), 'velvet_rust', 'fabric')
    for s in (-1, 1):
        b(slab(rrect(13.5, 20, 5, 8, s * (X - 9.4), bl - 12), edge(17.6, 19, .5, .5, 3), 'y'), m, 'lacquer'); b(slab(rrect(9, 15, 4, 8, s * (X - 9.4), bl - 12), edge(5, 17.7, 0, 0)), m, 'lacquer'); b.top(s * (X - 9.4), bl - 12, 12, 18, 19)
    cv = Cover('king_orbit', bw, bl, zt, mz, 9.0, 9.5, 52, [(-W / 2, W / 2, -3.4, bl, 4, 9.4)], 1.1, stitch=(9.5, 0))
    dress(b, cv, bw, bl, zt, mz, two(bw, zt, bl, 34, 19, 8, 30), (5, 16), cover='bed_oat', acc='bed_clay', accent=[stand(pillow(17, 17, 6.5, 1), s * 9.5, bl - 21.5, zt + 7.6, 36, s * -6, s * 4) for s in (-1, 1)]); b.seat(0, 25, 66, 38, zt + 1.8)

# ---------------------------------------------------------------- nightstands
@item('night-walnut-2', n='Two-drawer nightstand', cat='tables', styles=['midcentury'], blurb='A walnut box on splayed legs. The drawer fronts are cut away at the top for your fingers, so there are no handles.',
      slots=slots(wood=('Wood', woods('wood_walnut'))), clear={'front': 18}, price=[100, 550])
def _(b):
    W, D, z0, z1, m = 22, 16.5, 9, 24, 'wood_walnut'; case(b, W, D, z0, z1, m, r=.12); dark(b, -W / 2 + .8, W / 2 - .8, z0 + .8, z1 - .8, -D / 2 + 1.35)
    for a, c in ((9.88, 16.45), (16.6, 23.12)): scoop(b, -W / 2 + .87, W / 2 - .87, a, c, -D / 2 + .15, m)
    for sx in (-1, 1):
        for sy in (-1, 1): b(stick((sx * 8.6, sy * 5.9, 9.1), (sx * 10.2, sy * 7.3, 1.1), 1.5, .95, n=16), m, 'wood'); b(stick((sx * 10.2, sy * 7.3, 1.12), (sx * 10.42, sy * 7.49, 0), .98, .86, n=14), 'brass')
    b.top(0, 0, W - 1, D - 1, z1)
def scoop(b, x0, x1, z0, z1, y, m, w=5.2, dep=1.0, t=.75):
    """Drawer front with a shallow curved cut-out in its top edge."""
    c = (x0 + x1) / 2; O = [(x0, z0), (x1, z0), (x1, z1)] + [(c + w / 2 * cos(a) * (1 if abs(cos(a)) < 1 else 1), z1 - dep * sin(a) ** .8) for a in np.linspace(0, PI, 13)] + [(x0, z1)]; p = prism(O, y, y + t, .04, 'x', .3); b(p, m, 'wood')

@item('night-nook', n='Open-shelf nightstand', cat='tables', styles=['minimal', 'coastal'], blurb='One bent loop of wood with a drawer below and an open shelf for a book above.',
      slots=slots(wood=('Wood', woods('wood_oak')), drawer=('Drawer', [['lac_white', 'Warm white'], ['wood_oak', 'Natural oak'], ['lac_sage', 'Sage'], ['lac_powder', 'Powder blue']])), clear={'front': 18}, price=[90, 350])
def _(b):
    W, D, z0, z1, m = 18, 15.5, 5.6, 21, 'wood_oak'; zc = (z0 + z1) / 2; b(ring_ext(rrect(W, z1 - z0, 2.2, 8, 0, zc), rrect(W - 1.7, z1 - z0 - 1.7, 1.35, 8, 0, zc), -D / 2, D / 2, .1), m, 'wood')
    b(rbox(-W / 2 + .85, W / 2 - .85, -D / 2 + .3, D / 2 - .5, 12.9, 13.6, .05, 'x'), m, 'wood'); b(rbox(-W / 2 + .85, W / 2 - .85, D / 2 - .7, D / 2 - .4, z0 + .86, z1 - .86, 0, 'x'), m, 'wood'); dark(b, -W / 2 + .85, W / 2 - .85, z0 + .86, 12.9, -D / 2 + 1.5)
    b(prism([(-8, 6.6), (8, 6.6), (8, 12.75), (2.2, 12.75), (1.8, 12.1), (-1.8, 12.1), (-2.2, 12.75), (-8, 12.75)], -D / 2 + .35, -D / 2 + 1.1, .05), 'lac_white', 'drawer')
    for sx in (-1, 1):
        b(rbox(sx * 6.6 - .5, sx * 6.6 + .5, -D / 2 + 1.4, D / 2 - 1.4, 4.6, 5.62, .12, 'y'), m, 'wood')
        for sy in (-1, 1): b(stick((sx * 6.6, sy * 5.2, 4.8), (sx * 6.6, sy * 5.2, 0), 1.25, 1.0, n=14), m, 'wood')
    b.top(0, 0, W - 4.4, D - .6, z1); b.top(0, .2, W - 3, D - 2, 13.6)

@item('night-drum', n='Reeded drum nightstand', cat='tables', styles=['maximal', 'retrofuture'], blurb='A round, ribbed cabinet with a stone top and a hidden door. Works as a side table too.',
      slots=slots(lacquer=('Body', lacs('lac_forest', 'lac_tomato', 'lac_plum', 'lac_mustard', 'lac_white', 'lac_powder')), top=('Top', [['quartz', 'White marble look'], ['marble_green', 'Green marble look'], ['travertine', 'Travertine look'], ['lac_black', 'Black gloss']])), clear={'front': 18}, price=[120, 450])
def _(b):
    b(slab(circle(8.6, 48), edge(0, 1.7, 0, .05)), 'brass'); b(slab(reeds(9.4, 38, .55, 4), edge(1.7, 20.3, .15, 0), side='v'), 'lac_forest', 'lacquer'); b(slab(circle(9.75, 56), edge(20.3, 21.6, .2, .45, 3)), 'quartz', 'top')
    b(tube([(.0, -9.62, z) for z in (13, 15.6)], .24, 8), 'brass')
    for z in (13.2, 15.4): b(stick((0, -9.6, z), (0, -9.05, z), .3, n=8), 'brass')
    b.top(0, 0, 13.4, 13.4, 21.6)

# ---------------------------------------------------------------- dressers
@item('dresser-walnut-6', n='Six-drawer walnut dresser', cat='storage', styles=['midcentury'], blurb='A long, low chest with the grain running straight across all six drawers, on a slim open base.',
      slots=slots(wood=('Wood', woods('wood_walnut'))), clear={'front': 36}, price=[350, 1600])
def _(b):
    W, D, z0, z1, m = 63, 19, 8.6, 32, 'wood_walnut'; y = -D / 2; case(b, W, D, z0, z1, m, t=.9, r=.12); dark(b, -W / 2 + .9, W / 2 - .9, z0 + .9, z1 - .9, y + 1.4); b(rbox(-.35, .35, y + .3, y + 1.6, z0 + .9, z1 - .9, 0, 'z', skip='+y-z+z'), m, 'wood')
    for k in range(3):
        a = 9.6 + k * 7.17
        for s in (-1, 1): scoop(b, *sorted((s * .43, s * (W / 2 - 1.0))), a, a + 7.02, y + .2, m, 13, .95)
    for s in (-1, 1):
        for e in (-1, 1): b(stick((s * 26.5, e * 6.6, 8.6), (s * 27.6, e * 7.7, 0), (1.9, 1.3), (1.1, .9), .3, 3), m, 'wood')
        b(rbox(s * 26.6 - .55, s * 26.6 + .55, -6.4, 6.4, 6.9, 8.62, .15, 'y'), m, 'wood')
    for e in (-1, 1): b(rbox(-26.6, 26.6, e * 6.2 - .5, e * 6.2 + .5, 7.3, 8.61, .15, 'x'), m, 'wood')
    b.top(0, 0, W - 1, D - 1, z1)

@item('dresser-cane-6', n='Cane-front dresser', cat='storage', styles=['coastal', 'midcentury'], blurb='Six framed drawers with woven cane panels and small round knobs, on turned legs.',
      slots=slots(wood=('Frame', woods('wood_oak')), cane=('Cane', [['cane_natural', 'Natural cane'], ['cane_white', 'White cane'], ['cane_dark', 'Dark cane']]), metal=('Knobs', [['brass', 'Brass'], ['black_metal', 'Black'], ['nickel', 'Nickel']])), clear={'front': 36}, price=[350, 2000])
def _(b):
    W, D, z0, z1, m = 60, 18.5, 6.5, 34, 'wood_oak'; y = -D / 2; case(b, W, D - .6, z0, z1 - .9, m, t=1.0); b(rbox(-W / 2 - .5, W / 2 + .5, y - .2, D / 2 - .3, z1 - .9, z1, .25, 'x'), m, 'wood'); dark(b, -W / 2 + 1, W / 2 - 1, z0 + 1, z1 - 1.9, y + 1.9)
    b(rbox(-.5, .5, y + .32, y + 1.4, z0 + 1, z1 - 1.9, .04, 'z'), m, 'wood')
    for k in range(3):
        a, c = z0 + 1.06 + k * 8.2, z0 + 9.2 + k * 8.2 - .06
        for s in (-1, 1):
            x0, x1 = sorted((s * .6, s * (W / 2 - 1.1))); yy = y + .3; f = 1.35
            for q in ((x0, x0 + f, a, c, 'z'), (x1 - f, x1, a, c, 'z'), (x0 + f, x1 - f, a, a + f, 'x'), (x0 + f, x1 - f, c - f, c, 'x')): b(rbox(q[0], q[1], yy, yy + .8, q[2], q[3], .05, q[4], skip='+y'), m, 'wood')
            b(rbox(x0 + f, x1 - f, yy + .5, yy + .7, a + f, c - f, 0, skip='+y-x+x-z+z'), 'fabric_taupe'); b(cane(x0 + f, x1 - f, a + f, c - f, yy + .34, .78, .15), 'cane_natural', 'cane')
            for e in (-.32, .32): xk = (x0 + x1) / 2 + e * (x1 - x0); b(rbox(xk - .75, xk + .75, yy + .02, yy + .55, a + f, c - f, .04, 'z', skip='+y-z+z'), m, 'wood'); b(knob(.62, 1.0).at(xk, yy + .04, (a + c) / 2), 'brass', 'metal')
    for sx in (-1, 1):
        for sy in (-1, 1): b(turned([(.55, 0), (.6, .4), (1.0, 2.2), (1.15, 3.6), (.75, 4.6), (1.15, 5.1), (1.2, 6.55)], 16, 3).at(sx * (W / 2 - 2), sy * (D / 2 - 2)), m, 'wood')
    b.top(0, 0, W - 1, D - 1.5, z1)

@item('dresser-tall-5', n='Tall painted chest', cat='storage', styles=['maximal'], blurb='Five deep drawers with reeded fronts and brass balls, a stone top and bun feet. Meant to be seen.',
      slots=slots(lacquer=('Paint', lacs('lac_plum', 'lac_forest', 'lac_tomato', 'lac_navy', 'lac_mustard', 'lac_powder', 'lac_white')), top=('Top', [['marble_green', 'Green marble look'], ['quartz', 'White marble look'], ['lac_black', 'Black gloss']])), clear={'front': 36}, price=[300, 1500])
def _(b):
    W, D, z0, z1, m = 36, 18.5, 4, 48, 'lac_plum'; y = -D / 2; case(b, W, D, z0, z1 - 1.1, m, 'lacquer', t=1.2, r=.15); b(slab(rrect(W + 1.4, D + .9, .6, 4), edge(z1 - 1.1, z1, .15, .4, 3)), 'marble_green', 'top'); dark(b, -W / 2 + 1.2, W / 2 - 1.2, z0 + 1.2, z1 - 2.3, y + 1.6)
    b(rbox(-W / 2 - .35, W / 2 + .35, y - .35, D / 2, z0 + .1, z0 + 1.5, .3), m, 'lacquer'); b(rbox(-W / 2 - .12, W / 2 + .12, y - .12, D / 2 - .1, z0 + 1.5, z0 + 1.75, .05), 'brass')
    zz = z0 + 1.95; H = (z1 - 2.36 - zz) / 5
    for k in range(5):
        a, c = zz + k * H + .07, zz + (k + 1) * H - .07; x0, x1 = -W / 2 + 1.27, W / 2 - 1.27; n = 40
        for q in ((a, a + 1.1), (c - 1.1, c)): b(rbox(x0, x1, y + .1, y + 1.0, q[0], q[1], .12, skip='+y'), m, 'lacquer')
        P = [[(x0 + (x1 - x0) * i / (n * 4), y + .75 - .5 * abs(sin(PI * i / 4)) ** .8, zq) for zq in (a + 1.1, c - 1.1)] for i in range(n * 4 + 1)]; b(grid(P), m, 'lacquer')
        for s in (-1, 1): b(cat(lathe([(0, 0), (.5, 0), (.45, .15), (.2, .25), (.2, .7), (.5, .8), (.82, 1.15), (.85, 1.5), (.6, 1.95), (0, 2.15)], 18).rot('x', 90)).at(s * 9.5, y + .32, (a + c) / 2), 'brass')
    for sx in (-1, 1):
        for sy in (-1, 1): b(turned([(.0, 0), (.9, 0), (1.75, 1.3), (1.75, 2.4), (1.1, 3.6), (1.1, 4.15)], 20, 3).at(sx * (W / 2 - 1.9), sy * (D / 2 - 1.9)), m, 'lacquer')
    b.top(0, 0, W - .5, D - 1, z1)

@item('wardrobe-2', n='Two-door wardrobe', cat='storage', styles=['minimal', 'coastal', 'midcentury'], blurb='A plain tall wardrobe with narrow boards on the doors, long wooden pulls and a deep drawer below.',
      slots=slots(wood=('Wood', woods('wood_oak'))), clear={'front': 30}, price=[250, 1400])
def _(b):
    W, D, z0, z1, m = 46, 23, 3.5, 76, 'wood_oak'; y = -D / 2; case(b, W, D, z0, z1, m, t=1.0, r=.12); b(rbox(-W / 2 + 1.5, W / 2 - 1.5, y + 2, D / 2 - 1, 0, z0, .05), 'gap_dark'); dark(b, -W / 2 + 1, W / 2 - 1, z0 + 1, z1 - 1, y + 1.5); zd = 17
    for s in (-1, 1):                                                                       # each door: five boards with a V groove between them
        x0, x1 = sorted((s * .06, s * (W / 2 - 1.08))); n = 6; w = (x1 - x0) / n
        for i in range(n): b(rbox(x0 + i * w, x0 + (i + 1) * w, y + .2, y + 1.05, zd + .1, z1 - 1.1, .13, 'z', skip='+y'), m, 'wood')
        x = s * 2.0; b(rbox(x - .4, x + .4, y - 1.05, y - .35, 36, 56, .28, 'z'), m, 'wood')
        for z in (38.5, 53.5): b(rbox(x - .28, x + .28, y - .4, y + .25, z - .6, z + .6, .05, 'y'), m, 'wood')
    fronts(b, [(-W / 2 + 1.02, W / 2 - 1.02, z0 + 1.02, zd)], y + .2, m, r=.13); b(rbox(-5, 5, y - 1.05, y - .35, 10.4, 11.2, .28, 'x'), m, 'wood')
    for x in (-3.8, 3.8): b(rbox(x - .6, x + .6, y - .4, y + .25, 10.52, 11.08, .05, 'y'), m, 'wood')
    b.top(0, 0, W - 1, D - 1, z1)

# ---------------------------------------------------------------- dining tables
STONE = [['quartz', 'White marble look'], ['travertine', 'Travertine look'], ['marble_green', 'Green marble look']]
@item('table-round-4', n='Round pedestal table', cat='tables', styles=['retrofuture', 'maximal', 'minimal'], blurb='Seats four, five at a squeeze. One ribbed column, so nobody gets a table leg.',
      slots=slots(top=('Top', [['lac_white', 'Warm white'], ['wood_walnut', 'Walnut'], ['wood_oak', 'Natural oak']] + STONE), lacquer=('Column', lacs('lac_tomato', 'lac_white', 'lac_mustard', 'lac_forest', 'lac_black') + [['wood_oak', 'Natural oak']])), clear={'front': 32, 'side': 32}, resize={'w': [40, 54], 'd': [40, 54]}, price=[280, 1500])
def _(b):
    b(slab(circle(24, 80), [(-2.6, 27.9), (-1.2, 28.05), (-.35, 28.4), (0, 28.85), (-.12, 29.25), (-.5, 29.5)], 'y'), 'lac_white', 'top')
    b(slab(reeds(7.2, 30, .55, 4), edge(1.8, 26.9, 0, 0), side='v'), 'lac_tomato', 'lacquer'); b(slab(circle(9.2, 48), edge(26.9, 27.95, .3, 0, 3)), 'lac_tomato', 'lacquer')
    b(lathe([(0, 0), (12.6, 0), (12.9, .2), (12.9, .75), (12.5, 1.1), (9.5, 1.65), (7.6, 2.2), (0, 2.2)], 64), 'lac_tomato', 'lacquer'); b.top(0, 0, 33, 33, 29.5)

@item('table-dining-6', n='Six-seat dining table', cat='tables', styles=['midcentury', 'minimal'], blurb='A thin top with a beveled underside on round, angled legs. Seats six.',
      slots=slots(wood=('Wood', woods('wood_walnut'))), clear={'front': 34, 'side': 30}, resize={'w': [60, 90], 'd': [34, 42]}, price=[350, 1500])
def _(b):
    m = 'wood_walnut'; b(slab(superell(72, 37, 7, 72), [(-3.4, 28.1), (-.5, 28.75), (-.12, 28.95), (0, 29.2), (-.1, 29.42), (-.3, 29.5)], 'x'), m, 'wood')
    b(rbox(-26, 26, -11.4, -10.5, 25.8, 28.15, .1, 'x'), m, 'wood'); b(rbox(-26, 26, 10.5, 11.4, 25.8, 28.15, .1, 'x'), m, 'wood')
    for s in (-1, 1): b(rbox(s * 25.4 - .5, s * 25.4 + .5, -11, 11, 25.8, 28.15, .1, 'y'), m, 'wood')
    for sx in (-1, 1):
        for sy in (-1, 1): b(stick((sx * 25.6, sy * 11, 28.12), (sx * 30.6, sy * 14.6, 0), 2.5, 1.2, n=20, steps=2, bow=lambda t: (0, 0, 0)), m, 'wood')
    b.top(0, 0, 68, 33, 29.5)

@item('table-dining-8', n='Extending table for eight', cat='tables', styles=['coastal', 'maximal'], blurb='A solid trestle table. Pull the ends and a leaf drops in the middle, so it grows from eight seats to ten.',
      slots=slots(wood=('Wood', woods('wood_oak'))), clear={'front': 34, 'side': 30}, resize={'w': [78, 118], 'd': [36, 44]}, price=[700, 2400])
def _(b):
    m = 'wood_oak'; W, D = 86, 40; zt = 30
    for s in (-1, 1):
        n = 5; w = D / n                                                                     # planks, a split in the middle and a cross board at each end
        for i in range(n): b(rbox(*sorted((s * .04, s * (W / 2 - 4.6))), -D / 2 + i * w, -D / 2 + (i + 1) * w, zt - 1.5, zt, .07, 'x', skip=''), m, 'wood')
        b(rbox(*sorted((s * (W / 2 - 4.56), s * W / 2)), -D / 2 - .06, D / 2 + .06, zt - 1.52, zt - .02, .14, 'y'), m, 'wood')
        x = s * 26.5; b(rbox(x - 2.2, x + 2.2, -15, 15, 0, 2.6, .35, 'y'), m, 'wood'); b(rbox(x - 1.8, x + 1.8, -15.5, 15.5, 26, 28.5, .35, 'y'), m, 'wood')
        for e in (-1, 1): b(stick((x, e * 11.5, 2.4), (x, e * 6.2, 26.2), (2.8, 3.4), (2.8, 3.4), .4, 3, steps=10, bow=lambda t, e=e: (0, -e * 3.4 * sin(PI * t), 0)), m, 'wood')
    for y in (-13.5, 13.5): b(rbox(-W / 2 + 7, W / 2 - 7, y - .6, y + .6, 26.9, 28.52, .1, 'x'), m, 'wood')
    b(rbox(-26, 26, -.8, .8, 11.6, 15.4, .25, 'x'), m, 'wood')
    for s in (-1, 1): b(rbox(s * 26.5 - 1.1, s * 26.5 + 1.1, -4.6, 4.6, 11, 16, .3, 'y'), m, 'wood')
    b.top(0, 0, W - 1, D - 1, zt)

# ---------------------------------------------------------------- coffee tables
@item('coffee-oval-shelf', n='Oval coffee table with shelf', cat='tables', styles=['midcentury'], blurb='A soft oval top over a slatted shelf for magazines.',
      slots=slots(wood=('Wood', woods('wood_walnut'))), clear={'front': 16}, resize={'w': [42, 58], 'd': [22, 28]}, price=[150, 600])
def _(b):
    m = 'wood_walnut'; b(slab(superell(50, 25, 2.5, 72), [(-1.6, 15.2), (-.4, 15.5), (0, 15.85), (-.08, 16.12), (-.28, 16.25)], 'x'), m, 'wood')
    for sx in (-1, 1):
        for sy in (-1, 1): b(stick((sx * 15.6, sy * 6.6, 15.3), (sx * 18.6, sy * 8.9, 0), 1.7, 1.0, n=18), m, 'wood')
        b(stick((sx * 17.2, -7.7, 6.8), (sx * 17.2, 7.7, 6.8), .85, n=12), m, 'wood')
    for i in range(7): b(rbox(-18.6, 18.6, -6.6 + i * 2 - .1, -5.5 + i * 2 - .1, 7.05, 7.6, .14, 'x'), m, 'wood')
    b.top(0, 0, 40, 18, 16.25)

@item('coffee-plinth', n='Round plaster coffee table', cat='tables', styles=['minimal', 'coastal'], blurb='A heavy-looking round block with softened edges. No corners, which is kind to shins and dogs.',
      slots=slots(top=('Finish', [['plaster_white', 'White plaster'], ['travertine', 'Travertine look'], ['stone_gray', 'Gray concrete'], ['wood_oak', 'Natural oak']])), clear={'front': 16}, resize={'w': [30, 44], 'd': [30, 44]}, price=[200, 800])
def _(b):
    b(slab(circle(17.75, 72), [(-3, 1.2)] + edge(1.2, 14.5, .5, 1.1, 5), 'x', 'h'), 'plaster_white', 'top'); b(slab(circle(14.4, 40), edge(0, 1.25, 0, 0)), 'gap_dark'); b.top(0, 0, 23, 23, 14.5)

@item('coffee-hoop', n='Brass and glass coffee table', cat='tables', styles=['maximal'], blurb='Clear glass on four brass hoops, with a stone shelf underneath for books.',
      slots=slots(metal=('Frame', [['brass', 'Brass'], ['chrome', 'Chrome'], ['black_metal', 'Black']]), top=('Lower shelf', [['marble_green', 'Green marble look'], ['quartz', 'White marble look'], ['travertine', 'Travertine look']])), clear={'front': 16}, price=[170, 900])
def _(b):
    b(slab(circle(17.6, 72), edge(16.5, 16.98, .1, .14)), 'glass_table'); hoop = lambda r, z, t: tube([(r * cos(a), r * sin(a), z) for a in np.linspace(0, 2 * PI, 80, endpoint=False)], t, 10, True); b(hoop(18.1, 16.45, .5), 'brass', 'metal'); b(hoop(13.4, 4.1, .4), 'brass', 'metal'); b(slab(circle(13.5, 56), edge(4.4, 5.2, .1, .15)), 'marble_green', 'top')
    for k in range(4):                                                                       # upright hoops standing on edge, tied to both rings
        a = PI / 4 + k * PI / 2; c = 11.4; t = Vector((-sin(a), cos(a), 0)); d = Vector((cos(a), sin(a), 0)); b(tube([tuple(d * (15.6 + 0 * cos(q)) + t * (6.6 * cos(q)) + Vector((0, 0, 8.25 + 7.85 * sin(q)))) for q in np.linspace(0, 2 * PI, 40, endpoint=False)], .4, 8, True), 'brass', 'metal')
        for e in (-1, 1): p = d * 15.6 + t * (e * 5.6) + Vector((0, 0, 12.4)); b(stick(tuple(d * 12.2 + t * (e * 5.4) + Vector((0, 0, 4.1))), tuple(d * 15.6 + t * (e * 5.7) + Vector((0, 0, 4.2))), .5, n=8), 'brass', 'metal')
        b(stick(tuple(d * 15.6 + Vector((0, 0, 16.1))), tuple(d * 17.9 + Vector((0, 0, 16.4))), .5, n=8), 'brass', 'metal')
    b.top(0, 0, 24, 24, 16.98); b.top(0, 0, 18, 18, 5.2)

@item('coffee-capsule', n='Capsule coffee table', cat='tables', styles=['retrofuture'], blurb='A glossy pill with a smoked glass deck and an open slot right through the middle for remotes and magazines.',
      slots=slots(lacquer=('Body', lacs('lac_tomato', 'lac_white', 'lac_mustard', 'lac_butter', 'lac_black', 'lac_powder'))), clear={'front': 16}, price=[220, 1000])
def _(b):
    m = 'lac_tomato'; O = lambda k: rrect(48 - k, 25 - k, 12.5 - k / 2, 16); b(slab(O(9), edge(0, 1.6, 0, 0)), 'chrome'); b(slab(O(0), edge(1.6, 5.4, 1.5, 1.5, 6), 'x'), m, 'lacquer'); b(slab(O(0), edge(10.4, 14.4, 1.7, 1.2, 6), 'x', caps='b'), m, 'lacquer')
    for s in (-1, 1): b(slab(rrect(11, 17, 5.4, 10, s * 14.2, 0), edge(5.2, 10.6, 0, 0)), m, 'lacquer')
    A, B = np.array(O(2.4)), np.array(O(4.2)); P = [[(*A[i], 14.4), (*B[i], 14.4), (*B[i], 14.1)] for i in range(len(A))]; g = grid(P, cu=True); b(g if normals(g)[0][2] > 0 else g.flip(), m, 'lacquer'); b(slab(O(4.3), edge(14.0, 14.4, 0, .05)), 'glass_bronze')
    b.top(0, 0, 36, 18, 14.4)

# ---------------------------------------------------------------- side tables and console
@item('side-tripod', n='Three-leg side table', cat='tables', styles=['midcentury', 'minimal'], blurb='A small round table with a raised lip, light enough to carry with one hand.',
      slots=slots(wood=('Wood', woods('wood_walnut'))), price=[40, 200])
def _(b):
    m = 'wood_walnut'; b(lathe([(0, 21), (6.5, 21), (8.4, 21.25), (9, 21.7), (9, 22.3), (8.75, 22.5), (8.5, 22.3), (8.3, 21.85), (0, 21.85)], 56), m, 'wood'); s = b.g[('wood', m, 40)][-1]; s.UV = [[(s.V[i][0] / 12, s.V[i][1] / 12) for i in f] for f in s.F]
    for k in range(3): a = PI / 2 + k * 2 * PI / 3; b(stick((3.6 * cos(a), 3.6 * sin(a), 21.1), (8.1 * cos(a), 8.1 * sin(a), 0), 1.5, .85, n=16), m, 'wood'); b(stick((0, 0, 12.6), (5.45 * cos(a), 5.45 * sin(a), 12.6), .7, n=10), m, 'wood')
    b(lathe([(0, 12), (.9, 12), (1.0, 12.6), (.9, 13.2), (0, 13.2)], 16), m, 'wood'); b.top(0, .1, 11.4, 11.4, 21.85)

@item('side-c', n='Slide-under side table', cat='tables', styles=['minimal'], blurb='The foot slides under a sofa so the top sits over your lap. Good for a laptop or a cup.',
      slots=slots(top=('Top', [['wood_oak', 'Natural oak'], ['wood_walnut', 'Walnut'], ['quartz', 'White marble look'], ['travertine', 'Travertine look']]), metal=('Frame', [['black_metal', 'Black'], ['brass', 'Brass'], ['nickel', 'Nickel']])), price=[40, 250])
def _(b):
    b(slab(rrect(18, 12, 1.4, 5), edge(24.2, 25, .1, .2), 'x'), 'wood_oak', 'top'); m = 'black_metal'
    for y in (-4.6, 4.6): b(rbox(-8.2, 8.2, y - .4, y + .4, 0, .75, .1), m, 'metal'); b(rbox(7.45, 8.2, y - .4, y + .4, .7, 23.5, .1), m, 'metal'); b(rbox(-7.6, 8.2, y - .4, y + .4, 23.45, 24.2, .1), m, 'metal')
    b(rbox(7.5, 8.15, -4.3, 4.3, .06, .69, .1), m, 'metal'); b(rbox(-8.14, -7.5, -4.3, 4.3, .06, .69, .1), m, 'metal'); b.top(0, 0, 17, 11, 25)

@item('side-donut', n='Stacked-ring side table', cat='tables', styles=['retrofuture', 'maximal'], blurb='Three fat glossy rings and a flat top. Doubles as a plant stand.',
      slots=slots(lacquer=('Colour', lacs('lac_mustard', 'lac_tomato', 'lac_white', 'lac_powder', 'lac_forest', 'lac_plum', 'lac_butter'))), price=[60, 300])
def _(b):
    pr = [(0, 0), (5.6, 0)]
    for k, (R, r) in enumerate(((7.4, 2.95), (6.7, 2.95), (6.7, 2.95))): zc = 2.95 + k * 5.55; pr += [(R - r + .4 + (r) * cos(a), zc + r * sin(a)) for a in np.linspace(-1.2 if k else -1.35, 1.2, 12)]
    pr += [(4.6, 17.4), (7.4, 17.75), (7.8, 18.1), (7.8, 18.6), (7.5, 18.9), (0, 18.9)]; b(lathe(pr, 48), 'lac_mustard', 'lacquer'); b.top(0, 0, 10.4, 10.4, 18.9)

@item('console-arch', n='Arched console table', cat='tables', styles=['minimal', 'coastal', 'maximal'], blurb='A narrow table with two arched openings. Fits a hallway or the back of a sofa.',
      slots=slots(body=('Finish', [['wood_oak', 'Natural oak'], ['wood_walnut', 'Walnut'], ['plaster_white', 'White plaster'], ['lac_forest', 'Forest green'], ['lac_white', 'Warm white']])), clear={'front': 30}, resize={'w': [44, 66], 'd': [11, 16]}, price=[130, 900])
def _(b):
    m = 'wood_oak'; W, D, H, t = 54, 13.5, 31, 1.6; w = (W - 3 * t - 2) / 2; r = w / 2
    ar = lambda c: [(c - r, 0)] + [(c - r * cos(a), 16.4 + 11.6 * sin(a)) for a in np.linspace(0, PI, 37)] + [(c + r, 0)]
    O = [(-W / 2 + .5, 0)] + ar(-(r + t / 2)) + ar(r + t / 2) + [(W / 2 - .5, 0), (W / 2 - .5, H - 1.3), (-W / 2 + .5, H - 1.3)]
    b(prism(O, -D / 2 + .5, D / 2 - .3, .1, 'x'), m, 'body'); b(rbox(-W / 2, W / 2, -D / 2, D / 2, H - 1.32, H, .2, 'x'), m, 'body'); b.top(0, 0, W - 1, D - 1, H)

# ---------------------------------------------------------------- media consoles
@item('media-tambour-72', n='Slat-door media console', cat='media', styles=['midcentury'], blurb='Two sliding doors made of narrow slats, with an open bay between them for the cable box.',
      slots=slots(wood=('Wood', woods('wood_walnut'))), clear={'front': 30}, price=[300, 1500])
def _(b):
    W, D, z0, z1, m = 72, 17, 7, 23, 'wood_walnut'; y = -D / 2; case(b, W, D, z0, z1, m, t=.9, r=.14); X = 11
    for s in (-1, 1):
        b(rbox(s * X - .4, s * X + .4, y + 1.3, D / 2 - .7, z0 + .9, z1 - .9, .04, 'z'), m, 'wood'); x0, x1 = sorted((s * (X + .1), s * (W / 2 - .95))); n = int((x1 - x0) / .78); w = (x1 - x0) / n
        P = [];
        for i in range(n): P += [(x0 + i * w + w * f, y + d_) for f, d_ in ((0, 1.02), (.1, .62), (.3, .45), (.7, .45), (.9, .62))]
        P.append((x1, y + 1.02)); b(grid([[(px, py, q) for q in (z0 + 1.0, z1 - 1.0)] for px, py in P], j=.2), m, 'wood')
        b(rbox(s * (X + 2.2) - .32, s * (X + 2.2) + .32, y + .12, y + .8, 12, 18, .15, 'z'), 'brass')
    b(rbox(-X + .4, X - .4, y + 1.5, D / 2 - .7, 14.6, 15.3, .05, 'x'), m, 'wood')
    for sx in (-1, 1):
        for sy in (-1, 1): b(stick((sx * 29, sy * 5.6, 7.1), (sx * 31.4, sy * 7.2, 0), 1.7, 1.0, n=16), m, 'wood')
    b(stick((0, 0, 7.1), (0, 0, 0), 1.3, 1.0), m, 'wood'); b.top(0, 0, W - 1, D - 1, z1); b.top(0, .5, 2 * X - 2, D - 4, 15.3)

@item('media-low-84', n='Low media bench', cat='media', styles=['minimal'], blurb='A long, quiet bench that seems to float. Three push-open flaps and a slot at the back for cables.',
      slots=slots(wood=('Wood', [['wood_oak', 'Natural oak'], ['lac_white', 'White paint'], ['wood_walnut', 'Walnut'], ['wood_dark', 'Dark stain'], ['lac_black', 'Black']])), clear={'front': 30}, resize={'w': [70, 98], 'd': [15, 18]}, price=[200, 1300])
def _(b):
    W, D, z0, z1, m = 84, 16, 3, 15.5, 'wood_oak'; y = -D / 2
    for s in (-1, 1): b(rbox(*sorted((s * W / 2, s * (W / 2 - 1))), y, D / 2, z0, z1 - 1, .06, 'z'), m, 'wood')
    b(rbox(-W / 2, W / 2, y, D / 2 - 1.6, z1 - 1, z1, .06, 'x'), m, 'wood')
    for a, c in ((-W / 2, -9), (9, W / 2)): b(rbox(a, c, D / 2 - 1.62, D / 2, z1 - 1, z1, .06, 'x', j=jit(3)), m, 'wood')
    b(rbox(-W / 2 + 1, W / 2 - 1, y + .1, D / 2 - .1, z0, z0 + 1, .03, 'x'), m, 'wood'); b(rbox(-W / 2 + 1, W / 2 - 1, D / 2 - 2.2, D / 2 - 1.8, z0 + 1, z1 - 1, 0), m, 'wood'); dark(b, -W / 2 + 1, W / 2 - 1, z0 + 1, z1 - 1, y + 1.3)
    c = (W - 2.0) / 3; fronts(b, [(-W / 2 + 1.0 + i * c, -W / 2 + 1.0 + (i + 1) * c, z0 + .98, z1 - 1.12) for i in range(3)], y + .1, m); b(rbox(-W / 2 + 4, W / 2 - 4, y + 3, D / 2 - 2, 0, z0, .03), 'gap_dark'); b.top(0, -.9, W - 1, D - 2.6, z1)

@item('media-pill-68', n='Pill-shaped media console', cat='media', styles=['retrofuture'], blurb='A glossy capsule on chrome feet with round pulls and an open middle shelf.',
      slots=slots(lacquer=('Body', lacs('lac_white', 'lac_tomato', 'lac_butter', 'lac_mustard', 'lac_powder', 'lac_black')), door=('Doors', lacs('lac_tomato', 'lac_white', 'lac_mustard', 'lac_powder', 'lac_black') + [['wood_walnut', 'Walnut']])), clear={'front': 30}, price=[350, 1600])
def _(b):
    W, H, D, z0 = 68, 15.5, 17.5, 7; zc = z0 + H / 2; y = -D / 2; b(ring_ext(rrect(W, H, H / 2, 16, 0, zc), rrect(W - 2.4, H - 2.4, H / 2 - 1.2, 16, 0, zc), y, D / 2, .45), 'lac_white', 'lacquer')
    b(prism(rrect(W - 2.44, H - 2.44, H / 2 - 1.22, 16, 0, zc), D / 2 - 1, D / 2 - .5, 0), 'lac_white', 'lacquer'); X = 11.5
    for s in (-1, 1):
        O = np.array(rrect(W - 2.7, H - 2.7, H / 2 - 1.35, 16, 0, zc)); O = [q for q in O if q[0] * s > X + .2]; O = sorted(O, key=lambda q: math.atan2(q[1] - zc, (q[0] - s * 20) * s)); O = [(q[0], q[1]) for q in O]; O = [(s * (X + .2), z0 + 1.35)] + O + [(s * (X + .2), z0 + H - 1.35)]; O = O if s > 0 else O[::-1]
        b(prism(O, y + .35, y + 1.1, .12), 'lac_tomato', 'door'); b(rbox(s * X - .35, s * X + .35, y + .5, D / 2 - 1, z0 + 1.2, z0 + H - 1.2, .05), 'lac_white', 'lacquer')
        b(lathe([(0, 0), (1.6, 0), (1.65, .2), (1.55, .42), (1.4, .48), (1.25, .42), (1.05, .2), (0, .12)], 28).rot('x', 90).at(s * (X + 3.2), y + .38, zc), 'chrome')
    b(rbox(-X + .35, X - .35, y + 1, D / 2 - 1, zc - .3, zc + .3, .1), 'lac_white', 'lacquer')
    for x in (-21, 21): b(lathe([(0, 0), (5.2, 0), (5.3, .2), (5, .5), (2.2, 1.1), (1.2, 2.4), (1.05, 4), (1.4, 6.2), (2.8, 7.0), (0, 7.1)], 36).at(x), 'chrome')
    b.top(0, 0, W - 18, D - 1.2, z0 + H); b.top(0, 0, 2 * X - 2, D - 3, zc + .3)

# ---------------------------------------------------------------- bookcases
@item('book-etagere-36', n='Open-frame bookcase', cat='storage', styles=['minimal', 'midcentury'], blurb='Five wood shelves in a thin metal frame. You can see through it, so it works as a room divider.',
      slots=slots(wood=('Shelves', woods('wood_oak')), metal=('Frame', [['black_metal', 'Black'], ['brass', 'Brass'], ['lac_white', 'White']])), clear={'front': 24}, price=[90, 700])
def _(b):
    W, D, H = 36, 13, 73; S = (4, 20.5, 37, 53.5, 70)
    for x in (-W / 2 + .4, W / 2 - .4):
        for y in (-D / 2 + .4, D / 2 - .4): b(rbox(x - .4, x + .4, y - .4, y + .4, .12, H, .08), 'black_metal', 'metal'); b(foot_pad(x, y, .38), 'black_metal', 'metal')
        b(rbox(x - .35, x + .35, -D / 2 + .8, D / 2 - .8, H - .75, H - .05, .06), 'black_metal', 'metal')
    b(rbox(-W / 2 + .8, W / 2 - .8, D / 2 - .75, D / 2 - .05, H - .75, H - .05, .06), 'black_metal', 'metal')
    for z in S:
        b(rbox(-W / 2 + .85, W / 2 - .85, -D / 2 + .05, D / 2 - .05, z, z + 1, .08, 'x'), 'wood_oak', 'wood'); b.top(0, 0, W - 3, D - 1.2, z + 1)
        for x in (-W / 2 + .4, W / 2 - .4): b(rbox(x - .3, x + .3, -D / 2 + .8, D / 2 - .8, z + .15, z + .85, .06), 'black_metal', 'metal')
    for s in (-1, 1): b(tube([(s * (W / 2 - .9), D / 2 - .4, 5), (-s * (W / 2 - .9), D / 2 - .4 + s * .12, 20.4)], .1, 6), 'black_metal', 'metal')

@item('book-library-40', n='Full library bookcase', cat='storage', styles=['maximal'], blurb='A tall painted case with a crown and lower doors, already full of books, pots and odd treasures.',
      slots=slots(lacquer=('Paint', lacs('lac_forest', 'lac_navy', 'lac_plum', 'lac_tomato', 'lac_mustard', 'lac_white') + [['wood_walnut', 'Walnut']])), clear={'front': 24}, price=[250, 1400])
def _(b):
    W, D, z1, m = 40, 14, 84, 'lac_forest'; y = -D / 2; L = lambda p: b(p, m, 'lacquer'); rnd = np.random.default_rng(8)
    L(rbox(-W / 2 - .5, W / 2 + .5, y - .5, D / 2, 0, 4, .2)); L(rbox(-W / 2 + .1, W / 2 - .1, y + .1, D / 2 - .1, 4, 4.9, .05))
    for s in (-1, 1): L(rbox(*sorted((s * (W / 2 - .06), s * (W / 2 - 1.1))), y + .3, D / 2, 3.9, z1 - 1, .06, 'z')); L(rbox(*sorted((s * W / 2, s * (W / 2 - 1.9))), y, y + .9, 3.8, z1 - 3.4, .12, 'z'))
    L(rbox(-W / 2 + 1.1, W / 2 - 1.1, D / 2 - .5, D / 2 - .2, 4.9, z1 - 1, 0, skip='+x-x-z+z'))
    cr = [(-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2 - 1.6), (-W / 2, D / 2 - 1.6)]; L(slab(cr, [(.03, z1 - 3.42), (.15, z1 - 3.0), (.3, z1 - 2.9), (.45, z1 - 2.2), (.9, z1 - 1.5), (1.45, z1 - 1.1), (1.5, z1 - .9), (1.5, z1 - .05), (1.4, z1)]))
    L(rbox(-W / 2 + 1.9, W / 2 - 1.9, y + .02, y + .8, z1 - 5.6, z1 - 3.42, .1)); L(rbox(-W / 2 - .3, W / 2 + .3, y - .3, D / 2 - .1, 26, 27.2, .25)); L(Part([(-W / 2 + 1.1, y + 1.4, 4.9), (W / 2 - 1.1, y + 1.4, 4.9), (W / 2 - 1.1, y + 1.4, 26), (-W / 2 + 1.1, y + 1.4, 26)], [(0, 1, 2, 3)], [[(0, 0)] * 4]))
    for s in (-1, 1):                                                                        # lower doors: frame, let-in panel, brass knob
        x0, x1 = sorted((s * .06, s * (W / 2 - 1.98))); a, c, f = 5.0, 25.9, 2.1; yy = y + .15
        for q in ((x0, x0 + f, a, c), (x1 - f, x1, a, c), (x0 + f, x1 - f, a, a + f), (x0 + f, x1 - f, c - f, c)): L(rbox(q[0], q[1], yy, yy + .8, q[2], q[3], .07, skip='+y'))
        L(rbox(x0 + f, x1 - f, yy + .42, yy + .7, a + f, c - f, 0, skip='+y-x+x-z+z')); b(knob(.6, 1.0).at(s * 1.15, yy + .05, 16), 'brass')
    S = [27.2, 40.6, 53.2, 65.4]; tops_ = [40.0, 52.6, 64.8, z1 - 5.6]
    for z in S[1:]: L(rbox(-W / 2 + 1.1, W / 2 - 1.1, y + .5, D / 2 - .5, z - .9, z, .1))
    x0, x1, yb, d = -W / 2 + 2.1, W / 2 - 2.1, y + 1.6, 9.4
    e = shelf_books(b, x0, 2, yb, S[0], 12, d, rnd); n = stack(b, 10, y + 6, S[0], 3, rnd); b(turned([(0, 0), (1.6, 0), (2.7, 1.6), (2.2, 3.6), (1.1, 4.6), (1.4, 5.2), (1.1, 5.0)], 20, 3).at(10, y + 6, n), 'book_navy')
    b(turned([(0, 0), (1.7, 0), (3.1, 2.2), (3.2, 4.4), (1.5, 7), (1.1, 8.6), (1.6, 9.6), (1.3, 9.4)], 24, 3).at(x0 + 3.6, y + 6, S[1]), 'paper'); shelf_books(b, x0 + 7.6, x1, yb, S[1], 11.5, d, rnd)
    e = shelf_books(b, x0, 6.5, yb, S[2], 11, d, rnd); r = 3.0; b(tube([(11.6 + 3.4 * cos(a), y + 6, S[2] + 5.4 + 3.4 * sin(a)) for a in np.linspace(0, 2 * PI, 28, endpoint=False)], .32, 8, True), 'brass'); b(stick((11.6, y + 6, S[2] + 2.1), (11.6, y + 6, S[2] + .5), .5, n=8), 'brass'); b(lathe([(0, 0), (1.9, 0), (1.9, .5), (.5, .7), (0, .7)], 20).at(11.6, y + 6, S[2]), 'brass')
    n = stack(b, x0 + 5.4, y + 6, S[3], 4, rnd); b(lathe(spl([(0, 0), (1.5, 0), (1.7, .3), (3.6, 1.9), (4.1, 2.6), (3.8, 2.5), (1.8, .8), (0, .6)], 3), 28).at(x0 + 5.4, y + 6, n), 'brass'); shelf_books(b, x0 + 11.6, x1 - 6, yb, S[3], 11, d, rnd)
    b(lathe([(0, 0), (2.0, 0), (2.5, 3.6), (2.6, 4.3), (2.3, 4.3), (2.1, 3.7), (0, 3.7)], 20).at(x1 - 3, y + 5, S[3]), 'book_red'); V, F = [], []; stems = []      # a trailing plant
    for k in range(9):
        a0 = -2.7 + k * .28; p = Vector((x1 - 3 + 1.5 * cos(a0), y + 5 + 1.5 * sin(a0), S[3] + 4.4 + .05 * k)); d_ = Vector((cos(a0) * .8, sin(a0) * .75, .9)); stem = [Vector((x1 - 3, y + 5, S[3] + 3.4)), p.copy()]
        for i in range(8 if k % 2 else 5):
            p = p + d_ * .9; d_ = d_ + Vector((0, 0, -.42)); p.x = min(p.x, x1 - .4 - k * .05 - i * .02)
            sd = Vector((-d_.y, d_.x, 0)).normalized() * (1 if i % 2 else -1); q = p + sd * 1.5 + Vector((0, 0, .15)); w = d_.normalized() * .55; b0 = len(V); mid = (p + q) / 2 + Vector((0, 0, .25)); V += [tuple(p), tuple(mid + w), tuple(q), tuple(mid - w)]; F.append((b0, b0 + 1, b0 + 2, b0 + 3)); stem.append(p.copy())
        stems.append(tube(stem, .09, 4))
    b(Part(V, F, [[(0, 0), (.1, 0), (.1, .1), (0, .1)]] * len(F)), 'leaf_dark'); b(cat(*stems), 'leaf_dark'); b.top(0, -.4, W - 1, D - 2.4, z1)

@item('book-cube-58', n='Low cube shelf', cat='storage', styles=['minimal', 'retrofuture'], blurb='Eight open cubes in two rows. Bench height, so the top is useful too. Add colour with the back panels.',
      slots=slots(wood=('Frame', [['lac_white', 'White'], ['wood_oak', 'Natural oak'], ['wood_walnut', 'Walnut'], ['lac_black', 'Black'], ['lac_tomato', 'Tomato']]), back=('Back panels', [['wood_oak', 'Natural oak'], ['lac_white', 'White'], ['lac_mustard', 'Mustard'], ['lac_tomato', 'Tomato'], ['lac_powder', 'Powder blue'], ['lac_sage', 'Sage']])), clear={'front': 24}, price=[80, 450])
def _(b):
    W, D, H, m, t = 57.6, 15.4, 30.2, 'lac_white', 1.5; y = -D / 2; w = (W - 2 * t - 3 * .75) / 4; h = (H - 2 * t - .75) / 2
    for z in (0, H - t): b(rbox(-W / 2, W / 2, y, D / 2, z, z + t, .05, 'x'), m, 'wood')
    for s in (-1, 1): b(rbox(*sorted((s * W / 2, s * (W / 2 - t))), y + .02, D / 2 - .02, t, H - t, .05, 'z'), m, 'wood')
    for i in range(1, 4): x = -W / 2 + t + i * w + (i - 1) * .75; b(rbox(x, x + .75, y + .04, D / 2 - .1, t, H - t, .04, 'z'), m, 'wood')
    for i in range(4):
        x = -W / 2 + t + i * (w + .75); b(rbox(x, x + w, y + .06, D / 2 - .1, t + h, t + h + .75, .04, 'x'), m, 'wood')
        for k in range(2): z = t + k * (h + .75); b(rbox(x, x + w, D / 2 - .7, D / 2 - .45, z, z + h, 0, 'x', skip='-x+x-z+z'), 'wood_oak', 'back'); b.top(x + w / 2, -.3, w - 1, D - 2, z)
    b.top(0, 0, W - 1, D - 1, H)

# ---------------------------------------------------------------- sideboard, desks, bar cart
@item('sideboard-fan-66', n='Fan-front sideboard', cat='storage', styles=['maximal', 'coastal'], blurb='Four doors carved with fan shapes that meet across the front, on a brass base. Serving space on top, dishes inside.',
      slots=slots(lacquer=('Body', lacs('lac_navy', 'lac_forest', 'lac_white', 'lac_sage', 'lac_plum', 'lac_tomato') + [['wood_oak', 'Natural oak']]), metal=('Base and knobs', [['brass', 'Brass'], ['black_metal', 'Black'], ['nickel', 'Nickel']])), clear={'front': 34}, price=[400, 1700])
def _(b):
    W, D, z0, z1, m = 66, 18, 7, 33, 'lac_navy'; y = -D / 2; case(b, W, D, z0, z1, m, 'lacquer', t=1.1, r=.12); dark(b, -W / 2 + 1.1, W / 2 - 1.1, z0 + 1.1, z1 - 1.1, y + 1.6); w = (W - 2.3) / 4; h = z1 - z0 - 2.3
    for i in range(4):
        x0, x1, a, c = -W / 2 + 1.15 + i * w + .06, -W / 2 + 1.15 + (i + 1) * w - .06, z0 + 1.2, z1 - 1.2; cx = x1 if i % 2 == 0 else x0; sg = -1 if i % 2 == 0 else 1; ww, hh = x1 - x0, (c - a) / 2; zc = (a + c) / 2
        b(rbox(x0, x1, y + .75, y + 1.25, a, c, .03, skip='+y'), m, 'lacquer'); n = 14; lim = lambda t: min((ww - .5) / max(1e-6, abs(cos(t))), (hh - .5) / max(1e-6, abs(sin(t))))   # rays from the middle of the meeting edge
        for k in range(n):
            t0, t1 = -PI / 2 + PI * k / n, -PI / 2 + PI * (k + 1) / n; P = []
            for u, d_ in ((0, 0), (.2, .42), (.5, .58), (.8, .42), (1, 0)): t = t0 + (t1 - t0) * u; L = lim(t); P.append([(cx + sg * (R * cos(t) + .02), y + .76 - d_ * e, zc + R * sin(t)) for R, e in ((2.0, .5), (3.2, 1), (L - 1, 1), (L - .3, .8), (L, 0))])
            g = grid(P); b(g if normals(g)[:, 1].sum() < 0 else g.flip(), m, 'lacquer')
        b(lathe([(0, .55), (.7, .5), (1.1, .3), (1.25, 0), (0, 0)][::-1], 24).rot('x', 90).at(cx + sg * 1.35, y + .7, zc), 'brass', 'metal')
    for sx in (-1, 1):
        for sy in (-1, 1): b(rbox(sx * 29 - .5, sx * 29 + .5, sy * 6.8 - .5, sy * 6.8 + .5, 0, z0 - .9, .08), 'brass', 'metal')
        b(rbox(sx * 29 - .5, sx * 29 + .5, -7.3, 7.3, z0 - .9, z0 + .01, .08), 'brass', 'metal')
    for sy in (-1, 1): b(rbox(-28.5, 28.5, sy * 6.8 - .5, sy * 6.8 + .5, z0 - .88, z0 + .01, .08), 'brass', 'metal')
    b.top(0, 0, W - 1, D - 1, z1)

@item('desk-writing-50', n='Writing desk', cat='desks', styles=['midcentury', 'coastal'], blurb='A slim desk with two shallow drawers and tapered legs. Fits a laptop and a lamp.',
      slots=slots(wood=('Wood', woods('wood_walnut')), metal=('Pulls', [['brass', 'Brass'], ['black_metal', 'Black'], ['nickel', 'Nickel']])), clear={'front': 36}, price=[180, 900])
def _(b):
    W, D, H, m = 50, 25, 30, 'wood_walnut'; y = -D / 2; b(slab(rrect(W, D, 1.2, 5), edge(H - 1, H, .35, .15, 3), 'x'), m, 'wood')
    for s in (-1, 1): b(rbox(*sorted((s * 23, s * 22.2)), y + 1.6, D / 2 - 1.6, H - 5.4, H - 1, .05, 'y'), m, 'wood')
    b(rbox(-22.2, 22.2, D / 2 - 2.4, D / 2 - 1.6, H - 5.4, H - 1, .05, 'x'), m, 'wood'); b(rbox(-22.2, 22.2, y + 1.7, D / 2 - 2.4, H - 5.3, H - 4.9, 0, 'x'), m, 'wood'); b(rbox(-.4, .4, y + 1.6, y + 2.6, H - 4.9, H - 1, .03, 'z'), m, 'wood'); dark(b, -22.2, 22.2, H - 4.9, H - 1, y + 2.5)
    fronts(b, [(-22.25, -.35, H - 5.42, H - 1.0), (.35, 22.25, H - 5.42, H - 1.0)], y + 1.5, m)
    for s in (-1, 1): b(pull(4.2, .15, .95).at(s * 11.3, y + 1.52, H - 3.2), 'brass', 'metal')
    for sx in (-1, 1):
        for sy in (-1, 1): b(stick((sx * 22.3, sy * 9.9, H - 1.05), (sx * 23.6, sy * 11.2, 0), (2.0, 2.0), (1.0, 1.0), .35, 3), m, 'wood')
    b.top(0, 0, W - 1, D - 1, H)

@item('desk-stand-60', n='Sit-stand desk', cat='desks', styles=['minimal', 'retrofuture'], blurb='A deep top on two lifting columns. Shown at sitting height. Real ones rise to about 48 inches.',
      slots=slots(top=('Top', [['wood_oak', 'Natural oak'], ['lac_white', 'White'], ['wood_walnut', 'Walnut'], ['lac_black', 'Black']]), metal=('Legs', [['lac_white', 'White'], ['black_metal', 'Black'], ['steel_brushed', 'Steel']])), clear={'front': 36}, resize={'w': [48, 72], 'd': [27, 32]}, price=[250, 900])
def _(b):
    W, D, H = 60, 30, 29; m = 'lac_white'; b(slab(rrect(W, D, 1.6, 6), edge(H - 1.1, H, .15, .15), 'x'), 'wood_oak', 'top')
    for s in (-1, 1):
        x = s * 21; b(rbox(x - 1.55, x + 1.55, -13.4, 13.4, .3, 1.7, .25), m, 'metal'); b(rbox(x - 1.7, x + 1.7, -1.4, 1.9, 1.65, 14, .3), m, 'metal'); b(rbox(x - 1.45, x + 1.45, -1.15, 1.65, 13.9, 25.4, .25), m, 'metal'); b(rbox(x - 1.4, x + 1.4, -11.5, 11.5, H - 2.3, H - 1.1, .1), m, 'metal'); b(rbox(x - 2.4, x + 2.4, -2.6, 3.1, 24.6, H - 2.2, .4), m, 'metal')
        for y in (-12, 12): b(lathe([(0, 0), (1.1, 0), (1.1, .34), (0, .34)], 16).at(x, y), 'plastic_black')
    for y in (-3.6, 4.1): b(rbox(-19.7, 19.7, y - .6, y + .6, H - 2.4, H - 1.12, .1), m, 'metal')
    b(rbox(-15, 15, 6, 6.12, H - 5.4, H - 1.1, 0), m, 'metal'); b(rbox(-15, 15, 6.02, 11, H - 5.4, H - 5.28, 0), m, 'metal'); b(rbox(-15, 15, 11, 11.12, H - 5.4, H - 3, 0), m, 'metal')
    b(rbox(15.5, 21.5, -D / 2 + .3, -D / 2 + 2.4, H - 2.0, H - 1.09, .2), 'plastic_black'); b(rbox(16, 18, -D / 2 + .27, -D / 2 + .4, H - 1.75, H - 1.35, 0, skip='+y'), 'led_green')
    for k in range(3): b(rbox(18.6 + k * .85, 19.2 + k * .85, -D / 2 + .2, -D / 2 + .5, H - 1.75, H - 1.35, .05), 'steel_brushed')
    b.top(0, 0, W - 1, D - 1, H)

@item('bar-cart', n='Brass bar cart', cat='storage', styles=['maximal', 'midcentury'], blurb='Two smoked glass shelves in a round-cornered brass frame, with bottles and glasses on the lower one.',
      slots=slots(metal=('Frame', [['brass', 'Brass'], ['chrome', 'Chrome'], ['black_metal', 'Black']])), clear={'front': 20}, price=[120, 550])
def _(b):
    W, D, m = 33, 15.5, 'brass'; X, Y, z = W / 2 - .5, D / 2 - .5, 5
    for s in (-1, 1):                                                                        # each end is one bent hoop
        b(tube(path([(s * X, -Y, z - .5), (s * X, -Y, 32.3), (s * X, Y, 32.3), (s * X, Y, z - .5)], 3.2, 7), .42, 10), m, 'metal')
        for zz in (z + 3, 25): b(stick((s * X, -Y, zz), (s * X, Y, zz), .6, n=10), m, 'metal')
        for y in (-Y, Y):
            b(lathe([(0, 0), (.62, 0), (.62, .9), (0, .9)], 14).at(s * X, y, z - 1.2), m, 'metal'); b(lathe([(1.0, -.42), (1.75, -.38), (1.85, 0), (1.75, .38), (1.0, .42)], 22).rot('x', 90).at(s * X, y, 1.85), 'rubber'); b(lathe([(0, -.44), (1.05, -.44), (1.05, .44), (0, .44)], 18).rot('x', 90).at(s * X, y, 1.85), m, 'metal')
            for e in (-.62, .62): b(rbox(s * X - .3, s * X + .3, y + e - .07, y + e + .07, 1.5, 4.2, .03), m, 'metal')
            b(rbox(s * X - .45, s * X + .45, y - .69, y + .69, 3.75, 4.25, .06), m, 'metal')
    for zz in (z + 3, 25):
        for y in (-Y, Y): b(stick((-X, y, zz), (X, y, zz), .6, n=10), m, 'metal'); b(stick((-X, y, zz + 2.1), (X, y, zz + 2.1), .36, n=8), m, 'metal')
        b(rbox(-X + .2, X - .2, -Y + .2, Y - .2, zz + .22, zz + .6, .06), 'glass_bronze')
    zz = z + 3.6
    for x, y, h, r, mm in ((-12, 1.5, 12, 1.55, 'glass_bottle'), (-8.6, -1.2, 10.6, 1.7, 'liquor_amber'), (-5.0, 1.8, 12.4, 1.45, 'glass_bottle'), (-1.6, -1.0, 9.4, 1.8, 'liquor_amber')): b(bottle(h, r).at(x, y, zz), mm); b(lathe([(0, 0), (.62, 0), (.62, 1.1), (0, 1.1)], 12).at(x, y, zz + h - .5), m, 'metal'); b(lathe([(r + .05, h * .2), (r + .05, h * .48)], 26).at(x, y, zz), 'paper')
    for x, y in ((4, -2), (7.4, .8), (10.6, -2.2), (12.2, 2.4)): b(lathe([(0, 0), (1.35, 0), (1.5, .2), (1.62, 3.7), (1.52, 3.7), (1.4, .6), (0, .55)], 18).at(x, y, zz), 'glass_table')
    b.top(0, 0, W - 3, D - 3, 25.6)

# ================================================================ casegoods.json
# Real products of about the same size, each read on the store's page. seen = the day of the page copy that was read.
REFS = {
 'bed-twin-slat': [{"n": "Birk Green & Natural Twin Wood Platform Bed", "store": "Living Spaces", "price": 250, "url": "https://www.livingspaces.com/pdp-birk-green-natural-twin-wood-platform-bed-414084", "seen": "2026-12-22"}, {"n": "Draper Twin Platform Bed W/ Wood Headboard", "store": "Living Spaces", "price": 695, "url": "https://www.livingspaces.com/pdp-draper-twin-platform-bed-w-wood-headboard-390786", "seen": "2026-12-22"}],
 'bed-full-spindle': [{"n": "RÅDMANSÖ bed frame, brown walnut effect, Queen (also sold in Full for $239)", "store": "IKEA", "w": 63, "d": 87.4, "h": 40.5, "price": 249, "url": "https://www.ikea.com/us/en/p/radmansoe-bed-frame-brown-walnut-effect-40599172/", "seen": "2026-12-05"}],
 'bed-queen-low': [{"n": "MALM bed frame, oak veneer, Queen", "store": "IKEA", "w": 66.1, "d": 83.1, "h": 39.4, "price": 234, "url": "https://www.ikea.com/us/en/p/malm-bed-frame-oak-veneer-00599433/", "seen": "2026-11-18"}, {"n": "TONSTAD bed frame, oak veneer, Queen", "store": "IKEA", "w": 63.4, "d": 83.1, "h": 45.6, "price": 399, "url": "https://www.ikea.com/us/en/p/tonstad-bed-frame-oak-veneer-20603622/", "seen": "2026-12-02"}],
 'bed-queen-cane': [{"n": "TONSTAD bed frame, oak veneer, Queen", "store": "IKEA", "w": 63.4, "d": 83.1, "h": 45.6, "price": 399, "url": "https://www.ikea.com/us/en/p/tonstad-bed-frame-oak-veneer-20603622/", "seen": "2026-12-02"}],
 'bed-king-scallop': [{"n": "Korestone King Upholstered Panel Bed", "store": "Ashley", "w": 80.5, "d": 87.6, "h": 57.9, "price": 949.99, "url": "https://www.ashleyfurniture.com/p/korestone_king_upholstered_panel_bed/B689B4.html", "seen": "2026-12-22"}],
 'bed-king-canopy': [{"n": "Austen Black Wood 88\"H King Platform Canopy Bed", "store": "Living Spaces", "w": 82.3, "d": 87, "h": 88, "price": 1050, "url": "https://www.livingspaces.com/pdp-austen-king-canopy-bed-337952", "seen": "2026-12-22"}],
 'bed-king-orbit': [{"n": "Hudson Bed with 2 Nightstands, King (size is the bed alone; each nightstand is 22 in wide)", "store": "Castlery", "w": 80, "d": 85.8, "h": 41, "price": 1629, "url": "https://www.castlery.com/us/products/hudson-bed-with-2-nightstands?bed_frame_size=king", "seen": "2026-12-22"}],
 'night-walnut-2': [{"n": "RÅDMANSÖ nightstand, brown walnut effect", "store": "IKEA", "w": 21.3, "d": 15.1, "h": 22.9, "price": 99.99, "url": "https://www.ikea.com/us/en/p/radmansoe-nightstand-brown-walnut-effect-80593597/", "seen": "2026-12-22"}, {"n": "Joseph Nightstand, walnut", "store": "Castlery", "w": 23.6, "d": 18.9, "h": 19.4, "price": 549, "url": "https://www.castlery.com/us/products/joseph-nightstand", "seen": "2026-12-22"}],
 'night-nook': [{"n": "STORKLINTA nightstand, white, 1 drawer", "store": "IKEA", "w": 15.8, "d": 18.9, "h": 20.9, "price": 59.99, "url": "https://www.ikea.com/us/en/p/storklinta-nightstand-white-with-1-drawer-30561155/", "seen": "2026-12-22"}, {"n": "TONSTAD nightstand, oak veneer", "store": "IKEA", "w": 15.8, "d": 15.8, "h": 23.3, "price": 119.99, "url": "https://www.ikea.com/us/en/p/tonstad-nightstand-oak-veneer-80489322/", "seen": "2026-12-20"}],
 'night-drum': [{"n": "BORGEBY side table, birch veneer", "store": "IKEA", "w": 18.1, "d": 18.1, "h": 21.6, "price": 89.99, "url": "https://www.ikea.com/us/en/p/borgeby-side-table-birch-veneer-80619880/", "seen": "2026-12-13"}, {"n": "Harper 2-Drawer Nightstand", "store": "Castlery", "w": 23.6, "d": 17.7, "h": 21.7, "price": 549, "url": "https://www.castlery.com/us/products/harper-nightstand", "seen": "2026-12-22"}],
 'dresser-walnut-6': [{"n": "RÅDMANSÖ 6-drawer dresser, brown walnut effect", "store": "IKEA", "w": 62.6, "d": 18.9, "h": 31.9, "price": 349.99, "url": "https://www.ikea.com/us/en/p/radmansoe-6-drawer-dresser-brown-walnut-effect-40593839/", "seen": "2026-12-15"}],
 'dresser-cane-6': [{"n": "FÅGELFJÄLLET 6-drawer dresser, off-white", "store": "IKEA", "w": 63, "d": 20.1, "h": 30.8, "price": 349.99, "url": "https://www.ikea.com/us/en/p/fagelfjaellet-6-drawer-dresser-off-white-90627993/", "seen": "2026-12-15"}, {"n": "Campagna 71\" Rattan and Natural Oak Wood 6-Drawer Dresser", "store": "Crate & Barrel", "w": 71, "price": 1999, "url": "https://www.crateandbarrel.com/campagna-71-rattan-and-natural-oak-wood-6-drawer-dresser/s192326", "seen": "2026-12-22"}],
 'dresser-tall-5': [{"n": "BRIMNES 4-drawer dresser, black", "store": "IKEA", "w": 30.8, "d": 18.1, "h": 48.9, "price": 229.99, "url": "https://www.ikea.com/us/en/p/brimnes-4-drawer-dresser-black-70574245/", "seen": "2026-12-15"}, {"n": "HEMNES 6-drawer dresser, white stain", "store": "IKEA", "w": 42.5, "d": 19.6, "h": 51.6, "price": 399.99, "url": "https://www.ikea.com/us/en/p/hemnes-6-drawer-dresser-white-stain-00576196/", "seen": "2026-12-15"}],
 'wardrobe-2': [{"n": "RÅDMANSÖ wardrobe, brown walnut effect", "store": "IKEA", "w": 46.6, "d": 25.4, "h": 74.6, "price": 349.99, "url": "https://www.ikea.com/us/en/p/radmansoe-wardrobe-brown-walnut-effect-00593841/", "seen": "2026-12-20"}, {"n": "HAUGA wardrobe with sliding doors, gray", "store": "IKEA", "w": 46.5, "d": 21.6, "h": 78.4, "price": 299.99, "url": "https://www.ikea.com/us/en/p/hauga-wardrobe-with-sliding-doors-gray-60407271/", "seen": "2026-12-20"}],
 'table-round-4': [{"n": "DOCKSTA table, white", "store": "IKEA", "w": 40.5, "d": 40.5, "h": 29.5, "price": 279.99, "url": "https://www.ikea.com/us/en/p/docksta-table-white-white-s19324995/", "seen": "2026-12-21"}, {"n": "Ladera 48\"-70\" Oak Extendable Pedestal Dining Table", "store": "Crate & Barrel", "w": 48, "d": 48, "price": 1999, "url": "https://www.crateandbarrel.com/ladera-48-70-oak-extendable-pedestal-dining-table/s626356", "seen": "2026-12-22"}],
 'table-dining-6': [{"n": "Harper Dining Table, 70.9\"", "store": "Castlery", "w": 70.9, "d": 37.4, "h": 29.9, "price": 1499, "url": "https://www.castlery.com/us/products/harper-dining-table", "seen": "2026-12-21"}, {"n": "LISABO table, ash veneer", "store": "IKEA", "w": 78.8, "d": 30.8, "price": 349.99, "url": "https://www.ikea.com/us/en/p/lisabo-table-ash-veneer-10563773/", "seen": "2026-12-21"}],
 'table-dining-8': [{"n": "TJÄRKIL extendable table, black/walnut veneer (shortest length)", "store": "IKEA", "w": 70.9, "d": 39.4, "h": 29.5, "price": 799.99, "url": "https://www.ikea.com/us/en/p/tjaerkil-extendable-table-black-walnut-veneer-70630454/", "seen": "2026-11-12"}, {"n": "Lakin 81\"-119\" White Oak Wood Extendable Dining Table", "store": "Crate & Barrel", "w": 81, "price": 2299, "url": "https://www.crateandbarrel.com/lakin-81-119-white-oak-wood-extendable-dining-table/s271868", "seen": "2026-12-22"}],
 'coffee-oval-shelf': [{"n": "UGGLERUM coffee table, walnut veneer", "store": "IKEA", "w": 51.1, "d": 25.6, "price": 199.99, "url": "https://www.ikea.com/us/en/p/ugglerum-coffee-table-walnut-veneer-60627980/", "seen": "2026-11-16"}, {"n": "STOCKHOLM coffee table, walnut veneer", "store": "IKEA", "w": 70.9, "d": 23.3, "h": 15.8, "price": 449.99, "url": "https://www.ikea.com/us/en/p/stockholm-coffee-table-walnut-veneer-70239710/", "seen": "2026-12-21"}],
 'coffee-plinth': [{"n": "Guin Round Coffee Table", "store": "Castlery", "w": 35.4, "d": 35.4, "h": 15.7, "price": 699, "url": "https://www.castlery.com/us/products/guin-round-coffee-table", "seen": "2026-12-22"}, {"n": "Casa Round Coffee Table", "store": "Castlery", "w": 33.5, "d": 33.5, "h": 15.7, "price": 599, "url": "https://www.castlery.com/us/products/casa-round-coffee-table-33-5", "seen": "2026-12-22"}],
 'coffee-hoop': [{"n": "TORSJÖ coffee table, gold effect/glass", "store": "IKEA", "w": 34.6, "d": 34.6, "h": 17.8, "price": 169.99, "url": "https://www.ikea.com/us/en/p/torsjoe-coffee-table-gold-effect-glass-50590406/", "seen": "2026-10-10"}],
 'coffee-capsule': [{"n": "ÖRTRÄSK coffee table, brown ash veneer", "store": "IKEA", "w": 43.3, "d": 26.8, "price": 199.99, "url": "https://www.ikea.com/us/en/p/oertraesk-coffee-table-brown-ash-veneer-10635845/", "seen": "2026-11-16"}],
 'side-tripod': [{"n": "BORGEBY side table, birch veneer", "store": "IKEA", "w": 18.1, "d": 18.1, "h": 21.6, "price": 89.99, "url": "https://www.ikea.com/us/en/p/borgeby-side-table-birch-veneer-80619880/", "seen": "2026-12-13"}, {"n": "UGGLERUM side table, brown", "store": "IKEA", "w": 18.1, "d": 15.8, "price": 99.99, "url": "https://www.ikea.com/us/en/p/ugglerum-side-table-brown-00627983/", "seen": "2026-12-20"}],
 'side-c': [{"n": "OLSERÖD side table, anthracite/walnut brown", "store": "IKEA", "w": 20.9, "d": 19.6, "price": 49.99, "url": "https://www.ikea.com/us/en/p/olseroed-side-table-anthracite-walnut-brown-dark-brown-40643995/", "seen": "2026-12-20"}],
 'side-donut': [{"n": "Guin Round Side Table", "store": "Castlery", "w": 17.7, "d": 17.7, "h": 20.4, "price": 299, "url": "https://www.castlery.com/us/products/guin-round-side-table", "seen": "2026-12-22"}],
 'console-arch': [{"n": "LACK console table, white stained oak", "store": "IKEA", "w": 55.1, "d": 15.4, "h": 25.6, "price": 129.99, "url": "https://www.ikea.com/us/en/p/lack-console-table-white-stained-oak-30574351/", "seen": "2026-12-09"}],
 'media-tambour-72': [{"n": "STOCKHOLM 2025 TV unit with sliding doors, oak veneer", "store": "IKEA", "w": 70.4, "d": 16.5, "h": 22.1, "price": 499.99, "url": "https://www.ikea.com/us/en/p/stockholm-2025-tv-unit-with-sliding-doors-oak-veneer-90586638/", "seen": "2026-11-30"}, {"n": "TONSTAD TV unit, oak veneer", "store": "IKEA", "w": 70.3, "d": 14.6, "h": 21.6, "price": 449.99, "url": "https://www.ikea.com/us/en/p/tonstad-tv-unit-oak-veneer-60542962/", "seen": "2026-11-30"}],
 'media-low-84': [{"n": "BESTÅ TV bench with doors, white/oak veneer", "store": "IKEA", "w": 94.5, "d": 16.5, "h": 15.8, "price": 670, "url": "https://www.ikea.com/us/en/p/besta-tv-bench-with-doors-white-bjoerkoeviken-oak-veneer-s59623370/", "seen": "2026-11-30"}, {"n": "BESTÅ TV bench with doors, brown walnut effect", "store": "IKEA", "w": 70.9, "d": 16.5, "h": 15, "price": 225, "url": "https://www.ikea.com/us/en/p/besta-tv-bench-with-doors-black-brown-lappviken-brown-walnut-effect-s49612174/", "seen": "2026-11-30"}],
 'media-pill-68': [{"n": "BRIMNES TV unit, black", "store": "IKEA", "w": 70.9, "d": 16.1, "h": 20.9, "price": 199.99, "url": "https://www.ikea.com/us/en/p/brimnes-tv-unit-black-40569486/", "seen": "2026-11-30"}],
 'book-etagere-36': [{"n": "FJÄLLBO shelf unit, black (lower and wider)", "store": "IKEA", "w": 39.4, "h": 53.5, "price": 149, "url": "https://www.ikea.com/us/en/p/fjaellbo-shelf-unit-black-70339291/", "seen": "2026-12-01"}],
 'book-library-40': [{"n": "BILLY / OXBERG bookcase with doors, white", "store": "IKEA", "w": 31.5, "d": 11.8, "h": 79.5, "price": 125, "url": "https://www.ikea.com/us/en/p/billy-oxberg-bookcase-with-doors-white-s39581494/", "seen": "2026-12-01"}, {"n": "HEMNES bookcase, gray-green/light brown", "store": "IKEA", "w": 35.4, "h": 77.5, "price": 349, "url": "https://www.ikea.com/us/en/p/hemnes-bookcase-gray-green-light-brown-stained-40596159/", "seen": "2026-12-01"}],
 'book-cube-58': [{"n": "KALLAX shelf unit, brown-red", "store": "IKEA", "w": 57.6, "d": 15.4, "h": 30.1, "price": 79.99, "url": "https://www.ikea.com/us/en/p/kallax-shelf-unit-brown-red-20604141/", "seen": "2026-12-01"}],
 'sideboard-fan-66': [{"n": "STOCKHOLM 2025 sideboard, oak veneer", "store": "IKEA", "w": 63.3, "d": 16.5, "h": 32.8, "price": 599, "url": "https://www.ikea.com/us/en/p/stockholm-2025-sideboard-oak-veneer-10586604/", "seen": "2026-12-12"}, {"n": "Seb Sideboard", "store": "Castlery", "w": 63, "d": 17.7, "h": 30.7, "price": 1299, "url": "https://www.castlery.com/us/products/seb-sideboard", "seen": "2026-12-21"}],
 'desk-writing-50': [{"n": "MULLSJÖ desk, oak veneer", "store": "IKEA", "w": 53.1, "d": 27.5, "h": 29.9, "price": 299.99, "url": "https://www.ikea.com/us/en/p/mullsjoe-desk-oak-veneer-30553240/", "seen": "2026-12-05"}],
 'desk-stand-60': [{"n": "MITTZON desk sit/stand, electric, birch veneer/white (24 to 50 in high)", "store": "IKEA", "w": 63, "d": 31.5, "h": 24.4, "price": 679.99, "url": "https://www.ikea.com/us/en/p/mittzon-desk-sit-stand-electric-birch-veneer-white-s89530195/", "seen": "2026-12-05"}],
 'bar-cart': [{"n": "Brass Rolling Bar Cart With Wheels", "store": "Living Spaces", "w": 37.5, "d": 14, "h": 31, "url": "https://www.livingspaces.com/pdp-brass-rolling-bar-cart-295266", "seen": "2026-12-22"}, {"n": "Simpli Home Barnes Bar Cart", "store": "Ashley", "w": 28.5, "d": 15, "h": 31, "price": 214.99, "url": "https://www.ashleyfurniture.com/p/simpli_home_barnes_bar_cart/D600010598.html", "seen": "2026-12-22"}]}
def write_json():
    out = []; R = lambda v: round(v / 12, 3)
    for ID, fn in ITEMS.items():
        fn(); b = fn.b; c = b.c; q = dict(META[ID]); w, d, h = [round(v * 2) / 2 for v in b.size]; it = dict(id=ID, n=q.pop('n'), cat=q.pop('cat'), styles=q.pop('styles'), blurb=q.pop('blurb'), w=w, d=d, h=h, place='floor', slots=q.pop('slots'))
        if b.tops: it['tops'] = [dict(x=R(x - c[0]), y=R(y - c[1]), w=R(ww), d=R(dd), h=R(hh)) for x, y, ww, dd, hh in b.tops]
        if b.seats: it['seats'] = [dict(x=R(x - c[0]), y=R(y - c[1]), w=R(ww), d=R(dd), h=R(hh), rot=r) for x, y, ww, dd, hh, r in b.seats]
        it.update(q); it['refs'] = REFS.get(ID, []); out.append(it)
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        print(ID, w, d, h, flush=True)
    s = '[\n' + ',\n'.join(' ' + json.dumps(i, ensure_ascii=False) for i in out) + '\n]\n'; open(os.path.join(HERE, 'casegoods.json'), 'w').write(s)
if __name__ == '__main__' and '--json' in sys.argv: write_json()
