"""Hidden systems as routes for the viewer's x-ray: pipes, wires, ducts, flue, trusses.   python3 tools/v2/parts/routes.py [--check]
Writes tools/v2/data/routes.json, then walks every route and prints each stretch that leaves the walls, the attic or the ground.

Water and wiring were drawn by hand and are kept from the file as they are. Everything else is made here from the rooms and the roof (roof.py), so it moves
when they move. All of it is an estimate except what a label says was seen.
Record: g group, l label, p [[X, Y, h]...] or box [x0, x1, y0, y1, h0, h1], and if not the group's default: c component, r radius, col color."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kit as K
from parts import roof as RF, shell as S
FILE = os.path.join(K.V2, 'data', 'routes.json'); HAND = ('plumb', 'elec')
D = -1.3                                          # drains under the slab
ATTIC = 14.7                                      # over the 14 ft great room ceiling
E_ = ' (route estimated)'

def make():
    R = []
    def t(g, c, l, r, p, col=None): R.append({k: v for k, v in dict(g=g, c=c, l=l, r=r, p=p, col=col).items() if v is not None})
    def b(g, c, l, x0, x1, y0, y1, h0, h1, col=None): R.append({k: v for k, v in dict(g=g, c=c, l=l, box=[x0, x1, y0, y1, h0, h1], col=col).items() if v is not None})
    # ---- drains and vents
    t('drain', 'dwv', 'Main building drain under the slab' + E_, .19, [[34.3, 31.5, D], [34.3, -3, D]]); t('drain', 'dwv', 'Sewer lateral to the street (owner maintained; route estimated)', .19, [[34.3, -3, D], [34.3, -30, D - 1]])
    t('drain', 'dwv', 'Cleanout: white cap in the front bed (location estimated)', .19, [[34.3, -.6, D], [28.3, -.6, D], [28.3, -.6, -.3]])
    t('drain', 'dwv', 'North branch: primary baths and Bath 3 (estimated)', .15, [[57, 49.5, D], [57, 27.3, D], [34.3, 27.3, D]]); t('drain', 'dwv', 'South branch: Bath 4, laundry, kitchen (estimated)', .15, [[18.4, 43.7, D], [18.4, 31.5, D], [34.3, 31.5, D]])
    for x, y, h, tx, ty in ((24.7, 27.5, 1.4, 24.7, 31.5), (18.4, 22.8, 3, 18.4, 31.5), (18.7, 27.6, 1.4, 18.4, 31.5), (40.3, 28.3, 1.4, 40.3, 27.3), (43.5, 28.3, 0, 43.5, 27.3), (45.9, 27, 0, 45.9, 27.3), (18.4, 36.9, 1.4, 18.4, 36.9), (18.5, 39.8, 0, 18.4, 39.8),
                            (18.2, 43.7, 0, 18.4, 43.7), (58, 32.3, 1.4, 57, 32.3), (56.35, 27, 0, 57, 27.3), (54.58, 50.2, 1.4, 57, 49.5), (57.6, 48.7, 0, 57, 48.7), (52.3, 49.9, 0, 57, 49.5), (48.7, 26.05, 0, 48.7, 27.3)): t('drain', 'dwv', 'Fixture drain (estimated)', .09, [[x, y, h], [x, y, D], [tx, y, D], [tx, ty, D]])
    # vents: risers inside walls, joined in the attic into the three pipes that show on the roof (exterior.PIPES)
    from parts.exterior import PIPES
    a, n, w = PIPES; V = '#cbb8ff'; top = lambda q: RF.roof_h(*q) + .9
    for q, nm in ((a, 'south wing'), (n, 'north side'), (w, 'primary shower bath')): t('drain', 'dwv', f'Vent pipe through the roof, {nm} (place on the roof seen, the rest estimated)', .07, [[*q, 9.7], [*q, top(q)]], V)
    for x, y, h, q, nm in ((19.75, 41, 9.7, a, 'Bath 4'), (19.9, 24.6, 9.7, a, 'Laundry'), (19.9, 27.7, 9.7, a, 'Kitchen'), (44.2, 29.6, 9.9, n, 'Bath 3'), (59.1, 30.6, 9.0, n, 'Primary tub bath'), (55.3, 51.2, 9.7, w, 'Primary shower bath')):
        t('drain', 'dwv', f'Vent stack in the wall: {nm} (estimated)', .07, [[x, y, D], [x, y, h], [q[0], y, h], [q[0], q[1], h]], V)
    # ---- air
    h = 'hvac'; d = 'duct'; tr = 'Supply trunk (ductboard, route estimated)'; Z = ATTIC
    b(h, d, 'Supply plenum rising into the attic', 10.9, 12.5, 15.2, 16.8, 6.6, 11.2); b(h, d, tr, 11, 12.6, 15.2, 29.3, 11.2, 12.2); b(h, d, tr, 11, 17, 27.9, 29.3, 11.2, 12.2)
    b(h, d, tr, 17, 18.4, 27.9, 29.3, 11.2, Z + 1); b(h, d, tr, 18.4, 41, 27.9, 29.3, Z, Z + 1); b(h, d, tr, 39.6, 41, 27.9, 29.3, 9.4, Z); b(h, d, tr, 41, 57, 27.9, 29.3, 9.4, 10.4); b(h, d, 'Front supply trunk' + E_, 34, 35.4, 9, 27.9, Z, Z + 1)
    # flex branches: from a trunk, over the ceilings, down to the grille; wall grilles are fed from inside the wall above them
    SW, HI, NO, FT = (11.8, 11.7), (30, Z + .5), (48, 9.9), (34.7, Z + .5)          # south wing, over the great room, north, front
    def flex(nm, pts): t(h, d, f'Flex branch to {nm} register' + E_, .32, pts)
    c = lambda x, y: S.ceiling(x, y)
    flex('Dining', [[34, 10.5, Z + .5], [27.6, 10.5, Z - .2], [27.6, 12.9, Z - .4], [27.6, 12.9, 9.5]]); flex('Living', [[35.4, 10.5, Z + .5], [40.5, 12.9, Z], [48, 12.9, 12.2], [48, 12.9, 9.5]])
    flex('Kitchen', [[24.5, 27.9, Z + .5], [24.5, 25, Z + .5], [19.9, 20.2, Z - .3], [19.9, 20.2, 9.4]]); flex('Family room, south wall', [[21, 29.3, Z + .5], [19.4, 31, Z], [19.4, 36.6, 12.5], [19.7, 36.6, 8.7]])
    flex('Primary bedroom', [[44, 29.3, 9.9], [44, 31.5, 10.4], [48.9, 34, 10.4], [48.9, 42.6, 10.4], [48.9, 42.6, 9.6]])
    flex('Bedroom 2', [[51.5, 27.9, 9.9], [51.5, 24.3, 10.4], [51.5, 23.5, 11.1], [51.5, 15.6, 11.1], [51.5, 15.6, 10.0]])
    flex('Bath 3', [[43, 27.9, 9.7], [43, 26.2, 9.2], [43, 26.2, 8.1]]); flex('Primary tub bath', [[55.6, 28.9, 9.5], [55.6, 28.9, 8.1]]); flex('Walk-in closet', [[56, 29.3, 9.6], [55.9, 36.6, 9.2], [55.9, 36.6, 8.1]]); flex('Primary shower bath', [[54.4, 29.3, 9.6], [54.4, 48.3, 9.2], [54.7, 48.3, 8.1]])
    flex('Laundry', [[12.6, 26.8, 11.7], [15.2, 26.8, 10.5], [15.2, 26.8, 8.1]]); flex('Bedroom 3', [[11, 23.6, 11.7], [5, 23.6, 9.6], [2.6, 23.6, 8.9], [2.6, 23.6, 8.1]]); flex('Bedroom 4', [[11.8, 29.3, 11.7], [9, 40, 10.6], [2.6, 44, 8.9], [2.6, 44, 8.1]]); flex('Bath 4', [[12.4, 29.3, 11.7], [15.6, 33, 10.5], [15.6, 40, 9.5], [15.6, 40, 8.1]])
    t(h, d, 'Return duct to the air handler platform' + E_, .6, [[14.75, 31, 8.1], [14.75, 31, 9.7], [9.4, 31, 9.7], [9.4, 16, 9.7], [9.4, 16, .8], [10.4, 16, .8]], '#4f8fb8')
    t(h, 'cond', 'Refrigerant line set from the condenser to the air handler' + E_, .07, [[3.5, 49.2, 1.5], [3.5, 46.7, 1.5], [3.5, 46.7, 9.6], [3.5, 16, 9.6], [10.6, 16, 9.6], [10.6, 16, 6.4]], '#ff9d5c'); t(h, 'ah', 'Condensate drain to the outside' + E_, .04, [[10.7, 15.2, 2], [10.7, 15.2, .6], [.3, 15.2, .6], [-1, 15.2, .6]], '#e8f4ff')
    # ---- fire
    from parts.exterior import CHX, CHY, CHT, CHW, CHD
    b('fire', 'firebox', 'See-through firebox', 36.5, 38.5, 37.4, 41.4, .35, 3.9); t('fire', 'flue', 'Flue: about 13 in. outside diameter, straight up (estimated)', .54, [[CHX, CHY, 3.9], [CHX, CHY, CHT + .4]])
    b('fire', 'chase', 'Sheet-metal chase cover', CHX - CHW / 2 - .1, CHX + CHW / 2 + .1, CHY - CHD / 2 - .1, CHY + CHD / 2 + .1, CHT, CHT + .1, '#ffd0a8')
    # ---- structure
    N = len(K.ENV)
    for i, p in enumerate(K.ENV):
        q = K.ENV[(i + 1) % N]; high = max(p[1], q[1]) <= 5.1 and max(p[0], q[0]) > 21 and min(p[0], q[0]) > 19 and max(p[0], q[0]) < 57 and abs(p[1] - q[1]) + (p[0] < 40) > 0
        z = 10.7 if high or (p[1] == q[1] == 0) else 8.66
        t('struct', 'block', 'Reinforced tie beam on top of the block wall (estimated)', .32, [[*p, z], [*q, z]]); t('struct', 'slab', 'Thickened slab edge / footing (estimated)', .45, [[*p, -.95], [*q, -.95]], '#b9896a')
    trusses(t)
    # ---- pool
    def pl(l, p, c='poolpipe', r=.1, col=None): t('poolp', c, l, r, p, col)
    pl('Skimmer suction to the pump (estimated)', [[24.7, 63.9, -.4], [24.7, 63.9, -1], [24.7, 60.4, -1], [12.4, 60.4, -1], [12.4, 52, -1], [8.8, 51.8, -1], [8.8, 51.8, .6]]); pl('Main drain suction (estimated)', [[28, 68.4, -5.4], [28, 75.4, -5.4], [28, 75.4, -1.3], [12, 75.4, -1.3], [12, 52.4, -1.3], [7.8, 51.8, -1.3], [7.8, 51.8, .6]])
    pl('Heated return loop to the wall returns (estimated)', [[.75, 50.5, -.4], [.75, 50.5, -1], [.75, 55.4, -1], [14.4, 55.4, -1], [14.4, 59.8, -1], [39, 59.8, -1], [39, 63.6, -1.4]]); pl('Spa return and jets line (estimated)', [[14.4, 59.8, -1.15], [48.4, 59.8, -1.15], [48.4, 70.7, -1.15], [46, 70.7, -1.5]])
    pl('Filter to heater', [[7.2, 49.5, 0], [7.2, 48.4, 0], [.7, 48.4, 0], [.7, 50.1, 0]]); pl('Gas line from the propane tank to the pool heater' + E_, [[-.95, 26.4, 1.4], [-.95, 26.4, -1.2], [-2.6, 27.2, -1.2], [-2.6, 50.9, -1.2], [-1.6, 50.9, -1.2], [-1.6, 50.9, .4]], 'propane', .06, '#ffe14d')
    return R

def trusses(t):
    """Trusses every 2 ft, front to back: the top chord follows the roof, the bottom chord the ceilings, with a few webs. Skylights and the chase are framed round."""
    gaps = [(x - RF.SKYW / 2 - .15, x + RF.SKYW / 2 + .15, y - 6.2, y + 2.2) for x, y in RF.SKY] + [(36.0, 38.7, 37.5, 40.9)]; st = .5
    lab = 'Roof trusses at 24 in. (schematic layout)'
    def line(P):                                   # drop points that lie on a straight run
        o = P[:1]
        for i in range(1, len(P) - 1):
            a, b, c = o[-1], P[i], P[i + 1]
            if abs((b[2] - a[2]) * (c[1] - b[1]) - (c[2] - b[2]) * (b[1] - a[1])) > 1e-3: o.append(b)
        return [[round(v, 2) for v in p] for p in o + P[-1:]]
    for k in range(29):
        X = .5 + 2 * k; ys = [y for y in (i * st - 1.5 for i in range(119)) if RF.roof_h(X, y) is not None]; run = []; runs = []
        for y in ys:
            if any(a < X < b and c < y < d for a, b, c, d in gaps):
                if len(run) > 3: runs.append(run)
                run = []
            else: run.append(y)
        if len(run) > 3: runs.append(run)
        for r in runs:
            top = [[X, y, RF.roof_h(X, y) - .2] for y in r]; low = []
            for y in r:
                c = [v for v in (S.ceiling(X + dx, y + dy) if K.inside(X + dx, y + dy) else None for dx in (0, .3, -.3) for dy in (0, .5, -.5)) if v]; low.append(max(c) + .15 if c else None)
            known = [i for i, v in enumerate(low) if v is not None]
            if not known: continue
            low = [v if v is not None else low[min(known, key=lambda j: abs(j - i))] for i, v in enumerate(low)]; low = [min(v, q[2] - .05) for v, q in zip(low, top)]
            bot = [[X, y, z] for y, z in zip(r, low)]; t('struct', 'truss', lab, .06, line(top)); t('struct', 'truss', lab, .06, line(bot)); up = False
            for i in range(0, len(r) - 10, 10):
                a, b = (bot[i], top[i + 10]) if up else (top[i], bot[i + 10]); up = not up
                if top[i + 5][2] - bot[i + 5][2] > 1.5 and all(top[j][2] - .1 > a[2] + (b[2] - a[2]) * (j - i) / 10 > bot[j][2] - .1 for j in range(i + 1, i + 10)): t('struct', 'truss', lab, .04, [[round(v, 2) for v in a], [round(v, 2) for v in b]])

# ---------- check ----------
def near_wall(x, y, r=.12): return any(S._base(x + r * math.cos(a * math.pi / 4), y + r * math.sin(a * math.pi / 4)) in ('wall', 'out') for a in range(8))
def where(x, y, z, r):
    """None if hidden, else what is wrong with this point of a route of radius r."""
    if z < 0: return None
    b = S._base(x, y); h = RF.roof_h(x, y)
    if b == 'out' and z < 8.4: return None if near_wall(x, y, .9) else 'outside'
    if h is None or z > h - r - .04: return 'through the roof'
    if b in ('wall', 'out'): return None
    c = S.ceiling(x, y)
    return f'in {b}' if c and z < c + min(r, .1) - .05 and not near_wall(x, y) else None
def check(R):
    n = 0
    for q in R:
        if q['g'] in ('poolp', 'fire'): continue
        r = q.get('r', .05); bad = []
        if 'box' in q: a, b, c, d, e, f = q['box']; P = [(x, y, z) for x in (a, (a + b) / 2, b) for y in (c, (c + d) / 2, d) for z in (e, f)]; L = None
        else:
            p = q['p']; P = []; s = 0; T = sum(math.dist(a, b) for a, b in zip(p, p[1:]))
            for a, b in zip(p, p[1:]):
                d = math.dist(a, b); m = max(1, int(d / .1))
                for k in range(m + 1):
                    if s + d * k / m < T - .7: P.append(tuple(a[j] + (b[j] - a[j]) * k / m for j in range(3)))      # the last bit comes out of the wall to a fixture
                s += d
        for v in P:
            w = where(*v, r)
            if w: bad.append((w, tuple(round(c, 1) for c in v)))
        if bad: n += 1; kinds = {}; [kinds.setdefault(w, []).append(v) for w, v in bad]; print(' ', q['l'][:78], {w: (len(v), v[0], v[-1]) for w, v in kinds.items()})
    print(f'routes: {len(R)} checked, {n} with a visible stretch')
if __name__ == '__main__':
    old = json.load(open(FILE)); R = [q for q in old if q['g'] in HAND] + make()
    if '--check' not in sys.argv: json.dump(R, open(FILE, 'w'), separators=(',', ':'), ensure_ascii=False)
    check(R)
