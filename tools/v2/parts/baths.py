"""Bath 3, Bath 4, both primary baths, the walk-in closet and all wire shelving.
Also holds the small loft/frame toolkit that living.py shares."""
import math, bpy, bmesh
from mathutils import Vector
import kit as K

# ---------- toolkit ----------
class Fr:
    """Local frame: u along the wall, v out of the wall, w up. Any axes; loft() fixes the winding when the frame is mirrored."""
    def __init__(s, o, V, W=(0, 0, 1), U=None):
        s.o, s.V, s.W = Vector(o), Vector(V).normalized(), Vector(W).normalized(); s.U = Vector(U).normalized() if U else s.V.cross(s.W)
        s.det = s.U.cross(s.V).dot(s.W)
    def __call__(s, u, v, w): return s.o + s.U * u + s.V * v + s.W * w
def wall(x, y, out): return Fr((x, y, 0), {'+x': (1, 0, 0), '-x': (-1, 0, 0), '+y': (0, 1, 0), '-y': (0, -1, 0)}[out])
ID = Fr((0, 0, 0), (0, 1, 0))
def sharp(o, deg=35):
    o.data.set_sharp_from_angle(angle=math.radians(deg)); return o
def set_uv(o, fn):
    me = o.data; L = me.uv_layers['UVMap']
    for p in me.polygons:
        for li in p.loop_indices: L.data[li].uv = fn(me.vertices[me.loops[li].vertex_index].co, p.normal)
    return o
def loft(rings, mat, F=ID, cap0=False, cap1=True, loop=False, deg=35, uv=None, name='loft'):
    """Skin rings of equal length. Rings are counter-clockwise seen from the side they grow toward (outside up, over the rim, down inside)."""
    n = len(rings[0]); V = [F(*p) for r in rings for p in r]; Q = []; m = len(rings)
    for i in range(m if loop else m - 1):
        a, b = i * n, ((i + 1) % m) * n
        for j in range(n): k = (j + 1) % n; Q.append((a + j, a + k, b + k, b + j))
    if cap0 and not loop: Q.append(tuple(range(n))[::-1])
    if cap1 and not loop: Q.append(tuple((m - 1) * n + j for j in range(n)))
    if F.det < 0: Q = [q[::-1] for q in Q]
    o = sharp(K.mesh(name, V, Q, mat, smooth=True), deg)
    return set_uv(o, uv) if uv else o
def rr(x0, x1, y0, y1, r, n=5):
    """Rounded rectangle, counter-clockwise, 4*(n+1) points (n=0: plain corners)."""
    if n == 0: return [(x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    r = max(0, min(r, (x1 - x0) / 2 - 1e-4, (y1 - y0) / 2 - 1e-4)); P = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1): a = math.radians(a0 + 90 * i / n); P.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return P
def flat(P, w): return [(x, y, w) for x, y in P]                 # ring lying level (tubs, sinks, bowls)
def up(P, v): return [(u, v, w) for w, u in P]                    # ring standing on a wall; P is in (w, u) so growth toward +v is outward
def bx(F, u0, u1, v0, v1, w0, w1, mat, b=.008, back=True, uv=None):
    """Box in a frame with an eased front edge. back=False drops the face against the wall."""
    b = min(b, (u1 - u0) / 3, (v1 - v0) / 3, (w1 - w0) / 3); r = lambda i: rr(w0 + i, w1 - i, u0 + i, u1 - i, 0, 0)
    R = ([up(r(b), v0), up(r(0), v0 + b)] if back else [up(r(0), v0)]) + [up(r(0), v1 - b), up(r(b), v1)]
    return loft(R, mat, F, cap0=back, deg=50, uv=uv)
def rod(F, a, b, r, mat, n=16, r2=None, ease=0):
    """Round bar between two local points."""
    A, B = F(*a), F(*b); d = (B - A); L = d.length; d.normalize(); s = d.orthogonal().normalized(); t = d.cross(s); r2 = r if r2 is None else r2
    st = [(0, r - ease), (ease, r), (L - ease, r2), (L, r2 - ease)] if ease else [(0, r), (L, r2)]
    return loft([[tuple(A + d * z + s * (q * math.cos(2 * math.pi * i / n)) + t * (q * math.sin(2 * math.pi * i / n))) for i in range(n)] for z, q in st], mat, cap0=True, deg=40)
def spin(F, u, w, prof, mat, n=24, v0=0):
    """Turned shape standing out of the wall at (u, w): prof = [(v, radius), ...]."""
    return loft([[(u + r * math.sin(2 * math.pi * i / n), v0 + v, w + r * math.cos(2 * math.pi * i / n)) for i in range(n)] for v, r in prof], mat, F, deg=40)
def turn(F, u, v, prof, mat, n=24):
    """Turned shape standing up at (u, v): prof = [(w, radius), ...]."""
    return loft([[(u + r * math.cos(2 * math.pi * i / n), v + r * math.sin(2 * math.pi * i / n), w) for i in range(n)] for w, r in prof], mat, F, deg=40)
def pipe(F, pts, r, mat, res=6, bend=1): return K.tube('pipe', [F(*p) for p in pts], r, mat, res=res, bend=bend)
def wires(segs, r, mat, name='wire'):
    """Many thin square-section wires as one mesh."""
    V, Q = [], []
    for a, b in segs:
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); s = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized() * r; t = d.cross(s); k = len(V)
        V += [a + s, a + t, a - s, a - t, b + s, b + t, b - s, b - t]; Q += [(k + i, k + (i + 1) % 4, k + 4 + (i + 1) % 4, k + 4 + i) for i in range(4)]
    return K.mesh(name, V, Q, mat, smooth=True)
def fin(objs, name, comp, label, room, slot=None, grp='fix'):
    return K.tag(K.join(objs, name), comp, label, grp, room, slot)

# ---------- ceramic accessories ----------
def ceramic_bar(F, u0, u1, w, mat='porcelain', bar='plastic_white'):
    """Ceramic towel bar as in the baths: two flared square posts and a square bar."""
    O = []
    for u in (u0, u1):
        P = [(0, .15, .175), (.035, .15, .175), (.055, .135, .155), (.11, .09, .105), (.17, .07, .08), (.25, .066, .074), (.27, .052, .06)]
        O.append(loft([up(rr(w - h, w + h, u - q, u + q, .025, 2), v) for v, q, h in P], mat, F, deg=40))
    O.append(bx(F, u0 + .06, u1 - .06, .18, .225, w - .022, w + .022, bar, .004)); return O
def soap_dish(F, u, w, s=.25, mat='porcelain'):
    r = lambda i, rad=.04: rr(w - s + i, w + s - i, u - s + i, u + s - i, rad, 3)
    O = [loft([up(r(0), 0), up(r(0), .05), up(r(.02), .075), up(r(.05), .075), up(r(.07), .06), up(r(.09), .012)], mat, F, deg=40)]
    O.append(loft([flat(rr(u - s + .06, u + s - .06, .01, .19 - i, .05, 4), w - s + .06 + z) for i, z in ((.02, 0), (0, .02), (0, .06), (.012, .072))], mat, F, cap0=True, deg=40)); return O

# ---------- tile ----------
T4 = 'subway_bath4x4'
def tile_uv(z0):
    """Grid of 4 in. tile that starts with a full course at z0."""
    return lambda c, n: (c.y, c.z - z0) if abs(n.x) > .6 else (c.x, c.z - z0) if abs(n.y) > .6 else (c.x, c.y)
def tiled(F, u0, u1, w0, w1, z0, t=.035, holes=()):
    """Wall tile over a rectangle, split around one window hole (u0, u1, w0, w1)."""
    O = []
    def part(a, b, c, d):
        if b - a > .02 and d - c > .02: O.append(bx(F, a, b, 0, t, c, d, T4, .004, back=False, uv=tile_uv(z0)))
    if not holes: part(u0, u1, w0, w1)
    for a, b, c, d in holes: part(u0, u1, w0, c); part(u0, u1, d, w1); part(u0, a, c, d); part(b, u1, c, d)
    return O
def band(F, u0, u1, w, rows=1, h=.5, L=.75):
    """Beige accent band, modelled tile by tile."""
    O = []; n = max(1, round((u1 - u0) / L)); s = (u1 - u0) / n; g = .006
    for r in range(rows):
        for i in range(n): O.append(bx(F, u0 + i * s + g, u0 + (i + 1) * s - g, .03, .047, w + r * h + g, w + (r + 1) * h - g, 'tile_band_cream', .006, back=False))
    return O

# ---------- alcove tub ----------
def alcove_tub(x0, x1, y0, y1, drain, H=1.3, mat='porcelain'):
    """Moulded tub, apron toward -x. drain: '+y' or '-y' end with the overflow."""
    def ring(z, fr, bk, dr, hd, r, n=6):
        c, d = (hd, dr) if drain == '+y' else (dr, hd); return flat(rr(x0 + fr, x1 - bk, y0 + c, y1 - d, r, n), z)
    R = [ring(0, .06, 0, 0, 0, .01), ring(H - .2, .06, 0, 0, 0, .01), ring(H - .17, .012, 0, 0, 0, .01), ring(H - .15, 0, 0, 0, 0, .012), ring(H - .03, 0, 0, 0, 0, .012), ring(H - .008, .01, 0, 0, 0, .012), ring(H, .03, .004, .004, .004, .012),
         ring(H + .002, .24, .17, .27, .22, .34), ring(H - .008, .265, .195, .295, .245, .33), ring(H - .04, .29, .22, .315, .27, .32), ring(H - .3, .32, .25, .34, .42, .31), ring(H - .65, .355, .29, .375, .68, .3), ring(.5, .39, .33, .41, .9, .28), ring(.41, .44, .38, .46, 1.0, .25), ring(.365, .53, .47, .56, 1.12, .2), ring(.35, .68, .62, .72, 1.3, .12)]
    O = [loft(R, mat, deg=50)]
    xm = (x0 + x1) / 2 + .03; s = 1 if drain == '+y' else -1; ye = y1 if s > 0 else y0
    F = Fr((xm, ye - s * .337, 0), (0, -s, 0))
    O += [spin(F, 0, H - .32, [(0, .125), (.03, .125), (.045, .11), (.047, .03)], 'chrome'), rod(F, (0, .04, H - .34), (0, .075, H - .27), .018, 'chrome', 8)]
    O.append(turn(ID, xm, ye - s * .95, [(.35, .09), (.362, .085), (.363, .05), (.355, .045)], 'chrome')); return O
def hand_shower(F, u, head, v=.035, drop=2.6, end=None):
    """Arm, diverter bracket, hand shower on its cradle, ribbed hose. end: local point where the hose lands (else back to the bracket)."""
    O = [spin(F, u, head, [(0, .125), (.012, .125), (.05, .06)], 'chrome', v0=v), pipe(F, [(u, v, head), (u, v + .25, head + .02), (u, v + .42, head - .1)], .036, 'chrome', 8)]
    b = Vector((u, v + .44, head - .16)); O += [rod(F, (b.x, b.y, b.z + .08), (b.x, b.y, b.z - .09), .052, 'chrome', 16, ease=.01), rod(F, (b.x - .1, b.y + .02, b.z - .05), (b.x + .06, b.y + .02, b.z - .05), .038, 'chrome', 14)]
    h0, h1 = (b.x, b.y + .03, b.z - .06), (b.x - .03, b.y + .62, b.z - .01); O.append(rod(F, h0, h1, .036, 'chrome', 14, .044, .008))
    G = Fr(F(h1[0], h1[1] + .1, h1[2] - .01), F.V * .5 - F.W * .86, F.W * .5 + F.V * .86)
    O += [spin(G, 0, 0, [(-.09, .05), (-.05, .11), (-.01, .16), (.012, .165), (.03, .155), (.031, .02)], 'chrome', 28), spin(G, 0, 0, [(.032, .125), (.036, .12), (.0365, .01)], 'plastic_gray', 24)]
    V, Q = [], []                                                                 # spray nozzles
    for k, q in ((6, .045), (12, .09)):
        for i in range(k):
            a = 2 * math.pi * i / k; n = len(V); V += [G(q * math.cos(a) + .01 * math.sin(t), .04, q * math.sin(a) + .01 * math.cos(t)) for t in (0, 1.57, 3.14, 4.71)]; Q.append((n, n + 1, n + 2, n + 3))
    O.append(K.mesh('noz', V, Q, 'plastic_black')); lo = b.z - drop
    P = [(b.x - .03, b.y - .02, b.z - .08), (b.x - .06, b.y - .1, b.z - drop * .45), (b.x - .06, b.y - .22, lo + .2), (b.x + .05, b.y - .25, lo), (b.x + .17, b.y - .22, lo + .22), (b.x + .14, b.y - .1, b.z - drop * .45), (b.x + .06, b.y + .02, b.z - .1)]
    if end: P = [P[0], (b.x - .05, b.y - .06, b.z - drop * .4), (b.x - .1, b.y - .2, lo + .3), (b.x, b.y - .22, lo), (b.x + .2, b.y - .2, lo + .3), end]
    O.append(pipe(F, P, .023, 'steel_brushed', 6)); return O
def valve(F, u, w, v=.035):
    return [spin(F, u, w, [(0, .27), (.015, .27), (.04, .24), (.055, .12), (.13, .1), (.15, .085), (.24, .078), (.26, .06)], 'chrome', 32, v), rod(F, (u, v + .2, w), (u + .05, v + .23, w - .26), .022, 'chrome', 10, .016)]
def tub_fittings(F, u, H, head=6.6):
    """Spout, valve trim, shower arm and hand shower on the plumbing wall."""
    v = .035
    return [spin(F, u, H + .5, [(0, .1), (.02, .1), (.05, .085), (.36, .07), (.4, .062), (.41, .05)], 'chrome', v0=v), rod(F, (u, v + .35, H + .45), (u, v + .35, H + .38), .05, 'chrome', 14), rod(F, (u, v + .33, H + .56), (u, v + .33, H + .63), .016, 'chrome', 8)] + valve(F, u, H + 1.05) + hand_shower(F, u, head, v, 2.0)

# ---------- toilet ----------
_toilet = {}
def toilet_mesh():
    """Two-piece toilet in local feet: wall at y = 0, bowl toward +y."""
    N = 40; P = 'porcelain'; O = []
    def egg(z, yb, yf, w, p=2.25):
        c = yb + (yf - yb) * .42; R = []
        for i in range(N):
            a = 2 * math.pi * i / N; s, k = math.sin(a), math.cos(a); y = math.copysign(abs(s) ** (2 / p), s); x = math.copysign(abs(k) ** (2 / p), k)
            R.append((w * x * (1 - .1 * max(0, y) ** 2), c + ((yf - c) if y > 0 else (c - yb)) * y, z))
        return R
    O.append(loft([egg(0, .42, 1.72, .36, 2.8), egg(.03, .4, 1.74, .375, 2.8), egg(.1, .42, 1.7, .355, 2.6), egg(.25, .46, 1.6, .31), egg(.45, .48, 1.58, .3), egg(.62, .5, 1.7, .34), egg(.8, .54, 1.92, .43), egg(.97, .6, 2.12, .53), egg(1.1, .66, 2.24, .585), egg(1.19, .7, 2.28, .6), egg(1.235, .71, 2.28, .598), egg(1.25, .73, 2.26, .58)], P, deg=60))
    O.append(loft([flat(rr(-w, w, .12, 1.02 - i, .12, 5), z) for w, i, z in ((.3, .12, .72), (.38, .06, .95), (.46, .02, 1.12), (.47, 0, 1.2), (.46, .01, 1.225))], P, cap0=True, deg=60))
    for i, (z0, z1, g) in enumerate(((1.256, 1.32, 0), (1.327, 1.4, .012))):       # seat ring and closed lid
        O.append(loft([egg(z0, .78 + g, 2.29 - g, .6 - g), egg(z0 + .012, .77 + g, 2.305 - g, .612 - g), egg(z1 - .02, .77 + g, 2.305 - g, .612 - g), egg(z1 - .004, .785 + g, 2.29 - g, .597 - g), egg(z1, .84 + g, 2.22 - g, .54 - g)] + ([egg(z1 + .012, 1.1, 1.9, .28)] if i else []), 'plastic_white', cap0=True, deg=50))
    for x in (-.24, .24): O += [loft([flat(rr(x - .06, x + .06, .72, .85, .03, 3), z) for z in (1.25, 1.385)] + [flat(rr(x - .045, x + .045, .735, .835, .025, 3), 1.4)], 'plastic_white', deg=40), turn(ID, x * 1.4, .95, [(.06, .05), (.1, .045), (.12, .02)], 'plastic_white', 12)]
    O.append(loft([flat(rr(-.66 - t, .66 + t, .06, .66 + t * .6, .1, 5), z) for t, z in ((-.05, 1.23), (0, 1.26), (.02, 1.5), (.05, 2.0), (.06, 2.33))], P, cap0=True, deg=60))
    ch = lambda i, z: flat(rr(-.79 + i, .79 - i, .035 + i * .5, .77 - i, .16, 1), z)                  # chunky lid with clipped corners
    O.append(loft([ch(.05, 2.325), ch(.005, 2.335), ch(0, 2.345), ch(0, 2.43), ch(.018, 2.462), ch(.07, 2.5), ch(.085, 2.504)], P, cap0=True, deg=22))
    F = Fr((0, .7, 0), (0, 1, 0)); O += [spin(F, .5, 2.14, [(-.02, .055), (.02, .055), (.04, .04), (.055, .03)], 'chrome', 16), rod(F, (.51, .05, 2.14), (.27, .065, 2.1), .02, 'chrome', 10, .028, .006)]
    O += [spin(ID, .62, .55, [(.004, .09), (.012, .09), (.02, .04)], 'chrome', 16), rod(ID, (.62, .01, .55), (.62, .15, .55), .025, 'chrome', 10), rod(ID, (.62, .15, .5), (.62, .15, .64), .035, 'chrome', 10), rod(ID, (.62, .15, .55), (.62, .27, .55), .045, 'chrome', 10), pipe(ID, [(.62, .15, .64), (.63, .17, .85), (.56, .25, 1.08), (.5, .28, 1.25)], .02, 'steel_brushed', 6)]
    return K.join(O, 'toilet')
def toilet(x, y, rot, label, room):
    """All toilets share one mesh."""
    me = _toilet.get('m'); o = K.link(bpy.data.objects.new('toilet', me)) if me else toilet_mesh(); _toilet['m'] = o.data
    o.location = (x, y, 0); o.rotation_euler = (0, 0, rot); o.name = 'toilet_' + room; return K.tag(o, 'toilet', label, 'fix', room)

# ---------- vanities ----------
CAB, PULL = 'cab_greige', 'bronze_dark'
def raised_door(F, u0, u1, w0, w1, v0, mat=CAB, rail=.17):
    r = lambda i: rr(w0 + i, w1 - i, u0 + i, u1 - i, 0, 0); q = min(rail, (w1 - w0) * .24); k = q + min(.09, (w1 - w0) * .12)
    return loft([up(r(0), v0), up(r(0), v0 + .05), up(r(.012), v0 + .062), up(r(q - .014), v0 + .062), up(r(q), v0 + .05), up(r(q + .006), v0 + .036), up(r(q + .02), v0 + .036), up(r(k), v0 + .058), up(r(k + .004), v0 + .06)], mat, F, deg=12)
def knob(F, u, w, v): return spin(F, u, w, [(0, .022), (.045, .018), (.055, .045), (.08, .052), (.095, .042), (.1, .01)], PULL, 14, v)
def pull(F, u, w, v, L=.3):
    return [rod(F, (u, v - .005, w + s * (L / 2 - .03)), (u, v + .08, w + s * (L / 2 - .03)), .014, PULL, 8) for s in (-1, 1)] + [rod(F, (u, v + .08, w - L / 2), (u, v + .08, w + L / 2), .017, PULL, 10, ease=.006)]
def open_top(o):
    """No lid under the quartz: the sink basin hangs through here."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z > .9], context='FACES'); bm.to_mesh(o.data); bm.free(); return o
def cabinet(F, u0, u1, D, H, fronts):
    """Box with toe kick. fronts: [(u0, u1, kind)], kind 'pair' or 'drawers'; a false front runs over the doors."""
    TK = .33; O = [open_top(bx(F, u0, u1, .002, D, TK, H, CAB, .006, back=False)), bx(F, u0 + .03, u1 - .03, .002, D - .24, 0, TK + .01, CAB, .004, back=False)]; g = .012; t = H - .03
    for a, b, kind in fronts:
        if kind == 'drawers':
            hs = [t, t - .5, t - 1.2, TK + .04]
            for i in range(3): O += [raised_door(F, a + g, b - g, hs[i + 1] + g, hs[i] - g, D, rail=.1), knob(F, (a + b) / 2, (hs[i] + hs[i + 1]) / 2, D + .055)]
        else:
            m = (a + b) / 2; z0, z1 = TK + .04 + g, t - .5 - g; O.append(raised_door(F, a + g, b - g, t - .5 + g, t - g, D, rail=.1))
            for c, d, h in ((a, m, m - .1), (m, b, m + .1)): O.append(raised_door(F, c + g, d - g, z0, z1, D)); O += pull(F, h, z1 - .3, D + .06)
    return O
def top_with_sink(F, u0, u1, D, z, sink, sw=1.55, sd=1.02, t=.1, over=0):
    """Quartz slab with a rectangular cut-out, polished edge, undermount basin. Returns (slab, basin pieces)."""
    a, b, c, d = sink - sw / 2, sink + sw / 2, D * .5 - sd / 2 + .06, D * .5 + sd / 2 + .06; e = .012; f = D + .09
    o = lambda i, w: flat(rr(u0 - over + i, u1 - i, .003 + i, f - i, .02, 3), w); h = lambda i, w: flat(rr(a - i, b + i, c - i, d + i, .1 + i, 3), w)
    slab = loft([o(e, z), o(0, z + e), o(0, z + t - e), o(e, z + t), h(e, z + t), h(0, z + t - e), h(0, z)], 'quartz', F, loop=True, deg=40)
    s = lambda i, w, r: flat(rr(a - .03 + i, b + .03 - i, c - .03 + i, d + .03 - i, r, 5), w)
    B = [loft([s(-.05, z - .012, .15), s(-.05, z - .002, .15), s(0, z - .002, .12), s(.012, z - .02, .12), s(.03, z - .3, .13), s(.05, z - .4, .14), s(.1, z - .44, .15), s(.3, z - .455, .12)], 'porcelain', F, deg=50)]
    B += [turn(F, sink, (c + d) / 2 - .05, [(z - .455, .075), (z - .447, .072), (z - .446, .045), (z - .44, .04), (z - .438, .005)], 'chrome', 20), spin(F, sink, z - .12, [(0, .035), (.008, .032), (.0085, .015)], 'chrome', 14, c - .012)]
    return slab, B
def faucet(F, u, z, v=.22, mat='nickel'):
    """Widespread faucet: arched spout and two lever handles."""
    O = [turn(F, u, v, [(z, .085), (z + .015, .085), (z + .03, .06), (z + .11, .048)], mat, 20), pipe(F, [(u, v, z + .08), (u, v + .005, z + .34), (u, v + .13, z + .5), (u, v + .32, z + .47), (u, v + .4, z + .36)], .036, mat, 8), rod(F, (u, v + .397, z + .375), (u, v + .413, z + .325), .041, mat, 16)]
    for s in (-1, 1): h = u + s * .34; O += [turn(F, h, v, [(z, .08), (z + .015, .08), (z + .03, .055), (z + .12, .045), (z + .15, .05), (z + .165, .035)], mat, 18), rod(F, (h, v, z + .145), (h + s * .24, v + .03, z + .175), .021, mat, 10, .015, .005)]
    return O
def plate_mirror(F, u0, u1, w0, w1):
    O = [bx(F, u0, u1, .004, .024, w0, w1, 'mirror', .003, back=False)]
    for u in (u0 + .4, u1 - .4):
        for a, b in ((w0 - .035, w0 + .025), (w1 - .025, w1 + .035)): O.append(bx(F, u - .035, u + .035, .002, .034, a, b, 'plastic_white', .004, back=False))
    return O
def vanity(room, name, F, L, D, fronts, sink, H=2.76):
    fin(cabinet(F, 0, L, D, H, fronts), 'vanity_' + room, 'vanity', name + ' vanity', room); s, B = top_with_sink(F, 0, L, D, H, sink)
    fin([s, bx(F, 0, L, .003, .07, H + .101, H + .43, 'quartz', .008, back=False)], 'counter_' + room, 'counter', name + ' vanity top, quartz', room, 'counter')
    fin(B, 'sink_' + room, 'vanity', name + ' sink, undermount', room); fin(faucet(F, sink, H + .1), 'faucet_' + room, 'vanity', name + ' faucet', room)

# ---------- rooms ----------
def bath3():
    R = 'bath3'; F = wall(42.4, 29.2, '-y')
    vanity(R, 'Bath 3', F, 4.25, 1.64, [(0, 1.05, 'drawers'), (1.05, 3.2, 'pair'), (3.2, 4.25, 'drawers')], 2.12)
    fin(plate_mirror(F, .08, 4.17, 3.24, 6.4), 'mirror_' + R, 'trim', 'Bath 3 mirror', R); toilet(43.52, 29.2, math.pi, 'Bath 3 toilet', R)
    x0, x1, y0, y1, H = 44.6, 47.3, 24.8, 29.2, 1.3; fin(alcove_tub(x0, x1 - .034, y0 + .034, y1 - .034, '+y', H), 'tub_' + R, 'tub', 'Bath 3 tub', R)
    A, B, C = wall(x1, y0, '-x'), wall(x1, y1, '-y'), wall(x0, y0, '+y'); top, bw, d, L = 7.3, H + 3.333, x1 - x0, y1 - y0        # back wall, plumbing wall, far end wall
    fin(tiled(A, .036, L - .036, H - .02, top, H) + tiled(B, 0, d, 0, top, H) + tiled(C, 0, d, 0, top, H) + band(A, .04, L - .04, bw, 2) + band(B, .04, d, bw, 2) + band(C, 0, d - .04, bw, 2), 'tubtile_' + R, 'tub', 'Bath 3 tub surround, 4 in. white tile with a beige band', R)
    fin(tub_fittings(B, 1.33, H), 'tubfit_' + R, 'tub', 'Bath 3 tub spout, valve and hand shower', R)
    fin(soap_dish(wall(x1 - .035, y0, '-x'), 2.1, H + .55) + ceramic_bar(wall(x0, y0 + .035, '+y'), .75, 2.15, H + 3.0), 'ceramic_' + R, 'tub', 'Ceramic soap dish and towel bar', R)

def bath4():
    R = 'bath4'; F = wall(19.4, 35.15, '-x')
    vanity(R, 'Bath 4', F, 3.4, 1.72, [(0, 1.0, 'drawers'), (1.0, 3.4, 'pair')], 2.2)
    fin(plate_mirror(F, .1, 3.3, 3.24, 6.4), 'mirror_' + R, 'trim', 'Bath 4 mirror', R); toilet(19.4, 39.75, math.pi / 2, 'Bath 4 toilet', R)
    H = 1.3; x0, x1, y0, y1 = 16.95, 19.4, 41.4, 46.3
    # the wall that carries the shower fittings is not in the plan data; the tub, the rod and the tiled end wall by the door are seen in the video
    fin([K.box('w', x0, x1, 40.98, y0, 0, 8, 'wall_paint', .01)], 'tubwall_' + R, 'framing', 'Wall at the head of the tub (position approximate)', R, 'walls:bath4', 'shell')
    fin(alcove_tub(x0, x1 - .034, y0 + .034, y1 - .034, '-y', H), 'tub_' + R, 'tub', 'Bath 4 tub', R)
    A, B, C = wall(x1, y0, '-x'), wall(x0, y0, '+y'), wall(x1, y1, '-y'); top, bw, L, d = 7.0, H + 3.333, y1 - y0, x1 - x0
    fin(tiled(A, .036, L - .036, H - .02, top, H) + tiled(B, 0, d, 0, top, H) + tiled(C, 0, d, 0, top, H) + band(A, .04, L - .04, bw) + band(B, 0, d - .04, bw) + band(C, .04, d, bw), 'tubtile_' + R, 'tub', 'Bath 4 tub surround, 4 in. white tile with a beige band', R)
    fin(tub_fittings(B, 1.2, H), 'tubfit_' + R, 'tub', 'Bath 4 tub spout, valve and shower (position approximate)', R)
    fin(soap_dish(wall(x1 - .035, y0, '-x'), 2.4, H + .55) + ceramic_bar(wall(x1, y1 - .035, '-y'), .6, 2.0, H + 3.0), 'ceramic_' + R, 'tub', 'Ceramic soap dish and towel bar', R)
    G = wall(17.12, y0, '+y'); fin([rod(G, (0, .03, 6.75), (0, L - .03, 6.75), .042, 'chrome', 14)] + [rod(G, (0, v, 6.75), (0, v + s * .05, 6.75), .09, 'chrome', 20, .06) for v, s in ((.035, 1), (L - .035, -1))], 'rod_' + R, 'tub', 'Shower curtain rod', R)
    fin(ceramic_bar(wall(14.1, 44.6, '+x'), -.75, .75, 4.3), 'towel_' + R, 'trim', 'Ceramic towel bar', R)

def garden_tub():
    R = 'tubbathA'; Z = 1.75; A = 'porcelain_almond'; N = 96; TAU = 2 * math.pi
    P = [(54.6, 24.5), (59, 24.5), (59, 30.18), (57.15, 30.18), (54.6, 27.7)]; M = [.3, .62, .3, .28, .3]; c = Vector((57.0, 26.75)); E = []
    for i, p in enumerate(P): a, b = Vector(p), Vector(P[(i + 1) % 5]); d = (b - a).normalized(); n = Vector((d.y, -d.x)); E.append((n.x, n.y, (a - c).dot(n), M[i]))
    T = [TAU * i / N for i in range(N)]
    for p in P:                                                   # put a sample exactly on every corner
        a = math.atan2(p[1] - c.y, p[0] - c.x) % TAU; T[min(range(N), key=lambda i: min(abs(T[i] - a), TAU - abs(T[i] - a)))] = a
    def ray(t, f):
        for nx, ny, d, m in E:
            k = nx * math.cos(t) + ny * math.sin(t)
            if k > 1e-6: yield f(k, d, m)
    pt = lambda t, r, z: (c.x + r * math.cos(t), c.y + r * math.sin(t), z)
    outer = lambda z, i: [pt(t, min(ray(t, lambda k, d, m: (d - i) / k)), z) for t in T]
    std = [(0, Z + .001), (.02, Z - .008), (.045, Z - .035), (.1, Z - .3), (.14, Z - .5), (.17, Z - .7), (.26, Z - 1.05), (.38, .52), (.52, .44), (.72, .4)]
    sd = Vector((math.cos(math.radians(60)), math.sin(math.radians(60)))); sc = c - sd * 1.3                # moulded seat: a level shelf at the vanity end behind a curved front
    def z_at(x, y, z):
        q = max(0, min(1, ((Vector((x, y)) - sc).length - 1.98) / .36)) if (Vector((x, y)) - c).dot(sd) > 0 else 0; return max(z, z + (Z - .58 - z) * q * q * (3 - 2 * q))
    def inner(g, z, f=1): return [(x, y, z_at(x, y, z)) for t in T for x, y, _ in [pt(t, f * sum(ray(t, lambda q, d, m: (q / max(.05, d - m - g)) ** 7)) ** (-1 / 7), 0)]]
    O = [loft([outer(Z - .14, 0), outer(Z - .025, 0), outer(Z - .006, .01), outer(Z, .03)] + [inner(g, z) for g, z in std] + [inner(.72, .4, 1 - .04 * k) for k in range(1, 20)] + [inner(.72, .4, .1)], A, deg=85)]
    O += [bx(wall(59, 24.5, '-x'), 0, 5.68, .002, .05, Z - .01, Z + .3, A, .014, back=False), bx(Fr((54.6, 24.5, 0), (1, 0, 0), U=(0, 1, 0)), 0, 3.2, .002, .05, Z - .01, Z + .3, A, .014, back=False), bx(Fr((54.6, 24.5, 0), (0, 1, 0), U=(1, 0, 0)), 0, 1.12, .002, .05, Z - .01, Z + .3, A, .014, back=False),
          bx(Fr((55.7, 24.2, 0), (0, 1, 0), U=(1, 0, 0)), 0, 3.29, .002, .35, Z - .1, Z + .3, A, .02, back=False)]        # the wall steps back 0.3 ft here
    O += [turn(ID, 56.35, 27.0, [(.4, .085), (.412, .08), (.413, .05), (.405, .045)], 'chrome', 20)]
    fin(O, 'gardentub', 'tub', 'Corner garden tub, almond, with a moulded seat', R)
    ins = [(58.98, 30.15), (57.16, 30.15), (54.63, 27.69)]      # the right end stands against a wall
    fin([K.mesh('apron', [(*p, z) for z in (0, Z - .1) for p in ins], [(i, i + 1, 4 + i, 3 + i) for i in range(2)], 'wall_paint')], 'tubapron', 'tub', 'Garden tub front', R)
    X = 58.68; F = Fr((X, 26.35, 0), (-1, 0, 0))                      # deck faucet by the glass block, then the hand shower toward the vanity
    O = [turn(F, 0, 0, [(Z, .1), (Z + .02, .1), (Z + .05, .07), (Z + .2, .06)], 'chrome', 20), pipe(F, [(0, 0, Z + .15), (0, .04, Z + .32), (0, .22, Z + .36), (0, .45, Z + .27)], .05, 'chrome', 8), rod(F, (0, .43, Z + .285), (0, .47, Z + .22), .055, 'chrome', 14)]
    for s in (-.42, .42): O += [turn(F, s, 0, [(Z, .09), (Z + .02, .09), (Z + .05, .06), (Z + .13, .055), (Z + .15, .075), (Z + .2, .078), (Z + .22, .05)], 'chrome', 18), rod(F, (s, 0, Z + .17), (s * 1.5, .06, Z + .19), .02, 'chrome', 8)]
    G = Fr((X, 27.75, 0), (-1, 0, 0)); O += [turn(G, 0, 0, [(Z, .075), (Z + .02, .075), (Z + .04, .05), (Z + .2, .042), (Z + .26, .06)], 'chrome', 18), rod(G, (0, -.03, Z + .2), (0, .16, Z + .62), .034, 'chrome', 12, .042)]
    O.append(spin(Fr(G(0, .2, Z + .67), (-.85, 0, -.5), (-.5, 0, .85)), 0, 0, [(-.06, .04), (-.03, .1), (.01, .125), (.025, .115), (.026, .01)], 'chrome', 22))
    O.append(pipe(G, [(0, -.03, Z + .21), (.02, .06, Z + .05), (.12, .2, Z + .03), (.24, .3, Z + .022), (.3, .16, Z + .025), (.16, .02, Z + .022)], .02, 'steel_brushed', 6))
    fin(O, 'tubfiller', 'tub', 'Tub filler and hand shower', R); fin(ceramic_bar(wall(57.1, 24.2, '+y'), -.85, .85, 4.55), 'towel_' + R, 'trim', 'Ceramic towel bar', R)

def tub_vanity():
    R = 'tubbathB'; F = wall(59, 30.26, '-x'); D, S, L, H, ZL = 1.7, 1.75, 4.2, 2.76, 2.36; N = 'Primary tub bath '
    O = cabinet(F, S, L, D, H, [(S, L, 'pair')])                      # sink cabinet, then the lowered knee space by the tub
    O += [bx(F, .06, S, D - .16, D - .02, ZL - .42, ZL, CAB, .006), raised_door(F, .08, S - .03, ZL - .4, ZL - .02, D - .02, rail=.09), knob(F, S / 2, ZL - .21, D + .035), bx(F, 0, .06, .002, D - .05, 0, ZL, CAB, .006, back=False)]
    fin(O, 'vanity_' + R, 'vanity', N + 'vanity with a lowered knee space', R); s, B = top_with_sink(F, S, L, D, H, (S + L) / 2, over=.03); q = 'quartz'
    fin([s, bx(F, 0, S - .032, .003, D + .09, ZL, ZL + .1, q, .012), bx(F, S - .03, S - .001, .003, D + .06, ZL + .02, H + .002, q, .006), bx(F, S - .03, L, .003, .07, H + .101, H + .43, q, .008, back=False), bx(F, 0, S - .034, .003, .07, ZL + .101, ZL + .43, q, .008, back=False)], 'counter_' + R, 'counter', N + 'vanity top, quartz', R, 'counter')
    fin(B, 'sink_' + R, 'vanity', N + 'sink, undermount', R); fin(faucet(F, (S + L) / 2, H + .1), 'faucet_' + R, 'vanity', N + 'faucet', R)
    pts = [(.06, ZL + .46), (S - .04, ZL + .46), (S - .04, H + .46), (L - .08, H + .46), (L - .08, 6.4), (.06, 6.4)]     # one plate, cut to follow the two counter heights
    fin([loft([[(u, v, w) for u, w in pts[::-1]] for v in (.004, .024)], 'mirror', F, deg=30)], 'mirror_' + R, 'trim', N + 'mirror', R)

def shower_bath():
    R = 'showerA'; N = 'Primary shower'; F = wall(55.65, 50.9, '-y'); vanity(R, N + ' bath', F, 2.14, 1.5, [(0, 2.14, 'pair')], 1.07)
    fin(plate_mirror(F, .05, 2.09, 3.24, 6.4), 'mirror_' + R, 'trim', N + ' bath mirror', R)
    # its toilet room: toilet.jpg shows the wall behind the toilet, about 2.8 ft from corner to corner, niche and towel bar on it
    Q = 'wcshower'; toilet(52.3, 50.9, math.pi, 'Primary toilet, shower bath side', Q)
    W = wall(52.3, 50.9, '-y'); fin(ceramic_bar(W, -.55, .72, 4.25), 'towel_' + Q, 'trim', 'Ceramic towel bar over the toilet', Q); fan_and_bulb(51.6, 48.4, Q)
    # paper niche: white frame, mullioned upper bay with two rolls, taller bay below (its depth into the wall is not cut)
    u0, u1, w0, w1 = .84, 1.62, 1.55, 2.95; r = lambda i: rr(w0 + i, w1 - i, u0 + i, u1 - i, 0, 0); tw = 'trim_white'
    O = [loft([up(r(0), 0), up(r(0), .045), up(r(.01), .055), up(r(.075), .055), up(r(.085), .045), up(r(.085), .004)], tw, W, deg=40), bx(W, u0 + .08, u1 - .08, .004, .05, 2.42, 2.47, tw, .005, back=False), bx(W, 1.21, 1.25, .004, .05, 2.47, w1 - .08, tw, .005, back=False)]
    q = [(0, .05), (0, .12), (.01, .13), (.27, .13), (.28, .12), (.28, .05)]; O.append(turn(W, 1.405, .14, [(2.475 + z, s) for z, s in q], 'plastic_white', 22))
    O.append(loft([[(.93 + z, .14 + s * math.cos(TAU * i / 22), 2.68 + s * math.sin(TAU * i / 22)) for i in range(22)] for z, s in q], 'plastic_white', W, cap0=True, deg=40)); fin(O, 'niche_' + Q, 'trim', 'Recessed paper niche', Q)
    # shower: fittings on the wall at Y 46.6, windows on the other two walls, half wall with glass toward the vanity, angled glass door
    top, z0, hx0, hx1, hy = 7.2, .12, 55.68, 56.0, 48.5; S, B, C = wall(59, 46.6, '-x'), wall(59, 50.9, '-y'), Fr((57.02, 46.6, 0), (0, 1, 0), U=(1, 0, 0))
    obs = {q['d']: q for q in K.CUTS if q['k'] == 'obs'}; wy, wx = obs['Y'], obs['X']            # tile stops at the window openings
    hw = set_uv(K.box('hw', hx0, hx1, hy, 50.898, 0, 3.4, T4, .012), tile_uv(z0))
    fin([hw] + tiled(S, .036, 4.264, z0, top, z0, holes=[(wy['a'] - 46.6, wy['b'] - 46.6, wy['h0'], wy['h1'])]) + tiled(B, 0, 59 - hx1, z0, top, z0, holes=[(59 - wx['b'], 59 - wx['a'], wx['h0'], wx['h1'])]) + tiled(C, .06, 1.98, z0, top, z0), 'showertile', 'shower', N + ' wall tile and half wall (layout approximate)', R)
    pan = K.prism('pan', [(hx1 - .02, 50.86), (58.96, 50.86), (58.96, 46.64), (57.1, 46.64), (hx1 - .02, hy)], 0, z0, 'floor_tile_bath'); p, q = Vector((hx0 + .16, hy + .02, 0)), Vector((57.04, 46.7, 0)); L = (q - p).length; d = (q - p) / L
    G = Fr(p, (d.y, -d.x, 0), U=d); fin([pan, bx(G, 0, L, -.17, .17, 0, .4, T4, .012), turn(ID, 57.6, 48.7, [(z0, .13), (z0 + .008, .125), (z0 + .009, .02)], 'steel_brushed', 20)], 'showerpan', 'shower', N + ' floor and curb', R)
    m = 'chrome'
    def leaf(H, a, b, lo, hi, w=.07, e=.03): return [bx(H, a, b, -e, e, lo, lo + w, m, .006), bx(H, a, b, -e, e, hi - w, hi, m, .006), bx(H, a, a + w, -e, e, lo + w, hi - w, m, .006), bx(H, b - w, b, -e, e, lo + w, hi - w, m, .006)]
    O = [bx(G, 0, .07, -.045, .045, .4, 6.7, m), bx(G, L - .07, L, -.045, .045, .4, 6.7, m), bx(G, .07, L - .07, -.045, .045, 6.62, 6.7, m), bx(G, .07, L - .07, -.045, .045, .4, .44, m)] + leaf(G, .085, L - .085, .455, 6.605); hu = L - .12; s = G.V.x < 0 and 1 or -1
    O += [rod(G, (hu, s * .03, w), (hu, s * .15, w), .02, m, 10) for w in (3.35, 4.05)] + [rod(G, (hu, s * .15, 3.25), (hu, s * .15, 4.15), .024, m, 12, ease=.008)]
    I = Fr((hx0 + .16, hy, 0), (-1, 0, 0), U=(0, 1, 0)); e = 50.895 - hy; O += leaf(I, 0, e, 3.402, 6.7, .07, .04); fin(O, 'showerframe', 'shower', N + ' enclosure frame, chrome', R)
    fin([bx(G, .15, L - .15, -.01, .01, .52, 6.54, 'glass_obscure', .002), bx(I, .06, e - .06, -.01, .01, 3.46, 6.64, 'glass_obscure', .002)], 'showerglass', 'shower', N + ' enclosure, obscure glass (layout approximate)', R)
    X = Fr((57.02, 46.6, 0), (0, 1, 0), U=(-1, 0, 0)); u = -.95; v = .035
    fin(hand_shower(X, u, 6.95, v, 3.4, end=(u + .12, v + .1, 3.72)) + [spin(X, u + .12, 3.72, [(0, .11), (.02, .11), (.05, .07), (.1, .05)], 'chrome', v0=v)] + valve(X, u - .1, 3.15), 'showerfit', 'shower', 'Hand shower, hose and valve', R)
    fin(soap_dish(Fr((57.02, 46.635, 0), (0, 1, 0), U=(-1, 0, 0)), u - .4, 4.75), 'showersoap', 'shower', 'Ceramic soap dish', R)
def fan_and_bulb(x, y, room):
    """Exhaust fan grille and a bare bulb in a porcelain holder, on a flat 8 ft ceiling."""
    C = Fr((x, y, 8), (0, 0, -1), W=(0, 1, 0), U=(1, 0, 0)); O = [bx(C, -.42, .42, .002, .05, -.4, .4, 'plastic_white', .015, back=False)] + [bx(C, -.34, .34, .05, .056, -.3 + i * .1, -.245 + i * .1, 'plastic_gray', 0, back=False) for i in range(7)]
    fin(O, 'exhaust_' + room, 'lights', 'Bath exhaust fan (position approximate)', room, grp='ceil')
    D = Fr((x - .1, y + 1.1, 8), (0, 0, -1), W=(0, 1, 0), U=(1, 0, 0)); fin([spin(D, 0, 0, [(0, .19), (.03, .19), (.07, .12), (.13, .1), (.135, .06)], 'porcelain', 26), spin(D, 0, 0, [(.13, .05), (.18, .06), (.26, .115), (.33, .12), (.39, .08), (.41, .02)], 'bulb_glow', 20)], 'bulb_' + room, 'lights', 'Bare bulb in a ceiling holder (position approximate)', room, grp='ceil')
def tub_toilet_room():
    R = 'wctub'; toilet(47.7, 26.05, -math.pi / 2, 'Primary toilet, tub bath side (layout approximate)', R); fan_and_bulb(50.4, 25.6, R)
    fin(wire_shelf(Fr((47.7, 24.65, 0), (1, 0, 0), U=(0, 1, 0)), 1.0, .85, 4.7, 1) + wire_shelf(Fr((47.7, 24.65, 0), (1, 0, 0), U=(0, 1, 0)), 1.0, .85, 5.7, 1), 'wire_wctub', 'trim', 'Corner wire shelves (position approximate)', R)
    fin(ceramic_bar(wall(49.7, 27.5, '-y'), -.8, .8, 4.3), 'towel_' + R, 'trim', 'Ceramic towel bar (position approximate)', R)
TAU = 2 * math.pi

# ---------- wire shelving ----------
PW = 'plastic_white'
def wire_shelf(F, L, D, w, braces=3, r=.0085, step=.085):
    """Ventilated shelf with a hanging lip and diagonal braces, in a wall frame."""
    S = []; n = max(2, round(L / step))
    for i in range(n + 1): u = .01 + (L - .02) * i / n; S += [(F(u, .02, w), F(u, D, w)), (F(u, D, w), F(u, D + .004, w - .16))]
    P = [(F(0, v, w - z), F(L, v, w - z)) for v, z in ((.03, .014), (D * .36, .014), (D * .7, .014), (D, .012), (D + .004, .16))]
    for i in range(braces): u = L * (i + .5) / braces; P += [(F(u, D - .03, w - .03), F(u, .02, w - .95)), (F(u, .02, w - .95), F(u, .02, w - 1.06))]
    return [wires(S, r, PW), wires(P, r * 1.7, PW)]
def closets():
    R = 'wic'; LB = 'Wire closet shelving'; north = lambda x, y: Fr((x, y, 0), (0, 1, 0), U=(1, 0, 0))
    fin(wire_shelf(Fr((59, 36.4, 0), (-1, 0, 0), U=(0, 1, 0)), 7.5, 1.05, 5.65, 4) + wire_shelf(Fr((52.8, 35.9, 0), (1, 0, 0), U=(0, 1, 0)), 7.7, 1.05, 5.65, 4), 'wire_wic', 'trim', LB, R)
    x0, x1, y0, y1 = 57.75, 58.97, 34.95, 36.1; S, P = [], []; n = 14                    # shelf tower beside the door to the tub bath
    for h in (1.2, 2.3, 3.4, 4.5, 5.6): S += [((x0 + (x1 - x0) * i / n, y0, h), (x0 + (x1 - x0) * i / n, y1, h)) for i in range(n + 1)]; P += [((x0, y, h - z), (x1, y, h - z)) for y, z in ((y0 + .02, .014), ((y0 + y1) / 2, .014), (y1, .014), (y1, .1))]
    fin([wires(S, .0085, PW), wires(P, .0145, PW), rod(ID, (x0 + .02, y1, 0), (x0 + .02, y1, 5.65), .025, PW, 8)], 'wire_tower', 'trim', 'Wire shelf tower', R)
    w0, w1, u1 = 6.05, 7.55, 1.3; r = lambda i: rr(w0 + i, w1 - i, i, u1 - i, 0, 0)
    fin([loft([up(r(0), .002), up(r(0), .05), up(r(.01), .06), up(r(.09), .06), up(r(.1), .03)], 'equip_tan', north(52.95, 34.9), deg=30)], 'accesspanel', 'duct', 'Access panel high on the closet wall (what is behind it is unknown)', R)
    fin(wire_shelf(north(.15, 17.7), 12.7, 1.05, 5.65, 5), 'wire_closet3', 'trim', LB, 'closet3'); fin(wire_shelf(north(.15, 32.6), 11.0, 1.05, 5.65, 5), 'wire_closets', 'trim', LB, 'closets')

def build(K):
    _toilet.clear()
    for f in (bath3, bath4, garden_tub, tub_vanity, shower_bath, tub_toilet_room, closets): f()
