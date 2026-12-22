"""See-through fireplace, corner built-in, Bedroom 3 shelf, grilles and registers, switches, outlets, thermostat, alarm devices."""
import math, random
from mathutils import Vector, noise
import kit as K
from parts import roof as RF
from parts.baths import Fr, wall, loft, bx, rod, spin, rr, up, set_uv, fin, ID

FX, BX = 36.9, 38.1                      # wall faces: family room side, bedroom side
Y0, Y1, H0, H1 = 37.6, 41.2, .6, 2.95    # firebox opening
W_ = 'trim_white'
def CEIL(x, y, z, room=None):
    """Frame looking down from a ceiling: u = x, w = y. In a room with a sloping ceiling it finds the height and the tilt itself."""
    if room not in RF.SLOPED: return Fr((x, y, z), (0, 0, -1), W=(0, 1, 0), U=(1, 0, 0))
    h = lambda a, b: RF.ceil_h(a, b, 99, room); u, w = Vector((.2, 0, h(x + .1, y) - h(x - .1, y))).normalized(), Vector((0, .2, h(x, y + .1) - h(x, y - .1))).normalized()
    return Fr((x, y, h(x, y)), w.cross(u), W=w, U=u)

# ---------- fireplace ----------
def tuv(c, n):
    """12 in. class tile: the grid is anchored to the opening."""
    k = 1.2 / ((H1 - H0) / 2)
    return (c.y - Y0, (c.z - H0) * k) if abs(n.x) > .6 else (c.x, (c.z - H0) * k) if abs(n.y) > .6 else (c.x - 38.8, c.y - Y0)
def surround(F, half, top, depth, name, label, room):
    """Tile face with the opening cut through it, eased outer and inner arrises. F: u centred on the opening, v out of the wall."""
    hw = (Y1 - Y0) / 2; o = lambda i: rr(.0, top, -half + i, half - i, 0, 0); h = lambda i: rr(H0 - i, H1 + i, -hw - i, hw + i, 0, 0); e = .02
    return fin([loft([up(o(0), 0), up(o(0), depth - e), up(o(e), depth), up(h(e), depth), up(h(0), depth - e), up(h(0), depth - .3)], 'tile_fireplace', F, cap1=False, deg=30, uv=tuv)], name, 'firebox', label, room)
CROWN = [(0, 0), (.07, 0), (.07, .07), (.1, .085)] + [(.1 + .17 * (1 - math.cos(a)), .085 + .17 * math.sin(a)) for a in (math.pi / 8, math.pi / 4, 3 * math.pi / 8, math.pi / 2)] + [(.3, .255), (.3, .32), (.34, .33), (.34, .4), (0, .4)]
def mantel(path, z, shelf, room, name, label):
    c = K.sweep('crown', [(x, y, z) for x, y in path], CROWN, W_); s = K.box('shelf', *shelf, W_, .018, 3); return fin([c, s], name, 'trim', label, room)
def glass_doors(F, side, room):
    """Black frame, brass strips, two smoked panes, louvred vent band with pulls. F: u centred, v = 0 at the tile face."""
    hw = (Y1 - Y0) / 2; B, S, O, G = 'black_metal', 'brass', [], []; a, b = -.06, .035
    O += [bx(F, -hw, -hw + .1, a, b, H0, H1, B, .008), bx(F, hw - .1, hw, a, b, H0, H1, B, .008), bx(F, -hw + .1, hw - .1, a, b, H1 - .1, H1, B, .008), bx(F, -hw + .1, hw - .1, a, b - .03, H0, H0 + .26, B, .006)]
    for z in (H0 + .05, H0 + .11, H0 + .17): O.append(loft([[(u, v, w) for v, w in ((.0, z), (.03, z - .02), (.036, z - .012), (.006, z + .012))] for u in (-hw + .12, hw - .12)], B, F, cap0=True))
    O += [bx(F, -hw + .1, hw - .1, a, b + .012, H1 - .15, H1 - .1, S, .008), bx(F, -hw + .1, hw - .1, a, b + .012, H0 + .26, H0 + .31, S, .008)]
    lo, hi = H0 + .31, H1 - .15
    for u0, u1 in ((-hw + .1, -.012), (.012, hw - .1)):
        for q in ((u0, u0 + .035, lo, hi), (u1 - .035, u1, lo, hi), (u0 + .035, u1 - .035, lo, lo + .035), (u0 + .035, u1 - .035, hi - .035, hi)): O.append(bx(F, q[0], q[1], -.03, .02, q[2], q[3], B, .004))
        G.append(bx(F, u0 + .03, u1 - .03, -.012, -.004, lo + .03, hi - .03, 'glass_fireplace', .001))
    for u in (-.1, .1): O += [spin(F, u, (lo + hi) / 2, [(.018, .02), (.05, .016), (.065, .035), (.085, .038), (.095, .02)], S, 14)]
    fin(O, 'firedoor_' + room, 'firebox', 'Fireplace glass doors, ' + side, room); fin(G, 'fireglass_' + room, 'firebox', 'Fireplace glass, ' + side, room)
def log(p, q, r, seed, n=14, m=9):
    """Irregular split log with rough bark and flat sawn ends."""
    A, B = Vector(p), Vector(q); d = (B - A).normalized(); s = d.orthogonal().normalized(); t = d.cross(s); R = []
    for i in range(m + 1):
        f = i / m; c = A.lerp(B, f) + s * .02 * math.sin(f * 5 + seed) + t * .015 * math.cos(f * 4 + seed); ring = []
        for j in range(n):
            a = 2 * math.pi * j / n; k = r * (1 + .22 * noise.noise(Vector((math.cos(a) * 1.3 + seed, math.sin(a) * 1.3, f * 3))) + .07 * noise.noise(Vector((a * 3, f * 9, seed)))); ring.append(tuple(c + s * k * math.cos(a) + t * k * math.sin(a)))
        R.append(ring)
    return loft(R, 'bark_oak', cap0=True, deg=60)
def fireplace():
    ym = (Y0 + Y1) / 2; fam, bed = Fr((FX, ym, 0), (-1, 0, 0), U=(0, 1, 0)), Fr((BX, ym, 0), (1, 0, 0), U=(0, 1, 0)); D1, D2 = 1.0, .7; T1, T2 = 3.95, 3.8
    surround(fam, 2.66, T1 + .02, D1, 'surround_family', 'Tile surround, family room side', 'family'); surround(bed, 2.5, T2 + .02, D2, 'surround_primary', 'Tile surround, bedroom side', 'primary')
    # painted cheeks of the box, just proud of the tile returns
    fin([K.box('ck', FX - D1 + .035, FX, y, y + .05, 0, T1 + .02, W_, .008) for y in (ym - 2.71, ym + 2.66)], 'cheeks', 'trim', 'Side of the fireplace box', 'family')
    a, b = ym - 2.71, ym + 2.71; mantel([(FX, b), (FX - D1, b), (FX - D1, a), (FX, a)], T1, (FX - D1 - .45, FX, a - .43, b + .43, T1 + .4, T1 + .8), 'family', 'mantel_family', 'Mantel, family room side')
    a, b = ym - 2.5, ym + 2.5; mantel([(BX, a), (BX + D2, a), (BX + D2, b), (BX, b)], T2, (BX, BX + D2 + .45, a - .43, b + .43, T2 + .4, T2 + .72), 'primary', 'mantel_primary', 'Mantel, bedroom side')
    # chase above each mantel; the family room side follows the sloping ceiling and is tucked into it
    ya, yb, x0 = ym - 2.7, ym + 2.7, FX - .7; h = lambda x, y: RF.ceil_h(x, y, 12.5) + .03; zb = T1 + .79; ys = [ya] + ([34.3] if ya < 34.3 < yb else []) + [yb]
    V, Q = [], []
    for y in ys: V += [(FX, y, zb), (x0, y, zb), (x0, y, h(x0, y)), (FX, y, h(FX, y))]
    for i in range(len(ys) - 1): k = i * 4; Q.append((k + 1, k + 2, k + 6, k + 5))
    n = len(V) - 4; Q += [(0, 3, 2, 1), (n, n + 1, n + 2, n + 3)]; fin([K.mesh('chase', V, Q, 'wall_paint')], 'chase_family', 'framing', 'Chimney chase above the mantel, family room side', 'family', 'walls:family', 'shell')
    x1 = BX + .4; ya, yb = ym - 2.45, ym + 2.45; zb = T2 + .71; zt = 8.53
    fin([K.mesh('chase', [(BX, ya, zb), (x1, ya, zb), (x1, yb, zb), (BX, yb, zb), (BX, ya, zt), (x1, ya, zt), (x1, yb, zt), (BX, yb, zt)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], 'wall_paint')], 'chase_primary', 'framing', 'Chimney chase above the mantel, bedroom side', 'primary', 'walls:primary', 'shell')
    fin([set_uv(K.box('hearth', BX + D2 - .02, 40.1, ym - 2.7, ym + 2.7, -.02, .075, 'tile_fireplace', .015), tuv)], 'hearth', 'firebox', 'Tile hearth set in the carpet, bedroom side', 'primary')
    # tunnel: four dark inward faces from tile face to tile face
    xa, xb = FX - D1 + .2, BX + D2 - .2; e = .02; P = [(Y0 - e, H0 - e), (Y1 + e, H0 - e), (Y1 + e, H1 + e), (Y0 - e, H1 + e)]
    V = [(x, y, z) for x in (xa, xb) for y, z in P]; t = K.mesh('tunnel', V, [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], 'firebox_dark')
    c = Vector(((xa + xb) / 2, ym, (H0 + H1) / 2))
    if t.data.polygons[0].normal.dot(c - t.data.polygons[0].center) < 0: t.data.flip_normals()
    br = [K.box('br', xa + .5, xb - .5, y, y + .12, H0 - .01, H1 - .35, 'firebox_dark', .01) for y in (Y0 - .01, Y1 - .11)]
    fin([t] + br, 'firebox', 'firebox', 'Firebox: see-through factory-built unit', 'family')
    # grate and logs
    I = 'black_metal'; gx0, gx1 = 36.85, 37.95; O = [K.box('g', x - .025, x + .025, 38.25, 40.55, .82, .87, I, .006) for x in (37.08, 37.72)] + [K.box('g', x - .025, x + .025, y - .025, y + .025, H0 - .02, .82, I, .004) for x in (37.08, 37.72) for y in (38.42, 40.38)]
    for i in range(7): y = 38.36 + i * .347; O.append(K.tube('g', [(gx0, y, 1.2), (gx0 + .03, y, .95), (gx0 + .12, y, .89), (gx1 - .12, y, .89), (gx1 - .03, y, .95), (gx1, y, 1.2)], .023, I, res=6))
    fin(O, 'grate', 'firebox', 'Log grate', 'family')
    fin([log((37.12, 38.3, 1.09), (37.16, 40.5, 1.08), .155, 1.3), log((37.6, 38.42, 1.1), (37.55, 40.4, 1.09), .165, 4.1), log((37.36, 38.6, 1.36), (37.42, 40.3, 1.33), .135, 7.7), log((37.05, 39.0, 1.42), (37.72, 39.65, 1.5), .085, 9.2, 10, 6)], 'logs', 'firebox', 'Logs', 'family')
    # hall
    glass_doors(Fr((FX - D1, ym, 0), (-1, 0, 0), U=(0, 1, 0)), 'family room side', 'family'); glass_doors(Fr((BX + D2, ym, 0), (1, 0, 0), U=(0, 1, 0)), 'bedroom side', 'primary')

def builtin():
    """Corner unit between the sliders and the fireplace: two shelves with a long angled front edge and one short leg."""
    yb, y0 = 46.28, 42.12; P = [(34.42, yb), (FX - .01, yb), (FX - .01, y0), (35.98, y0), (35.9, y0 + .12), (34.42, yb - .16)]; O = []
    for z0, z1 in ((2.72, 2.84), (1.12, 1.22)): o = K.prism('sh', P, z0, z1, W_, .014); o.data.set_sharp_from_angle(angle=.6); O.append(o)
    O += [K.box('up', 34.44, 34.52, yb - .15, yb - .005, 0, 2.73, W_, .008), K.box('up', 36.02, FX - .02, y0 + .01, y0 + .08, 0, 2.73, W_, .008)]
    m = Vector((35.3, 44.05)); O.append(K.box('leg', m.x, m.x + .14, m.y, m.y + .09, 0, 1.13, W_, .008, rot=-.35)); O.append(K.box('cl', 34.55, FX - .02, yb - .06, yb - .005, 2.6, 2.73, W_, .006))
    fin(O, 'builtin', 'trim', 'Built-in shelves beside the fireplace', 'family')
    F = Fr((0, 0, 0), (1, 0, 0), U=(0, 1, 0)); O = [bx(F, 22.3, 25.3, .003, .82, 6.5, 6.57, W_, .012)]                     # Bedroom 3 shelf, level with the window head
    for y in (22.62, 24.98):
        pr = [(.003, 6.5), (.003, 5.72), (.07, 5.72), (.09, 5.9)] + [(.09 + .56 * (1 - math.cos(a)), 5.9 + .5 * math.sin(a)) for a in (.4, .8, 1.2, 1.5)] + [(.7, 6.42), (.7, 6.5)]
        O.append(loft([[(u, v, w) for v, w in pr] for u in (y - .035, y + .035)], W_, F, cap0=True)); O[-1] = recalc(O[-1])
    fin(O, 'shelf_bed3', 'trim', 'Wall shelf, Bedroom 3', 'bed3')
def recalc(o):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o

# ---------- grilles ----------
def grille(F, w, h, n, bars=0, tilt=1, frame=.085, two_way=False):
    """Stamped steel grille centred on the frame origin: rolled border, dark throat, tilted louvres along u, stiffening bars."""
    r = lambda i: rr(-h / 2 + i, h / 2 - i, -w / 2 + i, w / 2 - i, 0, 0); O = [loft([up(r(0), -.03), up(r(.004), .012), up(r(.02), .032), up(r(frame - .01), .032), up(r(frame), .022), up(r(frame), .003)], W_, F, cap1=False, deg=30)]
    q = frame; O.append(loft([up(r(q), .002), up(r(q + .001), .004)], 'plastic_black', F)); p = (h - 2 * q) / n
    for i in range(n):
        c = -h / 2 + q + p * (i + .5); s = tilt * (-1 if two_way and i >= n / 2 else 1); d = p * .42
        O.append(recalc(loft([[(u, v, z) for v, z in ((.006, c - s * d), (.012, c - s * d - .004), (.03, c + s * d * .8), (.024, c + s * d * .8 + .004))] for u in (-w / 2 + q, w / 2 - q)], W_, F, cap0=True)))
    for i in range(bars): u = -w / 2 + q + (w - 2 * q) * (i + 1) / (bars + 1); O.append(bx(F, u - .018, u + .018, .004, .034, -h / 2 + q, h / 2 - q, W_, .004, back=False))
    for u in (-w / 2 + .04, w / 2 - .04): O.append(spin(F, u, 0, [(.03, .014), (.036, .009)], 'steel_brushed', 8))
    return O
def air():
    R = Fr((14.75, 31.0, 8), (0, 0, -1), W=(1, 0, 0), U=(0, 1, 0))
    fin(grille(R, 2.7, 1.75, 24, 4, frame=.1), 'return_hall', 'duct', 'Return air grille, south wing hall ceiling', 'hall', grp='ceil')
    A = ' (position approximate)'
    walls = [('family', (20.1, 36.6, 8.6), (1, 0, 0), 'Supply grille high on the family room wall'), ('kitchen', (20.1, 20.2, 9.3), (1, 0, 0), 'Supply grille above the kitchen cabinets' + A), ('living', (48.0, 12.4, 9.4), (0, -1, 0), 'Supply grille, living room' + A), ('dining', (27.6, 12.4, 9.4), (0, -1, 0), 'Supply grille, dining room' + A)]
    for room, p, d, lab in walls: fin(grille(Fr(p, d), 1.25, .75, 9, 1), 'supply_' + room, 'duct', lab, room)
    fin(grille(Fr((56.2, 34.9, 7.45), (0, 1, 0)), .62, .36, 5), 'vent_wic', 'duct', 'Small wall grille over the closet door', 'wic')
    for room, x, y, z, w, h in (('primary', 48.9, 42.6, 9.5, 1.15, .75), ('bed2', 51.5, 15.6, 8, 1, .6), ('bed3', 2.6, 23.6, 8, 1, .6), ('bed4', 2.6, 44, 8, 1, .6), ('bath3', 43, 26.2, 8, .85, .45), ('tubbathA', 55.6, 28.9, 8, .85, .45), ('showerA', 54.7, 48.3, 8, .85, .45), ('wic', 55.9, 36.6, 8, .95, .5), ('laundry', 15.2, 26.8, 8, .85, .45), ('bath4', 15.6, 40, 8, .85, .45)):
        fin(grille(CEIL(x, y, z, room), w, h, 7, two_way=True), 'register_' + room, 'duct', 'Ceiling supply register' + ('' if room in ('primary', 'wic') else A), room, grp='ceil')

# ---------- switches, outlets, controls ----------
def plate(F, w, gangs, z=0, mat='plastic_white'):
    """Wall plate centred on (0, z). gangs: list of 's' rocker switch, 't' toggle, 'o' duplex outlet."""
    r = lambda i: rr(z - .19 + i, z + .19 - i, -w / 2 + i, w / 2 - i, .012, 2); O = [loft([up(r(0), .001), up(r(0), .01), up(r(.012), .022)], mat, F, deg=50)]; n = len(gangs)
    for k, g in enumerate(gangs):
        u = (k - (n - 1) / 2) * .152
        if g == 's': O.append(loft([[(u + a, v + b, z + c) for a, b, c in ((-.053, 0, -.108), (-.053, .012, .108), (.053, .012, .108), (.053, 0, -.108))] for v in (.021, .03)], mat, F))
        elif g == 't': O += [bx(F, u - .022, u + .022, .02, .026, z - .045, z + .045, mat, .003, back=False), bx(F, u - .012, u + .012, .022, .062, z + .002, z + .03, mat, .004, back=False)]
        else:
            for c in (-.08, .08):
                O.append(loft([up(rr(z + c - .055 + i, z + c + .055 - i, u - .055 + i, u + .055 - i, .035, 3), v) for i, v in ((0, .02), (0, .027), (.004, .029))], mat, F, deg=40))
                O += [bx(F, u + a - .005, u + a + .005, .0285, .0296, z + c - .008, z + c + .024, 'plastic_black', .0002, back=False) for a in (-.022, .022)] + [spin(F, u, z + c - .03, [(.0285, .009), (.0296, .008)], 'plastic_black', 8)]
    return O
def controls():
    out = {'+x': (1, 0, 0), '-x': (-1, 0, 0), '+y': (0, 1, 0), '-y': (0, -1, 0)}; S, T, Q = [], [], {}
    def put(room, x, y, d, z, gangs): Q.setdefault((room, 'o' if gangs == 'o' else 's'), []).extend(plate(Fr((x, y, z), out[d]), .23 + .152 * (len(gangs) - 1), gangs))
    for a in [('family', 34.85, 46.3, '-y', 4.0, 'sss'), ('family', 35.62, 46.3, '-y', 4.0, 's'), ('family', 35.92, 46.3, '-y', 4.0, 'o'), ('family', FX, 33.68, '-x', 4.0, 's'), ('family', FX, 44.4, '-x', 1.75, 'o'), ('family', 20.1, 34.6, '+x', 1.2, 'o'), ('family', 20.1, 42.5, '+x', 1.2, 'o'), ('gallery', FX, 29.98, '-x', 4.0, 'ss'), ('gallery', FX, 29.6, '-x', 1.2, 'o'), ('gallery', FX, 23.5, '-x', 1.2, 'o'),
              ('primary', BX, 34.2, '+x', 4.0, 'ss'), ('primary', BX, 43.6, '+x', 1.2, 'o'), ('primary', BX, 45.3, '+x', 1.2, 'o'), ('primary', 45.5, 30.2, '+y', 1.2, 'o'), ('primary', 52.3, 33.6, '-x', 1.2, 'o'), ('primary', 52.3, 43.0, '-x', 1.2, 'o'), ('bath4', 14.1, 45.75, '+x', 3.75, 's'), ('bath3', 38.1, 28.75, '+x', 4.0, 's'), ('tubbathB', 58.2, 34.5, '-y', 3.9, 'o'),
              ('bed3', 0, 22.6, '+x', 1.2, 'o'), ('bed3', 0, 27.5, '+x', 1.2, 'o'), ('bed3', 0, 31.97, '+x', 1.1, 'o'), ('bed3', 12.96, 29.0, '-x', 4.0, 's'), ('bed4', 0, 44.5, '+x', 1.2, 'o'), ('bed4', 0, 45.3, '+x', 1.2, 'o'), ('bed4', 7.3, 46.3, '-y', 1.15, 'o'), ('bed4', 9.8, 46.3, '-y', .75, 'o'), ('bed2', 55.7, 15.4, '-x', 1.2, 'o'), ('bed2', 55.7, 21.4, '-x', 1.2, 'o'), ('bed2', 48, 23.9, '-y', 1.2, 'o'),
              ('living', 53, 0, '+y', 1.2, 'o'), ('living', 55.7, 6, '-x', 1.2, 'o'), ('living', 48, 12.4, '-y', 1.2, 'o'), ('dining', 20.1, 6.5, '+x', 1.2, 'o'), ('dining', 22, 1.2, '+y', 1.2, 'o'), ('hall', 18.6, 29.3, '+y', 4.0, 's')]: put(*a)
    names = {'family': 'family room', 'primary': 'primary bedroom', 'tubbathB': 'primary tub bath'}
    for (room, k), o in Q.items(): fin(o, ('outlets_' if k == 'o' else 'switches_') + room, 'wire', ('Outlets, ' if k == 'o' else 'Light switches, ') + names.get(room, K.ROOMS[room]['name'].split(' (')[0]) + ' (positions approximate)', room)
    def panel(F, w, h, z, mat, scr, d=.075):
        r = lambda i: rr(z - h / 2 + i, z + h / 2 - i, -w / 2 + i, w / 2 - i, .025, 3); s = lambda i: rr(z - h * .1 + i, z + h * .34 - i, -w * .36 + i, w * .36 - i, .008, 2)
        return [loft([up(r(0), .001), up(r(0), d - .02), up(r(.015), d)], mat, F, deg=50), loft([up(s(0), d - .001), up(s(.004), d + .003)], scr, F, deg=50)]
    F = Fr((20.1, 33.15, 0), (1, 0, 0)); fin(panel(F, .36, .3, 4.9, 'plastic_white', 'screen_off'), 'thermostat', 'ah', 'Thermostat, family room wall (position approximate)', 'family')
    F = Fr((BX, 34.2, 0), (1, 0, 0)); O = panel(F, .4, .42, 4.95, 'plastic_white', 'screen_off')
    O += [bx(F, -.13 + .09 * i, -.07 + .09 * i, .072, .082, 4.77 + .05 * j, 4.8 + .05 * j, 'plastic_gray', .004, back=False) for i in range(4) for j in range(2)]; fin(O, 'keypad', 'alarm', 'Alarm keypad (ADT), primary bedroom', 'primary')
    F = Fr((36.71, 18.3, 0), (-1, 0, 0)); fin(panel(F, .26, .4, 4.9, 'plastic_black', 'screen_off'), 'wallpanel', 'alarm', 'Dark wall panel: alarm keypad or thermostat (not legible)', 'gallery')
    dev = [(-.03, .235), (.02, .235), (.035, .225), (.075, .215), (.1, .18), (.108, .1), (.112, .02)]
    for room, x, y, z, lab in (('hall2', 15.3, 33.3, 8, 'Round white ceiling device by the return grille (smoke alarm or speaker, not confirmed)'), ('bed3', 10.8, 29.4, 8, 'Smoke alarm (position approximate)'), ('bed4', 11.2, 38.8, 8, 'Smoke alarm (position approximate)'), ('bed2', 45.2, 18.4, 8, 'Smoke alarm (position approximate)'), ('primary', 41.6, 34.2, 9.5, 'Smoke alarm (position approximate)')):
        F = CEIL(x, y, z, room); fin([spin(F, 0, 0, dev, 'plastic_white', 28), spin(F, .11, 0, [(.098, .012), (.108, .01)], 'plastic_gray', 8)], 'alarm_' + room, 'alarm', lab, room, grp='ceil')

def build(K):
    fireplace(); builtin(); air(); controls()
