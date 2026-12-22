"""Site: lawn, drive, walk, Key Ct bulb, fence, planting, neighbours, outside equipment. Contract: tools/v2/CONTRACT.md.
Everything on the ground follows one height function, zg(X, Y), driven by the distance to the edge of the pavement."""
import bpy, bmesh, math, random, json, os
import numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt, tessellate_polygon
K = None
SCN = 'Neighbouring house (scenery)'
pi, sin, cos = math.pi, math.sin, math.cos

# ---------------------------------------------------------------- street outline (offset d ft outward from the gutter line)
CX, CY, R0, HW, FR = 30, -74, 40, 12, 25            # bulb centre, pavement radius, half street width, fillet radius
XS, YN, YS = 214, 420, -560                        # west edge of the cross street, and how far it runs
def _arc(c, r, a0, a1, step=2.4):
    n = max(3, int(abs(a1 - a0) * r / step)); return [(c[0] + r * cos(a0 + (a1 - a0) * i / n), c[1] + r * sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
_dy = HW + FR; _dx = math.sqrt((R0 + FR) ** 2 - _dy ** 2); _al = math.atan2(_dy, _dx)
_N = {}
def outline(d):
    """Gutter line of the west side of the cross street, Key Ct and the bulb, moved out by d. Same point count for every d."""
    def arc(c, r, a0, a1, n): return [(c[0] + r * cos(a0 + (a1 - a0) * i / n), c[1] + r * sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    f = FR - d; p = [(XS - d, y) for y in (YN, 150, 60)]
    p += arc((XS - FR, CY + _dy), f, 0, -pi / 2, 10)
    xf = CX + _dx; p += [(XS - FR - (XS - FR - xf) * i / 12, CY + HW + d) for i in range(1, 12)]
    p += arc((xf, CY + _dy), f, -pi / 2, -pi + _al, 12)
    p += arc((CX, CY), R0 + d, _al, 2 * pi - _al, 104)[1:-1] if False else arc((CX, CY), R0 + d, _al, 2 * pi - _al, 104)
    p += arc((xf, CY - _dy), f, pi - _al, pi / 2, 12)
    p += [(xf + (XS - FR - xf) * i / 12, CY - HW - d) for i in range(1, 12)]
    p += arc((XS - FR, CY - _dy), f, pi / 2, 0, 10) + [(XS - d, y) for y in (-200, -300, YS)]
    return p
def road_d(X, Y):
    """Signed distance to the gutter line (negative on asphalt)."""
    best = min(abs(X - XS) if (Y > CY + _dy or Y < CY - _dy) else 1e9, abs(X - (XS + 24)))
    r = math.hypot(X - CX, Y - CY); inside = r < R0 or XS < X < XS + 24
    a = abs(math.atan2(Y - CY, X - CX))
    if a >= _al: best = min(best, abs(r - R0))
    y = abs(Y - CY); xf = CX + _dx
    if xf <= X <= XS - FR: best = min(best, abs(y - HW))
    if X > CX and y < HW and X < XS + 24: inside = True
    for fx in (xf, XS - FR):
        q = math.hypot(X - fx, y - _dy)
        if fx == xf and X <= fx and y < _dy and a < _al:
            best = min(best, abs(q - FR)); inside = inside or q > FR
        if fx != xf and X >= fx and y < _dy and X <= XS:
            best = min(best, abs(q - FR)); inside = inside or q > FR
    return -best if inside else best
def ss(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)
def zg0(X, Y):
    d = road_d(X, Y)
    if d < 0: return -1.70 + .22 * min(1, -d / 14)
    if d < 2: return -1.22
    if d < 5: return -1.25 + (d - 2) / 3 * .12
    if d < 9: return -1.10 + (d - 5) / 4 * .07
    return -1.06 + .66 * ss((d - 9) / 21)
def zdrive(X, Y):
    d = road_d(X, Y)
    if d < 5: return -1.21 + (d - 2) / 3 * .11
    return -1.03 + .92 * max(0, min(1, (d - 9) / 25))
ZW = -.22                                            # entry walk
# ---------------------------------------------------------------- plan polygons
def dens(p, s=2.0, closed=True):
    o = []
    for i in range(len(p) if closed else len(p) - 1):
        a, b = p[i], p[(i + 1) % len(p)]; n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / s))
        o += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return o if closed else o + [p[-1]]
def rect(a, b, c, d): return [(a, c), (b, c), (b, d), (a, d)]
def inp(x, y, p):
    c, j = False, len(p) - 1
    for i in range(len(p)):
        a, b = p[i], p[j]
        if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]: c = not c
        j = i
    return c
def dist(x, y, p):
    b = 1e9
    for i in range(len(p)):
        (ax, ay), (bx, by) = p[i], p[(i + 1) % len(p)]; ux, uy = bx - ax, by - ay; t = max(0, min(1, ((x - ax) * ux + (y - ay) * uy) / (ux * ux + uy * uy + 1e-12)))
        b = min(b, math.hypot(x - ax - ux * t, y - ay - uy * t))
    return b
def arc_y(X, d): return CY + math.sqrt((R0 + d) ** 2 - (X - CX) ** 2)
def blob(cx, cy, rx, ry, n=22, w=.06, seed=1):
    r = random.Random(seed); ph = r.random() * 6; return [(cx + rx * cos(2 * pi * i / n) * (1 + w * sin(3 * 2 * pi * i / n + ph)), cy + ry * sin(2 * pi * i / n) * (1 + w * cos(2 * 2 * pi * i / n + ph))) for i in range(n)]
G = -.75                                             # outer face of the block
HOUSE = [(G, -2.75), (20.65, -2.75), (20.65, .45), (32.35, .45), (32.35, 4.25), (38.65, 4.25), (38.65, G), (56.45, G), (56.45, 23.45), (59.75, 23.45), (59.75, 51.65), (49.9, 51.65), (49.9, 53), (13.1, 53), (13.1, 47.05), (G, 47.05)]
DECK = [(13.05, 47.05), (13.05, 77.05), (50.15, 77.05), (50.15, 51.65), (40, 50), (30, 46)]   # pool.py: cage walls X 13.3..49.9, to Y 76.8
FX, FXN, FYR, FYG, FYN = -6.6, 67.8, 85.9, 15.0, 13.0  # fence lines: south, north, rear; south and north returns
DR0, DR1 = 1.0, 19.0
DRIVE = [(DR0, -2.75), (DR1, -2.75)] + [(DR1 - (DR1 - DR0) * i / 9, arc_y(DR1 - (DR1 - DR0) * i / 9, 9)) for i in range(10)]
WALK = [(19.0, -8.1), (38.5, -8.1), (38.5, -.76), (38.65, G), (38.65, 4.25), (32.35, 4.25), (32.35, .45), (32.7, .44), (32.7, -4.7), (19.0, -4.7)]
RING = blob(43, -17.4, 5.6, 4.6, 26, .03)
BEDS = dict(
    corner=[(-2.7, -5.9), (.95, -5.9), (.95, -2.75), (G, -2.75), (-2.7, -2.75)],
    dining=[(19.05, -4.65), (32.7, -4.65), (32.7, .45), (20.65, .45), (20.65, -2.75), (19.05, -2.75)],
    living=[(38.5, -5.6), (56.2, -5.6), (58.6, -4.4), (59, -1), (58.4, 1.5), (56.45, 2), (56.45, G), (38.5, G)],
    ring=RING, nhedge=[(64.9, -22), (67.7, -22), (67.7, 12.6), (64.9, 12.6)], vine=blob(1.2, 80.2, 3.4, 3.0, 20, .08, 3),
    banana=[(65, 24), (67.5, 24), (67.5, 45), (65, 45)], cage=[(12.1, 53), (13.05, 53), (13.05, 77.05), (50.15, 77.05), (50.15, 51.65), (51.05, 51.65), (51.05, 78), (12.1, 78)],
    fence=[(-8.1, 14.6), (-6.75, 14.6), (-6.75, 85), (-8.1, 85)])
GRAVEL = [(G, 47.05), (13.05, 47.05), (13.05, 53), (6.4, 53.1), (5.8, 52.9), (-2.25, 52.9), (-2.25, 47.7), (G, 47.7)]

# ---------------------------------------------------------------- mesh buffer
class Buf:
    def __init__(s): s.v, s.f, s.mi, s.m, s.n, s.sm = [], [], [], [], [], []
    def mat(s, m):
        if m not in s.m: s.m.append(m)
        return s.m.index(m)
    def add(s, V, F, m, N=None, smooth=False):
        b = len(s.v); s.v += V; k = s.mat(m); s.f += [tuple(b + i for i in f) for f in F]; s.mi += [k] * len(F); s.sm += [smooth] * len(F)
        s.n += N if N else [None] * len(V)
    def box(s, x0, x1, y0, y1, z0, z1, m, skip=''):
        V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        F = dict(b=(0, 2, 3, 1), t=(4, 5, 7, 6), s=(0, 1, 5, 4), n=(2, 6, 7, 3), w=(0, 4, 6, 2), e=(1, 3, 7, 5)); s.add(V, [F[k] for k in F if k not in skip], m)
    def limb(s, P, R, m, n=8, cap=True):
        """Tapered round limb through points P with radii R."""
        P = [Vector(p) for p in P]; V, N, F = [], [], []; u = None
        for i, p in enumerate(P):
            t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            if u is None: u = t.cross(Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))).normalized()
            u = (u - t * u.dot(t)).normalized(); w = t.cross(u)
            for k in range(n):
                q = u * cos(2 * pi * k / n) + w * sin(2 * pi * k / n); V.append(tuple(p + q * R[i])); N.append(q)
        for i in range(len(P) - 1):
            for k in range(n): F.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
        if cap: F.append(tuple((len(P) - 1) * n + k for k in range(n)))
        s.add(V, F, m, N, True)
    def leaf(s, c, nrm, tan, L, W, m, vn=None, bend=.18):
        """Two-triangle folded leaf: base at c, tip along tan, face toward nrm."""
        t = tan.normalized(); q = nrm.cross(t)
        q = q.normalized() if q.length > 1e-4 else Vector((1, 0, 0)); n = t.cross(q); mid = c + t * L * .45
        V = [c, mid + q * W / 2 - n * W * bend, c + t * L - n * L * bend, mid - q * W / 2 - n * W * bend]; vn = vn or n
        s.add([tuple(v) for v in V], [(0, 2, 1), (0, 3, 2)] if (V[2] - V[0]).cross(V[1] - V[0]).dot(n) > 0 else [(0, 1, 2), (0, 2, 3)], m, [vn] * 4)
    def blade(s, c, d, side, L, W, m, vn):
        """One-triangle leaf or needle, for tree canopies seen from a distance."""
        q = side.cross(d); q = q.normalized() if q.length > 1e-4 else Vector((1, 0, 0)); a, b, t = c + q * W / 2, c - q * W / 2, c + d * L + q * W * .12
        s.add([tuple(a), tuple(b), tuple(t)], [(0, 1, 2) if (b - a).cross(t - a).dot(vn) > 0 else (0, 2, 1)], m, [vn] * 3)
    def ico(s, c, r, m, sub=2, noise=.12, rnd=random, vn=None):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); V, N = [], []
        for v in bm.verts:
            k = 1 + rnd.uniform(-noise, noise); d = v.co.normalized(); V.append((c[0] + d.x * r[0] * k, c[1] + d.y * r[1] * k, c[2] + d.z * r[2] * k)); N.append(Vector((d.x / r[0], d.y / r[1], d.z / r[2])).normalized())
        F = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free(); s.add(V, F, m, N, True)
    def merge(s, o, M):
        b = len(s.v); s.v += [tuple(M @ Vector(v)) for v in o.v]; R = M.to_3x3(); s.n += [(R @ n).normalized() if n is not None else None for n in o.n]
        s.f += [tuple(b + i for i in f) for f in o.f]; s.mi += [s.mat(o.m[i]) for i in o.mi]; s.sm += o.sm
    def mesh(s, name, sharp=None):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f)
        for m in s.m: me.materials.append(K.M(m))
        me.polygons.foreach_set('material_index', s.mi); me.polygons.foreach_set('use_smooth', s.sm if not any(n is not None for n in s.n) else [True] * len(s.f)); me.update(); K.box_uv(me)
        if any(n is not None for n in s.n):
            nn = [tuple(n) if n is not None else (0, 0, 0) for n in s.n]; me.normals_split_custom_set_from_vertices(nn)
        elif sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
        return me
    def obj(s, name, sharp=None): return K.link(bpy.data.objects.new(name, s.mesh(name, sharp)))
def T(o, comp, label, **k): return K.tag(o, comp, label, 'site', **k)
def fin(objs, name, comp, label):
    o = K.join(objs, name); return T(o, comp, label)
def text(s, size, mat, M):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 2
    o = K._curve('txt', cu, mat); o.data.transform(M); o.data.update(); return o

# ---------------------------------------------------------------- ground
def zdry(X, Y):
    """Lawn height: the base grade, eased up to just under the edge of the drive and walk."""
    z = zg0(X, Y)
    if -8 < X < 48 and -42 < Y < 8:
        a = dist(X, Y, DRIVE) if not inp(X, Y, DRIVE) else 0; b = dist(X, Y, WALK) if not inp(X, Y, WALK) else 0
        if a < 5: z += (zdrive(X, Y) - .06 - z) * (1 - ss(a / 5))
        if b < 4: z += (min(ZW, zdrive(X, Y) + .1) - .06 - z) * (1 - ss(b / 4))
    return z
def ground():
    loops = [dens(HOUSE), dens(DECK), dens(DRIVE, 1.5), dens(WALK), dens(GRAVEL)] + [dens(p, 1.2) for p in BEDS.values()]
    lot = [(FX, FYR), (FXN, FYR), (FXN, 0), (FXN, arc_y(FXN, 9)), (FX, arc_y(FX, 9)), (FX, 0)]
    loops.append(dens(lot, 3)); V, E = [], []
    def loop(p, closed=True):
        b = len(V); V.extend(p); E.extend((b + i, b + i + 1) for i in range(len(p) - 1))
        if closed: E.append((b + len(p) - 1, b))
    for l in loops: loop(l)
    X0, X1, Y0, Y1 = -330, 470, YS, YN
    o9 = outline(9); loop([(p[0], p[1]) for p in o9], False); loop([(XS + 33, YS), (XS + 33, YN)], False); loop([(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)])
    seen = set()
    def grid(a, b, c, d, s, skip=None):
        for i in range(int((b - a) / s) + 1):
            for j in range(int((d - c) / s) + 1):
                x, y = a + i * s, c + j * s
                if skip and skip(x, y): continue
                V.append((x + .013 * (j % 3), y + .011 * (i % 3)))
    near = lambda x, y: -14 < x < 76 and -46 < y < 92; mid = lambda x, y: -100 < x < 190 and -170 < y < 170
    grid(-12, 74, -44, 90, 3, lambda x, y: inp(x, y, HOUSE) or inp(x, y, DECK) or road_d(x, y) < 10)
    grid(-98, 188, -168, 168, 12, lambda x, y: near(x, y) or road_d(x, y) < 11); grid(X0 + 20, X1 - 20, Y0 + 20, Y1 - 20, 45, mid)
    for p in list(BEDS.values()) + [GRAVEL]:
        xs, ys = [q[0] for q in p], [q[1] for q in p]; grid(min(xs) + .3, max(xs), min(ys) + .3, max(ys), .9, lambda x, y, p=p: not inp(x, y, p) or dist(x, y, p) < .3)
    r = delaunay_2d_cdt([Vector(v) for v in V], E, [], 0, 1e-4); vs, tris = [tuple(v) for v in r[0]], r[2]
    beds = list(BEDS.values()); cls = {}; out = dict(lawn=[], mulch=[], gravel=[]); lotlawn = []
    bb = [(min(q[0] for q in p), max(q[0] for q in p), min(q[1] for q in p), max(q[1] for q in p)) for p in beds]
    for t in tris:
        x = sum(vs[i][0] for i in t) / 3; y = sum(vs[i][1] for i in t) / 3
        if (vs[t[1]][0] - vs[t[0]][0]) * (vs[t[2]][1] - vs[t[0]][1]) - (vs[t[1]][1] - vs[t[0]][1]) * (vs[t[2]][0] - vs[t[0]][0]) < 0: t = t[::-1]
        if road_d(x, y) < 8.97: continue
        k = 'lawn'
        if -14 < x < 76 and -46 < y < 92:
            if inp(x, y, HOUSE) or inp(x, y, DECK) or inp(x, y, DRIVE) or inp(x, y, WALK): continue
            if inp(x, y, GRAVEL): k = 'gravel'
            elif any(b[0] <= x <= b[1] and b[2] <= y <= b[3] and inp(x, y, p) for b, p in zip(bb, beds)): k = 'mulch'
            elif inp(x, y, lot): lotlawn.append(t)
        out[k].append(t)
    zc = {}
    def zz(i):
        if i not in zc: zc[i] = zdry(*vs[i])
        return zc[i]
    for k, mat, lab, comp in (('lawn', 'lawn', 'Lawn (grade approximate)', None), ('mulch', 'mulch', 'Mulched planting bed', None), ('gravel', 'gravel', 'Gravel bed at the equipment', None)):
        ids = sorted({i for t in out[k] for i in t}); mp = {i: n for n, i in enumerate(ids)}; W = []
        for i in ids:
            x, y = vs[i]; z = zz(i)
            if k != 'lawn':
                e = min([dist(x, y, p) for p in (beds if k == 'mulch' else [GRAVEL])]); z += (.16 if k == 'mulch' else .05) * ss(e / .7)
            W.append((x, y, z))
        o = K.mesh(k, W, [tuple(mp[i] for i in t) for t in out[k]], mat, smooth=True); T(o, comp, lab)
    # far skirt to the horizon
    S = 1500; a = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]; b = [(X0 - S, Y0 - S), (X1 + S, Y0 - S), (X1 + S, Y1 + S), (X0 - S, Y1 + S)]
    T(K.mesh('far_ground', [(*p, -.41) for p in a] + [(*p, -.9) for p in b], [(i, 4 + i, 4 + (i + 1) % 4, (i + 1) % 4) for i in range(4)], 'lawn'), None, 'Neighbourhood ground (scenery)')
    write_lawn(vs, lotlawn, zz)
def write_lawn(vs, tris, zz):
    from collections import defaultdict
    ed = {}
    for t in tris:
        for i in range(3): ed[(t[i], t[(i + 1) % 3])] = 1
    nx = defaultdict(list)
    for a, b in ed:
        if (b, a) not in ed: nx[a].append(b)
    loops = []
    while nx:
        s = next(iter(nx)); l = [s]; c = s
        while True:
            q = nx[c]
            if len(q) > 1 and len(l) > 1:       # at a pinch point take the sharpest left-hand turn, so loops stay simple
                p = Vector(vs[l[-2]]); o = Vector(vs[c]); d = o - p
                q.sort(key=lambda j: -math.atan2(d.x * (vs[j][1] - o.y) - d.y * (vs[j][0] - o.x), d.x * (vs[j][0] - o.x) + d.y * (vs[j][1] - o.y)))
            n = q.pop(0)
            if not q: del nx[c]
            if n == s: break
            l.append(n); c = n
        p = [vs[i] for i in l]; ch = True
        while ch and len(p) > 3:
            ch = False; o = []
            for i in range(len(p)):
                a, b, c2 = p[i - 1], p[i], p[(i + 1) % len(p)]; ar = abs((b[0] - a[0]) * (c2[1] - a[1]) - (b[1] - a[1]) * (c2[0] - a[0]))
                if ar < .012 and (not o or o[-1] == a): ch = True; continue
                o.append(b)
            p = o
        A = sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) / 2; loops.append((A, p))
    outer = [(A, p) for A, p in loops if A > 1]; holes = [p for A, p in loops if A < -.5]; polys = [dict(outer=[[round(x, 2), round(y, 2)] for x, y in p], holes=[]) for A, p in outer]
    for h in holes:
        c = [i for i, (A, p) in enumerate(outer) if inp((h[0][0] + h[1][0]) / 2, (h[0][1] + h[1][1]) / 2, p)]
        if c: polys[min(c, key=lambda i: outer[i][0])]['holes'].append([[round(x, 2), round(y, 2)] for x, y in h])
    a, b = outline(2.1), outline(4.95)             # verge between kerb and walk, left and right of the drive apron
    ok = lambda p: (FX < p[0] < -4.6 or 24.6 < p[0] < FXN) and p[1] > CY
    for s0, s1 in ((FX, -4.6), (24.6, FXN)):
        i = [k for k in range(len(a)) if s0 < b[k][0] < s1 and b[k][1] > CY]
        if len(i) > 1: polys.append(dict(outer=[[round(v, 2) for v in a[k]] for k in i] + [[round(v, 2) for v in b[k]] for k in reversed(i)], holes=[]))
    st = 2; nx_, ny = int((FXN - FX) / st) + 2, int((FYR + 62) / st) + 2
    d = dict(polygons=polys, z=-.4, note='Feet, plan X (north), Y (west). z is the grade at the house; zgrid has the real grade: z[j*nx+i] at (x0+i*step, y0+j*step), bilinear.',
             zgrid=dict(x0=FX, y0=-62, step=st, nx=nx_, ny=ny, z=[round(zdry(FX + i * st, -62 + j * st), 2) for j in range(ny) for i in range(nx_)]),
             beds=[dict(name=k, outer=[[round(x, 2), round(y, 2)] for x, y in p]) for k, p in BEDS.items()] + [dict(name='gravel', outer=[list(p) for p in GRAVEL])])
    json.dump(d, open(os.path.join(K.V2, 'data', 'lawn.json'), 'w'), separators=(',', ':')); print('   lawn.json', len(polys), 'areas', sum(len(p['holes']) for p in polys), 'holes')

# ---------------------------------------------------------------- concrete
def inset(p, d):
    n = len(p); o = []
    for i in range(n):
        a, b, c = Vector(p[i - 1]), Vector(p[i]), Vector(p[(i + 1) % n]); e0 = (b - a).normalized(); e1 = (c - b).normalized(); n0 = Vector((-e0.y, e0.x)); n1 = Vector((-e1.y, e1.x)); m = n0 + n1
        m = m.normalized() if m.length > 1e-5 else n0; o.append(tuple(b + m * (d / max(.35, m.dot(n0)))))
    return o
def slabs(name, panels, zf, mat, depth=.42, r=.035):
    """Concrete panels with a tooled radius on every edge; the gap between neighbours reads as a control joint."""
    V, F = [], []; key = lambda a, b: (round((a[0] + b[0]) * 50), round((a[1] + b[1]) * 50)); cnt = {}; P = []
    for p in panels:
        if sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) < 0: p = p[::-1]
        p = dens(p, 3.0); P.append(p)
        for i in range(len(p)): k = key(p[i], p[(i + 1) % len(p)]); cnt[k] = cnt.get(k, 0) + 1
    for p in P:
        b, n = len(V), len(p)
        for d, dz in ((r * 1.7, 0), (r * .8, -r * .22), (r * .22, -r * .75), (0, -r * 1.7), (0, -depth)): V += [(x, y, zf(*q) + dz) for (x, y), q in zip(inset(p, d), p)]
        for k in range(3): F += [(b + k * n + i, b + (k + 1) * n + i, b + (k + 1) * n + (i + 1) % n, b + k * n + (i + 1) % n) for i in range(n)]
        F += [(b + 3 * n + i, b + 4 * n + i, b + 4 * n + (i + 1) % n, b + 3 * n + (i + 1) % n) for i in range(n) if cnt[key(p[i], p[(i + 1) % n])] < 2]
        F += [tuple(b + i for i in t) for t in tri([V[b + i] for i in range(n)])]
    o = K.mesh(name, V, F, mat, smooth=True); o.data.set_sharp_from_angle(angle=math.radians(50)); return o
def tri(p):
    out = []
    for a, b, c in tessellate_polygon([[Vector((q[0], q[1], 0)) for q in p]]):
        out.append((a, b, c) if (p[b][0] - p[a][0]) * (p[c][1] - p[a][1]) - (p[b][1] - p[a][1]) * (p[c][0] - p[a][0]) > 0 else (c, b, a))
    return out
def concrete():
    ay = lambda x: arc_y(x, 9)
    def cell(a, b, y1, y0=None): return rect(a, b, y0, y1) if y0 is not None else [(b, y1), (a, y1)] + [(a + (b - a) * i / 5, ay(a + (b - a) * i / 5)) for i in range(6)]
    pn = [cell(1, 10, -2.76, -10.6), cell(10, 19, -2.76, -10.6), cell(1, 10, -10.6, -18.4), cell(10, 19, -10.6, -18.4), cell(1, 10, -18.4, -26.2), cell(10, 19, -18.4), cell(1, 10, -26.2)]
    dr = slabs('driveway', pn, zdrive, 'driveway')
    # apron: flares from the walk to the kerb
    a5 = lambda x: (x, arc_y(x, 5)); a2 = lambda x: (x, arc_y(x, 2)); ap = []
    for (u0, u1), (w0, w1) in (((-.5, 10), (-4, 10)), ((10, 20.5), (10, 24))):
        ap.append([a5(u1 + (u0 - u1) * i / 5) for i in range(6)] + [a2(w0 + (w1 - w0) * i / 6) for i in range(7)])
    fin([dr, slabs('apron', ap, zdrive, 'driveway')], 'driveway', 'drive', 'Concrete driveway')
    # sidewalk all round Key Ct, a joint every 5 ft
    sw = []; q5, q9 = outline(5), outline(9); a, b = [q5[3]], [q9[3]]; L = 0
    for i in range(4, len(q5) - 3):
        seg = math.hypot(q5[i][0] - q5[i - 1][0], q5[i][1] - q5[i - 1][1]); n = max(1, round(seg / 5))
        for k in range(1, n + 1):
            f = k / n; a.append(tuple(q5[i - 1][j] + (q5[i][j] - q5[i - 1][j]) * f for j in (0, 1))); b.append(tuple(q9[i - 1][j] + (q9[i][j] - q9[i - 1][j]) * f for j in (0, 1))); L += seg / n
            if L >= 4.6 or (i == len(q5) - 4 and k == n): sw.append(a[::-1] + b) if len(a) > 1 else None; a, b, L = [a[-1]], [b[-1]], 0
    zs = lambda x, y: -1.10 + (min(9, max(5, road_d(x, y))) - 5) / 4 * .07
    T(slabs('sidewalk', sw, zs, 'driveway', .3), None, 'Public sidewalk (layout approximate)')
    wk = [rect(19, 23.8, -8.1, -4.7), rect(23.8, 28.6, -8.1, -4.7), rect(28.6, 32.7, -8.1, -4.7), rect(32.7, 38.5, -8.1, -4.7), [(32.7, -4.7), (38.5, -4.7), (38.5, G), (38.65, G), (38.65, 4.24), (32.36, 4.24), (32.36, .45), (32.7, .45)]]
    T(slabs('walk', wk, lambda x, y: min(ZW, zdrive(x, y) + .0) if x < 19.1 else ZW, 'driveway'), 'drive', 'Entry walk')
def street():
    # kerb (rolled), verge, asphalt
    prof = [(0, -1.70), (.12, -1.73), (.55, -1.69), (.95, -1.50), (1.25, -1.33), (1.6, -1.235), (2.0, -1.22), (2.0, -1.5)]
    L = [outline(d) for d, z in prof]; n = len(L[0]); V = [(*L[k][i], prof[k][1]) for i in range(n) for k in range(8)]
    F = [(i * 8 + k, i * 8 + k + 1, (i + 1) * 8 + k + 1, (i + 1) * 8 + k) for i in range(n - 1) for k in range(7)]
    b = len(V); V += [(XS + 24 + d, y, z) for y in (YS, YN) for d, z in prof]; F += [(b + k, b + k + 1, b + 8 + k + 1, b + 8 + k) for k in range(7)]
    o = K.mesh('curb', V, F, 'driveway', smooth=True); flip(o); T(o, None, 'Rolled concrete curb, Key Ct (shape approximate)')
    st = [(2.0, -1.255), (3.5, -1.19), (5.05, -1.16)]; L = [outline(d) for d, z in st]; V = [(*L[k][i], st[k][1]) for i in range(n) for k in range(3)]; F = [(i * 3 + k, i * 3 + k + 1, (i + 1) * 3 + k + 1, (i + 1) * 3 + k) for i in range(n - 1) for k in range(2)]
    b = len(V); V += [(XS + 24 + d, y, z) for y in (YS, YN) for d, z in ((2, -1.25), (9.1, -1.06))]; F.append((b, b + 1, b + 3, b + 2))
    o = K.mesh('verge', V, F, 'lawn', smooth=True); flip(o); T(o, None, 'Grass verge')
    out = [(x, y) for x, y in outline(0)] + [(XS + 24, YS), (XS + 24, YN)]; pts = dens(out, 14); b = len(pts); E = [(i, (i + 1) % b) for i in range(b)]
    ins = [(CX + r * cos(a * pi / 8), CY + r * sin(a * pi / 8)) for r in (12, 24, 34) for a in range(16)] + [(CX, CY)] + [(x, CY + d) for x in range(76, 226, 12) for d in (-6, 0, 6)] + [(XS + d, y) for y in range(YS + 20, YN, 30) for d in (6, 12, 18)]
    r = delaunay_2d_cdt([Vector(p) for p in pts + ins], E, [], 0, 1e-4); vs = [tuple(v) for v in r[0]]; F = []
    for t in r[2]:
        c = [sum(vs[i][j] for i in t) / 3 for j in (0, 1)]
        if inp(*c, out): F.append(tuple(t))
    o = K.mesh('asphalt', [(*v, zg0(*v) if road_d(*v) < -.05 else -1.70) for v in vs], F, 'asphalt', smooth=True); flip(o); T(o, None, 'Key Ct cul-de-sac (shape approximate)')
def flip(o):
    """Ground sheets always face up."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
    for f in bm.faces:
        if f.normal.z < -1e-4: f.normal_flip()
    bm.to_mesh(o.data); bm.free(); o.data.update(); K.box_uv(o.data)

# ---------------------------------------------------------------- fence
PW, PH, PT = .42, 6.15, .07                           # post width, post height above grade, board half thickness
def post(B, x, y, z):
    h, r = PW / 2, .03; oc = lambda h, r: [(h - r, -h), (h, -h + r), (h, h - r), (h - r, h), (-h + r, h), (-h, h - r), (-h, -h + r), (-h + r, -h)]
    def ring(rs, m, cap):
        V = [(x + a, y + b, z + zz) for hh, zz in rs for a, b in oc(hh, min(r, hh * .3))]; n = len(rs)
        B.add(V, [(i * 8 + k, i * 8 + (k + 1) % 8, i * 8 + 8 + (k + 1) % 8, i * 8 + 8 + k) for i in range(n - 1) for k in range(8)] + ([tuple((n - 1) * 8 + k for k in range(8))] if cap else []), m, None)
    ring([(h, -.3), (h, PH - .02)], 'fence_vinyl', False); ring([(h + .01, PH - .06), (h + .055, PH - .05), (h + .055, PH + .02), (h + .03, PH + .05), (.03, PH + .17)], 'fence_vinyl', True)
def panel(B, a, b, gate=False):
    """Tongue-and-groove boards between two rails, from plan point a to b (post centres)."""
    A, D = Vector(a), Vector(b) - Vector(a); L = D.length; D.normalize(); N = Vector((D.y, -D.x)); g = PW / 2 + (.06 if gate else -.02); z = zdry(*((A + D * L / 2)[:])) + .02
    P = lambda s, o, h: (*(A + D * s + N * o), z + h)
    n = max(2, round((L - 2 * g) / .53)); w = (L - 2 * g) / n; pf = []
    for i in range(n): s = g + i * w; pf += [(s, PT - .022), (s + .035, PT), (s + w - .035, PT)]
    pf.append((L - g, PT - .022)); lo, hi = .35, 5.45
    for sg in (1, -1):
        V = [P(s, o * sg, h) for s, o in pf for h in (lo, hi)]; F = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) if sg > 0 else (2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pf) - 1)]; B.add(V, F, 'fence_vinyl')
    for h0, h1 in ((.12, .58), (5.35, 5.85)):         # rails, chamfered
        e, c = .125, .025; q = [(-e, h0 + c), (-e + c, h0), (e - c, h0), (e, h0 + c), (e, h1 - c), (e - c, h1), (-e + c, h1), (-e, h1 - c)]; V = [P(s, o, h) for s in (g, L - g) for o, h in q]
        B.add(V, [(k, 8 + k, 8 + (k + 1) % 8, (k + 1) % 8) for k in range(8)] + ([tuple(range(8)), tuple(range(15, 7, -1))] if gate else []), 'fence_vinyl')
    if gate:                                          # stiles, black hinges and latch
        for s in (g, L - g - .3):
            V = [P(s + i, o, h) for h in (.12, 5.85) for i, o in ((0, -.13), (.3, -.13), (.3, .13), (0, .13))]; B.add(V, [f[::-1] for f in [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]], 'fence_vinyl')
        def bit(s0, s1, h0, h1, o0, o1):
            V = [P(s, o, h) for h in (h0, h1) for s, o in ((s0, o0), (s1, o0), (s1, o1), (s0, o1))]; B.add(V, [f[::-1] for f in [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]], 'plastic_black')
        for h in (.45, 5.5): bit(g - .22, g + .42, h - .06, h + .06, .131, .17); bit(g - .1, g + .02, h - .13, h + .13, .13, .2)
        bit(L - g - .22, L - g - .06, 4.2, 4.55, .131, .22); bit(L - g - .2, L - g + .2, 4.25, 4.33, .22, .25); bit(L - g - .17, L - g - .1, 3.85, 4.2, .131, .19)
def wood_run(B, a, b, r):
    """Old board fence: dog-eared pickets on both sides of three rails, a little out of line, posts every 8 ft."""
    A, D = Vector(a), Vector(b) - Vector(a); L = D.length; D.normalize(); N = Vector((D.y, -D.x)); m = 'wood_gray'
    def bit(s0, s1, o0, o1, h0, h1, ear=0, lean=0):
        z = zdry(*(A + D * (s0 + s1) / 2)[:]); e = ear; q = [(s0, h0), (s1, h0), (s1 + lean, h1 - e), (s1 - e + lean, h1), (s0 + e + lean, h1), (s0 + lean, h1 - e)] if e else [(s0, h0), (s1, h0), (s1, h1), (s0, h1)]; k = len(q)
        V = [(*(A + D * s + N * o), z + h) for o in (o0, o1) for s, h in q]; B.add(V, [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)], m)
    s = 0
    while s < L - .1: bit(s + .02, s + .31, -.15, .14, -.4, 5.6); s += 8
    for h in (.7, 2.9, 5.0): bit(.31, L, -.055, .055, h, h + .28)
    s = .05
    while s < L - .5:
        w = r.uniform(.43, .47); k = r.uniform(-.03, .03); bit(s, s + w, .06, .12, r.uniform(.02, .12), r.uniform(5.75, 6.0), .09, k); s += w + r.uniform(.01, .05)
def fence():
    B = Buf()
    def run(a, b, n, skip0=False, last=True):
        P = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
        for i, p in enumerate(P):
            if (i or not skip0) and (i < n or last): post(B, *p, zdry(*p))
            if i < n: panel(B, p, P[i + 1])
    run((FX, FYG), (FX, FYR), 12); run((FX, FYR), (FXN, FYR), 12, True)
    WB = Buf(); wood_run(WB, (FXN, FYN + .3), (FXN, FYR - .3), random.Random(4)); post(B, FXN, FYN, zdry(FXN, FYN)); wf = WB.obj('fence_wood', 30); bm = bmesh.new(); bm.from_mesh(wf.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(wf.data); bm.free(); T(wf, 'fence', 'Old wood fence along the north side (line approximate)')
    run((FXN, FYN), (61.7, FYN), 1, True)
    fence_o = B.obj('fence', 30); T(fence_o, 'fence', 'White vinyl privacy fence (line approximate)')
    for nm, a, b in (('gate_south', (FX, FYG), (-1.0, FYG)), ('gate_north', (61.7, FYN), (56.7, FYN))):
        B = Buf(); post(B, *b, zdry(*b)); L = Vector(b) - Vector(a); panel(B, a, b, True) if nm == 'gate_south' else panel(B, a, b, True); o = B.obj(nm, 30); T(o, 'fence', 'Side yard gate, ' + ('south' if 'south' in nm else 'north (position approximate)'))

# ---------------------------------------------------------------- plants (built once, then copied)
UP = Vector((0, 0, 1))
def rv(r): return Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
def frond(B, r, base, az, el, L, droop, n, W, ll, mat='palm_frond', stem='leaf_olive', arc=6):
    """One feather leaf: a drooping stem with folded leaflets down both sides."""
    P = [Vector(base)]; e = el; h = Vector((cos(az), sin(az), 0))
    for i in range(arc): P.append(P[-1] + (h * cos(e) + UP * sin(e)) * (L / arc)); e -= droop / arc * (1 + .6 * i / arc)
    B.limb(P, [.035 * (1 - .85 * i / arc) * max(1, L / 5) for i in range(arc + 1)], stem, 3, False); side = h.cross(UP)
    for k in range(n):
        t = .16 + .84 * k / (n - 1); f = t * arc; i = min(arc - 1, int(f)); p = P[i].lerp(P[i + 1], f - i); d = (P[i + 1] - P[i]).normalized(); nn = side.cross(d).normalized()
        l = ll * (.45 + 1.1 * sin(pi * min(1, .12 + .8 * t))) * r.uniform(.88, 1.1)
        for s in (1, -1):
            tn = (side * s * (1.0 - .45 * t) + d * (.55 + .5 * t) - UP * .22 + nn * .25 + rv(r) * .06).normalized(); vn = (nn + UP * .5 + side * s * .35).normalized(); B.leaf(p, nn if nn.z > -.2 else -nn, tn, l, W, mat, vn, .16)
def palm_multi(seed=4):
    B = Buf(); r = random.Random(seed)
    for (a, lean, h) in ((.4, .24, 6.4), (2.5, .30, 5.0), (4.5, .2, 7.6)):
        d = Vector((cos(a), sin(a), 0)); P = [d * .28 + d * (lean * h * (t ** 1.4)) + UP * (h * t) for t in [i / 9 for i in range(10)]]; P[0].z = -.25
        R = [.33, .27, .235, .22, .215, .21, .22, .25, .29, .2]; V2 = []; pts, rr = [], []
        for i in range(9):                            # leaf-scar rings
            pts += [P[i], P[i].lerp(P[i + 1], .55)]; rr += [R[i] * 1.08, R[i] * .93]
        B.limb(pts + [P[9]], rr + [R[9]], 'bark_palm', 9); top = P[9]
        for k in range(22):
            el = 1.32 - 1.75 * (k / 21) ** 1.15; frond(B, r, top + UP * (.05 - .25 * k / 21), k * 2.39996 + r.uniform(-.15, .15), el, r.uniform(3.6, 4.3), r.uniform(1.25, 1.7), 15, .15, .85)
        for k in range(7): frond(B, r, top - UP * .3, k * .9 + .3, -.7, 2.4, .8, 9, .1, .6, 'moss_dry', 'moss_dry', 4)
    return B.mesh('palm_multi')
def palm_tall(seed=9, h=26):
    B = Buf(); r = random.Random(seed); P = [Vector((.9 * sin(1.3 * t), .5 * t * t, h * t)) for t in [i / 7 for i in range(8)]]; P[0].z = -.4
    B.limb(P, [.62, .46, .42, .4, .38, .36, .36, .3], 'bark_palm', 8)
    for k in range(17): frond(B, r, P[-1], k * 2.39996, 1.25 - 1.6 * k / 16, r.uniform(8, 10), 1.75, 13, .3, 2.0, arc=5)
    return B.mesh('palm_tall')
def shrubball(B, r, c, rad, nleaf, size, mats, core='leaf_dark', sub=2, inner=.80, cn=.16):
    B.ico(c, [q * inner for q in rad], core, sub, cn, r); c = Vector(c)
    for _ in range(nleaf):
        d = rv(r)
        if d.z < -.55: d.z *= -1
        p = c + Vector((d.x * rad[0], d.y * rad[1], d.z * rad[2])) * r.uniform(.74, 1.1); n = (Vector((d.x / rad[0], d.y / rad[1], d.z / rad[2])).normalized() + rv(r) * .55).normalized(); s = size * r.uniform(.7, 1.3)
        B.leaf(p, n, n.cross(rv(r)), s, s * .55, r.choice(mats), (d + UP * .2).normalized())
def spray(B, r, c, rad, n, size, tones, mid):
    """A loose cluster of leaves with no solid core. tones = (shade, body, light): dark inside and below, light at the lit rim."""
    c = Vector(c); mid = Vector(mid); flat = Vector((1, 1, .62))
    for _ in range(n):
        d = rv(r); k = r.random() ** .45 * r.uniform(.85, 1.06); p = c + Vector((d.x, d.y, d.z * flat.z)) * rad * k; out = (p - mid).normalized()
        lit = k * .45 + d.z * .45 + out.z * .35 + r.uniform(-.28, .28); m = tones[0] if lit < .22 else tones[2] if lit > .86 else tones[1]; s = size * r.uniform(.7, 1.4) * (1.3 - .5 * k)       # finer toward the rim
        B.blade(p, (rv(r) + d * .5 - UP * .15).normalized(), rv(r), s, s * r.uniform(.5, .75), m, (out * .5 + d * .6 + UP * .25 + rv(r) * .35).normalized())
def oak(seed, h, spread, nc, leaves, size, tones, n=8):
    """Live oak form: short trunk, wide forking limbs, a broken umbrella of many small leaf clusters."""
    B = Buf(); r = random.Random(seed); fk = Vector((r.uniform(-.8, .8), r.uniform(-.8, .8), h * .24)); B.limb([(0, 0, -.5), (.1, 0, .7), fk * .6 + Vector((.3, 0, 0)), fk], [h * .046, h * .032, h * .027, h * .025], 'bark_oak', n, False); mid = Vector((0, 0, h * .42)); L = []
    for k in range(7):
        a = k * 2.4 + r.uniform(-.45, .45); q = spread * r.uniform(.34, .62); e = Vector((q * cos(a), q * sin(a), h * r.uniform(.5, .72))); m = fk.lerp(e, .5) + Vector((r.uniform(-1, 1), r.uniform(-1, 1), -h * .03)); B.limb([fk, m, e], [h * .017, h * .011, h * .005], 'bark_oak', 5, False); L += [m, e]
    lob = [r.uniform(.78, 1.12) for _ in range(6)]
    for k in range(nc):
        f = (k + .5) / nc; a = k * 2.39996 + r.uniform(-.35, .35); u = a / (2 * pi) * 6 % 6; g = lob[int(u) % 6] * (1 - u % 1) + lob[(int(u) + 1) % 6] * (u % 1); q = spread * math.sqrt(f) * .9 * g
        z = h * (.5 + .44 * math.sqrt(max(0, 1 - (f * .97) ** 2)) * r.uniform(.72, 1.06)) - (r.uniform(0, h * .16) if k % 3 == 0 else 0); c = Vector((q * cos(a), q * sin(a), z)); t = min(L, key=lambda v: (v - c).length)
        B.limb([t, t.lerp(c, .55) + UP * .4, c], [h * .005, h * .003, h * .001], 'bark_oak', 3, False); spray(B, r, c, spread * r.uniform(.15, .27), int(leaves * r.uniform(.6, 1.4)), size, tones, mid)
    return B.mesh('oak%d' % seed)
def pine(seed, h, tones):
    """Slash or longleaf pine: tall bare trunk, a few crooked branches near the top, needle tufts at their ends, flattish crown."""
    B = Buf(); r = random.Random(seed); w = [Vector((r.uniform(-.8, .8) * t, r.uniform(-.8, .8) * t, h * t)) for t in (0, .35, .7, .96)]; w[0].z = -.5; B.limb(w, [h * .0135, h * .0105, h * .007, h * .002], 'bark_oak', 6, False)
    def trunk(z): t = z / h; i = 0 if t < .35 else 1 if t < .7 else 2; k = (0, .35, .7, .96); return w[i].lerp(w[i + 1], (t - k[i]) / (k[i + 1] - k[i]))
    N = 12
    for k in range(N + 1):
        f = min(1, k / N * r.uniform(.9, 1.05)); a = k * 2.4 + r.uniform(-.7, .7); L = h * r.uniform(.07, .16) * (1 if f > .25 else r.uniform(.5, 1.05)) * (.75 if f > .9 else 1); b = trunk(h * (.62 + .32 * f)); e = b + Vector((cos(a) * L, sin(a) * L, L * r.uniform(.15, .5))); e.z = min(e.z, h * r.uniform(.96, 1.01)); m = b.lerp(e, .55) - UP * L * .06; B.limb([b, m, e], [.2, .12, .05], 'bark_oak', 3, False)
        for q in range(4):
            c = (e if q == 0 else m.lerp(e, r.uniform(.3, 1)) + Vector((r.uniform(-2.2, 2.2), r.uniform(-2.2, 2.2), r.uniform(-.3, 1.5))))
            for i in range(r.randint(22, 30)):
                d = rv(r); d.z = abs(d.z) * .9 - .22; d.normalize(); B.blade(c + d * r.uniform(0, .5), d, rv(r), r.uniform(1.3, 2.3), r.uniform(.17, .27), tones[0] if d.z < .05 else tones[2] if r.random() < .22 else tones[1], (d + UP * .6 + rv(r) * .25).normalized())
    return B.mesh('pine%d' % seed)
def vine_tree():
    """Tall leaning trunks wrapped in vines at the rear corner (southside.jpg shows the dark, half-bare trunks)."""
    B = Buf(); r = random.Random(21); vm = ('leaf_dark', 'leaf_green', 'hedge', 'leaf_olive')
    for a, h, l in ((.3, 38, .10), (2.6, 33, .13), (4.4, 26, .2)):
        d = Vector((cos(a), sin(a), 0)); P = [d * (.7 + l * h * t * t) + UP * (h * t - .4) + Vector((.5 * sin(5 * t), .5 * cos(4 * t) - .5, 0)) for t in [i / 8 for i in range(9)]]; R = [.95 * (1 - .82 * i / 8) * h / 38 + .06 for i in range(9)]; B.limb(P, R, 'bark_oak', 9)
        for _ in range(int(h * 24)):                 # vine sleeve, thickest low down
            t = r.random() ** 1.35 * 8; i = min(7, int(t)); p = P[i].lerp(P[i + 1], t - i); q = r.uniform(0, 2 * pi); n = Vector((cos(q), sin(q), r.uniform(-.1, .5))).normalized(); rr = (R[i] + .08 + r.random() ** 2 * .9 * (1 - t / 11)); s = r.uniform(.34, .68)
            B.leaf(p + n * rr, (n + rv(r) * .4).normalized(), (-UP + rv(r) * .5), s, s * .7, r.choice(vm), (n + UP * .2).normalized())
        for k in range(9):                           # crown limbs with hanging strands
            t = 4.6 + 3.3 * k / 8; i = min(7, int(t)); p = P[i].lerp(P[i + 1], t - i); q = k * 2.4 + a; L = r.uniform(4, 8) * (1.1 - .5 * k / 8); e = p + Vector((cos(q) * L, sin(q) * L, L * r.uniform(.2, .7))); B.limb([p, p.lerp(e, .5) + UP * .3, e], [.2, .12, .04], 'bark_oak', 4, False)
            spray(B, r, e, r.uniform(2.0, 3.3), r.randint(110, 230), .7, ('leaf_dark', 'hedge', 'leaf_olive'), p)
            for _ in range(2):
                f = p.lerp(e, r.uniform(.3, 1)); B.leaf(f, Vector((cos(q), sin(q), .1)), -UP + rv(r) * .06, r.uniform(2, 4.5), r.uniform(.25, .5), 'moss_dry')
    return B.mesh('vine_tree')
def hedge(B, r, x0, x1, y0, y1, z0, z1, dens_=26, size=.2, lift=0, sides='xXyYt', mats=('hedge', 'hedge', 'leaf_dark', 'leaf_green')):
    i = .11; B.box(x0 + i, x1 - i, y0 + i, y1 - i, z0 + lift, z1 - i, 'hedge'); B.n[-8:] = [Vector((sx, sy, sz)).normalized() for sz in (-.3, .7) for sy in (-1, 1) for sx in (-1, 1)]
    a, b, h = x1 - x0, y1 - y0, z1 - z0 - lift
    F = dict(x=(b * h, lambda u, v: (x0, y0 + b * u, z0 + lift + h * v), (-1, 0, 0)), X=(b * h, lambda u, v: (x1, y0 + b * u, z0 + lift + h * v), (1, 0, 0)), y=(a * h, lambda u, v: (x0 + a * u, y0, z0 + lift + h * v), (0, -1, 0)), Y=(a * h, lambda u, v: (x0 + a * u, y1, z0 + lift + h * v), (0, 1, 0)), t=(a * b, lambda u, v: (x0 + a * u, y0 + b * v, z1), (0, 0, 1)))
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
    for k in sides:
        A, f, n = F[k]; n = Vector(n)
        for _ in range(int(A * dens_)):
            p = Vector(f(r.random(), r.random())) - n * r.uniform(0, .1); nn = (n + rv(r) * .75).normalized(); t = (n * .35 + UP * .5 + rv(r) * .8); s = size * r.uniform(.75, 1.4); B.leaf(p, nn, t - nn * t.dot(nn) * .7, s, s * .42, r.choice(mats), (n + UP * .25 + rv(r) * .2).normalized())
def shrub(seed=5, rad=1.0):
    B = Buf(); shrubball(B, random.Random(seed), (0, 0, rad * .72), (rad, rad, rad * .8), 320, .27, ('leaf_green', 'hedge', 'leaf_olive'), inner=.84); return B.mesh('shrub')
def tuft(seed=2):
    """Strappy ground cover clump (liriope type)."""
    B = Buf(); r = random.Random(seed)
    for k in range(24):
        a = r.uniform(0, 6.28); d = Vector((cos(a), sin(a), 0)); L = r.uniform(.6, 1.0); p0 = d * .05; p1 = d * L * .38 + UP * L * .62; p2 = d * L * .85 + UP * L * .5; s = d.cross(UP) * .022; n = (UP + d * .4).normalized()
        B.add([tuple(p0 - s), tuple(p0 + s), tuple(p1 + s), tuple(p1 - s), tuple(p2)], [(0, 1, 2, 3), (3, 2, 4)], 'leaf_green' if k % 3 else 'leaf_dark', [n] * 5)
    return B.mesh('tuft')
def banana(seed=3):
    B = Buf(); r = random.Random(seed)
    for sx, sy, h in ((0, 0, 7), (.9, .7, 5), (-.5, 1.1, 4)):
        B.limb([(sx, sy, -.2), (sx + .1, sy, h * .5), (sx + .15, sy + .05, h * .75)], [.32, .22, .14], 'leaf_olive', 7)
        for k in range(8):
            a = k * 2.4 + sx; e = 1.25 - .13 * k; L = h * .62 * r.uniform(.8, 1.1); p = Vector((sx + .15, sy + .05, h * (.72 - .02 * k))); H = Vector((cos(a), sin(a), 0)); S = H.cross(UP); V, N, F = [], [], []; W = L * .15
            for i in range(8):
                t = i / 7; w = W * (sin(pi * min(1, .06 + .92 * t)) ** .6 if i else .15) * (1 if i < 7 else .1); n = (UP * cos(e) - H * sin(e)); V += [tuple(p + S * w + n * w * .3), tuple(p), tuple(p - S * w + n * w * .3)]; N += [(n + UP * .4).normalized()] * 3; p = p + (H * cos(e) + UP * sin(e)) * (L / 7); e -= .24
            for i in range(7): b = i * 3; F += [(b, b + 3, b + 4, b + 1), (b + 1, b + 4, b + 5, b + 2)]
            B.add(V, F, 'leaf_green', N)
    return B.mesh('banana')
def inst(me, name, label, places, comp=None):
    for i, (x, y, s, rot) in enumerate(places):
        o = K.link(bpy.data.objects.new(f'{name}{i}', me)); o.location = (x, y, zdry(x, y)); o.scale = (s, s, s); o.rotation_euler = (0, 0, rot); T(o, comp, label)
def planting():
    r = random.Random(11); z = zdry; B = Buf()
    # tall clipped hedges either side of the garage door. The right one ends about where the cornice return above it ends, clear of the dining window (front.jpg)
    for x0, x1, y0, y1, zt in ((-2.0, .55, -5.2, -3.35, 5.15), (19.1, 21.35, -4.45, -3.15, 4.7)):
        g = z((x0 + x1) / 2, y0) + .1; hedge(B, r, x0, x1, y0, y1, g, zt, 34, .2, .6)
        for k in range(5): p = Vector((x0 + (x1 - x0) * (.2 + .15 * k), (y0 + y1) / 2 + .2 * (-1) ** k, g - .2)); B.limb([p, p + Vector((r.uniform(-.2, .2), 0, 1.0))], [.075, .05], 'bark_oak', 5, False)
    hedge(B, r, 40.0, 55.6, -3.7, -2.1, z(48, -3) + .08, 1.5, 24, .2, .1, 'xXyYt'); T(B.obj('hedges'), None, 'Clipped hedge')
    B = Buf(); hedge(B, r, 65.3, 67.4, -21.5, 12.2, -.9, 2.9, 15, .25, .1); T(B.obj('hedge_north'), None, 'Hedge along the north lot line (size approximate)')
    inst(shrub(), 'shrub', 'Foundation shrub (type approximate)', [(25, -1.6, 1.0, 0), (27.6, -1.3, .85, 1), (30.2, -1.6, 1.0, 2), (57.6, -2.6, 1.05, 3), (58, .4, .8, 4)])
    tf = [(24 + 1.0 * i, -3.9 + .12 * (i % 2)) for i in range(9)] + [(40 + 1.35 * i, -4.85 + .1 * (i % 3)) for i in range(12)] + [(43 + 4.7 * cos(a * .449), -17.4 + 3.75 * sin(a * .449)) for a in range(14)]
    me = tuft(); B = Buf()
    src = Buf(); src.v = [tuple(v.co) for v in me.vertices]; src.f = [tuple(p.vertices) for p in me.polygons]; src.m = ['leaf_green', 'leaf_dark']; src.mi = [p.material_index for p in me.polygons]; src.sm = [True] * len(src.f); src.n = [Vector((v.co.x, v.co.y, 1)).normalized() for v in me.vertices]
    for x, y in tf: B.merge(src, Matrix.Translation((x, y, z(x, y) + .12)) @ Matrix.Rotation(r.uniform(0, 6), 4, 'Z') @ Matrix.Scale(r.uniform(.8, 1.15), 4))
    bpy.data.meshes.remove(me); T(B.obj('groundcover'), None, 'Border grass (type approximate)')
    inst(palm_multi(), 'palm', 'Multi-trunk palm', [(41.2, -17.8, 1.12, .3), (45.2, -16.9, 1.0, 2.2)])
    inst(vine_tree(), 'vinetree', 'Large vine-covered tree (position approximate)', [(1.2, 80.2, 1, 0)])
    inst(banana(), 'banana', 'Banana plants (position approximate)', [(66.0, 27, 1, 0), (66.2, 34, .85, 2), (66.0, 41, 1.05, 4)])
def scenery_trees():
    L = 'Neighbourhood tree (scenery)'; r = random.Random(3); NEAR = ('leaf_dark', 'leaf_green', 'leaf_olive'); FAR = ('leaf_far_shade', 'leaf_far', 'leaf_far_light')
    def vary(me, name, pl):
        for i, (x, y, s) in enumerate(pl):
            k = r.uniform(.9, 1.1); o = K.link(bpy.data.objects.new(f'{name}{i}', me)); o.location = (x, y, zdry(x, y) - .1); o.scale = (s * k, s / k, s * r.uniform(.84, 1.2)); o.rotation_euler = (r.uniform(-.03, .03), r.uniform(-.03, .03), r.uniform(0, 6.28)); T(o, None, L)
    vary(oak(1, 29, 16, 44, 130, .86, NEAR), 'oakA', [(-34, -14, 1), (97, -46, .8), (118, 52, 1.05)])
    vary(oak(2, 27, 15, 30, 88, 1.2, FAR, 6), 'oakB', [(-27, 101, .95), (93, 101, .8), (39, 156, 1.25), (-94, 88, 1.3), (168, 96, 1.1), (-86, -118, 1.15)])
    vary(pine(5, 60, FAR), 'pineA', [(-20, 115, .82), (47, 182, 1.12), (-96, 61, 1.0), (163, 188, 1.1), (-43, -196, .95), (118, -218, 1.1)])
    vary(pine(6, 50, FAR), 'pineB', [(-15, 131, .98), (41, 175, .9), (112, 181, 1.15), (-118, 40, 1.15), (208, 131, 1.0), (-112, -36, 1.2)])
    th = Buf(); q = random.Random(14)               # woods that close the view
    for k in range(17):
        x = -46 + 5.8 * k + q.uniform(-2, 2); z = q.uniform(8, 11.5) if k % 2 else q.uniform(3, 5.5); spray(th, q, (x, q.uniform(-7, 7), z), q.uniform(6, 10), 74, 2.9, FAR, (x, 0, 4))
    pl = []
    for k in range(13):
        a = (k + .5) / 13 * 2 * pi; q = 300 + r.uniform(-14, 14); x, y = CX + q * cos(a), -20 + q * sin(a)
        if road_d(x, y) > 52: pl.append((x, y, 1.25 + .15 * (k % 3), a + pi / 2 + pi * (k % 2)))
    inst(th.mesh('thicket'), 'thicket', 'Woods (scenery)', pl)
    pt = palm_tall(); inst(pt, 'palmT', L, [(80, -36, .8, 0), (-30, -52, .9, 2), (128, -104, 1, 4), (62, 108, 1.05, 1), (246, -52, .9, 3)])

# ---------------------------------------------------------------- neighbours
def hiproof(B, x0, x1, y0, y1, e, m, pitch=.42, o=1.4, fascia='trim_white', ridge=None):
    x0 -= o; x1 += o; y0 -= o; y1 += o; w, d = x1 - x0, y1 - y0; h = min(w, d) / 2; zt = e + pitch * h
    A = [(x0, y0, e), (x1, y0, e), (x1, y1, e), (x0, y1, e)]; Rg = [(x0 + h, y0 + d / 2, zt), (x1 - h, y0 + d / 2, zt)] if w >= d else [(x0 + w / 2, y0 + h, zt), (x0 + w / 2, y1 - h, zt)]
    B.add(A + Rg, [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)] if w >= d else [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)], m)
    B.add(A + [(x, y, e - .55) for x, y, _ in A], [(4 + i, 4 + (i + 1) % 4, (i + 1) % 4, i) for i in range(4)] + [(7, 6, 5, 4)], fascia)
def gable(B, x0, x1, y0, y1, e, wall, m, pitch=.42, o=1.1):
    """Gable whose face is the plane y = y0; the ridge runs back to y1."""
    c = (x0 + x1) / 2; h = (x1 - x0) / 2; zt = e + pitch * h; B.add([(x0, y0, e), (x1, y0, e), (c, y0, zt)], [(0, 1, 2)], wall); y = y0 - o; hh = h + o; ze = zt - pitch * hh; t = .5
    B.add([(c - hh, y, ze), (c, y, zt), (c, y1, zt), (c - hh, y1, ze), (c + hh, y, ze), (c + hh, y1, ze)], [(0, 1, 2, 3), (1, 4, 5, 2)], m)
    B.add([(c - hh, y, ze - t), (c, y, zt - t), (c + hh, y, ze - t), (c - hh, y, ze), (c, y, zt), (c + hh, y, ze), (c - hh, y1, ze - t), (c - hh, y1, ze), (c + hh, y1, ze - t), (c + hh, y1, ze), (c, y1, zt - t)], [(0, 1, 4, 3), (1, 2, 5, 4), (6, 0, 3, 7), (2, 8, 9, 5), (0, 6, 10, 1), (1, 10, 8, 2)], 'trim_white')
def nwin(B, x, z, w, h, y, arch=False, trim='trim_white'):
    """Window on a wall facing -y at plane y."""
    f = .28; B.box(x - w / 2 - f, x + w / 2 + f, y - .12, y, z - f, z + h + (0 if arch else f), trim, 'n'); B.box(x - w / 2, x + w / 2, y - .14, y - .1, z, z + h, 'neighbor_glass', 'n'); B.box(x - w / 2, x + w / 2, y - .17, y - .13, z + h / 2 - .06, z + h / 2 + .06, trim, 'n'); B.box(x - .06, x + .06, y - .17, y - .13, z, z + h, trim, 'n')
    if arch:
        for rr, yy, m in ((w / 2 + f, y - .12, trim), (w / 2, y - .14, 'neighbor_glass')):
            A = [(x + rr * cos(pi * i / 10), yy, z + h + rr * sin(pi * i / 10)) for i in range(11)]; B.add(A, [tuple(range(11))], m); 
            if m == trim: B.add(A + [(a, y, c) for a, _, c in A], [(11 + i, 12 + i, i + 1, i) for i in range(10)], m)
def gdoor(B, x, w, y, z=0):
    B.box(x - w / 2 - .4, x + w / 2 + .4, y - .1, y, z, z + 7.4, 'trim_white', 'nb')
    for i in range(4):
        for k in range(4): a = x - w / 2 + k * w / 4 + .25; B.box(a, a + w / 4 - .5, y - .17, y - .09, z + .3 + i * 1.75, z + 1.55 + i * 1.75, 'trim_white', 'n')
        if i: B.box(x - w / 2, x + w / 2, y - .115, y - .095, z + i * 1.75 - .03, z + i * 1.75 + .03, 'plastic_gray', 'nstb')
def one_storey(roof='neighbor_roof', mirror=1):
    B = Buf(); w = 'neighbor_wall'; m = mirror; bx = lambda a, b, c, d, z0, z1, mt, sk='': B.box(min(a * m, b * m), max(a * m, b * m), c, d, z0, z1, mt, sk)
    bx(-23, 23, 0, 48, -1, 9, w, 'bt'); bx(-23, -2.5, -9, 0, -1, 9, w, 'btn'); hiproof(B, -23, 23, 0, 48, 9, roof)
    gx = -12.75 * m; gable(B, gx - 10.25, gx + 10.25, -9, 12, 9, w, roof); gdoor(B, gx, 16, -9); gable(B, 3 * m - 5, 3 * m + 5, -3.5, 10, 10.2, w, roof, .5, .8)
    for c in (-4.2, 4.2): B.limb([(3 * m + c, -3, -1), (3 * m + c, -3, 10.2)], [.45, .4], 'trim_white', 10); B.n[-20:] = [None] * 20
    B.box(3 * m - 5, 3 * m + 5, -3.6, -2.6, 9.4, 10.25, w); B.box(3 * m - 1.6, 3 * m + 1.6, -.12, 0, 0, 7, 'wood_dark', 'nb'); nwin(B, 3 * m, 7.1, 3.2, .01, 0, True)
    nwin(B, 15.5 * m, 2, 6, 4.5, 0, True)
    B.n = [None] * len(B.v); side_windows(B, 23, 0, 48, 3, 4)
    return B.mesh('nb_one' + ('b' if m < 0 else 'a') + roof[-3:])
def side_windows(B, x, y0, y1, z, h):
    D = y1 - y0
    for s in (1, -1):
        for f in (.25, .52, .8):
            y = y0 + D * f; B.box(*((x, x + .12) if s > 0 else (-x - .12, -x)), y - 1.7, y + 1.7, z - .25, z + h + .25, 'trim_white', 'w' if s > 0 else 'e'); B.box(*((x + .1, x + .14) if s > 0 else (-x - .14, -x - .1)), y - 1.45, y + 1.45, z, z + h, 'neighbor_glass', 'w' if s > 0 else 'e')
    for f in (-.6, -.1, .4):                         # rear
        a = f * x; B.box(a - 2, a + 4, y1, y1 + .12, z - .25, z + h + .25, 'trim_white', 's'); B.box(a - 1.75, a + 3.75, y1 + .1, y1 + .14, z, z + h, 'neighbor_glass', 's')
def brick_house():
    """Two-storey brick house with an arched entry, after the one seen over the south fence in rear.jpg."""
    B = Buf(); w = 'neighbor_brick'; rf = 'neighbor_roof'; B.box(-22, 22, 0, 34, -1, 18, w, 'bt'); hiproof(B, -22, 22, 0, 34, 18, rf); B.box(-1, 17, -5, 0, -1, 17, w, 'btn'); gable(B, -1, 17, -5, 14, 17, w, rf, .55)
    nwin(B, 11.5, 11.6, 4.5, 3.4, -5, True); nwin(B, 11.5, 2, 4.5, 5, -5); B.box(-1.5, 8, -8, -5, -1, 10, w, 'btn'); gable(B, -1.5, 8, -8, 0, 10, w, rf, .7, .6)
    nwin(B, 3.25, 0, 5, 6.4, -8, True); 
    A = [(3.25 + 3.1 * cos(pi * i / 12), -8.1, 6.4 + 3.1 * sin(pi * i / 12)) for i in range(13)]; Q = [(3.25 + 3.9 * cos(pi * i / 12), -8.1, 6.4 + 3.9 * sin(pi * i / 12)) for i in range(13)]; B.add(A + Q, [(13 + i, 14 + i, i + 1, i) for i in range(12)], 'neighbor_roof_red')
    for x in (-17, -8): nwin(B, x, 11, 3.4, 4.5, 0); nwin(B, x, 2.5, 3.4, 4.5, 0)
    B.box(-44, -22, 2, 26, -1, 9.5, w, 'bte'); hiproof(B, -44, -21, 2, 26, 9.5, rf); gdoor(B, -33, 16, 2); side_windows(B, 22, 0, 34, 11, 4)
    B.box(-22, 22, -.06, 0, 9.3, 9.9, 'trim_white', 'n'); return B.mesh('nb_brick')
def pave(name, pts, w, mat='driveway'):
    """Neighbour drive: a strip that follows the ground."""
    P = dens(pts, 5, False); V, F = [], []
    for i, p in enumerate(P):
        a, b = Vector(P[max(0, i - 1)]), Vector(P[min(len(P) - 1, i + 1)]); d = (b - a).normalized(); n = Vector((-d.y, d.x))
        for s, dz in ((1, -.3), (1, .05), (-1, .05), (-1, -.3)):
            q = Vector(p) + n * s * w / 2; V.append((*q, max(zg0(*q), zg0(*p)) + dz if road_d(*q) > 9 else zdrive(*q) + dz - .03))
    for i in range(len(P) - 1): F += [(i * 4 + k, i * 4 + k + 1, i * 4 + 5 + k, i * 4 + 4 + k) for k in range(3)]
    o = K.mesh(name, V, F, mat); flip(o); return o
def neighbours():
    A, Bm, C, D = one_storey(), one_storey(mirror=-1), one_storey('neighbor_roof_red'), brick_house(); z0 = -.35
    def put(me, x, y, rot, s=1):
        o = K.link(bpy.data.objects.new('nb_%d_%d' % (x, y), me)); o.location = (x, y, z0); o.rotation_euler = (0, 0, rot); o.scale = (s, 1, 1); T(o, None, SCN)
    # local front is -y. rot turns it: 0 faces the street side (-Y), pi faces +Y, pi/2 faces +X, -pi/2 faces -X
    H = [(D, -34, 50, pi / 2), (Bm, 101, -14, 0), (A, 151, -14, 0), (A, 101, -134, pi), (Bm, 152, -134, pi), (C, 36, -150, pi), (Bm, -38, -122, pi * .72), (A, 272, 20, -pi / 2), (C, 272, -44, -pi / 2), (Bm, 272, -108, -pi / 2), (A, 272, -172, -pi / 2), (C, 12, 154, pi), (A, 72, 160, pi), (Bm, 134, 156, pi), (A, -50, 166, pi), (Bm, 180, 62, pi / 2), (A, 184, -200, pi / 2)]
    for h in H: put(*h)
    p = [pave('d0', [(-9.0, -50.6), (-12.2, -34), (-13.6, -14), (-13.7, 20), (-13.7, 78)], 9.4), pave('d0b', [(-18.35, 17), (-36, 17)], 17)]
    for x, y0, y1 in ((101 + 12.75, -23.4, -53.2), (151 - 12.75, -23.4, -53.2), (101 + 12.75, -124.6, -94.8), (152 - 12.75, -124.6, -94.8), (36 + 12.75, -140.6, -120.1)): p.append(pave('d', [(x, y0), (x, y1)], 17))
    for x, y in ((272, 20 + 12.75), (272, -44 + 12.75), (272, -108 - 12.75), (272, -172 + 12.75)): p.append(pave('d', [(x - 9.4, y), (XS + 33, y)], 17))
    fin(p, 'neighbour_drives', None, 'Neighbouring driveway (scenery)')

# ---------------------------------------------------------------- outside equipment
def condenser():
    X, Y, h, zp = 4.4, 50.5, 1.47, .02; z = zp; o = []; B = Buf(); H = 3.25
    o.append(K.box('pad', X - 1.8, X + 1.8, Y - 1.8, Y + 1.8, -.42, zp, 'driveway', .03)); T(o.pop(), 'cond', 'Concrete pad for the A/C condenser')
    for sx in (-1, 1):
        for sy in (-1, 1): B.box(X + sx * 1.2 - .1, X + sx * 1.2 + .1, Y + sy * 1.2 - .1, Y + sy * 1.2 + .1, z, z + .09, 'plastic_black', 'bt')
    z += .08; o.append(K.box('pan', X - h, X + h, Y - h, Y + h, z, z + .26, 'equip_charcoal', .05)); o.append(K.box('coil', X - h + .2, X + h - .2, Y - h + .2, Y + h - .2, z + .2, z + H - .3, 'plastic_black'))
    # rounded corner posts
    for q in range(4):
        a0 = q * pi / 2; c = Vector((X, Y, 0)) + Vector((cos(a0 + pi / 4), sin(a0 + pi / 4), 0)) * (math.sqrt(2) * (h - .3)); pr = [(.3, -.2)] + [(.3 * cos(t * pi / 12), .3 * sin(t * pi / 12)) for t in range(7)] + [(-.2, .3), (-.2, .24), (.24, -.2)]
        V = [(c.x + u * cos(a0) - v * sin(a0), c.y + u * sin(a0) + v * cos(a0), zz) for zz in (z + .2, z + H - .2) for u, v in pr]; n = len(pr); B.add(V, [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)], 'equip_charcoal', None, True)
        # louvred side: bent blades in front of vertical ribs
        def P(s, d, zz): return (X + (h - d) * cos(a0) - s * sin(a0), Y + (h - d) * sin(a0) + s * cos(a0), zz)
        w = h - .48
        for k in range(15):
            zb = z + .33 + k * .176; V = [P(s, d, zb + dz) for s in (-w, w) for d, dz in ((.13, .14), (.03, .045), (.0, .02), (.02, 0), (.12, .06))]; B.add(V, [(i, i + 1, 6 + i, 5 + i) for i in range(4)], 'equip_charcoal')
        for k in range(23):
            s = -w + .04 + k * (2 * w - .08) / 22; V = [P(s + t, d, zz) for zz in (z + .3, z + H - .25) for t, d in ((-.012, .14), (-.012, .07), (.012, .07), (.012, .14))]; B.add(V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], 'equip_charcoal')
    # top: frame with a round throat, wire guard, fan
    top = z + H; circ = [(X + 1.13 * cos(2 * pi * i / 40), Y + 1.13 * sin(2 * pi * i / 40)) for i in range(40)]; c = .3; sq = []
    for q in range(4): a0 = q * pi / 2; sq += [(X + (h + .03 - c) * (1 if q in (0, 3) else -1) + c * cos(a0 + t * pi / 10), Y + (h + .03 - c) * (1 if q in (0, 1) else -1) + c * sin(a0 + t * pi / 10)) for t in range(6)]
    o.append(K.prism('top', sq, top - .24, top, 'equip_charcoal', .035, [circ]))
    def tor(r, zz, w=.013, n=40, dz=0):
        V, F = [], []
        for i in range(n):
            a = 2 * pi * i / n
            for k in range(3): b = 2 * pi * k / 3 + pi / 2; V.append((X + (r + w * cos(b)) * cos(a), Y + (r + w * cos(b)) * sin(a), zz + w * sin(b)))
        for i in range(n):
            for k in range(3): F.append((i * 3 + k, ((i + 1) % n) * 3 + k, ((i + 1) % n) * 3 + (k + 1) % 3, i * 3 + (k + 1) % 3))
        B.add(V, F, 'equip_charcoal', None, True)
    dome = lambda r: top + .10 - .09 * (r / 1.15) ** 2
    for k in range(13): r = .32 + k * .069; tor(r, dome(r), .012, 24 if r < .6 else 36)
    for k in range(10): a = k * pi / 5; B.limb([(X + r * cos(a), Y + r * sin(a), dome(r) - .018) for r in (.25, .7, 1.16)], [.014] * 3, 'equip_charcoal', 4, False)
    B.n = [None] * len(B.v); o += [K.cyl('hub', X, Y, top + .06, top + .13, .3, 'equip_charcoal', n=24, bevel=.02), K.cyl('motor', X, Y, top - .8, top - .1, .24, 'plastic_black', n=16)]
    for k in range(3):
        a = k * 2 * pi / 3; V, F = [], []
        for i in range(5):
            r = .2 + .85 * i / 4; w = .22 + .09 * i
            for s in (-1, 1): V.append((X + r * cos(a + s * w / max(r, .4) * .8), Y + r * sin(a + s * w / max(r, .4) * .8), top - .42 + s * .1))
        F = [(i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1) for i in range(4)]; B.add(V, F + [f[::-1] for f in F], 'equip_gray')
    o.append(B.obj('condparts', 40)); M = Matrix.Translation((X - h - .012, Y + .1, z + 2.62)) @ Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    o += [K.box('badge', X - h - .03, X - h + .03, Y - .36, Y + .56, z + 2.5, z + 2.74, 'badge_red', .012), text('Goodman', .19, 'label_white', Matrix.Translation((-.021, 0, 0)) @ M)]
    o.append(K.box('dataplate', X - .25, X + .25, Y - h - .008, Y - h + .02, z + .05, z + .2, 'label_white')); fin(o, 'condenser', 'cond', 'A/C condenser (Goodman)')
    # line set, whip, disconnect on the rear wall
    wy = 47.05; o = [K.tube('suction', [(4.0, Y - h + .1, .5), (4.0, 48.4, .42), (3.95, 47.7, .5), (3.9, wy - .02, .62)], .062, 'insulation_black', 8, 1), K.tube('liquid', [(4.25, Y - h + .1, .42), (4.25, 48.4, .34), (4.15, 47.7, .46), (4.08, wy - .02, .6)], .018, 'copper', 6, 1), K.cyl('esc', 3.98, wy + .02, .61, .05, .16, 'plastic_white', axis='Y', n=18)]
    fin(o, 'lineset', 'cond', 'Refrigerant lines to the air handler (route approximate)')
    o = [K.box('disc', 1.0, 1.72, wy - .01, wy + .3, 3.1, 4.05, 'equip_gray', .02), K.box('disclid', .98, 1.74, wy + .29, wy + .34, 3.3, 4.09, 'equip_gray', .02), K.box('hasp', 1.3, 1.42, wy + .33, wy + .38, 3.14, 3.3, 'galvanized', .01), K.tube('whip', [(1.5, wy + .14, 3.12), (1.55, wy + .2, 2.2), (1.9, wy + .5, 1.2), (2.6, 48.5, .75), (3.05, Y - h + .15, .8)], .045, 'plastic_gray', 8, 1)]
    fin(o, 'disconnect', 'cond', 'A/C disconnect switch and whip')
def lathe(B, x, y, prof, m, n=36):
    V, F = [], []; k = len(prof)
    for i in range(n):
        a = 2 * pi * i / n; V += [(x + r * cos(a), y + r * sin(a), z) for r, z in prof]
    for i in range(n): F += [(i * k + j, ((i + 1) % n) * k + j, ((i + 1) % n) * k + j + 1, i * k + j + 1) for j in range(k - 1)]
    B.add(V, F, m, None, True)
def propane():
    """A white cylinder lying along the wall on two feet, with a round lidded dome on top (propane.jpg sees it end on)."""
    X, Y, g = -3.5, 25.0, -.4; R, L, D = 1.25, 5.5, .62; zc = g + .28 + R; B = Buf(); n = 9      # about 30 in. across, 5.7 ft long: a common 120 gallon size
    pr = [(R * sin(pi / 2 * i / n) + .001, -L / 2 + D - D * cos(pi / 2 * i / n)) for i in range(n + 1)]; pr = pr + [(r, -y) for r, y in pr[::-1]]
    lathe(B, 0, 0, pr, 'frame_alu', 44); t = B.obj('tank', 40); t.data.transform(Matrix.Translation((X, Y, zc)) @ Matrix.Rotation(-pi / 2, 4, 'X')); o = [t]
    B = Buf(); zd = zc + R - .06; lathe(B, X, Y, [(.62, zd), (.62, zd + .42), (.64, zd + .43), (.64, zd + .5), (.6, zd + .56), (.4, zd + .68), (.15, zd + .73), (.001, zd + .735)], 'frame_alu', 36); o.append(B.obj('dome', 40))
    o += [K.box('latch', X - .06, X + .06, Y - .7, Y - .6, zd + .3, zd + .52, 'galvanized', .012)] + [K.box('foot', X - .75, X + .75, Y + s * 1.55 - .12, Y + s * 1.55 + .12, g - .1, g + .5, 'equip_gray', .02) for s in (-1, 1)] + [K.box('pad', X - 1.0, X + 1.0, Y + s * 1.55 - .35, Y + s * 1.55 + .35, g - .2, g - .02, 'driveway', .02) for s in (-1, 1)]
    for s in (-1, 1): B = Buf(); lathe(B, 0, 0, [(R + .004, -.02), (R + .012, -.012), (R + .012, .012), (R + .004, .02)], 'frame_alu', 44); q = B.obj('weld', 40); q.data.transform(Matrix.Translation((X, Y + s * (L / 2 - D), zc)) @ Matrix.Rotation(-pi / 2, 4, 'X')); o.append(q)
    fin(o, 'propane', 'propane', 'Propane tank (about 120 gallons by estimate; position approximate)')
    wx = G; yr = Y + 1.4; o = [K.tube('pig', [(X + .45, Y + .1, zd + .2), (X + 1.0, Y + .6, zd + .35), (-1.35, yr, 2.0), (-1.02, yr, 1.75)], .03, 'rubber', 6, 1), K.cyl('reg', -1.0, yr, 1.55, .12, .22, 'equip_gray', axis='X', n=22, bevel=.02), K.cyl('regb', -.94, yr, 1.55, .24, .1, 'equip_gray', axis='X', n=16), K.tube('drop', [(-.95, yr, 1.35), (-.95, yr, -.45)], .042, 'equip_gray', 8), K.box('regbr', wx - .06, wx, yr - .12, yr + .12, 1.3, 1.8, 'galvanized', .01)]
    fin(o, 'propane_reg', 'propane', 'Propane regulator and gas line down into the ground (position approximate)')
    T(K.box('paver', -4.9, -3.5, 30.4, 31.7, -.5, -.33, 'driveway', .03), None, 'Concrete paver in the side yard')
def service():
    x = G; o = []; bx = lambda n, y0, y1, z0, z1, d, m='plastic_white', b=.02: o.append(K.box(n, x - d, x + .01, y0, y1, z0, z1, m, b))
    bx('panel', 8.35, 9.6, 3.45, 6.55, .42); o.append(K.box('lid', x - .45, x - .41, 8.4, 9.55, 3.5, 6.42, 'plastic_white', .012)); o.append(K.box('hood', x - .5, x, 8.31, 9.64, 6.52, 6.6, 'plastic_white', .015)); bx('mbox', 9.64, 10.5, 3.45, 4.95, .4)
    yc, zc = 10.07, 4.3; o += [K.cyl('mring', x - .43, yc, zc, .08, .31, 'galvanized', axis='X', n=32, bevel=.012), K.cyl('mglass', x - .55, yc, zc, .22, .27, 'plastic_almond', axis='X', n=32, bevel=.05), K.cyl('mdial', x - .665, yc, zc, .012, .2, 'label_white', axis='X', n=24), K.box('mlcd', x - .678, x - .66, yc - .11, yc + .11, zc + .02, zc + .11, 'screen_off')]
    o.append(K.tube('riser', [(x - .2, 10.05, 3.47), (x - .2, 10.05, -.5)], .11, 'plastic_white', 10)); o += [K.box(f'st{i}', x - .33, x, 9.9, 10.2, z, z + .07, 'galvanized', .01) for i, z in enumerate((.6, 2.4))]
    fin(o, 'meter', 'service', 'Electric meter and service panel'); o = []
    # communications boxes chained below, with thin cables
    bx('nid0', 8.6, 9.0, 2.55, 3.3, .18, 'equip_gray'); bx('nid1', 8.35, 9.05, 1.35, 2.2, .28); o.append(K.box('nl', x - .31, x - .27, 8.38, 9.02, 1.38, 2.17, 'plastic_white', .015))
    for y, z0, z1, r in ((8.8, 2.55, 2.18, .02), (8.7, 1.4, -.5, .035), (8.85, 3.5, 3.28, .03), (8.5, 6.55, 8.7, .015)): o.append(K.tube('c', [(x - .06, y, z0), (x - .06, y, z1)], r, 'plastic_gray' if r > .03 else 'plastic_white', 6))
    for k in range(5): o.append(K.box('t', x - .2, x - .17, 8.64, 8.96, 2.62 + k * .13, 2.68 + k * .13, 'plastic_white', .006))
    o.append(K.tube('loop', [(x - .05, 8.9, 1.5), (x - .06, 10.5, 1.25), (x - .05, 12.5, 1.65), (x - .05, 14.6, 1.75)], .012, 'plastic_white', 4, 1)); o.append(K.tube('loop2', [(x - .05, 8.9, 1.42), (x - .08, 10.8, .9), (x - .05, 14.6, 1.1)], .012, 'plastic_white', 4, 1))
    o += [K.tube('cd', [(x - .05, 32.8, -.45), (x - .05, 32.8, 8.5)], .035, 'plastic_white', 6)]
    fin(o, 'comms', 'service', 'Cable and phone boxes'); 
    # transformer
    X, Y = -6, -26; z = zg0(X, Y); o = [K.box('tpad', X - 1.7, X + 1.7, Y - 1.7, Y + 1.7, z - .3, z + .18, 'driveway', .03), K.box('tb', X - 1.35, X + 1.35, Y - 1.2, Y + 1.2, z + .18, z + 2.3, 'plastic_green', .04)]
    B = Buf(); a, b, c, d = X - 1.42, X + 1.42, Y - 1.36, Y + 1.27; B.add([(a, c, z + 2.02), (b, c, z + 2.02), (b, d, z + 2.42), (a, d, z + 2.42), (a, c, z + 2.12), (b, c, z + 2.12), (b, d, z + 2.52), (a, d, z + 2.52)], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0)], 'plastic_green'); o.append(B.obj('tlid'))
    o += [K.box('tseam', X - .02, X + .02, Y - 1.215, Y - 1.18, z + .3, z + 2.0, 'plastic_black'), K.box('tlock', X + .1, X + .3, Y - 1.27, Y - 1.19, z + 1.1, z + 1.4, 'galvanized', .01), K.box('twarn', X - .95, X - .45, Y - 1.212, Y - 1.19, z + 1.2, z + 1.75, 'label_yellow'), K.box('tnum', X + .5, X + 1.0, Y - 1.212, Y - 1.19, z + 1.6, z + 1.75, 'label_white')]
    fin(o, 'transformer', 'service', 'Utility transformer (position assumed)')
def reel(name, x, y, z, rot, label):
    """Wall hose reel. Built facing -x with its back on x = 0, then turned by rot and moved."""
    B = Buf(); o = []; n = 40
    def disc(xc, r0, r1, m, t=.05, n=22):
        V = [(xx, r * cos(2 * pi * i / n), r * sin(2 * pi * i / n)) for i in range(n) for xx, r in ((xc - t / 2, r0), (xc - t / 2, r1), (xc + t / 2, r1), (xc + t / 2, r0))]; B.add(V, [(i * 4 + k, i * 4 + (k + 1) % 4, ((i + 1) % n) * 4 + (k + 1) % 4, ((i + 1) % n) * 4 + k) for i in range(n) for k in range(4)], m, None, True)
    for xc in (-.98, -.22): disc(xc, .74, .88, 'equip_gray', .07); disc(xc, .22, .32, 'equip_gray', .06)
    for k in range(10):                               # swirled spokes, as in the photo
        a = k * pi / 5; P = [(a + .0, .3), (a + .3, .46), (a + .42, .62), (a + .36, .78)]
        for xc in (-.98, -.22):
            V = [(xc + dx, r * cos(t + s * w / r), r * sin(t + s * w / r)) for (t, r), w in zip(P, (.05, .075, .07, .05)) for dx in (-.02, .02) for s in (-1, 1)]; B.add(V, [f for i in range(3) for f in ((i * 4, i * 4 + 1, i * 4 + 5, i * 4 + 4), (i * 4 + 3, i * 4 + 2, i * 4 + 6, i * 4 + 7), (i * 4, i * 4 + 2, i * 4 + 6, i * 4 + 4), (i * 4 + 1, i * 4 + 3, i * 4 + 7, i * 4 + 5))], 'equip_gray')
    for k in range(5):                                # hose wraps
        for q in range(2):
            V, F = [], []; xc = -.86 + k * .13 + q * .06; rr = .5 + q * .1; m = 14
            for i in range(m):
                a = 2 * pi * i / m; V += [(xc + .055 * cos(b * pi / 2.5), (rr + .055 * sin(b * pi / 2.5)) * cos(a), (rr + .055 * sin(b * pi / 2.5)) * sin(a)) for b in range(5)]
            F = [(i * 5 + b, i * 5 + (b + 1) % 5, ((i + 1) % m) * 5 + (b + 1) % 5, ((i + 1) % m) * 5 + b) for i in range(m) for b in range(5)]; B.add(V, F, 'hose_green', None, True)
    rl = B.obj('rl', 40); bm = bmesh.new(); bm.from_mesh(rl.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(rl.data); bm.free()
    o = [rl, K.cyl('ax', -.6, 0, 0, 1.0, .2, 'plastic_black', axis='X', n=14), K.cyl('hubc', -1.03, 0, 0, .08, .16, 'plastic_black', axis='X', n=20, bevel=.02), K.box('mount', -.14, 0, -.35, .35, -.5, .5, 'equip_gray', .03), K.tube('arm', [(-1.05, 0, 0), (-1.12, .0, .0), (-1.12, .38, .3), (-1.3, .38, .3)], .03, 'plastic_black', 6)]
    o += [K.tube('tail', [(-.6, -.45, -.4), (-.5, -.52, -1.2), (-.42, -.6, -2.2), (-.5, -.35, -3.1), (-.55, .3, -3.45), (-.4, .9, -3.5)], .042, 'rubber', 8, 1), K.tube('lead', [(-.6, .25, -.55), (-.5, .22, -1.1), (-.35, .2, -1.65)], .035, 'hose_green', 8, 1), K.box('nozzle', -.42, -.3, .1, .32, -1.95, -1.6, 'plastic_black', .02)]
    q = K.join(o, name); q.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z')); T(q, None, label); return q
def small():
    reel('reel_south', G, 1.3, 3.15, 0, 'Hose reel'); reel('reel_rear', 54.4, 51.65, 1.75, -pi / 2, 'Hose reel at the rear wall (position approximate)')
    for n, (x, y, z, r) in dict(s=(G, 2.9, 2.0, 0), n=(59.75, 31, 1.3, pi)).items():
        o = [K.cyl('p', -.12, 0, 0, .26, .035, 'brass', axis='X', n=12), K.cyl('fl', -.02, 0, 0, .04, .12, 'plastic_white', axis='X', n=16), K.cyl('bd', -.25, 0, -.1, .06, .055, 'brass', n=12), K.tube('spout', [(-.25, 0, 0), (-.36, 0, -.05), (-.38, 0, -.17)], .045, 'brass', 8, 1), K.cyl('stem', -.24, 0, .03, .14, .016, 'brass', n=8), K.cyl('wheel', -.24, 0, .13, .155, .1, 'badge_red', n=10, bevel=.006)]
        q = K.join(o, 'bib_' + n); q.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(r, 4, 'Z')); T(q, 'pex', 'Hose bib, ' + ('south wall' if n == 's' else 'north wall (position approximate)'))
    # river rock over the gravel bed, thinned where equipment stands
    B = Buf(); r = random.Random(8); k = 0
    while k < 200:
        x, y = r.uniform(-2.2, 13), 47.1 + r.random() ** 1.3 * 5.6
        if not inp(x, y, GRAVEL) or any(a < x < b and c < y < d for a, b, c, d in ((2.4, 10.5, 48.4, 52.5), (-2.1, .7, 49.1, 52.7), (10.5, 13.7, 49.4, 53.1))): continue
        s = r.uniform(.07, .17); B.ico((x, y, -.36 + s * .3), (s, s * r.uniform(.6, 1), s * .55), r.choice(('stone_gray', 'stone_gray', 'stone_gray', 'coping')), 1, .12, r); k += 1
    T(B.obj('stones'), None, 'River rock at the equipment')

def build(kit):
    global K; K = kit; old = set(bpy.data.objects)
    ground(); street(); concrete(); fence(); planting(); condenser(); propane(); service(); small(); neighbours(); scenery_trees()
    LV = {'leaf_green', 'leaf_dark', 'leaf_olive', 'palm_frond', 'moss_dry', 'hedge', 'leaf_far', 'leaf_far_shade', 'leaf_far_light'}
    for o in set(bpy.data.objects) - old:
        if o.type == 'MESH' and any(m and m.name in LV for m in o.data.materials): o['foliage'] = 1      # viewer: shade both sides
    me = {}; tot = 0
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.get('g') == 'site' and o.users_collection:
            t = sum(len(p.vertices) - 2 for p in o.data.polygons); tot += t; me[o.data.name] = me.get(o.data.name, 0) + t
    if os.environ.get('SITE_STATS'): print(sorted(me.items(), key=lambda a: -a[1])[:26], tot)
