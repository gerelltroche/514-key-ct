"""Staging, as in the walkthrough photos. Group furn, no component. Nothing here comes with the house.
Every piece is built in local coordinates (front = -y, origin on the floor), then placed.
Pillows and duvets are cloth simulations cached in tools/v2/data/soft.npz; delete that file to run them again."""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix, Euler, noise
K = None
PI = math.pi
SOFT = None
PILE = []

# wall faces that carry art or have furniture against them (interior partitions are 0.4 ft thick)
NW = 36.88      # north wall of the family room, room side

# table lamps: name, x, y, bulb height, relative brightness. lights.py puts one lamp-layer source in each.
LAMPS = [('Living room, side table lamp', 44.75, 11.0, 3.92, 1), ('Living room, corner lamp', 54.75, 11.45, 3.92, .8),
         ('Family room, lamp by the hall', 21.45, 35.55, 3.88, 1), ('Family room, lamp by the sliders', 21.45, 45.0, 3.88, .8),
         ('Primary bedroom, right nightstand lamp', 51.35, 34.05, 3.78, .8), ('Primary bedroom, left nightstand lamp', 51.35, 42.35, 3.78, .8),
         ('Bedroom 2, nightstand lamp', 53.55, 23.05, 3.78, 1)]

# ---------------------------------------------------------------- helpers
def tag(o, label, room): return K.tag(o, None, 'Staging: ' + label + ' (not included)', 'furn', room=room)
def put(o, x, y, z=0, rot=0, tilt=(0, 0)):
    o.location = (x, y, z); o.rotation_euler = (tilt[0], tilt[1], rot); return o
def dup(o, x, y, z=0, rot=0, tilt=(0, 0)): return put(K.link(o.copy()), x, y, z, rot, tilt)
def grain(o):
    """Feet UVs with v along the longest side: the wood textures run along v."""
    me = o.data; C = np.array([tuple(v.co) for v in me.vertices]); ax = int(np.argmax(C.max(0) - C.min(0))); uv = me.uv_layers['UVMap'].data; jit = float(C[0].sum()) * .37 % 1.7
    for p in me.polygons:
        n = [abs(q) for q in p.normal]; f = n.index(max(n)); r = [k for k in range(3) if k != f]
        a, b = (sum(r) - ax, ax) if ax in r else r
        for li in p.loop_indices: c = C[me.loops[li].vertex_index]; uv[li].uv = (c[a] + jit, c[b])
    return o
def wbox(name, x0, x1, y0, y1, z0, z1, mat, bevel=0, seg=2, rot=0, pivot=None):
    """K.box, with the grain along the length for wood and the UVs laid before any turn."""
    o = K.box(name, x0, x1, y0, y1, z0, z1, mat, bevel=bevel, seg=seg)
    if mat.startswith('wood'): grain(o)
    if rot: p = Matrix.Translation(((pivot or ((x0 + x1) / 2,))[0], pivot[1] if pivot else (y0 + y1) / 2, 0)); o.data.transform(p @ Matrix.Rotation(rot, 4, 'Z') @ p.inverted())
    return o
def moved(o, x=0, y=0, z=0, rx=0, ry=0, rz=0):
    """Bake a transform into the mesh (UVs stay with the cloth)."""
    o.data.transform(Matrix.Translation((x, y, z)) @ Euler((rx, ry, rz)).to_matrix().to_4x4()); return o
def recalc(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o
def twosided(o, t=.012):
    """Give an open sheet a back, so it can be seen from both sides without a double-sided material."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update(); g = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])['geom']
    for v in g:
        if isinstance(v, bmesh.types.BMVert): v.co -= v.normal * t
    bmesh.ops.reverse_faces(bm, faces=[f for f in g if isinstance(f, bmesh.types.BMFace)]); bm.to_mesh(o.data); bm.free(); o.data.shade_smooth(); return o
def grid_mesh(name, P, mat, closeu=False, closev=False, smooth=True, uv=None):
    """Surface from an array P[i][j] of points. uv: optional array of feet coordinates."""
    P = np.asarray(P, float); n, m = P.shape[:2]; F = []; ij = []
    for i in range(n if closeu else n - 1):
        for j in range(m if closev else m - 1):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; ij.append(q); F.append([(a % n) * m + (b % m) for a, b in q])
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in P.reshape(-1, 3)], [], F); me.update()
    me.materials.append(K.M(mat)); o = K.link(bpy.data.objects.new(name, me))
    if uv is None:
        du = np.linalg.norm(np.diff(P, axis=0, append=P[:1]), axis=2).max(axis=1); dv = np.linalg.norm(np.diff(P, axis=1, append=P[:, :1]), axis=2).max(axis=0)
        cu = np.concatenate([[0], np.cumsum(du)]); cv = np.concatenate([[0], np.cumsum(dv)]); f = lambda a, b: (cu[a], cv[b])
    else: f = lambda a, b: tuple(uv[a % n][b % m])
    ul = me.uv_layers.new(name='UVMap')
    for p, q in zip(me.polygons, ij):
        for li, (a, b) in zip(p.loop_indices, q): ul.data[li].uv = f(a, b)
    if closev: recalc(o)
    if smooth: me.shade_smooth()
    return o
def lathe(name, prof, mat, n=28, x=0, y=0, z=0, rib=0, ribn=0):
    """Profile [(r, z), ...] from the bottom up the outside, outward normals. rib: relative depth of vertical ribbing."""
    P = []
    for i in range(n):
        a = 2 * PI * i / n; k = 1 + rib * math.cos(ribn * a); P.append([(x + r * k * math.cos(a), y + r * k * math.sin(a), z + h) for r, h in prof])
    o = grid_mesh(name, P, mat, closeu=True); o.data.set_sharp_from_angle(angle=math.radians(60)); return o
def spline(pts, k=5):
    p = [np.array(q, float) for q in pts]; p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]; out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, k, endpoint=False): out.append(.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t * t + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    return [tuple(q) for q in out + [p[-2]]]
def vase(name, pts, mat, n=26, x=0, y=0, z=0, k=4): return lathe(name, [(max(.005, r), h) for r, h in spline(pts, k)], mat, n, x, y, z)
def softbox(name, w, d, h, mat, r=.1, puff=(0, 0, 0), n=(10, 10, 4), wob=.012, seed=0, shape=None):
    """Upholstered block centred on x,y with its base at z=0: rounded edges, crowned faces, slight unevenness. puff = crown per axis in feet."""
    bm = bmesh.new(); idx = {}; half = Vector((w / 2, d / 2, h / 2)); r = min(r, *(half * .98)); off = Vector((seed * 7.3, seed * 3.1, seed))
    def T(i, k): t = i / k * 2 - 1; return math.copysign(abs(t) ** .72, t) if k > 3 else t      # denser rings toward the edges
    def vert(c):
        key = tuple(round(q, 5) for q in c)
        if key in idx: return idx[key]
        p = Vector([c[k] * half[k] for k in range(3)]); inner = Vector([max(-half[k] + r, min(half[k] - r, p[k])) for k in range(3)]); e = p - inner
        q = inner + e.normalized() * r if e.length > 1e-6 else p.copy()
        for k in range(3):
            a, b = c[(k + 1) % 3], c[(k + 2) % 3]
            if puff[k]: q[k] += c[k] * puff[k] * (1 - abs(a) ** 2.4) * (1 - abs(b) ** 2.4)
        if wob: q += Vector([noise.noise(q * 1.7 + off + Vector(s)) for s in ((0, 0, 0), (9, 0, 0), (0, 9, 0))]) * wob
        q.z += h / 2
        if shape: q = Vector(shape(q))
        idx[key] = bm.verts.new(q); return idx[key]
    for ax in range(3):
        a, b = (ax + 1) % 3, (ax + 2) % 3
        for s in (-1, 1):
            for i in range(n[a]):
                for j in range(n[b]):
                    q = []
                    for ii, jj in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        c = [0, 0, 0]; c[ax] = s; c[a] = T(ii, n[a]); c[b] = T(jj, n[b]); q.append(vert(c))
                    bm.faces.new(q if s > 0 else q[::-1])
    return K.from_bm(name, bm, mat, smooth=True)
def piping(name, w, d, z, mat, r=.018, rad=.12, x=0, y=0):
    pts = []
    for cx, cy, a0 in ((w / 2 - rad, d / 2 - rad, 0), (-w / 2 + rad, d / 2 - rad, PI / 2), (-w / 2 + rad, -d / 2 + rad, PI), (w / 2 - rad, -d / 2 + rad, 1.5 * PI)):
        for t in range(4): a = a0 + t * PI / 6; pts.append((x + cx + rad * math.cos(a), y + cy + rad * math.sin(a), z))
    return K.tube(name, pts, r, mat, res=2, cyclic=True)
def bar(name, p, q, a, b, mat, bev=.012):
    """Square stock a by b from point p to q."""
    p, q = Vector(p), Vector(q); L = (q - p).length; o = wbox(name, -a / 2, a / 2, -b / 2, b / 2, 0, L, mat, bevel=bev, seg=1)
    o.data.transform(Matrix.Translation(p) @ (q - p).to_track_quat('Z', 'Y').to_matrix().to_4x4()); return o
def blob(name, x, y, z, r, mat, rough=.3, f=22, sub=2, seed=0):
    """Small irregular ball: moss, flower head."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in bm.verts: v.co = v.co * (1 + rough * noise.noise(v.co * f + Vector((seed, 0, 0)))) + Vector((x, y, z))
    return K.from_bm(name, bm, mat, smooth=True)

# ---------------------------------------------------------------- cloth, simulated once in metres
def _cloth(verts, faces, frames, pressure=0, shrink=0, colliders=(), mass=.3, tension=15, bend=.5, grav=1):
    sc = bpy.context.scene; col = sc.collection; me = bpy.data.meshes.new('sim'); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    o = bpy.data.objects.new('sim', me); col.objects.link(o); extra = []
    for lo, hi in colliders:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts: v.co = Vector([lo[k] + (v.co[k] + .5) * (hi[k] - lo[k]) for k in range(3)])
        if hi[2] > .1: K.bevel_bm(bm, .05, 3)
        m2 = bpy.data.meshes.new('col'); bm.to_mesh(m2); bm.free(); c = bpy.data.objects.new('col', m2); col.objects.link(c); extra.append(c)
        c.modifiers.new('C', 'COLLISION'); c.collision.thickness_outer = .012; c.collision.cloth_friction = 25
    m = o.modifiers.new('Cloth', 'CLOTH'); s = m.settings; s.quality = 8; s.mass = mass; s.tension_stiffness = s.compression_stiffness = tension; s.shear_stiffness = tension / 2; s.bending_stiffness = bend
    s.effector_weights.gravity = grav; s.shrink_min = shrink; s.air_damping = 2
    if pressure: s.use_pressure = True; s.uniform_pressure_force = pressure
    m.collision_settings.use_collision = bool(colliders); m.collision_settings.distance_min = .008; m.point_cache.frame_end = frames
    for f in range(1, frames + 1): sc.frame_set(f)
    ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); em = ev.to_mesh(); out = np.array([tuple(v.co) for v in em.vertices]); ev.to_mesh_clear()
    for q in [o] + extra: bpy.data.objects.remove(q)
    sc.frame_set(1); return out
PN = 20; DN = (64, 58)
def _pillow_faces(n=PN):
    g = n + 1; ids = {}; k = 0; F = []
    for s in (1, -1):
        for i in range(g):
            for j in range(g):
                if s < 0 and (i in (0, n) or j in (0, n)): ids[(s, i, j)] = ids[(1, i, j)]
                else: ids[(s, i, j)] = k; k += 1
    for s in (1, -1):
        for i in range(n):
            for j in range(n):
                q = [ids[(s, i, j)], ids[(s, i + 1, j)], ids[(s, i + 1, j + 1)], ids[(s, i, j + 1)]]; F.append(q if s > 0 else q[::-1])
    return ids, k, F
def simulate():
    path = os.path.join(K.V2, 'data', 'soft.npz')
    if os.path.exists(path): return dict(np.load(path))
    out = {}; ids, k, F = _pillow_faces()
    for v in range(2):
        V = np.zeros((k, 3)); rnd = random.Random(v)
        for (s, i, j), a in ids.items():
            u, w = i / PN * 2 - 1, j / PN * 2 - 1; V[a] = (u * .25, w * .25, s * .03 * (1 - u ** 4) * (1 - w ** 4) + rnd.uniform(-.002, .002))
        out[f'pillow{v}'] = _cloth(V, F, 42, pressure=(5.5, 4)[v], shrink=-.04 * v, grav=0, tension=12, bend=.15)
    for name, bw, bl, top, over in (('duvet_king', 1.95, 2.04, .625, .48), ('duvet_queen', 1.53, 2.03, .625, .46)):
        nx, ny = DN; W, L = bw + 2 * over, bl * .74 + over; V = []
        for i in range(nx + 1):
            for j in range(ny + 1): x, y = (i / nx - .5) * W, -over + j / ny * L; V.append((x, y, top + .05 + .02 * noise.noise(Vector((x * 5, y * 5, 1)))))
        Fq = [(i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1) for i in range(nx) for j in range(ny)]
        out[name] = _cloth(V, Fq, 75, colliders=[((-bw / 2, 0, .1), (bw / 2, bl, top)), ((-3, -3, -.2), (3, 3, .015))], mass=.5, tension=14, bend=2.2)
    np.savez_compressed(path, **{a: b.astype(np.float32) for a, b in out.items()}); return out
def pillow(name, size, mat, thick=1, kind=0, stripe=None, h=None):
    """Throw pillow lying flat, centred; cushions() stands it up. Stripes alternate a second material by grid column."""
    ids, k, F = _pillow_faces(); P = SOFT[f'pillow{kind}'].astype(float); ext = np.abs(P).max(axis=0); P[:, 0] *= size / 2 / ext[0]; P[:, 1] *= (h or size) / 2 / ext[1]; P[:, 2] *= .27 * thick * min(size, h or size) / ext[2]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in P], [], F); me.update(); me.materials.append(K.M(mat)); K.box_uv(me)
    if stripe:
        me.materials.append(K.M(stripe))
        for n, p in enumerate(me.polygons): p.material_index = 1 if (n % PN) % 3 == 1 else 0
    me.shade_smooth(); return K.link(bpy.data.objects.new(name, me))
def duvet(name, key, mat, tuft=0):
    """Simulated cover in feet; loft between stitch lines is added along the normals. Returns the object and its point grid."""
    nx, ny = DN; P = SOFT[key].astype(float).reshape(nx + 1, ny + 1, 3) * 3.28084
    N = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
    U = np.concatenate([np.zeros((1, ny + 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), axis=0)]); V = np.concatenate([np.zeros((nx + 1, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), axis=1)], axis=1); loft = np.zeros_like(U)
    for i in range(nx + 1):
        for j in range(ny + 1):
            a, b = U[i, j], V[i, j]; q = .05 + .085 * noise.noise(Vector((a * .95, b * .8, 3))) - .075 * max(0, 1 - 4.5 * abs(noise.noise(Vector((a * .75 + .5 * b, b * .55 - .3 * a, 8))))) + .025 * noise.noise(Vector((a * 2.6 + b, b * 1.5, 5)))
            if tuft: q = q * .6 + .13 * (abs(math.sin(PI * a / tuft)) * abs(math.sin(PI * b / tuft))) ** .5
            loft[i, j] = max(-.01, q)
    P = P + N * loft[..., None]; P[..., 2] = np.maximum(P[..., 2], .05)
    return grid_mesh(name, P, mat, uv=np.stack([U, V], axis=2)), P

# ---------------------------------------------------------------- plants, lamps, art, small things
def leaf(L, w, droop, acc, base, az, el, seg=5, fold=.25):
    """Append one blade to (verts, faces): midrib fold, tapered tip, gravity droop."""
    V, F = acc; b = len(V); d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))); side = Vector((-math.sin(az), math.cos(az), 0)); p = Vector(base)
    for i in range(seg + 1):
        t = i / seg; hw = w / 2 * math.sin(PI * (.06 + t * .94) ** .8) if i < seg else .002; up = d.cross(side)
        V += [tuple(p + side * hw + up * hw * fold), tuple(p), tuple(p - side * hw + up * hw * fold)]; p = p + d * (L / seg); d = (d + Vector((0, 0, -droop / seg))).normalized()
        if i < seg: k = b + i * 3; F += [(k, k + 1, k + 4, k + 3), (k + 1, k + 2, k + 5, k + 4)]
def leaves(name, acc, mat): return K.mesh(name, acc[0], acc[1], mat, smooth=True)
def spray(name, x, y, z, stems, mat, L=1.1, ll=.2, lw=.09, seed=1, spread=.7, pairs=9):
    """Cut branches in a vase: thin stems with paired leaves."""
    rnd = random.Random(seed); acc = ([], []); obs = []
    for s in range(stems):
        az = s * 2.4 + rnd.uniform(-.3, .3); out = spread * rnd.uniform(.35, 1); LL = L * rnd.uniform(.75, 1.1)
        pts = [(x + math.cos(az) * out * LL * t ** 1.5, y + math.sin(az) * out * LL * t ** 1.5, z + LL * t * (1 - .3 * out * t)) for t in (0, .2, .4, .6, .8, 1)]
        obs.append(K.tube(name, pts, .009, 'bark_oak', res=2)); pp = [Vector(p) for p in pts]
        for k in range(pairs):
            f = (.22 + .78 * k / (pairs - 1)) * 5; i = min(4, int(f)); p = pp[i].lerp(pp[i + 1], f - i)
            for sd in (-1, 1): leaf(ll * rnd.uniform(.7, 1.15), lw, .5, acc, p, az + sd * rnd.uniform(.7, 1.6) + rnd.uniform(-.4, .4), rnd.uniform(-.1, .8), seg=3)
    return K.join(obs + [leaves(name, acc, mat)], name)
def floor_plant(name):
    """Tall broad-leaf plant in a white pot, about 5.5 ft."""
    rnd = random.Random(11); acc = ([], []); obs = [lathe(name, [(.02, .03), (.5, .03), (.58, .1), (.72, .9), (.75, 1.2), (.72, 1.23), (.68, 1.18), (.66, 1.0)], 'ceramic_white', 32), K.cyl(name, 0, 0, .95, 1.05, .66, 'mulch', n=20)]
    for s in range(5):
        a = s * 1.3; h = (4.6, 3.9, 3.4, 4.2, 2.9)[s]; c, q = math.cos(a), math.sin(a)
        obs.append(K.tube(name, [(.12 * c, .12 * q, 1), (.22 * c, .22 * q, 1 + h * .5), (.5 * c, .5 * q, h + .6)], .025, 'bark_palm', res=4, bend=1))
        for k in range(11): t = .3 + .7 * k / 10; leaf(rnd.uniform(.8, 1.2), rnd.uniform(.24, .33), rnd.uniform(.7, 1.6), acc, ((.12 + t * t * .38) * c, (.12 + t * t * .38) * q, 1 + (h - .4) * t), k * 2.4 + s, rnd.uniform(.1, 1.0))
    return K.join(obs + [leaves(name, acc, 'leaf_dark')], name)
def bouquet(name, x, y, z):
    obs = [spray(name, x, y, z, 7, 'leaf_green', L=.62, ll=.2, lw=.12, seed=4, spread=.95, pairs=5)]
    return K.join(obs + [blob(name, x + .2 * math.cos(i * 1.7 + .5), y + .2 * math.sin(i * 1.7 + .5), z + .3 + .08 * (i % 2), .19, 'ceramic_white', .16, 17, 3, i) for i in range(4)], name)
def lamp(name, base='jug', shade_r=(.62, .78), hs=.8, h=2.3):
    """Table lamp standing at z=0. shade_r = top, bottom."""
    prof = {'jug': [(.02, 0), (.42, 0), (.46, .04), (.47, .5), (.44, .78), (.30, .98), (.14, 1.08), (.10, 1.18), (.10, 1.26)],
            'gourd': [(.02, 0), (.3, 0), (.33, .05), (.44, .3), (.42, .55), (.24, .8), (.17, .92), (.2, 1.04), (.13, 1.18), (.08, 1.26)],
            'column': [(.02, 0), (.3, 0), (.31, .08), (.2, .13), (.17, .3), (.22, .7), (.2, 1.0), (.09, 1.15), (.08, 1.26)]}[base]
    b = h - hs + .02; body = [(max(.005, r), z * b / 1.26) for r, z in spline(prof, 4)]; r1, r0 = shade_r; z0, z1 = h - hs, h; ribs = dict(rib=.022, ribn=16) if base == 'jug' else {}
    obs = [lathe(name, body, 'ceramic_white', 48 if ribs else 32, **ribs), K.cyl(name, 0, 0, b - .02, h - .06, .02, 'nickel', n=8), lathe(name, [(r0 - .012, z0), (r0, z0), (r1, z1), (r1 - .012, z1), (r0 - .012, z0)], 'lamp_shade', 40)]
    obs += [K.tube(name, [(0, 0, h - .06), (r1 * math.cos(a), r1 * math.sin(a), h - .06)], .008, 'nickel', res=2) for a in (0, 2.09, 4.19)]
    return K.join(obs, name)
def art(name, w, h, mat, frame='black_metal', fw=.05, depth=.12, border=0):
    """Framed picture facing -y, centre at the origin; the back is open against the wall. border: white mat width."""
    ft = K.MATS.get(mat, {}).get('tile', [1, 1]); P = [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)]
    c = K.mesh(name, [(x * (1 - 2 * border / w), -depth + .02, z * (1 - 2 * border / h)) for x, y, z in P], [(0, 1, 2, 3)], mat, uv=False); ul = c.data.uv_layers.new(name='UVMap')
    for li, q in zip(c.data.polygons[0].loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))): ul.data[li].uv = (q[0] * ft[0], q[1] * ft[1])
    obs = [c]
    if border: obs.append(K.mesh(name, [(x, -depth + .03, z) for x, y, z in P], [(0, 1, 2, 3)], 'label_white'))
    for x0, x1, z0, z1 in ((-w / 2 - fw, w / 2 + fw, h / 2, h / 2 + fw), (-w / 2 - fw, w / 2 + fw, -h / 2 - fw, -h / 2), (-w / 2 - fw, -w / 2, -h / 2, h / 2), (w / 2, w / 2 + fw, -h / 2, h / 2)): obs.append(wbox(name, x0, x1, -depth, -.005, z0, z1, frame, bevel=.008, seg=1))
    return K.join(obs, name)
def horizon(name, w, h):
    """Shore print: pale teal sky, an ochre band, white below, with uneven painted edges."""
    a = art(name, w, h, 'paint_teal', 'ceramic_white', .03); y = -.104; o = [a]
    for k, (z0, z1, m) in enumerate(((-.5, -.2, 'ceramic_white'), (-.215, .0, 'paint_ochre'))):
        e = lambda z, u, s: h * (z + (.012 * noise.noise(Vector((u * 9, s, 0))) if z > -.5 else 0)); u = [i / 24 - .5 for i in range(25)]
        o.append(grid_mesh(name, [[(t * w, y - .002 * k, e(z0, t, k)), (t * w, y - .002 * k, e(z1, t, k + 1))] for t in u], m))
    return K.join(o, name)
def pair(name, gap, w, h, *a):
    """Two prints side by side; the second shows the picture turned over so they are not twins."""
    p, q = art(name, w, h, *a), art(name, w, h, *a)
    t = K.MATS.get(a[0], {}).get('tile', [1, 1])
    for d in q.data.uv_layers['UVMap'].data[:4]: d.uv = (t[0] - d.uv[0], t[1] - d.uv[1])      # the picture is the first face
    moved(p, -gap / 2); moved(q, gap / 2); return K.join([p, q], name)
def rug(name, w, d, mat, z=.02, th=.035, fringe=False, seed=0):
    """w along local x (texture u), d along y. Edges lie flat, the field is very slightly uneven."""
    ft = K.MATS.get(mat, {}).get('tile', [8, 10]); nx, ny = 16, 20; P = np.zeros((nx + 1, ny + 1, 3)); UV = np.zeros((nx + 1, ny + 1, 2))
    for i in range(nx + 1):
        for j in range(ny + 1): x, y = (i / nx - .5) * w, (j / ny - .5) * d; e = 0 < i < nx and 0 < j < ny; P[i, j] = (x, y, z + th + e * .008 * (1 + noise.noise(Vector((x * .7, y * .7, seed))))); UV[i, j] = (i / nx * ft[0], j / ny * ft[1])
    ring = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]; V = []; F = []
    for i, (x, y) in enumerate(ring): V += [(x, y, z), (x, y, z + th)]; j = (i + 1) % 4; F.append((i * 2, j * 2, j * 2 + 1, i * 2 + 1))
    obs = [grid_mesh(name, P, mat, uv=UV), K.mesh(name, V, F, 'fabric_cream')]
    if fringe:                                                                       # knotted tassels on the two short ends
        n = int(w / .42)
        for s in (-1, 1):
            for i in range(n):
                t = lathe(name, [(.03, 0), (.045, .04), (.03, .09), (.06, .2), (.075, .3), (.01, .3)], 'fabric_cream', 6)
                t.data.transform(Matrix.Translation(((i + .5) / n * w - w / 2, s * d / 2, z + .024)) @ Matrix.Rotation(.15 * math.sin(i * 7.1), 4, 'Z') @ Matrix.Diagonal((1, 1, .4, 1)) @ Matrix.Rotation(-s * PI / 2, 4, 'X')); obs.append(t)
    return K.join(obs, name)
def books(name, sizes, mats, x, y, z, rot=0):
    obs = []
    for i, ((w, d, t), m) in enumerate(zip(sizes, mats)):
        r = rot + .12 * (-1) ** i
        for dz in (0, t - .015): obs.append(wbox(name, x - w / 2, x + w / 2, y - d / 2, y + d / 2, z + dz, z + dz + .015, m, rot=r))
        obs += [wbox(name, x - w / 2, x - w / 2 + .02, y - d / 2, y + d / 2, z + .015, z + t - .015, m, rot=r, pivot=(x, y, 0)), wbox(name, x - w / 2 + .02, x + w / 2 - .02, y - d / 2 + .02, y + d / 2 - .02, z + .015, z + t - .015, 'label_white', rot=r)]; z += t + .002
    return K.join(obs, name)
def bowl(name, x, y, z, r, h, mat, n=28): return vase(name, [(.02, 0), (r * .4, 0), (r * .45, .02), (r * .8, h * .5), (r, h), (r * .96, h), (r * .75, h * .55), (r * .4, .06), (.01, .05)], mat, n, x, y, z, 3)

# ---------------------------------------------------------------- seating
def sofa(name, W, D, mat, seats, chaise=0, armw=.42, arm_h=1.95, back_h=2.55):
    """Front faces -y, centred on x, back at y=D/2. chaise: extra length of the +x seat toward the front."""
    obs = []; z0 = .42; iw = W - 2 * armw; yb, yf = D / 2, -D / 2
    obs += [moved(softbox(name, W - .06, D - .1, .62, mat, r=.06, n=(14, 6, 3), wob=.006), 0, 0, z0), moved(softbox(name, W - .1, .62, back_h - z0 - .12, mat, r=.12, puff=(0, .03, .03), n=(16, 4, 8), seed=2), 0, yb - .34, z0 + .1)]
    for s in (-1, 1): obs.append(moved(softbox(name, armw, D - .02, arm_h - z0, mat, r=.13, puff=(.02, .02, .03), n=(5, 12, 8), seed=3 + s), s * (W / 2 - armw / 2), 0, z0))
    cw = iw / seats
    for i in range(seats):
        x = -iw / 2 + cw * (i + .5); ext = chaise if chaise and i == seats - 1 else 0; dl = D - .85 + ext; yc = yf + .04 - ext + dl / 2; xw = armw - .03 if ext else 0
        obs += [moved(softbox(name, cw - .015, dl, .52, mat, r=.12, puff=(.012, .035, .06), n=(10, 12, 5), seed=5 + i), x, yc, z0 + .6), piping(name, cw - .06, dl - .05, z0 + 1.07, mat, r=.014, rad=.14, x=x, y=yc)]
        if ext: obs += [moved(softbox(name, cw + armw - .02, ext + .2, .62, mat, r=.06, n=(8, 8, 3), wob=.006), x + armw / 2 - .02, yf - ext / 2 + .1, z0), moved(softbox(name, armw - .02, ext + .1, .5, mat, r=.1, n=(4, 8, 4), seed=8), W / 2 - armw / 2, yf - ext / 2 + .06, z0 + .6)]
        obs.append(moved(softbox(name, cw - .03, .6, 1.35, mat, r=.2, puff=(.02, .12, .05), n=(10, 5, 9), seed=11 + i, wob=.03), x, yb - .82, z0 + 1.1, rx=-.16))
    lx = [(-W / 2 + .3, yf + .25), (W / 2 - .3, yf + .25 - chaise), (-W / 2 + .3, yb - .25), (W / 2 - .3, yb - .25)] + ([(W / 2 - armw - cw + .25, yf + .25 - chaise)] if chaise else [])
    return K.join(obs + [wbox(name, x - .1, x + .1, y - .1, y + .1, .055, z0 + .02, 'wood_dark', bevel=.012, seg=1) for x, y in lx], name)
def sling_chair(name):
    """Black rod frame with loose cream cushions, 2.5 ft wide."""
    m = 'black_metal'; r = .034; w = 1.2; obs = []; g = .055 + r
    for s in (-1, 1):
        x = s * w; obs += [K.tube(name, [(x, -1.15, g), (x, -1.2, 1.95), (x, 1.05, 2.0), (x, 1.3, g)], r, m, res=6), K.tube(name, [(x, -1.17, .95), (x, 1.15, .72)], r * .9, m, res=6), wbox(name, x - .075, x + .075, -1.18, .85, 1.99, 2.05, 'wood_oak', bevel=.015)]
    for y, z in ((-1.17, .95), (1.13, .72), (1.05, 2.0), (1.3, g)): obs.append(K.tube(name, [(-w, y, z), (w, y, z)], r * .9, m, res=6))
    obs += [moved(softbox(name, 2.16, 2.15, .06, 'fabric_cream', r=.02, n=(6, 6, 2)), 0, -.05, .8, rx=-.1), moved(softbox(name, 2.18, 2.2, .5, 'fabric_cream', r=.2, puff=(.03, .04, .09), n=(12, 12, 5), wob=.04, seed=1), 0, -.12, .86, rx=-.1)]
    obs.append(moved(softbox(name, 2.14, .5, 1.75, 'fabric_cream', r=.2, puff=(.03, .1, .06), n=(12, 5, 11), wob=.05, seed=2), 0, .74, 1.05, rx=-.36)); return K.join(obs, name)
def slat_chair(name):
    """Oak dining chair: raked posts, three bowed slats, upholstered seat."""
    m = 'wood_table'; obs = []; w0, w1 = .82, .76
    for s in (-1, 1): obs += [bar(name, a, b, u, v, m) for a, b, u, v in (((s * w0, -.78, 0), (s * w0, -.74, 1.42), .14, .14), ((s * w1, .92, 0), (s * w1, .8, 1.42), .14, .12), ((s * w1, .8, 1.36), (s * w1, .98, 2.75), .12, .14), ((s * w0, -.74, 1.3), (s * w1, .8, 1.3), .08, .22), ((s * w0, -.76, .62), (s * w1, .86, .62), .07, .07))]
    obs += [wbox(name, -w0, w0, -.78, -.7, 1.19, 1.41, m, bevel=.01), wbox(name, -w1, w1, .76, .84, 1.19, 1.41, m, bevel=.01)]
    for z in (1.92, 2.26, 2.6):
        P = []
        for i in range(9): t = i / 8 * 2 - 1; x = t * w1; y = .8 + (z - 1.36) * .13 + .1 * (1 - t * t); P.append([(x, y - .028, z - .085), (x, y - .028, z + .085), (x, y + .028, z + .085), (x, y + .028, z - .085)])
        obs.append(grain(grid_mesh(name, P, m, closev=True, smooth=False)))
    return K.join(obs + [moved(softbox(name, 1.78, 1.66, .24, 'fabric_cream', r=.09, puff=(0, 0, .05), n=(8, 8, 4)), 0, 0, 1.4)], name)
def nook_chair(name):
    """Dark frame, cream upholstered seat and back panel."""
    m = 'wood_dark'; obs = []
    for s in (-1, 1): obs += [bar(name, a, b, u, v, m) for a, b, u, v in (((s * .8, -.75, 0), (s * .76, -.7, 1.4), .13, .13), ((s * .76, 1.0, 0), (s * .76, .74, 1.42), .14, .12), ((s * .76, .74, 1.38), (s * .76, 1.02, 3.0), .12, .13), ((s * .77, -.7, 1.3), (s * .76, .76, 1.3), .09, .2))]
    obs += [wbox(name, -.77, .77, -.75, -.66, 1.2, 1.4, m, bevel=.01), wbox(name, -.76, .76, .8, .87, .65, .75, m, bevel=.01)]
    return K.join(obs + [moved(softbox(name, 1.72, 1.62, .3, 'fabric_cream', r=.1, puff=(0, 0, .05), n=(8, 8, 4)), 0, -.02, 1.38), moved(softbox(name, 1.4, .2, 1.2, 'fabric_cream', r=.08, puff=(0, .04, .01), n=(8, 4, 8), seed=4), 0, .83, 1.78, rx=-.17)], name)
def shell_seat(name, mat, R, th, h_back, h_front, z0, open_a, lean=.12, n=26):
    """Tub-chair shell: thick padded wall round the back and sides, open toward -y. open_a: half opening angle."""
    P = []; e = lambda c: math.copysign(abs(c) ** .55, c)
    for i in range(n + 1):
        t = i / n * 2 - 1; a = PI / 2 + t * (PI - open_a); k = .5 - .5 * math.cos(PI * min(1, (1 - abs(t)) * 1.9)); h = h_front + (h_back - h_front) * k; ring = []; end = min(1, (1 - abs(t)) * n / 4 + .35)
        for j in range(14):
            q = 2 * PI * j / 14; zz = z0 + h / 2 + e(math.sin(q)) * h / 2; rr = R + e(math.cos(q)) * th / 2 * end + lean * (zz - z0) * (.4 + .6 * k); ring.append((rr * math.cos(a), rr * math.sin(a), zz + .012 * noise.noise(Vector((a * 3, zz * 3, 0)))))
        P.append(ring)
    o = grid_mesh(name, P, mat, closev=True); bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    for b in (0, n): bm.faces.new([bm.verts[b * 14 + j] for j in range(14)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.shade_smooth(); return o
def barrel_chair(name, mat='fabric_brown'):
    obs = [K.cyl(name, 0, 0, .02, .16, .85, 'plastic_black', n=36, bevel=.02), lathe(name, [(.3, .14), (1.12, .16), (1.18, .24), (1.2, .7), (1.15, .82), (.02, .84)], mat, 36), shell_seat(name, mat, 1.12, .36, 1.78, 1.22, .62, .62, lean=.1)]
    return K.join(obs + [moved(softbox(name, 1.95, 2.05, .5, mat, r=.16, puff=(.02, .03, .07), n=(10, 10, 5), shape=lambda q: (q.x * (1 - .16 * max(0, q.y)), q.y, q.z)), 0, -.18, .82)], name)
def bar_stool(name):
    m = 'black_metal'; obs = [lathe(name, [(.02, .005), (.72, .005), (.74, .025), (.70, .05), (.2, .1), (.11, .16), (.09, .3), (.09, 1.25), (.07, 1.27), (.07, 2.2), (.02, 2.2)], m, 36), K.cyl(name, 0, 0, 2.15, 2.24, .38, m, n=20)]
    obs += [K.tube(name, [(-.09, 0, .95), (-.42, -.1, .95), (-.45, -.55, .95), (.45, -.55, .95), (.42, -.1, .95), (.09, 0, .95)], .032, m, res=6), moved(softbox(name, 1.4, 1.36, .42, 'fabric_bar', r=.18, puff=(0, .03, .05), n=(10, 10, 5)), 0, -.05, 2.2)]
    return K.join(obs + [shell_seat(name, 'fabric_bar', .72, .2, 1.18, .34, 2.34, .78, lean=.17, n=22)], name)
def bed(name, W, L, key, head_h, head_mat, tuft=0, slats=0, foldover=True):
    """Head at +y, foot toward -y, origin at the middle of the foot edge."""
    obs = [wbox(name, -W / 2 + .06, W / 2 - .06, .06, L - .02, .1, 1.1, 'fabric_cream', bevel=.03), moved(softbox(name, W, L, 1.0, 'bedding_white', r=.14, n=(8, 8, 3), wob=0), 0, L / 2, 1.05)]
    dv, P = duvet(name, key, 'bedding_white', tuft); obs.append(dv); nx, ny = P.shape[:2]
    if foldover:                                                                      # the top edge turned back over itself
        rows = []
        for i in range(nx):
            row = []; low = P[i, ny - 1, 2] < 1.95; sx = math.copysign(.06, P[i, ny - 1, 0]) if low else 0
            for n_, j in enumerate(range(ny - 10, ny)): u = n_ / 9; lift = .1 * math.sin(PI * min(1, u + .1)) ** .5 + .03; row.append(tuple(P[i, j] + np.array((math.copysign(lift, P[i, j, 0]) if low else 0, 0, 0 if low else lift))))
            x, y, z = P[i, ny - 1]; row += [(x + sx * .5, y + .07, z + .03), (x, y + .02, z - .04)]; rows.append(row)
        obs.append(grid_mesh(name, rows, 'bedding_white'))
    obs.append(moved(softbox(name, W - .1, 1.6, .12, 'bedding_white', r=.05, n=(12, 5, 2), wob=.02), 0, L - .95, 2.0))
    if slats: hh = (head_h - 1.2) / slats; obs += [moved(softbox(name, W + .1, .22, hh - .01, head_mat, r=.06, puff=(0, .03, 0), n=(10, 3, 4), seed=i), 0, L + .13, 1.2 + i * hh) for i in range(slats)] + [wbox(name, -W / 2 - .02, W / 2 + .02, L + .14, L + .22, .1, head_h - .03, head_mat)]
    else: n = 9; cw = (W + .5) / n; obs += [moved(softbox(name, cw - .004, .3, head_h - .3, head_mat, r=.07, puff=(0, .05, 0), n=(4, 3, 12), seed=i, wob=.004), -W / 2 - .25 + cw * (i + .5), L + .16, .3) for i in range(n)]
    return K.join(obs, name)
def nightstand(name, w=1.9, d=1.35, h=1.95, mat='wood_dark'):
    obs = [wbox(name, -w / 2, w / 2, -d / 2, d / 2, h - .08, h, mat, bevel=.012), wbox(name, -w / 2 + .03, w / 2 - .03, -d / 2 + .05, d / 2, .55, h - .08, mat, bevel=.008)]
    for z0, z1 in ((.6, 1.2), (1.24, h - .11)): zc = (z0 + z1) / 2; obs += [wbox(name, -w / 2 + .07, w / 2 - .07, -d / 2 + .02, -d / 2 + .06, z0, z1, mat, bevel=.01), K.tube(name, [(-.22, -d / 2 - .04, zc), (.22, -d / 2 - .04, zc)], .016, 'brass', res=4)] + [K.cyl(name, s * .2, -d / 2, zc, .07, .012, 'brass', n=8, axis='Y') for s in (-1, 1)]
    return K.join(obs + [bar(name, (sx * (w / 2 - .1), sy * (d / 2 - .12), .56), (sx * (w / 2 - .06), sy * (d / 2 - .08), .02), .1, .1, mat) for sx in (-1, 1) for sy in (-1, 1)], name)
def round_table(name, r, h, mat, kind='splay'):
    obs = [K.cyl(name, 0, 0, h - .11, h, r, mat, n=44, bevel=.02)]
    if kind == 'splay': obs += [bar(name, (.18 * math.cos(a), .18 * math.sin(a), h - .1), (r * .8 * math.cos(a), r * .8 * math.sin(a), .06), .15, .12, mat) for a in (.5, 2.59, 4.69)] + [K.cyl(name, 0, 0, h - .5, h - .1, .14, mat, n=16)]
    else: obs += [wbox(name, -r * .72, r * .72, -.09, .09, .02, h - .1, mat, bevel=.015, rot=a) for a in (.7, .7 + PI / 2)]
    return K.join(obs, name)
def tv(name, w, h, y0, y1, z0): return [wbox(name, -w / 2, w / 2, y0, y1, z0, z0 + h, 'plastic_black', bevel=.012), K.mesh(name, [(x, y0 - .003, z) for x, z in ((-w / 2 + .04, z0 + .05), (w / 2 - .04, z0 + .05), (w / 2 - .04, z0 + h - .04), (-w / 2 + .04, z0 + h - .04))], [(0, 1, 2, 3)], 'screen_off')]
def cushions(o, spec, label, room):
    """Stand pillows up. spec: (x, y, z of centre, facing angle, lean, roll) each; repeats share the mesh."""
    for i, (x, y, z, face, lean, roll) in enumerate(spec):
        c = K.link(o.copy()) if i else o
        c.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(face, 4, 'Z') @ Matrix.Rotation(PI / 2 - lean, 4, 'X') @ Matrix.Rotation(roll, 4, 'Z'); tag(c, label, room); PILE.append(c)
def pile(name, label, room):
    """Join the pillows made since the last call into one tappable object."""
    global PILE
    for o in PILE: o.data = o.data.copy()
    tag(K.join(PILE, name), label, room); PILE = []

# ---------------------------------------------------------------- rooms
def living():
    R = 'living'
    tag(put(rug('rug_living', 7.9, 9.9, 'rug_diamond', fringe=True, seed=1), 50.1, 6.5, 0, PI / 2), 'diamond pattern rug, about 8 x 10 ft', R)
    tag(put(sofa('sectional', 7.7, 3.2, 'fabric_cream', 3, chaise=2.3), 49.75, 10.72), 'cream sectional with chaise, about 7 ft 8 in. wide', R)
    cushions(pillow('pillow_blue', 1.65, 'fabric_dustblue'), [(47.75, 10.3, 2.28, .12, .38, .05), (49.1, 10.4, 2.26, -.2, .42, -.08)], 'blue throw pillow', R)
    cushions(pillow('pillow_cream', 1.75, 'bedding_white', kind=1), [(46.85, 10.05, 2.32, .45, .34, .1), (51.7, 10.45, 2.32, -.2, .4, -.05)], 'cream throw pillow', R)
    cushions(pillow('pillow_blue_s', 1.35, 'fabric_dustblue', kind=1), [(52.4, 10.0, 2.12, -.5, .45, .12)], 'blue throw pillow', R)
    pile('pillows_sectional', 'throw pillows on the sectional', R)
    def crown(r, a):                                                                  # ottoman top with shallow buttons
        q = .055 * (1 - (r / 1.5) ** 4)
        for k, (br, bn) in enumerate(((.55, 5), (1.08, 10))):
            for i in range(bn): b = 2 * PI * (i + .5 * k) / bn; q -= .06 * math.exp(-((r * math.cos(a) - br * math.cos(b)) ** 2 + (r * math.sin(a) - br * math.sin(b)) ** 2) / .012)
        return q
    P = []; NA = 60
    for i in range(NA):
        a = 2 * PI * i / NA; pr = [(1.36, .1), (1.42, .13), (1.45, .5), (1.46, .9), (1.44, 1.14), (1.475, 1.17), (1.475, 1.2), (1.45, 1.22), (1.47, 1.32), (1.47, 1.42)] + [(r, 1.44 + crown(r, a)) for r in (1.44, 1.36, 1.22, 1.08, .9, .7, .55, .4, .2, .02)]; P.append([(r * math.cos(a), r * math.sin(a), z) for r, z in pr])
    tag(put(K.join([grid_mesh('ottoman', P, 'fabric_gray', closeu=True), K.cyl('ottoman', 0, 0, .06, .13, 1.3, 'plastic_black', n=32)]), 50.5, 5.75), 'round tufted ottoman, about 3 ft across', R)
    tray = [wbox('t', a, b, c, d, z, z1, 'wood_oak', bevel=.01) for a, b, c, d, z, z1 in ((-.75, .75, -.5, .5, 1.5, 1.54), (-.75, .75, -.5, -.45, 1.535, 1.63), (-.75, .75, .45, .5, 1.535, 1.63), (-.75, -.7, -.45, .45, 1.535, 1.63), (.7, .75, -.45, .45, 1.535, 1.63))]
    tray += [books('t', [(.8, .6, .09), (.7, .52, .07)], ['label_white', 'ceramic_clay'], -.2, -.05, 1.545), bowl('t', -.2, -.05, 1.71, .27, .16, 'wood_dark'), vase('t', [(.02, 0), (.15, 0), (.2, .15), (.21, .3), (.14, .45), (.15, .5), (.12, .48)], 'ceramic_white', 24, .42, .1, 1.545), bouquet('t', .42, .1, 2.0)]
    tag(put(K.join(tray, 'ottoman_tray'), 50.55, 5.8, 0, .35), 'tray with books, bowl and flowers', R)
    c = tag(put(sling_chair('sling_chair'), 53.9, 2.75, 0, PI + .4), 'black frame lounge chair', R); tag(dup(c, 50.5, 2.2, 0, PI + .08), 'black frame lounge chair', R)
    cushions(pillow('pillow_slate', 1.5, 'fabric_slate'), [(53.72, 2.95, 2.02, PI + .4, .42, .06), (50.5, 2.4, 2.02, PI + .1, .42, -.1)], 'slate throw pillow', R)
    pile('pillows_chairs', 'slate throw pillows', R)
    fr = art('f', .42, .55, 'label_white', 'ceramic_white', .06, .06); fr.data.transform(Matrix.Translation((-.3, -.62, 2.34)) @ Matrix.Rotation(-.5, 4, 'Z') @ Matrix.Rotation(-.22, 4, 'X'))
    tag(put(K.join([round_table('side_table', 1.05, 2.02, 'wood_gray'), fr], 'side_table'), 44.75, 11.0, 0, -.3), 'round side table with picture frame', R); tag(put(round_table('corner_table', .75, 2.02, 'wood_gray'), 54.75, 11.45), 'corner side table', R)
    l = tag(put(lamp('lamp_living', 'jug', (.66, .76), .78), 44.75, 11.05, 2.022), 'table lamp', R); tag(dup(l, 54.75, 11.45, 2.022, 1), 'table lamp', R)
    tag(put(floor_plant('floor_plant'), 41.45, 2.0), 'tall plant in a white pot', R)
    tag(put(pair('art_relief', 2.2, 1.75, 2.5, 'art_b', 'wood_oak', .03), 55.68, 7.0, 6.1, -PI / 2), 'two pale relief canvases', R)
    tag(put(art('art_sofa', 4.4, 3.3, 'art_d', 'wood_oak', .03), 48.7, 12.38, 5.9), 'large abstract canvas', R)
def dining():
    R = 'dining'; cx, cy = 26.1, 6.45
    tag(put(rug('rug_dining', 7.9, 9.9, 'rug_persian', seed=2), cx, cy + .1), 'patterned rug, about 8 x 10 ft', R)
    o = [wbox('t', -1.6, 1.6, -3.2, 3.2, 2.32, 2.5, 'wood_table', bevel=.018)]
    for sx in (-1, 1):
        for sy in (-1, 1): x, y = sx * 1.36, sy * 3.04; o.append(wbox('t', x - .21, x + .21, y - .11, y + .11, .02, 2.32, 'wood_table', bevel=.015))
        o += [wbox('t', sx * 1.35 - .04, sx * 1.35 + .04, -2.95, 2.95, 2.05, 2.32, 'wood_table'), wbox('t', -1.2, 1.2, sx * 3.02 - .04, sx * 3.02 + .04, 2.05, 2.32, 'wood_table')]
    tag(put(K.join(o, 'dining_table'), cx, cy, .035), 'oak dining table, about 6 ft 5 in. long', R)
    c = tag(put(slat_chair('dining_chair'), cx + 1.75, cy - 1.05, .06, -PI / 2 + .05), 'oak dining chair', R)
    for x, y, r in ((1.8, 1.05, -PI / 2 - .08), (-1.75, -1.05, PI / 2), (-1.75, 1.05, PI / 2 + .04), (.02, -3.45, PI), (.1, 3.6, .12)): tag(dup(c, cx + x, cy + y, .06, r), 'oak dining chair', R)
    v = [vase('v', [(.02, 0), (.24, 0), (.34, .25), (.38, .55), (.3, .85), (.2, 1.0), (.23, 1.08), (.19, 1.05)], 'ceramic_white', 32), spray('v', 0, 0, .95, 11, 'leaf_green', L=1.0, ll=.24, lw=.1, seed=7, spread=1.0)]
    for x, y, h in ((.12, 1.15, .62), (-.18, 1.4, .85)): v += [vase('v', [(.02, 0), (.17, 0), (.16, .03), (.04, .07), (.03, h * .5), (.05, h * .55), (.03, h * .9), (.08, h)], 'nickel', 16, x, y, k=3), K.cyl('v', x, y, h, h + .75, .035, 'ceramic_white', n=12, r2=.028)]
    tag(put(K.join(v, 'dining_vase'), cx, cy - .45, 2.537), 'vase with branches and candlesticks', R)
    tag(put(pair('art_dining', 2.75, 2.35, 2.35, 'art_a'), 20.12, 6.7, 6.05, PI / 2), 'two framed abstract prints', R)
def nook():
    R = 'kitchen'; x, y = 27.55, 16.45; c = None
    g = [K.cyl('g', 0, 0, 2.42, 2.46, 2.0, 'glass_clear', n=56, bevel=.008), K.cyl('g', 0, 0, .02, .1, 1.0, 'wood_dark', n=36, bevel=.02)] + [wbox('g', -.75, .75, -.07, .07, .1, 2.4, 'wood_dark', bevel=.02, rot=a) for a in (0, PI / 2)]
    tag(put(K.join(g, 'nook_table'), x, y, 0, .3), 'round glass table, about 4 ft across', R)
    for i in range(4):
        a = PI / 4 + i * PI / 2 + (.12, -.1, .05, -.05)[i]; q = (x + 2.0 * math.cos(a), y + 2.0 * math.sin(a), .01, a - PI / 2)
        n = dup(c, *q) if c else put(nook_chair('nook_chair'), *q); c = tag(n, 'nook chair', R)
    b = [bowl('b', 0, 0, 0, .62, .36, 'ceramic_white', 36), blob('b', 0, 0, .36, .17, 'leaf_dark', .35)] + [blob('b', .29 * math.cos(i * PI / 4), .29 * math.sin(i * PI / 4), .3, .17, 'leaf_dark', .35, seed=i + 1) for i in range(8)]
    tag(put(K.join(b, 'nook_bowl'), x, y, 2.465), 'bowl with greenery', R)
    tag(put(art('art_nook', 2.1, 3.1, 'art_nook', 'wood_gray', .13, .12, .22), 28.75, 13.42, 5.25, PI), 'framed print', R)
    tag(put(art('art_gallery', 2.0, 2.9, 'art_d', 'wood_gray', .05, .12), 32.42, 15.6, 5.7, PI / 2), 'framed canvas', 'gallery')
def family():
    R = 'family'; m = 'black_metal'
    tag(put(rug('rug_family', 8.0, 9.8, 'rug_faded', seed=3), 26.4, 40.6), 'pale rug, about 8 x 10 ft', R)
    tag(put(sofa('sofa_family', 7.2, 3.15, 'fabric_light', 3, armw=.5, arm_h=2.0, back_h=2.7), 21.78, 40.3, 0, PI / 2), 'light gray sofa, about 7 ft wide', R)
    cushions(pillow('pillow_stripe', 1.6, 'fabric_cream', stripe='fabric_charcoal'), [(22.35, 37.75, 2.3, PI / 2 + .2, .4, .05), (22.35, 42.85, 2.3, PI / 2 - .2, .4, -.05)], 'striped throw pillow', R)
    cushions(pillow('pillow_gray', 1.5, 'fabric_gray', kind=1), [(22.65, 38.75, 2.25, PI / 2 + .05, .45, -.1), (22.6, 41.95, 2.25, PI / 2 - .15, .45, .1)], 'gray throw pillow', R)
    cushions(pillow('pillow_taupe', 1.55, 'fabric_taupe'), [(22.45, 40.25, 2.28, PI / 2, .42, .08)], 'taupe throw pillow', R)
    pile('pillows_sofa', 'throw pillows on the sofa', R)
    t = tag(put(round_table('drum_table', .85, 1.95, 'wood_gray', 'cross'), 21.45, 35.55), 'round wood side table', R); tag(dup(t, 21.45, 45.0), 'round wood side table', R)
    l = tag(put(lamp('lamp_family', 'gourd', (.6, .74), .78), 21.45, 35.55, 1.952), 'table lamp', R); tag(dup(l, 21.45, 45.0, 1.952, 1), 'table lamp', R)
    o = [wbox('c', -1.05, 1.05, -1.95, 1.95, 1.375, 1.41, 'glass_clear', bevel=.006)]                 # coffee table: black frame, glass top
    for z in (1.31, .5):
        for s in (-1, 1): o += [wbox('c', s * 1.05 - .035, s * 1.05 + .035, -1.98, 1.98, z, z + .06, m, bevel=.006, seg=1), wbox('c', -1.02, 1.02, s * 1.95 - .035, s * 1.95 + .035, z, z + .06, m, bevel=.006, seg=1)]
    o += [wbox('c', sx * 1.05 - .035, sx * 1.05 + .035, sy * 1.95 - .035, sy * 1.95 + .035, 0, 1.33, m, bevel=.006, seg=1) for sx in (-1, 1) for sy in (-1, 1)]
    o += [books('c', [(.75, 1.0, .1), (.65, .9, .08)], ['label_white', 'fabric_gray'], .05, -.7, 1.412, .1), bowl('c', .05, -.7, 1.6, .32, .18, 'ceramic_white'), vase('c', [(.02, 0), (.18, 0), (.25, .2), (.22, .42), (.12, .52), (.13, .58), (.1, .56)], 'ceramic_clay', 24, -.1, .8, 1.412), spray('c', -.1, .8, 1.9, 7, 'leaf_green', L=.8, seed=9, spread=.9)]
    tag(put(K.join(o, 'coffee_table'), 26.2, 40.5, .064), 'black metal and glass coffee table', R)
    b = tag(put(barrel_chair('barrel_chair'), 30.35, 37.7, .04, -PI / 2 - .35), 'swivel barrel chair', R); tag(dup(b, 30.3, 42.5, .04, -PI / 2 + .4), 'swivel barrel chair', R)
    cushions(pillow('pillow_chair', 1.35, 'fabric_cream', kind=1), [(30.62, 42.35, 1.95, -PI / 2 + .4, .35, .1)], 'cream throw pillow', R); pile('pillow_chair', 'cream throw pillow', R); s = None
    for i, X in enumerate((29.0, 27.0, 25.0, 23.0)): q = (X, 30.45, 0, (.12, -.1, .06, -.04)[i]); s = tag(dup(s, *q) if s else put(bar_stool('bar_stool'), *q), 'bar stool, taupe seat on a black pedestal', R)
    tag(put(art('art_family', 4.6, 2.75, 'art_c', m, .06, .14), 20.12, 39.7, 5.55, PI / 2), 'wide abstract painting', R)
    o = []; H, bk = 5.9, 1.0; pt = lambda x, z: (x * (1 - .12 * z / H), bk * z / H, z)                 # leaning ladder with throws
    for sx in (-1, 1): o.append(bar('l', pt(sx * .72, .02), pt(sx * .72, H), .15, .1, 'wood_gray'))
    for z in (1.1, 2.25, 3.4, 4.55, 5.4): p = pt(.72, z); o.append(grain(K.cyl('l', 0, p[1], z, p[0] * 2, .055, 'wood_gray', n=12, axis='X')))
    for z, L0, L1, w, mt, sd in ((4.55, 1.75, 1.0, 1.08, 'bedding_white', 0), (2.25, 1.5, .9, 1.1, 'fabric_cream', 4)):
        P = []; yb = bk * z / H; nx = 22
        for i in range(nx + 1):
            u = i / nx - .5; row = []; fold = lambda s: .045 * math.sin(u * 26 + sd) * min(1, s * 1.6 + .25) + .02 * math.sin(u * 47 + s * 2)
            for j in range(9): s = 1 - j / 8; row.append((u * w * (1 - .05 * s), yb - .085 - .07 * s - fold(s) * s ** .3, z + .02 - L0 * s))
            for j in range(1, 5): a = PI - j * PI / 5; row.append((u * w, yb + .085 * math.cos(a), z + .02 + .085 * math.sin(a)))
            for j in range(1, 7): s = j / 6; row.append((u * w * (1 - .05 * s), yb + .085 + .03 * s + fold(s) * .6, z + .02 - L1 * s))
            P.append(row)
        o.append(twosided(grid_mesh('l', P, mt), .02))
    tag(put(K.join(o, 'ladder'), 21.25, 33.65, 0, PI / 2), 'wood ladder with throws', R)
    o = tv('tv', 3.5, 2.0, -.08, .02, .12) + [wbox('tv', s * 1.1 - .04, s * 1.1 + .04, -.35, .2, 0, .13, 'plastic_black', bevel=.01) for s in (-1, 1)]
    tag(put(K.join(o, 'tv_family'), 35.95, 39.4, 4.752, -PI / 2), 'television on the mantel', R)
    o = [wbox('k', -1.1, 1.1, -.6, .6, .25, 2.55, 'plastic_black', bevel=.03), wbox('k', -1.0, -.01, -.64, -.605, .3, 2.5, 'ceramic_white', bevel=.008), wbox('k', .01, 1.0, -.64, -.605, .3, 2.5, 'ceramic_white', bevel=.008), K.tube('k', [(-.12, -.67, 1.2), (-.12, -.67, 1.7)], .014, 'brass', res=4), K.tube('k', [(.12, -.67, 1.2), (.12, -.67, 1.7)], .014, 'brass', res=4)] + [wbox('k', sx * 1.0 - .04, sx * 1.0 + .04, sy * .52 - .04, sy * .52 + .04, 0, .26, 'plastic_black') for sx in (-1, 1) for sy in (-1, 1)]
    o += [vase('k', [(.02, 0), (.13, 0), (.2, .2), (.17, .45), (.1, .55), (.14, .68), (.11, .66)], 'ceramic_white', 22, -.45, -.1, 2.552), spray('k', -.45, -.1, 3.15, 7, 'leaf_green', L=.75, seed=12, spread=.6, ll=.17)]
    tag(put(K.join(o, 'console'), NW - .64, 35.1, 0, -PI / 2), 'small black and cream cabinet with vase', R)
    tag(put(art('art_fire', 1.95, 2.7, 'art_d'), NW, 35.12, 5.55, -PI / 2), 'framed abstract print', R); tag(put(art('art_shelf', 2.0, 1.55, 'art_a'), NW, 44.3, 4.9, -PI / 2), 'framed abstract print', R)
    X = NW - .75; o = []                                                                # things on the built-in shelves
    for y in (43.45, 45.05): o += [wbox('s', X - .38, X + .4, y - .55, y + .55, 1.225, 1.95, 'fabric_floral', bevel=.03), wbox('s', X - .42, X + .44, y - .59, y + .59, 1.9, 2.08, 'fabric_floral', bevel=.02), wbox('s', X - .44, X - .41, y - .16, y + .16, 1.94, 2.02, 'wood_oak', bevel=.005)]
    fl = random.Random(6); V = []; F = []                                               # printed flowers on the box fronts
    for y in (43.45, 45.05):
        for i in range(8):
            for k in range(5):
                a, h, r = y - .47 + i * .134 + fl.uniform(-.02, .02), 1.3 + k * .125 + (i % 2) * .05, fl.uniform(.04, .056); n = len(V); V += [(X - .384, a + r * (1 if q % 2 else .7) * math.cos(q * PI / 5), h + r * (1 if q % 2 else .7) * math.sin(q * PI / 5)) for q in range(10)]; F.append(tuple(range(n, n + 10))[::-1])
    o.append(K.mesh('s', V, F, 'bedding_white'))
    o += [vase('s', [(.02, 0), (.2, 0), (.27, .2), (.28, .45), (.2, .65), (.12, .72), (.13, .82), (.1, .8)], 'ceramic_clay', 28, X, 45.25, 2.842), spray('s', X, 45.25, 3.55, 10, 'leaf_green', L=.95, ll=.17, lw=.07, seed=21, spread=.65, pairs=11), bowl('s', X - .25, 44.65, 2.842, .27, .07, 'wood_walnut'), lathe('s', [(.02, 0), (.12, 0), (.13, .03), (.13, .22), (.11, .22), (.1, .18), (.01, .18)], 'ceramic_white', 20, X - .25, 44.65, 2.895)]
    for i, (t, h, mt) in enumerate(((.1, .82, 'label_white'), (.08, .78, 'fabric_gray'), (.12, .88, 'label_white'), (.07, .76, 'ceramic_clay'))): y0 = 43.4 + i * .125; o.append(wbox('s', X - .25, X + .3, y0, y0 + t, 2.842, 2.842 + h, mt, bevel=.006, seg=1))
    for y in (43.28, 43.99): o.append(vase('s', [(.02, 0), (.09, 0), (.04, .1), (.05, .3), (.1, .5), (.08, .72), (.01, .8)], 'plastic_black', 14, X, y, 2.842, 3))
    tag(K.join(o, 'shelf_decor'), 'vase, books and boxes on the built-in shelves', R)
def primary():
    R = 'primary'; cy = 38.2
    tag(put(rug('rug_primary', 8.9, 11.6, 'rug_faded', seed=5), 46.4, cy), 'pale patterned rug, about 9 x 12 ft', R)
    tag(put(bed('bed_primary', 6.4, 6.7, 'duvet_king', 4.75, 'fabric_beige'), 45.2, cy, .03, -PI / 2), 'king bed with upholstered headboard', R)
    pw = lambda n, w, h, m, th=1: pillow(n, w, m, th, 1, h=h)
    cushions(pw('sleep_pillow', 2.5, 1.75, 'bedding_white', .95), [(51.3, cy - 1.72, 2.95, -PI / 2, .5, 0), (51.3, cy + 1.72, 2.95, -PI / 2, .5, .03), (50.7, cy - 1.45, 2.9, -PI / 2 - .04, .62, .02), (50.7, cy + 1.5, 2.9, -PI / 2 + .05, .62, -.03)], 'white bed pillow', R)
    cushions(pw('lumbar_pillow', 1.9, 1.05, 'fabric_dustblue'), [(50.05, cy, 2.68, -PI / 2, .6, .02)], 'blue lumbar pillow', R)
    pile('pillows_primary', 'bed pillows', R)
    b = [moved(softbox('b', .46, 1.55, 1.42, 'fabric_gray', r=.2, puff=(.03, .05, .05), n=(4, 6, 7), seed=i, wob=.01), -1.86 + i * .414, 0, .1) for i in range(10)] + [wbox('b', -1.9, 1.9, -.65, .65, .03, .16, 'plastic_black')]
    tag(put(K.join(b, 'bench'), 43.75, cy, .03, -PI / 2), 'channel-tufted bench', R)
    n = tag(put(nightstand('nightstand'), 51.55, 34.05, 0, -PI / 2), 'dark wood nightstand', R); tag(dup(n, 51.55, 42.35, 0, -PI / 2), 'dark wood nightstand', R)
    l = tag(put(lamp('lamp_primary', 'gourd', (.55, .62), .75, 2.2), 51.4, 34.05, 1.952), 'table lamp', R); tag(dup(l, 51.4, 42.35, 1.952, 1), 'table lamp', R)
    tag(K.join([bowl('d', 51.05, 34.7, 1.952, .16, .1, 'ceramic_white', 18), books('d', [(.5, .55, .08), (.45, .5, .07)], ['label_white', 'fabric_dustblue'], 51.2, 41.75, 1.952)], 'night_decor'), 'books and dish on the nightstands', R)
    for y, r, z in ((39.15, .78, 6.35), (37.55, .62, 6.45)):                            # woven wall discs
        w = lathe('wicker', [(r * 1.01, 0), (r, .03)] + [(r * i / 22, .055 + .06 * math.cos(i / 22 * PI) + (.018 if i % 2 else 0)) for i in range(21, 0, -1)] + [(.005, .11)], 'wicker', 32); w.data.transform(Matrix.Rotation(-PI / 2, 4, 'Y')); tag(put(w, 52.27, y, z), 'woven wall disc', R)
    fr = [wbox('m', -.85, .85, -.03, .03, 0, 5.5, 'wood_oak'), K.mesh('m', [(-.81, -.036, .04), (.81, -.036, .04), (.81, -.036, 5.46), (-.81, -.036, 5.46)], [(0, 1, 2, 3)], 'mirror')] + [wbox('m', *q, 'black_metal', bevel=.008) for q in ((-.88, -.81, -.07, .04, 0, 5.5), (.81, .88, -.07, .04, 0, 5.5), (-.81, .81, -.07, .04, 0, .05), (-.81, .81, -.07, .04, 5.44, 5.5))]
    m = K.join(fr, 'floor_mirror'); m.data.transform(Matrix.Rotation(-.12, 4, 'X')); tag(put(m, 48.1, 45.5, .01), 'leaning floor mirror', R)
    o = [wbox('k', -2.3, 2.3, -.62, .62, 2.5, 2.68, 'wood_walnut', bevel=.02), wbox('k', -1.9, 1.9, -.06, .06, 1.15, 1.32, 'wood_walnut', bevel=.01)]
    for s in (-1, 1): o += [bar('k', (s * 1.95, -.5, 2.5), (s * 1.95, .5, .04), .2, .16, 'wood_walnut'), bar('k', (s * 1.95, .5, 2.5), (s * 1.95, -.5, .04), .19, .14, 'wood_walnut')]
    o += [wbox('k', .3, 1.2, -.35, .35, 2.682, 3.1, 'ceramic_white', bevel=.02), wbox('k', .27, 1.23, -.38, .38, 3.1, 3.2, 'ceramic_white', bevel=.015), vase('k', [(.02, 0), (.2, 0), (.27, .3), (.22, .6), (.12, .75), (.15, .85), (.12, .83)], 'ceramic_white', 26, 1.65, 0, 2.682)]
    for i in range(9): a = i * 2.4; r = .1 * (i % 3) + .06; o.append(blob('k', 1.65 + r * math.cos(a), r * math.sin(a), 3.68 + .1 * math.sin(i), .14, 'flower_rust', .3, 25, seed=i))
    tag(put(K.join(o, 'console_primary'), 45.1, 30.95, 0, PI), 'console table with vase and box', R)
    tag(put(K.join(tv('tv', 4.2, 2.4, -.16, -.03, -1.2), 'tv_primary'), 44.9, 30.22, 5.4, PI), 'wall television', R)
    ring = K.tube('mirror', [(1.2 * math.cos(i * PI / 24), 0, 1.2 * math.sin(i * PI / 24)) for i in range(48)], .035, 'black_metal', res=6, cyclic=True)
    tag(put(K.join([ring, K.cyl('mirror', 0, 0, 0, .02, 1.18, 'mirror', n=48, axis='Y')], 'round_mirror'), 38.72, 39.4, 5.76, PI / 2, (-.05, 0)), 'round mirror on the mantel', R)
    tag(put(horizon('art_primary', 2.0, 2.5), 38.12, 44.35, 5.1, PI / 2), 'framed landscape print', R)
def bed2():
    R = 'bed2'; cx = 50.0
    tag(put(bed('bed_two', 5.0, 6.65, 'duvet_queen', 4.3, 'ceramic_white', tuft=1.15, slats=4, foldover=False), cx, 16.98), 'queen bed with white headboard', R)
    cushions(pillow('sleep_pillow2', 2.2, 'bedding_white', .95, 1, h=1.6), [(cx - 1.2, 22.75, 2.85, 0, .5, .02), (cx + 1.2, 22.75, 2.85, 0, .5, -.02)], 'white bed pillow', R)
    cushions(pillow('pillow_gray2', 1.65, 'fabric_gray'), [(cx - .95, 22.05, 2.78, .08, .5, .05), (cx + .95, 22.05, 2.78, -.08, .5, -.06)], 'gray throw pillow', R)
    cushions(pillow('pillow_blue2', 1.3, 'fabric_dustblue', kind=1), [(cx + .05, 21.5, 2.62, -.05, .55, .04)], 'blue throw pillow', R)
    pile('pillows_bed2', 'bed pillows', R)
    tag(put(nightstand('nightstand2', 1.5, 1.3), 53.55, 23.15), 'nightstand', R); tag(put(lamp('lamp_bed2', 'column', (.56, .66), .72, 2.2), 53.55, 23.05, 1.952), 'table lamp', R)
    tag(put(art('art_bed2', 2.4, 2.0, 'art_d', 'ceramic_white', .04), cx, 23.86, 5.75), 'framed print', R)
    o = [K.tube('c', [(55.35, 15.75, 7.35), (55.35, 21.25, 7.35)], .035, 'nickel', res=6)] + [K.tube('c', [(55.35, y, 7.35), (55.68, y, 7.35)], .02, 'nickel', res=4) for y in (15.95, 21.05)]
    for y0, y1, sd in ((15.9, 17.75, 0), (19.3, 21.1, 3)):                              # sheer panels either side of the window
        o.append(grid_mesh('c', [[(55.35 + (.045 + .075 * t) * math.sin(u * 16 * PI + sd + .5 * math.sin(u * 9 + 2 * t)), y0 + (y1 - y0) * u + .04 * t * math.sin(u * 14 + sd), 7.42 - 7.38 * t) for t in np.linspace(0, 1, 9)] for u in np.linspace(0, 1, 73)], 'curtain_sheer'))
    tag(K.join(o, 'curtains_bed2'), 'sheer curtains', R)

def build(kit):
    global K, SOFT
    K = kit; SOFT = simulate()
    for f in (living, dining, nook, family, primary, bed2): f()
