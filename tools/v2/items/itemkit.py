"""Helpers for catalog furniture, on top of kit.py. Read README.md in this folder first.
Local frame, in FEET: x = width, front faces -y, z = up from the floor. Origin = centre of the footprint on the floor
(wall items: centre of the back face; ceiling items: the mount point). Every helper returns an object whose mesh is already in place."""
import os, sys, math, json, random
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import bpy, bmesh
from mathutils import Vector, Matrix, Euler, noise
import kit as K
PI, TAU = math.pi, 2 * math.pi
def I(v): return v / 12                                     # inches to feet

# ---------------------------------------------------------------- materials (base ones plus every <group>_materials.json)
def load_materials():
    out = {}
    for f in sorted(os.listdir(HERE)):
        if f.endswith('_materials.json'):
            try: out.update(json.load(open(os.path.join(HERE, f))))
            except ValueError as e: print('!! bad JSON in', f, e)
    return out
ITEM_MATS = load_materials(); K.MATS.update(ITEM_MATS)
_kitM = K.M
def M(name):
    """Like kit.M; also finds item textures ("texBase": "items/tex/") and gives fabrics a soft edge glow ("sheen": 0..1)."""
    m = bpy.data.materials.get(name)
    if m: return m
    d = K.MATS.get(name)
    if d and d.get('texBase'):
        keep = K.ASSETS; K.ASSETS = os.path.join(keep, 'items')
        try: m = _kitM(name)
        finally: K.ASSETS = keep
    else: m = _kitM(name)
    if d and d.get('sheen'):
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Sheen Weight'].default_value = d['sheen']; b.inputs['Sheen Roughness'].default_value = .35
        b.inputs['Sheen Tint'].default_value = K.srgb(d.get('sheenColor', d.get('color', '#ffffff'))) + [1]
    return m
K.M = M

# ---------------------------------------------------------------- transforms and tags (all bake into the mesh; UVs stay put)
def aim(o, out=True, at=(0, 0, 0)):
    """Turn an open sheet's faces away from (out) or toward the upright axis through `at`."""
    k = sum(p.area * (p.normal.x * (p.center.x - at[0]) + p.normal.y * (p.center.y - at[1])) for p in o.data.polygons)
    if (k > 0) != out: o.data.flip_normals()
    return o
def _each(o): return o if isinstance(o, (list, tuple)) else [o]
def moved(o, x=0, y=0, z=0, rx=0, ry=0, rz=0, pivot=(0, 0, 0)):
    """Rotate (radians, about pivot) then shift. Takes an object or a list."""
    p = Vector(pivot); T = Matrix.Translation(Vector((x, y, z)) + p) @ Euler((rx, ry, rz)).to_matrix().to_4x4() @ Matrix.Translation(-p)
    for q in _each(o): q.data.transform(T)
    return o
def scaled(o, x=1, y=1, z=1): o.data.transform(Matrix.Diagonal((x, y, z, 1))); return o
def copy(o, x=0, y=0, z=0, rx=0, ry=0, rz=0, pivot=(0, 0, 0)):
    c = o.copy(); c.data = o.data.copy(); K.link(c); return moved(c, x, y, z, rx, ry, rz, pivot)
def mirror(o, axis='x'):
    """Mirrored copy across the plane x=0 (or y=0)."""
    c = o.copy(); c.data = o.data.copy(); K.link(c); c.data.transform(Matrix.Diagonal((-1, 1, 1, 1) if axis == 'x' else (1, -1, 1, 1))); c.data.flip_normals(); return c
def both(o, axis='x'): return [o, mirror(o, axis)]
def slot(o, name, label=''):
    """Mark an object, or a list, as a swappable part. Only faces that wear the slot's default material change."""
    for q in _each(o): q['slot'] = name; q['l'] = label or q.get('l', '')
    return o
def label(o, text):
    for q in _each(o): q['l'] = text
    return o
def sharp(o, deg):
    """Edges bent more than this many degrees stay crisp (default 38). Soft things: 70 or more."""
    o['sharp'] = float(deg); return o
def join(objs, name=None):
    """kit.join that keeps the highest `sharp` angle."""
    objs = [o for o in objs if o]; s = max(o.get('sharp', 38.) for o in objs); return sharp(K.join(objs, name), s)
def recalc(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o
def warp(o, f):
    """Move every vertex: f(Vector) -> Vector or tuple."""
    for v in o.data.vertices: v.co = f(v.co.copy())
    o.data.update(); return o
def grain(o, axis=None):
    """Feet UVs with v along the longest side (or the given axis 0,1,2): wood grain runs along v."""
    me = o.data; C = np.array([tuple(v.co) for v in me.vertices]); ax = int(np.argmax(C.max(0) - C.min(0))) if axis is None else axis; uv = me.uv_layers['UVMap'].data; jit = float(C[0].sum()) * .37 % 1.7
    for p in me.polygons:
        n = [abs(q) for q in p.normal]; f = n.index(max(n)); r = [k for k in range(3) if k != f]
        a, b = (sum(r) - ax, ax) if ax in r else r
        for li in p.loop_indices: c = C[me.loops[li].vertex_index]; uv[li].uv = (c[a] + jit, c[b] + jit * .6)
    return o
def turn_uv(o):
    """Swap u and v: weave, stripes or grain run the other way."""
    for l in o.data.uv_layers['UVMap'].data: l.uv = (l.uv[1], l.uv[0])
    return o
def scale_uv(o, k):
    for l in o.data.uv_layers['UVMap'].data: l.uv = l.uv * k
    return o

def fit(objs, w, d, h, place='floor', most=.06):
    """Last step of most items: centre the parts and stretch them very slightly so the overall size is exactly w x d x h INCHES. Fails when more than `most` is needed."""
    L = []
    def add(q):
        if isinstance(q, (list, tuple)): [add(x) for x in q]
        elif q: L.append(q)
    add(objs); V = np.concatenate([np.array([tuple(v.co) for v in q.data.vertices]) for q in L]); lo, hi = V.min(0), V.max(0); k = np.array([w, d, h]) / 12 / (hi - lo)
    if max(abs(k - 1)) > most: raise ValueError('fit: the model is %.1f x %.1f x %.1f in, wanted %s x %s x %s' % (*((hi - lo) * 12), w, d, h))
    c = (lo + hi) / 2; base = np.array([c[0], hi[1] if place == 'wall' else c[1], c[2] if place == 'wall' else hi[2] if place == 'ceiling' else lo[2]]); T = Matrix.Diagonal((*k, 1)) @ Matrix.Translation(-Vector(base))
    for q in L: q.data.transform(T)
    return L

# ---------------------------------------------------------------- surfaces
def surface(name, P, mat, closeu=False, closev=False, uv=None, cap0=False, cap1=False, smooth=True, fix=True, diag=None):
    """Surface through a grid of points P[i][j]. closeu/closev join the ends; cap0/cap1 fill the first/last row. uv: matching feet coordinates.
    diag(i, j) -> None, 0 or 1: split that quad along (i,j)-(i+1,j+1) or the other way, for creases that run diagonally."""
    P = np.asarray(P, float); n, m = P.shape[:2]; F, ij = [], []
    for i in range(n if closeu else n - 1):
        for j in range(m if closev else m - 1): 
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; dg = diag(i, j) if diag else None
            for q in ([q] if dg is None else [[q[0], q[1], q[2]], [q[0], q[2], q[3]]] if dg == 0 else [[q[0], q[1], q[3]], [q[1], q[2], q[3]]]): ij.append(q); F.append([(a % n) * m + (b % m) for a, b in q])
    if cap0: F.append(list(range(m))[::-1])
    if cap1: F.append([(n - 1) * m + j for j in range(m)])
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in P.reshape(-1, 3)], [], F); me.update(); me.materials.append(M(mat)); o = K.link(bpy.data.objects.new(name, me))
    if uv is None:
        du = np.linalg.norm(np.diff(P, axis=0, append=P[:1]), axis=2).max(axis=1); dv = np.linalg.norm(np.diff(P, axis=1, append=P[:, :1]), axis=2).max(axis=0)
        cu = np.concatenate([[0], np.cumsum(du)]); cv = np.concatenate([[0], np.cumsum(dv)]); f = lambda a, b: (cu[a], cv[b])
    else: f = lambda a, b: tuple(uv[a % n][b % m])
    ul = me.uv_layers.new(name='UVMap').data
    for p, q in zip(me.polygons, ij):
        for li, (a, b) in zip(p.loop_indices, q): ul[li].uv = f(a, b)
    for p in list(me.polygons)[len(ij):]:                   # caps: flat projection
        nn = [abs(c) for c in p.normal]; ax = nn.index(max(nn)); r = [k for k in range(3) if k != ax]
        for li in p.loop_indices: c = me.vertices[me.loops[li].vertex_index].co; ul[li].uv = (c[r[0]], c[r[1]])
    if fix and (closeu or closev or cap0): recalc(o)
    if smooth: me.shade_smooth()
    return o
def spline(pts, k=5):
    """Smooth curve through points (any dimension), k steps per span."""
    p = [np.array(q, float) for q in pts]; p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, k, endpoint=False): out.append(.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t * t + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    return [tuple(q) for q in out + [p[-2]]]
def bent(pts, r=.12, n=5, cyclic=False):
    """Polyline with every corner bent to radius r, like formed tube. Feed it to pipe()."""
    P = [np.array(p, float) for p in pts]; m = len(P); out = []
    for i in range(m):
        if not cyclic and i in (0, m - 1): out.append(tuple(P[i])); continue
        a, b, c = P[i - 1], P[i], P[(i + 1) % m]; u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u, v = u / lu, v / lv; th = math.acos(max(-1, min(1, u.dot(v))))
        if PI - th < .03: out.append(tuple(b)); continue
        t = min(r / math.tan(th / 2), lu * .49, lv * .49)
        for k in range(n + 1): q = k / n; out.append(tuple((1 - q) ** 2 * (b + u * t) + 2 * q * (1 - q) * b + q * q * (b + v * t)))
    return out
def closed_spline(c, k=8):
    """Closed organic outline through control points (2D or 3D)."""
    c = [np.array(q, float) for q in c]; n = len(c); out = []
    for i in range(n):
        p0, p1, p2, p3 = c[i - 1], c[i], c[(i + 1) % n], c[(i + 2) % n]
        for t in np.linspace(0, 1, k, endpoint=False): out.append(tuple(.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)))
    return out
def lathe(name, prof, mat, n=32, x=0, y=0, z=0, smooth_k=0, sharp_deg=50, rib=0, ribn=0):
    """Turned shape. prof: [(radius, z), ...] from the bottom centre, up the outside, to the top centre. smooth_k > 0 splines it."""
    if smooth_k: prof = spline(prof, smooth_k)
    P = []
    for i in range(n):
        a = TAU * i / n; k = 1 + rib * math.cos(ribn * a); P.append([(x + max(r, .003) * k * math.cos(a), y + max(r, .003) * k * math.sin(a), z + h) for r, h in prof])
    return sharp(surface(name, P, mat, closeu=True, fix=False), sharp_deg)
def loft(name, sections, mat, caps=True, sharp_deg=38, uv=None):
    """Skin over closed cross sections (equal numbers of points)."""
    return sharp(surface(name, sections, mat, closev=True, cap0=caps, cap1=caps, uv=uv), sharp_deg)
def rrect(w, d, r, n=5, x=0, y=0):
    """Rounded rectangle outline, counterclockwise."""
    r = min(r, w / 2 - 1e-4, d / 2 - 1e-4); out = []
    for cx, cy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, PI / 2), (-w / 2 + r, -d / 2 + r, PI), (w / 2 - r, -d / 2 + r, 1.5 * PI)):
        for t in range(n + 1): a = a0 + t / n * PI / 2; out.append((x + cx + r * math.cos(a), y + cy + r * math.sin(a)))
    return out
def ellipse(w, d, n=48, power=2.0, x=0, y=0):
    """Oval; power 2 = ellipse, 2.6 to 4 = squarer shapes."""
    e = 2 / power; return [(x + w / 2 * math.copysign(abs(math.cos(a)) ** e, math.cos(a)), y + d / 2 * math.copysign(abs(math.sin(a)) ** e, math.sin(a))) for a in (TAU * i / n for i in range(n))]
def _inset(pts, d):
    P = np.array([p[:2] for p in pts], float); a = P - np.roll(P, 1, 0); b = np.roll(P, -1, 0) - P; a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-12; b /= np.linalg.norm(b, axis=1, keepdims=True) + 1e-12
    n0 = np.stack([-a[:, 1], a[:, 0]], 1); n1 = np.stack([-b[:, 1], b[:, 0]], 1); m = n0 + n1; m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-12; return P + m * (d / np.maximum(.35, (m * n0).sum(1)))[:, None]
def slab(name, outline, z0, z1, mat, edge='ease', r=None, seg=3, along=None, under=None):
    """Thick plate with a worked edge: table tops, seats, plinths. outline from rrect, ellipse, closed_spline.
    edge: 'ease' small round-over | 'bull' full half round | 'bevel' chamfer under the top (looks thin) | 'knife' long under-bevel | 'square'.
    along: 0 or 1, the axis wood grain follows (default the longer)."""
    t = z1 - z0; P = np.array([p[:2] for p in outline], float)
    if (P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum() < 0: P = P[::-1]
    if edge == 'bull': r = t / 2; seg = 5
    r = min(r if r is not None else .012, t * .49); rings = []
    if edge in ('bevel', 'knife'): u = under if under is not None else (t if edge == 'bevel' else t * 2.4); rings += [(u, z0), (.004, z1 - .02 if t > .04 else z1 - t * .4)]
    elif edge == 'square': rings += [(.002, z0), (0, z0 + .002)]
    else: rings += [(r * (1 - math.sin(a)), z0 + r * (1 - math.cos(a))) for a in np.linspace(0, PI / 2, seg + 1)]
    r2 = r if edge not in ('bevel', 'knife', 'square') else (.002 if edge == 'square' else min(.008, t * .3)); rings += [(r2 * (1 - math.cos(a)), z1 - r2 * (1 - math.sin(a))) for a in np.linspace(0, PI / 2, seg + 1)]
    n = len(P); V, F = [], []; keep = []
    for ins, z in rings:
        if keep and abs(keep[-1][0] - ins) + abs(keep[-1][1] - z) < 1e-6: continue
        keep.append((ins, z)); V += [(p[0], p[1], z) for p in (_inset(P, ins) if ins else P)]
    for i in range(len(keep) - 1):
        for j in range(n): a, b = i * n, (i + 1) * n; F.append((a + j, a + (j + 1) % n, b + (j + 1) % n, b + j))
    F += [tuple(range(n))[::-1], tuple((len(keep) - 1) * n + j for j in range(n))]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update(); me.materials.append(M(mat)); K.box_uv(me); me.shade_smooth(); o = K.link(bpy.data.objects.new(name, me))
    if along is None: along = int(np.ptp(P[:, 1]) > np.ptp(P[:, 0]))
    return sharp(grain(o, along) if K.MATS.get(mat, {}).get('tex') else o, 30)
def pipe(name, pts, r, mat, res=8, bend=0, cyclic=False, r1=None):
    """Round bar through 3D points with even rings (no pinched corners). bend > 0 splines the path. r1: end radius (tapers)."""
    P = [np.array(p, float) for p in pts]
    if bend: P = [np.array(q) for q in (closed_spline(P, bend) if cyclic else spline(P, bend))]
    n = len(P); T = []
    for i in range(n):
        a = P[i] - P[i - 1] if (i or cyclic) else P[1] - P[0]; b = P[(i + 1) % n] - P[i] if (i < n - 1 or cyclic) else a; t = a / (np.linalg.norm(a) + 1e-12) + b / (np.linalg.norm(b) + 1e-12); T.append(t / (np.linalg.norm(t) + 1e-12))
    up = np.array([0, 0, 1.]) if abs(T[0][2]) < .9 else np.array([1., 0, 0]); u = np.cross(T[0], up); u /= np.linalg.norm(u); S = []
    for i in range(n):
        u = u - T[i] * u.dot(T[i]); u /= np.linalg.norm(u) + 1e-12; v = np.cross(T[i], u); d = P[i] - P[i - 1] if (i or cyclic) else T[i]; d = d / (np.linalg.norm(d) + 1e-12); k = 1 / max(.6, abs(d.dot(T[i]))); rr = r + ((r1 if r1 is not None else r) - r) * i / max(1, n - 1)
        S.append([tuple(P[i] + rr * k * (math.cos(TAU * j / res) * u + math.sin(TAU * j / res) * v)) for j in range(res)])
    o = surface(name, S, mat, closeu=True, closev=True) if cyclic else surface(name, S, mat, closev=True, cap0=True, cap1=True)
    return sharp(turn_uv(o), 60)
def wbox(name, x0, x1, y0, y1, z0, z1, mat, bevel=.01, seg=2, along=None):
    """Board or block with eased edges; wood grain follows the longest side (or `along`)."""
    o = K.box(name, x0, x1, y0, y1, z0, z1, mat, bevel=bevel, seg=seg); return grain(o, along) if mat.startswith('wood') or along is not None else o
def bar(name, p, q, a, b, mat, bevel=.01, a1=None, b1=None, roll=0):
    """Square stock a x b from p to q, optionally tapering to a1 x b1 at q. The section stays square to the room."""
    p, q = Vector(p), Vector(q); L = (q - p).length; o = wbox(name, -a / 2, a / 2, -b / 2, b / 2, 0, L, mat, bevel=bevel, along=2)
    if a1 is not None: warp(o, lambda v: (v.x * (1 + (a1 / a - 1) * v.z / L), v.y * (1 + ((b1 if b1 is not None else a1) / b - 1) * v.z / L), v.z))
    z = (q - p).normalized(); x = Vector((1, 0, 0)); x = x - z * x.dot(z); x = x.normalized() if x.length > .2 else Vector((0, 1, 0)); y = z.cross(x); R = Matrix((x, y, z)).transposed().to_4x4()
    o.data.transform(Matrix.Translation(p) @ R @ Matrix.Rotation(roll, 4, 'Z')); return o

# ---------------------------------------------------------------- upholstery
def _ease(k, dense=.72): return [math.copysign(abs(t) ** dense, t) for t in (i / k * 2 - 1 for i in range(k + 1))]
def softbox(name, w, d, h, mat, r=.1, puff=(0, 0, 0), n=(10, 10, 4), wob=.01, seed=0, shape=None, z=0):
    """Upholstered block (frames, arms, backs): base at z, rounded edges, crowned faces. puff = crown per axis in feet, beyond w, d, h. shape: warp."""
    half = (w / 2, d / 2, h / 2); r = min(r, *(q * .98 for q in half)); off = Vector((seed * 7.3, seed * 3.1, seed)); bm = bmesh.new(); idx = {}; uvl = bm.loops.layers.uv.new('UVMap'); G = [_ease(k) for k in n]
    def vert(c):
        key = tuple(round(q, 5) for q in c)
        if key in idx: return idx[key]
        p = Vector([c[k] * half[k] for k in range(3)]); inner = Vector([max(-half[k] + r, min(half[k] - r, p[k])) for k in range(3)]); e = p - inner; q = inner + e.normalized() * r if e.length > 1e-6 else p.copy()
        for k in range(3):
            if puff[k]: a, b = c[(k + 1) % 3], c[(k + 2) % 3]; q[k] += c[k] * puff[k] * (1 - abs(a) ** 2.4) * (1 - abs(b) ** 2.4)
        if wob: q += Vector([noise.noise(q * 1.7 + off + Vector(s)) for s in ((0, 0, 0), (9, 0, 0), (0, 9, 0))]) * wob
        q.z += h / 2 + z
        if shape: q = Vector(shape(q))
        idx[key] = bm.verts.new(q); return idx[key]
    for ax in range(3):
        a, b = (ax + 1) % 3, (ax + 2) % 3; ua, ub = (b, a) if ax == 1 else (a, b)
        for s in (-1, 1):
            for i in range(n[a]):
                for j in range(n[b]):
                    cs = []
                    for ii, jj in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)): c = [0, 0, 0]; c[ax] = s; c[a] = G[a][ii]; c[b] = G[b][jj]; cs.append(c)
                    if s < 0: cs = cs[::-1]
                    f = bm.faces.new([vert(c) for c in cs])
                    for l, c in zip(f.loops, cs): l[uvl].uv = (c[ua] * half[ua] + seed * .31, c[ub] * half[ub])
    return sharp(K.from_bm(name, bm, mat, uv=False, smooth=True), 75)
def _sq(u, v, w, d, rc):
    """Unit square to rounded rectangle, keeping grid lines."""
    x, y = u * w / 2, v * d / 2; ix, iy = max(-w / 2 + rc, min(w / 2 - rc, x)), max(-d / 2 + rc, min(d / 2 - rc, y)); ex, ey = x - ix, y - iy; L = math.hypot(ex, ey)
    if L > 1e-9: k = max(abs(ex), abs(ey)) / L; ex, ey = ex * k, ey * k
    return ix + ex, iy + ey
def cushion(name, w, d, h, mat, crown=.08, rc=.1, bulge=.03, welt=.013, welt_mat=None, sag=0, wrinkle=.012, seed=0, n=(18, 16), z=0, front=0, bottom=True, tuft=None, shape=None):
    """Stuffed box cushion lying flat, base at z, total height h + crown: crowned faces, bulging border, piping on both seams, puckers along the seam.
    sag: a dent where people sit. front: extra downward roll of the front edge. tuft: [(x, y), ...] button positions. shape: final warp, piping included.
    A back cushion is made flat, then set up with stood(). With welt_mat the piping comes back as a second object: returns a list."""
    off = Vector((seed * 3.7, seed * 1.9, 0)); nx, ny = n; U, Vv = _ease(nx, .66), _ease(ny, .66); L = min(w, d) * .5
    def dent(x, y):
        q = -sag * math.exp(-((x / (w * .3)) ** 2 + ((y + d * .06) / (d * .3)) ** 2)) if sag else 0
        for bx, by in tuft or (): r2 = (x - bx) ** 2 + (y - by) ** 2; q -= .75 * crown * math.exp(-r2 / .012) + .25 * crown * math.exp(-r2 / .07)
        return q
    def face(sign):
        P, UV = [], []
        for u in U:
            row, ur = [], []
            for v in Vv:
                x, y = _sq(u, v, w, d, rc); s = min(w / 2 * (1 - abs(u)), d / 2 * (1 - abs(v))); t = min(1, s / L); g = .62 * (1 - (1 - t) ** 3.0) + .38 * (1 - (1 - min(1, s / .16)) ** 2)
                pk = wrinkle * math.exp(-s / .13) * noise.noise(Vector((x * 5.2, y * 5.2, 3 * sign)) + off) * (1 if s > 1e-6 else .25) + wrinkle * .9 * min(1, s / .1) * noise.noise(Vector((x * 1.9, y * 1.9, 7 * sign)) + off)
                zz = crown * g * (1 if sign > 0 else .35) + pk + (dent(x, y) * min(1, s / .15) if sign > 0 else 0)
                if front and v < 0 and sign > 0: zz -= front * max(0, 1 - (y + d / 2) / (d * .3)) ** 2
                row.append((x, y, h + zz if sign > 0 else -zz)); ur.append((x + seed * .37, y + seed * .11))
            P.append(row); UV.append(ur)
        return P, UV
    top, tuv = face(1); bot, _ = face(-1); body = [surface(name, top, mat, uv=tuv)]
    if bottom: o = surface(name, bot, mat); o.data.flip_normals(); body.append(o)
    def rim(P): return [P[i][0] for i in range(nx)] + [P[nx][j] for j in range(ny)] + [P[i][ny] for i in range(nx, 0, -1)] + [P[0][j] for j in range(ny, 0, -1)]
    a, b = rim(top), rim(bot); m = len(a); cum = [0]
    for i in range(m): cum.append(cum[-1] + math.dist(a[i], a[(i + 1) % m]))
    nb = 5; Pb, Ub = [], []
    for i in range(m + 1):
        p, q = np.array(b[i % m]), np.array(a[i % m]); t = np.array(a[(i + 1) % m]) - np.array(a[(i - 1) % m]); nn = np.array([t[1], -t[0], 0]); nn /= np.linalg.norm(nn) + 1e-9; row = []
        for k in range(nb + 1): s = k / nb; w_ = wrinkle * .8 * noise.noise(Vector((cum[i % m] * 2.6, s * 1.5, seed))) * math.sin(PI * s); row.append(tuple(p + (q - p) * s + nn * (bulge * (1 - (2 * s - 1) ** 2) + w_)))
        Pb.append(row); Ub.append([(cum[i], h * k / nb) for k in range(nb + 1)])
    body.append(surface(name, Pb, mat, uv=Ub)); ws = []
    if welt:
        for ring in (a, b): pts = [p for i, p in enumerate(ring) if math.dist(p, ring[i - 1]) > .012]; ws.append(pipe(name, pts, welt, welt_mat or mat, res=6, cyclic=True))
    for bx, by in tuft or (): ws.append(button(name, bx, by, h + crown * .22, .035, welt_mat or mat))
    out = [K.join(body, name)] + ([K.join(ws, name + '_welt')] if ws else [])
    if len(out) > 1 and (not welt_mat or welt_mat == mat): out = [K.join(out, name)]
    for o in out:
        if z: moved(o, 0, 0, z)
        if shape: warp(o, shape)
        sharp(o, 75)
    return out if len(out) > 1 else out[0]
def button(name, x, y, z, r, mat):
    return moved(lathe(name, [(.003, -r * .5), (r, -r * .3), (r * .92, r * .15), (r * .5, r * .42), (.003, r * .5)], mat, 12, sharp_deg=80), x, y, z)
def stood(o, x=0, y=0, z=0, lean=.2, face=0):
    """Stand a cushion made flat (width, HEIGHT, thickness) upright: its crowned face looks to the front, leaning back by `lean` radians.
    x, y, z = middle of its bottom edge at the back."""
    L = _each(o); y0 = min(v.co.y for q in L for v in q.data.vertices); T = Matrix.Translation((x, y, z)) @ Matrix.Rotation(face, 4, 'Z') @ Matrix.Rotation(PI / 2 - lean, 4, 'X') @ Matrix.Translation((0, -y0, 0))
    for q in L: q.data.transform(T)
    return o
def tufted(name, w, h, mat, sx=.55, sy=.62, crown=.11, buttons=True, r=.032, res=9, kind='diamond', place=None, edge=.09, btn_mat=None):
    """Tufted panel in the x-z plane facing -y: x -w/2..w/2, z 0..h, base plane y=0, bulging toward -y by crown. kind: 'diamond' | 'grid' (biscuit) | 'channel' (vertical flutes sx wide).
    place(x, z, out) -> (X, Y, Z) wraps it round a curved back; out = distance in front of the base surface."""
    cx = max(1, round(w / sx)); sx = w / cx; cz = max(1, round(h / sy)); sy = h / cz; place = place or (lambda x, z, o: (x, -o, z)); nx = cx * res; nz = cz * res if kind != 'channel' else max(6, int(h * 5)); P, UV = [], []
    def out(x, z):
        a, b = (x + w / 2) / sx, z / sy; e = max(0, min(1, (min(1, min(x + w / 2, w / 2 - x) / edge + .02)) * (min(1, min(z, h - z) / edge + .02)))) ** .5
        if kind == 'channel': q = abs(math.sin(PI * a)) ** .55
        elif kind == 'grid': q = (abs(math.sin(PI * a)) * abs(math.sin(PI * b))) ** .42
        else:
            q = (abs(math.sin(PI * (a + b) / 2)) * abs(math.sin(PI * (a - b) / 2))) ** .38; near = min(math.hypot((a - i) * sx, (b - j) * sy) for i in (math.floor(a), math.floor(a) + 1) for j in (math.floor(b), math.floor(b) + 1) if (i + j) % 2 == 0); q *= .55 + .45 * min(1, near / .14)
        return crown * q * e + .004 * noise.noise(Vector((x * 4, z * 4, 1)))
    for i in range(nx + 1): x = -w / 2 + w * i / nx; P.append([place(x, h * j / nz, out(x, h * j / nz)) for j in range(nz + 1)]); UV.append([(x, h * j / nz) for j in range(nz + 1)])
    dg = (lambda i, j: 0 if (i - j) % (2 * res) == 0 else 1 if (i + j + 1) % (2 * res) == 0 else (0 if ((i + j) // res + (i - j) // res) % 2 else 1)) if kind == 'diamond' else None
    obs = [surface(name, P, mat, uv=UV, diag=dg)]
    if buttons and kind != 'channel':
        for i in range(1, cx):
            for j in range(1, cz):
                if kind == 'grid' or (i + j) % 2 == 0:
                    x, z = -w / 2 + i * sx, j * sy; c, f = Vector(place(x, z, .012)), Vector(place(x, z, .1)); b = lathe(name, [(r, -.012), (r * .95, .008), (r * .55, .02), (.003, .024)], btn_mat or mat, 10, sharp_deg=80)
                    b.data.transform(Matrix.Translation(c) @ (f - c).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()); obs.append(b)
    return sharp(K.join(obs, name), 80)
def puffpanel(name, outline, y0, y1, mat, crown=.03, seam=.013, n=5, welt_mat=None):
    """Upholstered solid with the given front outline [(x, z), ...], running from y0 (front) to y1 (back): roll arms, track arms, headboards.
    The front face is slightly crowned and piped round its edge. With welt_mat: returns [body, piping]."""
    Q = np.array(outline, float)
    if (Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1]).sum() < 0: Q = Q[::-1]
    S = []; c = Q.mean(0); ny = max(2, int(abs(y1 - y0) * 3)); m = len(Q)
    def ring(k, y): return [(c[0] + (q[0] - c[0]) * k, y, c[1] + (q[1] - c[1]) * k) for q in Q]
    for i in range(n): k = max(.02, (i / n) ** .8); S.append(ring(k, y0 - crown * (1 - k ** 2.2)))
    S.append(ring(1, y0)); S += [ring(1, y0 + (y1 - y0) * i / ny) for i in range(1, ny + 1)]; cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(Q, -1, 0) - Q, axis=1))]); back = S[n:]
    o1 = surface(name, S[:n + 1], mat, closev=True, cap0=True, uv=[[(p[0], p[2]) for p in S[i]] for i in range(n + 1)], fix=False)
    o2 = surface(name, [r + [r[0]] for r in back], mat, uv=[[(cum[j], y0 - r[0][1]) for j in range(m + 1)] for r in back]); o3 = K.mesh(name, S[-1], [tuple(range(m))], mat)
    o = K.join([o1, o2, o3], name); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.shade_smooth(); sharp(o, 50)
    if not seam: return o
    w = pipe(name + '_welt', S[n], seam, welt_mat or mat, res=6, cyclic=True); return [o, w] if welt_mat and welt_mat != mat else sharp(K.join([o, w], name), 50)
def tubshell(name, mat, R, th, h_back, h_front, z0, open_a=.6, lean=.1, n=30, m=16, oval=1.0, power=.55, slope=1.9, wob=.01):
    """Padded wall round the back and sides of a tub chair, open toward -y, rounded ends. R = mid radius in x, oval = y radius / x radius, open_a = half the opening angle (radians)."""
    P = []; e = lambda c: math.copysign(abs(c) ** power, c)
    for i in range(n + 1):
        t = i / n * 2 - 1; a = PI / 2 + t * (PI - open_a); k = .5 - .5 * math.cos(PI * min(1, (1 - abs(t)) * slope)); h = h_front + (h_back - h_front) * k; ring = []
        for j in range(m):
            q = TAU * j / m; zz = z0 + h / 2 + e(math.sin(q)) * h / 2; rr = R + e(math.cos(q)) * th / 2 + lean * (zz - z0) * (.35 + .65 * k); ring.append((rr * math.cos(a), rr * oval * math.sin(a), zz + wob * noise.noise(Vector((a * 3, zz * 3, 0)))))
        P.append(ring)
    def cap(ring, prev):
        R_ = np.array(ring); c = R_.mean(0); d = np.cross(R_[0] - c, R_[m // 4] - c); d /= np.linalg.norm(d); d = d if np.dot(d, c - np.mean(prev, 0)) > 0 else -d; return [[tuple(c + q * math.cos(a) + d * th * .42 * math.sin(a)) for q in R_ - c] for a in (PI * .42, PI * .28, PI * .14)]
    return sharp(surface(name, cap(P[0], P[1]) + P + cap(P[-1], P[-2])[::-1], mat, closev=True, cap0=True, cap1=True), 75)

# ---------------------------------------------------------------- pillows, throws, cloth
_SOFT = None
def soft():
    """Simulated pillows and duvets (points in metres), cached in cache/soft.npz."""
    global _SOFT
    if _SOFT is None: _SOFT = dict(np.load(os.path.join(HERE, 'cache', 'soft.npz')))
    return _SOFT
PN = 20
def _pillow_faces(n=PN):
    g = n + 1; ids = {}; k = 0; F = []
    for s in (1, -1):
        for i in range(g):
            for j in range(g):
                if s < 0 and (i in (0, n) or j in (0, n)): ids[(s, i, j)] = ids[(1, i, j)]
                else: ids[(s, i, j)] = k; k += 1
    for s in (1, -1):
        for i in range(n):
            for j in range(n): q = [ids[(s, i, j)], ids[(s, i + 1, j)], ids[(s, i + 1, j + 1)], ids[(s, i, j + 1)]]; F.append(q if s > 0 else q[::-1])
    return ids, k, F
def pillow(name, w, h, mat, thick=1, kind=0, welt_mat=None, fringe=None):
    """Knife-edge throw pillow, flat and centred (stand it up with leaning()). kind 0 plump, 1 softer. welt_mat: piping. fringe: material of a short tassel edge."""
    ids, k, F = _pillow_faces(); P = soft()[f'pillow{kind}'].astype(float); ext = np.abs(P).max(axis=0); P[:, 0] *= w / 2 / ext[0]; P[:, 1] *= h / 2 / ext[1]; P[:, 2] *= .27 * thick * min(w, h) / ext[2]; a = np.abs(P[:, 0]) / (w / 2) * np.abs(P[:, 1]) / (h / 2); P[:, :2] *= (1 - .085 * a ** 2.2)[:, None]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in P], [], F); me.update(); me.materials.append(M(mat)); me.shade_smooth(); at = {}
    for (s_, i, j), q in ids.items(): at.setdefault(q, (i / PN * w, j / PN * h))
    ul = me.uv_layers.new(name='UVMap').data                         # flat cloth on both faces, so stripes and prints run true
    for p in me.polygons:
        for li in p.loop_indices: ul[li].uv = at[me.loops[li].vertex_index]
    out = [sharp(K.link(bpy.data.objects.new(name, me)), 100)]
    rim = [P[ids[(1, i, 0)]] for i in range(PN)] + [P[ids[(1, PN, j)]] for j in range(PN)] + [P[ids[(1, i, PN)]] for i in range(PN, 0, -1)] + [P[ids[(1, 0, j)]] for j in range(PN, 0, -1)]
    if welt_mat: out.append(pipe(name + '_welt', rim, .013, welt_mat, res=6, cyclic=True))
    if fringe:
        V, Fq = [], []; m = len(rim)
        for i in range(m * 2):
            p = np.array(rim[(i // 2) % m]) if i % 2 == 0 else (np.array(rim[(i // 2) % m]) + np.array(rim[(i // 2 + 1) % m])) / 2; d = p * [1, 1, 0]; d /= np.linalg.norm(d); t = np.array([-d[1], d[0], 0]); b = len(V)
            for s, l in ((-1, -.01), (1, -.01), (.6, .1), (-.6, .1)): V.append(p + t * s * .024 + d * l + np.array([0, 0, .006 * (-1) ** i]))
            Fq.append((b, b + 1, b + 2, b + 3))
        out.append(twosided(K.mesh(name + '_fringe', V, Fq, fringe)))
    return out if len(out) > 1 else out[0]
def leaning(o, x, y, z, face=0, lean=.35, roll=0):
    """Stand flat-made pillows up: x, y, z = centre, face = turn about z (0 looks to the front), lean back, roll."""
    T = Matrix.Translation((x, y, z)) @ Matrix.Rotation(face, 4, 'Z') @ Matrix.Rotation(PI / 2 - lean, 4, 'X') @ Matrix.Rotation(roll, 4, 'Z')
    for q in _each(o): q.data.transform(T)
    return o
def twosided(o, t=.01):
    """Give an open sheet a back, so both sides show without a double-sided material."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); g = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])['geom']
    for v in g:
        if isinstance(v, bmesh.types.BMVert): v.co -= v.normal * t
    bmesh.ops.reverse_faces(bm, faces=[f for f in g if isinstance(f, bmesh.types.BMFace)]); bm.to_mesh(o.data); bm.free(); o.data.shade_smooth(); return o
def drape(name, P, colliders, mat, key, frames=70, thick=.02, stiff=15, bend=.5, seed=0):
    """Real cloth falling over things. P: grid P[i][j] of start points in feet, just above them. colliders: boxes ((x0,y0,z0),(x1,y1,z1)) or mesh objects.
    The result is cached in cache/<key>.npz: change `key` (or delete the file) to run it again. Returns a two-sided sheet."""
    P = np.asarray(P, float); n, m = P.shape[:2]; path = os.path.join(HERE, 'cache', key + '.npz')
    if os.path.exists(path): Q = np.load(path)['p'].astype(float)
    else:
        S = .3048; sc = bpy.context.scene; col = sc.collection; F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
        rnd = random.Random(seed); me = bpy.data.meshes.new('sim'); me.from_pydata([tuple(np.array(p) * S + [0, 0, rnd.uniform(0, .002)]) for p in P.reshape(-1, 3)], [], F); me.update(); o = bpy.data.objects.new('sim', me); col.objects.link(o); extra = []
        for c in list(colliders) + [((-9, -9, -.5), (9, 9, .02))]:
            if isinstance(c, bpy.types.Object): m2 = c.data.copy(); m2.transform(Matrix.Scale(S, 4))
            else:
                lo, hi = c; bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
                for v in bm.verts: v.co = Vector([(lo[k] + (v.co[k] + .5) * (hi[k] - lo[k])) * S for k in range(3)])
                if hi[2] > .1: K.bevel_bm(bm, .02, 3)
                m2 = bpy.data.meshes.new('col'); bm.to_mesh(m2); bm.free()
            e = bpy.data.objects.new('col', m2); col.objects.link(e); extra.append(e); e.modifiers.new('C', 'COLLISION'); e.collision.thickness_outer = .008; e.collision.cloth_friction = 40
        md = o.modifiers.new('Cloth', 'CLOTH'); s = md.settings; s.quality = 8; s.mass = .3; s.tension_stiffness = s.compression_stiffness = stiff; s.shear_stiffness = stiff / 2; s.bending_stiffness = bend; s.air_damping = 2
        cs = md.collision_settings; cs.use_collision = True; cs.distance_min = .006; cs.use_self_collision = True; cs.self_distance_min = .008; md.point_cache.frame_end = frames; sc.frame_end = max(sc.frame_end, frames)
        for f in range(1, frames + 1): sc.frame_set(f)
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); em = ev.to_mesh(); Q = np.array([tuple(v.co) for v in em.vertices]) / S; ev.to_mesh_clear()
        for q in [o] + extra: bpy.data.objects.remove(q)
        sc.frame_set(1); os.makedirs(os.path.dirname(path), exist_ok=True); np.savez_compressed(path, p=Q.astype(np.float32))
    G = Q.reshape(n, m, 3); L = np.linalg.norm(np.diff(P, axis=0), axis=2).mean(), np.linalg.norm(np.diff(P, axis=1), axis=2).mean(); o = surface(name, G, mat, uv=[[(i * L[0], j * L[1]) for j in range(m)] for i in range(n)])
    if sum(p.normal.z * p.area for p in o.data.polygons) < 0: o.data.flip_normals()
    return sharp(twosided(o, thick), 80)
DN = (64, 58)
def duvet(name, bw, bl, top, mat, kind='king', tuft=0, loft_k=1.0):
    """Bed cover from the cached simulation, fitted to a mattress bw x bl (feet) whose top is at height `top`. Mattress foot edge at y=0, head toward +y; hangs over about 1.5 ft."""
    key, W0, L0 = {'king': ('duvet_king', 1.95, 2.04), 'queen': ('duvet_queen', 1.53, 2.03)}[kind]; nx, ny = DN; P = soft()[key].astype(float).reshape(nx + 1, ny + 1, 3) * 3.28084; W0 *= 3.28084; L0 *= 3.28084
    x = P[..., 0]; ed = W0 / 2; P[..., 0] = np.where(np.abs(x) <= ed, x * bw / W0, np.sign(x) * (np.abs(x) - ed + bw / 2)); y = P[..., 1]; P[..., 1] = np.where(y >= 0, y * bl / L0, y); P[..., 2] += top - .625 * 3.28084
    N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
    U = np.concatenate([np.zeros((1, ny + 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), axis=0)]); V = np.concatenate([np.zeros((nx + 1, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), axis=1)], axis=1); q = np.zeros_like(U)
    for i in range(nx + 1):
        for j in range(ny + 1):
            a, b = U[i, j], V[i, j]; t = .05 + .085 * noise.noise(Vector((a * .95, b * .8, 3))) - .075 * max(0, 1 - 4.5 * abs(noise.noise(Vector((a * .75 + .5 * b, b * .55 - .3 * a, 8))))) + .025 * noise.noise(Vector((a * 2.6 + b, b * 1.5, 5)))
            if tuft: t = t * .6 + .13 * (abs(math.sin(PI * a / tuft)) * abs(math.sin(PI * b / tuft))) ** .5
            q[i, j] = max(-.01, t * loft_k)
    P = P + N * q[..., None]; P[..., 2] = np.maximum(P[..., 2], .05); return sharp(surface(name, P, mat, uv=np.stack([U, V], axis=2)), 80)

# ---------------------------------------------------------------- legs and frames
def leg(name, x, y, h, mat, kind='taper', r=.075, r1=.045, splay=(0, 0), n=16):
    """One leg whose top centre is (x, y, h) and whose foot is shifted by splay. kind: 'taper' round | 'square' tapered | 'block' straight square | 'turned' | 'bun'. r top, r1 foot radius."""
    dx, dy = splay
    if kind == 'taper': o = lathe(name, [(.003, 0), (r1 * .8, 0), (r1, .012), (r + (r1 - r) * .25, h * .75), (r, h * .97), (r, h), (.003, h)], mat, n, sharp_deg=60)
    elif kind == 'turned': o = lathe(name, [(.003, 0), (r1 * .9, 0), (r1, .02), (r1 * .8, h * .1), (r1 * 1.15, h * .14), (r1 * .9, h * .18), (r * .95, h * .62), (r * .62, h * .7), (r * 1.12, h * .75), (r * .7, h * .8), (r, h * .86), (r, h), (.003, h)], mat, n, sharp_deg=70)
    elif kind == 'bun': o = lathe(name, [(.003, 0), (r * .55, 0), (r * .95, h * .25), (r * 1.05, h * .5), (r * .9, h * .8), (r * .6, h), (.003, h)], mat, n, sharp_deg=70)
    else: k = r1 / r if kind == 'square' else 1; o = wbox(name, -r, r, -r, r, 0, h, mat, bevel=.01, along=2); warp(o, lambda v: (v.x * (k + (1 - k) * v.z / h), v.y * (k + (1 - k) * v.z / h), v.z))
    return warp(o, lambda v: (v.x + x + dx * (1 - v.z / h), v.y + y + dy * (1 - v.z / h), v.z))
def legs4(name, w, d, h, mat, kind='taper', r=.075, r1=.045, splay=0, y=0):
    """Four legs with their tops at the corners of a w x d rectangle, feet `splay` feet further out."""
    return join([leg(name, sx * w / 2, y + sy * d / 2, h, mat, kind, r, r1, (sx * splay, sy * splay)) for sx in (-1, 1) for sy in (-1, 1)], name)
def hairpin(name, x, y, h, mat, a=0, spread=.42, r=.018, lean=.12):
    """Bent-rod leg, opening along angle a, leaning outward."""
    c, s = math.cos(a), math.sin(a); f = lambda t, z: (x + c * t + s * lean * (1 - z / h), y + s * t - c * lean * (1 - z / h), z); return pipe(name, [f(-spread / 2, h), f(-.055, .1), f(-.03, .03), f(0, r), f(.03, .03), f(.055, .1), f(spread / 2, h)], r, mat, res=8)
def castor(name, x, y, mat='plastic_black', r=.09):
    """Twin-wheel castor; its stem ends about 2.3 r up."""
    o = [moved(lathe(name, [(.003, -.03), (r * .75, -.03), (r, -.018), (r, .018), (r * .75, .03), (.003, .03)], mat, 18), ry=PI / 2, x=s * .045) for s in (-1, 1)]
    return moved(K.join(o + [K.cyl(name, 0, 0, r * .3, r * 1.5, .025, mat, n=10), K.cyl(name, 0, 0, r * .95, r * 1.4, r * .55, mat, n=14, bevel=.008)], name), x, y, r)

# ---------------------------------------------------------------- cabinetry
def carcass(name, w, d, h, mat, z0=0, t=.0625, back=True, shelves=(), dividers=(), top=True, bottom=True, y=0):
    """Open box of real boards, front toward -y: sides, top, bottom, back, shelves (heights above z0), dividers (x)."""
    b = .006; x0, x1, yf, yb = -w / 2, w / 2, y - d / 2, y + d / 2; o = [wbox(name, a, a + t, yf, yb, z0, z0 + h, mat, b, along=2) for a in (x0, x1 - t)]
    if top: o.append(wbox(name, x0 + t, x1 - t, yf + .003, yb - .003, z0 + h - t, z0 + h - .001, mat, b, along=0))
    if bottom: o.append(wbox(name, x0 + t, x1 - t, yf + .003, yb - .003, z0 + .001, z0 + t, mat, b, along=0))
    if back: o.append(wbox(name, x0 + t * .5, x1 - t * .5, yb - .03, yb - .008, z0 + t * .5, z0 + h - t * .5, mat, 0, along=2))
    o += [wbox(name, x0 + t, x1 - t, yf + .02, yb - .03, z0 + s, z0 + s + t * .9, mat, b, along=0) for s in shelves]; o += [wbox(name, s - t / 2, s + t / 2, yf + .012, yb - .03, z0 + t, z0 + h - t, mat, b, along=2) for s in dividers]
    return K.join(o, name)
def front(name, x0, x1, z0, z1, y, mat, kind='slab', t=.0625, gap=.009, rail=.2, along=None, panel_mat=None):
    """Drawer or door front with a reveal all round. x0..z1 is the opening; the gap comes off here. Its back is at y, it sticks out toward -y by t.
    kind: 'slab' | 'shaker' | 'lip' (bevelled edge) | 'slats' | 'fluted'. panel_mat gives a shaker door another panel (cane, glass): returns [frame, panel]."""
    x0, x1, z0, z1 = x0 + gap, x1 - gap, z0 + gap, z1 - gap; al = along if along is not None else (0 if x1 - x0 > (z1 - z0) * 1.15 else 2)
    if kind == 'shaker':
        r = min(rail, (x1 - x0) * .3, (z1 - z0) * .3); o = [wbox(name, a, b, y - t, y, z0, z1, mat, .006, along=2) for a, b in ((x0, x0 + r), (x1 - r, x1))] + [wbox(name, x0 + r + .001, x1 - r - .001, y - t + .001, y, a, b, mat, .006, along=0) for a, b in ((z0, z0 + r), (z1 - r, z1))]
        p = wbox(name + '_panel', x0 + r - .01, x1 - r + .01, y - t * .55, y - .004, z0 + r - .01, z1 - r + .01, panel_mat or mat, 0, along=al); return [K.join(o, name), p] if panel_mat else K.join(o + [p], name)
    if kind == 'lip': return wbox(name, x0, x1, y - t, y, z0, z1, mat, .016, seg=1, along=al)
    if kind in ('slats', 'fluted'):
        sw = .11 if kind == 'slats' else .085; k = max(2, round((x1 - x0) / sw)); sw = (x1 - x0) / k; o = [wbox(name, x0, x1, y - t * .4, y, z0, z1, mat, .003, along=2)]
        for i in range(k):
            xc = x0 + sw * (i + .5)
            if kind == 'slats': o.append(wbox(name, xc - sw * .36, xc + sw * .36, y - t, y - t * .38, z0 + .004, z1 - .004, mat, .006, seg=1, along=2))
            else: rr = min(sw / 2, t * .6); o.append(grain(loft(name, [[(xc + sw / 2 * math.cos(a), y - t * .38 - rr * math.sin(a), z) for a in np.linspace(0, PI, 7)] for z in (z0 + .003, z1 - .003)], mat, sharp_deg=50), 2))
        return K.join(o, name)
    return wbox(name, x0, x1, y - t, y, z0, z1, mat, .007, along=al)
def pull(name, x, y, z, mat, kind='bar', L=.42, vertical=False):
    """Handle on a front whose face is at y. kind: 'bar' | 'knob' | 'ring' | 'edge' (finger lip) | 'cup' | 'tab' (leather)."""
    if kind == 'knob': o = [moved(lathe(name, [(.018, 0), (.02, .02), (.016, .045), (.045, .07), (.05, .09), (.03, .108), (.003, .11)], mat, 20, sharp_deg=60), rx=PI / 2)]
    elif kind == 'ring': o = [moved(lathe(name, [(.055, 0), (.055, .012), (.03, .02), (.003, .022)], mat, 20), rx=PI / 2), pipe(name, [(.07 * math.sin(a), -.03, -.05 - .07 * math.cos(a)) for a in np.linspace(0, TAU, 20, endpoint=False)], .009, mat, res=8, cyclic=True), wbox(name, -.012, .012, -.045, 0, -.012, .03, mat, .003)]
    elif kind == 'edge': o = [wbox(name, -L / 2, L / 2, -.05, 0, -.012, .006, mat, .004), wbox(name, -L / 2, L / 2, -.05, -.038, -.045, -.004, mat, .004)]
    elif kind == 'cup': o = [twosided(surface(name, [[(L / 2 * math.cos(a) * math.sin(b), -.085 * math.sin(a) * math.sin(b), .07 * math.cos(b)) for b in np.linspace(.02, PI * .58, 8)] for a in np.linspace(0, PI, 16)][::-1], mat), .008)]
    elif kind == 'tab': o = [wbox(name, -.045, .045, -.02, 0, -.09, .05, mat, .006), wbox(name, -.045, .045, -.042, -.018, -.095, .0, mat, .006)]
    else: o = [pipe(name, [(-L / 2, -.075, 0), (L / 2, -.075, 0)], .0175, mat, res=12)] + [moved(K.cyl(name, 0, 0, 0, .075, .0125, mat, n=10), rx=PI / 2, x=s * L * .38) for s in (-1, 1)]
    o = K.join(o, name)
    if vertical: moved(o, ry=PI / 2)
    return moved(o, x, y, z)

# ---------------------------------------------------------------- lamps (materials named lamp_shade or bulb_* glow when the lamp is on)
def shade(name, r0, r1, z0, z1, mat='lamp_shade', n=40, trim=None, pleat=0, spider='brass'):
    """Lampshade with a real inside, rolled rims and a wire spider. r0 bottom, r1 top radius. pleat: number of pleats. Returns [shade, metalwork]."""
    t = .012; prof = [(r0 - t, z0), (r0 - t * .3, z0 - .006), (r0, z0), (r1, z1), (r1 - t * .3, z1 + .006), (r1 - t, z1), (r0 - t, z0)]; N = pleat * 4 if pleat else n; P = []
    for i in range(N): a = TAU * i / N; k = 1 + (.02 * math.cos(pleat * a) if pleat else 0); P.append([(r * k * math.cos(a), r * k * math.sin(a), z) for r, z in prof])
    out = [sharp(surface(name, P, mat, closeu=True), 70)]; zz = z1 - .05; w = [pipe(name, [(.02 * math.cos(a), .02 * math.sin(a), zz - .03), ((r1 - .008) * math.cos(a), (r1 - .008) * math.sin(a), zz + .02)], .007, spider, res=6) for a in (0, TAU / 3, 2 * TAU / 3)] + [K.cyl(name, 0, 0, zz - .07, zz + .07, .028, spider, n=12, bevel=.006)]
    if trim: w += [lathe(name, [(r - .004, z - .02), (r + .006, z - .02), (r + .006, z + .02), (r - .004, z + .02)], trim, N) for r, z in ((r0, z0 + .02), (r1, z1 - .02))]
    out.append(K.join(w, name + '_frame')); return out
def bulb(name, x, y, z, r=.095, mat='bulb_glow', collar='brass'):
    """Bulb pointing up from a socket collar at z, about 0.4 ft tall. Returns [bulb, collar]."""
    return [lathe(name, [(.045, .05), (.05, .1), (r * .85, .19), (r, .26), (r * .85, .34), (r * .4, .385), (.003, .395)], mat, 20, x, y, z, sharp_deg=80), lathe(name + '_s', [(.003, 0), (.05, 0), (.052, .06), (.045, .07), (.003, .07)], collar, 16, x, y, z)]

# ---------------------------------------------------------------- plants and small things
def leaf(L, w, droop, acc, base, az, el, seg=5, fold=.25):
    """Append one blade to acc = ([], []): midrib fold, tapered tip, gravity droop. Turn acc into an object with leaves()."""
    V, F = acc; b = len(V); d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))); side = Vector((-math.sin(az), math.cos(az), 0)); p = Vector(base)
    for i in range(seg + 1):
        t = i / seg; hw = w / 2 * math.sin(PI * (.06 + t * .94) ** .8) if i < seg else .002; up = d.cross(side)
        V += [tuple(p + side * hw + up * hw * fold), tuple(p), tuple(p - side * hw + up * hw * fold)]; p = p + d * (L / seg); d = (d + Vector((0, 0, -droop / seg))).normalized()
        if i < seg: k = b + i * 3; F += [(k, k + 1, k + 4, k + 3), (k + 1, k + 2, k + 5, k + 4)]
def leaves(name, acc, mat): return sharp(K.mesh(name, acc[0], acc[1], mat, smooth=True), 80)       # leaf_* materials are double sided
def vase(name, pts, mat, n=32, x=0, y=0, z=0, k=4): return lathe(name, [(max(.005, r), h) for r, h in spline(pts, k)], mat, n, x, y, z)
def bowl(name, x, y, z, r, h, mat, n=32): return vase(name, [(.02, 0), (r * .4, 0), (r * .45, .02), (r * .8, h * .5), (r, h), (r * .96, h), (r * .75, h * .55), (r * .4, .06), (.01, .05)], mat, n, x, y, z, 3)
def books(name, sizes, mats, x, y, z, rot=0):
    """Stack of real books (w, d, thickness): covers and page blocks."""
    obs = []
    for i, ((w, d, t), m) in enumerate(zip(sizes, mats)):
        b = [wbox(name, -w / 2, w / 2, -d / 2, d / 2, dz, dz + .015, m, .003) for dz in (0, t - .015)] + [wbox(name, -w / 2, -w / 2 + .02, -d / 2, d / 2, .012, t - .012, m, .003), wbox(name, -w / 2 + .015, w / 2 - .02, -d / 2 + .02, d / 2 - .02, .012, t - .012, 'label_white', 0)]
        obs += [moved(q, x, y, z, rz=rot + .12 * (-1) ** i) for q in b]; z += t + .002
    return K.join(obs, name)
