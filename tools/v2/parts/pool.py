"""Pool, spa, deck, lanai, screen cage, pool equipment, outdoor furniture.
Positions were solved from three video frames together (rear, chimney, equipment: shared camera fit against the known windows and doors),
good to about 1 ft. They move the pool and spa north of the v1 guess: the steps and handrail stand in front of the primary bay, and the
round spa sits beside them on the west. The spa stands only a few inches above the deck, on its pool side."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
K = None
rad = math.radians

# ---------- measured layout ----------
DECK = -0.08; GRADE = -0.4
XN, XS, YE, YW = 49.9, 13.3, 57.95, 76.8         # cage: north wall, south wall, face of the house gutter, west wall
FOOTPRINT = [(XS - .28, 47.05), (XS - .28, YW + .28), (XN + .28, YW + .28), (XN + .28, 51.65)]    # outer edge of the slab, for site.py
EAVE, TOP = 8.85, 11.85                           # cage eave beam top, flat roof
FX0, FX1, FY0, FY1 = 18.9, 44.9, 64.4, 70.4      # flat part of the mansard
RAFT = (21.2, 28.6, 35.9, 42.9)
NPOST, SPOST = (58.05, 64.4, 70.4, YW), (58.05, 64.8, 70.6, YW)
CEIL, BEAM = 8.3, 7.72
SPA, SR = (43.3, 70.7), 2.6                      # spa centre, inside radius
SPA_OUT = 3.4                                    # outside of spa coping
W_POOL, W_SPA = -0.42, -0.2
# water edge of the pool, counterclockwise from the west side of the spa to its north-east side
EDGE = [(39.4, 74.3), (26, 74.3), (23.4, 71.8), (23.1, 68.3), (28.4, 62.3), (31.1, 62.3), (32, 63), (36.2, 63.8), (42.3, 63.8), (44, 61.7), (46.6, 63.7), (45.4, 66.1), (43.4, 66.5)]

# ---------- small 2D helpers ----------
def offset(path, d):
    """Offset an open path to the right of travel, mitred. Both ends run on towards the spa centre."""
    P = [Vector(SPA)] + [Vector(p) for p in path] + [Vector(SPA)]; out = []
    for i in range(1, len(P) - 1):
        a, b = (P[i] - P[i - 1]).normalized(), (P[i + 1] - P[i]).normalized()
        ra, rb = Vector((a.y, -a.x)), Vector((b.y, -b.x)); m = (ra + rb).normalized(); out.append(P[i] + m * d / max(.35, m.dot(ra)))
    return out
def hit(p, q, r):
    """Where the segment p->q first meets the circle r around the spa."""
    c = Vector(SPA); d = q - p; f = p - c; A, B, C = d.dot(d), 2 * f.dot(d), f.dot(f) - r * r
    return p + d * ((-B - math.sqrt(B * B - 4 * A * C)) / (2 * A))
def spa_ends(d, r):
    """Offset path with its two ends trimmed on the spa circle of radius r."""
    o = offset(EDGE, d); c = Vector(SPA)
    a = hit(o[0], o[0] + (c - Vector(EDGE[0])), r); b = hit(o[-1], o[-1] + (c - Vector(EDGE[-1])), r)
    return [a] + o + [b]
def ang(p): return math.atan2(p[1] - SPA[1], p[0] - SPA[0])
def arc(a0, a1, r, n):
    return [Vector((SPA[0] + r * math.cos(a0 + (a1 - a0) * i / n), SPA[1] + r * math.sin(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def pool_poly(d=0, r=SPA_OUT - .06, n=18):
    """Pool outline (CCW) with the spa wall biting into it."""
    p = spa_ends(-d, r + d); a, b = ang(p[-1]), ang(p[0])       # from the north-east junction round the pool side to the west junction
    while b < a: b += 2 * math.pi
    while b - a > 2 * math.pi: b -= 2 * math.pi
    # pool side is the arc that passes through 207 degrees
    t = rad(207)
    while t < a: t += 2 * math.pi
    if t > b: b -= 2 * math.pi
    return p + arc(a, b, r + d, n)[1:-1]
def pool_side():
    p = spa_ends(0, SPA_OUT - .06); a, b = ang(p[-1]) % (2 * math.pi), ang(p[0]) % (2 * math.pi)
    return min(a, b), max(a, b)                                  # radians, contains 207 deg

# ---------- mesh helpers ----------
def bm_obj(name, bm, mat, sharp=35, uv=True, smooth=True):
    o = K.from_bm(name, bm, mat, uv=uv, smooth=smooth)
    if smooth: o.data.set_sharp_from_angle(angle=rad(sharp))
    return o
def loft(name, rings, mat, closed=True, flip=False, sharp=30, vtop=None):
    """Skin between rings of equal length. UV in feet: along the first ring, and down the skin."""
    n = len(rings[0]); bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); R = [[bm.verts.new(tuple(v)) for v in r] for r in rings]
    u = [0]
    for i in range(n): u.append(u[-1] + (Vector(rings[0][(i + 1) % n]) - Vector(rings[0][i])).length)
    v = [0]
    for k in range(1, len(rings)): v.append(v[-1] + (Vector(rings[k][0]) - Vector(rings[k - 1][0])).length)
    for k in range(len(rings) - 1):
        for i in range(n if closed else n - 1):
            j = (i + 1) % n; q = [(R[k][i], u[i], -v[k]), (R[k][j], u[i + 1], -v[k]), (R[k + 1][j], u[i + 1], -v[k + 1]), (R[k + 1][i], u[i], -v[k + 1])]
            if flip: q.reverse()
            try: f = bm.faces.new([a[0] for a in q])
            except ValueError: continue
            for l, a in zip(f.loops, q): l[uvl].uv = (a[1], a[2] + (vtop or 0))
    return bm_obj(name, bm, mat, sharp, uv=False)
def fill(name, loops, z, mat, cuts=(), gap=.03, skirt=0, slope=None, breaks=()):
    """Flat face with holes, optionally sawn into panels (cuts: ('x'|'y', position)), with short sides down."""
    from mathutils.geometry import tessellate_polygon
    L = [[Vector((p[0], p[1], 0)) for p in q] for q in loops]; flat = [p for q in L for p in q]
    bm = bmesh.new(); vs = [bm.verts.new((p.x, p.y, z)) for p in flat]
    for t in tessellate_polygon(L):
        try: bm.faces.new([vs[i] for i in t])
        except ValueError: pass
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z < 0: f.normal_flip()
    bmesh.ops.dissolve_limit(bm, angle_limit=.001, verts=bm.verts, edges=bm.edges)
    def cut(ax, p): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5, plane_co=(p, p, 0), plane_no=(1, 0, 0) if ax == 'x' else (0, 1, 0))
    for ax, p in breaks: cut(ax, p)
    for ax, p in cuts:
        cut(ax, p - gap / 2); cut(ax, p + gap / 2); i = 0 if ax == 'x' else 1
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.calc_center_median()[i] - p) < gap / 2], context='FACES')
    if skirt:
        es = [e for e in bm.edges if e.is_boundary]; r = bmesh.ops.extrude_edge_only(bm, edges=es)
        for v in r['geom']:
            if isinstance(v, bmesh.types.BMVert): v.co.z -= skirt
        bm.normal_update()
        # sides must face away from their panel: compare with the neighbouring top face
        for e in es:
            top = next((f for f in e.link_faces if abs(f.normal.z) > .9), None); s = next((f for f in e.link_faces if abs(f.normal.z) < .5), None)
            if top and s and s.normal.dot(e.verts[0].co.lerp(e.verts[1].co, .5) - top.calc_center_median()) < 0 and len(top.verts) < 5: s.normal_flip()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if sum(f.normal.z * f.calc_area() for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    if slope:
        for v in bm.verts: v.co.z = slope(v.co.x)
    if len(L) > 1 or slope: bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return bm_obj(name, bm, mat, 20)
def bar(name, a, b, w, h, mat='cage_white', up=(0, 0, 1), bevel=.006):
    """Extrusion w wide, h deep between two points. Depth runs along `up`."""
    a, b = Vector(a), Vector(b); d = (b - a); L = d.length; d.normalize(); u = Vector(up); u = (u - d * u.dot(d)).normalized(); s = d.cross(u)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x * w, v.co.y * h, v.co.z * L))
    if bevel: K.bevel_bm(bm, bevel, 1)
    M = Matrix((s, u, d)).transposed().to_4x4(); M.translation = (a + b) / 2
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    if M.determinant() < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return bm_obj(name, bm, mat)
def drop(o, test):
    """Delete faces nobody can see."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if test(f)], context='FACES'); bm.to_mesh(o.data); bm.free(); return o
def lathe(name, x, y, prof, mat, n=28, sharp=35):
    """Turned shape from (r, z) pairs, bottom to top."""
    return loft(name, [[(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), z) for i in range(n)] for r, z in prof], mat, flip=False, sharp=sharp)
def rounded(pts, r, n=4):
    """Round the inside corners of a 3D polyline, like pipe elbows."""
    P = [Vector(p) for p in pts]; out = [P[0]]
    for i in range(1, len(P) - 1):
        a, b = P[i - 1] - P[i], P[i + 1] - P[i]; k = min(r, a.length * .49, b.length * .49); s, e = P[i] + a.normalized() * k, P[i] + b.normalized() * k
        for j in range(n + 1): t = j / n; out.append(s * (1 - t) ** 2 + P[i] * 2 * t * (1 - t) + e * t * t)
    return out + [P[-1]]
def pipe(name, pts, r, mat, bend=.12, res=8, n=4): return K.tube(name, rounded(pts, bend, n), r, mat, res=res)

# ---------- pool ----------
def floor_h(x):
    t = min(1, max(0, (37 - x) / 10)); return -3.9 - 1.5 * t
def pool():
    zt, zb = DECK - .06, DECK - .56
    out0 = pool_poly(0); n = len(out0)
    ring = lambda d, z: [(p.x, p.y, z(p.x) if callable(z) else z) for p in pool_poly(d)]
    # waterline tile stands 1/4 in. proud of the plaster
    t = loft('pool_tile_band', [ring(.02, zt), ring(.02, zb), ring(0, zb - .005)], 'pool_tile', vtop=0)
    K.tag(t, 'pool', 'Waterline tile, dark blue', 'site')
    R = .55; rings = [ring(0, zb - .004)] + [ring(R * (1 - math.cos(rad(a))), lambda x, a=a: floor_h(x) + R * (1 - math.sin(rad(a)))) for a in (0, 22, 45, 68, 90)]
    shell = [loft('pool_wall', rings, 'pool_plaster', sharp=25)]
    fl = pool_poly(R)
    shell.append(fill('pool_floor', [fl], 0, 'pool_plaster', slope=floor_h, breaks=[('x', x) for x in (27, 29.5, 32, 34.5, 37)]))
    # steps in the north-east alcove, parallel to its edge
    A, B = Vector(EDGE[10]), Vector(EDGE[9]); e = (B - A).normalized(); inn = Vector((e.y, -e.x)); inn = inn if inn.dot(Vector(SPA) - A) > 0 else -inn
    for k in range(3):
        z = W_POOL - .62 - .68 * k; q = clip([p.copy() for p in out0], A + inn * (1.05 * (k + 1)), inn, A)
        st = K.prism('step', [(p.x, p.y) for p in q], -4.2, z, 'pool_plaster', bevel=.04)
        shell.append(drop(st, lambda f: f.normal.z < -.5))
    K.tag(K.join(shell, 'pool_shell'), 'pool', 'Concrete pool shell, about 11 x 19 ft plus the step alcove (depth estimated)', 'site')
    # fittings
    fit = [K.cyl('drain', 28, 68.4, floor_h(28) - .02, floor_h(28) + .05, .42, 'plastic_white', bevel=.02, n=28)]
    for i in range(6): fit.append(K.box('slot', 27.72, 28.28, 68.14 + i * .1, 68.17 + i * .1, floor_h(28) + .045, floor_h(28) + .053, 'plastic_gray'))
    K.tag(K.join(fit, 'pool_drain'), 'pool', 'Main drain (position estimated)', 'site')
    def wallfit(p, q, t, z, inside=0.0):
        P = Vector(p).lerp(Vector(q), t); d = (Vector(q) - Vector(p)).normalized(); nrm = Vector((-d.y, d.x)); o = []
        for r, dep, m in ((.13, .03, 'plastic_white'), (.075, .055, 'plastic_white'), (.035, .058, 'plastic_black')):
            c = K.cyl('ret', 0, 0, 0, dep, r, m, n=20, bevel=.008 if r > .05 else 0); c.data.transform(Matrix.Translation((P.x, P.y, z)) @ Vector((nrm.x, nrm.y, 0)).to_track_quat('Z', 'Y').to_matrix().to_4x4()); o.append(c)
        return o
    r = wallfit(EDGE[1], EDGE[2], .5, -1.45) + wallfit(EDGE[7], EDGE[8], .45, -1.45) + wallfit(EDGE[0], EDGE[1], .15, -1.45)
    K.tag(K.join(r, 'pool_returns'), 'poolpipe', 'Return fittings (positions approximate)', 'site')
    # skimmer: mouth in the tile band and lid in the deck
    g, h = Vector(EDGE[3]), Vector(EDGE[4]); m = g.lerp(h, .55); d = (h - g).normalized(); o = Vector((d.y, -d.x)); a = math.atan2(d.y, d.x)
    mouth = K.box('mouth', -.36, .36, -.05, 0, zb - .02, zt - .1, 'plastic_black'); fr = [K.box('mf', x0, x1, -.02, .015, z0, z1, 'plastic_white', bevel=.006) for x0, x1, z0, z1 in ((-.42, .42, zb - .08, zb - .02), (-.42, -.36, zb - .02, zt), (.36, .42, zb - .02, zt), (-.36, .36, zt - .1, zt))]
    w = K.join([mouth] + fr, 'skimmer_mouth'); w.data.transform(Matrix.Translation((m.x - o.x * .035, m.y - o.y * .035, 0)) @ Matrix.Rotation(a, 4, 'Z')); K.tag(w, 'poolpipe', 'Skimmer mouth (position approximate)', 'site')
    c = m + o * 1.65; L = [K.cyl('lid', c.x, c.y, DECK - .02, DECK + .012, .46, 'plastic_white', n=36, bevel=.008), K.cyl('lid2', c.x, c.y, DECK, DECK + .02, .39, 'plastic_almond', n=36, bevel=.006)]
    L += [K.cyl('f', c.x + s * .2, c.y, DECK, DECK + .024, .04, 'plastic_gray', n=12) for s in (-1, 1)]
    K.tag(K.join(L, 'skimmer_lid'), 'poolpipe', 'Skimmer lid (position approximate)', 'site')
    wa = fill('pool_water', [pool_poly(.021)], W_POOL, 'water'); K.tag(wa, 'pool', 'Pool water', 'site', water=1)
    # coping: bullnose overhanging the water, cast in pieces
    prof = bullnose(.98); path = spa_ends(0, SPA_OUT + .02); objs = []
    for i in range(len(path) - 1): objs += coping_run(path, i, prof)
    K.tag(K.join(objs, 'pool_coping'), 'pool', 'Bullnose coping', 'site')
def clip(poly, p0, nrm, a):
    """Keep the part of a polygon on the near side of the line through p0 (normal nrm), limited to the alcove."""
    lim = lambda p: (p - p0).dot(nrm); out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]; u, v = lim(p), lim(q)
        if u <= 0: out.append(p)
        if (u < 0) != (v < 0) and abs(u - v) > 1e-9: out.append(p.lerp(q, u / (u - v)))
    # the alcove is the piece around a: drop anything far away
    return [p for p in out if (p - a).length < 5.2]
def bullnose(w, z=DECK, t=.17, lip=.07):
    n = 7; r = t / 2
    return [(-lip + r - r * math.sin(math.pi * i / n), z - t + r - r * math.cos(math.pi * i / n) + .006) for i in range(n + 1)] + [(w, z + .006), (w, z - .06)]
def coping_run(path, i, prof, joint=2.6, gap=.014):
    """One straight side, mitred at both ends and split into stones."""
    P = [Vector(p) for p in path]; n = len(P); a, b = P[i], P[i + 1]; d = (b - a).normalized(); r = Vector((d.y, -d.x)); L = (b - a).length
    def ext(j, end):       # how far the mitre runs per foot of offset
        if j < 0 or j >= n - 1: return 0
        q = (P[j + 1] - P[j]).normalized(); c = d.cross(q) if end else q.cross(d); k = 1 + d.dot(q); return c / k * (1 if end else -1)
    e0, e1 = ext(i - 1, 0), ext(i + 1, 1); m = max(1, round(L / joint)); out = []
    for s in range(m):
        V = []
        for t, e, g in ((s / m, e0 if s == 0 else 0, gap / 2), ((s + 1) / m, e1 if s == m - 1 else 0, -gap / 2)):
            for o, z in prof:
                p = a + d * (L * t + e * o + g) + r * o
                if (i == 0 and t == 0) or (i == n - 2 and t == 1):      # end stones are cut to the round spa coping
                    f = p - Vector(SPA); q = f.dot(d); R = SPA_OUT + .008; D = q * q - f.dot(f) + R * R
                    if D > 0: p = p + d * ((-q + math.sqrt(D)) if t == 0 else (-q - math.sqrt(D)))
                V.append((p.x, p.y, z))
        k = len(prof); F = [(j, j + 1, k + j + 1, k + j) for j in range(k - 1)] + [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))]
        me = bmesh.new(); vs = [me.verts.new(v) for v in V]
        for f in F: me.faces.new([vs[q] for q in f])
        bmesh.ops.recalc_face_normals(me, faces=me.faces)
        up = [f for f in me.faces if abs(f.normal.z) > .99 and f.calc_area() > .05]
        if up and up[0].normal.z < 0: bmesh.ops.reverse_faces(me, faces=me.faces)
        ob = bm_obj('cp', me, 'coping', 40); out.append(ob)
    return out

# ---------- spa ----------
def spa():
    a0, a1 = pool_side(); mid = rad(207); gp = rad(16); zt, zb = DECK - .02, DECK - .5; N = 72; rise = .22
    circ = lambda r, z: [(SPA[0] + r * math.cos(2 * math.pi * i / N), SPA[1] + r * math.sin(2 * math.pi * i / N), z(2 * math.pi * i / N) if callable(z) else z) for i in range(N)]
    up = lambda a: a0 < a < a1 and abs(a - mid) > gp
    # inside tile band, taller under the raised coping
    top = lambda a: DECK + rise - .1 if up(a) else (DECK - .07 if abs(a - mid) > gp else DECK - .06)
    b = loft('spa_tile', [circ(SR - .02, top), circ(SR - .02, zb), circ(SR, zb - .005)], 'pool_tile'); K.tag(b, 'pool', 'Spa waterline tile', 'site')
    s = [loft('spa_wall', [circ(SR, zb - .004), circ(SR, -1.75), circ(SR - .1, -1.92), circ(1.5, -1.95), circ(1.42, -1.99), circ(1.4, -2.06), circ(1.4, -3.3), circ(1.25, -3.46), circ(.02, -3.48)], 'pool_plaster', sharp=50)]
    K.tag(K.join(s, 'spa_shell'), 'pool', 'Spa shell with bench seat', 'site')
    # outside wall towards the pool: tile above the water, plaster below
    pa = arc(a0, a1, SPA_OUT - .08, 30); q = lambda dr, z: [(SPA[0] + (SPA_OUT - .08 + dr) * math.cos(ang(p)), SPA[1] + (SPA_OUT - .08 + dr) * math.sin(ang(p)), z(ang(p) % (2 * math.pi)) if callable(z) else z) for p in pa]
    o = loft('spa_face', [q(.05, lambda a: DECK + rise - .1 if up(a) else DECK - .12), q(.05, DECK - .56)], 'pool_tile', closed=False, flip=True); K.tag(o, 'pool', 'Raised spa wall, tiled', 'site')
    # coping: level with the deck on the land side, raised on the pool side, open at the spillway
    def ring(a, b, z, h, n, name, lip=.06):
        pr = [(SR - lip, z - h + .05), (SR - lip - .02, z - h / 2), (SR - lip, z - .05), (SR - lip + .05, z), (SPA_OUT - .05, z), (SPA_OUT, z - .05), (SPA_OUT, z - h)]
        pts = [[(SPA[0] + r * math.cos(a + (b - a) * i / n), SPA[1] + r * math.sin(a + (b - a) * i / n), zz) for i in range(n + 1)] for r, zz in pr]
        ob = loft(name, pts, 'coping', closed=False, flip=False, sharp=50); bm = bmesh.new(); bm.from_mesh(ob.data); m = n + 1
        bm.verts.ensure_lookup_table()
        for e, f in ((0, 0), (n, 1)):
            vs = [bm.verts[k * m + e] for k in range(len(pr))]; bm.faces.new(vs if f else vs[::-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        t = max(bm.faces, key=lambda f: f.calc_area() * abs(f.normal.z))
        if t.normal.z < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.to_mesh(ob.data); bm.free(); return ob
    c = []; g = .004
    def split(a, b, z, h, k):
        for i in range(k): c.append(ring(a + (b - a) * i / k + g, a + (b - a) * (i + 1) / k - g, z, h, max(4, int((b - a) / k / .09)), 'sc'))
    split(a1, a0 + 2 * math.pi, DECK + .006, .16, 5); split(a0, mid - gp, DECK + rise, rise + .1, 2); split(mid + gp, a1, DECK + rise, rise + .1, 2); split(mid - gp, mid + gp, DECK - .06, .16, 1)
    K.tag(K.join(c, 'spa_coping'), 'pool', 'Spa coping, raised a few inches on the pool side, with spillway', 'site')
    w = fill('spa_water', [circ(SR - .021, 0)], W_SPA, 'water'); K.tag(w, 'pool', 'Spa water', 'site', water=1)
    f = [K.cyl('sd', SPA[0], SPA[1], -3.5, -3.42, .33, 'plastic_white', n=24, bevel=.02)]
    for a in (20, 75, 130, 290, 340):
        P = Vector((SPA[0] + (SR - .02) * math.cos(rad(a)), SPA[1] + (SR - .02) * math.sin(rad(a)), -1.25)); d = Vector((-math.cos(rad(a)), -math.sin(rad(a)), 0))
        for r, l, m in ((.13, .04, 'plastic_white'), (.06, .06, 'plastic_gray')):
            j = K.cyl('jet', 0, 0, 0, l, r, m, n=18, bevel=.008); j.data.transform(Matrix.Translation(P) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()); f.append(j)
    K.tag(K.join(f, 'spa_fittings'), 'poolpipe', 'Spa drain and jets (positions approximate)', 'site')

# ---------- deck ----------
def house_line():
    """Outside face of the rear block walls, south to north."""
    return [(XS - .25, 47.05), (36.55, 47.05), (36.55, 49.92), (38.3, 52.65), (45.25, 52.65), (45.25, 48.6), (46.6, 47.05), (49.35, 47.05), (49.35, 51.65), (50.15, 51.65)]
def deck():
    a = pool_side(); hole = spa_ends(.97, SPA_OUT - .01); s, e = ang(hole[-1]), ang(hole[0])     # land side of the spa: from the north-east junction clockwise
    while e > s: e -= 2 * math.pi
    t = rad(207) - 2 * math.pi
    if e < t < s or e < t + 2 * math.pi < s: e += 2 * math.pi
    hole = hole + arc(s, e, SPA_OUT - .01, 30)[1:-1]
    x0, x1, yl = XS - .28, XN + .28, YW + .28; jx = [21.2, 28.6, 35.9, 42.9]
    d = fill('pool_deck_slab', [[(x0, 57.3), (x1, 57.3), (x1, yl), (x0, yl)], hole], DECK, 'pool_deck', cuts=[('x', x) for x in jx] + [('y', 66.9)], skirt=.07)
    base = fill('deck_base', [[(x0 + .01, 47.1), (x1 - .01, 57), (x1 - .01, yl - .01), (x0 + .01, yl - .01)], hole], DECK - .06, 'driveway')
    # footing seen from the lawn
    ed = K.sweep('deck_edge', [(x0, 47.1, 0), (x0, yl, 0), (x1, yl, 0), (x1, 51.7, 0)], [(0, DECK - .065), (-.0, GRADE - .25), (.06, GRADE - .25), (.06, DECK - .2), (.04, DECK - .16)], 'driveway')
    K.tag(d, 'deck', 'Pool deck, textured and painted concrete', 'site'); K.tag(K.join([base, ed], 'deck_footing'), 'deck', 'Deck slab edge', 'site')
    l = fill('lanai_slab', [house_line()[::-1] + [(x0, 47.05), (x0, 57.27), (x1, 57.27), (x1, 51.65)]], DECK, 'pool_deck', cuts=[('x', x) for x in jx], skirt=.07)
    K.tag(l, 'deck', 'Lanai slab', 'shell')
    p = K.box('side_pad', 10.7, 13.5, 49.6, 53, GRADE - .1, -.22, 'driveway', bevel=.02); K.tag(p, 'deck', 'Concrete step pad at the south screen door', 'site')
def planter():
    x0, x1, y0, y1, h = 26.6, 36.3, 74.19, YW - .25, .95; W = []
    for a, b, c, d in ((x0, x1, y0, y0 + .5), (x0, x1, y1 - .35, y1), (x0, x0 + .45, y0 + .5, y1 - .35), (x1 - .45, x1, y0 + .5, y1 - .35)): W.append(drop(K.box('pw', a, b, c, d, -.6 if c == y0 else DECK, h - .16, 'stucco_white'), lambda f: abs(f.normal.z) > .9))
    W.append(K.sweep('pcap', [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], [(-.55, h - .16), (-.55, h), (.02, h), (.06, h - .05), (.06, h - .12), (.02, h - .16)], 'coping', cyclic=True))
    K.tag(K.join(W, 'planter_wall'), 'pool', 'Raised planter at the pool edge (size approximate)', 'site')
    t = loft('planter_tile', [[(x1 + .012, y0 + .5, z), (x1 + .012, y0 - .012, z), (x0 - .012, y0 - .012, z), (x0 - .012, y0 + .5, z)] for z in (h - .17, -.56)], 'pool_tile', closed=False)
    t.data.flip_normals(); fixn(t, Vector(((x0 + x1) / 2, y0 + 1, .3))); K.tag(t, 'pool', 'Planter tile face', 'site')
    s = K.mesh('planter_soil', [(x0 + .4, y0 + .4, h - .2), (x1 - .4, y0 + .4, h - .2), (x1 - .4, y1 - .3, h - .2), (x0 + .4, y1 - .3, h - .2)], [(0, 1, 2, 3)], 'mulch'); K.tag(s, 'pool', 'Planter bed (size approximate)', 'site')
    random.seed(4); base = palm_clump(); base.location = (34.6, 75.35, h - .25); K.tag(base, None, 'Planter palm', 'site')
    for x, sc, r in ((31.4, .8, 1.2), (28.3, .95, 2.6)):
        o = base.copy(); o.location = (x, 75.35, h - .25); o.scale = (sc,) * 3; o.rotation_euler = (0, 0, r); K.link(o)
def fixn(o, inside):
    """Make an open skin face away from a point inside it."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
    for f in bm.faces:
        if f.normal.dot(f.calc_center_median() - inside) < 0: f.normal_flip()
    bm.to_mesh(o.data); bm.free()
def palm_clump():
    bm = bmesh.new()
    for k in range(17):
        az = k * 2.4 + random.uniform(-.2, .2); el = random.uniform(.35, 1.25); L = random.uniform(1.7, 2.4); d = Vector((math.cos(az), math.sin(az), 0)); s = Vector((-d.y, d.x, 0)); P = []
        for i in range(12):
            t = i / 11; P.append(d * (L * t * math.cos(el * (1 - .45 * t))) + Vector((0, 0, .35 + L * (math.sin(el) * t - .55 * t * t))))
        for i in range(11):
            w = .018 * (1 - i / 12); bm.faces.new([bm.verts.new(p) for p in (P[i] - s * w, P[i] + s * w, P[i + 1] + s * w, P[i + 1] - s * w)])
            if i < 2: continue
            for g in (0, .5):
                p = P[i].lerp(P[i + 1], g); q = (P[i + 1] - P[i]).normalized(); l = .62 * math.sin(math.pi * (.12 + .8 * (i + g) / 11.5))
                for sd in (-1, 1):
                    tip = p + (s * sd * .85 + q * .6).normalized() * l + Vector((0, 0, -.12 * l)); bm.faces.new([bm.verts.new(v) for v in (p - q * .025, p + (tip - p) * .4 + q * .03, tip, p + (tip - p) * .4 - q * .03)])
    st = bmesh.new(); bmesh.ops.create_cone(st, cap_ends=False, segments=10, radius1=.22, radius2=.15, depth=.55); bmesh.ops.translate(st, vec=(0, 0, .22), verts=st.verts)
    return K.join([bm_obj('planter_palm', bm, 'palm_frond', 60), bm_obj('ptrunk', st, 'bark_palm')], 'planter_palm')
def handrail():
    A = Vector((46.2, 61.35)); d = Vector((-.7, .71)).normalized(); f = lambda t, z: (A.x + d.x * t, A.y + d.y * t, z)
    pts = rounded([f(0, DECK), f(.02, 2.42), f(.55, 2.5), f(3.75, 1.35), f(3.9, .78), f(3.3, .4), f(.95, .42), f(.72, DECK)], .32, 6)
    r = [K.tube('rail', pts, .0785, 'steel_brushed', res=10)]
    for t in (0, .72): p = f(t, 0); r.append(lathe('esc', p[0], p[1], [(.21, DECK), (.2, DECK + .025), (.11, DECK + .06), (.08, DECK + .065)], 'steel_brushed', 24))
    K.tag(K.join(r, 'pool_handrail'), 'pool', 'Handrail at the pool steps', 'site')

# ---------- lanai ----------
def lanai():
    P = []
    for x in (XS + .28, 23.7, 32.4, 41, XN - .28): P.append(drop(K.box('post', x - .25, x + .25, 56.75, 57.25, DECK, BEAM + .01, 'stucco_white', bevel=.02), lambda f: abs(f.normal.z) > .95))
    P.append(drop(K.box('beam', XS - .25, XN + .25, 56.7, 57.3, BEAM, 8.7, 'stucco_white', bevel=.015), lambda f: f.normal.z > .95))
    K.tag(K.join(P, 'lanai_posts'), 'lanai', 'Lanai posts and beam', 'shell')
    E = [drop(K.box('end', x - .18, x + .18, y0, 56.78, 7.6, CEIL + .08, 'stucco_white', bevel=.01), lambda f: f.normal.z > .95 or f.normal.y < -.95) for x, y0 in ((XS, 47.05), (XN, 51.65))]
    K.tag(K.join(E, 'lanai_end_beams'), 'lanai', 'Lanai end walls above the screens', 'shell')
    hl = house_line(); c = fill('lanai_ceiling', [[(XS + .2, 47.05)] + hl[1:-1] + [(XN - .2, 51.65), (XN - .2, 56.72), (XS + .2, 56.72)]], CEIL, 'ceiling'); c.data.flip_normals(); K.tag(c, 'lanai', 'Lanai ceiling, textured', 'ceil')
    b = K.sweep('lanai_trim', [(p[0], p[1], CEIL) for p in hl[1:-1]], [(0, -.12), (-.05, -.12), (-.05, -.03), (-.02, 0), (0, 0)], 'trim_white')
    b.data.transform(Matrix.Identity(4)); K.tag(b, 'lanai', 'Lanai ceiling trim', 'ceil')
    fan(27.8, 52.2)
    f = [lathe('fl', 21, 52.1, [(.02, CEIL - .3), (.2, CEIL - .29), (.38, CEIL - .22), (.46, CEIL - .1)], 'glass_obscure', 32), lathe('fr', 21, 52.1, [(.46, CEIL - .11), (.5, CEIL - .1), (.5, CEIL)], 'bronze_dark', 32)]
    K.tag(K.join(f, 'lanai_flush_light'), 'lanai', 'Lanai flush ceiling light', 'ceil')
    s = [K.box('fb', 32.1, 32.4, 57.3, 57.36, 7.8, 8.1, 'plastic_white', bevel=.01)]
    for dx in (-.17, .17):
        c = lathe('fh', 0, 0, [(.05, 0), (.13, .06), (.2, .3), (.2, .34)], 'plastic_white', 20); g = K.cyl('fg', 0, 0, .3, .32, .18, 'glass_obscure', n=20); h = K.join([c, g])
        h.data.transform(Matrix.Translation((32.25 + dx, 57.42, 7.93)) @ Vector((dx, 1, -.55)).to_track_quat('Z', 'Y').to_matrix().to_4x4()); s.append(h)
    K.tag(K.join(s, 'lanai_floodlight'), 'lanai', 'Twin floodlight on the lanai beam', 'ceil')
def outward(bm):
    """Turn every separate piece of a joined mesh right side out: consistent inside the piece, then positive volume about its own centre."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.faces.index_update(); seen = set()
    for f0 in bm.faces:
        if f0.index in seen: continue
        st, I = [f0], []; seen.add(f0.index)
        while st:
            f = st.pop(); I.append(f)
            for e in f.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); st.append(h)
        c = sum((v.co for f in I for v in f.verts), Vector()) / sum(len(f.verts) for f in I)
        if sum((f.verts[0].co - c).dot(f.normal) * f.calc_area() for f in I) < 0: bmesh.ops.reverse_faces(bm, faces=I)
def fan(x, y):
    z = CEIL; m = [lathe('can', x, y, [(.03, z - .24), (.16, z - .22), (.24, z - .1), (.25, z)], 'bronze_dark', 24), K.cyl('rod', x, y, z - .55, z - .2, .035, 'bronze_dark', n=12),
        lathe('mot', x, y, [(.02, z - 1.14), (.2, z - 1.12), (.3, z - 1.04), (.42, z - .98), (.44, z - .82), (.4, z - .7), (.22, z - .6), (.05, z - .54)], 'bronze_dark', 32)]
    bm = bmesh.new(); n, k = 22, 6; g = []
    for i in range(n + 1):
        t = i / n; hw = (.36 * math.sin(math.pi * min(1, .1 + .9 * t) ** .8) + .02) * (1 + (.09 if i % 2 else -.05)) if i < n else .016; r = .72 + 1.75 * t
        g.append([bm.verts.new((r - abs(j / k) * .16 * (1 if i < n else 0), hw * j / k, -.2 * t * t - .10 * abs(j / k) + (.016 if j % 2 else 0) + .12 * hw * j / k)) for j in range(-k, k + 1)])
    for i in range(n):
        for j in range(2 * k): bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
    bm.normal_update()   # solidify needs normals, or both sides land on top of each other
    r = bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=.018); bl = bm_obj('blade', bm, 'wood_dark', 25)
    ir = K.join([K.box('iron', .34, .95, -.05, .05, -.05, -.025, 'bronze_dark', bevel=.008), K.tube('rib', [(.72, 0, .015), (1.5, 0, -.02), (2.42, 0, -.18)], .02, 'bronze_dark', res=4)]); bl = K.join([bl, ir])
    for i in range(5):
        o = bl if i == 4 else bl.copy()
        if i < 4: o.data = bl.data.copy(); K.link(o)
        o.data.transform(Matrix.Translation((x, y, z - .9)) @ Matrix.Rotation(i * 2 * math.pi / 5 + .35, 4, 'Z')); m.append(o)
    m.append(K.tube('chain', [(x + .1, y, z - 1.1), (x + .1, y, z - 1.65)], .008, 'brass', res=3))
    f = K.join(m, 'lanai_fan'); bm = bmesh.new(); bm.from_mesh(f.data); bmesh.ops.dissolve_degenerate(bm, dist=2e-4, edges=bm.edges); outward(bm); bm.to_mesh(f.data); bm.free()
    K.tag(f, 'lanai', 'Lanai ceiling fan, palm-leaf blades', 'ceil')

# ---------- screen cage ----------
def screen(name, polys, label):
    V, F = [], []
    for p in polys: F.append(tuple(range(len(V), len(V) + len(p)))); V += p
    o = K.mesh(name, V, F, 'screen_mesh'); K.tag(o, 'cage', label, 'site', screen=1); return o
def cage():
    w2, d4, d5 = .167, .333, .42; eb = EAVE - d4 / 2; B = []; add = lambda *a, **k: B.append(bar('m', *a, **k)); ch = 2.68; zb = DECK
    nP, sP = Vector((1, 0, 0)), Vector((0, 1, 0))
    # posts, 2x4 turned with the depth into the pool, and 2x2 corner posts
    for x, ys, s in ((XN, NPOST, -1), (XS, SPOST, 1)):
        for y in ys:
            if y == YW: add((x, y, zb), (x, y, EAVE - d4), d4, d4, up=(1, 0, 0))
            else: add((x + s * .08, y, zb), (x + s * .08, y, EAVE - d4), w2, d4, up=(1, 0, 0))
        add((x, YE, eb), (x, YW + d4 / 2, eb), w2, d4)                                                # eave beam
        for a, b in zip(ys, ys[1:]): add((x, a + .1, ch), (x, b - .1, ch), w2 * .6, w2); add((x, a + .1, zb + .04), (x, b - .1, zb + .04), w2, .08)
    for x in RAFT: add((x, YW - .08, zb), (x, YW - .08, EAVE - d4), w2, d4, up=(0, 1, 0))
    wx = [XS, *RAFT, XN]; add((XS + .09, YW, eb), (XN - .09, YW, eb), w2, d4)
    for a, b in zip(wx, wx[1:]): add((a + .17, YW, ch), (b - .17, YW, ch), w2 * .6, w2, up=(0, 0, 1)); add((a + .17, YW, zb + .04), (b - .17, YW, zb + .04), w2, .08)
    # mansard: rafters from the house gutter up to the flat, over, and down to the west eave
    add((XS, YE + .02, EAVE - .12), (XN, YE + .02, EAVE - .12), .06, .2)                                          # ledger on the gutter face
    zf, ze = TOP - d5 / 2, EAVE - d5 / 2 + .06
    for x in RAFT:
        add((x, YE, ze), (x, FY0, zf), w2, d5); add((x, FY0, zf), (x, FY1, zf), w2, d5); add((x, FY1, zf), (x, YW, ze), w2, d5)
    for y in (FY0, FY1): add((FX0, y, zf), (FX1, y, zf), w2 * .97, d5 * .95)
    for x, xe, ys in ((FX0, XS, SPOST), (FX1, XN, NPOST)):
        add((x, FY0, zf), (x, FY1, zf), w2 * .97, d5 * .95)
        for y0, y in ((ys[1], FY0), (ys[2], FY1)): add((xe, y0, ze), (x, y, zf), w2, d5)
        add((xe, YE, ze), (x, FY0, zf), w2, d5); add((xe, YW, ze), (x, FY1, zf), w2, d5)
    add((XS, 60.6, ze), (FX0, FY0, zf), w2, d4)                                                             # extra brace at the south-east, as in the rear photo
    # splice plates where members meet
    for x in (*RAFT, FX0, FX1):
        for y in (FY0, FY1): B.append(K.box('plate', x - .11, x + .11, y - .3, y + .3, zf - .13, zf + .13, 'cage_white', bevel=.006))
    for x, ys, s in ((XN, NPOST, -1), (XS, SPOST, 1)):
        for y in ys: B.append(K.box('shoe', x + s * .08 - .21, x + s * .08 + .21, y - .14, y + .14, zb, zb + .03, 'cage_white', bevel=.006))
    K.tag(K.join(B, 'cage_frame'), 'cage', 'Screen enclosure frame, white aluminum', 'site')
    # screen
    T = [(FX0, FY0, TOP), (FX1, FY0, TOP), (FX1, FY1, TOP), (FX0, FY1, TOP)]; e = EAVE + .06; C = [(XS, YE, e), (XN, YE, e), (XN, YW, e), (XS, YW, e)]
    screen('screen_roof', [T, [C[0], C[1], T[1], T[0]], [C[1], C[2], T[2], T[1]], [C[2], C[3], T[3], T[2]], [C[3], C[0], T[0], T[3]]], 'Screen roof panels')
    ez = EAVE - d4
    screen('screen_walls', [[(x, 57.2, zb + .08), (x, YW, zb + .08), (x, YW, ez), (x, 57.2, ez)][::s] for x, s in ((XN + .04, -1), (XS - .04, 1))] + [[(XS, YW + .04, zb + .08), (XN, YW + .04, zb + .08), (XN, YW + .04, ez), (XS, YW + .04, ez)][::-1]], 'Screen wall panels')
    ends()
def ends():
    """Screened ends of the lanai, each with a screen door."""
    F, S = [], []; w, zb, ch = .167, DECK, 2.68; add = lambda *a, **k: F.append(bar('e', *a, **k))
    for x, y0, d0, d1, s in ((XS, 47.05, 49.75, 52.75, -1), (XN, 51.65, 52.45, 55.45, 1)):
        for y in (y0 + .09, 56.62): add((x, y, zb), (x, y, 7.61), w, w, up=(1, 0, 0))
        for y in (d0 - .09, d1 + .09): add((x, y, zb), (x, y, 7.61), w, w, up=(1, 0, 0))
        add((x, y0 + .1, 7.505), (x, 56.6, 7.505), w * .88, w); add((x, d0 - .02, 6.98), (x, d1 + .02, 6.98), w * .88, w)
        for a, b in ((y0 + .17, d0 - .17), (d1 + .17, 56.54)):
            add((x, a, zb + .04), (x, b, zb + .04), w, .08); S.append([(x, a, zb + .08), (x, b, zb + .08), (x, b, 7.43), (x, a, 7.43)][::-s])
        S.append([(x, d0, 7.06), (x, d1, 7.06), (x, d1, 7.43), (x, d0, 7.43)][::-s])
        door(x, d0 + .02, d1 - .02, s)
    K.tag(K.join(F, 'lanai_screen_frame'), 'cage', 'Screened lanai end walls', 'site'); screen('lanai_screens', S, 'Lanai end screens')
def door(x, y0, y1, s):
    z0, z1 = DECK + .06, 6.88; t = .1; f = lambda *a, **k: bar('d', *a, **k); lx = x + s * .03; D = []
    hy, ly = (y0, y1) if s < 0 else (y1, y0)                      # hinge on the house side at the south door (handle seen on the far side)
    for y in (y0 + .1, y1 - .1): D.append(f((lx, y, z0), (lx, y, z1), .2, t, up=(1, 0, 0)))
    for z, h in ((z1 - .1, .2), (2.95, .17), (z0 + .1, .2), (z0 + 1.0, .1)): D.append(f((lx, y0 + .2, z), (lx, y1 - .2, z), t, h))
    D.append(K.box('kick', lx - .012, lx + .012, y0 + .2, y1 - .2, z0 + .2, z0 + .95, 'cage_white'))
    q = 1 if ly > hy else -1; yy = ly - q * .1
    for k in (-1, 1): D += [K.box('esc', lx + k * .05 - .012, lx + k * .05 + .012, yy - .05, yy + .05, 2.98, 3.4, 'plastic_white', bevel=.005), pipe('hd', [(lx + k * .05, yy, 3.32), (lx + k * .16, yy, 3.32), (lx + k * .16, yy, 3.05), (lx + k * .05, yy, 3.05)], .018, 'plastic_white', .04, 6, 3)]
    D.append(K.tube('closer', [(lx - s * .1, hy + q * .15, 3.62), (lx - s * .1, hy + q * 1.15, 3.62)], .035, 'plastic_white', res=8))
    for z in (.7, 3.5, 6.2): D.append(K.cyl('hin', lx + s * .06, hy, z, z + .25, .025, 'cage_white', n=10))
    o = K.join(D, 'screen_door_' + ('s' if s < 0 else 'n')); sc = K.mesh('sc', [(lx, y0 + .2, z0 + 1.05), (lx, y1 - .2, z0 + 1.05), (lx, y1 - .2, z1 - .2), (lx, y0 + .2, z1 - .2)], [(0, 1, 2, 3)], 'screen_mesh')
    label = 'Screen door, ' + ('south' if s < 0 else 'north') + ' end of the lanai'; swing = -1.4 if s < 0 else -1.4
    for ob, l in ((o, label), (sc, label)):
        ob.data.transform(Matrix.Translation((-lx, -hy, 0))); ob.location = (lx, hy, 0); K.tag(ob, 'cage', l, 'door', hinge_open=0.0)
    sc['screen'] = 1; sc.name = o.name + '_screen'

# ---------- equipment ----------
def equipment():
    g = GRADE
    p = K.box('equip_pad', 5.36, 9.4, 48.6, 52, g - .2, g + .2, 'driveway', bevel=.03); K.tag(p, 'pump', 'Pool equipment pad', 'site'); z = g + .2
    # cartridge filter: tan tank, dark clamp band, white dome lid, gauge and air relief
    x, y = 6.5, 49.75; b = z
    f = [lathe('tank', x, y, [(.5, b), (.52, b + .05), (.5, b + .1), (.53, b + .3), (.55, b + 1.9), (.58, b + 1.98), (.58, b + 2.04)], 'equip_tan', 40), lathe('lid', x, y, [(.58, b + 2.14), (.56, b + 2.2), (.54, b + 2.5), (.46, b + 2.75), (.3, b + 2.92), (.14, b + 2.98), (.02, b + 2.99)], 'plastic_white', 40),
         lathe('clamp', x, y, [(.58, b + 2.0), (.63, b + 2.02), (.66, b + 2.05), (.66, b + 2.13), (.63, b + 2.16), (.56, b + 2.18)], 'plastic_black', 40)]
    for i in range(10):
        a = i * math.pi / 5; f.append(K.box('rib', x + .5, x + .565, y - .02, y + .02, b + .3, b + 1.85, 'equip_tan', bevel=.008)); f[-1].data.transform(Matrix.Translation((x, y, 0)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((-x, -y, 0)))
    for i in range(3): a = i * 2.09 + .5; f.append(K.cyl('kn', x + .69 * math.cos(a), y + .69 * math.sin(a), b + 2.02, b + 2.17, .05, 'plastic_black', n=12, bevel=.01))
    lab = K.mesh('fl', [(x + .567 * math.sin(a), y + .567 * math.cos(a), zz) for zz in (b + 2.28, b + 2.5) for a in (-.35, -.17, 0, .17, .35)], [(i + 1, i, i + 5, i + 6) for i in range(4)], 'plastic_black')
    f += [lab, K.cyl('gst', x + .12, y, b + 2.95, b + 3.13, .03, 'brass', n=10), K.cyl('gau', x + .12, y - .04, b + 3.22, .09, .1, 'plastic_black', n=20, bevel=.01, axis='Y'), K.cyl('gfc', x + .12, y + .03, b + 3.22, .03, .085, 'label_white', n=20, axis='Y'), K.cyl('rel', x - .18, y, b + 2.9, b + 3.12, .045, 'plastic_black', n=12, bevel=.01), K.box('relh', x - .3, x - .06, y - .025, y + .025, b + 3.1, b + 3.15, 'plastic_black', bevel=.01)]
    K.tag(K.join(f, 'pool_filter'), 'pump', 'Pool cartridge filter, tan tank', 'site')
    # pump: strainer pot, volute, finned motor, along the house
    X, Y = 6.3, 50.98; h = b + .55
    m = [K.box('foot', X - .75, X + 1.6, Y - .22, Y + .22, b, b + .07, 'plastic_black', bevel=.015), lathe('pot', X + 1.35, Y, [(.26, b + .1), (.3, b + .2), (.31, b + .85), (.35, b + .88), (.35, b + .94)], 'plastic_black', 28), lathe('plid', X + 1.35, Y, [(.33, b + .94), (.31, b + 1.0), (.16, b + 1.05), (.02, b + 1.06)], 'glass_smoke', 28),
         K.cyl('vol', X + .72, Y, h, .34, .36, 'plastic_black', n=32, bevel=.05, axis='X'), K.cyl('thr', X + .95, Y, h, .3, .2, 'plastic_black', n=24, axis='X'), K.cyl('mot', X + .05, Y, h, 1.0, .25, 'equip_charcoal', n=32, bevel=.03, axis='X'), K.cyl('mcap', X - .52, Y, h, .22, .265, 'plastic_black', n=32, bevel=.05, axis='X')]
    for i in range(12): a = i * math.pi / 6; o = K.box('fin', X - .38, X + .48, .245, .275, -.012, .012, 'equip_charcoal'); o.data.transform(Matrix.Translation((0, Y, h)) @ Matrix.Rotation(a, 4, 'X')); m.append(o)
    m.append(K.box('jbox', X - .25, X + .2, Y - .13, Y + .13, h + .22, h + .4, 'plastic_black', bevel=.03)); pipe_ = lambda pts, r=.1, bend=.13, mt='plastic_white': pipe('pv', pts, r, mt, bend, 10, 4)
    m.append(pipe_([(X - .05, Y - .1, h + .3), (X - .05, Y - .5, h + .3), (X - .05, Y - .5, b + .04), (6.0, 47.3, b + .04), (6.0, 47.25, 3.6)], .035, .1, 'plastic_gray'))
    K.tag(K.join(m, 'pool_pump'), 'pump', 'Pool pump', 'site')
    # white PVC in front, with the two loops, unions and valves seen in the photo
    r = .098; F = 51.75; v = []
    v += [pipe_([(8.9, F - .05, b + .85), (8.9, F, b + .3), (7.45, F, b + .26), (7.4, F, g - .15)]), pipe_([(X + 1.35, Y + .3, b + .85), (X + 1.35, F - .05, b + .85), (8.9, F - .05, b + .85), (8.9, F - .05, b + .5)])]
    v += [pipe_([(5.35, F, b + .8), (5.35, F, b + .3), (6.45, F, b + .26), (6.5, F, g - .15)]), pipe_([(5.35, F, b + .5), (5.35, F, b + .85), (6.95, F, b + .85)]), pipe_([(6.95, F, g - .15), (6.95, F, b + 1.75), (6.95, y + .5, b + 1.75)]), pipe_([(X + .72, Y, h + .3), (X + .72, Y, b + 1.25), (6.98, F - .02, b + 1.25)])]
    v += [pipe_([(5.95, F, b + .85), (5.95, F, b + 1.2), (5.95, y + .3, b + 1.2)])]
    coll = lambda x_, y_, z_, ax: v.append(K.cyl('un', x_, y_, z_ if ax != 'Z' else z_ - .09, .18 if ax != 'Z' else z_ + .09, .135, 'plastic_white', n=20, bevel=.012, axis=ax))
    for q in ((8.35, F - .05, b + .85, 'X'), (8.9, F - .02, b + .57, 'Z'), (5.35, F, b + .57, 'Z'), (6.45, F, b + .85, 'X'), (6.95, F, b + .57, 'Z'), (6.95, F, b + 1.5, 'Z'), (5.95, F, b + .98, 'Z'), (8.2, F, b + .27, 'X'), (5.8, F, b + .27, 'X')): coll(*q)
    K.tag(K.join(v, 'pool_pvc'), 'poolpipe', 'White PVC pool plumbing at the equipment', 'site')
    vv = []
    for vx, vz, ax in ((7.95, b + .85, 'top'), (6.95, b + .87, 'front'), (5.7, b + .85, 'top')):      # diverter valves
        vv += [K.cyl('vb', vx, F - .02, vz - .16, vz + .16, .17, 'plastic_gray', n=24, bevel=.02), K.cyl('vt', vx, F - .02, vz + .16, vz + .21, .15, 'plastic_black', n=24, bevel=.012), K.box('vh', vx - .24, vx + .24, F - .055, F + .015, vz + .21, vz + .27, 'plastic_black', bevel=.02, rot=.5 if ax == 'top' else 1.4)]
    K.tag(K.join(vv, 'pool_valves'), 'poolpipe', 'Pool valves: suction, spa and return', 'site')
    cx, cy = 7.2, F - .02; c = [lathe('chl', cx, cy, [(.17, b + 1.02), (.17, b + 1.72), (.2, b + 1.73), (.2, b + 1.85), (.15, b + 1.9), (.02, b + 1.91)], 'plastic_white', 24), K.cyl('chn', cx - .12, cy, b + 1.2, .3, .09, 'plastic_white', n=16, axis='X')]
    K.tag(K.join(c, 'chlorinator'), 'pump', 'Inline tablet chlorinator', 'site')
    # wall gear
    w = [K.box('tb', 5.5, 6.55, 47.05, 47.42, 3.55, 4.45, 'plastic_white', bevel=.02), K.box('tl', 5.53, 6.52, 47.42, 47.44, 3.58, 4.42, 'plastic_white', bevel=.008), K.box('la', 5.4, 5.5, 47.2, 47.3, 3.9, 4.1, 'plastic_gray', bevel=.01)]
    for q in (5.72, 6.28): w.append(K.tube('co', [(q, 47.16, 3.56), (q, 47.16, g)], .045, 'plastic_gray', res=8))
    K.tag(K.join(w, 'pool_timer'), 'pump', 'Control box and conduits above the pool equipment', 'site')
    for o in bpy.data.objects:                          # photo fit puts the filter near X 6.5; the condenser pad in site.py ends at 6.2, so all of it stands .9 ft north
        if o.name in ('equip_pad', 'pool_filter', 'pool_pump', 'pool_pvc', 'pool_valves', 'chlorinator', 'pool_timer'): o.data.transform(Matrix.Translation((.9, 0, 0)))
    w = []
    for q in (11.95, 12.6): w += [K.box('ub', q - .22, q + .22, 47.05, 47.27, 1.45, 1.95, 'plastic_gray', bevel=.015), K.tube('uc', [(q - .08, 47.14, 1.47), (q - .08, 47.14, g)], .035, 'plastic_gray', res=6), K.tube('uc', [(q + .1, 47.14, 1.47), (q + .1, 47.14, g)], .03, 'plastic_gray', res=6)]
    K.tag(K.join(w, 'utility_boxes'), None, 'Two small wall boxes with conduits (purpose not confirmed)', 'site')
    w = [pipe('wp', [(6.9, 48.9, -.12), (6.6, 47.3, -.12), (.4, 47.3, -.12), (.1, 49.4, -.12)], .085, 'plastic_white', .2, 8, 4), pipe('wp', [(7.1, 49.3, .15), (6.4, 47.55, .15), (.5, 47.5, .15), (.3, 49.6, .15)], .085, 'plastic_white', .2, 8, 4)]
    K.tag(K.join(w, 'heater_pipes'), 'poolpipe', 'PVC between filter and heater', 'site')
    heater()
def heater():
    x0, x1, y0, y1 = -1.75, .35, 49.5, 52.3; g = GRADE; b = g + .2; t = b + 2.05
    p = K.box('hpad', x0 - .2, x1 + .2, y0 - .2, y1 + .25, g - .2, b, 'driveway', bevel=.03); K.tag(p, 'heater', 'Heater pad', 'site')
    # body: one rounded shell seen from the north and west, dark end panels
    def prof(yf, r=.24, n=8): return [(yf, b + .05), (yf, t - r)] + [(yf - r + r * math.cos(rad(90 * i / n)), t - r + r * math.sin(rad(90 * i / n))) for i in range(1, n + 1)] + [(y0 + .1, t), (y0, t - .1), (y0, b + .05)]
    pr = prof(y1); h = [loft('hb', [[(x, y, z) for y, z in pr] for x in (x0 + .14, x1 - .14)], 'equip_pinktan', closed=True, flip=True, sharp=30)]; fixn(h[0], Vector(((x0 + x1) / 2, (y0 + y1) / 2, b + 1)))
    for a, c in ((x0, x0 + .15), (x1 - .15, x1)):
        q = [(yy + (.02 if yy > 51 else -.02), zz + (.02 if zz > b + .1 else -.05)) for yy, zz in pr]; bm = bmesh.new(); A = [[bm.verts.new((x, yy, zz)) for yy, zz in q] for x in (a, c)]; n = len(q)
        for i in range(n): bm.faces.new((A[0][i], A[0][(i + 1) % n], A[1][(i + 1) % n], A[1][i]))
        bm.faces.new(A[0]); bm.faces.new(A[1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); K.bevel_bm(bm, .02, 2, 50); h.append(bm_obj('he', bm, 'equip_charcoal'))
    X0, X1 = x0 + .15, x1 - .15; mx = (X0 + X1) / 2
    h += [K.box('lid', X0 + .1, X1 - .1, y0 + .25, y1 - .62, t - .005, t + .025, 'equip_pinktan', bevel=.012), K.box('seam', X0, X1, y1 - .003, y1 + .006, b + 1.24, b + 1.3, 'plastic_black'), K.box('hood', X0 + .12, X1 - .12, y1 - .02, y1 + .05, b + 1.28, b + 1.36, 'equip_pinktan', bevel=.015),
          K.box('drw', X0 + .06, X1 - .06, y1 - .01, y1 + .018, b + .12, b + 1.2, 'equip_pinktan', bevel=.012), K.box('lbl', mx - .75, mx - .1, y1 + .018, y1 + .022, b + .3, b + 1.05, 'label_white'), K.box('hnd', mx - .35, mx + .35, y1 + .018, y1 + .03, b + 1.1, b + 1.15, 'plastic_black', bevel=.005)]
    for gx in (mx - .42, mx + .35):                    # exhaust grilles in the lid
        h.append(K.box('gr', gx - .26, gx + .26, y0 + .45, y0 + .78, t + .024, t + .028, 'plastic_black'))
        for i in range(9): h.append(K.box('gb', gx - .24 + i * .058, gx - .215 + i * .058, y0 + .45, y0 + .78, t + .026, t + .036, 'equip_pinktan'))
    for sx in (X0 + .16, X1 - .16):
        for sy in (y0 + .32, y1 - .7): h.append(K.cyl('scr', sx, sy, t + .02, t + .034, .022, 'steel_brushed', n=10, bevel=.004))
    for px in (.72, 1.35): h += [K.cyl('fl', x1 + .03, y0 + px, b + .5, .12, .16, 'plastic_black', n=20, bevel=.015, axis='X')]
    K.tag(K.join(h, 'pool_heater'), 'heater', 'Hayward gas pool and spa heater', 'site')
    # touchscreen on the rounded shoulder
    s = K.join([K.box('bz', -.44, .44, -.14, .05, -.21, .21, 'appliance_black', bevel=.03, seg=3), K.box('sc', -.33, .33, .046, .053, -.145, .145, 'screen_ui', bevel=.003)] + [K.box('ic', a, a + .09, .052, .055, z, z + .035, m) for a, z, m in ((-.28, .08, 'label_white'), (-.16, .08, 'label_white'), (.02, .0, 'ember'), (.14, .0, 'label_white'), (-.1, -.08, 'label_white'), (.05, -.08, 'label_white'))])
    s.data.transform(Matrix.Translation((mx - .35, y1 - .24, t - .24)) @ Matrix.Rotation(rad(30), 4, 'X') @ Matrix.Translation((0, .235, 0))); K.tag(s, 'heater', 'Heater touchscreen', 'site')
    # PVC in and out, blower on its post, capped conduit on the wall
    v = [pipe('hp', [(x1 + .02, y0 + .72, b + .5), (x1 + .4, y0 + .72, b + .5), (x1 + .4, y0 + .72, g - .1)], .098, 'plastic_white', .13, 10, 4), pipe('hp', [(x1 + .02, y0 + 1.35, b + .5), (x1 + .62, y0 + 1.35, b + .5), (x1 + .62, y0 + 1.35, g - .1)], .098, 'plastic_white', .13, 10, 4)]
    K.tag(K.join(v, 'heater_unions'), 'poolpipe', 'Heater water connections', 'site')
    bx, by = -.95, 48.55; q = [K.cyl('bp', bx, by, g - .1, 1.45, .1, 'plastic_white', n=20), K.cyl('bc', bx, by, 1.3, 1.5, .15, 'plastic_white', n=20, bevel=.01), lathe('bl', bx, by, [(.2, 1.48), (.36, 1.5), (.4, 1.56), (.4, 1.86), (.36, 1.98), (.2, 2.06), (.02, 2.08)], 'equip_charcoal', 32), K.cyl('ba', bx, by, 1.6, 1.64, .415, 'plastic_black', n=32), K.cyl('ba2', bx, by, 1.72, 1.76, .415, 'plastic_black', n=32)]
    K.tag(K.join(q, 'spa_blower'), 'pump', 'Spa air blower on its post', 'site')
    q = [K.cyl('cc', .45, 47.18, 1.62, 1.86, .075, 'equip_gray', n=16, bevel=.015), K.tube('cd', rounded([(.45, 47.18, 1.64), (.43, 47.2, .9), (.3, 47.6, .35), (.2, 48.6, .1), (.0, 49.55, .2)], .3, 5), .032, 'plastic_black', res=8), K.tube('cd', rounded([(.5, 47.18, 1.64), (.55, 47.22, .8), (.5, 47.7, .1), (.3, 49.5, .1)], .3, 5), .025, 'plastic_black', res=8)]
    K.tag(K.join(q, 'heater_power'), 'heater', 'Heater power connection', 'site')

# ---------- outdoor furniture ----------
def furn():
    # sling chair, seat facing +y at origin
    c = []; r = .042
    for s in (-1, 1):
        x = s * .92
        c.append(pipe('leg', [(x, .82, 0), (x, .86, 2.0), (x, -.62, 2.02), (x, -.78, 0)], r, 'black_metal', .22, 8, 5)); c.append(pipe('side', [(x * .92, .84, 1.36), (x * .92, -.66, 1.18), (x * .92, -1.05, 3.05)], r * .85, 'black_metal', .2, 8, 5))
        c += [K.box('arm', x - .1, x + .1, -.5, .72, 2.03, 2.09, 'plastic_black', bevel=.02), K.tube('pin', [(x, .3, 1.29), (x * .92, .3, 1.29)], .03, 'black_metal', res=6), K.tube('pin', [(x, -.68, 1.3), (x * .92, -.68, 1.3)], .03, 'black_metal', res=6)]
        for y in (.82, -.78): c.append(K.cyl('ft', x, y, 0, .05, .058, 'rubber', n=12))
    for y, z in ((.84, 1.36), (-.66, 1.14), (-1.05, 3.05)): c.append(K.tube('xb', [(-.85, y, z), (.85, y, z)], r * .8, 'black_metal', res=8))
    P = rounded([(0, .84, 1.4), (0, -.62, 1.22), (0, -1.02, 3.05)], .3, 7); P = [P[0], P[0].lerp(P[1], .33), P[0].lerp(P[1], .67)] + P[1:-1] + [P[-2].lerp(P[-1], .5), P[-1]]
    n = len(P); V = [(x, p.y + .02 * (1 - (x / .8) ** 2) * 0, p.z - .05 * (1 - (x / .8) ** 2) * (1 if p.y > -.5 else .3)) for p in P for x in (-.8, -.4, 0, .4, .8)]
    sl = K.mesh('sling', V, [(i * 5 + j, i * 5 + j + 1, i * 5 + j + 6, i * 5 + j + 5) for i in range(n - 1) for j in range(4)], 'fabric_charcoal', smooth=True); md = sl.modifiers.new('s', 'SOLIDIFY'); md.thickness = .02
    me = bpy.data.meshes.new_from_object(sl.evaluated_get(bpy.context.evaluated_depsgraph_get())); sl.modifiers.clear(); sl.data = me; c.append(sl)
    ch = K.join(c, 'patio_chair'); K.tag(ch, None, 'Patio chair', 'furn'); ch.location = (30.7, 50.6, DECK); ch.rotation_euler = (0, 0, rad(35))
    o = ch.copy(); o.location = (27.9, 53.1, DECK); o.rotation_euler = (0, 0, rad(-20)); K.link(o)
    t = [K.box('top', -.62, .62, -.62, .62, 1.42, 1.48, 'plastic_black', bevel=.02)] + [K.box('l', sx * .55 - .04, sx * .55 + .04, sy * .55 - .04, sy * .55 + .04, 0, 1.42, 'black_metal', bevel=.008) for sx in (-1, 1) for sy in (-1, 1)] + [K.box('ap', -.52, .52, s * .55 - .02, s * .55 + .02, 1.3, 1.42, 'black_metal', bevel=.005) for s in (-1, 1)]
    t = K.join(t, 'patio_table'); t.location = (25.8, 53.3, DECK); K.tag(t, None, 'Patio side table', 'furn')
    # teal pot with an arching grass-like plant
    x, y = 48.75, 61.1; z = DECK
    p = [lathe('pot', x, y, [(.02, z), (.42, z), (.46, z + .04), (.62, z + .5), (.72, z + 1.0), (.74, z + 1.22), (.79, z + 1.25), (.8, z + 1.33), (.76, z + 1.36), (.7, z + 1.34), (.68, z + 1.2)], 'ceramic_teal', 48, 50), K.cyl('soil', x, y, z + 1.17, z + 1.2, .69, 'mulch', n=32)]
    K.tag(K.join(p, 'teal_pot'), None, 'Teal glazed planter', 'furn')
    random.seed(2)
    for mat, cnt in (('leaf_green', 120), ('palm_frond', 60)):
        bm = bmesh.new()
        for i in range(cnt):
            a = random.uniform(0, 6.283); el = random.uniform(.5, 1.45); L = random.uniform(1.3, 2.1); d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)); o0 = Vector((x, y, z + 1.18)) + d * random.uniform(0, .35); w = random.uniform(.03, .05); tw = random.uniform(-.4, .4); row = []
            for j in range(8):
                q = j / 7; c0 = o0 + d * (L * q * math.cos(el) * (1 + .25 * q)) + Vector((0, 0, L * (math.sin(el) * q - .62 * q * q * (1.35 - el * .5)))); ww = w * (1 - q ** 2.5) + .002; sd = (s + Vector((0, 0, tw * q))).normalized(); row.append((bm.verts.new(c0 - sd * ww), bm.verts.new(c0 - Vector((0, 0, ww * .5))), bm.verts.new(c0 + sd * ww)))
            for u, v in zip(row, row[1:]): bm.faces.new((u[0], u[1], v[1], v[0])); bm.faces.new((u[1], u[2], v[2], v[1]))
        ob = bm_obj('teal_pot_plant_' + mat, bm, mat, 80); K.tag(ob, None, 'Potted plant', 'furn')

def build(kit):
    global K; K = kit
    pool(); spa(); deck(); planter(); handrail(); lanai(); cage(); equipment(); furn()
