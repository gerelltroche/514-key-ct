"""Builds app/v2/assets/dogs/<id>.glb and dogs.json from breeds.py.   python3 tools/v2/dogs/build_dogs.py [mud risa]
Needs bpy, numpy, scikit-image and node (tools/v2/pack for meshopt). Takes about a minute."""
import sys, os, json, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); ROOT = os.path.abspath(HERE + '/../../..')
import bpy
from mathutils import Vector
from skimage.measure import marching_cubes
from breeds import DOGS
OUT = ROOT + '/app/v2/assets/dogs'; TMP = os.environ.get('DOGTMP', '/tmp/dogs-build'); os.makedirs(TMP, exist_ok=True); os.makedirs(OUT, exist_ok=True)
flip = lambda v: (-v[0], v[1], v[2])

def expand(prims):
    out = []
    for p in prims:
        out.append(p)
        if p['mirror']: q = dict(p); q['a'], q['b'], q['comb'] = flip(p['a']), flip(p['b']), flip(p['comb']); q['bone'] = p['bone'].replace('L', 'R') if p['bone'].rstrip('12').endswith('L') else p['bone']; out.append(q)
    return out
def cone(p, X):
    """Distance to a rounded cone, squashed by s about its own middle."""
    a, b, s = np.array(p['a'], float), np.array(p['b'], float), np.array(p['s'], float); Y = (X - a) / s; d = (b - a) / s; L = d @ d + 1e-12
    t = np.clip(Y @ d / L, 0, 1); r = p['r0'] + (p['r1'] - p['r0']) * t; return (np.linalg.norm(Y - t[:, None] * d, axis=1) - r) * min(s)**.5
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def field(prims, X):
    d = None
    for p in prims: q = cone(p, X); d = q if d is None else smin(d, q, p['k'])
    return d
def grad(f, X, e=.003):
    g = np.stack([f(X + np.eye(3)[i] * e) - f(X - np.eye(3)[i] * e) for i in range(3)], 1); return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def noise(X, f, seed=0):
    r = np.random.RandomState(seed); K = r.normal(size=(10, 3)) * f; ph = r.rand(10) * 6.28; return np.sin(X @ K.T + ph).mean(1) * 1.6

def polygonise(f, prims, vox):
    P = np.array([p[e] for p in prims for e in 'ab']); R = max(max(p['r0'], p['r1']) for p in prims); lo = P.min(0) - R - .02; hi = P.max(0) + R + .02; n = np.ceil((hi - lo) / vox).astype(int) + 1
    ax = [lo[i] + np.arange(n[i]) * vox for i in range(3)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3); V = np.concatenate([f(g) for g in np.array_split(G, max(1, len(G) // 400000))]).reshape(n)
    v, t, _, _ = marching_cubes(V, 0, spacing=(vox,) * 3); return v + lo, t[:, ::-1] if False else t

def decimate(v, t, target, dens):
    me = bpy.data.meshes.new('m'); me.from_pydata(v.tolist(), [], t.tolist()); o = bpy.data.objects.new('m', me); bpy.context.scene.collection.objects.link(o); g = o.vertex_groups.new(name='d')
    for i, w in enumerate(dens): g.add([i], float(w), 'REPLACE')
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, target * 2 / len(t)); m.vertex_group = 'd'; m.invert_vertex_group = True; m.vertex_group_factor = 1.0; m.use_symmetry = False
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg).to_mesh(); e.calc_loop_triangles(); V = np.array([q.co for q in e.vertices]); T = np.array([q.vertices for q in e.loop_triangles]); bpy.data.objects.remove(o); return V, T

def ellipsoid_mesh(f, c, r, vox):
    c = np.array(c); n = int(np.ceil(2 * r / vox)) + 1; ax = [c[i] - r + np.arange(n) * vox for i in range(3)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3); v, t, _, _ = marching_cubes(f(G).reshape((n,) * 3), 0, spacing=(vox,) * 3); return v + (c - r), t

def patches(id, X, base):
    """Where a two-colour coat carries colour (1) and where it stays white (0). Edges are roughened again in the shader."""
    x, y, z = np.abs(X[:, 0]), X[:, 1], X[:, 2]; n = noise(X, 9 if id == 'mud' else 4, 3) * .5 + noise(X, 22 if id == 'mud' else 10, 5) * .25
    if id == 'mud':
        hd = smooth(.28, .34, z); y = y + .047 + .065 * hd; z = z + .012 * hd
        saddle = smooth(.44, .52, y + n * .05) * smooth(.16, .08, z + n * .05) * smooth(-.47, -.41, z)
        head = smooth(.36, .42, z) * smooth(.70, .77, y) * (1 - smooth(.05, .03, x + n * .02) * smooth(.40, .5, z)) * (1 - smooth(.655, .68, z) * smooth(.905, .885, y)) * smooth(.79, .84, y + n * .02)
        return np.maximum(base, np.maximum(saddle * (z < .3), head))
    head = smooth(2.02, 2.12, y + n * .03) * smooth(.5, .7, z) * (1 - smooth(.05, .03, x) * smooth(1.05, 1.15, z)) * (1 - .0 * z)
    a = smooth(.28, .20, np.sqrt(((y - 1.68) / 1.) ** 2 + ((z + .05) / 1.25) ** 2) + n * .09); b = smooth(.24, .17, np.sqrt((y - 1.62) ** 2 + (z + .72) ** 2) + n * .08); return np.maximum(base, np.maximum(head, np.maximum(a, b)))

def build(id):
    D = DOGS[id](); J = {}
    for k, (p, c) in D['J'].items():
        J[k] = (p, c)
    for k, (p, c) in list(J.items()):
        if k.rstrip('12').endswith('L'): J[k.replace('L', 'R')] = (p.replace('L', 'R') if p.rstrip('12').endswith('L') else p, flip(c))
    order = []
    def add(k): order.append(k); [add(q) for q in J if J[q][0] == k]
    add('root'); bi = {k: i for i, k in enumerate(order)}
    prims = expand(D['prims']); main = [p for p in prims if p['part'] != 'jaw']; jawp = [p for p in prims if p['part'] == 'jaw']; ey = D['eye']; es = [np.array(ey['at']), np.array(flip(ey['at']))]
    def fmain(X):
        d = field(main, X)
        for e in es: d = np.maximum(d, -smin(np.linalg.norm(X - e, axis=1) - ey['socket'], np.full(len(X), 9.), .01))
        # stop between the eyes, line under the lip
        return d
    fjaw = lambda X: field(jawp, X)
    parts = []
    hc = np.array(J['head'][1])
    for nm, f, pr, tgt in (('main', fmain, main, D['verts']), ('jaw', fjaw, jawp, 330)):
        v, t = polygonise(f, pr, D['vox']); r = D['withers']; hd = np.exp(-np.maximum(0, np.linalg.norm((v - es[0]) * [0 if False else 1, 1, 1], axis=1).clip(0) if False else np.minimum(np.linalg.norm(v - es[0], axis=1), np.linalg.norm(v - es[1], axis=1))) / (.10 * r ** .5)); face = smooth(hc[2] - .1, hc[2] + .15, v[:, 2]) * (v[:, 1] > hc[1] - .12)
        paw = smooth(.16, .05, v[:, 1]) * (1 if id == 'risa' else .4); dens = np.clip(.12 + .75 * hd + .3 * face + .45 * paw, 0, 1); v, t = decimate(v, t, tgt, dens)
        for _ in range(3): g = grad(f, v); v = v - g * np.clip(f(v), -.01, .01)[:, None]
        # wind triangles outward
        g = grad(f, v); fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); 
        if (np.einsum('ij,ij->i', fn, g[t].mean(1)) > 0).mean() < .5: t = t[:, ::-1]
        parts.append((nm, v, t, g, f, pr))
    # ---- fields on the vertices
    V, T, N, W, COL, FX = [], [], [], [], [], []; off = 0
    allf = lambda X: np.minimum(fmain(X), fjaw(X)); bare_c = [np.array(D['nose']['at'])]
    for nm, v, t, n, f, pr in parts:
        d = np.stack([cone(p, v) for p in pr], 1); isear = np.array([p['part'] == 'ear' for p in pr]); near = d.argmin(1); ear = isear[near]; scale = np.array([.36 * min(p['r0'], p['r1']) + .012 for p in pr])
        w = np.exp(-(d - d.min(1, keepdims=True)) / scale); w[:, isear] *= ear[:, None]; hb = np.array([p['bone'] == 'head' for p in pr]); w[ear] *= (isear | hb)[None]
        side = np.array([0 if not p['mirror'] or abs(p['a'][0]) < 1e-6 else np.sign(p['a'][0]) for p in pr]); s = smooth(-.035, .035, v[:, 0]); w *= np.where(side[None] > 0, s[:, None], np.where(side[None] < 0, 1 - s[:, None], 1.))
        nk = np.array([p['bone'] in ('neck1', 'neck2', 'chest') for p in pr]); hj = np.array(J['head'][1]); face = smooth(-.02, .09 * D['withers'] ** .5, v[:, 2] - hj[2]) * hb[near] if nm == 'main' else np.zeros(len(v)); w[:, nk] *= (1 - face)[:, None]
        ww = w / w.sum(1, keepdims=True); fur = ww @ np.array([p['fur'] for p in pr]); comb = ww @ np.array([np.array(p['comb'], float) / np.linalg.norm(p['comb']) for p in pr]); curl = ww @ np.array([p['curl'] for p in pr]); pt = ww @ np.array([p['point'] for p in pr]); pa = ww @ np.array([p['patch'] for p in pr])
        # sharper hair edges on the clipped lines: use the nearest prim more than the blend
        w2 = w ** 3; w2 /= w2.sum(1, keepdims=True); fur = w2 @ np.array([p['fur'] for p in pr])
        B = np.zeros((len(v), len(order)))
        for i, p in enumerate(pr): B[:, bi[p['bone']]] = np.maximum(B[:, bi[p['bone']]], w[:, i])
        # smooth weights along the surface so bends stay round
        A = [[] for _ in v]
        E = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); E = np.concatenate([E, E[:, ::-1]]); deg = np.bincount(E[:, 0], minlength=len(v))[:, None]
        for _ in range(6): S = np.zeros_like(B); np.add.at(S, E[:, 0], B[E[:, 1]]); B = .5 * B + .5 * S / np.maximum(deg, 1)
        for _ in range(3): S = np.zeros_like(comb); np.add.at(S, E[:, 0], comb[E[:, 1]]); comb = .5 * comb + .5 * S / np.maximum(deg, 1)
        idx = np.argsort(-B, 1)[:, :4]; bw = np.take_along_axis(B, idx, 1); bw /= bw.sum(1, keepdims=True)
        # bare places: eyes, nose, lips, mouth
        de = np.minimum(np.linalg.norm(v - es[0], axis=1), np.linalg.norm(v - es[1], axis=1)); fur = fur * smooth(ey['r'] * 1.05, ey['r'] * 1.75, de); nz = np.array(D['nose']['at']); dn = np.linalg.norm((v - nz) / [D['nose']['w'], D['nose']['h'], D['nose']['d']], axis=1); fur = np.minimum(fur, fur * smooth(1.05, 1.9, dn))
        other = fjaw(v) if nm == 'main' else fmain(v); fur = fur * smooth(.000, .012, other)
        co = D['collar']; q = v - np.array(co['at']); cn = np.array(co['n']) / np.linalg.norm(co['n']); ax = np.abs(q @ cn); rad = np.linalg.norm(q - np.outer(q @ cn, cn), axis=1); neckish = (rad < co['r'] * 1.25) & ~ear; fur = np.where(neckish, fur * (.12 + .88 * smooth(co['h'] * .45, co['h'] * 1.15, ax)), fur)
        ao = np.ones(len(v))
        for h in (.02, .045, .09, .16): ao -= np.clip(h - allf(v + n * h), 0, h) / h * .24
        ct = comb - n * np.einsum('ij,ij->i', comb, n)[:, None] * .85; ct /= np.linalg.norm(ct, axis=1, keepdims=True) + 1e-6
        col = np.stack([patches(id, v, pa), pt, np.clip(ao, .5, 1), np.clip(fur / .16, 0, 1)], 1); fx = np.concatenate([ct, curl[:, None]], 1)
        V.append(v); T.append(t + off); off += len(v); N.append(n); W.append((idx, bw)); COL.append(col); FX.append(fx)
    V, T, N, COL, FX = map(np.concatenate, (V, T, N, COL, FX)); I = np.concatenate([a for a, _ in W]); WT = np.concatenate([b for _, b in W])
    # ---- nose, claws, tongue: small smooth glossy things, coloured by part (0 nose, .5 claw, 1 tongue)
    HV, HT, HN, HB, HC = [], [], [], [], []; o2 = 0
    def hard(f, c, r, vox, bone, code):
        nonlocal o2; v, t = ellipsoid_mesh(f, c, r, vox); g = grad(f, v, .0015); fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); t = t if (np.einsum('ij,ij->i', fn, g[t].mean(1)) > 0).mean() > .5 else t[:, ::-1]
        ao = np.clip(1 - np.clip(.006 - f(v + g * .006), 0, .006) / .006, .15, 1); HV.append(v); HT.append(t + o2); o2 += len(v); HN.append(g); HB.append(np.full(len(v), bi[bone])); HC.append(np.stack([np.full(len(v), code), ao, ao, np.ones(len(v))], 1))
    nz = D['nose']; c, w, h, dd = np.array(nz['at']), nz['w'], nz['h'], nz['d']
    def fnose(X):
        Y = X - c; q = Y / [w * .9, h * .9, dd]; wide = 1 + .25 * np.clip(Y[:, 1] / h, -1, 1); q[:, 0] /= wide; d = (np.linalg.norm(q, axis=1) - 1) * dd
        for s in (1, -1): z = Y - [s * w * .52, -h * .12, dd * .95]; z[:, 1] += .3 * np.abs(z[:, 0]); d = np.maximum(d, -(np.linalg.norm(z / [w * .26, h * .28, dd * .7], axis=1) - 1) * w * .26)
        groove = np.sqrt(Y[:, 0] ** 2 + (Y[:, 2] - dd * 1.05) ** 2) - w * .10; return -smin(-d, np.where(Y[:, 1] < h * .1, groove, 9), .003)
    hard(fnose, c, w * 1.3, w / 13, 'head', 0.)
    m = np.array(D['mouth']); jl = .15 if id == 'risa' else .05; tw = .03 if id == 'risa' else .032
    def ftong(X): Y = X - m; t = np.clip(Y[:, 2] / jl, -1, 1); return (np.linalg.norm(np.stack([Y[:, 0], (Y[:, 1] - .028 + .35 * Y[:, 0] ** 2 / tw * -1 + .006 * np.exp(-(Y[:, 0] / .006) ** 2)) * 3.0, (Y[:, 2] - t * jl)], 1), axis=1) - tw) / 3
    hard(ftong, m, jl + tw + .02, tw / 5, 'jaw', 1.)
    for bone, x, z in D['claws']:
        for s in (1, -1):
            for dx, dz in ((-.052, .0), (-.018, .035), (.018, .035), (.052, .0)):
                a = np.array([s * (x + dx * 1.17), .046, z + dz + .10]); p = dict(a=a, b=a + [0, -.022, .026], r0=.0125, r1=.004, s=(1, 1, 1)); hard(lambda X, p=p: cone(p, X), a + [0, -.01, .01], .04, .006, bone if s > 0 else bone.replace('FL', 'FR').replace('HL', 'HR'), .5)
    HV, HT, HN, HB, HC = map(np.concatenate, (HV, HT, HN, HB, HC))
    co = D['collar']; c0, cn = np.array(co['at']), np.array(co['n']) / np.linalg.norm(co['n']); ux = np.array([1., 0, 0]); uz = np.cross(ux, cn); NA, prof = 48, [(-1, .002), (-.9, .011), (0, .015), (.9, .011), (1, .002)]; CV, CN, near = [], [], []; neckp = [p for p in main if p['part'] != 'ear' and p['bone'] not in ('head', 'jaw')]
    fn_ = lambda X: field(neckp, X); rad = np.zeros((NA, len(prof)))
    for j, (e, o) in enumerate(prof):
        for i in range(NA):
            t = i / NA * 2 * np.pi; d = np.cos(t) * uz + np.sin(t) * ux; q = c0 + cn * e * co['h'] / 2; rs = np.linspace(.02, .4, 160); f = fn_(q + rs[:, None] * d); k = np.argmax(f > 0); rad[i, j] = rs[k]
    for _ in range(6): rad = .5 * rad + .25 * np.roll(rad, 1, 0) + .25 * np.roll(rad, -1, 0)
    for i in range(NA):
        t = i / NA * 2 * np.pi; d = np.cos(t) * uz + np.sin(t) * ux
        for j, (e, o) in enumerate(prof): CV.append(c0 + cn * e * co['h'] / 2 + d * (rad[i, j] + co['lift'] + o)); CN.append(d + cn * e * .6)
    CV, CN = np.array(CV), np.array(CN); CN /= np.linalg.norm(CN, axis=1, keepdims=True); m = len(prof); CT = np.array([t for i in range(NA) for j in range(m - 1) for t in ((i * m + j, ((i + 1) % NA) * m + j, i * m + j + 1), (i * m + j + 1, ((i + 1) % NA) * m + j, ((i + 1) % NA) * m + j + 1))])
    g_ = np.cross(CV[CT[:, 1]] - CV[CT[:, 0]], CV[CT[:, 2]] - CV[CT[:, 0]]); CT = CT if (np.einsum('ij,ij->i', g_, CN[CT[:, 0]]) > 0).mean() > .5 else CT[:, ::-1]
    body = np.where(np.isin(I[:, 0], [bi[k] for k in ('neck1', 'neck2', 'chest')]))[0]; mid = CV.reshape(NA, m, 3)[:, m // 2]; nr = [body[np.argsort(((V[body] - q) ** 2).sum(1))[:6]] for q in mid]; CB = np.zeros((NA, len(order)))
    for i in range(NA):
        for k in nr[i]: CB[i, I[k]] += WT[k]
    CB /= CB.sum(1, keepdims=True)
    for _ in range(4): CB = .5 * CB + .25 * np.roll(CB, 1, 0) + .25 * np.roll(CB, -1, 0)
    CB = np.repeat(CB, m, 0); CI = np.argsort(-CB, 1)[:, :4]; CW = np.take_along_axis(CB, CI, 1); CW /= CW.sum(1, keepdims=True)
    write(id, order, J, (V, T, N, I, WT, COL, FX), (HV, HT, HN, HB, HC), (CV, CT, CN, CI, CW, np.ones((len(CV), 4)), None)); r = lambda v: [round(float(x), 4) for x in v]
    print(id, 'fur mesh', len(V), 'verts', len(T), 'tris; hard', len(HV), 'top', V[:, 1].max().round(3), 'bottom', V[:, 1].min().round(3), 'x', np.abs(V[:, 0]).max().round(3), 'z', V[:, 2].min().round(3), V[:, 2].max().round(3))
    return dict(joints=[[k, bi.get(J[k][0], -1), r(J[k][1])] for k in order], eye=dict(at=r(ey['at']), r=ey['r'], dir=r(ey['dir'])), collar={**D['collar'], 'at': r(D['collar']['at'])}, withers=D['withers'], furMax=.16)

def write(id, order, J, fur, hard, collar):
    """Blender scene with an armature and two skinned meshes, exported as GLB, then meshopt."""
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    B = lambda v: (v[0], -v[2], v[1]); arm = bpy.data.armatures.new(id); ao = bpy.data.objects.new(id, arm); bpy.context.scene.collection.objects.link(ao); bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    for k in order: e = arm.edit_bones.new(k); e.head = B(J[k][1]); e.tail = Vector(e.head) + Vector((0, 0, .05)); e.parent = arm.edit_bones[J[k][0]] if J[k][0] else None
    bpy.ops.object.mode_set(mode='OBJECT')
    def mesh(nm, V, T, N, I, WT, COL, FX):
        me = bpy.data.meshes.new(nm); me.from_pydata([B(v) for v in V], [], T.tolist()); o = bpy.data.objects.new(nm, me); bpy.context.scene.collection.objects.link(o); o.parent = ao; o.modifiers.new('a', 'ARMATURE').object = ao; gs = [o.vertex_groups.new(name=k) for k in order]
        for i in range(len(V)):
            for j, w in zip(I[i], WT[i]):
                if w > .004: gs[j].add([i], float(w), 'REPLACE')
        for nm2, a in (('_COL', COL), ('_FX', FX)):
            if a is None: continue
            at = me.attributes.new(nm2, 'QUATERNION', 'POINT'); at.data.foreach_set('value', a.astype('f4').ravel())
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.normals_split_custom_set_from_vertices([Vector(B(n)).normalized() for n in N]); me.update()
    mesh('fur', *fur); V, T, N, b, C = hard; mesh('hard', V, T, N, b[:, None], np.ones((len(V), 1)), C, None); mesh('collar', *collar)
    raw = f'{TMP}/{id}.glb'; bpy.ops.wm.save_as_mainfile(filepath=f'{TMP}/{id}.blend'); bpy.ops.export_scene.gltf(filepath=raw, export_format='GLB', export_attributes=True, export_yup=True, export_animations=False, export_materials='NONE', export_skins=True, export_normals=True, export_texcoords=False)
    subprocess.run(['node', HERE + '/pack.mjs', raw, f'{OUT}/{id}.glb'], check=True)

if __name__ == '__main__':
    ids = sys.argv[1:] or list(DOGS); bpy.ops.wm.read_factory_settings(use_empty=True); fn = OUT + '/dogs.json'; J = json.load(open(fn)) if os.path.exists(fn) else {}
    for i in ids: J[i] = build(i)
    json.dump(J, open(fn, 'w'), separators=(',', ':'))
