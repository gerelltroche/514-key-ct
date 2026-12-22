"""Catalog furniture: check, shade, export, photograph.   Read README.md in this folder.
  python3 tools/v2/items/build_items.py [--group seating] [--only id,id] [--thumbs] [--check] [--force]
  python3 tools/v2/items/build_items.py --only id --look DIR [--views a,close,back,side,low] [--slots fabric=name] [--size 900x640] [--spp 40] [--fast]
--check: build and test only, write nothing. --thumbs: also make missing or stale thumbnails. --look: larger pictures for judging the model; with --fast, instant untextured sketches that need no render lock.
Without a group or ids it does everything. Unchanged items are skipped; catalog.json is always rewritten from what exists."""
import sys, os, json, math, time, hashlib, importlib, inspect, types, struct, subprocess, fcntl, traceback
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import itemkit as IK, snap
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
K = IK.K; OUT = os.path.join(K.ASSETS, 'items'); CATDIR = os.path.join(K.ROOT, 'app', 'v2', 'catalog'); BUILT = os.path.join(HERE, 'built'); PIPE = 5      # raise PIPE when this file changes what a GLB holds
CATS = [('sofas', 'Sofas'), ('chairs', 'Chairs and stools'), ('tables', 'Tables'), ('beds', 'Beds'), ('storage', 'Storage'), ('desks', 'Desks'), ('lighting', 'Lamps'), ('rugs', 'Rugs'), ('decor', 'Art and decor'), ('plants', 'Plants'), ('media', 'TV and media'), ('outdoor', 'Outdoor'), ('kids-pets', 'Kids and pets')]
STYLES = [('minimal', 'Minimalist', 'Few pieces, plain shapes, pale and quiet colours.'), ('maximal', 'Maximalist', 'Rich colour, pattern and velvet, and plenty of it.'), ('midcentury', 'Mid-century', 'Warm wood, tapered legs, clean lines from the 1950s and 60s.'), ('coastal', 'Coastal', 'Light woods, woven textures, white and sea colours.'), ('retrofuture', 'Retro-future', 'Curves, chrome and bold colour, as the 1960s and 70s saw the future.')]
import re
DOUBLE = re.compile(r'leaf|frond|hedge|curtain|lamp_shade|screen_mesh|glass|lawn_blade|fabric|bedding|rug|art_|label|cardboard|water|mirror')     # as in engine/materials.js
def double(m): return bool(K.MATS.get(m, {}).get('doubleSided') or DOUBLE.search(m))
def arg(n, d=None): a = sys.argv; return a[a.index('--' + n) + 1] if '--' + n in a else d

# ---------------------------------------------------------------- source hash: an item is rebuilt when its function, or anything it uses, changes
def _names(code):
    out = set(code.co_names)
    for c in code.co_consts:
        if isinstance(c, types.CodeType): out |= _names(c)
    return out
def _dig(f, seen, acc, mods):
    if id(f) in seen: return
    seen.add(id(f))
    try: acc.append(inspect.getsource(f))
    except (OSError, TypeError): acc.append(repr(f))
    if isinstance(f, types.FunctionType):
        for d in (f.__defaults__ or ()): acc.append(repr(d) if not callable(d) else '')
        for c in (f.__closure__ or ()):
            v = c.cell_contents
            if isinstance(v, types.FunctionType): _dig(v, seen, acc, mods)
            elif not isinstance(v, types.ModuleType): acc.append(repr(v))
        for n in sorted(_names(f.__code__)):
            for g in [f.__globals__] + mods:
                if n in g:
                    v = g[n]
                    if isinstance(v, types.FunctionType): _dig(v, seen, acc, mods)
                    elif isinstance(v, (int, float, str, tuple, list, dict)) and not n.startswith('__') and n not in ('MATS', 'ITEM_MATS', 'H', 'ITEMS'): acc.append(n + repr(v)[:4000])
                    break
def source_hash(fn, item):
    acc = [str(PIPE), json.dumps([item[k] for k in ('w', 'd', 'h', 'place')])]; _dig(fn, set(), acc, [IK.__dict__, K.__dict__]); return hashlib.sha1('\n'.join(acc).encode()).hexdigest()[:12]

# ---------------------------------------------------------------- geometry
def clear():
    for c in (bpy.data.objects, bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
        for x in list(c): c.remove(x)
def flat(r):
    if r is None: return []
    if isinstance(r, bpy.types.Object): return [r]
    return [o for q in r for o in flat(q)]
def model(fn, over=None):
    """Run an item function and return its triangles as arrays."""
    clear(); K._missing.clear(); obs = flat(fn())
    left = [o.name for o in bpy.data.objects if o.type == 'MESH' and o not in obs]
    G = dict(P=[], T=[], UV=[], key=[], ob=[], sharp=[]); keys = []; nv = 0
    for oi, o in enumerate(obs):
        me = o.data; M = o.matrix_world
        if o.location.length or tuple(o.rotation_euler) != (0, 0, 0) or tuple(o.scale) != (1, 1, 1): me.transform(o.matrix_basis)
        me.calc_loop_triangles(); n = len(me.vertices); co = np.zeros(n * 3); me.vertices.foreach_get('co', co); lt = me.loop_triangles; t = np.zeros(len(lt) * 3, int); lt.foreach_get('vertices', t); lo = np.zeros(len(lt) * 3, int); lt.foreach_get('loops', lo); mi = np.zeros(len(lt), int); lt.foreach_get('material_index', mi)
        uv = np.zeros(len(me.loops) * 2); (me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')).data.foreach_get('uv', uv); mats = [m.name for m in me.materials]; sl = o.get('slot', ''); main = mats[0] if sl else None; kk = []
        for m in mats: k = (sl if m == main or not sl else '', m, o.get('l', '') or sl); kk.append(k); keys.append(k) if k not in keys else 0
        G['P'].append(co.reshape(-1, 3)); G['T'].append(t.reshape(-1, 3) + nv); G['UV'].append(uv.reshape(-1, 2)[lo].reshape(-1, 3, 2)); G['key'].append(np.array([keys.index(k) for k in kk])[mi]); G['ob'].append(np.full(len(lt), oi)); G['sharp'].append(np.full(len(lt), float(o.get('sharp', 38.)))); nv += n
    G = {k: np.concatenate(v) for k, v in G.items()}
    # one node per (slot, material): labels of the same pair merge to the first one
    pair = {}; remap = []; names = []
    for s, m, l in keys:
        if (s, m) not in pair: pair[(s, m)] = len(names); names.append([s, m, l])
        elif l and not names[pair[(s, m)]][2]: names[pair[(s, m)]][2] = l
        remap.append(pair[(s, m)])
    G['key'] = np.array(remap)[G['key']]; G['names'] = names; G['left'] = left; G['missing'] = sorted(K._missing)
    P, T = G['P'], G['T']; e = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); ok = np.linalg.norm(e, axis=1) > 1e-10
    for k in ('T', 'UV', 'key', 'ob', 'sharp'): G[k] = G[k][ok]
    normals(G); return G
def cc(n, a, b): return connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n)), directed=False)[1]
def normals(G):
    """Corner normals: smooth below each object's `sharp` angle, weighted so flat faces stay flat right up to their bevels."""
    P, T, ob = G['P'], G['T'], G['ob']; nt = len(T); q = np.round(P / 2e-5).astype(np.int64); vob = np.zeros(len(P), int); vob[T.ravel()] = np.repeat(ob, 3); _, w = np.unique(np.column_stack([q, vob]), axis=0, return_inverse=True); W = w.ravel()[T]
    c = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); ar = np.linalg.norm(c, axis=1); fn = c / ar[:, None]; ar /= 2
    a = W.ravel(); b = np.roll(W, -1, 1).ravel(); f = np.repeat(np.arange(nt), 3); ca = np.arange(3 * nt); cb = (np.arange(3 * nt) // 3) * 3 + (np.arange(3 * nt) % 3 + 1) % 3; lo, hi = np.minimum(a, b), np.maximum(a, b); key = lo.astype(np.int64) * (W.max() + 1) + hi; o = np.argsort(key, kind='stable'); same = key[o][1:] == key[o][:-1]; i, j = o[:-1][same], o[1:][same]
    G['open'] = len(key) - 2 * same.sum(); dot = (fn[f[i]] * fn[f[j]]).sum(1); cop = (dot > math.cos(math.radians(.05))) & (G['sharp'][f[i]] < 65); grp = cc(nt, f[i][cop], f[j][cop]); ga = np.bincount(grp, ar)[grp]
    sm = dot > np.cos(np.radians(np.minimum(G['sharp'][f[i]], G['sharp'][f[j]]))); i, j = i[sm], j[sm]; at = lambda e, v: np.where(a[e] == v, ca[e], cb[e]); fan = cc(3 * nt, np.concatenate([at(i, lo[i]), at(i, hi[i])]), np.concatenate([at(j, lo[i]), at(j, hi[i])]))
    v = P[T]; ang = np.stack([np.arccos(np.clip(((v[:, (k + 1) % 3] - v[:, k]) * (v[:, (k + 2) % 3] - v[:, k])).sum(1) / (np.linalg.norm(v[:, (k + 1) % 3] - v[:, k], axis=1) * np.linalg.norm(v[:, (k + 2) % 3] - v[:, k], axis=1) + 1e-15), -1, 1)) for k in range(3)], 1).ravel()
    wt = (ang * ga[f])[:, None] * fn[f]; N = np.stack([np.bincount(fan, wt[:, k]) for k in range(3)], 1)[fan]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-15; G['N'] = N.reshape(-1, 3, 3); G['fn'], G['ar'], G['W'] = fn, ar, W
    G['isl'] = cc(W.max() + 1, a, b)[W[:, 0]]

# ---------------------------------------------------------------- ambient occlusion
def _dirs(n=48):
    u = (np.arange(n) + .5) / n; ph = np.arange(n) * 2.39996; r = np.sqrt(u); return np.stack([r * np.cos(ph), r * np.sin(ph), np.sqrt(1 - u)], 1)
class Occ:
    def __init__(s, G, place):
        s.tree = BVHTree.FromPolygons(G['P'].tolist(), G['T'].tolist(), all_triangles=True); s.dbl = np.array([double(m) for _, m, _ in G['names']])[G['key']].tolist(); s.fn = [Vector(n) for n in G['fn']]; s.place = place; ext = np.ptp(G['P'][np.unique(G['T'])], axis=0).max(); s.D = min(3., max(.6, ext * .6)); s.dirs = _dirs(); s.memo = {}
    def at(s, p, n):
        """(ambient light 0..1, buried?) at a surface point."""
        k = (round(p[0], 4), round(p[1], 4), round(p[2], 4), round(n[0], 2), round(n[1], 2), round(n[2], 2)); m = s.memo.get(k)
        if m: return m
        n = np.asarray(n, float); t = np.array([1., 0, 0]) if abs(n[0]) < .7 else np.array([0, 1., 0]); t = np.cross(n, t); t /= np.linalg.norm(t); b = np.cross(n, t); W = (s.dirs @ np.stack([t, b, n])).tolist(); o = Vector(p) + Vector(n) * .004; occ = 0; back = 0; D = s.D; ray = s.tree.ray_cast; pl = s.place
        for dx, dy, dz in W:
            loc, nn, ix, d = ray(o, (dx, dy, dz), D); w = 0
            if ix is not None:
                w = 1 - (d / D) ** .8; f = s.fn[ix]
                if f.x * dx + f.y * dy + f.z * dz > 0 and not s.dbl[ix]: back += 1; w = 1
            if pl == 'wall': g = -o.y / dy if dy > 1e-4 else 9
            elif pl == 'ceiling': g = -o.z / dz if dz > 1e-4 else 9
            else: g = o.z / -dz if dz < -1e-4 else 9
            if 0 <= g < D and (ix is None or g < d): w = max(w, .72 * (1 - (g / D) ** .8))
            occ += w
        q = 1 - occ / len(W); r = (max(.1, q + (1 - q) * q * .35), back > len(W) * .45); s.memo[k] = r; return r
def occlude(G, item):
    """Split triangles where the shade changes along an edge, then store smooth per-corner AO in G['ao']."""
    A = Occ(G, item['place']); P = [tuple(p) for p in G['P']]; T, UV, N, key, isl = (G[k].copy() for k in ('T', 'UV', 'N', 'key', 'isl')); t0 = len(T); dense = t0 > 15000; cap = max(1500, int(t0 * (.25 if dense else .6)))
    for it in range(5):
        mark = {}; lim = (.09, .08, .07, .07, .07)[it] + (.05 if dense else 0)
        L = [np.linalg.norm(np.array([P[i] for i in T[:, (k + 1) % 3]]) - np.array([P[i] for i in T[:, k]]), axis=1) for k in range(3)]
        for k in range(3):
            for f in np.nonzero(L[k] > (.22, .16, .12, .1, .1)[it])[0]:
                a, b = int(T[f, k]), int(T[f, (k + 1) % 3]); e = (min(a, b), max(a, b))
                if mark.get(e): continue
                na, nb = N[f, k], N[f, (k + 1) % 3]; m = [(x + y) / 2 for x, y in zip(P[a], P[b])]; nm = na + nb; nm = nm / (np.linalg.norm(nm) + 1e-9); (x, bx), (y, by), (z, bz) = A.at(P[a], na), A.at(P[b], nb), A.at(m, nm)
                if bx and by and bz: continue
                if abs(z - (x + y) / 2) > lim or (abs(x - y) > .22 and L[k][f] > .3) or (L[k][f] > 1.2 and it < 2 and it == 0): mark[e] = 1
        if not mark or len(T) - t0 > cap: break
        for e in mark: a, b = e; mark[e] = len(P); P.append(tuple((x + y) / 2 for x, y in zip(P[a], P[b])))
        nT, nU, nN, nk, ni = [], [], [], [], []
        def mid(A_, i, j): return (A_[i] + A_[j]) / 2
        for f in range(len(T)):
            t = [int(x) for x in T[f]]; m = [mark.get((min(t[k], t[(k + 1) % 3]), max(t[k], t[(k + 1) % 3]))) for k in range(3)]; c = [(t[k], UV[f, k], N[f, k]) for k in range(3)]; h = [None if m[k] is None else (m[k], mid(UV[f], k, (k + 1) % 3), mid(N[f], k, (k + 1) % 3)) for k in range(3)]; n = sum(x is not None for x in m)
            if n == 0: new = [c]
            elif n == 3: new = [(c[0], h[0], h[2]), (h[0], c[1], h[1]), (h[2], h[1], c[2]), (h[0], h[1], h[2])]
            elif n == 1: k = next(i for i in range(3) if h[i]); new = [(c[k], h[k], c[(k + 2) % 3]), (h[k], c[(k + 1) % 3], c[(k + 2) % 3])]
            else: k = next(i for i in range(3) if not h[i]); a, b, d = c[k], c[(k + 1) % 3], c[(k + 2) % 3]; p, q = h[(k + 1) % 3], h[(k + 2) % 3]; new = [(p, d, q), (a, b, p), (a, p, q)]
            for tri in new: nT.append([x[0] for x in tri]); nU.append([x[1] for x in tri]); nN.append([x[2] for x in tri]); nk.append(key[f]); ni.append(isl[f])
        T, UV, N, key, isl = np.array(nT), np.array(nU), np.array(nN), np.array(nk), np.array(ni); N = N / (np.linalg.norm(N, axis=2, keepdims=True) + 1e-12)
    P = np.array(P); q = np.column_stack([np.round(P[T.ravel()], 5), np.round(N.reshape(-1, 3), 2)]); _, ix, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); pp = P[T.ravel()][ix]; nn = N.reshape(-1, 3)[ix]; val = np.zeros(len(ix)); bad = np.zeros(len(ix), bool)
    for i in range(len(ix)): val[i], bad[i] = A.at(pp[i], nn[i])
    I3 = inv.reshape(-1, 3); a = np.concatenate([I3[:, 0], I3[:, 1], I3[:, 2]]); b = np.concatenate([I3[:, 1], I3[:, 2], I3[:, 0]]); a, b = np.concatenate([a, b]), np.concatenate([b, a]); val[bad] = np.nan
    for _ in range(4):                                      # points buried in other parts take their neighbours' shade
        g = ~np.isnan(val[b]); s = np.bincount(a[g], val[b[g]], len(val)); c = np.bincount(a[g], minlength=len(val)); f = np.isnan(val) & (c > 0); val[f] = s[f] / c[f] * .85
    G['buried'] = float(bad.mean()); val[np.isnan(val)] = .4; c = np.bincount(a, minlength=len(val)); val = .6 * val + .4 * np.bincount(a, val[b], len(val)) / np.maximum(c, 1)
    out = dict(G, P=P, T=T, UV=UV, N=N, key=key, isl=isl, ao=val[inv].reshape(-1, 3)); return out

# ---------------------------------------------------------------- checks
def check(G, it):
    """Returns (errors, warnings)."""
    E, Wn = [], []; P, T = G['P'], G['T']; V = P[np.unique(T)]; lo, hi = V.min(0), V.max(0); sz = (hi - lo) * 12; pl = it['place']
    for k, n in enumerate('wdh'):
        if abs(sz[k] - it[n]) > .5: E.append(f'{n} is {sz[k]:.1f} in, the JSON says {it[n]}')
    mid = (lo + hi) / 2 * 12
    if abs(mid[0]) > .5: E.append(f'not centred in x ({mid[0]:+.1f} in)')
    if pl in ('floor', 'rug', 'top'):
        if abs(mid[1]) > .5: E.append(f'not centred in y ({mid[1]:+.1f} in)')
        if abs(lo[2]) > .02: E.append(f'lowest point is at {lo[2] * 12:+.2f} in, should be 0')
    elif pl == 'wall':
        if abs(hi[1]) > .03: E.append(f'back face is at y {hi[1] * 12:+.2f} in, should be 0')
        if abs(mid[2]) > .5: E.append(f'wall item not centred in height ({mid[2]:+.1f} in)')
    elif pl == 'ceiling':
        if abs(hi[2]) > .03: E.append(f'top is at {hi[2] * 12:+.2f} in, should be 0')
    nt = len(T)
    if nt > 40000: E.append(f'{nt} triangles, limit 40000')
    elif nt > 26000 and it['cat'] != 'sofas': Wn.append(f'{nt} triangles, aim under 25000')
    if G['missing']: E.append('unknown materials: ' + ', '.join(G['missing']))
    if G['left']: Wn.append(f"{len(G['left'])} objects built but not returned: " + ', '.join(G['left'][:4]))
    if len(G['names']) > 6: Wn.append(f"{len(G['names'])} materials (draw calls), aim for 5 or fewer")
    have = {s for s, _, _ in G['names'] if s}
    for s in it.get('slots', []):
        if s['slot'] not in have: E.append(f"slot {s['slot']} has no geometry")
        else:
            m = next(m for q, m, _ in G['names'] if q == s['slot'])
            if m != s['opts'][0][0]: E.append(f"slot {s['slot']} is modelled in {m} but its first option is {s['opts'][0][0]}")
        for m, _ in s['opts']:
            if m not in K.MATS: E.append(f'slot option {m} is not a material')
    for s in have - {s['slot'] for s in it.get('slots', [])}: E.append(f'geometry has slot {s} but the JSON does not')
    tree = BVHTree.FromPolygons(P.tolist(), T.tolist(), all_triangles=True); fn = G['fn']; isl = G['isl']; dbl = np.array([double(m) for _, m, _ in G['names']])[G['key']]
    # inside-out or missing faces, seen from outside
    rng = np.random.default_rng(1); c = (lo + hi) / 2; R = np.linalg.norm(hi - lo); n = 3000; bad = hit = 0; bi = {}
    for _ in range(n):
        d = rng.normal(size=3); d /= np.linalg.norm(d)
        if pl != 'ceiling' and d[2] < -.05: d[2] = -d[2]
        if pl == 'wall' and d[1] > 0: d[1] = -d[1]
        q = lo + rng.random(3) * (hi - lo); r = tree.ray_cast(Vector(q + d * R * 1.5), Vector(-d))
        if r[2] is not None:
            hit += 1
            if fn[r[2]] @ -d > 0 and not dbl[r[2]]: bad += 1; m = G['names'][G['key'][r[2]]][1]; bi[m] = bi.get(m, 0) + 1
    if hit and bad / hit > .004: E.append(f'{bad / hit * 100:.1f}% of what you see is inside-out or open ({", ".join(sorted(bi, key=bi.get, reverse=True)[:3])})')
    # surfaces that would flicker: two parts in the same plane facing the same way
    area = 0; where = None; same = True; kk = G['key']
    for f in np.nonzero(G['ar'] > .0015)[0]:
        v = P[T[f]]; fnv = Vector(fn[f])
        for w in ((.34, .33, .33), (.8, .1, .1), (.1, .8, .1), (.1, .1, .8)):
            p = Vector(w[0] * v[0] + w[1] * v[1] + w[2] * v[2])
            hits_ = [i for _, _, i, _ in tree.find_nearest_range(p, .0012) if isl[i] != isl[f] and fnv.dot(Vector(fn[i])) > .999]
            if hits_ and tree.ray_cast(p + fnv * .003, fnv, .03)[2] is None: area += G['ar'][f] / 4 * (1 if any(kk[i] != kk[f] for i in hits_) else .25); where = p
    if area > .02: (E if area > .08 else Wn).append(f'{area:.2f} sq ft of faces share a plane and will flicker, near ({where.x:.2f}, {where.y:.2f}, {where.z:.2f})')
    # parts hanging in the air
    ni = isl.max() + 1; I, J = [], []; vi = {}
    for f, t in enumerate(T):
        for v in t: vi[int(v)] = isl[f]
    for v, i in vi.items():
        for _, _, k, _ in tree.find_nearest_range(Vector(P[v]), .02):
            if isl[k] != i: I.append(i); J.append(isl[k])
    root = np.zeros(ni, bool); mn = np.full((ni, 3), 9e9); mx = -mn; Vf = P[T]
    for k in range(3): np.minimum.at(mn[:, k], isl, Vf[:, :, k].min(1)); np.maximum.at(mx[:, k], isl, Vf[:, :, k].max(1))
    root = mx[:, 1] > -.04 if pl == 'wall' else mx[:, 2] > -.04 if pl == 'ceiling' else mn[:, 2] < .03
    def groups(): return cc(ni, np.array(I + [0]), np.array(J + [0]))
    g = groups(); ok = np.isin(g, g[root]); trees = {}
    def tr(i):
        if i not in trees: trees[i] = BVHTree.FromPolygons(P.tolist(), T[isl == i].tolist(), all_triangles=True)
        return trees[i]
    if not ok.all():
        for i in np.nonzero(~ok)[0]:
            for j in range(ni):
                if i != j and (mn[i] - .02 < mx[j]).all() and (mn[j] - .02 < mx[i]).all():
                    q = Vector(Vf[isl == i][0, 0]); r = tr(j).ray_cast(q, Vector((.3, .2, .93)))
                    if tr(i).overlap(tr(j)) or (r[2] is not None and r[1].dot(Vector((.3, .2, .93))) > 0): I.append(i); J.append(j)
        g = groups(); ok = np.isin(g, g[root])
        for i in np.nonzero(~ok)[0][:3]: c = (mn[i] + mx[i]) / 2; E.append(f'a part floats at ({c[0]:.2f}, {c[1]:.2f}, {c[2]:.2f}), size {" x ".join(f"{q * 12:.1f}" for q in mx[i] - mn[i])} in')
    # declared surfaces
    for kind, tol in (('tops', .03), ('seats', .13)):
        for s in it.get(kind, []):
            z = []; miss = 0; a = math.radians(0)
            for u in np.linspace(-.42, .42, 5):
                for v in np.linspace(-.42, .42, 5):
                    r = tree.ray_cast(Vector((s['x'] + u * s['w'], s['y'] + v * s['d'], s['h'] + .3)), Vector((0, 0, -1)), 1.0)
                    if r[2] is None: miss += 1
                    else: z.append(r[0].z)
            if not z or miss > 7: E.append(f'{kind[:-1]} at ({s["x"]}, {s["y"]}) h {s["h"]} is mostly over nothing'); continue
            m = float(np.median(z))
            if abs(m - s['h']) > tol: E.append(f'{kind[:-1]} at ({s["x"]}, {s["y"]}) says h {s["h"]}, the surface is at {m:.2f}')
            elif miss: Wn.append(f'{kind[:-1]} at ({s["x"]}, {s["y"]}) sticks out past the surface')
    return E, Wn
FIELDS = ('id', 'n', 'cat', 'styles', 'blurb', 'w', 'd', 'h', 'place', 'price')
def check_json(it):
    E = [f'missing "{k}"' for k in FIELDS if k not in it]
    if E: return E
    if it['cat'] not in dict(CATS): E.append('unknown category ' + it['cat'])
    E += ['unknown style ' + s for s in it['styles'] if s not in [q[0] for q in STYLES]]
    if it['place'] not in ('floor', 'rug', 'wall', 'top', 'ceiling'): E.append('unknown place ' + it['place'])
    if not re.fullmatch(r'[a-z0-9-]+', it['id']): E.append('id must be a-z, 0-9 and dashes')
    for r in it.get('refs', []): E += [f'ref is missing {k}' for k in ('n', 'store', 'url', 'seen') if not r.get(k)]
    return E

# ---------------------------------------------------------------- GLB
def write_glb(G, path):
    """Plain GLB in three.js axes (x, z, -y), one node per (slot, material), AO in COLOR_0."""
    J = dict(asset=dict(version='2.0', generator='514-key-ct items'), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[], buffers=[]); B = bytearray(); mats = {}
    slotted = {s for s, _, _ in G['names'] if s}
    def acc(a, ctype, typ, target, norm=False, mm=False):
        while len(B) % 4: B.append(0)
        J['bufferViews'].append(dict(buffer=0, byteOffset=len(B), byteLength=a.nbytes, target=target)); B.extend(a.tobytes()); d = dict(bufferView=len(J['bufferViews']) - 1, componentType=ctype, count=len(a) if typ != 'SCALAR' else a.size, type=typ)
        if norm: d['normalized'] = True
        if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
        J['accessors'].append(d); return len(J['accessors']) - 1
    for k, (s, m, l) in enumerate(G['names']):
        f = G['key'] == k
        if not f.any(): continue
        p = G['P'][G['T'][f].ravel()]; n = G['N'][f].reshape(-1, 3); uv = G['UV'][f].reshape(-1, 2) if s or K.MATS.get(m, {}).get('tex') else np.zeros((f.sum() * 3, 2)); uv = np.round(np.column_stack([uv[:, 0], 1 - uv[:, 1]]) * 256) / 256 if uv.any() else uv; ao = np.round(np.clip(G['ao'][f].ravel(), 0, 1) * 63) * 255 / 63
        R = np.column_stack([np.round(p, 5), np.round(n, 3), uv, ao]); _, ix, inv = np.unique(R, axis=0, return_index=True, return_inverse=True); p, n, uv, ao = p[ix], n[ix], uv[ix], np.round(ao[ix]).astype(np.uint8); x = lambda a: np.column_stack([a[:, 0], a[:, 2], -a[:, 1]]).astype(np.float32)
        if m not in mats: mats[m] = len(J['materials']); J['materials'].append(dict(name=m, doubleSided=double(m)))
        at = dict(POSITION=acc(x(p), 5126, 'VEC3', 34962, mm=True), NORMAL=acc(x(n), 5126, 'VEC3', 34962), TEXCOORD_0=acc(uv.astype(np.float32), 5126, 'VEC2', 34962), COLOR_0=acc(np.column_stack([ao, ao, ao, np.full(len(ao), 255, np.uint8)]), 5121, 'VEC4', 34962, norm=True))
        J['meshes'].append(dict(primitives=[dict(attributes=at, indices=acc(inv.astype(np.uint32).ravel(), 5125, 'SCALAR', 34963), material=mats[m])])); J['scenes'][0]['nodes'].append(len(J['nodes'])); J['nodes'].append(dict(name=(s or m), mesh=len(J['meshes']) - 1, extras=dict(slot=s, l=l)))
    J['buffers'].append(dict(byteLength=len(B))); js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    while len(B) % 4: B.append(0)
    with open(path, 'wb') as fh: fh.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(B)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(B), b'BIN\0') + bytes(B))

# ---------------------------------------------------------------- pictures
class RenderLock:
    """The machine-wide render lock, held for a few quick pictures in a row (at most about a minute) so a batch does not queue again for each one."""
    f = None; t0 = 0
    def take(s):
        if s.f and time.time() - s.t0 > 60: s.drop(); time.sleep(.3)
        if not s.f: s.f = open('/tmp/v2-render.lock', 'w'); fcntl.flock(s.f, fcntl.LOCK_EX); s.t0 = time.time()
    def drop(s):
        if s.f: s.f.close(); s.f = None
LOCK = RenderLock()
def as_mesh(G, over=None):
    """The model exactly as shipped (same triangles and normals) as Blender objects."""
    clear(); out = []
    for k, (s, m, l) in enumerate(G['names']):
        f = G['key'] == k
        if not f.any(): continue
        u, t = np.unique(G['T'][f], return_inverse=True); me = bpy.data.meshes.new(s or m); me.from_pydata(G['P'][u].tolist(), [], t.reshape(-1, 3).tolist()); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', G['UV'][f].ravel()); me.shade_smooth(); me.normals_split_custom_set(G['N'][f].reshape(-1, 3).tolist()); me.materials.append(IK.M((over or {}).get(s, m) if s else m)); out.append(K.link(bpy.data.objects.new(s or m, me)))
    return out
def studio(size, spp, look=False):
    s = bpy.context.scene; w = bpy.data.worlds.get('Studio') or bpy.data.worlds.new('Studio'); s.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (1, .985, .96, 1); bg.inputs[1].default_value = .42
    s.render.engine = 'CYCLES'; cy = s.cycles; cy.samples = spp; cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.use_adaptive_sampling = True; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = .2
    s.render.resolution_x, s.render.resolution_y = size; s.render.film_transparent = not look; s.render.image_settings.color_mode = 'RGB' if look else 'RGBA'; s.render.image_settings.file_format = 'PNG'
def light(name, loc, at, size, watts, col=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'AREA'); d.shape = 'DISK'; d.size = size; d.energy = watts; d.color = col; o = bpy.data.objects.new(name, d); o.location = loc; o.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.collection.objects.link(o)
def shoot(G, it, path, size=(320, 320), spp=24, view='a', look=False, over=None):
    """view: a = three-quarter (the thumbnail), front, side, back, close (standing two feet away), low (seen from the floor)."""
    obs = as_mesh(G, over); P = G['P'][np.unique(G['T'])]; lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2; R = np.linalg.norm(hi - lo) / 2; pl = it['place']; studio(size, spp, look); s = bpy.context.scene
    az, el, fov = dict(a=(-32, 17, 24), front=(0, 8, 24), side=(-90, 10, 24), back=(150, 18, 24), close=(-28, 24, 45), low=(-35, 3, 30))[view]
    if pl == 'rug': el = 38
    if pl == 'ceiling': el = -8 if view == 'a' else el
    if pl == 'wall' and view == 'a': az, el = -26, 6
    a, e = math.radians(az), math.radians(el); d = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)]); z = Vector(d).to_track_quat('Z', 'Y').to_matrix(); right, up = np.array(z.col[0]), np.array(z.col[1])
    cam = bpy.data.cameras.new('C'); cam.sensor_width = 36; cam.angle = math.radians(fov); cam.clip_start = .05; co = bpy.data.objects.new('C', cam); s.collection.objects.link(co); s.camera = co; asp = size[0] / size[1]; tx = math.tan(math.radians(fov) / 2); tx, ty = (tx, tx / asp) if asp >= 1 else (tx * asp, tx)
    if view == 'close': at = c.copy(); at[2] = lo[2] + (hi[2] - lo[2]) * .62; dist = max(1.6, R * .95); eye = at + d * dist
    else:
        x, y, w = (P - c) @ right, (P - c) @ up, (P - c) @ d; m = .92
        def need(cx, cy): return max((np.abs(x - cx) / (tx * m) + w).max(), (np.abs(y - cy) / (ty * m) + w).max())
        cx, cy = (x.min() + x.max()) / 2, (y.min() + y.max()) / 2
        for _ in range(12):                                 # centre the outline in the frame, perspective included
            dist = need(cx, cy); u, v = (x - cx) / (dist - w), (y - cy) / (dist - w); cx += (u.max() + u.min()) / 2 * dist; cy += (v.max() + v.min()) / 2 * dist
        dist = need(cx, cy); at = c + right * cx + up * cy; eye = at + d * dist
    co.location = eye; co.rotation_euler = z.to_euler()
    if pl in ('floor', 'rug', 'top') or look:
        f = 60 if look else R * 6; q = lo[2] - .001; g = K.mesh('ground', [(-f, -f, q), (f, -f, q), (f, f, q), (-f, f, q)], [(0, 1, 2, 3)], '_ground' if '_ground' in K.MATS else 'ceiling')
        if not look: g.is_shadow_catcher = True
    if pl == 'wall' and not look:
        g = K.mesh('ground', [(-R * 6, .001, -R * 6), (R * 6, .001, -R * 6), (R * 6, .001, R * 6), (-R * 6, .001, R * 6)], [(0, 1, 2, 3)], '_ground'); g.is_shadow_catcher = True
    k = R * R; light('key', c + np.array([-1.6, -1.5, 1.9]) * R * 1.5, c, R * 1.6, 150 * k, (1, .96, .9)); light('fill', c + np.array([2.2, -1.2, .8]) * R * 1.5, c, R * 2, 28 * k, (.93, .96, 1)); light('rim', c + np.array([.8, 2, 1.8]) * R * 1.5, c, R, 40 * k)
    png = path + '.png'; s.render.filepath = png
    LOCK.take(); bpy.ops.render.render(write_still=True)
    return png
def sketch(G, it, path, size=(480, 400), view='a', over=None):
    """Quick flat-lit picture without Blender's renderer or the render lock, about a second: for judging shape, seams and proportions. No textures, no cast shadows."""
    from PIL import Image
    az, el, zoom = dict(a=(-32, 17, 1), front=(0, 6, 1), side=(-90, 8, 1), back=(150, 18, 1), close=(-28, 24, 2.2), low=(-35, 3, 1), top=(-20, 60, 1))[view]; a, e = math.radians(az), math.radians(el); d = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)]); right = np.array([math.cos(a), math.sin(a), 0]); up = np.cross(d, right)
    P, T, N = G['P'], G['T'], G['N']; q = np.stack([P @ right, P @ up, P @ d], 1); u = q[np.unique(T)]; c = (u.min(0) + u.max(0)) / 2; W, H = size[0] * 2, size[1] * 2; k = min(W / np.ptp(u[:, 0]), H / np.ptp(u[:, 1])) * .92 * zoom; c[1] += .1 * np.ptp(u[:, 1]) * (zoom > 1); x = (q[:, 0] - c[0]) * k + W / 2; y = H / 2 - (q[:, 1] - c[1]) * k; z = q[:, 2]
    zb = np.full((H, W), -9e9); img = np.full((H, W, 3), .82); L1 = np.array([-.55, -.6, .58]); L2 = np.array([.8, -.5, .3]); L1 /= np.linalg.norm(L1); L2 /= np.linalg.norm(L2); cols = [np.array(K.srgb(K.MATS.get((over or {}).get(s_, m), {}).get('color', '#ff00ff'))) * dict(st_velvet=.84, st_hide=.8, oak=.42, walnut=.12, darkwood=.05).get(K.MATS.get(m, {}).get('tex'), .8) for s_, m, _ in G['names']]
    for f in range(len(T)):
        i = T[f]; X, Y, Z = x[i], y[i], z[i]; ar = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0])
        if ar >= -1e-9 and not double(G['names'][G['key'][f]][1]): continue
        if abs(ar) < 1e-9: continue
        x0, x1, y0, y1 = max(0, int(X.min())), min(W - 1, int(X.max()) + 1), max(0, int(Y.min())), min(H - 1, int(Y.max()) + 1)
        if x0 > x1 or y0 > y1: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); b1 = ((gx - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (gy - Y[0])) / ar; b2 = ((X[1] - X[0]) * (gy - Y[0]) - (gx - X[0]) * (Y[1] - Y[0])) / ar; b0 = 1 - b1 - b2; ins = (b0 >= -.001) & (b1 >= -.001) & (b2 >= -.001); zz = b0 * Z[0] + b1 * Z[1] + b2 * Z[2]; sub = zb[y0:y1 + 1, x0:x1 + 1]; ins &= zz > sub
        if not ins.any(): continue
        n = b0[ins][:, None] * N[f, 0] + b1[ins][:, None] * N[f, 1] + b2[ins][:, None] * N[f, 2]; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; n = np.where((n @ d)[:, None] < 0, -n, n); l = .2 + .16 * n[:, 2] + .85 * np.clip(n @ L1, 0, 1) + .2 * np.clip(n @ L2, 0, 1); sp = .12 * np.clip(n @ ((L1 + d) / np.linalg.norm(L1 + d)), 0, 1) ** 24; sub[ins] = zz[ins]; img[y0:y1 + 1, x0:x1 + 1][ins] = cols[G['key'][f]] * l[:, None] + sp[:, None]
    dz = np.zeros((H, W)); r_ = 6
    for sx, sy in ((r_, 0), (0, r_), (4, 4), (4, -4)): h = np.roll(np.roll(zb, sy, 0), sx, 1) + np.roll(np.roll(zb, -sy, 0), -sx, 1) - 2 * zb; dz += np.where((h > .012) & (h < 1), 2, 0)
    img *= (1 - .07 * dz * (zb > -9e8))[..., None]; im = np.clip(img, 0, 1); im = np.where(im <= .0031308, im * 12.92, 1.055 * im ** (1 / 2.4) - .055); Image.fromarray((im * 255).astype(np.uint8)).resize(size, Image.LANCZOS).save(path + '.png'); return path + '.png'
K.MATS['_ground'] = dict(color='#dcdad5', rough=.9)
def thumb(it, path):
    """Square 400 px webp, drawn from the finished GLB by snap.py (no render lock)."""
    snap.draw(it, 400, mats=K.MATS).save(path, 'WEBP', quality=84, method=6)

# ---------------------------------------------------------------- catalog
def mats_hash(it, G=None):
    names = sorted({m for s in it.get('slots', []) for m, _ in s['opts'][:1]} | set(it.get('_m', [])))
    tex = [os.path.getsize(p) if os.path.exists(p) else 0 for p in (os.path.join(K.ASSETS, K.MATS.get(m, {}).get('texBase', 'tex/'), str(K.MATS.get(m, {}).get('tex')) + '_a.webp') for m in names)]; return hashlib.sha1(json.dumps([snap.VERSION, tex, [K.MATS.get(m) for m in names]]).encode()).hexdigest()[:8]
def write(path, text):
    old = open(path).read() if os.path.exists(path) else None
    if old != text:
        tmp = path + f'.{os.getpid()}'; open(tmp, 'w').write(text); os.replace(tmp, path)
def merge():
    """catalog.json and materials.json from every group that exists. Items without a GLB yet are left out."""
    os.makedirs(CATDIR, exist_ok=True); items, mats, seen, src = [], {}, {}, {}
    with open('/tmp/v2-items.lock', 'w') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        for g in groups():
            p = os.path.join(HERE, g + '_materials.json')
            if os.path.exists(p):
                try: mm = json.load(open(p))
                except ValueError as e: print(f'!! {g}_materials.json is not valid JSON ({e}): skipped'); mm = {}
                base = json.load(open(K._MJ))
                for k, v in mm.items():
                    if k in base: print(f'!! {g}: material {k} already exists in the house materials: skipped'); continue
                    if k in mats and mats[k] != v: print(f'!! {g}: material {k} differs from the one in {src[k]}: first one kept'); continue
                    if v.get('tex') and not os.path.exists(os.path.join(OUT if v.get('texBase') else K.ASSETS, 'tex', v['tex'] + '_a.webp')): print(f'!! {g}: material {k} has no texture file {v["tex"]}')
                    mats[k] = v; src[k] = g
            try: js = json.load(open(os.path.join(HERE, g + '.json')))
            except ValueError as e: print(f'!! {g}.json is not valid JSON ({e}): group left out'); continue
            for it in js:
                i = it.get('id'); r = os.path.join(BUILT, f'{i}.json')
                if i in seen: print(f'!! duplicate id {i} in {g} and {seen[i]}'); continue
                seen[i] = g
                if check_json(it) or not os.path.exists(r) or not os.path.exists(os.path.join(OUT, f'{i}.glb')): continue
                b = json.load(open(r)); items.append(dict(it, glb=f'{i}.glb', **({'thumb': f'{i}.webp'} if os.path.exists(os.path.join(OUT, f'{i}.webp')) else {}), tris=b['tris'], kb=b['kb'], hash=b['hash']))
        order = [c for c, _ in CATS]; items.sort(key=lambda x: order.index(x['cat']))
        used = [c for c in CATS if any(i['cat'] == c[0] for i in items)]
        head = json.dumps(dict(v=1, cats=[dict(id=a, n=b) for a, b in used], styles=[dict(id=a, n=b, blurb=c) for a, b, c in STYLES]), ensure_ascii=False)[:-1]
        write(os.path.join(CATDIR, 'catalog.json'), head + ', "items": [\n' + ',\n'.join(json.dumps(i, ensure_ascii=False, separators=(',', ':')) for i in items) + '\n]}\n')
        write(os.path.join(OUT, 'materials.json'), '{\n' + ',\n'.join(json.dumps(k) + ': ' + json.dumps(v) for k, v in mats.items()) + '\n}\n')
    print(f'catalog: {len(items)} items, {len(mats)} item materials')
    if os.path.exists(os.path.join(HERE, 'swatches.py')): subprocess.run([sys.executable, os.path.join(HERE, 'swatches.py')])     # colour tiles for the shop
def groups(): return sorted(f[:-5] for f in os.listdir(HERE) if f.endswith('.json') and not f.endswith('_materials.json') and f != 'package.json')
def main():
    os.makedirs(os.path.join(OUT, 'tex'), exist_ok=True); os.makedirs(BUILT, exist_ok=True); tmp = os.path.join(K.V2, 'out', 'items'); os.makedirs(tmp, exist_ok=True)
    only = set(arg('only').split(',')) if arg('only') else None; chk, force, th, look = '--check' in sys.argv, '--force' in sys.argv, '--thumbs' in sys.argv, arg('look'); later, fails, n = [], [], 0
    for g in ([arg('group')] if arg('group') else groups()):
        try: js = json.load(open(os.path.join(HERE, g + '.json'))); mod = importlib.import_module(g)
        except Exception: traceback.print_exc(); fails.append(g); continue
        for i in set(mod.ITEMS) - {q.get('id') for q in js}: print(f'!! {g}: {i} has a model but no JSON entry')
        for it in js:
            i = it.get('id')
            if only and i not in only: continue
            if i not in mod.ITEMS: print(f'.. {i}: no model yet'); continue
            n += 1; E = check_json(it)
            if E: print(f'XX {i}: ' + '; '.join(E)); fails.append(i); continue
            fn = mod.ITEMS[i]; h = source_hash(fn, it); rp = os.path.join(BUILT, f'{i}.json'); r = json.load(open(rp)) if os.path.exists(rp) else {}; it_t = dict(it, _m=r.get('mats', [])); th_ok = os.path.exists(os.path.join(OUT, f'{i}.webp')) and r.get('thumb') == r.get('hash', '') + mats_hash(it_t); geo_ok = r.get('src') == h and os.path.exists(os.path.join(OUT, f'{i}.glb')) and not force
            if geo_ok and (th_ok or not th) and not chk and not look:
                sig = json.dumps([it.get(k) for k in ('tops', 'seats', 'slots')])
                if r.get('sig') == sig: continue
            t = time.time()
            try:
                G = model(fn); E, W = check(G, it); print(f"{'XX' if E else 'ok'} {i}: {len(G['T'])} triangles, {len(G['names'])} materials" + ''.join('\n     error: ' + e for e in E) + ''.join('\n     note: ' + w for w in W), flush=True)
                if look:
                    os.makedirs(look, exist_ok=True); over = dict(q.split('=') for q in arg('slots', '').split(',') if q); w_, h_ = (int(q) for q in arg('size', '840x600').split('x'))
                    for v in arg('views', 'a,close').split(','): p = os.path.join(look, f'{i}_{v}'); sketch(G, it, p, (w_, h_), v, over) if '--fast' in sys.argv else shoot(G, it, p, (w_, h_), int(arg('spp', '40')), v, True, over); print('   ', p + '.png')
                    if E: fails.append(i)
                    continue
                if E: fails.append(i)
                if chk or E: continue
                if not geo_ok or 'sig' not in r:
                    G = occlude(G, it); raw = os.path.join(tmp, i + '.glb'); write_glb(G, raw); dst = os.path.join(OUT, i + '.glb'); subprocess.run(['node', os.path.join(HERE, 'pack_items.mjs'), raw, dst], check=True, stdout=subprocess.DEVNULL); data = open(dst, 'rb').read(); os.remove(raw)
                    r = dict(src=h, hash=hashlib.sha1(data).hexdigest()[:10], tris=len(G['T']), kb=round(len(data) / 1024), mats=sorted({m for _, m, _ in G['names']}), thumb=r.get('thumb')); print(f"     {r['tris']} triangles with shading, {r['kb']} kB, darkest {G['ao'].min():.2f}, mean {G['ao'].mean():.2f}, {time.time() - t:.0f} s", flush=True)
                    if r['kb'] > 220: print('     note: over 220 kB')
                r['sig'] = json.dumps([it.get(k) for k in ('tops', 'seats', 'slots')]); key = r['hash'] + mats_hash(dict(it, _m=r['mats']))
                if th and r.get('thumb') != key: later.append((fn, it, rp, r, key))
                write(rp, json.dumps(r) + '\n')
            except Exception: traceback.print_exc(); fails.append(i)
    for fn, it, rp, r, key in later:
        try: thumb(it, os.path.join(OUT, it['id'] + '.webp')); r['thumb'] = key; write(rp, json.dumps(r) + '\n'); print('   thumbnail', it['id'], flush=True)
        except Exception: traceback.print_exc(); fails.append(it['id'])
    LOCK.drop() if look else None
    if not chk and not look: merge()
    print(f'{n} looked at' + (f', {len(fails)} with problems: ' + ', '.join(fails) if fails else ', no problems')); sys.stdout.flush(); os._exit(1 if fails else 0)
if __name__ == '__main__': main()
