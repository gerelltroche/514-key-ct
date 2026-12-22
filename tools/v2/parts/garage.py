"""Garage: water heater, air handler, panel, old manifold, opener, inside of the sectional door with its tracks, and what hangs or stands there.
Looks come from app/photos (garage, airhandler, panel, manifold, waterheater); positions from the walkthrough are about +/- 1 ft."""
import math
from mathutils import Vector, Matrix
from parts.kitchen import G, face, FLOOR, rrect, rect, inset, fillet

BACK = face(0, 17.3, 1, 0)          # garage back wall, u = X
ALC = face(0, 20.9, 1, 0)           # back of the alcove, u = X
NORTH = face(19.7, 0, 0, -1)        # wall shared with the dining side, u = -Y
DOORW = face(0, -2, -1, 0)          # door wall seen from inside, u = -X
A = ' (position approximate)'

def outlet(g, f, u, v, col='plastic_white', kind='duplex'):
    g.at(f @ Matrix.Translation((u, v, 0))); g.box(col, -.115, .115, -.19, .19, 0, .017, .012, r=.012)
    if kind == 'gfci':
        g.box(col, -.055, .055, -.11, .11, .017, .026, .004)
        for q in (-.065, .065):
            for x in (-.022, .022): g.box('plastic_black', x - .003, x + .003, q - .008, q + .024, .025, .0275, 0)
        g.box('plastic_black', -.03, .03, .005, .022, .026, .03, .001); g.box('label_white', -.03, .03, -.022, -.005, .026, .03, .001)
    elif kind == 'blank':
        g.box('plastic_black', -.012, .012, -.02, .02, .017, .022, .002)
        for q in (-.12, .12): g.cyl('nickel', (0, q, .016), (0, 0, 1), .01, .004, 8, 0)
def lines(g, mat, a, b, v0, v1, n, w, seed=1, h=.35):
    """Printed text suggested by thin bars of uneven length."""
    d = (v1 - v0) / n
    for i in range(n): k = .55 + .45 * abs(math.sin(seed * 7.3 + i * 2.17)); v = v1 - (i + .5) * d; g.put(mat, [(a, v - d * h / 2, w), (a + (b - a) * k, v - d * h / 2, w), (a + (b - a) * k, v + d * h / 2, w), (a, v + d * h / 2, w)], [(0, 1, 2, 3)])
def screws(g, P, w, mat='galvanized', r=.016):
    for u, v in P: g.lathe(mat, (u, v, w), (0, 0, 1), [(r, 0), (r * .8, .006), (r * .3, .008)], 8)

def attic_hatch(K):
    """Framed drywall panel in the ceiling, long side running toward the street."""
    x, y, h, a, b = 14.5, 14.5, 9.0, 1.0, 2.25; t = .2; o = [K.box('lid', x - a + .012, x + a - .012, y - b + .012, y + b - .012, h - .03, h - .004, 'ceiling', .004)]
    for x0, x1, y0, y1 in ((x - a - t, x + a + t, y - b - t, y - b), (x - a - t, x + a + t, y + b, y + b + t), (x - a - t, x - a, y - b, y + b), (x + a, x + a + t, y - b, y + b)): o.append(K.box('trim', x0, x1, y0, y1, h - .06, h - .003, 'trim_white', .012))
    K.tag(K.join(o, 'attic_hatch'), 'framing', 'Attic hatch: framed panel in the garage ceiling' + A, 'ceil', 'garage')

def build(K):
    attic_hatch(K)
    water_heater(K); air_handler(K); panel(K); manifold(K); door_inside(K); opener(K); stuff(K)

# ---------------------------------------------------------------- water heater
def water_heater(K):
    g = G(K); cx, cy, r = 18.52, 19.72, .9; T = 'equip_gray'; a0 = math.atan2(-1.0, -.34)       # labels look back toward the garage
    g.lathe('plastic_black', (cx, cy, 0), (0, 0, 1), [(r - .06, 0), (r - .06, .12)], 40, False)
    g.lathe(T, (cx, cy, 0), (0, 0, 1), [(r - .03, .1), (r, .125), (r, 4.86), (r + .012, 4.87), (r + .012, 4.93), (r - .02, 4.965), (r - .3, 5.0), (.1, 5.015)], 48)
    def skin(a, z, w): return Vector((cx + (r + w) * math.cos(a), cy + (r + w) * math.sin(a), z))
    def patch(m, a, b, z0, z1, w=.004, n=8):                                    # a, b are arc feet from the front, to the right
        P = [skin(a0 + (a + (b - a) * i / n) / r, z, w) for z in (z0, z1) for i in range(n + 1)]; g.put(m, P, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)])
    for z in (.65, 3.3):                                                        # element covers, one above the other
        ac = -.62; P = [(-.17, 0), (.17, 0), (.17, .8), (-.17, .8)]
        ring = rrect(-.17, .17, 0, .84, .05, 3); R = [[skin(a0 + (ac + x) / r, z + y, w) for x, y in inset(ring, i)] for i, w in ((0, -.002), (0, .02), (.012, .03), (.03, .03), (.04, .022))]; g.loft(T, R)
        g.lathe('nickel', skin(a0 + ac / r, z + .08, .02), (skin(a0 + ac / r, 0, 1) - skin(a0 + ac / r, 0, 0)), [(.02, 0), (.015, .012)], 8)
    # energy label
    patch('label_yellow', -.36, .16, 3.42, 4.28); 
    def bars(m, L, w=.006):
        for a, b, z0, z1 in L: patch(m, a, b, z0, z1, w, 3)
    bars('plastic_black', [(-.32, .12, 4.15, 4.24), (-.32, -.02, 4.1, 4.115), (-.3, .1, 3.8, 3.81), (-.02, .08, 3.62, 3.68), (-.32, .12, 3.735, 3.74)] + [(-.3, -.3 + .28 + .1 * math.sin(i * 3.1), 3.46 + i * .032, 3.47 + i * .032) for i in range(4)] + [(-.28, .0, 4.02, 4.03), (-.28, -.04, 3.98, 3.99)])
    f = Matrix.Identity(4); n = (skin(a0, 0, 1) - skin(a0, 0, 0)); u = Vector((-math.sin(a0), math.cos(a0), 0)); f.col[0][:3] = u; f.col[1][:3] = (0, 0, 1); f.col[2][:3] = n; f.col[3][:3] = skin(a0 - .1 / r, 0, 0) - n * .0
    g.at(f); g.text('plastic_black', '$419', 0, 3.9, .15, .014); g.at(FLOOR)
    patch('label_white', -.62, .0, 4.52, 4.84); patch('label_white', -.12, .3, 1.0, 2.2)
    bars('plastic_gray', [(-.08, .1 + .14 * abs(math.sin(i * 1.9)), 1.1 + i * .06, 1.118 + i * .06) for i in range(16)])
    red = [skin(a0 + (-.53 + .07 * math.cos(t)) / r, 4.68 + .07 * math.sin(t), .007) for t in (2 * math.pi * i / 16 for i in range(16))]; g.put('label_red', red, [tuple(range(16))])
    f2 = f.copy(); a = a0 - .2 / r; n = (skin(a, 0, 1) - skin(a, 0, 0)); f2.col[0][:3] = Vector((-math.sin(a), math.cos(a), 0)); f2.col[2][:3] = n; f2.col[3][:3] = skin(a, 0, 0); g.at(f2); g.text('plastic_gray', 'Rheem', 0, 4.68, .13, .012); g.at(FLOOR)
    # nipples, dielectric unions and PEX up the wall; relief valve with its drop line; power whip
    for x, m in ((18.2, 'label_red'), (18.8, 'screen_ui')):
        g.cyl('galvanized', (x, cy - .02, 5.0), (0, 0, 1), .045, .18, 12, .004); g.lathe('brass', (x, cy - .02, 5.14), (0, 0, 1), [(.06, 0), (.065, .02), (.065, .09), (.05, .1), (.05, .16)], 6 * 2)
        g.pipe('plastic_white', [(x, cy - .02, 5.25), (x, cy - .02, 5.75), (x, 20.78, 5.75), (x, 20.78, 9.0)], .037, 10, .16, 5)
        g.lathe('copper', (x, cy - .02, 5.3), (0, 0, 1), [(.042, 0), (.042, .035)], 10)
        g.cyl('plastic_white', (x, 20.78, 8.97), (0, 0, -1), .09, .02, 14, .004)
    g.lathe('brass', (cx + r - .03, cy - .1, 4.55), (1, 0, 0), [(.05, 0), (.05, .06), (.065, .07), (.065, .15), (.04, .16)], 12); g.pipe('nickel', [(cx + r + .07, cy - .1, 4.6), (cx + r + .07, cy - .1, 4.72), (cx + r + .02, cy - .24, 4.73)], .012, 6)
    g.pipe('plastic_white', [(cx + r + .08, cy - .1, 4.5), (cx + r + .08, cy - .1, 3.35), (19.6, 18.62, 3.2), (19.6, 18.62, 2.9)], .036, 10, .1)
    g.lathe('bronze_dark', (19.6, 18.62, 2.62), (0, 0, 1), [(.05, 0), (.06, .02), (.06, .1), (.045, .12), (.05, .26), (.045, .3)], 10); g.pipe('copper', [(19.6, 18.62, 2.7), (19.6, 18.62, .2), (19.52, 18.5, .12)], .034, 10, .05)
    P = [(17.42, 20.84, 7.0), (17.45, 20.8, 6.3), (17.6, 20.62, 5.75), (17.85, 20.3, 5.35), (18.0, 20.1, 5.12), (18.02, 20.05, 5.0)]; Q = fillet(P, .5, 4, False); g.pipe('galvanized', Q, .042, 10)
    dist = 0
    for p, q in zip(Q, Q[1:]):
        L = (q - p).length; k = int(L / .055)
        for i in range(k): g.lathe('galvanized', p.lerp(q, (i + .5) / max(1, k)), q - p, [(.041, -.012), (.049, 0), (.041, .012)], 8, False)
    g.box('galvanized', 17.3, 17.56, 20.72, 20.9, 6.95, 7.25, .008)
    g.done('water_heater', 'wh', 'Rheem electric water heater', room='garage2')
    g.at(ALC); u = 17.12; g.box('plastic_black', u - .17, u + .17, 5.45, 5.72, 0, .09, .02, r=.03); g.box('plastic_gray', u - .15, u + .15, 5.52, 5.56, .088, .092, 0); g.cyl('led_green', (u + .02, 5.635, .088), (0, 0, 1), .013, .006, 8, 0); g.box('label_white', u - .13, u - .04, 5.66, 5.69, .089, .092, 0)
    g.pipe('plastic_black', [(u + .12, 5.45, .04), (u + .14, 4.9, .02), (u + .36, 3.2, .015), (u + .42, .1, .02)], .008, 6, .2)
    g.done('wh_sensor', 'wh', 'Water leak sensor on the wall', room='garage2')
    outlet(g, ALC, 17.22, 4.62, kind='blank'); g.done('wh_plate', 'wire', 'Wall plate', room='garage2')

# ---------------------------------------------------------------- air handler
def air_handler(K):
    y0, y1, h = 14.55, 17.28, 1.6; x0, x1 = 10.2, 14.35                         # platform
    g = G(K); g.box('plywood', x0, x1, y0, y1, h - .06, h, .006); F = face(0, y0 + .03, 1, 0)
    g.at(F); g.box('ductboard_tan', x0 + .03, x1 - .03, 0, h - .06, -.3, 0, .004)
    for a, b in ((x0 + .03, x0 + .16), (x1 - .16, x1 - .03)): g.box('plywood', a, b, 0, h - .06, 0, .02, .004)
    g.box('plywood', x0 + .16, x1 - .16, 0, .12, 0, .02, .004); g.box('plywood', x0 + .16, x1 - .16, h - .2, h - .06, 0, .02, .004)
    g.at(face(x0 + .03, 0, 0, -1)); g.box('ductboard_tan', -y1, -y0 - .03, 0, h - .06, -.3, 0, .004)
    g.at(face(x1 - .03, 0, 0, 1)); g.box('ductboard_tan', y0 + .03, y1, 0, h - .06, -.3, 0, .004)
    g.done('ah_platform', 'duct', 'Return plenum platform under the air handler', room='garage')
    # cabinet: lower coil section and upper blower section, screwed panels, stickers as in the photo
    g = G(K); a, b, fy, top = 10.55, 12.72, 15.3, 6.55; m = 'equip_charcoal'; g.at(face(0, fy, 1, 0)); sm = 4.72
    for v0, v1 in ((h, sm - .012), (sm + .012, top)):
        g.box(m, a, b, v0, v1, -1.85, 0, .012, back=False); g.box(m, a + .03, b - .03, v0 + .03, v1 - .03, 0, .022, .01, r=.01)
        screws(g, [(u, v) for u in (a + .08, b - .08) for v in (v0 + .1, v1 - .1)] + [((a + b) / 2 + q, v) for q in (-.5, .5) for v in (v0 + .07, v1 - .07)], .021)
    g.at(FLOOR); g.box(m, a, b, fy, fy + 1.85, top - .02, top, .004); g.at(face(0, fy, 1, 0)); w = .0235
    def sticker(mat, u0, u1, v0, v1, w=w): g.put(mat, [(u0, v0, w), (u1, v0, w), (u1, v1, w), (u0, v1, w)], [(0, 1, 2, 3)])
    sticker('label_white', a + .08, a + 1.06, 4.86, 5.62); sticker('label_yellow', a + .67, a + 1.06, 5.12, 5.62, w + .002)
    for i in range(3): u = a + .1 + i * .29; [lines(g, 'plastic_gray', u, u + .25, 4.9 + k * .2, 5.05 + k * .2, 6, w + .004, i + k) for k in range(3)]
    for v in (5.55, 5.13): g.put('label_red', [(a + .1, v, w + .004), (a + .66, v, w + .004), (a + .66, v + .022, w + .004), (a + .1, v + .022, w + .004)], [(0, 1, 2, 3)])
    sticker('label_white', a + .17, a + .52, 4.05, 4.62); lines(g, 'plastic_gray', a + .2, a + .48, 4.1, 4.56, 9, w + .004, 4)
    sticker('label_white', a + 1.72, a + 2.0, 3.15, 3.68)
    for i in range(6): lines(g, 'label_orange', a + 1.75, a + 1.99, 3.2 + i * .078, 3.235 + i * .078, 1, w + .004, i, 1)
    sticker('label_yellow', a + .32, a + .62, 2.42, 2.6); lines(g, 'plastic_black', a + .34, a + .6, 2.44, 2.58, 4, w + .004, 2)
    # suction line in black foam, bare liquid line, both turning into the cabinet; condensate trap with its float switch
    L = a - .28; g.pipe('insulation_black', [(b - .1, 4.32, .02), (b - .1, 4.32, .17), (L, 4.3, .19), (L - .02, .1, .17)], .115, 14, .24, 6); g.lathe('insulation_black', (b - .1, 4.32, .0), (0, 0, 1), [(.16, .02), (.15, .05), (.12, .06)], 14)
    g.pipe('copper', [(b - .22, 3.98, .0), (b - .22, 3.98, .12), (a + .02, 3.95, .1), (L + .06, 3.9, .32), (L + .04, .1, .3)], .02, 8, .12, 5); g.lathe('rubber', (b - .22, 3.98, .02), (0, 0, 1), [(.05, 0), (.045, .012)], 10)
    g.lathe('label_white', (L - .02, 2.95, .17), (0, 1, 0), [(.119, 0), (.119, .09)], 14, False)
    g.box('plastic_gray', a + .1, a + .3, 2.62, 2.98, .022, .09, .03, r=.09, n=5)
    for v in (2.72, 2.88): g.lathe('label_red', (a + .2, v, .088), (0, 0, 1), [(.06, 0), (.055, .012), (.03, .016)], 14)
    g.pipe('plastic_black', [(a + .22, 2.66, .06), (a + .3, 2.4, .1), (a + .45, 2.32, .09), (a + .52, 2.28, .12)], .012, 6, .08); g.lathe('plastic_white', (a + .52, 1.98, .12), (0, 1, 0), [(.075, 0), (.075, .2), (.085, .21), (.085, .29), (.05, .3)], 14)
    g.pipe('plastic_white', [(a + .52, 1.98, .0), (a + .52, 1.98, .14), (a - .02, 1.95, .14), (a - .02, 1.95, .28), (a - .02, .95, .28), (L - .28, .9, .28), (L - .28, .05, .28)], .055, 10, .07, 4); g.lathe('plastic_white', (a - .02, 1.98, .28), (0, 1, 0), [(.055, 0), (.055, .22), (.07, .225), (.07, .34), (.02, .35)], 12)
    # low voltage and power whips
    g.pipe('plastic_gray', [(a - .1, 7.6, -1.5), (a - .1, 6.0, -1.2), (a - .12, 4.9, -.7), (a - .02, 4.7, -.5)], .045, 8, .4); g.pipe('plastic_black', [(a - .03, 6.7, -.2), (a - .05, 5.2, -.1), (a - .04, 4.85, -.08)], .012, 6, .2)
    g.done('air_handler', 'ah', 'Air handler', room='garage')
    g.at(FLOOR); g.box('ductboard_tan', 10.75, 12.52, 15.45, 17.0, top + .02, 9.0, .01); g.box('galvanized', 10.72, 12.55, 15.42, 17.03, top - .001, top + .06, .006)
    g.done('ah_supply', 'duct', 'Supply plenum up to the attic (shape estimated)', room='garage')
    # filter box and its smaller carton
    t = Matrix.Translation((13.5, 14.95, h)) @ Matrix.Rotation(.1, 4, 'Z'); g.at(t); g.box('carton_black', -.68, .68, -.28, 1.35, 0, .42, .008); g.box('label_white', -.63, .02, -.1, .75, .42, .57, .006)
    g.at(t @ face(0, -.28, 1, 0)); g.text('label_white', 'CLEAN COMFORT', .13, .23, .115, .002); g.text('label_white', 'INDOOR AIR ESSENTIALS', .13, .12, .062, .002); g.put('label_white', [(-.66, .1, .001), (-.5, .1, .001), (-.5, .32, .001), (-.66, .32, .001)], [(0, 1, 2, 3)])
    g.done('filter_box', 'ah', 'Clean Comfort air filter in its box', room='garage')

    # airhandler.jpg: bare, patched gray pier standing between the air handler and the laundry door
    K.tag(K.box('garage_pier', 13.12, 14.3, 16.5, 17.5, 0, 9.0, 'garage_slab', bevel=.02), 'framing', 'Unpainted pier beside the air handler, patched (size and position approximate)', 'shell', 'garage')

# ---------------------------------------------------------------- electrical panel
def panel(K):
    g = G(K); g.at(BACK); m = 'panel_gray'; a, b, v0, v1 = 6.85, 8.55, 3.5, 6.28
    cx = 7.62; H = rrect(cx - .5, cx + .5, 4.12, 6.02, .02, 2); T = rrect(cx - .43, cx + .43, 4.22, 5.94, .13, 5)     # door opening, then the raised trim with round corners
    g.plate(m, rrect(a, b, v0, v1, .01, 2), 0, .03, [H], .008); g.step(m, H, [(0, .024), (.002, .008), (.004, .008)], False)
    g.plate(m, H, .0, .008, [T], 0); g.step(m, T, [(0, .008), (.012, .035), (.024, .04), (.034, .034), (.045, .012), (.05, .01)])
    screws(g, [(a + .1, v0 + .4), (b - .1, v0 + .4), (a + .1, v1 - .4), (b - .1, v1 - .4)], .028)
    g.box(m, cx - .008, cx + .008, 4.3, 5.86, .01, .03, .005); g.box('galvanized', cx - .1, cx + .06, 5.78, 5.83, .02, .034, .003)
    # two columns of 1 in. breakers, handles toward the middle; left column full, right column about two thirds
    top = 5.52; p = .0585
    for s, n in ((-1, 20), (1, 14)):
        x0, x1 = (cx - .275, cx - .02) if s < 0 else (cx + .02, cx + .275)
        for i in range(n):
            v = top - i * p; g.box('plastic_black', x0, x1, v - p + .003, v, .008, .05, .004); q = x1 - .062 if s < 0 else x0 + .062
            g.box('plastic_black', q - .038, q + .038, v - p * .78, v - p * .22, .048, .076, .006); g.put('label_white', [(q - .008, v - p * .6, .0765), (q + .008, v - p * .6, .0765), (q + .008, v - p * .4, .0765), (q - .008, v - p * .4, .0765)], [(0, 1, 2, 3)])
            u = x0 - .035 if s < 0 else x1 + .035; g.put('plastic_black', [(u - .011, v - p * .7, .0125), (u + .011, v - p * .65, .0125), (u + .011, v - p * .55, .0125), (u - .011, v - p * .6, .0125)], [(0, 1, 2, 3)])
        if n < 20: g.box(m, x0, x1, top - 20 * p, top - n * p, .008, .02, .003)
    g.done('panel', 'panel', 'Electrical panel in the garage', room='garage')
    # hinged cover, standing ajar so the breakers show (as in the photo). Origin on the hinge pin.
    hx, hw = cx - .5, .996; an = math.radians(-118); hinge = (hx, 17.27, 0)
    g.at(Matrix.Translation(hinge) @ Matrix.Rotation(an, 4, 'Z') @ face(0, 0, 1, 0)); D = rrect(.006, hw, 4.125, 6.015, .015, 2)
    g.plate(m, D, -.008, .012, (), .005, back=True)
    g.at(Matrix.Translation(hinge) @ Matrix.Rotation(an, 4, 'Z') @ face(hw, .008, -1, 0))                                        # inside of the cover
    e = hw; P = lambda u0, u1, v0, v1, mt, w=.002: g.put(mt, [(u0, v0, w), (u1, v0, w), (u1, v1, w), (u0, v1, w)], [(0, 1, 2, 3)])
    P(.16, .9, 4.5, 5.95, 'cardboard'); P(.1, .8, 4.2, 4.62, 'label_white', .004); P(.02, .18, 4.6, 4.86, 'label_white', .003)
    for k in range(5): lines(g, 'bronze_dark', .2, .5, 4.72 + k * .24, 4.9 + k * .24, 8, .0028, k); lines(g, 'bronze_dark', .54, .86, 4.72 + k * .24, 4.9 + k * .24, 8, .0028, k + 5)
    lines(g, 'plastic_gray', .15, .72, 4.23, 4.4, 4, .0048, 3); el = [(.42 + .13 * math.cos(t), 4.51 + .055 * math.sin(t), .0048) for t in (2 * math.pi * i / 20 for i in range(20))]; g.put('label_red', el, [tuple(range(20))]); P(.33, .51, 4.49, 4.53, 'label_white', .0052)
    g.box('plastic_black', .03, .1, 5.0, 5.13, 0, .03, .004)
    g.done('panel_door', 'panel', 'Panel cover, standing open', 'door', 'garage', origin=hinge, hinge_open=an)
    # peg rack beside the panel, plates between the panel and the air handler
    g.at(BACK); g.box('wood_dark', 4.7, 6.5, 5.62, 5.86, 0, .07, .01)
    for i in range(7): u = 4.85 + i * .25; g.pipe('wood_dark', [(u, 5.74, .06), (u, 5.83, .42)], .024, 8)
    g.done('peg_rack', 'trim', 'Wooden peg rack', room='garage')
    outlet(g, BACK, 9.35, 4.72, 'plastic_almond', 'blank'); outlet(g, BACK, 8.98, 3.45, kind='gfci'); g.done('garage_plates', 'wire', 'Garage outlet and wall plate', room='garage')

# ---------------------------------------------------------------- abandoned manifold behind its louvered cover
def manifold(K):
    g = G(K); g.at(NORTH); a, b, v0, v1 = -15.35, -13.75, 2.3, 6.1; W = 'trim_white'
    g.plate(W, rect(a, b, v0, v1), 0, .3, [rect(a + .2, b - .2, v0 + .2, v1 - .2)], .012); g.step('drywall_raw_yellow', rect(a + .2, b - .2, v0 + .2, v1 - .2), [(.003, .285), (.003, .012)])
    c = (a + b) / 2; M = 'manifold_gray'
    for q, (z0, z1) in enumerate(((2.68, 4.05), (4.12, 5.72))):
        g.box(M, c - .21, c + .21, z0, z1, .02, .2, .012, r=.02); g.box(M, c - .235, c + .235, z1 - .03, z1 + .04, .02, .21, .008)
        n = int((z1 - z0 - .12) / .165)
        for i in range(n):
            v = z1 - .14 - i * .165
            for s in (-1, 1):
                col = 'label_red' if s < 0 else 'valve_blue'
                g.lathe(M, (c + s * .2, v, .1), (s, 0, 0), [(.05, 0), (.05, .03), (.062, .035), (.062, .1), (.045, .105), (.045, .135)], 10, False)
                g.lathe('plastic_white', (c + s * .33, v, .1), (s, 0, 0), [(.052, 0), (.058, .01), (.058, .06), (.036, .07)], 8, False); g.pipe('pex_old', [(c + s * .39, v, .1), (c + s * (.43 + .03 * ((i * 7) % 3)), v - .008 * (i % 3), .1)], .026, 7)
                g.box(col, *sorted((c + s * .225, c + s * .33)), v + .058, v + .074, .06, .15, .003)
                if (i + q) % 5 != 3: g.box('label_white', *sorted((c + s * .03, c + s * .175)), v - .022, v + .022, .199, .203, 0); g.box(col if s < 0 else 'plastic_gray', *sorted((c + s * .045, c + s * .16)), v - .006, v + .006, .2025, .2035, 0)
    g.done('manifold', 'manifold', 'Original plumbing manifold, cut off and abandoned', room='garage')
    # louvered door standing open on its hinge at the west side
    hu = a + .12; hp = (19.4, -hu, 0); an = math.radians(-105); L, H0, H1 = 1.36, v0 + .1, v1 - .1
    base = Matrix.Translation(hp) @ Matrix.Rotation(an, 4, 'Z'); g.at(base @ face(0, 0, 0, -1)); st = .16
    g.plate(W, rect(.01, L, H0, H1), 0, .07, [rect(st, L - st + .01, H0 + st, (H0 + H1) / 2 - .06), rect(st, L - st + .01, (H0 + H1) / 2 + .06, H1 - st)], .008, back=True)
    for z0, z1 in ((H0 + st, (H0 + H1) / 2 - .06), ((H0 + H1) / 2 + .06, H1 - st)):
        n = round((z1 - z0) / .125); d = (z1 - z0) / n
        for i in range(n): v = z0 + i * d; g.loft(W, [[(u, v + dv, w) for dv, w in ((.0, .062), (.02, .066), (d + .02, .012), (d, .006))] for u in (L - st + .01, st)], False)
    g.lathe('nickel', (L - .07, (H0 + H1) / 2, .069), (0, 0, 1), [(.02, 0), (.015, .03), (.045, .05), (.04, .075), (.01, .085)], 12)
    g.done('manifold_cover', 'manifold', 'Louvered cover over the old manifold', 'door', 'garage', origin=hp, hinge_open=an)

# ---------------------------------------------------------------- sectional door from inside, tracks and springs
def door_inside(K):
    g = G(K); g.at(DOORW); a, b = -17.88, -1.92; S = 'plastic_gray'; Z = 'galvanized'; w = -.2
    for i in range(4):
        z0, z1 = .03 + i * 1.745, .03 + (i + 1) * 1.745 - .012
        g.step(S, rect(a, b, z0, z1), [(0, w - .05), (0, w), (.12, w), (.15, w - .035)])                                              # tongue and return lips with a dished back
        for k in range(5): u = a + .06 + (b - a - .12) * k / 4; g.box(Z, u - .06, u + .06, z0 + .02, z1 - .02, w - .03, w + .06, .008)            # stiles
        prof = [(0, 0), (.02, .0), (.02, .07), (.03, .1), (.15, .1), (.16, .07), (.16, 0), (.18, 0)]                                                     # hat-section strut
        v = z1 - .3; g.loft(Z, [[(u, v + p, w + .055 + q) for p, q in prof] for u in (b - .02, a + .02)], False, closed=False)
        for e in (a + .02, b - .02): g.loft(Z, [[(e, v + p, w + .055 + q) for p, q in prof[1:-1]]], True) if e > -5 else g.put(Z, [(e, v + p, w + .055 + q) for p, q in prof[1:-1]], [tuple(range(6))[::-1]])
        for k in range(5):
            u = a + .06 + (b - a - .12) * k / 4; g.box(Z, u - .075, u + .075, z1 - .09, z1 + .1, w + .055, w + .085, .004) if i < 3 else None
            if i < 3: g.pipe(Z, [(u - .08, z1 + .006, w + .1), (u + .08, z1 + .006, w + .1)], .022, 8)
    g.box('rubber', a, b, 0, .04, w - .06, w + .03, .008)
    g.box('label_white', -9.3, -9.0, 4.55, 4.85, w + .001, w + .004, 0); g.box('label_white', -8.0, -7.3, 4.6, 4.85, w + .001, w + .004, 0)
    g.box('plastic_black', -10.4, -10.0, 3.2, 3.32, w, w + .08, .01)                                                                   # slide latch
    for z in (1.6, 3.35, 5.1): lines(g, 'plastic_gray', -9, -8.4, z, z + .1, 2, w + .002)
    g.done('garage_door_inside', 'gdoor', 'Garage door from inside: steel sections, struts and hinges', room='garage')
    # tracks: up beside the opening, round the bend and back under the ceiling; rollers; hangers
    for X, s in ((1.72, 1), (18.08, -1)):
        g.at(FLOOR); path = [Vector((X, -1.83, .05)), Vector((X, -1.83, 6.95))] + [Vector((X, -1.83 + 1.15 - 1.15 * math.cos(t), 6.95 + 1.15 * math.sin(t))) for t in (math.pi / 2 * i / 9 for i in range(1, 10))] + [Vector((X, 6.6, 8.14))]
        R = []
        for i, p in enumerate(path):
            t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized(); n = Vector((0, -t.z, t.y))                                        # away from the door's inside face
            R.append([p + Vector((s * x, 0, 0)) + n * y for x, y in ((.09, -.075), (.0, -.09), (-.045, -.06), (-.05, 0), (-.045, .06), (.0, .09), (.09, .075))])
        R2 = [[q + Vector((-s * .012, 0, 0)) for q in r] for r in R]
        g.loft(Z, R2 if s > 0 else [r[::-1] for r in R2], False, closed=False); g.loft(Z, [r[::-1] for r in R] if s > 0 else R, False, closed=False)
        for z in (.5, 2.4, 4.3, 6.2): g.box(Z, *sorted((X - s * .25, X - s * .03)), -1.995, -1.8, z, z + .16, .006)
        for i in range(5): z = .22 + i * 1.7; q = Vector((X + s * .03, -1.83, z)) if z < 6.9 else Vector((X + s * .03, -1.6, 7.6)); g.cyl('plastic_white', q - Vector((.03, 0, 0)), (1, 0, 0), .07, .05, 12, .006); g.pipe(Z, [q, q + Vector((s * .42, 0, 0))], .018, 6)
        for y in (2.4, 6.4):                                                                                                                # angle hangers
            g.box(Z, X - .02, X + .02, y - .06, y + .06, 8.2, 9.0, .004); g.box(Z, X - s * .1 - .06, X - s * .1 + .06, y - .06, y + .06, 8.97, 9.0, .003, back=True)
        g.pipe(Z, [(X, 6.35, 8.96), (X, 5.2, 8.25)], .02, 6)
    g.at(DOORW); vz = 7.72; g.pipe(Z, [(-18.35, vz, .25), (-1.4, vz, .25)], .042, 12)                                                        # torsion shaft
    for u0, u1 in ((-9.75, -6.4), (-13.5, -10.15)):
        n = 52; g.lathe('black_metal', (u0, vz, .25), (1, 0, 0), [(.05, 0)] + [((.098 if i % 2 else .084), (u1 - u0) * i / n) for i in range(n + 1)] + [(.05, u1 - u0)], 12, False)
        g.lathe('nickel', (u0 if u0 < -10 else u1, vz, .25), (1, 0, 0), [(.05, -.12), (.11, -.12), (.11, .02), (.05, .02)], 12, False)
    g.box(Z, -10.05, -9.85, 7.45, 8.0, 0, .3, .006)
    for u in (-18.2, -1.6):
        g.lathe(Z, (u - .04, vz, .25), (1, 0, 0), [(.06, 0), (.2, .0), (.2, .02), (.16, .03), (.16, .06), (.2, .07), (.2, .09), (.06, .09)], 20); g.box(Z, u - .14, u + .14, 7.5, 7.95, 0, .02, .004); g.box(Z, u - .1, u - .07, 7.55, 7.9, 0, .32, .003)
        g.pipe('black_metal', [(u, vz, .42), (-17.93 if u < -9 else -1.87, 7.2, .2), (-17.93 if u < -9 else -1.87, .3, .06)], .007, 5)
    g.done('garage_tracks', 'gdoor', 'Garage door tracks, rollers and torsion springs', room='garage')

def opener(K):
    g = G(K); x, y = 9.9, 7.75; g.at(FLOOR)                                                        # chain-drive head on perforated angle, rail out to the header
    g.box('plastic_black', x - .47, x + .47, y - .62, y + .62, 8.1, 8.42, .03, r=.05, back=True); g.box('steel_painted', x - .47, x + .47, y - .62, y + .62, 8.42, 8.62, .02, r=.04, back=True)
    g.box('lens_white', x - .43, x + .43, y + .6, y + .78, 8.14, 8.56, .05, r=.05, back=True); g.box('lens_white', x - .43, x + .43, y - .74, y - .6, 8.14, 8.56, .05, r=.05, back=True)
    g.at(face(x + .47, 0, 0, 1)); g.text('label_white', 'LiftMaster', y, 8.27, .13, .002); g.text('label_white', '1/3 HP', y + .3, 8.18, .06, .002)
    g.at(FLOOR)
    for q in (-.44, .44):
        for r in (-.42, .42): g.box('galvanized', x + q - .012, x + q + .012, y + r - .055, y + r + .055, 8.5, 8.98, .003)
        g.box('galvanized', x + q - .05, x + q + .05, y - .7, y + .7, 8.965, 8.998, .003, back=True)
    rail = 8.52; g.box('black_metal', x - .045, x + .045, -1.72, y - .5, rail - .05, rail + .05, .008, back=True)
    for q in (-.075, .075): g.pipe('nickel', [(x + q, -1.5, rail), (x + q, y - .65, rail)], .014, 6)
    g.lathe('nickel', (x, y - .72, rail - .03), (0, 0, 1), [(.1, 0), (.11, .01), (.11, .05), (.1, .06)], 16); g.cyl('nickel', (x, -1.52, rail - .025), (0, 0, 1), .08, .05, 14, .004)
    g.box('galvanized', x - .09, x + .09, -2.0, -1.62, rail - .09, rail + .09, .006, back=True)
    ty = -.6; g.box('black_metal', x - .1, x + .1, ty - .22, ty + .22, rail - .11, rail + .07, .02, back=True); g.pipe('galvanized', [(x, ty, rail - .1), (x, -1.2, 7.4), (x, -1.98, 6.75)], .03, 6, .4); g.box('galvanized', x - .08, x + .08, -2.12, -1.95, 6.6, 6.9, .006)
    g.pipe('label_red', [(x, ty + .1, rail - .1), (x, ty + .1, 6.9)], .01, 5); g.box('label_red', x - .12, x + .12, ty + .08, ty + .12, 6.82, 6.9, .012, r=.03)
    g.box('plastic_white', x + .75, x + .99, y + .95, y + 1.2, 8.965, 9.0, .006, r=.02, back=True); g.pipe('plastic_black', [(x + .3, y + .5, 8.6), (x + .55, y + .95, 8.72), (x + .87, y + 1.07, 8.9), (x + .87, y + 1.07, 8.96)], .018, 6, .2)
    g.done('opener', 'opener', 'Garage door opener: LiftMaster 1/3 HP chain drive', room='garage')

# ---------------------------------------------------------------- ladder, shelf, bins
def stuff(K):
    g = G(K); g.at(NORTH); a, b = -10.6, .3                                                                  # extension ladder hung on its side
    ch = [(-.13, 0), (.13, 0), (.13, .1), (.1, .1), (.1, .025), (-.1, .025), (-.1, .1), (-.13, .1)]                # channel rail
    for v in (4.62, 5.92):
        g.loft('ladder_alu', [[(u, v + p, .16 + q) for p, q in ch] for u in (a, b)], False)
        for u in (a, b): g.box('ladder_alu', u - .012, u + .012, v - .13, v + .13, .16, .26, .003, back=True)
    n = 11
    for i in range(n): u = a + .45 + i * (b - a - .9) / (n - 1); g.box('ladder_alu', u - .06, u + .06, 4.72, 5.82, .172, .235, .014)
    for u in (a + .1, b - .1):
        for v in (4.62, 5.92): g.box('rubber', u - .1, u + .1, v - .14, v + .14, .15, .275, .012)
    g.done('ladder', None, 'Aluminum ladder on the wall', 'furn', 'garage')
    for u in (-8.6, -1.6): g.box('black_metal', u - .05, u + .05, 5.55, 5.95, 0, .02, .003); g.pipe('black_metal', [(u, 5.78, .01), (u, 5.76, .38), (u, 5.92, .42)], .024, 8, .06)
    for q in (-.06, .06): g.pipe('black_metal', [(1.05 + q, 5.25, .02), (1.05 + q, 5.2, .32), (1.05 + q, 5.34, .4)], .022, 8, .05)
    g.box('black_metal', .93, 1.17, 4.9, 5.75, 0, .03, .008)
    g.done('garage_hooks', 'trim', 'Wall hooks (position approximate)', room='garage')
    a, b, z = -12.4, .6, 7.05
    for w in (.03, .35, .68, 1.0): g.pipe('plastic_white', [(a, z, w), (b, z, w)], .012, 6)
    g.pipe('plastic_white', [(a, z - .14, 1.012), (b, z - .14, 1.012)], .012, 6)
    for i in range(105): u = a + (b - a) * i / 104; g.pipe('plastic_white', [(u, z + .012, .02), (u, z + .012, 1.0), (u, z - .14, 1.0)], .0065, 4)
    for u in (-11.6, -8.4, -5.2, -2.2, .2): g.pipe('plastic_white', [(u, z - .02, .96), (u, z - .95, .03)], .017, 6); g.box('plastic_white', u - .03, u + .03, z - 1.03, z - .88, 0, .03, .006)
    g.done('garage_shelf', 'trim', 'Wire shelf in the garage', room='garage')
    # wheeled bins: two with green lids, one with a dark blue lid (garage.jpg)
    def bin_(name, lid, label, X, Y, rot):
        g = G(K); g.at(Matrix.Identity(4)); m = 'plastic_black'                                              # built at the origin so the copies share a mesh; front faces -x
        def rr(k, z): return [(x, y, z) for x, y in rrect(-.98 * k, .92 * k, -.98 * k, .98 * k, .16, 4)]
        g.loft(m, [rr(.76, .1), rr(.78, .14), rr(.95, 3.25), rr(.99, 3.27), rr(.99, 3.4), rr(1.0, 3.4)], False, True)
        L = rrect(-1.06, 1.02, -1.03, 1.03, .18, 4); g.step(lid, L, [(0, 3.37), (0, 3.47), (.02, 3.5), (.12, 3.53), (.2, 3.6), (.3, 3.63), (.5, 3.65)], True, True)
        g.pipe(m, [(.95, -.6, 3.3), (1.2, -.6, 3.36), (1.2, .6, 3.36), (.95, .6, 3.3)], .045, 8, .1)
        for y in (-.72, .72): g.lathe('rubber', (.8, y - .09, .38), (0, 1, 0), [(.1, 0), (.36, 0), (.38, .03), (.38, .15), (.36, .18), (.1, .18)], 20); g.lathe(m, (.8, y - .1, .38), (0, 1, 0), [(.2, 0), (.2, .2)], 14)
        g.at(face(-.885, 0, 0, -1) @ Matrix.Rotation(-.055, 4, 'X'))
        g.box(m, -.55, .55, 2.55, 2.62, -.04, .05, .01); g.put('label_white', [(-.3, 2.8, .052), (.3, 2.8, .052), (.3, 2.95, .052), (-.3, 2.95, .052)], [(0, 1, 2, 3)])
        o = g.done(name, None, label, 'furn', 'garage'); place(o, X, Y, rot); return o
    def place(o, X, Y, rot): o.location = (X, Y, 0); o.rotation_euler = (0, 0, rot)
    o = bin_('bin_green', 'plastic_green', 'Trash bin', 18.35, 5.0, .06); c = o.copy(); K.link(c); place(c, 18.38, 2.75, -.04); bin_('bin_blue', 'plastic_blue', 'Recycling bin', 18.4, .55, .03)
    # hand truck: its white tube handle is in the foreground of the frame
    g.at(Matrix.Translation((11.6, 7.4, 0)) @ Matrix.Rotation(.25, 4, 'Z')); w = 'plastic_white'
    g.pipe(w, [(-.45, -.1, .5), (-.45, .15, 3.2), (-.45, .32, 3.75), (.45, .32, 3.75), (.45, .15, 3.2), (.45, -.1, .5)], .045, 12, .16, 5)
    for z in (.9, 1.7, 2.5): g.pipe(w, [(-.45, -.1 + .093 * (z - .5), z), (.45, -.1 + .093 * (z - .5), z)], .03, 8)
    for x in (-.45, .45): g.pipe(w, [(x, -.1, .5), (x, -.12, .06)], .045, 10); g.pipe(w, [(x, .0, 1.2), (x, .32, .42)], .022, 6)
    g.box('black_metal', -.62, .62, -.75, -.1, .03, .055, .006); g.pipe('black_metal', [(-.66, .3, .42), (.66, .3, .42)], .026, 8)
    for x in (-.72, .58): g.lathe('rubber', (x, .3, .42), (1, 0, 0), [(.18, 0), (.36, .0), (.41, .04), (.41, .1), (.36, .14), (.18, .14)], 20); g.lathe(w, (x, .3, .42), (1, 0, 0), [(.19, .02), (.19, .12)], 14, True, True)
    g.done('hand_truck', None, 'Hand truck (position approximate)', 'furn', 'garage')
