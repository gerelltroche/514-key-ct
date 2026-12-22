"""Lightmap pipeline. See tools/v2/README.md.   python3 tools/v2/bake.py prep|bake|encode|verify|all [options]
  prep    build the scene (parts/*.py, or --standin), join, unwrap UV1, write out/scene.blend (for export.py) and out/bake.blend (for the baker)
  bake    irradiance per atlas and layer in Cycles, in short resumable passes, each under the shared render lock
  encode  inpaint, denoise (OIDN lightmap filter), dilate, cube-root webp + manifest
  verify  render lightmap*albedo beside a real Cycles render from the same camera
Options: --draft  --standin  --parts a,b  --only int_sky,ext_day  --spp 64  --force  --out DIR (default tools/v2/out)  --assets DIR (default app/v2/assets)"""
import sys, os, json, math, time, fcntl, hashlib, glob
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
A = sys.argv
def arg(n, d=None): return A[A.index('--' + n) + 1] if '--' + n in A else d
DRAFT, STANDIN = '--draft' in A, '--standin' in A
OUT = os.path.abspath(arg('out', os.path.join(HERE, 'out'))); RAW = os.path.join(OUT, 'raw')
LM = os.path.join(os.path.abspath(arg('assets', os.path.join(HERE, '..', '..', 'app', 'v2', 'assets'))), 'lm')
os.makedirs(RAW, exist_ok=True); os.makedirs(LM, exist_ok=True)

SIZE = {'int': 3072, 'fix': 2048, 'ext': 2048}
if DRAFT: SIZE = {'int': 2048, 'fix': 2048, 'ext': 1536}
# target samples per texel, already multiplied by what each layer needs
SPP = {'int': {'sky': 96, 'day': 32, 'gold': 32, 'lamp': 24, 'furnao': 16}, 'fix': {'sky': 96, 'day': 32, 'gold': 32, 'lamp': 32}, 'ext': {'sky': 32, 'day': 16, 'gold': 16, 'lamp': 16}}
if DRAFT: SPP = {a: {l: max(8, n // 6 // 8 * 8) for l, n in v.items()} for a, v in SPP.items()}
if arg('spp'): SPP = {a: {l: int(arg('spp')) for l in v} for a, v in SPP.items()}
PASS_TEXSAMPLES = 60e6   # texel-samples per locked pass (a few minutes at most)
PATCH, NS = 8, 64
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
class Lock:
    """the shared render lock; kept across passes until HOLD seconds are used up, so short passes do not queue one by one"""
    HOLD, f, t = 480 if DRAFT else 240, None, 0
    def __enter__(s):
        if Lock.f is None: Lock.f = open('/tmp/v2-render.lock', 'a'); fcntl.flock(Lock.f, fcntl.LOCK_EX); Lock.t = time.time()
        return s
    def __exit__(s, *a):
        if time.time() - Lock.t > Lock.HOLD or a[0]: Lock.release()
    @staticmethod
    def release():
        if Lock.f: Lock.f.close(); Lock.f = None

# ------------------------------------------------------------------ stand-in scene
def standin(K):
    """Simple rooms from HOUSE data so the viewer can be developed before the parts exist."""
    H = K.H; mats = {'tile': 'floor_tile', 'carpet': 'carpet_brown', 'concrete': 'garage_slab'}; cuts = K.CUTS
    def wall(name, d, c, a, b, h, face, mat, tag):
        """wall face in plane d=c from a to b, normal sign face, with holes for the cuts near it"""
        hs = [(max(a, q['a']), min(b, q['b']), max(0, q['h0']), min(h, q['h1'])) for q in cuts if q['d'] == d and abs(q['c'] - c) < .85 and min(b, q['b']) - max(a, q['a']) > .1]
        us = sorted({a, b, *[v for q in hs for v in q[:2]]}); V, F = [], []
        for u0, u1 in zip(us, us[1:]):
            m = (u0 + u1) / 2; zs = sorted({0, h, *[v for q in hs if q[0] < m < q[1] for v in q[2:]]})
            for z0, z1 in zip(zs, zs[1:]):
                zm = (z0 + z1) / 2
                if any(q[0] < m < q[1] and q[2] < zm < q[3] for q in hs): continue
                n = len(V); P = [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]
                V += [(u, c, z) if d == 'X' else (c, u, z) for u, z in P]; f = (n, n + 1, n + 2, n + 3)
                F.append(f if (face < 0) == (d == 'X') else f[::-1])
        if F: K.tag(K.mesh(name, V, F, mat), *tag)
    for r in K.ROOMS.values():
        x0, x1, y0, y1, h, i = r['x0'], r['x1'], r['y0'], r['y1'], min(r['ch'], 9), r['id']
        K.tag(K.mesh('floor ' + i, [(x0 - .2, y0 - .2, 0), (x1 + .2, y0 - .2, 0), (x1 + .2, y1 + .2, 0), (x0 - .2, y1 + .2, 0)], [(0, 1, 2, 3)], mats[r['floor']]), {'tile': 'tile', 'carpet': 'carpet'}.get(r['floor'], 'slab'), r['name'] + ' floor', 'shell', i, 'floor:' + i)
        K.tag(K.mesh('ceil ' + i, [(x0 - .2, y0 - .2, h), (x0 - .2, y1 + .2, h), (x1 + .2, y1 + .2, h), (x1 + .2, y0 - .2, h)], [(0, 1, 2, 3)], 'ceiling'), 'ipaint', r['name'] + ' ceiling', 'ceil', i)
        t = ('ipaint', r['name'] + ' walls', 'shell', i, 'walls:' + i)
        wall('w1 ' + i, 'X', y0, x0, x1, h, 1, 'wall_paint', t); wall('w2 ' + i, 'X', y1, x0, x1, h, -1, 'wall_paint', t)
        wall('w3 ' + i, 'Y', x0, y0, y1, h, 1, 'wall_paint', t); wall('w4 ' + i, 'Y', x1, y0, y1, h, -1, 'wall_paint', t)
        K.area_light('lamp ' + i, (x0 + x1) / 2, (y0 + y1) / 2, h - .3, 1.2, 60)
    E = K.ENV
    for (ax, ay), (bx, by) in zip(E, E[1:] + E[:1]):
        L = math.hypot(bx - ax, by - ay); nx, ny = (by - ay) / L, -(bx - ax) / L
        if K.inside((ax + bx) / 2 + nx * .3, (ay + by) / 2 + ny * .3): nx, ny = -nx, -ny
        t = ('stucco', 'Stucco outside walls', 'shell', None, 'exterior')
        if abs(ay - by) < .01: wall('x', 'X', ay + ny * .75, min(ax, bx) - .75, max(ax, bx) + .75, 9.4, ny, 'stucco_white', t)
        elif abs(ax - bx) < .01: wall('x', 'Y', ax + nx * .75, min(ay, by) - .75, max(ay, by) + .75, 9.4, nx, 'stucco_white', t)
        else: K.tag(K.mesh('x', [(ax + nx * .7, ay + ny * .7, 0), (bx + nx * .7, by + ny * .7, 0), (bx + nx * .7, by + ny * .7, 9.4), (ax + nx * .7, ay + ny * .7, 9.4)], [(0, 1, 2, 3)], 'stucco_white'), *t)
    V, F, idx = [], [], {}; g = np.arange(-2, 62.1, 2)
    P = lambda x, y: K.roof_h(x, y) if K.roof_h(x, y) is not None else 9
    for x in g:
        for y in g:
            if K.roof_h(x + 1, y + 1) is None: continue
            n = len(V); V += [(x, y, P(x, y)), (x + 2, y, P(x + 2, y)), (x + 2, y + 2, P(x + 2, y + 2)), (x, y + 2, P(x, y + 2))]; F.append((n, n + 1, n + 2, n + 3))
    K.tag(K.mesh('roof', V, F, 'shingle'), 'shingle', 'Roof shingles', 'roof', None, 'roof')
    for q in cuts:
        if q['k'] not in ('win', 'slider', 'entry', 'obs', 'block'): continue
        m = 'glass_obscure' if q['k'] == 'obs' else 'glass_block' if q['k'] == 'block' else 'glass_clear'; c = q['c']
        b = (q['a'], q['b'], c - .02, c + .02) if q['d'] == 'X' else (c - .02, c + .02, q['a'], q['b'])
        K.tag(K.box('glass', *b, q['h0'], q['h1'], m), 'slider' if q['k'] == 'slider' else 'window', q['n'], 'fix')
        a0, a1, z0, z1, fr = q['a'], q['b'], q['h0'], q['h1'], []
        for u0, u1, w0, w1 in ((a0, a0 + .15, z0, z1), (a1 - .15, a1, z0, z1), (a0, a1, z1 - .15, z1), ((a0 + a1) / 2 - .07, (a0 + a1) / 2 + .07, z0, z1)):
            fr.append(K.box('fr', *((u0, u1, c - .1, c + .1) if q['d'] == 'X' else (c - .1, c + .1, u0, u1)), w0, w1, 'frame_alu', .01))
        K.tag(K.join(fr, 'frame'), 'slider' if q['k'] == 'slider' else 'window', q['n'], 'fix')
    for q in cuts:
        if q['k'] in ('door', 'sdoor'):
            o = K.box('leaf ' + q.get('n', ''), 0, q['b'] - q['a'], 0, .12, .03, 6.75, 'door_white', .01); K.tag(o, 'idoor', q.get('n', 'Door'), 'door', hinge_open=1.5)
            kn = K.cyl('k', q['b'] - q['a'] - .2, -.1, 3, .32, .09, 'nickel', axis='Y', n=16, bevel=.02); K.join([o, kn])
            o.location = (q['a'], q['c'], 0) if q['d'] == 'X' else (q['c'], q['a'], 0); o.rotation_euler = (0, 0, 1.5 + (0 if q['d'] == 'X' else math.pi / 2))
    K.tag(K.box('counter', 21, 23.2, 13.6, 27, .3, 3, 'cab_greige', .02), 'cab', 'Kitchen cabinets', 'fix', 'kitchen', 'cab')
    K.tag(K.box('top', 20.9, 23.3, 13.5, 27.1, 3.01, 3.12, 'quartz', .02), 'counter', 'Counter', 'fix', 'kitchen', 'counter')
    for n, r, x0, x1, y0, y1, h, m in (('Sofa', 'family', 22, 29, 31, 34, 2.4, 'fabric_gray'), ('Bed', 'primary', 42, 48.6, 38, 44.5, 2, 'bedding_white'), ('Dining table', 'dining', 23, 29, 5, 8.5, 2.5, 'wood_walnut'), ('Bed', 'bed3', 3, 8, 24, 30.5, 2, 'bedding_white')):
        K.tag(K.box(n, x0, x1, y0, y1, .3 if n != 'Dining table' else 2.35, h, m, .15 if n != 'Dining table' else .02), None, n, 'furn', r)
    K.tag(K.mesh('lawn', [(-60, -60, -.4), (130, -60, -.4), (130, 130, -.4), (-60, 130, -.4)], [(0, 1, 2, 3)], 'lawn'), None, 'Lawn', 'site')
    px0, px1, py0, py1 = 22, 48, 58, 72
    K.tag(K.prism('deck', [(0, 47.1), (59, 47.1), (59, 80), (0, 80)], -.35, -.05, 'pool_deck', holes=[[(px0, py0), (px0, py1), (px1, py1), (px1, py0)]]), 'deck', 'Pool deck', 'site')
    K.tag(K.mesh('basin', [(px0, py0, -5), (px1, py0, -5), (px1, py1, -5), (px0, py1, -5), (px0, py0, -.05), (px1, py0, -.05), (px1, py1, -.05), (px0, py1, -.05)], [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], 'pool_plaster'), 'pool', 'Pool', 'site')
    K.tag(K.mesh('water', [(px0, py0, -.4), (px1, py0, -.4), (px1, py1, -.4), (px0, py1, -.4)], [(0, 1, 2, 3)], 'water'), 'pool', 'Pool water', 'site')
    pl = K.cyl('plant', 0, 0, 0, 2.5, 1, 'hedge', r2=.6, n=24, bevel=.2); K.tag(pl, None, 'Shrub', 'site')
    for i in range(14):
        o = pl if i == 0 else K.link(pl.copy()); o.location = (i * 4.2, -3.5 if i * 4.2 > 20 else -5, -.4); o['g'] = 'site'

# ------------------------------------------------------------------ prep
CLEAR = {'glass_clear', 'glass_obscure', 'glass_block', 'glass_smoke', 'water', 'screen_mesh', 'curtain_sheer'}
THIN_LIGHT = CLEAR | {'bulb_glow', 'screen_off', 'screen_ui', 'mirror', 'ember'}
def in_house(K, x, y): return K.inside(x, y) or K.inside(x + .3, y) or K.inside(x - .3, y) or K.inside(x, y + .3) or K.inside(x, y - .3)
OUTMATS = ('stucco', 'fascia', 'soffit', 'shingle', 'driveway', 'pool', 'asphalt', 'lawn', 'mulch', 'fence', 'cage', 'coping', 'neighbor')
def atlas_of(K, o, c):
    g, slot, room = o['g'], o.get('slot', ''), o.get('room')
    if g in ('roof', 'site') or slot in ('exterior', 'roof'): return 'ext'
    if o.get('c') in ('slab', 'lanai', 'deck', 'pool', 'cage', 'pump', 'heater', 'propane', 'poolpipe', 'fence', 'drive') and room not in K.ROOMS: return 'ext'
    m = [s.material.name for s in o.material_slots if s.material]
    if g in ('shell', 'ceil') and any(n.startswith(OUTMATS) for n in m) and room not in K.ROOMS: return 'ext'
    if g in ('fix', 'light', 'ceil', 'shell') and room not in K.ROOMS and not in_house(K, c[0], c[1]): return 'ext'
    return 'int' if g in ('shell', 'ceil') and room in K.ROOMS or g == 'shell' else 'fix'
def density(o, atlas, c):
    """target texels per foot before the atlas-wide fit"""
    g, room = o['g'], o.get('room')
    if atlas == 'int' and not room and o.get('c') in ('block', 'framing', 'truss'): return 3   # hidden inside walls
    if atlas == 'int': return (13 if g == 'ceil' else 20) * (.55 if room in ('garage', 'garage2') else .6 if room and (room.startswith('closet') or room in ('wic', 'hallcl')) else 1)
    if atlas == 'fix': return 8 if room in ('garage', 'garage2') else {'furn': 12, 'door': 9}.get(g, 14)
    return None
def ext_density(P, o):
    d = np.maximum.reduce([-8 - P[:, 0], P[:, 0] - 68, -12 - P[:, 1], P[:, 1] - 95, np.zeros(len(P))])
    base = 5 if o['g'] == 'roof' else 2.5 if o.get('c') == 'slab' else 9
    return np.where(d <= 0, base, np.where(d < 25, 4, np.where(d < 80, 1.6, np.where(d < 250, .4, .05))))
def oct_enc(n):
    n = n / np.maximum(1e-9, np.abs(n).sum(-1, keepdims=True)); xy = n[..., :2].copy(); neg = n[..., 2] < 0
    f = (1 - np.abs(xy[..., ::-1])) * np.where(xy >= 0, 1, -1); xy[neg] = f[neg]; return xy * .5 + .5
def oct_dec(u):
    p = u * 2 - 1; z = 1 - np.abs(p).sum(-1); xy = p.copy(); neg = z < 0
    f = (1 - np.abs(p[..., ::-1])) * np.where(p >= 0, 1, -1); xy[neg] = f[neg]; v = np.concatenate([xy, z[..., None]], -1); return v / np.linalg.norm(v, axis=-1, keepdims=True)

def geo(o):
    """triangle soup of an already triangulated object in world space: P (n,3 verts,3), N same, material index, vertex ids"""
    me = o.data; nv, nt = len(me.vertices), len(me.polygons); M = np.array(o.matrix_world)
    co = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    vi = np.empty(nt * 3, np.int32); me.loops.foreach_get('vertex_index', vi)
    N = np.empty(nt * 9, np.float32); me.corner_normals.foreach_get('vector', N); N = N.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]); N /= np.maximum(1e-9, np.linalg.norm(N, axis=1, keepdims=True))
    mi = np.empty(nt, np.int32); me.polygons.foreach_get('material_index', mi)
    vi = vi.reshape(-1, 3); return co.astype(np.float32), vi, N.reshape(-1, 3, 3).astype(np.float32), mi

def prep():
    import bpy, bmesh, xatlas, cv2
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    import build as B; K = B.K; t0 = time.time()
    if STANDIN: standin(K)
    else: B.build(arg('parts').split(',') if arg('parts') else None)
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and ('g' not in o or not len(o.data.polygons)): print('dropped (untagged or empty):', o.name); bpy.data.objects.remove(o)
    bpy.context.view_layer.update(); vl = bpy.context.view_layer
    meshes = lambda: [o for o in bpy.data.objects if o.type == 'MESH']
    # apply modifiers, then decide on instancing: repeated scenery and very heavy repeats stay shared
    dg = bpy.context.evaluated_depsgraph_get()
    for o in meshes():
        if o.modifiers:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); o.modifiers.clear(); o.data = me
    users = {}
    for o in meshes(): users.setdefault(o.data.name, []).append(o)
    for objs in users.values():
        tri = sum(len(p.vertices) - 2 for p in objs[0].data.polygons); n = len(objs)
        inst = n >= 3 and ((objs[0]['g'] == 'site' and n * tri > 1500) or n * tri > 60000)
        for o in objs:
            if inst: o['inst'] = 1
            elif n > 1: o.data = o.data.copy()
    std = {'c', 'l', 'g', 'room', 'slot', 'nobake'}
    for o in meshes():
        if o.name.startswith('wall_tops'): o['nobake'] = 1   # section caps, seen only in the dollhouse cut: no lightmap, no shadow
    def key(o):
        clear = all(s.material and s.material.name in CLEAR for s in o.material_slots)
        return (o['g'], o.get('c', ''), o.get('l', ''), o.get('room', ''), o.get('slot', ''), clear, o.get('nobake', 0))
    groups = {}
    for o in meshes():
        for l in [l for l in o.data.uv_layers if l.name != 'UVMap']: o.data.uv_layers.remove(l)
        for a in list(o.data.color_attributes): o.data.color_attributes.remove(a)
        extra = [k for k in o.keys() if k not in std and not k.startswith('cycles') and k != 'inst']
        if o.get('inst') or o['g'] == 'door' or extra: continue
        groups.setdefault(key(o), []).append(o)
    n0 = len(meshes())
    for k, objs in groups.items():
        if len(objs) > 1: K.join(objs)
        o = objs[0]; o.name = o.data.name = (k[1] or k[2] or k[0])[:40] + ('.' + k[3] if k[3] else '') + ('.' + k[0])
        o.data.transform(o.matrix_world); o.parent = None; o.matrix_world.identity()
    log(f'joined {n0} -> {len(meshes())} objects')
    done = set()
    for o in meshes():
        if o.data.name in done: continue
        done.add(o.data.name); bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3]); bm.to_mesh(o.data); bm.free(); o.data.validate()
        if 'UVMap' not in o.data.uv_layers: K.box_uv(o.data)
        ms = [s.material.name if s.material else '' for s in o.material_slots]
        assert all(ms), f'{o.name}: empty material slot'
    # split every object into chart triangles and probe triangles (fiddly parts), collect
    vl.update(); at = {a: dict(add=[], probe=[], objs=[]) for a in SIZE}; occ = []
    for o in meshes():
        co, vi, N, mi = geo(o); names = [s.material.name for s in o.material_slots]; P = co[vi]; c = P.reshape(-1, 3).mean(0)
        clear = np.array([n in THIN_LIGHT for n in names])[np.minimum(mi, len(names) - 1)]
        for k in ('lm',): o.pop(k, None)
        if o.get('inst'): continue
        if o.pop('nobake', 0): log('not baked:', o.name, len(P), 'triangles'); continue
        if all(n in CLEAR for n in names): occ.append((o['g'] == 'furn', P, N, [names[i] for i in mi])); continue
        a = atlas_of(K, o, c); o['lm'] = a; o.data.uv_layers.new(name='UV1')
        cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ar = np.linalg.norm(cr, axis=1) / 2
        # weld by position for connectivity
        _, w = np.unique(np.round(co, 4), axis=0, return_inverse=True); w = w.ravel(); wv = w[vi]
        g = coo_matrix((np.ones(len(vi) * 2), (np.r_[wv[:, 0], wv[:, 1]], np.r_[wv[:, 1], wv[:, 2]])), shape=(w.max() + 1,) * 2)
        nc, lab = connected_components(g, False); tl = lab[wv[:, 0]]
        lo = np.full((nc, 3), 1e9); hi = -lo; np.minimum.at(lo, tl, P.min(1)); np.maximum.at(hi, tl, P.max(1))
        L = np.linalg.norm(hi - lo, axis=1); CA = np.bincount(tl, ar, nc); CN = np.bincount(tl, minlength=nc)
        tc = P.mean(1); d = ext_density(tc, o) if a == 'ext' else np.full(len(vi), density(o, a, c), float)
        cd = np.bincount(tl, d * ar, nc) / np.maximum(CA, 1e-9)
        weff = np.minimum(CA / (2 * np.maximum(L, 1e-6)), L); pb = (weff * cd < 2.6) | (L * cd < (12 if a == 'ext' else 6)) | (CA * cd * cd < .5 * CN)
        prb = pb[tl] | clear | (ar < 1e-9)
        at[a]['objs'].append(dict(o=o, P=P, N=N, mats=[names[i] for i in mi], prb=prb, d=d, wv=wv, ar=ar, tc=np.where((L[tl] < 3)[:, None], (lo[tl] + hi[tl]) / 2, tc), furn=o['g'] == 'furn'))
    log(f'classified, {time.time() - t0:.0f}s'); stats = {}
    bake = {}   # name -> list of (P, N, mats, uv or None)
    smp = {}
    for a, R in SIZE.items():
        S = [s for s in at[a]['objs']]
        if not S: continue
        atl = xatlas.Atlas(); used = []; est = sum((s['ar'] * s['d'] ** 2)[~s['prb']].sum() for s in S); sc = min(1.6, math.sqrt(R * R * .6 / max(est, 1)))
        for s in S:
            q = np.where(~s['prb'])[0]
            if not len(q): continue
            # one mesh per density step so every triangle of a chart has one scale
            for dv in np.unique(s['d'][q]):
                qq = q[s['d'][q] == dv]; u, ix = np.unique(s['wv'][qq], return_inverse=True); ix = ix.reshape(-1, 3)
                pos = np.zeros((len(u), 3), np.float32); pos[ix.ravel()] = s['P'][qq].reshape(-1, 3)
                atl.add_mesh(pos * np.float32(dv * sc), ix.astype(np.uint32)); used.append((s, qq))
        co_, po = xatlas.ChartOptions(), xatlas.PackOptions(); co_.max_iterations = 1 if DRAFT else 2; po.padding = 4 if R < 3000 else 5; po.texels_per_unit = 1; po.bilinear = True; po.rotate_charts = True
        t = time.time(); atl.generate(co_, po); W, Hh = atl.width, atl.height; f = R / max(W, Hh)
        for s in S: s['uv'] = np.zeros((len(s['P']), 3, 2), np.float64)
        for i, (s, qq) in enumerate(used):
            _, ix, uv = atl[i]; s['uv'][qq] = (uv * [W, Hh])[ix] * f / R
        log(f'{a}: {atl.chart_count} charts, packed {W}x{Hh}, scale {f:.2f}, use {atl.utilization if np.isscalar(atl.utilization) else np.mean(atl.utilization):.2f}, {time.time() - t:.0f}s')
        # free 8x8 blocks for the probe patches; if the pack is too tight, shrink the charts a little and look again
        cell = 2.5 if a != 'ext' else 7; pn, pp, px = [], [], []; rng = np.random.default_rng(1); tot = 0; grow = 1.0
        count = lambda g: sum(len(np.unique(np.floor(s['tc'][s['prb']] / (cell * g)), axis=0)) for s in S if s['prb'].any())
        while True:
            mask = np.zeros((R, R), np.uint8)
            for s in S:
                q = ~s['prb']
                if q.any():
                    for tri in np.round((s['uv'][q] * R - .5) * 16).astype(np.int32): cv2.fillConvexPoly(mask, tri, 1, shift=4)
            cover = mask.sum() / R / R; mask = cv2.dilate(mask, np.ones((5, 5), np.uint8))
            free = np.argwhere(mask.reshape(R // PATCH, PATCH, R // PATCH, PATCH).max((1, 3)) == 0)[::-1]
            while count(grow) > len(free) and grow < 1.5: grow *= 1.1
            if count(grow) <= len(free): break
            grow = 1.0; log(f'{a}: {len(free)} free patches, shrinking the charts 5%')
            for s in S: s['uv'] *= .95
        for s in S:
            q = np.where(s['prb'])[0]
            if not len(q): continue
            _, inv = np.unique(np.floor(s['tc'][q] / (cell * grow)), axis=0, return_inverse=True); inv = inv.ravel()
            for k in range(inv.max() + 1):
                t = q[inv == k]; y, x = free[tot] * PATCH; tot += 1
                s['uv'][t] = (np.array([x, y]) + 1.5 + oct_enc(s['N'][t]) * 5) / R
                p = s['ar'][t] + 1e-9; pick = rng.choice(t, NS, p=p / p.sum()); r1, r2 = np.sqrt(rng.random(NS)), rng.random(NS)
                b = np.stack([1 - r1, r1 * (1 - r2), r1 * r2], 1)[..., None]
                n = (s['N'][pick] * b).sum(1); n /= np.maximum(1e-9, np.linalg.norm(n, axis=1, keepdims=True)); pn.append(n); pp.append((s['P'][pick] * b).sum(1) + n * .004); px.append((x, y))
                s.setdefault('smp', []).append(len(px) - 1)
        for s in S:
            uv = s['uv'].reshape(-1, 2).astype(np.float32); s['o'].data.uv_layers['UV1'].data.foreach_set('uv', uv.ravel())
            nm = 'A_furn' if s['furn'] else 'A_' + a; q = ~s['prb']; mt = np.array(s['mats'], object)
            if q.any(): bake.setdefault(nm, []).append((s['P'][q], s['N'][q], mt[q], s['uv'][q]))
            if s['prb'].any(): bake.setdefault('O_furn' if s['furn'] else 'O_all', []).append((s['P'][~q], s['N'][~q], mt[~q], None))
            for k in s.get('smp', []):   # tiny receiver quads, one per texel of the patch
                p, n = pp[k], pn[k]; h = np.where(np.abs(n[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); tx = np.cross(h, n); tx /= np.linalg.norm(tx, axis=1, keepdims=True); ty = np.cross(n, tx); e = .001
                c4 = np.stack([p - e * tx - e * ty, p + e * tx - e * ty, p + e * tx + e * ty, p - e * tx + e * ty], 1)
                gx, gy = np.meshgrid(np.arange(8), np.arange(8)); o4 = np.array([[0, 0], [1, 0], [1, 1], [0, 1]]); u4 = (np.stack([gx.ravel(), gy.ravel()], 1)[:, None] + o4 + px[k]) / R
                tri = [0, 1, 2, 0, 2, 3]; bake.setdefault(nm, []).append((c4[:, tri].reshape(-1, 3, 3), np.repeat(n, 6, 0).reshape(-1, 3, 3), np.array(['plastic_white'] * 128, object), u4[:, tri].reshape(-1, 3, 2)))
        ch = [(s['P'][q], s['N'][q], s['uv'][q]) for s in S for q in [~s['prb']] if q.any()]
        np.savez(f'{OUT}/charts_{a}.npz', P=np.concatenate([c[0] for c in ch]).astype(np.float32), N=np.concatenate([c[1] for c in ch]).astype(np.float32), uv=np.concatenate([c[2] for c in ch]).astype(np.float32))
        if px: smp[a + '_px'] = np.array(px); smp[a + '_n'] = np.array(pn)
        dens = [(math.sqrt(np.abs(np.cross(s['uv'][q][:, 1] - s['uv'][q][:, 0], s['uv'][q][:, 2] - s['uv'][q][:, 0])).sum() / 2 * R * R / max(s['ar'][q].sum(), 1e-9)), s['ar'][q].sum()) for s in S for q in [~s['prb']] if q.any()] if 0 else []
        dd = {}
        for s in S:
            q = ~s['prb']
            if q.any():
                e1, e2 = s['uv'][q][:, 1] - s['uv'][q][:, 0], s['uv'][q][:, 2] - s['uv'][q][:, 0]; ta = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2 * R * R
                k = s['o']['g']; v = dd.setdefault(k, [0, 0]); v[0] += ta.sum(); v[1] += s['ar'][q].sum()
        stats[a] = dict(size=R, charts=int(atl.chart_count), covered=round(float(cover), 3), probes=tot, texels_per_ft={k: round(math.sqrt(v[0] / v[1]), 1) for k, v in dd.items()}, texels=int(mask.sum()))
        log(a, stats[a])
    for o in meshes():
        if 'inst' in o: o['lm'] = ''
    skip = [o for o in bpy.data.objects if o.type == 'LIGHT']
    os.makedirs(OUT, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=OUT + '/scene.blend', compress=False)
    # ---- bake scene: a handful of merged meshes with plain diffuse stand-ins for the materials
    for o in meshes():
        if not o.get('inst'): bpy.data.objects.remove(o)
        else: o.hide_render = False
    for fu, P, N, m in occ: bake.setdefault('O_furn' if fu else 'O_all', []).append((P, N, np.array(m, object), None))
    simple = {}
    def mat(n):
        if n not in simple: simple[n] = bake_mat(K, n)
        return simple[n]
    for nm, L in bake.items():
        P = np.concatenate([l[0] for l in L]); N = np.concatenate([l[1] for l in L]); m = np.concatenate([l[2] for l in L]); n = len(P)
        me = bpy.data.meshes.new(nm); me.vertices.add(n * 3); me.vertices.foreach_set('co', P.astype(np.float32).ravel()); me.loops.add(n * 3); me.loops.foreach_set('vertex_index', np.arange(n * 3, dtype=np.int32)); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
        names, mi = np.unique(m.astype(str), return_inverse=True)
        for x in names: me.materials.append(mat(x))
        me.polygons.foreach_set('material_index', mi.astype(np.int32).ravel())
        if L[0][3] is not None:
            uv = me.uv_layers.new(name='UV1'); uv.data.foreach_set('uv', np.concatenate([l[3] for l in L]).astype(np.float32).ravel())
        me.update(); me.polygons.foreach_set('use_smooth', np.ones(n, bool)); me.normals_split_custom_set(N.reshape(-1, 3)); me.update()
        o = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(o)
    for me in {o.data for o in meshes() if o.get('inst')}:
        for i, x in enumerate(me.materials): me.materials[i] = mat(x.name)
    bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT + '/bake.blend', compress=False)
    np.savez(OUT + '/probes.npz', **smp); h = hashlib.sha1()
    for nm in sorted(bake):
        for l in bake[nm]: h.update(np.round(l[0], 3).tobytes()); h.update(''.join(sorted(set(l[2]))).encode()); h.update(b'' if l[3] is None else np.round(l[3], 5).tobytes())
    for o in skip: h.update(repr((o.name, tuple(o.location), o.data.energy, tuple(o.data.color))).encode())
    json.dump(dict(stamp=h.hexdigest()[:12], stats=stats, size=SIZE, draft=DRAFT, prep_s=round(time.time() - t0)), open(OUT + '/prep.json', 'w'), indent=1); log(f'prep done in {time.time() - t0:.0f}s')

_avg = {}
def avg_tex(K, n):
    """mean linear colour of a material: texture mean times tint"""
    d = K.MATS.get(n, {'color': '#ff00ff'}); c = np.array(K.srgb(d.get('color', '#ffffff'))); t = d.get('tex')
    if t:
        if t not in _avg:
            p = os.path.join(K.ASSETS, 'tex', t + '_a.webp'); _avg[t] = np.array([.4] * 3)
            if os.path.exists(p):
                from PIL import Image; v = np.asarray(Image.open(p).convert('RGB').resize((128, 128), 4)) / 255.; _avg[t] = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4).mean((0, 1))
        c = c * _avg[t]
    return c
THROUGH = {'glass_clear': (.94, 0, 0), 'glass_obscure': (.86, 0, 0), 'glass_block': (.86, .04, 0), 'glass_smoke': (.5, .05, 0), 'water': (.85, 0, 0), 'screen_mesh': (.74, .1, 0), 'curtain_sheer': (.4, .2, .35), 'lamp_shade': (.15, .25, .55), 'glass_bell_lit': (.25, .15, .5), 'bulb_glow': (.95, 0, 0)}  # transparent, diffuse, translucent, per surface
def bake_mat(K, n):
    import bpy
    m = bpy.data.materials.new('B_' + n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links
    out = nt.nodes.new('ShaderNodeOutputMaterial'); d = K.MATS.get(n, {}); c = avg_tex(K, n) if n in K.MATS else np.array([.5] * 3)
    if d.get('metal', 0) > .5: c = c * .7
    c = np.clip(c, .01, .86); dif = nt.nodes.new('ShaderNodeBsdfDiffuse')
    thr = THROUGH.get(n) or ((1 - d['opacity'], d['opacity'], 0) if d.get('opacity', 1) < 1 else (d['transmission'] * .9, .08, 0) if d.get('transmission', 0) > .3 else None)
    if not thr and any(w in n for w in ('leaf', 'frond', 'hedge', 'vine', 'flower')): thr = (0, .7, .4)   # single sheets: some light goes through
    if not thr: dif.inputs[0].default_value = (*c, 1); L.new(dif.outputs[0], out.inputs[0]); return m
    tint = np.clip(np.array(K.srgb(d.get('color', '#ffffff'))), .05, 1); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); wt = tint / tint.max() if n not in ('screen_mesh', 'glass_smoke') else np.ones(3)
    if n == 'water': wt = np.array([.8, .97, 1])
    tr.inputs[0].default_value = (*(wt * thr[0]), 1); dif.inputs[0].default_value = (*(c * thr[1]), 1); ad = nt.nodes.new('ShaderNodeAddShader'); L.new(tr.outputs[0], ad.inputs[0]); L.new(dif.outputs[0], ad.inputs[1])
    if thr[2]:
        tl = nt.nodes.new('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value = (*(c * thr[2]), 1); a2 = nt.nodes.new('ShaderNodeAddShader'); L.new(ad.outputs[0], a2.inputs[0]); L.new(tl.outputs[0], a2.inputs[1]); ad = a2
    L.new(ad.outputs[0], out.inputs[0]); return m

# ------------------------------------------------------------------ bake
def lights(layer):
    """sun and sky are read from shot.py's lighting() so previews and bakes always agree"""
    import bpy, shot
    for o in [o for o in bpy.data.objects if o.name.startswith('Sun')]: bpy.data.objects.remove(o)
    shot.lighting({'sky': 'day', 'day': 'day', 'gold': 'gold', 'lamp': 'night'}.get(layer, 'clay'))
    bg = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == 'BACKGROUND')
    if layer in ('day', 'gold', 'lamp'): bg.inputs[1].default_value = 0
    if layer in ('valid', 'furnao'): bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 1
    for o in bpy.data.objects:
        if o.name.startswith('Sun'): o.hide_render = layer not in ('day', 'gold')
def bake():
    import bpy
    import build as B; K = B.K
    pj = json.load(open(OUT + '/prep.json')); stamp, size = pj['stamp'], pj['size']; only = arg('only'); only = only.split(',') if only else None
    todo = []
    for a in ('int', 'fix', 'ext'):
        if a not in pj['stats']: continue
        for l in ['valid'] + list(SPP[a]):
            spp = 8 if l == 'valid' else SPP[a][l]; nm = f'{a}_{l}'
            if only and nm not in only and l != 'valid': continue
            f = f'{RAW}/{nm}.npz'; have = 0
            if os.path.exists(f) and '--force' not in A:
                z = np.load(f); have = int(z['spp']) if str(z['stamp']) == stamp else 0
            if have < spp: todo.append((a, l, spp, have))
    if not todo: log('all layers are baked'); return
    log('to bake:', ', '.join(f'{a}_{l} {h}/{n}' for a, l, n, h in todo)); bpy.ops.wm.open_mainfile(filepath=OUT + '/bake.blend')
    s = bpy.context.scene; s.render.engine = 'CYCLES'; cy = s.cycles; cy.device = 'CPU'; s.render.threads_mode = 'AUTO'; O = bpy.data.objects
    cy.max_bounces = 8; cy.diffuse_bounces = 6 if not DRAFT else 4; cy.transparent_max_bounces = 16; cy.sample_clamp_indirect = 6; cy.sample_clamp_direct = 0; cy.use_adaptive_sampling = False; cy.caustics_reflective = cy.caustics_refractive = False
    s.render.bake.margin = 0; s.render.bake.use_clear = False; s.render.use_persistent_data = True; s.render.bake.use_selected_to_active = False
    bpy.ops.object.select_all(action='DESELECT'); T = json.load(open(OUT + '/times.json')) if os.path.exists(OUT + '/times.json') else {}
    black = bpy.data.materials.new('furn_ao'); black.use_nodes = True; nt = black.node_tree; nt.nodes.clear(); lp, mr, tr, df, mx, ou = [nt.nodes.new('ShaderNode' + x) for x in ('LightPath', 'MapRange', 'BsdfTransparent', 'BsdfDiffuse', 'MixShader', 'OutputMaterial')]
    df.inputs[0].default_value = (0, 0, 0, 1); mr.inputs[1].default_value, mr.inputs[2].default_value = 1.5, 5; nt.links.new(lp.outputs['Ray Length'], mr.inputs[0]); nt.links.new(mr.outputs[0], mx.inputs[0]); nt.links.new(df.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], ou.inputs[0])
    for a, l, spp, have in todo:
        R = size[a]; im = bpy.data.images.new('T', R, R, alpha=True, float_buffer=True, is_data=True)
        recv = [O[n] for n in {'int': ['A_int'], 'fix': ['A_fix', 'A_furn'], 'ext': ['A_ext']}[a] if n in O]
        if not recv: continue
        hidef = a == 'int' and l != 'furnao'
        for o in O:
            if o.type == 'MESH': o.hide_render = hidef and o.name in ('A_furn', 'O_furn'); o.visible_diffuse = o.visible_shadow = True; o.hide_set(False)
        lights(l); swapped = []
        if l == 'furnao':
            for o in O:
                if o.type == 'MESH' and o.name not in ('A_furn', 'O_furn'): o.visible_diffuse = o.visible_shadow = False
                elif o.type == 'MESH': swapped.append((o, list(o.data.materials))); [o.data.materials.__setitem__(i, black) for i in range(len(o.data.materials))]
        for o in recv:
            for m in o.data.materials:
                n = next((n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'), None) or m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; m.node_tree.nodes.active = n; n.select = True
            o.data.uv_layers.active = o.data.uv_layers['UV1']
        tex = pj['stats'][a]['texels']; step = max(8, min(spp, int(PASS_TEXSAMPLES / tex) // 8 * 8)); f = f'{RAW}/{a}_{l}.npz'
        acc = np.load(f)['img'] * have if have else np.zeros((R, R, 4 if l == 'valid' else 3), np.float32)
        while have < spp:
            n = min(step, spp - have); cy.samples = n; cy.seed = have + 1; s.world.light_settings.distance = .1
            with Lock():
                t = time.time(); im.pixels.foreach_set(np.zeros(R * R * 4, np.float32))
                for o in recv:
                    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
                    if l == 'valid': bpy.ops.object.bake(type='AO', use_clear=False, margin=0, uv_layer='UV1')
                    else: bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'} if l != 'furnao' else {'DIRECT'}, use_clear=False, margin=0, uv_layer='UV1')
                b = np.empty(R * R * 4, np.float32); im.pixels.foreach_get(b); dt = time.time() - t
            b = b.reshape(R, R, 4); acc = acc + b[..., :acc.shape[2]] * n; have += n; T[f'{a}_{l}'] = [spp, round((T.get(f'{a}_{l}', [0, 0])[1] if have > n else 0) + dt, 1)]
            np.savez(f + '.tmp.npz', img=(acc / have).astype(np.float32), spp=have, stamp=stamp); os.replace(f + '.tmp.npz', f); json.dump(T, open(OUT + '/times.json', 'w'))
            log(f'{a}_{l}: {have}/{spp} spp, {dt:.0f}s, mean {b[..., :3].mean():.3f}')
        for o, ms in swapped: [o.data.materials.__setitem__(i, m) for i, m in enumerate(ms)]
        bpy.data.images.remove(im)
    Lock.release()

# ------------------------------------------------------------------ encode
def fill(img, ok, it=None):
    """push-pull inpainting: every texel that is not ok gets the average of its nearest good neighbours"""
    import cv2
    w = ok.astype(np.float32); c = img * w[..., None]; pyr = [(c, w)]
    while min(c.shape[:2]) > 2:
        h, wd = c.shape[0] // 2 * 2, c.shape[1] // 2 * 2; c = c[:h, :wd].reshape(h // 2, 2, wd // 2, 2, -1).sum((1, 3)); w = w[:h, :wd].reshape(h // 2, 2, wd // 2, 2).sum((1, 3))
        k = np.minimum(1, w) / np.maximum(w, 1e-9); c = c * k[..., None]; w = np.minimum(1, w); pyr.append((c, w))
    r = pyr[-1][0] / np.maximum(pyr[-1][1], 1e-9)[..., None]
    for c, w in pyr[-2::-1]:
        up = cv2.resize(r, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_LINEAR); r = c + up * (1 - w)[..., None]
    return r
def narrow(a, R, good, reach):
    """Strips and small charts (trim, frames, mantels) are too thin for an image-space denoiser. For their texels: weights over the
    nearest good texels in the real world, across chart borders, on surfaces that face the same way."""
    import cv2; from scipy.spatial import cKDTree; from scipy import ndimage
    z = np.load(f'{OUT}/charts_{a}.npz'); P, N, uv = z['P'], z['N'], z['uv'].astype(np.float64) * R - .5; ids = np.zeros((R, R), np.int32)
    for i, t in enumerate(np.round(uv * 16).astype(np.int32)): cv2.fillConvexPoly(ids, t, i + 1, shift=4)
    m = ids > 0; lab, n = ndimage.label(m); d = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 3); wide = ndimage.maximum(d, lab, np.arange(n + 1)); wide[0] = 99
    tm = wide[lab] < 7; del d; yx = np.argwhere(m); t = ids[m] - 1; del ids; q = yx[:, ::-1].astype(np.float64); A0, e1, e2 = uv[t, 0], uv[t, 1] - uv[t, 0], uv[t, 2] - uv[t, 0]; det = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]; det = np.where(np.abs(det) < 1e-9, 1e-9, det); w = q - A0
    b1 = np.clip((w[:, 0] * e2[:, 1] - w[:, 1] * e2[:, 0]) / det, 0, 1); b2 = np.clip((e1[:, 0] * w[:, 1] - e1[:, 1] * w[:, 0]) / det, 0, 1); k = np.maximum(1, b1 + b2); b1, b2 = b1 / k, b2 / k; b = np.stack([1 - b1 - b2, b1, b2], 1)[..., None]
    F = np.concatenate([(P[t] * b).sum(1), (N[t] * b).sum(1) * reach * 1.6], 1).astype(np.float32); ok = good[m]; tgt = tm[m]
    if not tgt.any() or not ok.any(): return None
    src = np.where(ok)[0]; Fs = F[src]; tr = cKDTree(Fs); F = F[tgt]; K = 48; IX, WT = np.empty((len(F), K), np.int32), np.empty((len(F), K), np.float32); log(f'{a}: {len(F)} narrow texels of {len(yx)}')
    for i in range(0, len(F), 100000):   # in chunks: the full neighbour table in 64 bit would not fit beside other jobs
        dist, ix = tr.query(F[i:i + 100000], k=K, distance_upper_bound=reach, workers=2); miss = ~np.isfinite(dist); ix[miss] = 0; dist[miss] = 1e9; IX[i:i + 100000] = ix; off = ((Fs[ix, :3] - F[i:i + 100000, None, :3]) * F[i:i + 100000, None, 3:]).sum(-1) / (reach * 1.6)   # height above the target's own plane: a dark hidden face just behind must not count
        WT[i:i + 100000] = np.exp(-np.minimum(dist / (reach * .45), 30) ** 2 / 2 - np.minimum(np.abs(off) / .015, 30) ** 2 / 2)
    return yx[tgt].astype(np.int32), yx[src].astype(np.int32), IX, WT
def apply_narrow(nb, raw, v, passes):
    """first pass gathers raw samples (unbiased, no clipping: most of the light sits in few samples), later passes smooth the result"""
    ty, sy, ix, wt = nb; done = np.zeros(v.shape[:2], bool)
    for p in range(passes):
        x = (v if p else raw)[sy[:, 0], sy[:, 1]]; out = v[ty[:, 0], ty[:, 1]]
        for i in range(0, len(ty), 200000):
            w = wt[i:i + 200000, :, None]; W = w.sum(1); m = (x[ix[i:i + 200000]] * w).sum(1) / np.maximum(W, 1e-9); o = W[:, 0] > 1e-3; out[i:i + 200000][o] = m[o]
        v[ty[:, 0], ty[:, 1]] = out
    done[ty[:, 0], ty[:, 1]] = True; return done
def denoise(v, mb=700):
    """OIDN lightmap filter with a memory cap (it tiles by itself)"""
    from pyoidn import Device; from pyoidn.filter import Filter, OIDN_FILTER_TYPE_RT_LIGHTMAP, OIDN_FORMAT_FLOAT3
    v = np.ascontiguousarray(v, np.float32); out = np.zeros_like(v)
    with Device() as d:
        d.commit(); f = Filter(d, OIDN_FILTER_TYPE_RT_LIGHTMAP); f.set_image('color', v, OIDN_FORMAT_FLOAT3); f.set_image('output', out, OIDN_FORMAT_FLOAT3); f.set_int('maxMemoryMB', mb); f.commit(); f.execute(); f.release()
    assert out.max() > 0 or v.max() == 0, 'denoiser returned nothing'; return out
def encode():
    from PIL import Image; import cv2
    pj = json.load(open(OUT + '/prep.json')); size = pj['size']; pr = np.load(OUT + '/probes.npz'); man = dict(encoding='irradiance = pow(texel, 3.0) * range; linear data, no sRGB', units='true irradiance E: outgoing radiance = albedo / PI * E (three.js lightMap intensity 1)',
        flipY=False, uv='TEXCOORD_1', mips='LOD 0 to 2 only (4 px chart padding; 8 px probe patches)', layers=dict(sky='blue sky only', day='sun az 150 el 52', gold='sun az 247 el 17', lamp='all ceiling and table lamps', furnao='MULTIPLIER (0..1) for the int atlas, apply only while furniture is shown'), atlases={})
    def save(name, v):
        """v: bottom-up linear image; writes the full and _s webp and returns the range"""
        r = float(np.percentile(v.max(-1)[v.max(-1) > 0], 99.9)) if v.max() > 0 else 1.; r = max(r, 1e-4); rng = np.random.default_rng(0)
        for suf, im in (('', v), ('_s', cv2.resize(v, (v.shape[1] // 2, v.shape[0] // 2), interpolation=cv2.INTER_AREA))):
            e = np.clip(im / r, 0, 1) ** (1 / 3) * 255; e = np.clip(e + rng.random(e.shape[:2])[..., None] - .5, 0, 255)
            Image.fromarray(np.round(e[::-1]).astype(np.uint8)).save(f'{LM}/{name}{suf}.webp', quality=93, method=6)
        return r
    for a in pj['stats']:
        R = size[a]; vf = f'{RAW}/{a}_valid.npz'
        if not os.path.exists(vf): print('no raw data for', a); continue
        z = np.load(vf)['img']; cov = z[..., 3] > .5 if z[..., 3].max() > 0 else z[..., 0] > 0; good = cov & (z[..., 0] > .12); px = pr[a + '_px'] if a + '_px' in pr else []; N = pr[a + '_n'] if len(px) else None
        pm = np.zeros((R, R), bool)
        for x, y in px: pm[y:y + 8, x:x + 8] = True
        sam = good.copy(); good &= ~pm; layers = {}; nb = narrow(a, R, good, .5 if a != 'ext' else 1.2)
        g = (np.stack(np.meshgrid(np.arange(8), np.arange(8)), -1) - 1) / 5; dirs = oct_dec(np.clip(g, 0, 1))
        basis = lambda n: np.concatenate([np.maximum(n, 0) ** 2, np.maximum(-n, 0) ** 2], -1)
        for l in SPP[a]:
            f = f'{RAW}/{a}_{l}.npz'
            if not os.path.exists(f): continue
            z = np.load(f)
            if str(z['stamp']) != pj['stamp']: print('stale, skipped:', a, l); continue
            v = np.maximum(np.nan_to_num(z['img']), 0) * (math.pi if l != 'furnao' else 1); t = time.time(); pv = []
            for (x, y), n in zip(px, N if len(px) else []):   # ambient cube fit per probe patch
                e = v[y:y + 8, x:x + 8].reshape(-1, 3); ok = sam[y:y + 8, x:x + 8].ravel()
                if ok.sum() < 6: ok = np.ones(64, bool)
                e = e[ok]; m = e.mean(0); hi = np.percentile(e, 95, axis=0) + 1e-6; e = np.minimum(e, hi); m = e.mean(0); X = basis(n[ok]); lam = 1.5
                c = np.linalg.solve(X.T @ X + lam * np.eye(6), X.T @ (e - m)) + m; pv.append(np.maximum(basis(dirs) @ c, m * .05))
            good_l = good
            if l == 'furnao': v = np.minimum(v, 1)
            raw = v; v = fill(v, good_l)
            v = denoise(v)
            v = np.maximum(v, 0); v = fill(v, good_l | (apply_narrow(nb, raw, v, 4 if DRAFT else 2) if nb else False))
            for (x, y), p in zip(px, pv): v[y:y + 8, x:x + 8] = p
            if l == 'furnao': v = np.repeat(v.mean(-1, keepdims=True), 3, -1)
            np.save(f'{RAW}/{a}_{l}.final.npy', v.astype(np.float16)); r = save(f'{a}_{l}', v)
            layers[l] = dict(file=f'{a}_{l}.webp', small=f'{a}_{l}_s.webp', range=round(r, 5), **({'multiply': True} if l == 'furnao' else {}))
            log(f'{a}_{l}: range {r:.3f}, {os.path.getsize(f"{LM}/{a}_{l}.webp") / 1e3:.0f} kB, {time.time() - t:.0f}s')
        man['atlases'][a] = dict(size=R, layers=layers)
    json.dump(man, open(LM + '/manifest.json', 'w'), indent=1)

def report():
    pj = json.load(open(OUT + '/prep.json')); T = json.load(open(OUT + '/times.json')) if os.path.exists(OUT + '/times.json') else {}
    for a, s in pj['stats'].items(): print(f"{a}: {s['size']} px, {s['charts']} charts, {s['covered'] * 100:.0f}% covered, {s['probes']} probe patches, texels per ft {s['texels_per_ft']}")
    print('bake seconds:', {k: v[1] for k, v in T.items()}, 'total', round(sum(v[1] for v in T.values())))
    man = json.load(open(LM + '/manifest.json')); miss = [f'{a}_{l}' for a in pj['stats'] for l in SPP[a] if l not in man['atlases'].get(a, {}).get('layers', {})]
    if miss: print('WARNING, layers missing:', miss)
    sz = lambda p: sum(os.path.getsize(f) for f in glob.glob(p)) / 1e6; s = sz(LM + '/*_s.webp'); print(f"lightmaps: {sz(LM + '/*.webp') - s:.2f} MB desktop, {s:.2f} MB phone (_s)")
    g = LM + '/../house.glb'; print(f'house.glb {os.path.getsize(g) / 1e6:.2f} MB')
def verify():
    """--eye X,Y,h --at X,Y,h [--fov 75] [--light sky|day|gold|lamp] : out/verify.png = lightmap*albedo | Cycles. Both use the bake materials, camera sees irradiance*albedo only."""
    import bpy; from mathutils import Vector; from PIL import Image
    import build as B; K = B.K; l = arg('light', 'sky'); man = json.load(open(LM + '/manifest.json')); W, Hh = 480, 320; res = []
    for mode in ('lm', 'cycles'):
        bpy.ops.wm.open_mainfile(filepath=OUT + ('/bake.blend')); s = bpy.context.scene; O = bpy.data.objects; lights(l)
        for n in ('A_furn', 'O_furn'):
            if n in O: O[n].hide_render = True
        if mode == 'lm':
            for n, a in (('A_int', 'int'), ('A_fix', 'fix'), ('A_ext', 'ext')):
                if n not in O or l not in man['atlases'].get(a, {}).get('layers', {}): continue
                L = man['atlases'][a]['layers'][l]; im = bpy.data.images.load(os.path.join(LM, L['file'])); im.colorspace_settings.name = 'Non-Color'
                for i, m in enumerate(O[n].data.materials):
                    m = m.copy(); O[n].data.materials[i] = m; nt = m.node_tree; dif = next((x for x in nt.nodes if x.type == 'BSDF_DIFFUSE'), None); col = tuple(dif.inputs[0].default_value) if dif else (.5, .5, .5, 1); nt.nodes.clear(); N = nt.nodes.new; ln = nt.links.new
                    u, t, p, e, o = N('ShaderNodeUVMap'), N('ShaderNodeTexImage'), N('ShaderNodeVectorMath'), N('ShaderNodeEmission'), N('ShaderNodeOutputMaterial'); u.uv_map = 'UV1'; t.image = im; p2, p3 = N('ShaderNodeVectorMath'), N('ShaderNodeVectorMath')
                    p.operation = p2.operation = p3.operation = 'MULTIPLY'; k = L['range'] / math.pi; p3.inputs[1].default_value = [c * k for c in col[:3]]; ln(u.outputs[0], t.inputs[0]); ln(t.outputs[0], p.inputs[0]); ln(t.outputs[0], p.inputs[1]); ln(p.outputs[0], p2.inputs[0]); ln(t.outputs[0], p2.inputs[1]); ln(p2.outputs[0], p3.inputs[0]); ln(p3.outputs[0], e.inputs[0]); ln(e.outputs[0], o.inputs[0])
        e, t = [Vector([float(v) for v in arg(k).split(',')]) for k in ('eye', 'at')]; c = bpy.data.cameras.new('C'); c.angle = math.radians(float(arg('fov', '75'))); c.clip_start = .1; c.clip_end = 2000
        o = bpy.data.objects.new('C', c); o.location = e; o.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(o); s.camera = o; s.render.resolution_x, s.render.resolution_y = W, Hh
        s.render.engine = 'CYCLES'; s.cycles.samples = 8 if mode == 'lm' else 64; s.cycles.max_bounces = 1 if mode == 'lm' else 8; s.cycles.transparent_max_bounces = 16; s.cycles.use_denoising = mode != 'lm'; s.view_settings.view_transform = 'Raw'
        s.render.image_settings.file_format = 'OPEN_EXR'; s.render.filepath = f'{OUT}/v_{mode}.exr'
        with Lock(): bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(s.render.filepath); b = np.empty(W * Hh * 4, np.float32); im.pixels.foreach_get(b); res.append(b.reshape(Hh, W, 4)[::-1, :, :3])
    a, b = res; k = .6 / max(1e-6, np.percentile(b, 90)); im = np.clip(np.concatenate([a, b], 1) * k, 0, 1) ** (1 / 2.2); Image.fromarray((im * 255).astype(np.uint8)).save(arg('png', OUT + '/verify.png'))
    print(f'mean lm {a.mean():.4f} cycles {b.mean():.4f}; median ratio {np.median((a.mean(-1) + 1e-4) / (b.mean(-1) + 1e-4)):.3f}; median abs diff {np.median(np.abs(a - b)) / b.mean() * 100:.1f}%')

if __name__ == '__main__':
    os.nice(10); cmd = A[1] if len(A) > 1 else 'all'
    if cmd in ('prep', 'all'): prep()
    if cmd in ('bake', 'all'): bake()
    if cmd in ('encode', 'all'): encode()
    if cmd == 'report': report()
    if cmd == 'verify': verify()
    import resource; log(f'{cmd}: peak memory {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.1f} GB')
