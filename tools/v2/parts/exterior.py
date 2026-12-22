"""Exterior: roof, skylights, chase, eaves and gutters, stucco outer walls with bands, gables, portico, garage door face, coach lights, number.

Roof facets are exact polygons: the upper envelope of the hips and gables in K.roof_h, clipped convex piece by convex piece.
Two places leave roof_h, both outside the rooms and both from photos:
 - the rear corners beside the lanai are cut back to the wing walls (equipment.jpg, chimney.jpg), only the lanai carries the slope to Y 57.5;
 - the entry gable starts at the eave line and projects over the columns (front.jpg), same ridge line and ridge height."""
import math, bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon

P = 5 / 12
EPS = 1e-5
# ---- roof solids: (domain x0,x1,y0,y1), planes as (a,b,c): z = a*X + b*Y + c
GX0, GX1, GYF = -1.5, 21.5, -3.5                      # garage gable
EX0, EX1, EYF, ERZ = 29.6, 42.0, -2.9, 10.6 + P * 5.3  # entry gable
EP = (ERZ - 9) / ((EX1 - EX0) / 2)
YS, XS = 47.9, 12.8                                   # south wing rear rake, lanai south rake
YN, XN = 52.4, 50.4                                   # north wing rear eave, lanai north rake
def hip_planes(x0, x1, y0, y1): return [(P, 0, 9 - P * x0), (-P, 0, 9 + P * x1), (0, P, 9 - P * y0), (0, -P, 9 + P * y1)]
SOLIDS = [
    ((-1.5, 58, -1.5, 57.5), hip_planes(-1.5, 58, -1.5, 57.5)),
    ((30, 61.1, 23, 57.5), hip_planes(30, 61.1, 23, 57.5)),
    ((GX0, GX1, GYF, 16), [(P, 0, 9 - P * GX0), (-P, 0, 9 + P * GX1)]),
    ((EX0, EX1, EYF, 18), [(EP, 0, 9 - EP * EX0), (-EP, 0, 9 + EP * EX1)])]
CUTBACK = [(-3, XS, YS, 60), (XN, 63, YN, 60)]
SKY = [(23, 42.5), (29, 42.5), (35, 42.5)]
CHX, CHY, CHW, CHD = 37.35, 39.2, 2.5, 3.0
CHT = 9 + P * (57.5 - CHY) + 6.6
GRADE = -0.45
OUT = 0.75

def rect(x0, x1, y0, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def pz(p, x, y): return p[0] * x + p[1] * y + p[2]
def in_cut(x, y): return any(a < x < b and c < y < d for a, b, c, d in CUTBACK)
def rz(x, y):
    """Top of shingle as built here, or None."""
    if in_cut(x, y): return None
    v = [min(pz(p, x, y) for p in pl) for (x0, x1, y0, y1), pl in SOLIDS if x0 - EPS <= x <= x1 + EPS and y0 - EPS <= y <= y1 + EPS]
    return max(v) if v else None

# ---- convex clipping
def area(q): return .5 * sum(q[i - 1][0] * q[i][1] - q[i][0] * q[i - 1][1] for i in range(len(q)))
def clip(q, a, b, c):
    """Part of convex q where a*x + b*y + c >= 0."""
    out = []
    for i in range(len(q)):
        s, e = q[i - 1], q[i]; ds, de = a * s[0] + b * s[1] + c, a * e[0] + b * e[1] + c
        if (ds >= 0) != (de >= 0):
            t = ds / (ds - de); out.append((s[0] + (e[0] - s[0]) * t, s[1] + (e[1] - s[1]) * t))
        if de >= 0: out.append(e)
    r = []
    for p in out:
        if not r or math.dist(p, r[-1]) > 1e-6: r.append(p)
    if len(r) > 1 and math.dist(r[0], r[-1]) < 1e-6: r.pop()
    return r if len(r) > 2 and abs(area(r)) > 1e-5 else []
def subtract(q, h):
    """Convex pieces of q outside convex h (counter-clockwise)."""
    if area(h) < 0: h = h[::-1]
    out, rest = [], q
    for i in range(len(h)):
        (x0, y0), (x1, y1) = h[i - 1], h[i]; a, b = -(y1 - y0), x1 - x0; n = math.hypot(a, b); a /= n; b /= n; c = -(a * x0 + b * y0)
        o = clip(rest, -a, -b, -c)
        if o: out.append(o)
        rest = clip(rest, a, b, c)
        if not rest: return out
    return out
def inter(q, h):
    if area(h) < 0: h = h[::-1]
    for i in range(len(h)):
        (x0, y0), (x1, y1) = h[i - 1], h[i]; a, b = -(y1 - y0), x1 - x0; q = clip(q, a, b, -(a * x0 + b * y0))
        if not q: return []
    return q

def facets():
    """[(plane, [convex plan pieces])] of the visible roof, before holes."""
    raw = []
    for si, (d, pl) in enumerate(SOLIDS):
        for p in pl:
            q = rect(*d)
            for o in pl:
                if o is not p and q: q = clip(q, o[0] - p[0], o[1] - p[1], o[2] - p[2])
            if q: raw.append((si, p, q))
    out = []
    for i, (si, p, q) in enumerate(raw):
        ps = [q]
        for j, (sj, o, r) in enumerate(raw):
            if sj == si: continue
            a, b, c = o[0] - p[0], o[1] - p[1], o[2] - p[2]
            if abs(a) + abs(b) < 1e-9: h = r if (c > EPS or (abs(c) <= EPS and sj < si)) else []
            else: h = clip(r, a, b, c)
            if h: ps = [t for s in ps for t in subtract(s, h)]
        for c in CUTBACK: ps = [t for s in ps for t in subtract(s, rect(*c))]
        if ps: out.append((p, ps))
    # coplanar neighbours (the garage gable and the main south slope) are one facet
    m = []
    for p, ps in out:
        for f in m:
            if max(abs(f[0][k] - p[k]) for k in range(3)) < 1e-6: f[1].extend(ps); break
        else: m.append((p, list(ps)))
    return m

def loops_of(pieces, plane):
    """Weld convex pieces of one plane and dissolve inner edges: returns a bmesh of clean faces."""
    bm = bmesh.new()
    pts = {(round(x, 4), round(y, 4)) for q in pieces for x, y in q}
    vm = {k: bm.verts.new((k[0], k[1], pz(plane, *k))) for k in pts}
    for q in pieces:
        ring = []
        for i in range(len(q)):
            a, b = q[i - 1], q[i]; L = math.dist(a, b); mid = []
            for k in pts:   # T-junctions
                t = ((k[0] - a[0]) * (b[0] - a[0]) + (k[1] - a[1]) * (b[1] - a[1])) / L
                if 1e-3 < t < L - 1e-3 and abs((k[0] - a[0]) * (b[1] - a[1]) - (k[1] - a[1]) * (b[0] - a[0])) / L < 4e-4: mid.append((t, k))
            ring += [k for _, k in sorted(mid)] + [(round(b[0], 4), round(b[1], 4))]
        r = []
        for k in ring:
            if not r or k != r[-1]: r.append(k)
        if r[0] == r[-1]: r.pop()
        if area(r) < 0: r.reverse()
        try: bm.faces.new([vm[k] for k in r])
        except ValueError: pass
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    bmesh.ops.dissolve_limit(bm, angle_limit=.0005, verts=bm.verts, edges=bm.edges)
    return bm

def build(K):
    def put(o, comp, label, grp, slot=None, **kw): return K.tag(o, comp, label, grp, None, slot, **kw)
    SW = ('stucco', 'Exterior wall: painted stucco over block')

    # ================= generic builders =================
    def raw(name, V, F, UV, mat, smooth=False, sharp=35):
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); me.update(); me.materials.append(K.M(mat))
        ul = me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            for li, vi in zip(p.loop_indices, p.vertices): ul.data[li].uv = UV[vi]
        if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
        return K.link(bpy.data.objects.new(name, me))
    class Acc:
        """Accumulates quads and polygons with their own feet UVs."""
        def __init__(s): s.V, s.F, s.U = [], [], []
        def poly(s, pts, uv, n=None):
            pts = [Vector(p) for p in pts]
            if n is not None:
                nn = Vector((0, 0, 0))
                for i in range(len(pts)): nn += pts[i - 1].cross(pts[i])
                if nn.dot(Vector(n)) < 0: pts = pts[::-1]; uv = list(uv)[::-1]
            k = len(s.V); s.V += pts; s.U += list(uv); s.F.append(tuple(range(k, k + len(pts))))
        def flat(s, outer, holes, fn, uvfn, n):
            """Polygon with holes in 2D (s,z), mapped by fn to 3D."""
            lp = [[Vector((a, b, 0)) for a, b in q] for q in [outer] + holes]; fl = [v for q in lp for v in q]
            for t in tessellate_polygon(lp):
                q = [fl[i] for i in t]
                if (q[1] - q[0]).cross(q[2] - q[0]).length < 1e-7: continue
                s.poly([fn(v.x, v.y) for v in q], [uvfn(v.x, v.y) for v in q], n)
        def obj(s, name, mat, smooth=False, weld=False):
            o = raw(name, s.V, s.F, s.U, mat)
            if weld:
                bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(o.data); bm.free()
            if smooth: o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(35))
            return o
    def lathe(name, x, y, prof, mat, n=40, a0=0, a1=2 * math.pi):
        """Profile [(r, z)] about a vertical axis, UV in feet."""
        full = abs(a1 - a0 - 2 * math.pi) < 1e-6; V, U, F = [], [], []; rr = max(r for r, _ in prof)
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            for r, z in prof: V.append((x + r * math.cos(a), y + r * math.sin(a), z)); U.append(((a - a0) * rr, z))
        k = len(prof)
        for i in range(n):
            for j in range(k - 1):
                q = (i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1)
                F.append(q)
        o = raw(name, V, F, U, mat); bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
        bm.to_mesh(o.data); bm.free(); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(40)); return o
    def local(objs, m):
        for o in objs: o.data.transform(m)
        return objs
    def rtube(name, pts, w, t, side, mat):
        """Rectangular pipe (downspout) through pts in one vertical plane; side = unit horizontal vector across the plane."""
        S = Vector(side); Q = [Vector(p) for p in pts]; V, F = [], []; ch = min(w, t) * .22
        for i, p in enumerate(Q):
            d0 = (Q[i] - Q[i - 1]).normalized() if i else (Q[1] - Q[0]).normalized(); d1 = (Q[i + 1] - Q[i]).normalized() if i < len(Q) - 1 else d0
            m = (d0 + d1).normalized(); nn = S.cross(m).normalized(); k = 1 / max(.3, m.dot(d0))
            for a, b in ((-w / 2 + ch, -t / 2), (w / 2 - ch, -t / 2), (w / 2, -t / 2 + ch), (w / 2, t / 2 - ch), (w / 2 - ch, t / 2), (-w / 2 + ch, t / 2), (-w / 2, t / 2 - ch), (-w / 2, -t / 2 + ch)):
                V.append(p + S * a + nn * (b * k))
        for i in range(len(Q) - 1):
            for j in range(8): F.append((i * 8 + j, i * 8 + (j + 1) % 8, (i + 1) * 8 + (j + 1) % 8, (i + 1) * 8 + j))
        F += [tuple(range(8)), tuple(range(len(V) - 1, len(V) - 9, -1))]
        o = K.mesh(name, V, F, mat); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o

    # ================= roof =================
    FA = facets(); holes_plan = [rect(x - 1.0, x + 1.0, y - 1.8, y + 1.8) for x, y in SKY] + [rect(CHX - CHW / 2 + .06, CHX + CHW / 2 - .06, CHY - CHD / 2 + .06, CHY + CHD / 2 - .06)]
    top = Acc(); edges = []
    def down(p):
        g = Vector((p[0], p[1])); return -g.normalized()
    def ruv(p, x, y):
        """u along the course, v down the slope, both in feet, measured from the eave height so courses line up at hips."""
        d = down(p); return (-d.y * x + d.x * y, (9 - pz(p, x, y)) * math.sqrt(1 + 1 / (p[0] ** 2 + p[1] ** 2)))
    for p, ps in FA:
        q = ps
        for h in holes_plan: q = [t for s in q for t in subtract(s, h)]
        bm = loops_of(q, p)
        for f in bm.faces:
            c = [l.vert.co.copy() for l in f.loops]; out = [(v.x, v.y) for v in c]
            top.flat(out, [], lambda x, y, p=p: (x, y, pz(p, x, y)), lambda x, y, p=p: ruv(p, x, y), (0, 0, 1))
        bm.free()
        bm = loops_of(ps, p)   # boundary without holes, for caps and edges
        for e in bm.edges:
            if len(e.link_faces) == 1:
                a, b = [v.co.copy() for v in e.link_loops[0].edge.verts]
                l = e.link_loops[0]; a, b = l.vert.co.copy(), l.link_loop_next.vert.co.copy(); edges.append((p, a, b))
        bm.free()
    # split shared edges, classify
    caps, outer = [], []
    for i, (p, a, b) in enumerate(edges):
        d = b - a; L = d.length; u = d / L; cov = []
        for j, (o, c, e) in enumerate(edges):
            if o is p: continue
            if (c - a).cross(u).length < .004 and (e - a).cross(u).length < .004:
                t0, t1 = sorted(((c - a).dot(u), (e - a).dot(u))); t0 = max(0, t0); t1 = min(L, t1)
                if t1 - t0 > .02:
                    cov.append((t0, t1))
                    if j > i:
                        m = a + u * (t0 + t1) / 2; n = Vector((-u.y, u.x, 0)).normalized() * .1   # interior of p is to the left
                        if pz(p, m.x - n.x, m.y - n.y) > pz(o, m.x - n.x, m.y - n.y) + 1e-4: caps.append((p, o, a + u * t0, a + u * t1))
        t = 0
        for t0, t1 in sorted(cov) + [(L, L)]:
            if t0 - t > .02: outer.append((p, a + u * t, a + u * t0))
            t = max(t, t1)
    # thickness of the shingle edge
    for p, a, b in outer:
        n = Vector((b.y - a.y, a.x - b.x, 0)).normalized(); L = (b - a).length; z = Vector((0, 0, .075))
        top.poly([a, b, b - z, a - z], [(0, 0), (L, 0), (L, .08), (0, .08)], n)
    # starter course: the doubled first course at every eave, a real step you can see from the ground
    for p, a, b in outer:
        d = down(p); n = Vector((b.y - a.y, a.x - b.x, 0)).normalized()
        if abs(a.z - b.z) > .01 or n.x * d.x + n.y * d.y < .9: continue
        nr = Vector((-p[0], -p[1], 1)).normalized(); up = Vector((-d.x, -d.y, math.hypot(p[0], p[1]))).normalized(); e = Vector((n.x, n.y, 0)) * .03
        o0, o1 = a + e - Vector((0, 0, P * .03)), b + e - Vector((0, 0, P * .03)); w = .46; h = nr * .03; q0, q1 = o0 + up * w, o1 + up * w
        L = (b - a).length; top.poly([o0 + h, o1 + h, q1 + h, q0 + h], [(*ruv(p, v.x, v.y),) for v in (o0, o1, q1, q0)], nr)
        top.poly([o0 + h, o1 + h, o1 - h * 1.2, o0 - h * 1.2], [(0, 0), (L, 0), (L, .06), (0, .06)], n)
        top.poly([q0 + h, q1 + h, q1, q0], [(0, 0), (L, 0), (L, .03), (0, .03)], -d.to_3d() if len(d) == 2 else up)
    # ridge and hip cap shingles
    for p, o, a, b in caps:
        if a.z > b.z + 1e-4 or (abs(a.z - b.z) < 1e-4 and a.x + a.y > b.x + b.y): a, b = b, a
        d = b - a; L = d.length; u = d / L; n1 = Vector((-p[0], -p[1], 1)).normalized(); n2 = Vector((-o[0], -o[1], 1)).normalized()
        s1 = n1.cross(u).normalized(); s2 = n2.cross(u).normalized()
        if pz(p, *(a + s1 * .1).xy) > pz(o, *(a + s1 * .1).xy) + 1e-6: s1 = -s1
        if pz(o, *(a + s2 * .1).xy) > pz(p, *(a + s2 * .1).xy) + 1e-6: s2 = -s2
        nm = (n1 + n2).normalized(); k = max(1, round(L / .47)); st = L / k; W = .46
        for i in range(k):
            t0, t1 = i * st - (.02 if i else 0), min(L, (i + 1) * st + .1); lo, hi = .045, .012
            A, B = a + u * t0, a + u * t1; r = (i * 37 % 11) * .55
            top3 = [A + s1 * W + n1 * lo, A + nm * (lo + .012), A + s2 * W + n2 * lo, B + s2 * W + n2 * hi, B + nm * (hi + .012), B + s1 * W + n1 * hi]
            top.poly([top3[0], top3[1], top3[4], top3[5]], [(r, 0), (r + W, 0), (r + W, st), (r, st)], n1)
            top.poly([top3[1], top3[2], top3[3], top3[4]], [(r + W, 0), (r + 2 * W, 0), (r + 2 * W, st), (r + W, st)], n2)
            top.poly([top3[0], top3[1], A, A + s1 * W], [(0, 0), (W, 0), (W, .04), (0, .04)], -u); top.poly([top3[1], top3[2], A + s2 * W, A], [(0, 0), (W, 0), (W, .04), (0, .04)], -u)
            for s, nn, q0, q1 in ((s1, n1, top3[0], top3[5]), (s2, n2, top3[2], top3[3])): top.poly([q0, q1, B + s * W, A + s * W], [(0, 0), (st, 0), (st, .04), (0, .04)], s)
    # pent roofs on the cornice returns, garage corners and entry corners
    RET = [(GX0, 1.95, -4.15, -OUT - 2, 1), (18.05, GX1, -4.15, -OUT - 2, -1), (EX0, 33.1, -3.5, -2.1, 1), (38.5, EX1, -3.5, -2.1, -1)]
    for x0, x1, yf, yb, inn in RET:
        h = (yb - yf) * P; r = .5; xi, xo = (x1, x0) if inn > 0 else (x0, x1); z = 9.0
        pl = [(xo, yf - .03, z), (xi + inn * .03, yf - .03, z), (xi - inn * r, yb, z + h), (xo, yb, z + h)]; sl = math.hypot(yb - yf, h)
        top.poly(pl, [(pl[0][0], 0), (pl[1][0], 0), (pl[2][0], -sl), (pl[3][0], -sl)], (0, -1, 2))
        top.poly([pl[1], (xi + inn * .03, yb, z), pl[2]], [(0, 0), (yb - yf, 0), (yb - yf, -.6)], (inn, 0, .6))
        top.poly([pl[0], pl[1], (pl[1][0], yf - .03, z - .07), (xo, yf - .03, z - .07)], [(x0, 0), (x1, 0), (x1, .07), (x0, .07)], (0, -1, 0))
        top.poly([pl[1], (xi + inn * .03, yb, z), (xi + inn * .03, yb, z - .07), (xi + inn * .03, yf - .03, z - .07)], [(0, 0), (1, 0), (1, .07), (0, .07)], (inn, 0, 0))
        top.poly([pl[0], pl[3], (xo, yb, z)], [(0, 0), (1.4, -.5), (1.4, 0)], (-inn, 0, 0))
    put(top.obj('ext_roof', 'shingle'), 'shingle', 'Roof: GAF architectural shingles, 2018', 'roof', 'roof')

    # ================= fascia, drip edge, soffit =================
    zs = 9 + P * (57.5 - YS); zn = 9 + P * (57.5 - YN); xs = -1.5 + (57.5 - YS); xn = 61.1 - (57.5 - YN)
    LOOP = [(GX0, GYF, 9), ((GX0 + GX1) / 2, GYF, 9 + P * (GX1 - GX0) / 2), (GX1, GYF, 9), (GX1, -1.5, 9), (EX0, -1.5, 9), (EX0, EYF, 9), ((EX0 + EX1) / 2, EYF, ERZ), (EX1, EYF, 9), (EX1, -1.5, 9), (58, -1.5, 9), (58, 23, 9),
            (61.1, 23, 9), (61.1, YN, 9), (xn, YN, zn), (XN, YN, zn), (XN, 57.5, 9), (XS, 57.5, 9), (XS, YS, zs), (xs, YS, zs), (GX0, YS, 9)]
    # stepped fascia: a crown board over a set-back lower board, as in front.jpg
    FP = [(-.03, -.07), (-.03, -.18), (-.045, -.2), (-.075, -.21), (-.075, -.49), (-.085, -.5), (-.2, -.5), (-.2, -.07)]
    fas = [K.sweep('fas', LOOP, FP, 'fascia_gray', cyclic=True)]
    for x0, x1, yf, yb, inn in RET:
        # each return is a boxed cornice: fascia on three sides and a flat underside
        path = [(x0, yb if inn < 0 else GYF if x0 < 10 else EYF, 9), (x0, yf, 9), (x1, yf, 9), (x1, yb if inn > 0 else GYF if x1 < 25 else EYF, 9)]
        fas.append(K.sweep('fasr', path, FP, 'fascia_gray'))
        fas.append(K.box('retsof', x0 + .1, x1 - .1, yf + .1, yb, 8.52, 8.56, 'fascia_gray'))
    put(K.join(fas, 'ext_fascia'), 'soffit', 'Fascia and cornice returns: gray, stepped profile', 'roof')
    put(K.sweep('ext_drip', LOOP, [(.012, -.076), (.012, -.15), (.022, -.165), (-.028, -.16), (-.028, -.076)], 'fascia_gray', cyclic=True), 'shingle', 'Drip edge at the roof perimeter', 'roof')
    sof = Acc(); SD = .47
    strips = [(-1.4, 21.4, -3.4, -2.72), (-1.4, -.72, -2.72, YS - .1), (20.62, 21.4, -2.72, -1.4), (20.62, EX0, -1.4, .48),
              (EX1, 57.9, -1.4, -.72), (56.42, 57.9, -.72, 23.1), (56.42, 61.0, 23.1, 23.48), (59.72, 61.0, 23.48, YN - .1), (XN - .25, 59.72, 51.62, YN - .1),
              (-.72, XS + .25, 47.02, YS - .1), (XS + .1, XS + .4, YS - .1, 57.4), (XN - .4, XN - .1, YN - .1, 57.4), (XS + .4, XN - .4, 56.35, 57.4),
              (EX0 + .1, EX1 - .1, EYF + .1, -2.09)]   # last one: under the entry gable's rakes, back to the gable wall
    for i, st in enumerate(strips):
        alongy = (st[3] - st[2]) > (st[1] - st[0])
        for p, ps in FA:
            for q in ps:
                q = inter(q, rect(*st))
                if q: sof.poly([(x, y, pz(p, x, y) - SD) for x, y in q], [(y, x) if alongy else (x, y) for x, y in q], (0, 0, -1))
    # flat soffits under the entry gable's side eaves, with the little closing cheeks up to the sloped soffit beside them
    for x0, x1, xe in ((EX0 + .1, 31.32, EX0), (40.28, EX1 - .1, EX1)):
        yb = .48 if x0 < 35 else -.72
        sof.poly([(x0, EYF + .1, 8.53), (x1, EYF + .1, 8.53), (x1, yb, 8.53), (x0, yb, 8.53)], [(EYF, x0), (EYF, x1), (yb, x1), (yb, x0)], (0, 0, -1))
        xc = EX0 if x0 < 35 else EX1; z1 = 9 + P * (yb + 1.5) - SD + .02
        xa, xb = sorted((xc, x0 if x0 < 35 else x1)); sof.poly([(xa, -1.42, 8.53), (xb, -1.42, 8.53), (xb, yb, 8.53), (xa, yb, 8.53)], [(-1.42, xa), (-1.42, xb), (yb, xb), (yb, xa)], (0, 0, -1))   # out to the cheek, past the end of the fascia
        sof.poly([(xc, -1.4, 8.53), (xc, yb, 8.53), (xc, yb, z1)], [(-1.4, 0), (yb, 0), (yb, z1 - 8.53)], (-1 if x0 < 35 else 1, 0, 0))
    put(sof.obj('ext_soffit', 'soffit'), 'soffit', 'Soffit: white vented aluminum', 'roof')

    # ================= gutters and downspouts =================
    def kprof(): return [(0, -.09), (0, -.47), (.25, -.47), (.29, -.44), (.31, -.36), (.38, -.24), (.4, -.17), (.41, -.09), (.395, -.075), (.37, -.09), (.36, -.17), (.27, -.4), (.03, -.43), (.03, -.09)]
    def cap(p, q, mat):
        """Closed end plate for a gutter run: p is the end, q the next point inward."""
        p, q = Vector(p), Vector(q); u = (p - q).normalized(); o = Vector((u.y, -u.x, 0)); A = Acc(); c = p + u * .004
        if in_roof(p + o * .2): o = -o
        A.poly([c + o * a + Vector((0, 0, b)) for a, b in kprof()[:9]], kprof()[:9], u); A.poly([c - u * .012 + o * a + Vector((0, 0, b)) for a, b in kprof()[:9]], kprof()[:9], -u)
        return A.obj('gcap', mat)
    def in_roof(v): return rz(v.x, v.y) is not None
    gut = []
    for i, pth in enumerate([[(GX0, YS - .15, 9), (GX0, -4.0, 9)], [(GX1, -3.55, 9), (GX1, -1.5, 9), (EX0, -1.5, 9), (EX0, -2.95, 9)],
                             [(EX1, -2.95, 9), (EX1, -1.5, 9), (58, -1.5, 9), (58, 23, 9), (61.1, 23, 9), (61.1, YN - .15, 9)]]):
        gut.append(K.sweep('gut', pth, kprof(), 'fascia_gray')); gut += [cap(pth[0], pth[1], 'fascia_gray'), cap(pth[-1], pth[-2], 'fascia_gray')]
    # splash guards in the two inside corners of the entry (front.jpg)
    for x, s in ((EX0, -1), (EX1, 1)):
        gut += [K.box('spl', *sorted((x + s * .36, x + s * 1.0)), -1.93, -1.91, 8.9, 9.22, 'fascia_gray'), K.box('spl', *sorted((x + s * .40, x + s * .42)), -2.45, -1.92, 8.9, 9.22, 'fascia_gray')]
    put(K.join(gut, 'ext_gutters'), 'soffit', 'Gutters: aluminum, K-style', 'roof')
    lg = [(XN - .05, 57.5, 9), (XS + .05, 57.5, 9)]
    put(K.join([K.sweep('gl', lg, kprof(), 'cage_white'), cap(lg[0], lg[1], 'cage_white'), cap(lg[1], lg[0], 'cage_white')], 'ext_gutter_lanai'), 'soffit', 'Gutter over the lanai: white aluminum, K-style', 'roof')
    def spout(ex, ey, nx, ny, wall, along):
        """ex,ey: outlet under the gutter. (nx,ny): outward. wall: distance from the outlet back to the pipe centre against the wall."""
        side = (-ny, nx, 0); b = lambda d, z, a=0: (ex - nx * d + side[0] * a, ey - ny * d + side[1] * a, z)
        o = [rtube('ds', [b(0, 8.56), b(0, 8.33), b(.05, 8.22), b(wall - .06, 7.72), b(wall, 7.6), b(wall, GRADE + .42), b(wall - .05, GRADE + .3), b(wall - .5, GRADE + .1)], .27, .19, side, 'cage_white')]
        for z in (6.9, 3.6, .9):
            c = b(wall, z); hx, hy = (.012 + .19 / 2 if nx else .15), (.012 + .19 / 2 if ny else .15); o.append(K.box('strap', c[0] - hx, c[0] + hx, c[1] - hy, c[1] + hy, z - .05, z + .05, 'cage_white', bevel=.004, seg=1))
        return o
    ds = spout(GX0 - .2, -1.75, -1, 0, .2 + GX0 * -1 - .75 - .1, 0)
    ds += spout(23.0, -1.7, 0, -1, 2.15 - .1, 0) + spout(57.2, -1.7, 0, -1, .95 - .1, 0) + spout(61.3, 24.05, 1, 0, 1.55 - .1, 0)
    ds += spout(61.3, 51.0, 1, 0, 1.55 - .1, 0) + spout(GX0 - .2, 46.5, -1, 0, .2 + .75 - .1, 0)
    ds += spout(13.58, 57.7, 0, 1, .35, 0) + spout(49.62, 57.7, 0, 1, .35, 0)   # on the outer lanai posts
    put(K.join(ds, 'ext_downspouts'), 'soffit', 'Downspouts: white aluminum', 'shell')

    # ================= stucco walls =================
    try: from parts.shell import holes as _h; HO = [(h['cut'], h['a'], h['b'], h['h0'], h['h1'], h['arch']) for h in _h() if h['ext']]
    except Exception as ex:
        print('exterior: shell.holes() not available, using the agreed values', ex); HO = None
    if HO is None:
        HO = []
        for c in K.CUTS:
            if c['k'] in ('gdoor', 'win', 'slider', 'block', 'obs', 'xdoor', 'entry'):
                a_, b_, h_, ar_ = c['a'], c['b'], c['h0'], c.get('arch'); m_ = (a_ + b_) / 2
                if ar_ and c['k'] == 'win' and c['c'] > .5: HO += [(c, a_, b_, h_, ar_ - .3, None), (c, a_, b_, ar_, c['h1'], ar_)]
                elif ar_ and c['k'] == 'win': HO += [(c, a_, a_ + 1.5, h_, ar_ - .3, None), (c, m_ - 2.1, m_ + 2.1, h_, ar_ - .3, None), (c, b_ - 1.5, b_, h_, ar_ - .3, None), (c, m_ - 2.1, m_ + 2.1, ar_, c['h1'], ar_)]
                else: HO.append((c, c['a'], c['b'], c['h0'], c['h1'], c.get('arch')))
    walls, wallsR, rev, sills, bands, frieze = Acc(), Acc(), Acc(), [], [], []
    ENV = K.ENV; n = len(ENV)
    def norm(i):
        a, b = Vector(ENV[i]), Vector(ENV[(i + 1) % n]); d = (b - a).normalized(); m = (a + b) / 2; nn = Vector((d.y, -d.x))
        return -nn if K.inside(*(m + nn * .05)) else nn
    N = [norm(i) for i in range(n)]
    def off(i, t):
        a, b = N[i - 1], N[i]; m = a + b; return Vector(ENV[i]) + m * (t / (1 + a.dot(b)))
    PO = [off(i, OUT) for i in range(n)]
    def hole_loop(a, b, h0, h1, arch, g=0):
        """Outline of an opening grown by g (used for bands)."""
        if arch is None: return [(a - g, h0 - g), (b + g, h0 - g), (b + g, h1 + g), (a - g, h1 + g)]
        c, rx, ry = (a + b) / 2, (b - a) / 2 + g, h1 - arch + g; m = 28
        return [(a - g, h0 - g), (b + g, h0 - g)] + [(c + rx * math.cos(math.pi * k / m), arch + ry * math.sin(math.pi * k / m)) for k in range(0 if arch - h0 + g > .01 else 1, m + (1 if arch - h0 + g > .01 else 0))]
    def exterior_holes(i):
        a, b = Vector(ENV[i]), Vector(ENV[(i + 1) % n]); r = []
        if abs(a.x - b.x) > .01 and abs(a.y - b.y) > .01:
            for w in K.H.get('envWin', []):
                w = w[0] if isinstance(w, (tuple, list)) else w
                if (Vector(w['p']) - a).length < .2: r.append((w, w['a'], w['b'], w['h0'], w['h1'], None, 1))
            return r
        for h in HO:
            c, h_a, h_b, h0, h1, ar = h[:6]
            if not isinstance(c, dict) or c.get('k') not in ('gdoor', 'win', 'slider', 'block', 'obs', 'xdoor', 'entry'): continue
            ax = 0 if c['d'] == 'X' else 1
            if abs(a[1 - ax] - c['c']) > .25 or abs(b[1 - ax] - c['c']) > .25: continue
            lo, hi = sorted((a[ax], b[ax]))
            if h_a < lo - .05 or h_b > hi + .05: continue
            s = [abs(v - a[ax]) for v in (h_a, h_b)]; r.append((c, min(s), max(s), h0, h1, ar, 1 if b[ax] > a[ax] else -1))
        return r
    per = 0; R = .05
    for i in range(n):
        a, b = PO[i], PO[(i + 1) % n]; d = (b - a).normalized(); L = (b - a).length; nn = N[i]; e0 = Vector(ENV[i]); shift = (e0 - a).dot(d)
        conv = [False, False]
        for k, (p, q) in enumerate(((i - 1, i), (i, (i + 1) % n))):
            da = (PO[(p + 1) % n] - PO[p]).normalized(); db = (PO[(q + 1) % n] - PO[q]).normalized(); cr = da.x * db.y - da.y * db.x; cc = N[p].dot(db) < 0; conv[k] = cc and abs(N[p].dot(N[q])) < .1   # square corners only: they get the rounded piece below, the bay's angled ones meet edge to edge
        s0, s1 = (R if conv[0] else 0), (L - R if conv[1] else L)
        fn = lambda s, z, a=a, d=d: (a.x + d.x * s, a.y + d.y * s, z)
        nv = (nn.x, nn.y, 0); base = per
        hs = [(c, x0 + shift, x1 + shift, h0, h1, ar) for c, x0, x1, h0, h1, ar, _ in exterior_holes(i)]
        mid = (a + b) / 2
        # top of wall: just above the soffit line, following the roof
        def ztop(s, a=a, d=d, nn=nn):
            p = a + d * s; z = rz(p.x + nn.x * .02, p.y + nn.y * .02)
            return 9.05 if z is None else z - SD + .06
        pts = [s0 + (s1 - s0) * k / 200 for k in range(201)]; prof = [(s, ztop(s)) for s in pts]
        if mid.y > 46.9: prof = [(s, 9.08 if XS + .35 < (a + d * s).x < XN - .35 else z) for s, z in prof]
        if i in (3, 4, 5) or (32.5 < mid.x < 39 and mid.y < 5): prof = [(s, 9.72) for s, _ in prof]
        elif -1 < mid.y < 5: prof = [(s, min(z, 9.72)) for s, z in prof]   # beside the entry: what is above this is inside the portico roof
        keep = [prof[0]]
        for k in range(1, 200):
            (x0, z0), (x1, z1), (x2, z2) = keep[-1], prof[k], prof[k + 1]
            if abs((z1 - z0) / (x1 - x0) - (z2 - z1) / (x2 - x1)) > 1e-4: keep.append(prof[k])
        keep.append(prof[-1]); SPL = 9.1
        hl = []
        for c, x0, x1, h0, h1, ar in hs:
            living = ar is not None and abs(c['c']) < .01
            top_z = min(h1, 8.62) if living else h1   # the eave of the model is lower than this arch: never cut the stucco above the soffit
            hl.append((c, hole_loop(x0, x1, max(h0, -.02), top_z, ar), (x0, x1, max(h0, -.02), top_z, ar)))
        tall = max([max(z for _, z in l) for _, l, _ in hl] + [0]); split = SPL if tall < SPL else tall + .02
        if max(z for _, z in keep) < 9.8: split = 99   # low walls stay in one piece up to the soffit: a thin strip above the cut gets no lightmap of its own and bakes as a flat, wrong shade
        dz = -.0005 * (2 if i == n - 1 else i % 2)   # keeps the upper walls apart at the corners, so each is one broad face with its own lightmap
        kx = []   # the top profile with the points where it crosses the split height
        for k, (s_, z_) in enumerate(keep):
            if k and (keep[k - 1][1] - split) * (z_ - split) < -1e-9: ps, pq = keep[k - 1]; kx.append((ps + (s_ - ps) * (split - pq) / (z_ - pq), split))
            kx.append((s_, z_))
        low = []
        for s_, z_ in ((s_, min(z_, split)) for s_, z_ in kx):
            if len(low) > 1 and low[-1][1] == low[-2][1] == z_: low.pop()
            low.append((s_, z_))
        walls.flat([(s0, GRADE), (s1, GRADE)] + low[::-1], [l for _, l, _ in hl], fn, lambda s, z, B=base: (B + s, z), nv)
        for k in range(1, len(kx)):
            (sa, za), (sb, zb) = kx[k - 1], kx[k]
            if max(za, zb) < split + .01 or sb - sa < 1e-4: continue
            q = [(sa, split), (sb, split)] + ([(sb, zb)] if zb > split + 1e-4 else []) + ([(sa, za)] if za > split + 1e-4 else [])
            wallsR.poly([fn(v[0], v[1] + dz) for v in q], [(base + v[0], v[1]) for v in q], nv)
        # rounded stucco corner to the next wall
        if conv[1]:
            nx = N[(i + 1) % n]; ctr = b - (nn + nx) * R if abs(nn.dot(nx)) < .1 else None
            if ctr is not None:
                m = 4; arc = [ctr + (nn * math.cos(t) + nx * math.sin(t)) * R for t in [math.pi / 2 * k / m for k in range(m + 1)]]
                for A, zlo, zhi in ((walls, GRADE, min(split, keep[-1][1])), (wallsR, split, keep[-1][1])):
                    if zhi > zlo + .02:
                        if A is wallsR: zlo -= .0015; zhi -= .0015
                        for k in range(m): A.poly([(*arc[k], zlo), (*arc[k + 1], zlo), (*arc[k + 1], zhi), (*arc[k], zhi)], [(base + L - R + .02 * k, zlo), (base + L - R + .02 * (k + 1), zlo), (base + L - R + .02 * (k + 1), zhi), (base + L - R + .02 * k, zhi)], (*(nn + nx), 0))
        # cap between the outer face and the interior wall: no light leaks, and a clean top when the roof is lifted
        ia, ib = off(i, .02), off((i + 1) % n, .02)
        ra, rb = off(i, OUT - .006), off((i + 1) % n, OUT - .006); rev.poly([(*ra, 8.97), (*rb, 8.97), (*ib, 8.97), (*ia, 8.97)], [(base, 0), (base + L, 0), (base + L, .73), (base, .73)], (0, 0, 1))
        for c, l, (x0, x1, h0, h1, ar) in hl:
            dep = 0.40; k = c.get('k'); cx = sum(p[0] for p in l) / len(l); cz = (min(p[1] for p in l) + max(p[1] for p in l)) / 2; run = 0
            for j in range(len(l)):
                (sa, za), (sb, zb) = l[j - 1], l[j]; w = math.hypot(sb - sa, zb - za); ms, mz = (sa + sb) / 2, (za + zb) / 2; pn = Vector((-(zb - za), sb - sa))
                if pn.x * (cx - ms) + pn.y * (cz - mz) < 0: pn = -pn
                A, B = Vector(fn(sa, za)), Vector(fn(sb, zb)); back = Vector((nn.x, nn.y, 0)) * -dep
                rev.poly([A, B, B + back, A + back], [(run, 0), (run + w, 0), (run + w, dep), (run, dep)], (d.x * pn.x, d.y * pn.x, pn.y)); run += w
            front = c['d'] == 'X' and c['c'] < 6 if 'd' in c else False
            if k == 'gdoor' or k == 'slider' or k == 'xdoor': continue
            if front: bands.append((fn, nn, d, c, (x0, x1, h0, h1, ar)))
            else:
                # raised white stucco sill (propane.jpg, equipment.jpg, northside.jpg)
                S = Acc(); g = .12; z0, z1 = h0 - .3, h0 - .005; o1, o2 = .12, .09
                P3 = lambda s, z, o: Vector(fn(s, z)) + Vector((nn.x, nn.y, 0)) * o
                x0g, x1g = x0 - g, x1 + g; nz = Vector((nn.x, nn.y, 0)); dz = Vector((d.x, d.y, 0))
                S.poly([P3(x0g, z0, o2), P3(x1g, z0, o2), P3(x1g, z1 - .03, o1), P3(x0g, z1 - .03, o1)], [(0, 0), (x1 - x0, 0), (x1 - x0, .3), (0, .3)], nz)
                S.poly([P3(x0g, z1 - .03, o1), P3(x1g, z1 - .03, o1), P3(x1g, z1, o1 - .03), P3(x0g, z1, o1 - .03)], [(0, 0), (x1 - x0, 0), (x1 - x0, .04), (0, .04)], nz + Vector((0, 0, 1)))
                S.poly([P3(x0g, z1, o1 - .03), P3(x1g, z1, o1 - .03), P3(x1g, z1, 0), P3(x0g, z1, 0)], [(0, 0), (x1 - x0, 0), (x1 - x0, .1), (0, .1)], (0, 0, 1))
                S.poly([P3(x0g, z0, o2), P3(x1g, z0, o2), P3(x1g, z0, 0), P3(x0g, z0, 0)], [(0, 0), (x1 - x0, 0), (x1 - x0, .1), (0, .1)], (0, 0, -1))
                for xg, sg in ((x0g, -1), (x1g, 1)): S.poly([P3(xg, z0, 0), P3(xg, z0, o2), P3(xg, z1 - .03, o1), P3(xg, z1, o1 - .03), P3(xg, z1, 0)], [(0, 0), (.1, 0), (.12, .27), (.1, .3), (0, .3)], dz * sg)
                sills.append(S.obj('sill', 'stucco_white'))
        per += L
    put(walls.obj('ext_walls', 'stucco_white', smooth=True, weld=True), *SW, 'shell', 'exterior')
    put(K.join([rev.obj('ext_reveals', 'stucco_white')] + sills, 'ext_reveals'), 'stucco', 'Stucco returns and sills at the windows and doors', 'shell', 'exterior')
    put(wallsR.obj('ext_walls_upper', 'stucco_white', smooth=True, weld=True), 'stucco', 'Gable end and upper wall: stucco', 'roof', 'exterior')

    # ---- raised gray bands. One slab per wall: union outline minus the openings
    def slab(fn, nn, outer, holes, o0, o1, mat, name='band', ch=.02):
        """Plate standing o1 off the wall with a small chamfer; outline and holes in wall coordinates."""
        A = Acc(); nz = Vector((nn.x, nn.y, 0)); P3 = lambda s, z, o: Vector(fn(s, z)) + nz * o
        def shrink(l, t):   # inset of a mostly smooth ring
            if sum(l[i - 1][0] * l[i][1] - l[i][0] * l[i - 1][1] for i in range(len(l))) < 0: t = -t
            r = []
            for i in range(len(l)):
                a, b, c = Vector(l[i - 1]), Vector(l[i]), Vector(l[(i + 1) % len(l)]); u, v = (b - a).normalized(), (c - b).normalized(); n0, n1 = Vector((-u.y, u.x)), Vector((-v.y, v.x)); r.append(tuple(b + (n0 + n1) * (t / max(.2, 1 + n0.dot(n1)))))
            return r
        def side(l, inner, sgn):
            run = 0; ar = sum(l[i - 1][0] * l[i][1] - l[i][0] * l[i - 1][1] for i in range(len(l)))
            for i in range(len(l)):
                p, q, p2, q2 = l[i - 1], l[i], inner[i - 1], inner[i]; w = math.dist(p, q); t = Vector((q[1] - p[1], p[0] - q[0])).normalized() * (1 if ar > 0 else -1) * sgn
                b3 = Vector(fn(1, 0)) - Vector(fn(0, 0)); m = b3 * t.x + Vector((0, 0, t.y))
                A.poly([P3(*p, o0), P3(*q, o0), P3(*q, o1 - ch), P3(*p, o1 - ch)], [(run, 0), (run + w, 0), (run + w, o1), (run, o1)], m)
                A.poly([P3(*p, o1 - ch), P3(*q, o1 - ch), P3(*q2, o1), P3(*p2, o1)], [(run, 0), (run + w, 0), (run + w, .03), (run, .03)], m + nz); run += w
        oi = shrink(outer, ch); hi = [shrink(h, -ch) for h in holes]
        A.flat(oi, hi, lambda s, z: P3(s, z, o1), lambda s, z: (s, z), nz); side(outer, oi, 1)
        for h, h2 in zip(holes, hi): side(h, h2, -1)
        return A.obj(name, mat, smooth=True, weld=True)
    BW, BO = .46, .09; done = set(); grp = {}
    for b in bands: grp.setdefault(b[3]['c'], []).append(b)
    gb = []
    for c, bs in grp.items():
        fn, nn = bs[0][0], bs[0][1]; H4 = [b[4] for b in bs]; x0, x1 = min(h[0] for h in H4), max(h[1] for h in H4); lo = min(h[2] for h in H4); ar = next((h for h in H4 if h[4] is not None), None); sh = max(h[3] for h in H4 if h is not ar) if len(H4) > 1 else ar[4]
        door = bs[0][3]['k'] == 'entry'; zlo = GRADE if door else lo - BW; m = 32
        cx, rx, ry = (ar[0] + ar[1]) / 2, (ar[1] - ar[0]) / 2 + BW, ar[3] - ar[4] + (BW if c > .5 else .3); spring = ar[4]
        arc = [(cx + rx * math.cos(math.pi * k / m), spring + ry * math.sin(math.pi * k / m)) for k in range(m + 1)]
        if x1 + BW > ar[1] + BW + .1:   # sidelights: shoulders at their own head height
            zt = sh + BW; t = math.asin(min(1, (zt - spring) / ry)); arc = [(cx + rx * math.cos(a), spring + ry * math.sin(a)) for a in [t + (math.pi - 2 * t) * k / m for k in range(m + 1)]]; arc = [(x1 + BW, zt)] + arc + [(x0 - BW, zt)]
        outl = [(x0 - BW, zlo), (x1 + BW, zlo)] + arc
        hh = [hole_loop(*h) for h in H4]
        if door:   # legs run to the porch floor: open at the bottom, so the outline goes round the opening
            hx = hole_loop(*H4[0])[2:]; outl = [(x0 - BW, 0), (x0, 0)] + hx[::-1][0:] + [(x1, 0), (x1 + BW, 0)] + arc; hh = []
            u = []
            for q in outl:
                if not u or math.dist(q, u[-1]) > 1e-3: u.append(q)
            outl = u
        gb.append(slab(fn, nn, outl, hh, 0, BO, 'stucco_gray'))
    # garage head band, spanning between the two half columns
    f = lambda s, z: (s, -2.75, z); FN = Vector((0, -1))
    gb.append(slab(f, FN, [(.55, 7.0), (19.35, 7.0), (19.35, 7.92), (.55, 7.92)], [], 0, BO, 'stucco_gray'))
    put(K.join(gb, 'ext_bands'), 'xpaint', 'Raised stucco bands, painted gray', 'shell')
    # ---- frieze boards under the front eaves and up the gable rakes
    fr = []; t = .72
    def rake(y, x0, x1, xa, za, sl, wd):
        z = lambda x: za - sl * abs(x - xa) - SD + .03
        return slab(lambda s, zz, y=y: (s, y, zz), FN, [(x0, z(x0)), (x0, z(x0) - wd), (xa, za - SD + .03 - wd), (x1, z(x1) - wd), (x1, z(x1)), (xa, za - SD + .03)], [], 0, .06, 'fascia_gray')
    fr.append(rake(-2.75, -.7, 20.6, 10, 9 + P * 11.5, P, t))
    fr.append(rake(-2.1, 31.33, 40.27, 35.8, ERZ, EP, .6))
    # the wide board over the dining window (front.jpg). The arch of the model reaches almost to the soffit, so the board stops behind the raised band round the arch
    zb = 8.4; top_a = [(*sorted((b[0](b[4][0], 0)[0], b[0](b[4][1], 0)[0])), *b[4][2:]) for b in bands if b[3]['k'] == 'win' and b[3]['c'] > .5 and b[4][4] is not None]; cut = []
    for x0, x1, h0, h1, ar in top_a:
        rx, ry = (x1 - x0) / 2 + BW * .6, h1 - ar + BW * .6
        if ar + ry > zb: t0 = math.asin((zb - ar) / ry); cut = [((x0 + x1) / 2 - rx * math.cos(a), ar + ry * math.sin(a)) for a in [t0 + (math.pi - 2 * t0) * k / 24 for k in range(25)]]
    fr.append(slab(lambda s, z: (s, .45, z), FN, [(20.67, zb)] + cut + [(31.3, zb), (31.3, 9.36), (20.67, 9.36)], [], 0, .05, 'fascia_gray'))
    put(K.join(fr, 'ext_frieze'), 'xpaint', 'Frieze boards under the eaves, painted gray', 'roof')

    # ================= lanai side gables =================
    A = Acc()
    for x, s, yb in ((XS + .3, -1, 47.05), (XN - .3, 1, 51.65)):
        zt = lambda y: 9 + P * (57.5 - y) - SD + .05
        zl = 8.32   # sits on the pool part's end wall
        q = [(yb, zl), (57.28, zl), (57.28, zt(57.28)), (yb, zt(yb))]; A.poly([(x - s * .4, *v) for v in q], q, (-s, 0, 0))
        # the outside is one face from the roof down over that end wall to the screen frame, so no line shows where the two parts meet
        q = [(yb, 7.59), (56.77, 7.59), (56.77, 7.74), (57.28, 7.74), (57.28, zt(57.28)), (yb, zt(yb))]; A.poly([(x, *v) for v in q], q, (s, 0, 0))
        A.poly([(x, yb, 7.59), (x, 56.77, 7.59), (x - s * .05, 56.77, 7.59), (x - s * .05, yb, 7.59)], [(yb, 0), (56.77, 0), (56.77, .05), (yb, .05)], (0, 0, -1))
        A.poly([(x, yb, zl), (x, 57.28, zl), (x - s * .4, 57.28, zl), (x - s * .4, yb, zl)], [(yb, 0), (57.3, 0), (57.3, .4), (yb, .4)], (0, 0, -1))
    put(A.obj('ext_lanai_gables', 'stucco_white'), 'stucco', 'Stucco gable over the lanai end', 'roof', 'exterior')

    # ================= portico =================
    BZ, CZ, FY = 7.75, 9.7, -2.1; A = Acc(); X0, X1 = 31.3, 40.3; uv = lambda s, z: (s, z)
    zt = lambda x: ERZ - EP * abs(x - 35.8) - SD + .06
    A.flat([(X0, BZ), (X0 + 1.45, BZ), (X0 + 1.45, 8.5), (X1 - 1.45, 8.5), (X1 - 1.45, BZ), (X1, BZ), (X1, zt(X1)), (35.8, zt(35.8)), (X0, zt(X0))], [], lambda s, z: (s, FY, z), uv, (0, -1, 0))
    for xo, xi, yb, s in ((X0, X0 + 1.45, .45, 1), (X1, X1 - 1.45, -.75, -1)):
        A.poly([(xo, FY, BZ), (xo, yb, BZ), (xo, yb, 8.7), (xo, FY, 8.7)], [(FY, BZ), (yb, BZ), (yb, 8.7), (FY, 8.7)], (-s, 0, 0))
        A.poly([(xi, FY, BZ), (xi, yb, BZ), (xi, yb, CZ), (xi, FY + .5, CZ), (xi, FY + .5, 8.5), (xi, FY, 8.5)], [(FY, BZ), (yb, BZ), (yb, CZ), (FY + .5, CZ), (FY + .5, 8.5), (FY, 8.5)], (s, 0, 0))
        A.poly([(xo, FY, BZ), (xi, FY, BZ), (xi, yb, BZ), (xo, yb, BZ)], [(xo, 0), (xi, 0), (xi, yb - FY), (xo, yb - FY)], (0, 0, -1))
    A.poly([(X0 + 1.45, FY, 8.5), (X1 - 1.45, FY, 8.5), (X1 - 1.45, FY + .5, 8.5), (X0 + 1.45, FY + .5, 8.5)], [(X0, 0), (X1, 0), (X1, .5), (X0, .5)], (0, 0, -1))
    A.poly([(X0 + 1.45, FY + .5, 8.5), (X1 - 1.45, FY + .5, 8.5), (X1 - 1.45, FY + .5, CZ), (X0 + 1.45, FY + .5, CZ)], [(X0, 8.5), (X1, 8.5), (X1, CZ), (X0, CZ)], (0, 1, 0))
    put(A.obj('ext_portico', 'stucco_white'), 'stucco', 'Entry portico: beam and gable, stucco', 'roof', 'exterior')
    A = Acc(); q = [(X0 + 1.4, FY + .5), (X1 - 1.4, FY + .5), (X1 - 1.4, 4.27), (X0 + 1.4, 4.27)]; A.poly([(x, y, CZ) for x, y in q], q, (0, 0, -1))
    put(A.obj('ext_portico_ceiling', 'stucco_white'), 'stucco', 'Entry portico ceiling', 'roof')
    def column(x, y, z0, z1, r, half=False, name='col'):
        """Round stucco column: torus base, slight taper, ring and cushion capital (front.jpg)."""
        tor = lambda rc, zc, rr, m=5: [(rc + rr * math.sin(math.pi * k / m), zc - rr * math.cos(math.pi * k / m)) for k in range(m + 1)]
        pr = [(0, z0), (r * 1.2, z0), (r * 1.2, z0 + .12)] + tor(r * 1.08, z0 + .2, .075) + [(r * 1.05, z0 + .29), (r, z0 + .33), (r, z0 + (z1 - z0) * .35), (r * .95, z1 - .52)] + tor(r * .95, z1 - .47, .03, 4) + [(r * .95, z1 - .38), (r * .97, z1 - .33)] + tor(r * 1.0, z1 - .23, .085) + [(r * 1.12, z1 - .13), (r * 1.17, z1 - .1), (r * 1.17, z1 - .01), (0, z1 - .01)]
        return lathe(name, x, y, pr, 'stucco_gray', 28 if half else 44, math.pi if half else 0, 2 * math.pi)
    for i, x in enumerate((X0 + .725, X1 - .725)):
        o = [column(x, FY + .725, GRADE + .45, BZ, .56), K.box('pl', x - .72, x + .72, FY + .005, FY + 1.445, GRADE, GRADE + .45, 'stucco_gray', bevel=.02)]
        put(K.join(o, 'ext_column_%d' % i), 'stucco', 'Entry column: round, gray stucco', 'shell')

    # ================= garage front corners: plinth, half column, block =================
    wp = []; hc = []
    for x0, x1 in ((-.75, .75), (19.15, 20.65)):
        wp += [K.box('pl', x0, x1, -3.48, -2.74, GRADE, 1.45, 'stucco_white', bevel=.025), K.box('bl', x0, x1, -3.48, -2.74, 7.35, 8.54, 'stucco_white', bevel=.02)]
        hc.append(column((x0 + x1) / 2, -2.75, 1.45, 7.35, .6, half=True))
    put(K.join(wp, 'ext_garage_piers'), 'stucco', 'Garage corner piers: plinth and block, stucco', 'shell', 'exterior')
    put(K.join(hc, 'ext_garage_half_columns'), 'stucco', 'Half-round column beside the garage door, gray stucco', 'shell')

    # ================= garage door, outside face =================
    A = Acc(); gy = -2.36; gx0, gx1, gz0, gz1 = 1.9, 17.9, 0.02, 7.0; nsec, ncol = 4, 8; sh = (gz1 - gz0) / nsec; NY = (0, -1, 0)
    def ring(r0, d0, r1, d1):
        c0 = [(r0[0], gy + d0, r0[2]), (r0[1], gy + d0, r0[2]), (r0[1], gy + d0, r0[3]), (r0[0], gy + d0, r0[3])]; c1 = [(r1[0], gy + d1, r1[2]), (r1[1], gy + d1, r1[2]), (r1[1], gy + d1, r1[3]), (r1[0], gy + d1, r1[3])]
        for k in range(4):
            q = [c0[k - 1], c0[k], c1[k], c1[k - 1]]; A.poly(q, [(v[0], v[2]) for v in q], NY)
    ins = lambda r, t: (r[0] + t, r[1] - t, r[2] + t, r[3] - t)
    pw = (gx1 - gx0 - .3) / ncol
    for s in range(nsec):
        z0, z1 = gz0 + s * sh, gz0 + (s + 1) * sh; zb, ztp = z0 + (.012 if s else 0), z1 - .012
        cs = [gx0 + .15 + pw * k for k in range(ncol + 1)]; mx, mz = .13, .27
        pr = [(cs[k] + mx, cs[k + 1] - mx, z0 + mz, z1 - mz) for k in range(ncol)]
        A.flat([(gx0, zb + .02), (gx1, zb + .02), (gx1, ztp - .02), (gx0, ztp - .02)], [[(r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3])] for r in pr], lambda x, z: (x, gy, z), uv, NY)
        # rolled section edges with a shadow line between them
        for za, da, zc, dc in ((zb, .045, zb + .02, 0), (ztp - .02, 0, ztp, .045), (ztp, .045, ztp + .024 if s < nsec - 1 else ztp, .045)):
            if zc > za: A.poly([(gx0, gy + da, za), (gx1, gy + da, za), (gx1, gy + dc, zc), (gx0, gy + dc, zc)], [(gx0, za), (gx1, za), (gx1, zc), (gx0, zc)], NY)
        for r in pr:
            r1, r2, r3 = ins(r, .03), ins(r, .055), ins(r, .14); ring(r, 0, r1, .03); ring(r1, .03, r2, .03); ring(r2, .03, r3, .004)
            A.poly([(r3[0], gy + .004, r3[2]), (r3[1], gy + .004, r3[2]), (r3[1], gy + .004, r3[3]), (r3[0], gy + .004, r3[3])], [(r3[0], r3[2]), (r3[1], r3[2]), (r3[1], r3[3]), (r3[0], r3[3])], NY)
    gd = [A.obj('gd', 'door_white'), K.box('seal', gx0 + .01, gx1 - .01, gy - .01, gy + .12, -.02, .035, 'rubber')]
    for a, b, c, e in ((gx0, gx0 + .09, 0, 7), (gx1 - .09, gx1, 0, 7), (gx0 + .09, gx1 - .09, 6.91, 7)): gd.append(K.box('stop', a, b, gy - .1, gy - .015, c, e, 'trim_white', bevel=.008))
    put(K.join(gd, 'ext_garage_door'), 'gdoor', 'Garage door: 16 ft white steel sectional, raised panels', 'shell')

    # ================= coach lights and house number =================
    def lantern(x, y, z):
        bm_, o = 'black_metal', []; c = y - .42
        o.append(K.cyl('bp', x, y - .035, z + .1, .07, .17, bm_, n=24, bevel=.012, axis='Y'))
        o.append(K.tube('arm', [(x, y - .05, z + .16), (x, y - .2, z + .3), (x, c, z + .32), (x, c, z + .22)], .022, bm_, bend=1))
        o.append(lathe('hood', x, c, [(0, z + .085), (.2, z + .085), (.215, z + .095), (.2, z + .11), (.09, z + .2), (.035, z + .22), (.03, z + .26), (0, z + .27)], bm_, 24))
        for k in range(6):
            a = math.pi / 3 * k; px, py = x + .165 * math.cos(a), c + .165 * math.sin(a); o.append(K.cyl('rod', px, py, z - .3, z + .09, .012, bm_, n=8))
        o.append(lathe('foot', x, c, [(0, z - .37), (.03, z - .36), (.05, z - .335), (.19, z - .32), (.195, z - .3), (.17, z - .29), (0, z - .29)], bm_, 24))
        o.append(lathe('glass', x, c, [(0, z - .285), (.115, z - .285), (.12, z - .27), (.12, z + .06), (.115, z + .08), (0, z + .08)], 'glass_obscure', 24))
        return o
    for i, x in enumerate((0.0, 19.9)): put(K.join(lantern(x, -3.48, 7.98), 'ext_coach_light_%d' % i), 'lights', 'Coach light: black lantern', 'light')
    cu = bpy.data.curves.new('n514', 'FONT'); cu.body = '514'; cu.size = .42; cu.extrude = .014; cu.offset = .008; cu.bevel_depth = .004; cu.bevel_resolution = 0; cu.resolution_u = 4; cu.align_x = 'CENTER'; cu.space_character = 1.12
    o = K._curve('ext_number', cu, 'black_metal')
    o.data.transform(Matrix.Translation((20.2, -4.15 + .075 - .018, 8.515)) @ Matrix.Rotation(math.pi / 2, 4, 'X')); K.box_uv(o.data); o.data.set_sharp_from_angle(angle=math.radians(35))
    put(o, 'xpaint', 'House number 514', 'roof')

    # ================= skylights =================
    ang = math.atan(P)
    for i, (x, y) in enumerate(SKY):
        z = 9 + P * (57.5 - y); m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(-ang, 4, 'X')   # local: x across, y down the slope, z off the roof
        hx, hy = 1.008, 1.808 / math.cos(ang); t = .11; o = []
        for x0, x1, y0, y1 in ((-hx - t, hx + t, -hy - t, -hy), (-hx - t, hx + t, hy, hy + t), (-hx - t, -hx, -hy, hy), (hx, hx + t, -hy, hy)):
            o.append(K.box('curb', x0, x1, y0, y1, -.03, .3, 'trim_white', bevel=.006, seg=1))
        of = local(o, m); fr2 = []
        for x0, x1, y0, y1 in ((-hx - t - .04, hx + t + .04, -hy - t - .04, -hy + .06), (-hx - t - .04, hx + t + .04, hy - .06, hy + t + .04), (-hx - t - .04, -hx + .06, -hy + .06, hy - .06), (hx - .06, hx + t + .04, -hy + .06, hy - .06)):
            fr2.append(K.box('frame', x0, x1, y0, y1, .302, .4, 'frame_alu', bevel=.012))
        for x0, x1, y0, y1 in ((-hx - .55, hx + .55, -hy - .75, -hy - t), (-hx - .4, hx + .4, hy + t, hy + .6), (-hx - .4, -hx - t, -hy - t, hy + t), (hx + t, hx + .4, -hy - t, hy + t)):
            fr2.append(K.box('flash', x0, x1, y0, y1, .003, .018, 'equip_gray'))
        local(fr2, m); put(K.join(of + fr2, 'ext_skylight_%d' % i), 'skylight', 'Skylight over the family room: curb and frame', 'roof')
        g = K.box('ext_skylight_glass_%d' % i, -hx + .05, hx - .05, -hy + .05, hy - .05, .335, .365, 'glass_clear'); local([g], m); put(g, 'skylight', 'Skylight over the family room: glass', 'roof')

    # ================= chimney chase =================
    x0, x1, y0, y1 = CHX - CHW / 2, CHX + CHW / 2, CHY - CHD / 2, CHY + CHD / 2; zb = 9 + P * (57.5 - y1) - .15
    o = [K.box('chase', x0, x1, y0, y1, zb, CHT - .3, 'stucco_white', bevel=.03), K.box('crown', x0 - .035, x1 + .035, y0 - .035, y1 + .035, CHT - .32, CHT - .12, 'stucco_white', bevel=.02), K.box('crown2', x0 - .07, x1 + .07, y0 - .07, y1 + .07, CHT - .13, CHT, 'stucco_white', bevel=.02)]
    put(K.join(o, 'ext_chase'), 'chase', 'Chimney chase: framed, stucco finish', 'roof', 'exterior')
    o = [K.box('cover', x0 - .1, x1 + .1, y0 - .1, y1 + .1, CHT - .1, CHT + .035, 'galvanized', bevel=.012)]
    o.append(lathe('collar', CHX, CHY, [(.8, CHT + .03), (.62, CHT + .12), (.6, CHT + .32), (0, CHT + .32)], 'galvanized', 36))
    o.append(lathe('cap', CHX, CHY, [(0, CHT + .32), (.58, CHT + .32), (.58, CHT + .55), (.74, CHT + .56), (.76, CHT + .6), (.76, CHT + .82), (.72, CHT + .87), (.3, CHT + .95), (0, CHT + .97)], 'equip_charcoal', 36))
    # small louvred vent on the pool side, low on the chase (chimney.jpg)
    vz = zb + 1.75; vx = CHX - .1
    o.append(K.box('lv', vx - .2, vx + .2, y1 - .01, y1 + .05, vz - .2, vz + .2, 'plastic_white', bevel=.01))
    for k in range(4): o.append(K.box('lv', vx - .15, vx + .15, y1 + .045, y1 + .075, vz - .15 + k * .085, vz - .11 + k * .085, 'equip_gray', bevel=.004, seg=1))
    # step flashing round the base
    for a, b in (((x0 - .012, x1 + .012, y1, y1 + .012), 0), ((x0 - .012, x1 + .012, y0 - .012, y0), 1)):
        yy = y1 if b == 0 else y0; zz = 9 + P * (57.5 - yy); o.append(K.box('fl', *a, zz - .1, zz + .3, 'equip_gray'))
    A = Acc()
    for xx, s in ((x0 - .012, -1), (x1 + .012, 1)):
        za, zc = [9 + P * (57.5 - v) for v in (y0, y1)]; A.poly([(xx, y0 - .012, za - .1), (xx, y1 + .012, zc - .1), (xx, y1 + .012, zc + .3), (xx, y0 - .012, za + .3)], [(0, 0), (3, 0), (3, .4), (0, .4)], (s, 0, 0))
    o.append(A.obj('fls', 'equip_gray'))
    put(K.join(o, 'ext_chase_cap'), 'chase', 'Chase cover, flashing and round termination cap', 'roof')

    # ================= roof vents and plumbing pipes (positions approximate) =================
    def on_roof(x, y):
        e = .01; z = rz(x, y); g = Vector((rz(x + e, y) - rz(x - e, y), rz(x, y + e) - rz(x, y - e))) / (2 * e); d = -g.normalized()
        vy = Vector((d.x, d.y, -g.length)).normalized(); vx = Vector((-d.y, d.x, 0)) * -1; vz = vx.cross(vy)
        if vz.z < 0: vx = -vx; vz = -vz
        return Matrix((( vx.x, vy.x, vz.x, x), (vx.y, vy.y, vz.y, y), (vx.z, vy.z, vz.z, z), (0, 0, 0, 1)))
    vv = []
    for x, y in ((22.5, 34.8), (32.8, 34.8), (19.2, 26.0)):
        m = on_roof(x, y); V = [(-1.9, -.5, 0), (1.9, -.5, 0), (1.9, .5, .0), (-1.9, .5, .0), (-1.85, -.42, .1), (1.85, -.42, .1), (1.85, .5, .27), (-1.85, .5, .27)]
        b = K.mesh('v', V, [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 'equip_charcoal'); fl = K.box('vf', -2.15, 2.15, -.75, .55, .004, .02, 'equip_charcoal')
        gr = [K.box('vg', -1.8 + k * .3, -1.62 + k * .3, .5, .51, .06, .22, 'plastic_black') for k in range(12)]
        vv += local([b, fl] + gr, m)
    put(K.join(vv, 'ext_roof_vents'), 'shingle', 'Attic vents: low profile (positions approximate)', 'roof')
    pp = []
    for x, y in ((56.8, 40.0), (56.2, 30.0), (9.0, 38.5), (24.8, 20.5)):
        z = rz(x, y); m = on_roof(x, y); pp.append(K.cyl('pv', x, y, z - .3, z + .95, .1, 'equip_gray', n=20)); pp.append(K.cyl('pi', x, y, z + .951, z + .953, .08, 'plastic_black', n=20))
        fl = K.box('pf', -.45, .45, -.5, .5, .004, .018, 'equip_gray'); local([fl], m); pp += [fl, K.cyl('boot', x, y, z - .08, z + .28, .2, 'rubber', r2=.105, n=24)]
    put(K.join(pp, 'ext_vent_pipes'), 'shingle', 'Plumbing vent pipes (positions approximate)', 'roof')
