"""Everything that fills an opening: windows, blinds, glass block, sliders, front doors, exterior doors, interior doors, casings, hardware.
Every piece is modelled in its wall's own frame: u along the wall, d out of the wall (into the room for exterior walls), z up.
Objects keep that frame as their transform, so equal windows, blinds and leaves share one mesh.
Door leaves: origin on the hinge pin. Props: hinge_open = radians from closed to the pose drawn; hinge_swing = radians it can open to (sign = direction).
Hole sizes and wall faces belong to shell.py (holes, wall_faces); the numbers here match it."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
K = None

# Arched fronts: lower lights [a, b, h0, h1] and the half-round (centre, rx, spring, ry), from the openings in data.js and fixes.js. Same split as shell.holes().
def arched():
    q = {c['c']: c for c in K.CUTS if c.get('arch')}; D, L, E = q[1.2], q[0], q[5]; m = lambda c: (c['a'] + c['b']) / 2; ar = lambda c, rx: (m(c), rx, c['arch'], c['h1'] - c['arch']); t = round(L['arch'] - L['gap'], 3)
    return {'dining': dict(c=1.2, lights=[(D['a'], D['b'], D['h0'], round(D['arch'] - D['gap'], 3))], arch=ar(D, (D['b'] - D['a']) / 2)),
            'living': dict(c=0, lights=[(L['a'], L['a'] + 1.5, L['h0'], t), (m(L) - 2.1, m(L) + 2.1, L['h0'], t), (L['b'] - 1.5, L['b'], L['h0'], t)], arch=ar(L, 2.1)),
            'entry': dict(c=5, lights=[(E['a'], E['b'], 0, 6.85)], arch=ar(E, (E['b'] - E['a']) / 2))}
JT, LT, DH = .06, .115, 6.8      # jamb thickness, leaf thickness, cut height

# ---------- piece builder ----------
class G:
    def __init__(s): s.V, s.F, s.MI, s.mats = [], [], [], []
    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def add(s, V, F, mat, fix=False, bevel=0, seg=1):
        if fix or bevel:
            bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]
            for f in F: bm.faces.new([vs[i] for i in f])
            if fix: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.normal_update()
            if bevel: K.bevel_bm(bm, bevel, seg)
            bm.verts.index_update(); V = [tuple(v.co) for v in bm.verts]; F = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
        k, m = len(s.V), s.mi(mat); s.V += [tuple(v) for v in V]
        for f in F: s.F.append([i + k for i in f]); s.MI.append(m)
    def box(s, u0, u1, d0, d1, z0, z1, mat, bevel=.006, seg=1):
        V = [(u, d, z) for z in (z0, z1) for d in (d0, d1) for u in (u0, u1)]
        s.add(V, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], mat, bevel=bevel, seg=seg)
    def bar(s, p, q, w, d0, d1, mat, bevel=.004):
        """Flat bar between two (u, z) points."""
        a, b = Vector(p), Vector(q); t = (b - a).normalized(); n = Vector((-t.y, t.x)) * w / 2; c = [a - n, b - n, b + n, a + n]
        s.add([(v.x, d, v.y) for d in (d1, d0) for v in c], [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)], mat, fix=True, bevel=bevel)
    def loop(s, pts, prof, mat, closed=True):
        """Mitred sweep of prof [(offset, d)] along a counter-clockwise (u, z) path; + offset is outward."""
        n, k = len(pts), len(prof); P = [Vector(p) for p in pts]; V = []
        for i in range(n):
            a = (P[i] - P[i - 1]).normalized() if closed or i else None; b = (P[(i + 1) % n] - P[i]).normalized() if closed or i < n - 1 else None
            a, b = a or b, b or a; na, nb = Vector((a.y, -a.x)), Vector((b.y, -b.x)); m = (na + nb).normalized(); m = m / max(.3, m.dot(na))
            V += [(P[i].x + m.x * o, d, P[i].y + m.y * o) for o, d in prof]
        F = [(i * k + j, i * k + (j + 1) % k, (i + 1) % n * k + (j + 1) % k, (i + 1) % n * k + j) for i in range(n if closed else n - 1) for j in range(k)]
        if not closed: F += [list(range(k)), [(n - 1) * k + j for j in range(k)]]
        s.add(V, F, mat, fix=True)
    def pane(s, u0, u1, z0, z1, d, mat='glass_clear', t=.012):
        s.add([(u0, d, z0), (u1, d, z0), (u1, d, z1), (u0, d, z1), (u0, d - t, z0), (u1, d - t, z0), (u1, d - t, z1), (u0, d - t, z1)], [(3, 2, 1, 0), (4, 5, 6, 7)], mat)
    def shape(s, pts, d, mat='glass_clear', t=.012, holes=()):
        """Thin pane of any outline (u, z)."""
        L = [[Vector((p[0], p[1], 0)) for p in q] for q in [pts] + list(holes)]; fl = [v for q in L for v in q]; T = tessellate_polygon(L); n = len(fl); F = []
        for a, b, c in T:
            if (fl[b] - fl[a]).cross(fl[c] - fl[a]).z < 0: b, c = c, b
            F += [(c, b, a), (a + n, b + n, c + n)]
        s.add([(v.x, d, v.y) for v in fl] + [(v.x, d - t, v.y) for v in fl], F, mat)
    def wavy(s, u0, u1, z0, z1, d, mat, nx, nz, amp, seed=0, t=.015, edge=0):
        """Pane with a rippled room face; edge > 0 rounds the rim back (glass block)."""
        r = random.Random(seed); w = [(r.uniform(5, 13), r.uniform(-9, 9), r.uniform(0, 6)) for _ in range(4)]; V = []
        for sg in (1, -1):
            for j in range(nz + 1):
                for i in range(nx + 1):
                    a, b = i / nx, j / nz
                    if edge: a, b = [.5 - .5 * math.copysign(abs(1 - 2 * q) ** .8, 1 - 2 * q) for q in (a, b)]
                    rim = min(a, 1 - a, b, 1 - b); f = min(1, rim * 5)
                    h = amp * f * sum(math.sin(p * a * 1.3 + q * b + o + 1.5 * math.sin(3 * b + o)) for p, q, o in w) / 2 - (edge * (1 - f) ** 2)
                    V.append((u0 + (u1 - u0) * a, d + h if sg > 0 else d - t - h * (1 if edge else 0), z0 + (z1 - z0) * b))
        m = (nx + 1) * (nz + 1); F = []
        for j in range(nz):
            for i in range(nx):
                q = j * (nx + 1) + i; c = (q, q + 1, q + nx + 2, q + nx + 1); F += [c[::-1], tuple(v + m for v in c)]
        if edge:
            rim = [i for i in range(nx)] + [nx + j * (nx + 1) for j in range(nz)] + [nz * (nx + 1) + i for i in range(nx, 0, -1)] + [j * (nx + 1) for j in range(nz, 0, -1)]
            F += [(rim[i], rim[(i + 1) % len(rim)], rim[(i + 1) % len(rim)] + m, rim[i] + m) for i in range(len(rim))]
        s.add(V, F, mat, fix=bool(edge))
    def rod(s, pts, r, mat, n=8):
        """Round bar through (u, d, z) points; r is one radius or one per point."""
        P = [Vector(p) for p in pts]; V = []; R = r if isinstance(r, (list, tuple)) else [r] * len(P); up = None
        for i, p in enumerate(P):
            t = ((P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)])).normalized()
            if up is None: up = Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((0, 1, 0))
            a = t.cross(up).normalized(); b = t.cross(a); up = -b if (-b).dot(up) > 0 else b
            V += [p + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * R[i] for k in range(n)]
        F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(P) - 1) for k in range(n)] + [list(range(n)), [(len(P) - 1) * n + k for k in range(n)]]
        s.add(V, F, mat, fix=True)
    def mesh(s, name):
        me = bpy.data.meshes.new(name); me.from_pydata(s.V, [], s.F)
        for m in s.mats: me.materials.append(K.M(m))
        me.polygons.foreach_set('material_index', s.MI); me.update(); K.box_uv(me); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38)); return me

CACHE = {}
def shared(key, make):
    if key not in CACHE:
        g = G(); make(g); CACHE[key] = g.mesh('_'.join(str(k) for k in key))
    return CACHE[key]
def put(name, me, p, ang):
    """Place a mesh: object x axis at plan angle ang, origin p."""
    if isinstance(me, G): me = me.mesh(name)
    o = bpy.data.objects.new(name, me); o.location = p; o.rotation_euler = (0, 0, ang); K.link(o); return o
def pt(p, ang, u, d=0): return (p[0] + math.cos(ang) * u - math.sin(ang) * d, p[1] + math.sin(ang) * u + math.cos(ang) * d)

# ---------- interior doors ----------
CASE = [(-.04, 0), (-.04, .03), (-.027, .042), (.02, .044), (.05, .05), (.1, .05), (.14, .064), (.178, .064), (.19, .052), (.19, 0)]
def casing(g, a, b, h, face, sgn, mat='trim_white', z0=0):
    """Mitred moulded casing round opening a..b, on wall face at d = face, standing out along sgn."""
    g.loop([(b, z0), (b, h), (a, h), (a, z0)], [(o, face + sgn * d) for o, d in CASE], mat, closed=False)
def door_frame(g, w, f0, f1, s, hinge='a', double=False, stop=True):
    """Jambs, stops, casing and jamb-side hinge plates for an opening 0..w between wall faces f0 < f1; s = swing side (+1 toward f1)."""
    m = 'trim_white'
    g.box(0, JT, f0, f1, 0, DH, m, .004); g.box(w - JT, w, f0, f1, 0, DH, m, .004); g.box(JT, w - JT, f0, f1, DH - JT, DH, m, .004)
    face = f1 if s > 0 else f0; p = face - s * (LT + .008); q = p - s * .1; lo, hi = min(p, q), max(p, q)
    if stop:
        g.box(JT, JT + .035, lo, hi, 0, DH - JT, m, .006); g.box(w - JT - .035, w - JT, lo, hi, 0, DH - JT, m, .006); g.box(JT + .035, w - JT - .035, lo, hi, DH - JT - .035, DH - JT, m, .006)
    casing(g, JT, w - JT, DH - JT, f0, -1); casing(g, JT, w - JT, DH - JT, f1, 1)
    for z in (.62, 3.35, 6.05):
        for h in ('a', 'b') if double else hinge:
            u = (JT, JT + .004) if h == 'a' else (w - JT - .004, w - JT); d = sorted((face - s * .004, face - s * .1)); g.box(*u, *d, z, z + .29, 'bronze_dark', 0)
def offset_loop(P, o):
    n = len(P); out = []
    for i in range(n):
        a, b = (P[i] - P[i - 1]).normalized(), (P[(i + 1) % n] - P[i]).normalized(); na, nb = Vector((-a.y, a.x)), Vector((-b.y, b.x)); m = (na + nb).normalized(); out.append(P[i] + m * (o / max(.4, m.dot(na))))
    return out
RELIEF = [(0, 0), (.014, .02), (.032, .029), (.05, .029), (.075, .018), (.115, .005), (.13, .004)]     # inset, depth below the face
def leaf_body(g, x0, x1, z0, z1, y0, y1, stile=.36, amp=.24, mat='door_white'):
    """Moulded two-panel leaf: arched top panel, short bottom panel, relief pressed into both faces. y0 < y1 are the faces."""
    a, b = x0 + stile, x1 - stile; n = 22; low = [Vector(p) for p in ((a, .84), (b, .84), (b, 2.5), (a, 2.5))]; top = [Vector(p) for p in ((a, 2.84), (b, 2.84))]; zs = 6.06 - amp * .15
    top += [Vector((b - (b - a) * i / n, zs + amp * (.5 - .5 * math.cos(2 * math.pi * i / n)) ** 1.15)) for i in range(n + 1)]
    V, F = [], []; ch = .008
    def ring(P, y): k = len(V); V.extend((p.x, y, p.y) for p in P); return list(range(k, k + len(P)))
    def bridge(A, B): F.extend((A[i], A[(i + 1) % len(A)], B[(i + 1) % len(A)], B[i]) for i in range(len(A)))
    def tess(loops, idx):
        flat = [v for q in idx for v in q]; F.extend([flat[i] for i in t] for t in tessellate_polygon([[Vector((p.x, p.y, 0)) for p in q] for q in loops]))
    out = [Vector(p) for p in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]; side = []
    for y, s in ((y1, -1), (y0, 1)):
        oi = offset_loop(out, ch); R = ring(oi, y); E = ring(out, y + s * ch); bridge(E, R); side.append(E); holes, hi = [], []
        for P in (low, top):
            prev = None
            for o, dp in RELIEF:
                Q = offset_loop(P, o); r = ring(Q, y + s * dp)
                if prev: bridge(prev, r)
                else: holes.append(Q); hi.append(r)
                prev = r
            tess([Q], [prev])
        tess([oi] + holes, [R] + hi)
    bridge(side[0], side[1]); g.add(V, F, mat, fix=True)
def lever(g, x, z, face, out, toward, mat='bronze_dark', L=.36):
    """Lever on a round rose. out = +1/-1 along d; toward = +1/-1 along u, the way the lever points."""
    y = lambda t: face + out * t
    g.rod([(x, y(0), z), (x, y(.018), z), (x, y(.034), z)], [.105, .105, .085], mat, 26)
    g.rod([(x, y(.03), z), (x, y(.14), z)], .036, mat, 10)
    t = toward; g.rod([(x - t * .035, y(.15), z), (x + t * .04, y(.165), z), (x + t * .15, y(.17), z + .006), (x + t * .27, y(.165), z - .002), (x + t * (L - .012), y(.15), z - .014), (x + t * L, y(.149), z - .0145)], [.024, .032, .027, .024, .021, .013], mat, 10)
def deadbolt(g, x, z, face, out, turn=False, mat='bronze_dark'):
    y = lambda t: face + out * t; g.rod([(x, y(0), z), (x, y(.03), z), (x, y(.05), z)], [.1, .1, .078], mat, 20)
    if turn: g.box(x - .014, x + .014, *sorted((y(.045), y(.11))), z - .06, z + .06, mat, .005)
    else: g.rod([(x, y(.05), z), (x, y(.056), z)], .035, mat, 12)
def hinges(g, s, zs=(.62, 3.35, 6.05), mat='bronze_dark', w=.095):
    """Knuckles on the pin (the origin) and plates let into the leaf edge."""
    for z in zs:
        g.rod([(0, 0, z - .012), (0, 0, z), (0, 0, z + .29), (0, 0, z + .302)], [.012, .021, .021, .012], mat, 8)
        g.box(.008, .0125, *sorted((-s * .004, -s * w)), z, z + .29, mat, 0)
def leaf_mesh(w, s):
    """Leaf of a w-wide clear opening, pin at the origin, running along +x closed, swinging toward s*y."""
    def make(g):
        f1, f0 = -s * .015, -s * (.015 + LT); y0, y1 = min(f0, f1), max(f0, f1); st = .36 if w > 2 else .3 if w > 1.6 else .24
        leaf_body(g, .012, w - .01, .035, DH - JT - .012, y0, y1, st, .24 if w > 2 else .17)
        x = w - .24; lever(g, x, 3.0, y1, 1, -1); lever(g, x, 3.0, y0, -1, -1); hinges(g, s)
        ym = (y0 + y1) / 2; g.box(w - .0105, w - .0075, ym - .04, ym + .04, 2.9, 3.1, 'bronze_dark', 0)
    return shared(('leaf', round(w, 2), s), make)
def hang(name, label, pin, ang, w, s, opened, swing, room, me=None, comp='idoor'):
    """pin = plan point on the jamb line at the swing-side wall face; ang = plan angle of the closed leaf."""
    o = put(name, me or leaf_mesh(w, s), (*pt(pin, ang, 0, s * .015), 0), ang + s * opened)
    return K.tag(o, comp, label, 'door', room, hinge_open=round(s * opened, 4), hinge_swing=round(s * swing, 4), hinge_closed=round(ang, 4))
def interior_door(name, label, p, ang, w, f0, f1, s, hinge, opened, room, swing=None, double=False, bare=False):
    """Cased opening starting at p, running along ang; f0, f1 = wall faces measured to the left of travel."""
    g = G(); door_frame(g, w, f0, f1, s, '' if bare else hinge, double, not bare); K.tag(put(name + '_frame', g, (*p, 0), ang), 'trim', label + ', casing and jamb', 'shell', room)
    if bare: return      # a cased opening without a leaf
    face = f1 if s > 0 else f0; cw = w - 2 * JT
    if double:
        oa, ob = opened
        hang(name + '_leaf_a', label + ', left', pt(p, ang, JT, face), ang, cw / 2, s, oa, oa, room); hang(name + '_leaf_b', label + ', right', pt(p, ang, w - JT, face), ang + math.pi, cw / 2, -s, ob, ob, room)
        return
    sw = max(opened, swing or math.pi / 2)
    if hinge == 'a': hang(name + '_leaf', label, pt(p, ang, JT, face), ang, cw, s, opened, sw, room)
    else: hang(name + '_leaf', label, pt(p, ang, w - JT, face), ang + math.pi, cw, -s, opened, sw, room)
def bifold(name, label, p, w, f0, f1, s, room):
    """Four-leaf bifold closet doors, closed; knobs on side s."""
    g = G(); door_frame(g, w, f0, f1, s, '', False, False); d = (f0 + f1) / 2; g.box(JT, w - JT, d - .04, d + .04, DH - JT - .075, DH - JT, 'frame_alu', .004)
    K.tag(put(name + '_frame', g, (*p, 0), 0), 'trim', label + ', casing and track', 'shell', room); lw = (w - 2 * JT) / 4
    def make(knob):
        def f(g):
            leaf_body(g, .006, lw - .006, .05, DH - JT - .09, -.055, .055, .19, .13)
            if knob: x = knob * lw; g.rod([(x, s * .055, 3), (x, s * .08, 3), (x, s * .1, 3), (x, s * .13, 3), (x, s * .14, 3)], [.03, .022, .045, .045, .025], 'bronze_dark', 14)
        return f
    for i in range(4):
        k = {1: .86, 2: .14}.get(i, 0); o = put(f'{name}_leaf{i + 1}', shared(('bifold', round(lw, 3), k, s), make(k)), (p[0] + JT + i * lw, p[1] + d, 0), 0)
        K.tag(o, 'idoor', label, 'door', room, hinge_open=0.0, bifold=i + 1)

# ---------- windows ----------
FD0, FD1 = -.47, -.29       # window frame depth; it covers the joint at 0.35 between shell.py's and exterior.py's halves of the reveal
def single_hung(w, h, glass='glass_clear', twin=False):
    """Aluminium single-hung unit centred on u = 0, sill at z = 0, with a stool on the room side."""
    def unit(g, a, b, seed):
        m = 'frame_alu'; T = .085; z0, z1 = .02, h; mid = z0 + (z1 - z0) * .5
        g.loop([(a, z0), (b, z0), (b, z1), (a, z1)], [(0, FD0), (0, FD1), (-T, FD1), (-T, FD1 - .02), (-T + .03, FD1 - .02), (-T + .03, FD0 + .03), (-T, FD0 + .03), (-T, FD0)], m)
        A, B = a + T - .03, b - T + .03
        def sash(lo, hi, d, tr, br, sd):
            g.loop([(A + sd, lo + br), (B - sd, lo + br), (B - sd, hi - tr), (A + sd, hi - tr)], [(0, d - .028), (0, d + .018), (.012, d + .03), (.05, d + .03), (.05, d - .03)], m)
            g.box(A, B, d - .03, d + .03, hi - tr + .03, hi, m, .005); g.box(A, B, d - .03, d + .03, lo, lo + br - .03, m, .005)
            for u, v in ((A, A + sd - .03), (B - sd + .03, B)): g.box(u, v, d - .028, d + .028, lo + br - .035, hi - tr + .035, m, 0)
            if glass == 'glass_clear': g.pane(A + sd, B - sd, lo + br, hi - tr, d)
            else: g.wavy(A + sd, B - sd, lo + br, hi - tr, d, glass, 26, 16, .0035, seed + int(lo * 10))
        sash(mid - .05, z1 - T + .03, FD0 + .055, .07, .1, .06); sash(z0 + T - .03, mid + .05, FD0 + .12, .1, .12, .075)
        for u in ((a * .7 + b * .3), (a * .3 + b * .7)): g.box(u - .07, u + .07, FD0 + .13, FD0 + .17, mid + .045, mid + .07, m, .006)
    def f(g):
        if twin: M = .17; unit(g, -w / 2, -M / 2, 1); unit(g, M / 2, w / 2, 2); g.box(-M / 2 + .001, M / 2 - .001, FD0 - .01, FD1 + .02, .02, h, 'frame_alu', .01)
        else: unit(g, -w / 2, w / 2, 1)
        g.box(-w / 2 + .003, w / 2 - .003, FD1 + .001, .05, .003, .05, 'trim_white', .012, 2)
    return shared(('sh', round(w, 2), round(h, 2), glass, twin), f)
def ell(cx, z, rx, ry, n=32, a0=0, a1=math.pi): return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), z + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
def half_round(rx, ry, hub=.44, rays=3, d0=FD0, d1=FD1):
    """Half-round light with a sunburst: arched hub, rays, frame. Centre of the spring line is the origin."""
    def f(g):
        m = 'frame_alu'; g.loop(ell(0, 0, rx, ry, 40), [(-.002, d0), (-.002, d1), (-.075, d1), (-.09, d1 - .015), (-.09, d0 + .015), (-.075, d0)], m)
        dm = (d0 + d1) / 2; g.shape(ell(0, .05, rx - .05, ry - .1, 40), dm); w = .03
        g.loop(ell(0, .09, rx * hub, (ry - .09) * hub, 24), [(-w, dm - .032), (-w, dm + .02), (-w + .008, dm + .028), (w - .008, dm + .028), (w, dm + .02), (w, dm - .032)], m, closed=False)
        for i in range(rays):
            a = math.pi * (i + 1) / (rays + 1); c, s = math.cos(a), math.sin(a)
            g.bar((rx * hub * c, .09 + (ry - .09) * hub * s), ((rx - .06) * c, .09 + (ry - .15) * s), .058, dm - .03, dm + .026, m)
    return shared(('arch', rx, ry, hub, rays), f)
def blind(w, h, pitch=.145, slat=.165, tilt=14, drop=1.0, mat='plastic_white', tapes=2):
    """Horizontal blind hung from the head (z = 0, running down), slats centred on d = 0. drop < 1 = raised that far, spare slats stacked."""
    def f(g):
        H = h * drop; a, b = -w / 2, w / 2; big = slat > .12; hr = .17 if big else .085; g.box(a, b, -.085 if big else -.045, .085 if big else .045, -hr, 0, mat, .006)
        if big: g.box(a - .004, b + .004, .088, .102, -.23, -.004, mat, .005)
        n = int(h / pitch); br = .055 if big else .035; free = H - hr - br - .02; t = math.radians(tilt); th = .009 if big else .004; cr = .008 if big else .006
        stack = 0 if drop >= .999 else int(n * (1 - drop)); st = stack * (th + .004); free -= st; m = max(1, int(free / pitch)); V, F = [], []
        def one(z, t):
            c, s = math.cos(t), math.sin(t); k = len(V); pr = [(slat / 2, 0), (0, cr + th / 2), (-slat / 2, 0), (0, cr - th / 2)]
            for u in (a + .012, b - .012): V.extend((u, x * c + y * s, z - x * s + y * c) for x, y in pr)
            F.extend([(k + j, k + (j + 1) % 4, k + 4 + (j + 1) % 4, k + 4 + j) for j in range(4)] + [(k + 3, k + 2, k + 1, k), (k + 4, k + 5, k + 6, k + 7)])
        for i in range(m): one(-hr - .03 - (i + .5) * free / m, t)
        zb = -hr - .03 - free
        for i in range(stack): one(zb - i * (th + .004), 0)
        g.add(V, F, mat); z = zb - st - br; g.box(a + .01, b - .01, -slat * .45, slat * .45, z, z + br, mat, .008)
        for i in range(tapes):
            u = a + w * (.16 + .68 * i / max(1, tapes - 1))
            for d in (-slat / 2 * math.cos(t) - .004, slat / 2 * math.cos(t) + .004): g.box(u - .003, u + .003, d - .002, d + .002, z + br, -hr, mat, 0)
        g.rod([(a + .16, slat / 2 + .03, -hr), (a + .16, slat / 2 + .035, -min(2.4, h * .55))], .011, mat, 6)
        if drop < .999: g.rod([(b - .14, slat / 2 + .03, -hr), (b - .14, slat / 2 + .03, -h * .85)], .006, mat, 5)
    return shared(('blind', round(w, 2), round(h, 2), pitch, tilt, drop), f)

def frame_of(k):
    """Centre point and x-axis angle of an exterior opening's frame, d pointing indoors."""
    m = (k['a'] + k['b']) / 2; c = k['c']
    if k['d'] == 'X': return ((m, c), 0 if K.inside(m, c + .5) else math.pi)
    return ((c, m), -math.pi / 2 if K.inside(c + .5, m) else math.pi / 2)
def window(name, label, p, ang, w, h0, h1, room, glass='glass_clear', twin=False, bl=None):
    K.tag(put(name, single_hung(w, h1 - h0, glass, twin), (*p, h0), ang), 'window', label, 'shell', room)
    if bl: K.tag(put(name + '_blind', blind(w - .03, h1 - h0 - .06, **bl), (*pt(p, ang, 0, -.135), h1 - .003), ang), 'window', 'Horizontal blinds: ' + label, 'shell', room)

def fronts():
    ARCHED = arched()
    for key, names in (('dining', ['Dining room window']), ('living', ['Living room side window, south', 'Living room center window', 'Living room side window, north'])):
        S = ARCHED[key]
        for i, ((a, b, h0, h1), n) in enumerate(zip(S['lights'], names)): window(f'win_{key}{i}', n, ((a + b) / 2, S['c']), 0, b - a, h0, h1, key, bl=dict(tilt=12, tapes=3 if b - a > 3 else 2))
        cx, rx, z, ry = S['arch']; K.tag(put(f'win_{key}_arch', half_round(rx, ry), (cx, S['c'], z), 0), 'window', ('Dining' if key == 'dining' else 'Living') + ' room half-round window', 'shell', key)
    E = ARCHED['entry']; cx, rx, z, ry = E['arch']; K.tag(put('entry_transom', half_round(rx, ry, .5, 5), (cx, E['c'], z), 0), 'entry', 'Half-round transom over the front doors', 'shell', 'foyer')
    # front doors: frame, casing, then two inswing leaves
    a, b, _, H = E['lights'][0]; w = b - a; g = G(); J = .1; m = 'trim_white'
    for u in ((0, J), (w - J, w)): g.box(*u, -.6, 0, 0, z + .008, m, .006)
    g.box(J, w - J, -.6, 0, H - J, z + .008, m, .006); casing(g, J, w - J, H - J, 0, 1); g.box(J, w - J, -.66, -.02, -.02, .045, 'frame_alu_dark', .012)
    for u in ((J, J + .04), (w - J - .04, w - J)): g.box(*u, -.32, -.2, .045, H - J, m, .006)
    g.box(J + .04, w - J - .04, -.32, -.2, H - J - .04, H - J, m, .006)
    g.loop([(w - J, 0), (w - J, H - J), (J, H - J), (J, 0)], [(-.02, -.6), (-.02, -.66), (0, -.67), (.1, -.67), (.1, -.6)], m, closed=False)     # brick mould outside
    K.tag(put('entry_frame', g, (a, E['c'], 0), 0), 'entry', 'Front door frame and threshold', 'shell', 'foyer')
    lw = (w - 2 * J) / 2
    for i, (u, ang, s) in enumerate(((J, 0, 1), (w - J, math.pi, -1))):
        hang('entry_leaf_' + 'sn'[i], 'Front door with oval leaded glass', (a + u, E['c'] - .02), ang, lw, s, 0, math.pi / 2, 'foyer', entry_leaf(lw, s, i == 1, i == 0, H - J - .03), 'entry')
def plate_with_light(g, X0, X1, Z0, Z1, a, b, c, d, y0, y1, m='door_white'):
    V = [(x, y, z) for y in (y0, y1) for x, z in ((X0, Z0), (X1, Z0), (X1, Z1), (X0, Z1), (a, c), (b, c), (b, d), (a, d))]; F = []
    for i in range(4):
        j = (i + 1) % 4; F += [(i, j, j + 4, i + 4), (i + 8, i + 12, j + 12, j + 8), (i, i + 8, j + 8, j), (i + 4, j + 4, j + 12, i + 12)]
    g.add(V, F, m, fix=True, bevel=.008)
def entry_leaf(w, s, active, shade, top):
    """Exterior leaf with a tall light: obscure border, oval of leaded glass. active = carries the lever; the other has the astragal. shade = mini blind."""
    g = G(); f1, f0 = -.015 * s, -s * .165; y0, y1 = min(f0, f1), max(f0, f1); ym = (y0 + y1) / 2; X0, X1, Z0, Z1 = .012, w - .008, .06, top; st = max(.32, (w - 1.95) / 2); a, b, c, d = X0 + st, X1 - st, .74, 6.3; m = 'door_white'
    plate_with_light(g, X0, X1, Z0, Z1, a, b, c, d, y0, y1)
    for y, o in ((y1, 1), (y0, -1)): g.loop([(a, c), (b, c), (b, d), (a, d)], [(-.075, y - o * .02), (-.07, y + o * .006), (-.05, y + o * .022), (-.01, y + o * .034), (.05, y + o * .034), (.075, y + o * .018), (.085, y)], m)
    ca, cz = (a + b) / 2, (c + d) / 2; rx, rz = (b - a) / 2 - .13, (d - c) / 2 - .2; A, B, C, D = a + .055, b - .055, c + .055, d - .055; el = lambda q: ell(ca, cz, rx - q, rz - q, 48, 0, 2 * math.pi)[:-1]
    g.shape([(A, C), (B, C), (B, D), (A, D)], ym + .01, 'glass_obscure', .02, [el(0)]); g.shape(el(0), ym + .013, 'glass_clear', .026, [el(.11)]); g.shape(el(.11), ym + .01, 'glass_clear', .02)
    def came(P, cl=True, r=.013, t=.022): g.loop(P, [(-r, ym - t), (0, ym - t - .006), (r, ym - t), (r, ym + t), (0, ym + t + .006), (-r, ym + t)], 'nickel', cl)
    came(el(0), r=.02); came(el(.11)); ix, iz = rx - .11, rz - .11
    for q in (.44, .2): came(ell(ca, cz, ix * q, iz * q, 32, 0, 2 * math.pi)[:-1])
    for o in (1, -1):
        came([(ca, cz + o * iz * .44), (ca, cz + o * iz * .985)], False); came([(ca + o * ix * .2, cz), (ca + o * ix * .985, cz)], False)
        for q in (1, -1): came([(ca + q * ix * .74 * math.sin(math.pi * .5 * t / 10), cz + o * iz * (.93 - .3 * t / 10)) for t in range(11)], False)
    if active:
        x = w - .17
        for y, o in ((y1, 1), (y0, -1)): lever(g, x, 2.95, y, o, -1); deadbolt(g, x, 3.42, y, o, o * s > 0)
    else: g.box(w - .05, w + .045, *sorted((f0 - s * .001, f0 - s * .035)), Z0, Z1, m, .006)      # astragal covers the meeting gap outside
    hinges(g, s, (.6, 3.3, 6.0), w=.12)
    if shade:      # mini blind on the room face of the south leaf (dining.jpg)
        k = blind(b - a + .16, d - c + .2, .07, .083, 24, 1.0); n = len(g.V); f = y1 if s > 0 else y0; g.V += [(ca + v.co.x, f + s * (.082 + v.co.y), d + .12 + v.co.z) for v in k.vertices]
        i = g.mi('plastic_white'); g.F += [[v + n for v in (p.vertices if s > 0 else list(p.vertices)[::-1])] for p in k.polygons]; g.MI += [i] * len(k.polygons)
    return g.mesh('entry_leaf')

def bedrooms_and_baths():
    mini = dict(pitch=.07, slat=.083); BL = {'Bedroom 3 window': ('bed3', 52), 'Bedroom 4 rear window (from the scan)': ('bed4', 24), 'Bedroom 2 window': ('bed2', 16)}
    for i, k in enumerate(K.CUTS):
        n = k.get('n', '')
        if k['k'] not in ('win', 'obs', 'block') or k.get('arch'): continue
        p, ang = frame_of(k); w, h = k['b'] - k['a'], k['h1'] - k['h0']
        if k['k'] == 'win':
            if n in BL: window(f'win_{i}', n, p, ang, w, k['h0'], k['h1'], BL[n][0], bl=dict(mini, tilt=BL[n][1]))
            else: window(f'win_{i}', n, p, ang, w, k['h0'], k['h1'], 'bay', twin=w > 3.6)      # rear.jpg: a pair of units, no blinds
        elif k['k'] == 'obs': window(f'win_{i}', n, p, ang, w, k['h0'], k['h1'], 'showerA', 'glass_obscure_leaf', bl=dict(pitch=.095, slat=.11, tilt=8, drop=.33))
        else:
            g = G(); nx, nz = 7, 9; d1, d0 = -.27, -.57; m = .028; pw, ph = (w - m) / nx, (h - m) / nz
            for j in range(nz + 1): g.box(-w / 2, w / 2, d0 + .03, d1 - .03, j * ph, j * ph + m, 'trim_white', 0)
            for q in range(nx + 1):
                for j in range(nz): g.box(-w / 2 + q * pw, -w / 2 + q * pw + m, d0 + .032, d1 - .032, j * ph + m, (j + 1) * ph, 'trim_white', 0)
            K.tag(put('gblock_mortar', g, (*p, k['h0']), ang), 'gblock', 'Glass block window, mortar joints', 'shell', 'tubbathA'); g = G()
            for q in range(nx):
                for j in range(nz): u = -w / 2 + q * pw + m; z = j * ph + m; g.wavy(u + .001, u + pw - m - .001, z + .001, z + ph - m - .001, d1, 'glass_block', 9, 9, .017, q * 31 + j * 7, d1 - d0, .028)
            K.tag(put('gblock', g, (*p, k['h0']), ang), 'gblock', n, 'shell', 'tubbathA')
    e = K.H['envWin'][0]; i = next(i for i, q in enumerate(K.ENV) if abs(q[0] - e['p'][0]) < .01 and abs(q[1] - e['p'][1]) < .01); q = K.ENV[(i + 1) % len(K.ENV)]
    dx, dy = q[0] - e['p'][0], q[1] - e['p'][1]; L = math.hypot(dx, dy); m = (e['a'] + e['b']) / 2; p = (e['p'][0] + dx / L * m, e['p'][1] + dy / L * m); ang = math.atan2(dy, dx)
    ang += 0 if K.inside(*pt(p, ang, 0, .3)) else math.pi; window('win_bay_angle', e['n'], p, ang, e['b'] - e['a'], e['h0'], e['h1'], 'bay')

def slider():
    k = next(q for q in K.CUTS if q['k'] == 'slider'); p, ang = frame_of(k); p_ = p; w, h = k['b'] - k['a'], k['h1']; g = G(); m = 'frame_alu'; a, b = -w / 2, w / 2; T = .1
    g.box(a, a + T, -.62, -.14, 0, h, m, .008); g.box(b - T, b, -.62, -.14, 0, h, m, .008); g.box(a + T, b - T, -.62, -.14, h - T, h, m, .008); g.box(a + T, b - T, -.64, -.12, -.015, .035, m, .01)
    D = (-.51, -.38, -.25); A, B = a + T - .02, b - T + .02
    for d in D: g.box(a + T, b - T, d - .006, d + .006, .035, .06, m, 0)
    pw = (B - A + 2 * .19) / 3
    for i, d in enumerate(D):
        u = A + i * (pw - .19); v = u + pw; s = .19; z0, z1 = .065, h - T + .015; q = .034
        g.loop([(u + s, z0 + .27), (v - s, z0 + .27), (v - s, z1 - .2), (u + s, z1 - .2)], [(0, d - q + .008), (0, d + q - .008), (.012, d + q), (.03, d + q), (.03, d - q), (.012, d - q)], m)
        g.box(u, u + s - .025, d - q, d + q, z0, z1, m, .007); g.box(v - s + .025, v, d - q, d + q, z0, z1, m, .007)
        g.box(u + s - .024, v - s + .024, d - q + .001, d + q - .001, z0, z0 + .245, m, .006); g.box(u + s - .024, v - s + .024, d - q + .001, d + q - .001, z1 - .175, z1, m, .006)
        g.pane(u + s, v - s, z0 + .27, z1 - .2, d + .006)
        if i == 2:      # pull and latch on the innermost panel's leading stile
            x = u + .1; y = d + q; g.box(x - .045, x + .045, y, y + .02, 2.7, 3.6, m, .008); g.rod([(x, y + .02, 2.82), (x, y + .1, 2.9), (x, y + .1, 3.4), (x, y + .02, 3.48)], .024, m, 8)
            g.box(x - .02, x + .02, y + .02, y + .06, 3.52, 3.58, 'bronze_dark', .004)
    K.tag(put('slider', g, (*p, 0), ang), 'slider', 'Family room pocket sliding glass doors', 'shell', 'family')
    g = G(); z = h + .5; g.rod([(a - .5, .24, z), (b + .5, .24, z)], .035, 'bronze_dark', 12)
    for e, s in ((a - .5, -1), (b + .5, 1)): g.rod([(e, .24, z), (e + s * .03, .24, z), (e + s * .05, .24, z), (e + s * .1, .24, z), (e + s * .14, .24, z), (e + s * .155, .24, z)], [.045, .045, .03, .062, .045, .012], 'bronze_dark', 12)
    for e in (a - .25, 0, b + .25): g.rod([(e, .002, z - .03), (e, .02, z - .03)], .06, 'bronze_dark', 12); g.rod([(e, .015, z - .03), (e, .2, z - .05), (e, .24, z - .045)], .016, 'bronze_dark', 8)
    K.tag(put('curtain_rod', g, (*p, 0), ang), None, 'Curtain rod', 'fix', 'family')
    # grey-blue drapes stacked inside the opening at both sides (kitchen3.jpg, family2.jpg, fireplace.jpg), about 1 ft each; folds hang from a slim track
    g = G(); nf = 6; n = nf * 12; ztop = h - .05; g.box(a + .01, b - .01, -.045, .045, h - .05, h - .012, 'trim_white', .006)
    for s0 in (a + .03, b - .03 - 1.0):
        V = []; rows = (ztop, ztop - .5, 3.4, .06)
        for side in (1, -1):
            for z in rows:
                k = (z - .06) / ztop
                for i in range(n + 1):
                    t = i / n; p = 2 * math.pi * nf * t; dy = .072 * math.sin(p + .25 * math.sin(3.1 * t * 6 + z)) * (1 - .12 * k); u = s0 + t + .012 * math.sin(2 * p) * (1 - k)
                    V.append((u, dy + side * .006, z))
        m0 = n + 1; q = m0 * len(rows); F = []
        for r in range(len(rows) - 1):
            for i in range(n): c = (r * m0 + i, r * m0 + i + 1, (r + 1) * m0 + i + 1, (r + 1) * m0 + i); F += [c[::-1], tuple(v + q for v in c)]
        for r in range(len(rows) - 1):
            for i in (0, n): x = r * m0 + i; F.append((x, x + m0, x + m0 + q, x + q))
        for i in range(n): F += [(i, i + 1, i + 1 + q, i + q), (3 * m0 + i, 3 * m0 + i + 1, 3 * m0 + i + 1 + q, 3 * m0 + i + q)]
        g.add(V, F, 'fabric_drape_blue', fix=True)
    K.tag(put('slider_drapes', g, (*p_, 0), ang), None, 'Grey-blue drapes stacked at the sides of the sliders', 'fix', 'family')

def exterior_doors():
    for i, k in enumerate(q for q in K.CUTS if q['k'] == 'xdoor'):
        p, ang = frame_of(k); w = k['b'] - k['a']; g = G(); J = .08; H = k['h1']; m = 'trim_white'; lite = 'Bath 4' in k['n']; room = 'bath4' if lite else 'wcshower'; p = pt(p, ang, -w / 2)
        for u in ((0, J), (w - J, w)): g.box(*u, -.7, 0, 0, H, m, .006)
        g.box(J, w - J, -.7, 0, H - J, H, m, .006); casing(g, J, w - J, H - J, 0, 1); g.box(J, w - J, -.74, -.01, -.015, .045, 'frame_alu', .012)
        for u in ((J, J + .04), (w - J - .04, w - J)): g.box(*u, -.3, -.185, .045, H - J, m, .006)
        g.box(J + .04, w - J - .04, -.3, -.185, H - J - .04, H - J, m, .006)
        g.loop([(w - J, 0), (w - J, H - J), (J, H - J), (J, 0)], [(-.02, -.7), (-.02, -.76), (0, -.775), (.066, -.775), (.066, -.7)], m, closed=False)
        K.tag(put(f'xdoor{i}_frame', g, (*p, 0), ang), 'entry', k['n'] + ', frame and threshold', 'shell', room)
        cw = w - 2 * J; X0, X1, Z0, Z1 = .012, cw - .01, .055, H - J - .012; g = G(); s = -1; y0, y1 = sorted((-s * .015, -s * .165))      # bath4.jpg: hardware on the right seen from inside; the other door hangs the same way so it clears the toilet (a guess)
        if lite:
            a, b, c, d = X0 + .5, X1 - .5, 4.75, 6.12; plate_with_light(g, X0, X1, Z0, Z1, a, b, c, d, y0, y1)
            for y, o in ((y1, 1), (y0, -1)): g.loop([(a, c), (b, c), (b, d), (a, d)], [(-.05, y - o * .02), (-.045, y + o * .004), (-.03, y + o * .016), (.03, y + o * .02), (.05, y + o * .012), (.058, y)], 'door_white')
            g.pane(a + .03, b - .03, c + .03, d - .03, (y0 + y1) / 2 + .006, 'glass_obscure')
        else: g.box(X0, X1, y0, y1, Z0, Z1, 'door_white', .008)
        x = cw - .2
        for y, o in ((y1, 1), (y0, -1)): lever(g, x, 2.95, y, o, -1); deadbolt(g, x, 3.42, y, o, o * s > 0)
        hinges(g, s, w=.12); hang(f'xdoor{i}_leaf', k['n'] + (', frosted lite' if lite else ''), pt(p, ang, J if s > 0 else w - J, -.004), ang + (0 if s > 0 else math.pi), cw, s, 0, 1.45, room, g.mesh(f'xdoor{i}_leaf'), 'entry')

# ---------- interior door schedule ----------
def faces(k):
    """Low and high wall face across an opening, from shell.py when it is there."""
    try: from parts.shell import wall_faces; return tuple(wall_faces(k))[:2]
    except ImportError: return (36.9, 37.3) if k['c'] == 37.5 else (k['c'] - .2, k['c'] + .2)
def interior():
    # data.js name -> object name, room, hinge jamb, swing side, radians open. Follows data.js unless a photo shows otherwise.
    R = math.pi / 2
    S = {'Hall closet door': ('d_hall1', 'gallery', 'b', -1, 0),      # foyer.jpg: knuckles on the gallery side, west edge
         'Bath 3 door': ('d_bath3', 'bath3', 'a', 1, R), 'Primary bedroom door': ('d_primary', 'primary', 'a', 1, R),
         'Closet door (shower bath side)': ('d_wic_b', 'wic', 'a', 1, R), 'Toilet room door, tub bath side': ('d_toilet', 'wctub', 'a', -1, 1.5), 'Opening to the toilet room, shower bath side': ('d_wcshower', 'wcshower', 'a', 1, 0),
         'Closet door (tub bath side)': ('d_wic_a', 'wic', 'b', 1, 1.9),                                                              # wic.jpg: leaf stands inside the closet on the north jamb
         'Laundry door': ('d_laundry', 'laundry', 'a', -1, R), 'Door from laundry to garage': ('d_garage', 'laundry', 'a', 1, 0),      # laundry.jpg: shut, knuckles on the laundry side
         'Bedroom 3 door': ('d_bed3', 'bed3', 'b', -1, R)}
    for k in K.CUTS:
        if k['k'] not in ('door', 'sdoor', 'cdoor'): continue
        w = k['b'] - k['a']; lo, hi = [v - k['c'] for v in faces(k)]; n = k['n']
        if k['k'] == 'cdoor': b4 = 'Bedroom 4' in n; bifold('d_clo4' if b4 else 'd_clo3', n, (k['a'], k['c']), w, lo, hi, 1, 'bed4' if b4 else 'bed3'); continue
        nm, room, h, s, op = S[n]
        if k['d'] == 'X': interior_door(nm, n, (k['a'], k['c']), 0, w, lo, hi, s, h, op, room, 1.6)
        else: interior_door(nm, n, (k['c'], k['a']), R, w, -hi, -lo, -s, h, op, room, 1.6, bare=bool(k.get('bare')))      # left of +Y travel is -X
    Q = {'Bedroom 2 double doors': ('d_bed2', 'bed2', 'a', 1, (1.4, 1.9)), 'Door to tub bath': ('d_tub', 'tubbathA', 'a', -1, 1.42),          # primary1.jpg: no leaf stands in the bedroom; tubbath.jpg (mirror): it rests beside the linen door
         'Door to shower bath': ('d_shower', 'showerA', 'b', 1, 2.05), 'Bedroom 4 door': ('d_bed4', 'bed4', 'a', 1, 1.75), 'Bath 4 door': ('d_bath4', 'bath4', 'a', 1, 1.75)}
    for g in K.SEGS:
        r = g.get('door') or g.get('panel')
        if not r: continue
        p, q = g['p'], g['q']; ang = math.atan2(q[1] - p[1], q[0] - p[0]); at = pt(p, ang, r[0]); w = r[1] - r[0]
        if g.get('panel'):      # the wall behind is solid (closet not scanned): a shut leaf set in the casing, no hinge props so it stays shut
            f = G(); casing(f, JT, w - JT, DH - JT, .2, 1); K.tag(put('d_linen_frame', f, (*at, 0), ang), 'trim', g['n'] + ', casing', 'shell', 'tubbathA'); f = G(); cw = w - 2 * JT
            leaf_body(f, .01, cw - .01, .035, DH - JT - .01, -.05, .036); lever(f, cw - .24, 3, .036, 1, -1); K.tag(put('d_linen_leaf', f, (*pt(at, ang, JT, .2), 0), ang), 'idoor', g['n'], 'door', 'tubbathA'); continue
        nm, room, h, s, op = Q[g['n']]; interior_door(nm, g['n'], at, ang, w, -.2, .2, s, h, op, room, double=bool(g.get('dbl')))

def build(kit):
    global K
    K = kit; CACHE.clear(); fronts(); bedrooms_and_baths(); slider(); exterior_doors(); interior()
