"""Light fixtures, and every source of the lamp layer.
Seen in photos: family fan (bronze), primary and secondary bedroom fans (white blades, metal light kit), dining and foyer chandeliers, nook pendant,
vanity bars, garage bulb, closet light. Positions of flush lights and recessed cans are approximate and say so.
The lanai fan (pool.py), coach lanterns (exterior.py) and table lamps (furniture.py) are built there; only their light is made here.
No ceiling light was seen in the living room or Bedroom 2, so those rooms stay dark at night until the owners add a lamp (or build with --staged)."""
import math, sys
from mathutils import Matrix, Vector
from parts import furniture as FU, roof as RF
K = None
PI = math.pi
WARM = '#ffe0c0'; SOFT = '#ffe9d2'

def ceil(X, Y, ch):
    try:
        from parts.shell import ceiling
        z = ceiling(X, Y)
        if z: return z
    except Exception: pass
    return RF.ceil_h(X, Y, ch)
def fix(objs, name, label, room, grp='ceil'): return K.tag(K.join(objs, name), 'lights', label, grp, room=room)
def src(name, x, y, z, watts, size=.18, color=WARM, kind='POINT', **k): return K.area_light('L ' + name, x, y, z, size, watts, color, kind=kind, **k)
def bell(m, x, y, z, r, h, tilt=0, az=0, mat='glass_bell_lit', up=True, cup='bronze_dark', n=18):
    """Bell shade with its metal cup; the mouth points up or down, optionally tilted outward along az."""
    s = 1 if up else -1; o = [FU.vase(m, [(.075, 0), (.12, h * .12), (.15, h * .45), (.2, h * .75), (r, h), (r - .014, h), (.185, h * .75), (.13, h * .4)], mat, n, k=1), FU.lathe(m, [(.01, -.1), (.05, -.1), (.09, -.03), (.09, .05), (.075, .06)], cup, 12)]
    for q in o:
        q.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(az, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'Y') @ (Matrix.Identity(4) if up else Matrix.Rotation(PI, 4, 'X')))
    return o

def fan(name, X, Y, ch, blade_z, label, room, metal, blade, watts, R=2.15, spin=.2):
    c = ceil(X, Y, ch); z = blade_z; hub = z + .1; drop = c - hub
    prof = [(.02, -.42), (.18, -.42), (.24, -.34), (.3, -.2), (.36, -.12), (.5, -.04), (.54, .06), (.54, .24), (.48, .33), (.34, .4), (.12, .44), (.04, .46)] if drop > .6 else [(.02, -.42), (.18, -.42), (.24, -.34), (.3, -.2), (.36, -.12), (.5, -.04), (.53, .06), (.5, drop - .1), (.44, drop), (.02, drop)]
    o = [FU.lathe('fan', prof, metal, 30, z=hub)]
    for k in range(24): a = k * PI / 12; o.append(K.box('fan', .528, .545, -.022, .022, hub + .09, hub + .21, metal, rot=a, pivot=(0, 0, 0)))        # vents round the housing
    if drop > .6: o += [K.cyl('fan', 0, 0, hub + .4, c - .1, .045, metal, n=14), FU.lathe('fan', [(.05, -.2), (.12, -.18), (.24, -.06), (.27, 0), (.02, 0)], metal, 28, z=c)]
    for k in range(5):
        a = spin + k * 2 * PI / 5; rot = Matrix.Translation((0, 0, z + .02)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(.22, 4, 'X'); w0, w1 = .2, .27; L0 = .78
        pts = [(L0, -w0), (R - .28, -w1)] + [(R - .28 + .28 * math.sin(t * PI / 10), -w1 * math.cos(t * PI / 10)) for t in range(1, 10)] + [(R - .28, w1), (L0, w0)]
        b = K.prism('fan', pts, -.012, .012, blade, bevel=.005); K.box_uv(b.data)
        iron = [K.prism('fan', [(.4, -.07), (.62, -.05), (.8, -.17), (1.02, -.13), (1.08, 0), (1.02, .13), (.8, .17), (.62, .05), (.4, .07)], -.035, -.014, metal)] + [K.cyl('fan', x, y, -.046, -.034, .018, metal, n=6) for x, y in ((.86, .08), (.86, -.08), (1.0, 0))]
        for q in [b] + iron: q.data.transform(rot); o.append(q)
    for k in range(4):                                                               # light kit: four bells angled out and down
        a = spin + .4 + k * PI / 2; ca, sa = math.cos(a), math.sin(a); zz = hub - .4
        o.append(K.tube('fan', [(.12 * ca, .12 * sa, zz), (.3 * ca, .3 * sa, zz + .03), (.4 * ca, .4 * sa, zz - .06)], .028, metal, res=6, bend=1)); o += bell('fan', .42 * ca, .42 * sa, zz - .13, .24, .4, tilt=-.5, az=a, up=False, cup=metal)
    o.append(FU.lathe('fan', [(.005, -.66), (.05, -.62), (.12, -.52), (.16, -.42)], metal, 18, z=hub))
    for dx, L in ((.05, .95), (-.06, .75)): o += [K.tube('fan', [(dx, 0, hub - .6), (dx, 0, hub - .6 - L)], .006, 'brass', res=2), FU.blob('fan', dx, 0, hub - .62 - L, .03, metal, 0, 1, 1)]
    f = fix(o, name, label, room); f.location = (X, Y, 0); src(name, X, Y, hub - 1.15, watts, .3); return f

def chandelier(name, X, Y, ch, base, label, room, metal, watts, chain=True, H=2.0, spread=.95):
    """Five arms fall from the top hub as a bundle, sweep out and turn up into bell shades (dining.jpg, foyer.jpg)."""
    c = ceil(X, Y, ch); o = [FU.lathe('ch', [(.03, -.17), (.09, -.16), (.2, -.05), (.23, 0), (.01, 0)], metal, 28, z=c), FU.vase('ch', [(.02, H - .3), (.1, H - .25), (.13, H - .1), (.08, H), (.05, H + .1), (.09, H + .17), (.02, H + .24)], metal, 20, z=base, k=3), K.cyl('ch', 0, 0, base + .3, base + H - .2, .03, metal, n=10),
        FU.vase('ch', [(.005, .02), (.05, .07), (.04, .13), (.11, .22), (.1, .32), (.03, .42)], metal, 18, z=base, k=3)]
    for k in range(5):
        a = .3 + k * 2 * PI / 5; p = FU.spline([(.07, H - .2), (.09, H * .62), (.14, H * .33), (.32, .1), (.6, .02), (.86, .1), (spread, .34)], 3)
        o.append(K.tube('ch', [(r * math.cos(a), r * math.sin(a), base + h) for r, h in p], .026, metal, res=6)); o += bell('ch', spread * math.cos(a), spread * math.sin(a), base + .44, .29, .46, cup=metal)
        o.append(FU.lathe('ch', [(.03, 0), (.12, .01), (.13, .03), (.03, .04)], metal, 16, spread * math.cos(a), spread * math.sin(a), base + .36))
    top = base + H + .24
    if chain:
        n = max(3, int((c - .16 - top) / .13))
        for i in range(n):
            z = top + (i + .5) * (c - .16 - top) / n; L = (c - .16 - top) / n * .66; w = .035; f = i % 2
            o.append(K.tube('ch', [((w * math.cos(t)) * (1 - f), (w * math.cos(t)) * f, z + L * math.sin(t)) for t in [j * PI / 4 for j in range(8)]], .009, metal, res=2, cyclic=True))
        o.append(K.tube('ch', [(.012, .012, top), (.012, .012, c - .1)], .008, 'plastic_black', res=2))
    else: o.append(K.cyl('ch', 0, 0, top - .05, c - .12, .016, metal, n=8))
    f = fix(o, name, label, room); f.location = (X, Y, 0); src(name, X, Y, base + 1.05, watts, .35); return f

def pendant():
    X, Y, zb = 26.8, 16.2, 7.35; c = ceil(X, Y, 12.5)
    o = [FU.vase('p', [(.6, 0), (.62, .03), (.55, .2), (.35, .38), (.15, .47), (.1, .5)], 'steel_brushed', 40, z=zb, k=3), FU.vase('p', [(.1, .49), (.34, .37), (.54, .19), (.6, .02)], 'label_white', 40, z=zb, k=3), FU.lathe('p', [(.13, .46), (.14, .62), (.1, .74), (.04, .82), (.02, .84)], 'steel_brushed', 20, z=zb),
         K.cyl('p', 0, 0, zb + .8, c - .08, .014, 'plastic_black', n=8), FU.lathe('p', [(.02, -.12), (.14, -.1), (.2, 0), (.01, 0)], 'steel_brushed', 24, z=c), FU.vase('p', [(.01, .1), (.1, .13), (.13, .24), (.07, .38), (.05, .46)], 'bulb_glow', 16, z=zb, k=3)]
    f = fix(o, 'nook_pendant', 'Dome pendant over the nook', 'kitchen'); f.location = (X, Y, 0)
    src('nook pendant', X, Y, zb + .02, 280, .7, WARM, 'AREA'); src('nook pendant glow', X, Y, zb - .3, 110, .2)

def vanity_bar(name, x, y, z, rot, n, L, label, room, watts):
    """Metal back plate with n bell shades. Local frame: wall behind at +y."""
    o = [K.box('v', -L / 2, L / 2, -.07, -.004, z - .13, z + .13, 'nickel', bevel=.02)]
    for i in range(n):
        u = (i + .5) / n * L - L / 2; o.append(K.tube('v', [(u, -.06, z), (u, -.24, z + .02), (u, -.3, z - .04)], .025, 'nickel', res=6, bend=1)); o += bell('v', u, -.3, z - .1, .2, .36, up=False, cup='nickel', n=14)
    f = fix(o, name, label, room, 'fix'); f.location = (x, y, 0); f.rotation_euler = (0, 0, rot); d = Vector((math.sin(rot), -math.cos(rot), 0))
    src(name, x + d.x * .75, y + d.y * .75, z - .35, watts, .2, SOFT)

DOME = None
def flush(name, X, Y, ch, label, room, watts, r=.5):
    """Mushroom glass on a brushed pan; every one shares a mesh."""
    global DOME
    c = ceil(X, Y, ch); lab = label
    if DOME is None:
        DOME = K.join([FU.lathe('flush', [(.4, -.09), (.52, -.08), (.54, -.02), (.54, 0), (.01, 0)], 'nickel', 28), FU.vase('flush', [(.005, -.4), (.2, -.37), (.36, -.27), (.44, -.12), (.43, -.07)], 'glass_bell_lit', 28, k=2), FU.vase('flush', [(.005, -.46), (.025, -.44), (.02, -.41), (.03, -.395)], 'nickel', 8, k=1)], name); f = DOME
    else: f = K.link(DOME.copy()); f.name = name
    f.location = (X, Y, c); K.tag(f, 'lights', lab, 'ceil', room=room); src(name, X, Y, c - .75, watts, .3, SOFT)
CAN = None
def can(name, X, Y, ch, label, room, watts):
    global CAN
    c = ceil(X, Y, ch)
    if CAN is None: CAN = K.join([FU.lathe('can', [(.27, -.005), (.36, -.02), (.37, 0)], 'trim_white', 32), FU.lathe('can', [(.01, -.004), (.27, -.006)], 'bulb_glow', 28)], name); f = CAN
    else: f = K.link(CAN.copy()); f.name = name
    f.location = (X, Y, c); K.tag(f, 'lights', label, 'ceil', room=room); src(name, X, Y, c - .06, watts, .45, SOFT, 'AREA')

def build(kit):
    global K, DOME, CAN
    K = kit; FU.K = kit; DOME = CAN = None
    fan('fan_family', 28.5, 35, 12.5, 9.0, 'Ceiling fan with lights, bronze, family room', 'family', 'bronze_dark', 'wood_dark', 900)
    fan('fan_primary', 45.3, 38.3, 9.5, 8.55, 'Ceiling fan with lights, primary bedroom', 'primary', 'nickel', 'trim_white', 480)
    b3 = fan('fan_bed3', 6.5, 26.8, 8, 7.3, 'Ceiling fan with lights, Bedroom 3 (position approximate)', 'bed3', 'nickel', 'trim_white', 420, spin=.5)
    f = K.link(b3.copy()); f.name = 'fan_bed4'; f.location = (6.9, 40.6, 0); K.tag(f, 'lights', 'Ceiling fan with lights, Bedroom 4 (position approximate)', 'ceil', room='bed4'); src('fan_bed4', 6.9, 40.6, 6.25, 420, .3)
    chandelier('chandelier_dining', 26, 6.8, 11, 5.95, 'Dining room chandelier, bronze, five arms', 'dining', 'bronze_dark', 420)
    chandelier('chandelier_foyer', 35.85, 8.6, 12.5, 7.0, 'Foyer chandelier, brass, five arms', 'foyer', 'brass', 420, chain=False)
    pendant()
    vanity_bar('vanity_light_bath3', 40.35, 29.2, 7.05, 0, 4, 2.4, 'Bath 3 light bar', 'bath3', 190)
    vanity_bar('vanity_light_bath4', 19.4, 36.9, 7.05, -PI / 2, 4, 2.2, 'Bath 4 light bar', 'bath4', 190)
    vanity_bar('vanity_light_tub', 59, 32.3, 7.05, -PI / 2, 4, 2.4, 'Primary tub bath light bar', 'tubbathB', 190)
    vanity_bar('vanity_light_shower', 54.58, 50.9, 7.05, 0, 5, 2.05, 'Primary shower bath light bar', 'showerA', 190)
    ap = ' (position approximate)'
    for n, x, y, ch, lab, room, w in (('flush_hall', 16.9, 30.9, 8, 'Flush ceiling light, south wing hall', 'hall', 110), ('flush_vestibule', 14.2, 33.9, 8, 'Flush ceiling light, vestibule', 'hall2', 70), ('flush_laundry', 16.5, 25.2, 8, 'Flush ceiling light, laundry', 'laundry', 170), ('flush_wic', 55.9, 39.6, 8, 'Flush ceiling light, walk-in closet', 'wic', 190),
                                      ('flush_closet3', 6.5, 19.3, 8, 'Flush ceiling light, Bedroom 3 closet', 'closet3', 60), ('flush_closet4', 5.5, 33.7, 8, 'Flush ceiling light, Bedroom 4 closet', 'closets', 50), ('flush_hallcl', 39.6, 21.4, 8, 'Flush ceiling light, hall closet', 'hallcl', 60), ('flush_garage', 9.8, 10.6, 9, 'Ceiling light, garage', 'garage', 850)): flush(n, x, y, ch, lab + ap, room, w)
    for i, (x, y) in enumerate(((22.6, 31.4), (28.5, 31.4), (34.5, 31.4), (34.5, 25))): can(f'can_{i}', x, y, 12.5, 'Recessed can light' + ap, 'family' if y > 29.2 else 'gallery', 170)
    can('can_tub', 56, 27.6, 8, 'Recessed can light, primary tub bath' + ap, 'tubbathA', 60); can('can_shower', 57.5, 48.9, 8, 'Recessed can light, primary shower bath' + ap, 'showerA', 60)
    for n, x, y, z, k in FU.LAMPS if '--staged' in sys.argv else (): src(n, x, y, z, 95 * k * (5 if n[:3] == 'Bed' else 3.5 if n[:3] == 'Liv' else 1), .12, WARM)
    for n, x, y in (('wcshower', 51.5, 49.5), ('wctub', 50.3, 26.7)): src('bulb ' + n, x, y, 7.45, 70, .12, SOFT)      # bare bulbs, built in baths.py
    # range hood task light under the microwave
    src('range task light', 21.2, 22.55, 4.55, 14, .5, SOFT, 'AREA')
    # outside: coach lanterns either side of the garage door, portico, lanai fan, pool and spa
    for i, x in enumerate((0, 19.9)): src(f'coach {i}', x, -4.7, 7.6, 330, .15, WARM)
    src('lanai fan', 27.8, 52.2, 7.0, 260, .25); src('lanai flush', 21, 52.1, 7.9, 90, .25)
    src('pool light', 34.6, 66, -1.9, 420, .35, '#bfeaff'); src('spa light', 43.3, 70.7, -1.3, 90, .25, '#bfeaff')
