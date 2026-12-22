"""Kitchen and laundry. Plan positions come from v1's scan trace, corrected against app/photos (kitchen2, kitchen3, family1, foyer).
Holds the small modelling kit `G` (local frames, routed doors, lathes, pipes) that garage.py also uses."""
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon

# ---------------------------------------------------------------- modelling kit
class RR(list): pass
def rrect(a, b, c, d, r=.03, n=3):
    """Rounded rectangle a..b by c..d, counter-clockwise. Remembers its shape so insets keep clean corners."""
    r = min(r, (b - a) / 2 - 1e-4, (d - c) / 2 - 1e-4); P = RR(); P.k = (a, b, c, d, r, n)
    for cx, cy, s in ((b - r, c + r, -90), (b - r, d - r, 0), (a + r, d - r, 90), (a + r, c + r, 180)):
        for i in range(n + 1): t = math.radians(s + 90 * i / n); P.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return P
def fillet(P, r, n=3, closed=True):
    """Round the corners of a point list (2D or 3D)."""
    P = [Vector(p) for p in P]; O = []; m = len(P)
    for i, p in enumerate(P):
        if not closed and i in (0, m - 1): O.append(p); continue
        a, b = P[i - 1] - p, P[(i + 1) % m] - p; rr = r[i] if isinstance(r, (list, tuple)) else r
        la, lb = a.length, b.length; a.normalize(); b.normalize(); ang = a.angle(b)
        if rr <= 0 or ang > math.pi - .02: O.append(p); continue
        t = min(rr / math.tan(ang / 2), la * .49, lb * .49); s, e = p + a * t, p + b * t; c = p + (a + b).normalized() * (t / math.cos(ang / 2)); R = (s - c).length
        for k in range(n + 1):
            v = (s - c).lerp(e - c, k / n).normalized() * R if n > 1 else [s - c, e - c][k]
            O.append(c + v)
    return O
def inset(P, d):
    """Offset a CCW polygon inward by d (mitred)."""
    if not d: return P if isinstance(P, RR) else [tuple(p[:2]) for p in P]
    if isinstance(P, RR): a, b, c, e, r, n = P.k; return rrect(a + d, b - d, c + d, e - d, max(r - d, min(r, .004)), n)
    O = []; m = len(P)
    for i in range(m):
        p = Vector(P[i][:2]); a = (p - Vector(P[i - 1][:2])).normalized(); b = (Vector(P[(i + 1) % m][:2]) - p).normalized()
        na, nb = Vector((-a.y, a.x)), Vector((-b.y, b.x)); q = (na + nb)
        q = q.normalized() if q.length > 1e-6 else na; O.append(tuple(p + q * (d / max(.3, q.dot(na)))))
    return O
FLOOR = Matrix.Identity(4)
def face(ox, oy, ux, uy, oz=0):
    """Frame standing on a wall or cabinet front: u runs along (ux, uy), v is up, w points out of the face (u x v)."""
    u = Vector((ux, uy, 0)).normalized(); w = u.cross(Vector((0, 0, 1)))
    m = Matrix.Identity(4); m.col[0][:3] = u; m.col[1][:3] = (0, 0, 1); m.col[2][:3] = w; m.col[3][:3] = (ox, oy, oz); return m

class G:
    """Collects geometry per material in local frames, then writes tagged objects."""
    def __init__(s, K): s.K = K; s.d = {}; s.f = FLOOR
    def at(s, f): s.f = f; return s
    def put(s, mat, V, F):
        d = s.d.setdefault(mat, ([], [])); o = len(d[0]); d[0].extend(s.f @ Vector(v) for v in V); d[1].extend(tuple(i + o for i in q) for q in F); return s
    def loft(s, mat, rings, cap=True, base=False, closed=True, skip=()):
        """Rings are CCW seen from +w and run base to front: normals then point out (or into a recess)."""
        n = len(rings[0]); V = [p for r in rings for p in r]; F = []
        for i in range(len(rings) - 1):
            for j in range(n if closed else n - 1):
                if j not in skip: k = (j + 1) % n; F.append((i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j))
        if cap: F.append(tuple((len(rings) - 1) * n + j for j in range(n)))
        if base: F.append(tuple(range(n))[::-1])
        return s.put(mat, V, F)
    def step(s, mat, P, prof, cap=True, base=False, skip=()):
        """Outline P (u,v) carried through (inset, w) steps: routed doors, panels, trays, sinks."""
        return s.loft(mat, [[(x, y, w) for x, y in inset(P, i)] for i, w in prof], cap, base, skip=skip)
    def box(s, mat, a, b, c, d, w0, w1, bev=.006, back=False, r=0, n=3, skip=()):
        P = rrect(a, b, c, d, r, n) if r else [(a, c), (b, c), (b, d), (a, d)]
        bev = min(bev, (b - a) * .45, (d - c) * .45, abs(w1 - w0) * .9)
        pr = [(0, w0), (0, w1)] if bev <= 0 else [(0, w0), (0, w1 - bev), (bev * .3, w1 - bev * .3), (bev, w1)]
        if back and bev > 0: pr = [(bev, w0), (0, w0 + bev)] + pr[1:]
        return s.step(mat, P, pr, True, back, skip)
    def plate(s, mat, P, w0, w1, holes=(), bev=.006, back=False):
        """Extruded outline with holes; front edges (and back, if asked) eased."""
        pr = [(0, w0), (0, w1 - bev), (bev * .3, w1 - bev * .3), (bev, w1)] if bev else [(0, w0), (0, w1)]
        if back and bev: pr = [(bev, w0), (0, w0 + bev)] + pr[1:]
        loops = [P] + [[tuple(p[:2]) for p in h][::-1] for h in holes]
        for L in loops: s.step(mat, L, pr, False)
        for w, flip in ((w1, 0), (w0, 1)) if back else ((w1, 0),):
            E = [inset(L, bev) for L in loops]; flat = [Vector((x, y, 0)) for L in E for x, y in L]; F = []
            for t in tessellate_polygon([[Vector((x, y, 0)) for x, y in L] for L in E]):
                a, b, c = (flat[i] for i in t); up = (b - a).cross(c - a).z
                if abs(up) < 1e-12: continue
                F.append(tuple(t) if (up > 0) != bool(flip) else tuple(t)[::-1])
            s.put(mat, [(v.x, v.y, w) for v in flat], F)
        return s
    def lathe(s, mat, c, ax, prof, n=16, cap=True, base=False):
        """Turned shape: prof = [(radius, distance along ax)], from the foot to the tip."""
        c, ax = Vector(c), Vector(ax).normalized(); a = ax.orthogonal().normalized(); b = ax.cross(a)
        return s.loft(mat, [[c + ax * h + (a * math.cos(t) + b * math.sin(t)) * r for t in (2 * math.pi * j / n for j in range(n))] for r, h in prof], cap, base)
    def cyl(s, mat, c, ax, r, h, n=16, bev=.006, base=False):
        bev = min(bev, r * .5, h * .5); return s.lathe(mat, c, ax, [(r, 0), (r, h - bev), (r - bev * .3, h - bev * .3), (r - bev, h)] if bev else [(r, 0), (r, h)], n, True, base)
    def pipe(s, mat, P, r, n=10, bend=0, seg=5, closed=False):
        """Round pipe through 3D points, corners swept with radius bend."""
        P = [Vector(p) for p in P]
        if bend: P = fillet(P, bend, seg, closed)
        m = len(P); R = []; a = None
        for i, p in enumerate(P):
            t = ((P[(i + 1) % m] - P[i - 1]) if closed or 0 < i < m - 1 else (P[1] - P[0] if i == 0 else P[-1] - P[-2])).normalized()
            a = t.orthogonal().normalized() if a is None else (a - t * a.dot(t)).normalized(); b = t.cross(a)
            rr = r[i] if isinstance(r, (list, tuple)) else r
            R.append([p + (a * math.cos(q) + b * math.sin(q)) * rr for q in (2 * math.pi * j / n for j in range(n))])
        if closed: return s.loft(mat, R + [R[0]], False)
        return s.loft(mat, R, True, True)
    def text(s, mat, t, u, v, size, w, align='CENTER'):
        cu = bpy.data.curves.new('t', 'FONT'); cu.body = t; cu.size = size; cu.align_x = align; cu.align_y = 'CENTER'; cu.resolution_u = 1
        o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o)
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        s.put(mat, [(p.co.x + u, p.co.y + v, w) for p in me.vertices], [tuple(q.vertices) if q.normal.z > 0 else tuple(q.vertices)[::-1] for q in me.polygons])
        bpy.data.objects.remove(o); bpy.data.curves.remove(cu); bpy.data.meshes.remove(me); return s
    def done(s, name, comp, label, grp='fix', room=None, slot=None, uv=None, origin=None, sharp=38, **extra):
        """One object from everything collected (materials as slots). uv(co, normal) overrides the box mapping."""
        K = s.K; V, F, MI, mats = [], [], [], list(s.d)
        for i, m in enumerate(mats):
            v, f = s.d[m]; o = len(V); V += v; F += [tuple(k + o for k in q) for q in f]; MI += [i] * len(f)
        me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F)
        for m in mats: me.materials.append(K.M(m))
        me.polygons.foreach_set('material_index', MI); me.update()
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges); bm.to_mesh(me); bm.free()
        K.box_uv(me)
        if uv:
            L = me.uv_layers['UVMap']
            for p in me.polygons:
                for li in p.loop_indices: L.data[li].uv = uv(me.vertices[me.loops[li].vertex_index].co, p.normal)
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
        ob = K.link(bpy.data.objects.new(name, me))
        md = ob.modifiers.new('wn', 'WEIGHTED_NORMAL'); md.keep_sharp = True; md.weight = 80   # flat faces stay flat beside eased edges
        m2 = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get())
        ob.modifiers.clear(); ob.data = m2; m2.name = name; bpy.data.meshes.remove(me)
        if origin: m2.transform(Matrix.Translation(-Vector(origin))); ob.location = origin
        K.tag(ob, comp, label, grp, room, slot, **extra); s.d = {}; return ob

# ---------------------------------------------------------------- cabinet joinery (all in feet)
CAB, HW, HINGE = 'cab_greige', 'nickel', 'bronze_dark'
DOOR = [(0, 0), (0, .048), (.007, .058), (.02, .065), (.172, .065), (.18, .0625), (.187, .052), (.192, .040), (.206, .036), (.222, .040), (.30, .0595), (.309, .0605), (.312, .064)]
DRAWER = [(0, 0), (0, .040), (.008, .047), (.045, .0625), (.055, .0632), (.058, .066)]
KNOB = [(.028, 0), (.028, .006), (.017, .014), (.0135, .032), (.019, .044), (.042, .052), (.051, .064), (.049, .078), (.034, .09), (.012, .095)]
def rect(a, b, c, d): return [(a, c), (b, c), (b, d), (a, d)]
def knob(g, u, v, w=.065): g.lathe(HW, (u, v, w - .001), (0, 0, 1), KNOB, 18)
def hinge(g, u, v, s):
    """Partly exposed cabinet hinge: knuckle in the gap and a leaf on the frame. s = side the frame is on."""
    g.pipe(HINGE, [(u + s * .011, v - .062, .03), (u + s * .011, v + .062, .03)], .0095, 8); g.box(HINGE, *sorted((u + s * .011, u + s * .03)), v - .052, v + .052, 0, .006, .002)
def door(c, h, a, b, v0, v1, side=0, low=False):
    """side: +1 knob on the +u edge, -1 on the -u edge; low: knob at the bottom (wall cabinets)."""
    c.step(CAB, rect(a, b, v0, v1), DOOR)
    if side:
        knob(h, b - .085 if side > 0 else a + .085, v0 + .14 if low else v1 - .14)
        for v in (v0 + .28, v1 - .28): hinge(h, a if side > 0 else b, v, -side)
def drawer(c, h, a, b, v0, v1, k=True):
    c.step(CAB, rect(a, b, v0, v1), DRAWER)
    if k: knob(h, (a + b) / 2, (v0 + v1) / 2, .066)
TOE, TOP = .34, 3.0; DR = (2.36, 2.86); DO = (.44, 2.24)
def carcass(c, a, b, v0, v1, depth, stiles=()):
    """Face frame and box; stiles are the joints between boxes, cut as fine V-grooves."""
    cuts = [a, *stiles, b]
    for p, q in zip(cuts, cuts[1:]): c.box(CAB, p, q, v0, v1, -depth, 0, .004, skip=(2,))   # no top: the counter covers it

# ---------------------------------------------------------------- plan (feet)
CT, BAR = 3.12, 3.67                                                   # top of the counter, top of the bar
FC = (28.65, 26.5)                                                     # cabinet corner where the 45 degree face starts
SK = dict(x0=25.85, x1=28.22, xm=27.24, y0=26.8, y1=27.96)             # sink cut-out: larger bowl on the left, its right end close to the angled corner (kitchen3)
def rounded(P, r): return fillet(P, r, 3)
LOW = [((20.13, 23.81), 0), ((22.33, 23.81), .02), ((22.33, 26.38), .03), ((28.6, 26.38), .04), ((29.98, 25), .04), ((29.98, 22.31), .02), ((32.09, 22.31), 0), ((32.09, 25.5), 0), ((29.2, 28.39), 0), ((20.13, 28.39), 0)]
BARP = [((20.11, 28.22), 0), ((29.13, 28.22), .03), ((31.92, 25.43), .03), ((31.92, 22.46), .03), ((29.35, 22.46), .05), ((29.35, 21.4), .05), ((33, 21.4), .06), ((33, 26), .06), ((29.5, 29.5), .06), ((20.11, 29.5), .02)]
KNEE = [(29.9, 21.9), (32.5, 21.9), (32.5, 25.67), (29.37, 28.8), (20.11, 28.8)]        # outside faces of the half wall

def build(K):
    S = face(22.2, 0, 0, 1); W = face(0, 26.5, 1, 0); R = face(30.1, 0, 0, -1); D = face(*FC, 1, -1); U = face(21.2, 0, 0, 1)
    room = 'kitchen'
    # ---------- base cabinets: south wall
    c, h = G(K), G(K); c.at(S); h.at(S)
    carcass(c, 19.45, 21.28, TOE, TOP, 2.05); carcass(c, 23.82, 26.5, TOE, TOP, 2.05, [25.46])
    drawer(c, h, 19.55, 21.19, *DR); door(c, h, 19.55, 21.19, *DO, 1)
    drawer(c, h, 23.91, 25.38, *DR); door(c, h, 23.91, 25.38, *DO, -1); door(c, h, 25.54, 26.36, DO[0], DR[1], 1)
    for a, b in ((19.45, 21.28), (23.82, 26.76)): c.box(CAB, a, b, 0, TOE, -.4, -.25, 0)
    # sink side: corner unit, drawer stack, one more unit, sink base with two false fronts, filler to the angled corner
    c.at(W); h.at(W)
    carcass(c, 22.2, FC[0], TOE, TOP, 1.86, [23.14, 24.16, 25.72, 28.44])
    door(c, h, 22.36, 23.06, DO[0], DR[1], 1)
    for v in (DR, (1.43, 2.24), (.44, 1.31)): drawer(c, h, 23.23, 24.08, *v)
    drawer(c, h, 24.25, 25.64, *DR); door(c, h, 24.25, 25.64, *DO, 1)
    for a, b, k in ((25.81, 27.03, 1), (27.13, 28.35, -1)): drawer(c, h, a, b, *DR); door(c, h, a, b, *DO, k)
    c.box(CAB, 21.94, FC[0] + .11, 0, TOE, -.4, -.25, 0)
    # angled face: narrow fillers either side of the dishwasher
    c.at(D); c.box(CAB, 0, .035, TOE, TOP, -.5, 0, .004); c.box(CAB, 2.0, 2.051, TOE, TOP, -.5, 0, .004)
    for p, d in ((FC, (.924, -.383)), ((30.1, 25.05), (.383, -.924)), ((22.2, 26.5), (.707, .707))): c.at(face(*p, *d)).box(CAB, -.05, .05, TOE, TOP, -.08, -.004, 0)     # close the corner joints
    c.at(R); h.at(R)
    carcass(c, -25.05, -22.31, TOE, TOP, 1.95, [-23.68])
    drawer(c, h, -24.93, -23.76, *DR); door(c, h, -24.93, -23.76, *DO, 1); drawer(c, h, -23.6, -22.43, *DR); door(c, h, -23.6, -22.43, *DO, -1)
    c.box(CAB, -25.16, -22.31, 0, TOE, -.4, -.25, 0)
    c.done('kitchen_base', 'cab', 'Base cabinets (doors left of the sink and on the short return are approximate)', room=room, slot='cab', sharp=9); h.done('kitchen_base_hw', 'cab', 'Cabinet knobs and hinges', room=room)      # low angle keeps the panel bevels crisp

    # ---------- wall cabinets: 30 in. tall, short boxes over the refrigerator and the microwave, small crown
    V0, V1 = 4.5, 7.0; c, h = G(K), G(K); c.at(U); h.at(U)
    for a, b, v in ((16.4, 19.45, 5.96), (19.45, 21.28, V0), (21.28, 23.82, 5.8), (23.82, 25.42, V0), (25.42, 28.6, V0)):
        c.box(CAB, a, b, v, V1, -1.1, 0, .004, back=False)
        if v == V0: c.box(CAB, a, b, V0 - .03, V0, -.07, 0, .004)                                       # light rail
    for a, b, v, k in ((16.5, 17.88, 6.05, 1), (17.97, 19.36, 6.05, -1), (19.54, 21.2, 4.58, 1), (21.37, 22.51, 5.88, 1), (22.6, 23.74, 5.88, -1), (23.91, 25.34, 4.58, 1), (25.51, 26.97, 4.58, 1), (27.06, 28.51, 4.58, -1)):
        door(c, h, a, b, v, 6.92, k, True)
    c.at(FLOOR); P = [(20.12, 16.4), (21.2, 16.4), (21.2, 28.6), (20.12, 28.6)]; prof = [(0, 6.93), (.018, 6.93), (.022, 6.955), (.032, 6.97), (.05, 7.0), (.078, 7.035), (.088, 7.05), (.088, 7.062), (.1, 7.066), (.1, 7.09), (.09, 7.095), (0, 7.095)]
    sweep(c, CAB, P, prof); c.put(CAB, [(x, y, 7.094) for x, y in ((20.12, 16.4), (21.2, 16.4), (21.2, 28.6), (20.12, 28.6))], [(0, 1, 2, 3)])
    c.done('kitchen_uppers', 'cab', 'Wall cabinets', room=room, slot='cab', sharp=9); h.done('kitchen_uppers_hw', 'cab', 'Cabinet knobs and hinges', room=room)      # low angle keeps the panel bevels crisp

    # ---------- quartz: veins run over the edge and up the riser because both are unfolded from the slab
    def unfold(z0, off=(0, 0), up=1):
        def f(co, n):
            if abs(n.z) > .7: return (co.x + off[0], co.y + off[1])
            q = Vector((n.x, n.y)).normalized() * (z0 - co.z) * up; return (co.x + q.x + off[0], co.y + q.y + off[1])
        return f
    g = G(K); cut = rrect(SK['x0'], SK['x1'], SK['y0'], SK['y1'], .055, 4)
    g.plate('quartz', rounded([p for p, _ in LOW], [r for _, r in LOW]), TOP, CT, [cut], .012, back=True)
    g.plate('quartz', rounded([(20.13, 19.47), (22.33, 19.47), (22.33, 21.28), (20.13, 21.28)], [0, .02, .02, 0]), TOP, CT, (), .012, back=True)
    # riser between the counter and the bar
    path = [(20.13, 28.4), (29.2, 28.4), (32.1, 25.5), (32.1, 22.3), (29.92, 22.3)]
    sweep(g, 'quartz', path, [(0, CT), (.052, CT), (.052, 3.55), (0, 3.55)], flip=False)
    g.done('kitchen_counter', 'counter', 'Quartz countertop', room=room, slot='counter', uv=unfold(CT))
    g.plate('quartz', rounded([p for p, _ in BARP], [r for _, r in BARP]), 3.55, BAR, (), .014, back=True)
    g.done('kitchen_bar', 'counter', 'Raised breakfast bar', room=room, slot='counter', uv=unfold(BAR, (2.9, 1.3)))

    # ---------- half wall and its baseboard
    g = G(K)
    outer = [Vector(p) for p in KNEE]
    for a, b in zip(outer, outer[1:]): g.put('wall_paint', [(a.x, a.y, 0), (b.x, b.y, 0), (b.x, b.y, 3.55), (a.x, a.y, 3.55)], [(0, 1, 2, 3)])
    g.put('wall_paint', [(29.9, 22.31, 0), (29.9, 21.9, 0), (29.9, 21.9, 3.55), (29.9, 22.31, 3.55)], [(0, 1, 2, 3)])
    def wuv(co, n): t = Vector((-n.y, n.x)); return (co.x * t.x + co.y * t.y, co.z)
    g.done('kitchen_halfwall', 'ipaint', 'Half wall behind the counter', room=room, slot='walls:kitchen', uv=wuv)
    sweep(g, 'trim_white', [(29.9, 22.3)] + KNEE, [(0, 0), (.045, 0), (.045, .27), (.038, .3), (.02, .325), (.014, .345), (0, .345)])
    g.done('kitchen_halfwall_base', 'trim', 'Baseboard', room=room)

    # ---------- backsplash
    g = G(K); g.at(face(20.1, 0, 0, 1))
    P = [(19.46, CT), (21.29, CT), (21.29, 2.95), (23.81, 2.95), (23.81, CT), (28.39, CT), (28.39, V0 + .02), (19.46, V0 + .02)]
    g.plate('subway', P, 0, .028, (), 0)
    g.done('kitchen_splash', 'splash', 'Subway tile backsplash', room=room, uv=lambda co, n: (co.y if abs(n.x) > .5 else co.x, co.z - CT))
    # outlets: two lie on their side in the riser (kitchen3); one at the end of the backsplash (family1)
    def outlet(g, f, u, v, flat=False, gfci=False):
        m = f @ Matrix.Translation((u, v, 0)); g.at(m @ Matrix.Rotation(math.pi / 2, 4, 'Z') if flat else m)
        g.box('plastic_white', -.115, .115, -.19, .19, 0, .017, .012, r=.012)
        if gfci:
            g.box('plastic_white', -.055, .055, -.11, .11, .017, .026, .004); g.box('plastic_black', -.03, .03, .006, .024, .026, .03, .001); g.box('label_white', -.03, .03, -.024, -.006, .026, .03, .001)
        for q in (-.065, .065):
            if not gfci: g.box('plastic_white', -.055, .055, q - .05, q + .05, .017, .025, .004, r=.03)
            for x, l in ((-.022, .016), (.022, .02)): g.box('plastic_black', x - .003, x + .003, q - l + .012, q + l + .008, .024, .0265, 0)
            g.box('plastic_black', -.008, .008, q - .034, q - .02, .024, .0265, 0, r=.006, n=2)
        g.lathe(HW, (0, 0, .017), (0, 0, 1), [(.011, 0), (.009, .003)], 8) if not gfci else None
    g = G(K); o = 1 / math.sqrt(2); inn = .052
    outlet(g, face(29.2 - inn * o + .0, 28.4 - inn * o, 1, -1), .75, 3.335, True); outlet(g, face(32.1 - inn, 0, 0, -1), -24.55, 3.335, True); outlet(g, face(20.128, 0, 0, 1), 27.9, 3.95, gfci=True)
    g.done('kitchen_outlets', 'wire', 'Kitchen outlets (positions approximate)', room=room)
    g = G(K); outlet(g, face(20.128, 0, 0, 1), 20.25, 3.95, gfci=True); g.done('kitchen_outlet_left', 'wire', 'Counter outlet (position approximate)', room=room)

    pantry(K); sink(K); fridge(K); range_(K); microwave(K); dishwasher(K, D); laundry(K, outlet)

def sweep(g, mat, path, prof, flip=True):
    """Mitred moulding along an open plan path. prof = [(out, z)] with out to the right of travel, listed from the bottom of the wall round to the top."""
    P = [Vector((p[0], p[1], 0)) for p in path]; n = len(P); R = []
    for i in range(n):
        a = (P[i] - P[i - 1]).normalized() if i else None; b = (P[i + 1] - P[i]).normalized() if i < n - 1 else None; a = a or b; b = b or a
        ra, rb = Vector((a.y, -a.x, 0)), Vector((b.y, -b.x, 0)); m = (ra + rb).normalized(); k = 1 / max(.2, m.dot(ra))
        R.append([P[i] + m * (o * k) + Vector((0, 0, z)) for o, z in prof])
    k = len(prof); V = [v for r in R for v in r]; F = []
    for i in range(n - 1):
        for j in range(k - 1): F.append((i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1))
    F += [tuple(range(k)), tuple((n - 1) * k + j for j in range(k))[::-1]]
    return g.put(mat, V, F)

# ---------------------------------------------------------------- pantry
def pantry(K):
    """The scan and data.js have no wall for the pantry, so its enclosure is here; the door is hung with openings.py's own joinery so it matches the rest."""
    try: from parts import openings as O
    except ImportError: O = None
    y0, y1, dh, top = 13.6, 16.12, getattr(O, 'DH', 6.8), 8.0; g = G(K); g.at(FLOOR); m = 'wall_paint'
    for a, b, c, d, z in ((22.1, 22.5, 13.4, y0, 0), (22.1, 22.5, y1, 16.3, 0), (20.1, 22.1, 15.9, 16.3, 0)): g.box(m, a, b, c, d, z, top, 0)
    g.box(m, 22.1, 22.5, y0, y1, dh, top, 0, back=True); g.put(m, [(20.1, 13.4, top - .002), (22.1, 13.4, top - .002), (22.1, 15.9, top - .002), (20.1, 15.9, top - .002)], [(0, 1, 2, 3)])
    g.done('pantry_walls', 'ipaint', 'Pantry closet walls', 'shell', 'kitchen', 'walls:kitchen')
    if O and not bpy.data.objects.get('d_pantry_leaf'):
        O.K = K; O.interior_door('d_pantry', 'Pantry door', (22.3, y0), math.pi / 2, y1 - y0, -.2, .2, -1, 'a', 0, 'kitchen', 1.6)      # kitchen2: shut, knuckles on the dining side

# ---------------------------------------------------------------- sink and faucet
def sink(K):
    g = G(K); s = SK; m = 'sink_dark'; z = TOP - .004
    A, B = rrect(s['x0'] + .02, s['xm'] - .035, s['y0'] + .02, s['y1'] - .02, .07, 5), rrect(s['xm'] + .035, s['x1'] - .02, s['y0'] + .02, s['y1'] - .02, .07, 5)
    g.plate(m, rrect(s['x0'] - .06, s['x1'] + .06, s['y0'] - .06, s['y1'] + .06, .05), z - .01, z, [A, B], .004)
    for Q, dep in ((A, .72), (B, .66)):
        g.step(m, Q, [(0, z - .005), (.004, z - .03), (.012, z - dep + .06), (.022, z - dep + .025), (.045, z - dep + .006), (.08, z - dep), (.2, z - dep - .004)])
        cx, cy = (min(p[0] for p in Q) + max(p[0] for p in Q)) / 2, (s['y0'] + s['y1']) / 2 + .1
        g.lathe('steel_brushed', (cx, cy, z - dep - .004), (0, 0, 1), [(.16, 0), (.16, .006), (.15, .01), (.135, .008), (.12, -.0), (.115, .001)], 24); g.lathe('plastic_black', (cx, cy, z - dep - .004), (0, 0, 1), [(.07, .001), (.07, .006), (.06, .01), (.02, .012)], 16)
    g.done('kitchen_sink', 'ksink', 'Double-bowl undermount sink', room='kitchen')
    # pull-down faucet: deck plate, body, high arc turned toward the big bowl, side lever; soap pump to its right
    x, y, N = 27.06, 28.17, HW; r = .29; q = Vector((-.5, -.866, 0)); zt = 3.94
    g.box(N, x - .42, x + .42, y - .105, y + .105, CT, CT + .028, .012, r=.105, n=6)
    g.lathe(N, (x, y, CT + .026), (0, 0, 1), [(.098, 0), (.098, .012), (.085, .03), (.076, .05), (.074, .42), (.078, .43), (.078, .446), (.07, .456), (.05, .47), (.046, .5)], 22)
    arc = [Vector((x, y, CT + .5)), Vector((x, y, zt))] + [Vector((x, y, zt)) + q * (r - r * math.cos(t)) + Vector((0, 0, r * math.sin(t))) for t in (math.pi * i / 20 for i in range(1, 21))]
    end = arc[-1]; g.pipe(N, arc + [end - Vector((0, 0, .06))], .044, 18)
    g.lathe(N, end - Vector((0, 0, .05)), (0, 0, -1), [(.046, 0), (.053, .005), (.053, .02), (.048, .028), (.052, .05), (.066, .2), (.068, .24), (.06, .252)], 20); g.lathe('plastic_black', end - Vector((0, 0, .29)), (0, 0, -1), [(.052, 0), (.05, .014)], 16)
    g.lathe(N, (x + .06, y, CT + .3), (1, 0, 0), [(.05, 0), (.05, .06), (.044, .066), (.047, .072), (.047, .115), (.036, .125)], 16)
    g.pipe(N, [(x + .15, y, CT + .3), (x + .19, y - .005, CT + .33), (x + .215, y - .01, CT + .42), (x + .225, y - .012, CT + .55)], [.02, .019, .017, .021], 10)
    sx = 27.76; g.lathe(N, (sx, y, CT), (0, 0, 1), [(.075, 0), (.075, .012), (.058, .03), (.05, .06), (.03, .085), (.024, .2), (.04, .21), (.042, .25), (.03, .262)], 16)
    g.pipe(N, [(sx, y, CT + .235), (sx - .1, y - .13, CT + .245), (sx - .15, y - .195, CT + .2)], .016, 8, .05)
    g.done('kitchen_faucet', 'ksink', 'Pull-down faucet and soap pump', room='kitchen')

# ---------------------------------------------------------------- appliances
WH, BK, GY = 'appliance_white', 'appliance_black', 'plastic_gray'
def bar_handle(g, mat, a, b, r=.032, out=.13, foot=.07):
    """Curved appliance handle between two points on a face (u, v) that returns to the door at both ends."""
    a, b = Vector((*a, 0)), Vector((*b, 0)); d = (b - a).normalized(); O = Vector((0, 0, out))
    g.pipe(mat, [a, a + d * foot * .4 + O * .75, a + d * (foot + .12) + O, b - d * (foot + .12) + O, b - d * foot * .4 + O * .75, b], r * 1.1, 12, .08, 5)
def fridge(K):
    g = G(K); g.at(face(22.42, 0, 0, 1)); y0, ym, y1, top = 16.47, 17.76, 19.4, 5.74
    g.box(WH, y0 + .02, y1 - .02, .06, top - .03, -2.25, 0, .012, r=.02); g.box('rubber', y0 + .05, y1 - .05, .42, top - .05, 0, .035, 0)
    a, b = y0, ym - .014; da, db, dv0, dv1 = a + .3, b - .36, 3.18, 4.42
    def leaf(p, q, holes=()): g.plate(WH, rrect(p, q, .4, top, .045, 4), .035, .3, holes, .022)
    H = rrect(da + .05, db - .05, dv0 + .1, dv0 + .74, .05, 4); leaf(a, b, [H]); leaf(ym + .014, y1)
    # dispenser: bezel, lit recess with paddles and a tray, control strip above
    fr = rrect(da - .02, db + .02, dv0, dv1, .05, 4); g.plate('plastic_white', fr, .298, .322, [H], .012)
    g.step('plastic_white', H, [(0, .31), (.012, .2), (.035, .1), (.06, .085)])
    g.box(GY, da + .1, db - .1, dv0 + .105, dv0 + .13, .09, .29, .006)
    for i in range(9): u = da + .13 + i * (db - da - .26) / 8; g.box('plastic_black', u - .008, u + .008, dv0 + .13, dv0 + .1335, .11, .27, 0)
    for u in (da + .19, db - .19): g.box('plastic_white', u - .055, u + .055, dv0 + .36, dv0 + .52, .085, .15, .012, r=.02); g.lathe(GY, (u, dv0 + .74, .19), (0, -1, 0), [(.035, 0), (.03, .06), (.022, .07)], 10)
    g.box(GY, da + .09, db - .09, dv1 - .19, dv1 - .15, .32, .325, .001); 
    for i in range(4): u = da + .12 + i * (db - da - .24) / 3; g.cyl(GY, (u, dv1 - .34 + .09, .32), (0, 0, 1), .016, .006, 10, .002)
    g.box(GY, da + .2, db - .2, dv1 - .09, dv1 - .07, .32, .324, 0)
    for u in (ym - .115, ym + .115): pull(g, u, 2.1, 4.85, .3)
    g.box(GY, y0 + .04, y1 - .04, .05, .36, 0, .17, .01)
    for i in range(6): g.box('plastic_black', y0 + .14, y1 - .14, .1 + i * .037, .118 + i * .037, .165, .172, 0)
    for u in (y0 + .16, y1 - .16): g.box(WH, u - .12, u + .12, top - .03, top + .03, -.1, .2, .012, r=.02)
    g.done('fridge', 'appl', 'Side-by-side refrigerator with ice and water dispenser', room='kitchen')
def pull(g, u, v0, v1, w):
    """Long moulded refrigerator pull: flat strap, bowed out, blending into the door at both ends."""
    n = 14; R = []
    for i in range(n + 1):
        t = i / n; e = min(t, 1 - t) * n / 2.5; k = min(1, e) ** .5 if e < 1 else 1; o = .012 + .125 * k + .012 * math.sin(math.pi * t); hw = .045 - .006 * math.sin(math.pi * t); v = v0 + (v1 - v0) * t; th = .055
        lo = w - .004 if e < .55 else w + o - th
        R.append([(u + a, v, z) for a, z in ((hw, lo), (hw, w + o - .02), (hw - .015, w + o - .003), (0, w + o), (-hw + .015, w + o - .003), (-hw, w + o - .02), (-hw, lo))])
    g.loft(WH, [r[::-1] for r in R], True, True)
def range_(K):
    g = G(K); a, b, m = 21.31, 23.79, 22.55; F = 22.25; g.at(face(F, 0, 0, 1))
    g.box(WH, a, b, .1, 2.98, -2.1, 0, .008); g.box('plastic_black', a + .03, b - .03, 0, .12, -1.9, -.08, 0)
    for u in (a + .16, b - .16): g.cyl('plastic_black', (u, 0, -.2), (0, 1, 0), .05, .1, 10, 0)
    # storage drawer, oven door with window and bar handle
    g.box(BK, a + .02, b - .02, .16, 2.93, 0, .012, 0)
    g.step(WH, rrect(a + .008, b - .008, .16, .84, .03), [(0, .012), (0, .085), (.006, .098), (.02, .105)]); g.box(WH, a + .4, b - .4, .7, .76, .1, .135, .014, r=.02)
    win = rrect(a + .46, b - .46, 1.42, 2.2, .06, 4); g.plate(WH, rrect(a + .008, b - .008, .87, 2.68, .035), .012, .125, [win], .02)
    g.step(BK, win, [(-.004, .112), (.012, .112), (.02, .106), (.05, .106)]); g.step('glass_smoke', inset(win, .09), [(0, .106), (.004, .108)])
    bar_handle(g, WH, (a + .2, 2.5), (b - .2, 2.5), .036, .17)
    g.at(face(F, 0, 0, 1)); g.box(WH, a + .008, b - .008, 2.71, 2.93, .0, .07, .02, r=.02)
    # cooktop: porcelain rim with a glass panel and printed elements
    g.at(FLOOR); g.plate(WH, rrect(20.6, F + .12, a, b, .035, 4), 2.95, 3.075, [rrect(20.72, F - .0, a + .1, b - .1, .05, 4)], .02)
    g.box(BK, 20.72, F, a + .1, b - .1, 3.0, 3.062, .003, r=.05, n=4)
    for x, y, r in ((21.78, a + .68, .33), (21.78, b - .68, .4), (21.05, a + .68, .29), (21.05, b - .68, .29)):
        for q in (r, r * .68):
            n = 32; g.loft(GY, [[(x + rr * math.cos(2 * math.pi * j / n), y + rr * math.sin(2 * math.pi * j / n), 3.0632) for j in range(n)] for rr in (q, q - .011)], False)
        g.loft('equip_charcoal', [[(x + rr * math.cos(2 * math.pi * j / 32), y + rr * math.sin(2 * math.pi * j / 32), 3.0628) for j in range(32)] for rr in (r - .013, r * .68 + .003)], False)
    # backguard: white shell with black cap and base lines, clock in the middle, two knobs each side
    B = face(20.6, 0, 0, 1); g.at(B)
    prof = [(3.0, .02), (3.12, .075), (3.17, .07), (3.86, .0), (3.93, -.05), (3.955, -.12), (3.955, -.45)]
    n = len(prof); g.put(WH, [(a, v, w) for v, w in prof] + [(b, v, w) for v, w in prof], [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)])
    for u, fl in ((a, 0), (b, 1)): L = [(u, v, w) for v, w in prof] + [(u, 3.0, -.45)]; g.put(WH, L, [tuple(range(len(L)))[::-1 if fl else 1]])
    def tilt(v): return .07 - (v - 3.17) * .07 / .69
    T = B @ Matrix.Translation((0, 3.17, .07)) @ Matrix.Rotation(-math.atan(.07 / .69), 4, 'X'); g.at(T)
    g.box(BK, a + .01, b - .01, .655, .715, -.01, .022, .008); g.box('plastic_black', a + .02, b - .02, .0, .03, -.01, .012, .004)
    g.box('plastic_gray', m - .46, m + .46, .16, .56, -.004, .008, .004, r=.04, n=4); g.box(BK, m - .3, m + .3, .34, .5, .006, .012, .002, r=.02); g.text('screen_ui', '12:00', m, .42, .11, .0128)
    for i in range(6): g.box('plastic_white', m - .36 + i * .125, m - .27 + i * .125, .21, .27, .006, .012, .003, r=.012, n=2)
    for u in (a + .24, a + .56, b - .56, b - .24):
        g.lathe(GY, (u, .33, -.002), (0, 0, 1), [(.125, 0), (.125, .003), (.12, .004)], 24)
        g.lathe(WH, (u, .33, .001), (0, 0, 1), [(.1, 0), (.1, .012), (.088, .02), (.082, .075), (.074, .085)], 20); g.box(WH, u - .02, u + .02, .245, .415, .08, .115, .008, r=.018); g.box('plastic_black', u - .004, u + .004, .375, .41, .114, .1165, 0)
    g.done('range', 'appl', 'Electric range', room='kitchen')
def microwave(K):
    g = G(K); a, b, v0, v1 = 21.31, 23.79, 4.4, 5.78; g.at(face(21.4, 0, 0, 1)); cp = 23.1
    g.box(WH, a, b, v0 + .02, v1, -1.27, 0, .006, back=False)
    g.put(GY, [(a, v0 + .019, 0), (a, v0 + .019, -1.27), (b, v0 + .019, -1.27), (b, v0 + .019, 0)], [(0, 1, 2, 3)])
    for u in (a + .6, b - .6): g.at(FLOOR); g.box(BK, 20.5, 21.1, u - .3, u + .3, v0 + .004, v0 + .02, .004, back=True)   # grease filters
    g.at(face(21.4, 0, 0, 1))
    g.box(BK, a + .015, b - .015, v0 + .03, v1 - .02, 0, .012, 0)
    g.box(WH, a, b, v1 - .235, v1, .0, .12, .02, r=.015)
    for i in range(3): g.box('plastic_black', a + .14, b - .14, v1 - .2 + i * .04, v1 - .185 + i * .04, .118, .1215, 0)
    win = rrect(a + .2, cp - .24, v0 + .24, v1 - .5, .05, 4); g.plate(WH, rrect(a, cp - .008, v0, v1 - .245, .025), .012, .13, [win], .022)
    g.step(BK, win, [(-.004, .118), (.014, .118), (.022, .108), (.03, .108)]); g.step('glass_smoke', inset(win, .07), [(0, .108), (.003, .1105)])
    g.box(GY, a + .82, a + 1.07, v1 - .335, v1 - .305, .13, .133, 0)
    v = (v0 + v1 - .245) / 2; bar_handle(g, WH, (cp - .1, v0 + .12), (cp - .1, v1 - .36), .028, .13, .05)
    g.at(face(21.4, 0, 0, 1)); g.box(WH, cp + .004, b, v0, v1 - .245, .012, .13, .02, r=.025)
    g.box(BK, cp + .09, b - .09, v1 - .43, v1 - .32, .129, .133, .001, r=.012); g.text('screen_ui', '12:00', (cp + b) / 2, v1 - .375, .08, .1335)
    for r in range(5):
        for q in range(3): u = cp + .1 + q * .172; g.box('plastic_white', u, u + .145, v0 + .1 + r * .118, v0 + .195 + r * .118, .128, .134, .003, r=.014, n=2); g.box(GY, u + .055, u + .09, v0 + .137 + r * .118, v0 + .15 + r * .118, .134, .1346, 0)
    g.done('microwave', 'appl', 'Over-range microwave', room='kitchen')
def dishwasher(K, D):
    g = G(K); g.at(D); a, b = .045, 1.99
    g.box(BK, .034, 2.001, .34, TOP + .001, -.05, .004, 0)
    g.plate(WH, rrect(a, b, .4, 2.52, .02), .004, .085, (), .014)
    # control fascia leans out over the door; pocket latch, button row and a dial mark
    pr = [(2.535, .03), (2.535, .1), (2.56, .118), (2.9, .1), (2.945, .085), (2.96, .05)]; n = len(pr)
    g.put(WH, [(a, v, w) for v, w in pr] + [(b, v, w) for v, w in pr], [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)] + [tuple(range(n)), tuple(range(n, 2 * n))[::-1]])
    T = D @ Matrix.Translation((0, 2.56, .118)) @ Matrix.Rotation(-math.atan(.018 / .34), 4, 'X'); g.at(T)
    g.box('plastic_black', a + .62, a + .92, .16, .185, -.004, .002, 0); g.box(WH, a + .6, a + .94, .185, .22, -.004, .016, .006, r=.012)
    for i in range(5): g.box(GY, a + 1.12 + i * .095, a + 1.18 + i * .095, .15, .18, -.004, .005, .002)
    g.lathe(WH, (b - .22, .165, -.003), (0, 0, 1), [(.062, 0), (.06, .012), (.05, .03), (.044, .034)], 18); g.box(GY, b - .226, b - .214, .175, .222, .02, .032, 0)
    g.at(D); g.box(WH, a, b, .06, .36, -.25, -.17, .008)
    for i in range(4): g.box(GY, a + .3, b - .3, .13 + i * .045, .15 + i * .045, -.172, -.168, 0)
    g.done('dishwasher', 'appl', 'Dishwasher', room='kitchen')

# ---------------------------------------------------------------- laundry
def laundry(K, outlet):
    room = 'laundry'; N = face(19.7, 0, 0, -1)                          # north wall, seen from the room: u = -Y
    def machine(name, label, y0, y1, washer):
        g = G(K); x0, x1 = 17.35, 19.56; zt = 3.0
        g.at(FLOOR); g.box(WH, x0, x1, y0, y1, .06, zt, .025, r=.04)
        for x in (x0 + .15, x1 - .15):
            for y in (y0 + .15, y1 - .15): g.cyl('plastic_black', (x, y, 0), (0, 0, 1), .06, .07, 10, 0)
        g.at(face(x0, 0, 0, -1))
        if washer:
            g.box(GY, -y1 + .03, -y0 - .03, 2.72, 2.735, -.01, .002, 0)
            g.at(FLOOR); L = rrect(x0 + .06, x1 - .52, y0 + .07, y1 - .07, .06, 4); g.step(WH, L, [(0, zt - .002), (0, zt + .028), (.008, zt + .038), (.02, zt + .042), (.1, zt + .042), (.14, zt + .036)])
            g.box('plastic_black', x0 + .042, x0 + .066, y0 + .25, y1 - .25, zt - .001, zt + .012, .002)
        else:
            P = rrect(-y1 + .36, -y0 - .36, .7, 2.2, .12, 5); g.plate(WH, P, 0, .045, (), .015); g.box(GY, -y0 - .52, -y0 - .44, 1.3, 1.62, .044, .05, .003, r=.02)
            g.at(FLOOR); g.box(WH, x0 + .1, x1 - .52, y0 + .1, y1 - .1, zt - .002, zt + .008, .006, r=.05)
        # sloped console in gray with a steel-look face
        g.at(face(19.1, 0, 0, -1)); pr = [(zt - .003, .06), (zt + .05, .055), (zt + .5, -.12), (zt + .55, -.17), (zt + .55, -.4), (zt - .003, -.4)]; n = len(pr); a, b = -y1 + .01, -y0 - .01
        g.put(WH, [(a, v, w) for v, w in pr] + [(b, v, w) for v, w in pr], [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)] + [tuple(range(n)), tuple(range(n, 2 * n))[::-1]])
        g.at(face(19.1, 0, 0, -1) @ Matrix.Translation((0, zt + .05, .055)) @ Matrix.Rotation(-math.atan(.175 / .45), 4, 'X'))
        g.box('equip_gray', a + .02, b - .02, .02, .47, -.004, .008, .004, r=.03)
        ks = (a + .4, b - .72, b - .34) if washer else (a + .5, b - .5)
        for u in ks: g.lathe('steel_brushed', (u, .25, .006), (0, 0, 1), [(.11, 0), (.11, .01), (.085, .02), (.078, .08), (.07, .088)], 20); g.box(WH, u - .008, u + .008, .26, .33, .09, .096, 0)
        for i in range(5): g.box(WH, a + .72 + i * .13, a + .8 + i * .13, .28, .3, .007, .0095, 0); g.cyl('label_white', (a + .76 + i * .13, .2, .007), (0, 0, 1), .012, .004, 8, 0)
        g.done(name, 'laundry', label, room=room)
    machine('washer', 'Top-load washer', 24.1, 26.35, True); machine('dryer', 'Dryer (position approximate)', 26.45, 28.7, False)
    # plastic utility sink in the corner by the garage door: deep tapered tub on four legs, faucet on the wall side
    g = G(K); g.at(FLOOR); x0, x1, y0, y1, zt = 17.75, 19.66, 21.72, 23.8, 2.86; M = 'plastic_white'
    I = rrect(x0 + .09, x1 - .33, y0 + .09, y1 - .09, .12, 5); g.plate(M, rrect(x0, x1, y0, y1, .06, 4), zt - .05, zt, [I], .015, back=True)
    g.step(M, I, [(0, zt - .02), (.02, zt - .06), (.09, zt - .95), (.12, zt - 1.02), (.2, zt - 1.05), (.45, zt - 1.07)])
    O = rrect(x0 + .03, x1 - .03, y0 + .03, y1 - .03, .06, 4); g.step(M, O, [(.2, zt - 1.12), (.1, zt - 1.06), (.05, zt - .95), (0, zt - .05)], False, True)
    for x in (x0 + .16, x1 - .16):
        for y in (y0 + .16, y1 - .16): sx, sy = (-.08 if x < 18.5 else .06), (-.05 if y < 22.7 else .05); g.pipe(M, [(x + sx, y + sy, 0), (x, y, zt - 1.0)], [.05, .062], 8); g.cyl('plastic_gray', (x + sx, y + sy, 0), (0, 0, 1), .06, .05, 8, 0)
    cy = (y0 + y1) / 2; g.lathe('steel_brushed', ((x0 + x1) / 2 - .12, cy, zt - 1.07), (0, 0, 1), [(.12, 0), (.11, .008), (.06, .002)], 16)
    g.pipe(M, [((x0 + x1) / 2 - .12, cy, zt - 1.1), ((x0 + x1) / 2 - .12, cy, 1.0), (19.45, cy, 1.0), (19.45, cy, 1.25), (19.7, cy, 1.25)], .062, 10, .12, 4)
    g.box('chrome', x1 - .27, x1 - .1, cy - .42, cy + .42, zt, zt + .05, .012, r=.05)
    for y in (cy - .33, cy + .33): g.lathe('chrome', (x1 - .185, y, zt + .045), (0, 0, 1), [(.05, 0), (.045, .06), (.06, .08), (.06, .13), (.045, .15)], 12); g.box('chrome', x1 - .32, x1 - .16, y - .022, y + .022, zt + .15, zt + .175, .008, r=.015)
    g.pipe('chrome', [(x1 - .185, cy, zt + .04), (x1 - .185, cy, zt + .19), (x1 - .85, cy, zt + .26), (x1 - .88, cy, zt + .16)], .03, 10, .07)
    g.done('utility_sink', 'laundry', 'Plastic utility sink with faucet', room=room)
    # wall things: washer box with valves, hoses, plug, towel rod, wire shelf, peg rail
    g = G(K); g.at(N); u, v = -25.05, 3.95
    g.plate(M, rrect(u - .42, u + .42, v - .36, v + .36, .03), 0, .03, [rect(u - .32, u + .32, v - .26, v + .26)], .008); g.box('plastic_gray', u - .32, u + .32, v - .26, v + .26, 0, .004, 0)
    for q, m in ((-.17, 'label_yellow'), (.17, 'screen_ui')):
        g.lathe('brass', (u + q, v - .24, .06), (0, 1, 0), [(.035, 0), (.035, .05), (.045, .055), (.045, .12), (.03, .14)], 10); g.pipe('brass', [(u + q, v - .04, .06), (u + q, v - .04, .16)], .016, 8); g.box(m if q < 0 else 'plastic_black', u + q - .055, u + q + .055, v - .065, v - .015, .15, .175, .006)
    for q in (-.17, .17): g.pipe('plastic_black' if q > 0 else 'plastic_gray', [(u + q, v - .24, .06), (u + q, v - .62, .07), (u + q * .6, v - 1.3, .06)], .034, 10, .12)
    g.pipe(GY, [(u, v - .14, .03), (u, v + .02, .1), (u + .03, v - .3, .11), (u + .1, v - 1.2, .06)], .05, 10, .1)
    g.done('washer_box', 'laundry', 'Washer box, valves and hoses', room=room)
    outlet(g, N, -24.02, 4.0); g.at(N); g.box('plastic_black', -24.07, -23.97, 3.9, 4.0, .024, .11, .015, r=.02); g.pipe('plastic_black', [(-24.02, 3.9, .08), (-24.02, 3.6, .1), (-24.12, 3.2, .09), (-24.2, 2.6, .07)], .018, 8, .1)
    g.done('laundry_outlet', 'wire', 'Laundry outlet', room=room)
    g.at(N)
    for u in (-25.05, -23.95): g.lathe(M, (u, 4.83, 0), (0, 0, 1), [(.095, 0), (.095, .02), (.07, .035), (.05, .06), (.05, .2), (.062, .215), (.062, .27), (.045, .285)], 14)
    g.pipe('steel_brushed', [(-25.0, 4.83, .235), (-24.0, 4.83, .235)], .02, 10)
    g.done('laundry_rod', 'trim', 'Towel rod', room=room)
    a, b, z = -28.95, -24.35, 5.75; wd = 1.0
    for w in (.03, wd * .5, wd): g.pipe('plastic_white', [(a, z, w), (b, z, w)], .011, 6)
    g.pipe('plastic_white', [(a, z - .12, wd + .012), (b, z - .12, wd + .012)], .011, 6)
    n = int((b - a) / .1)
    for i in range(n + 1): u = a + (b - a) * i / n; g.pipe('plastic_white', [(u, z + .012, .02), (u, z + .012, wd), (u, z - .12, wd)], .0055, 4)
    for u in (-28.2, -26.6, -24.9): g.pipe('plastic_white', [(u, z - .02, wd - .04), (u, z - .95, .03)], .016, 6); g.box(M, u - .03, u + .03, z - 1.03, z - .9, 0, .03, .006)
    g.done('laundry_shelf', 'trim', 'Wire shelf', room=room)
    g.at(face(0, 21.3, -1, 0)); g.box('trim_white', -19.15, -17.55, 5.34, 5.55, 0, .055, .012)                         # wall by the garage door, seen from the room
    for i in range(6):
        u = -19.02 + i * .268; g.box(HW, u - .035, u + .035, 5.37, 5.5, .055, .062, .003, r=.03); g.pipe(HW, [(u, 5.47, .06), (u, 5.45, .15), (u, 5.5, .19)], .013, 8, .03); g.pipe(HW, [(u, 5.4, .06), (u, 5.32, .1), (u, 5.33, .16), (u, 5.38, .175)], .013, 8, .03)
    g.done('laundry_pegs', 'trim', 'Peg rail', room=room)
