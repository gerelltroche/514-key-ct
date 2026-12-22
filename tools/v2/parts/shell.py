"""Interior shell: floors, walls per room, ceilings, plant shelf, skylight wells, baseboards, chair rail, slab.

How it works: the plan is cut into triangles along every line that matters (rooms, walls, openings, roof creases). Each triangle knows
which heights are AIR. Every surface is then the border between air and not-air, so the shell is watertight by construction, and
each face is painted for the room whose air it touches.

Other parts can use:
  from parts.shell import holes, wall_faces, ceiling
  holes()        -> every hole as dict(cut, d, c, a, b, h0, h1, arch, kind, ext, n, faces). Front windows are split as in the photos.
                    arch = spring height: the top is a half ellipse from (a, arch) over ((a+b)/2, h1) to (b, arch)
  wall_faces(k)  -> (low, high) plan coordinate of the two finished faces of the wall that cut k sits in
  ceiling(X, Y)  -> finished ceiling height at a plan point (tray and vaults included), or None inside a wall
"""
import math
import bpy, bmesh
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import kit as K
from parts import roof as RF

T = 0.4            # partition thickness
REV = 0.35         # drywall reveal depth outside the envelope line; exterior.py owns the rest of the 0.75 ft
INSET = 0.012      # exterior reveals sit this much inside the hole, so they never share a plane with the stucco reveal
BULL = 0.06
LEDGE = 8.5
SHELF_END = 36.69  # the shelf runs to the side of the chimney chase (kitchen3.jpg)
DOORS = ('door', 'sdoor', 'cdoor', 'xdoor', 'entry', 'gdoor', 'slider')
EXT = ('win', 'obs', 'block', 'xdoor', 'entry', 'gdoor', 'slider')
# Skylight wells: (x0, x1, y0, y1) of the slot at the ceiling, and (g0, g1) of the glass in the roof. skylights.jpg, kitchen3.jpg: narrow slots about 4:1,
# their short ends flared up to a much shorter glass. Slot length and place are scaled from the photos (about +-0.7 ft); the glass is roof.py's SKY.
WELLS = [(x - RF.SKYW / 2, x + RF.SKYW / 2, y - 6.1, y + 2.1) for x, y in RF.SKY]
GLASS = (RF.SKY[0][1] - RF.SKYL / 2, RF.SKY[0][1] + RF.SKYL / 2)
FOYER = (5, 10.7, 12.2, 11.0)     # foyer ceiling: across the front wall just above the transom (foyer.jpg), rising a little to the opening at the gallery
STUB = (54.4, 54.6, 24.2, 27.72)  # wall the garden tub's right end stands against (tubbath.jpg); its thickness is a guess
ENV = [tuple(p) for p in K.ENV]
R = K.ROOMS

def _octagon(x0, x1, y0, y1, c):
    return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]
TRAY = [(_octagon(39.9, 50.5, 32, 44.5, 2.3), 9.0), (_octagon(40.35, 50.05, 32.45, 44.05, 2.1), 9.5)]   # each step up; border is 8.5, level with the bay

PATCH = [dict(p) for p in K.H['patches']] + [dict(pts=[[13.9, 35.0], [16.42, 35.0], [16.42, 35.12], [14, 37.3], [13.9, 37.3]], fl='tile', room='hall2'),
    dict(pts=[[55.7, 24.2], [59, 24.2], [59, 24.6], [55.7, 24.6]], fl='tile', room='tubbathA'),
    dict(pts=[[19.6, -2], [19.9, -2], [19.9, 1.2], [19.6, 1.2]], fl='concrete', room='garage')]

_in = K.inside
def _seg(s):
    p, q = Vector(s['p']), Vector(s['q']); L = (q - p).length; u = (q - p) / L; return p, q, L, u, Vector((-u.y, u.x))
def _seg_poly(s, a, b, w=T / 2):
    p, q, L, u, n = _seg(s); return [tuple(p + u * t + n * o) for t, o in ((a, -w), (b, -w), (b, w), (a, w))]
def _seg_ext(s):
    L = _seg(s)[2]; return (-.37 if s['p'] == [50.3, 46.2] else -.083, L + (.1 if s['q'] == [43.7, 12.5] else .083))
SEGP = [_seg_poly(s, *_seg_ext(s)) for s in K.SEGS]

# ---------- walls between rooms that touch or nearly touch ----------
def _strips():
    out = []; rs = list(R.values())
    for a in rs:
        for b in rs:
            if a is b: continue
            for ax in 'xy':
                o = 'y' if ax == 'x' else 'x'; g = b[ax + '0'] - a[ax + '1']; lo, hi = max(a[o + '0'], b[o + '0']), min(a[o + '1'], b[o + '1'])
                if -.12 < g < .35 and hi - lo > .3:
                    m = (b[ax + '0'] + a[ax + '1']) / 2; e = T / 2 if g >= 0 else 0
                    if (a['id'], b['id']) == ('hall', 'family'): m = 19.9        # keeps the family room's south wall in one plane
                    w = (m - T / 2, m + T / 2, lo - e, hi + e)
                    out.append((ax, m, w if ax == 'x' else (w[2], w[3], w[0], w[1])))
    return out
STRIPS = _strips() + [('x', 32.2, (32.0, 32.4, 12.4, 13.4))]     # the nook wall carried to the foyer corner

def _zone0(X, Y):
    """Room at a point ignoring partitions thinner than the drawing: patches first, then room rectangles."""
    for p in PATCH:
        if p['room'] == 'foyer' or not _in(X, Y, p['pts']): continue      # the foyer patch is only a change of floor inside the living room
        if p['room'] == 'foyer2' and Y < 12.4: continue
        return p['room']
    for r in R.values():
        if r['x0'] < X < r['x1'] and r['y0'] < Y < r['y1']: return r['id']
    return None
def _env_fill(X, Y):
    """The rooms were drawn up to 0.3 ft short of the outside walls: carry them to the envelope line."""
    n = len(ENV)
    for i in range(n):
        p, q = ENV[i], ENV[(i + 1) % n]; ex, ey = q[0] - p[0], q[1] - p[1]; L = math.hypot(ex, ey); ux, uy = ex / L, ey / L
        t = (X - p[0]) * ux + (Y - p[1]) * uy; d = (X - p[0]) * -uy + (Y - p[1]) * ux
        if 0 <= t <= L and abs(d) < .35:
            s = 1 if d > 0 else -1; z = _zone0(X - s * uy * .37, Y + s * ux * .37)
            if z: return z
    return None
def _base(X, Y):
    """'wall', a room id, or 'out'. Openings are not applied here."""
    if not _in(X, Y, ENV): return 'out'
    if any(_in(X, Y, q) for q in SEGP): return 'wall'
    if STUB[0] < X < STUB[1] and STUB[2] < Y < STUB[3]: return 'wall'
    for ax, m, (x0, x1, y0, y1) in STRIPS:
        if x0 < X < x1 and y0 < Y < y1:
            a, b = ((_zone0(m - .3, Y), _zone0(m + .3, Y)) if ax == 'x' else (_zone0(X, m - .3), _zone0(X, m + .3)))
            if a != b or a is None or m == 32.2 and Y < 13.4: return 'wall'
            return a
    return _zone0(X, Y) or _env_fill(X, Y) or 'wall'

# ---------- openings ----------
def wall_faces(k):
    """Finished faces of the wall a cut is in (exterior: envelope line and the outside of the block)."""
    c = k['c']
    if (k['d'], c, k['k']) in _FACE: return _FACE[k['d'], c, k['k']]
    if c == 37.5 and k['k'] == 'door': return (36.9, 37.3)
    m = (k['a'] + k['b']) / 2; at = lambda v: _base(m, v) if k['d'] == 'X' else _base(v, m)
    if k['k'] in EXT: return (c - .75, c) if at(c - .1) == 'out' else (c, c + .75)
    pts = [i * .01 - .9 for i in range(181)]; solid = [at(c + p + .003) == 'wall' for p in pts]
    if not any(solid): return (c - T / 2, c + T / 2)
    j = min((i for i, s in enumerate(solid) if s), key=lambda i: abs(pts[i])); lo = hi = j
    while lo > 0 and solid[lo - 1]: lo -= 1
    while hi < 180 and solid[hi + 1]: hi += 1
    return (round(c + pts[lo] + .003, 2), round(c + pts[hi] + .013, 2))
# stubs under 0.3 ft at the ends of wide openings are drawing noise
_FIX = {('X', 17.3): (13.3, 19.7), ('X', 29.1, 'open'): (20.1, 36.9), ('Y', 36.9): (12.4, 18.1), ('X', 32.75): (13.3, 16.9), ('X', 30.2): (51, 59), ('X', 46.3, 'open'): (38.1, 46.3), ('Y', 20.1): (29.3, 32.4), ('Y', 32.1): (5, 12.4), ('Y', 39.35): (5, 12.4)}
_FACE = {('X', 29.1, 'open'): (28.9, 29.42)}
# cuts that only undo the overlap of room rectangles: the angled walls and floor patches already describe those spots
_MOOT = {('Y', 11.3), ('Y', 42), ('X', 18.3), ('X', 13.4), ('Y', 52.55), ('X', 35), ('Y', 13.9), ('Y', 38.7)}
_H = None
def holes():
    global _H
    if _H is not None: return _H
    _H = []
    for k in K.CUTS:
        if k['k'] == 'open' and ((k['d'], k['c']) in _MOOT or (k['d'], k['c'], k['a']) == ('Y', 53.5, 27.2)): continue
        a, b = _FIX.get((k['d'], k['c'], k['k'])) or _FIX.get((k['d'], k['c'])) or (k['a'], k['b'])
        h = dict(cut=k, d=k['d'], c=k['c'], a=a, b=b, h0=k['h0'], h1=k['h1'], arch=None, kind=k['k'], ext=k['k'] in EXT, n=k.get('n', ''), faces=wall_faces(k))
        add = lambda **o: _H.append({**h, **o})
        if k['k'] == 'entry': add(arch=k['arch'])
        elif k.get('arch') and a < 30: add(h1=round(k['arch'] - k['gap'], 3)); add(h0=k['arch'], arch=k['arch'])
        elif k.get('arch'):                                     # living.jpg: two narrow side windows, a wide one, half-round over the wide one only
            t = round(k['arch'] - k['gap'], 3); m = (a + b) / 2
            add(b=a + 1.5, h1=t); add(a=b - 1.5, h1=t); add(a=m - 2.1, b=m + 2.1, h1=t); add(a=m - 2.1, b=m + 2.1, h0=k['arch'], arch=k['arch'])
        else: add()
        if k['c'] == 37.5 and k['k'] == 'door': add(a=max(a - .35, 30.2) if a > 30 else a - .35, b=b + .35, h1=7.3, kind='recess', faces=(37.3, 38.1))
    return _H

def _cells_of_holes():
    """Plan polygons of every hole: dict(poly, lo, hi = number or plane, h, kind, ext, far = outer edge line)."""
    out = []
    for h in holes():
        f0, f1 = h['faces']; X = h['d'] == 'X'; e = INSET if h['ext'] else 0; far = None
        a, b, lo, hi = h['a'] + e, h['b'] - e, h['h0'] + (e if h['h0'] else 0), h['h1'] - e
        if h['ext']: s = -1 if f0 < h['c'] - .1 else 1; far = h['c'] + s * REV; f0, f1 = sorted((h['c'], far))
        elif h['kind'] in ('open', 'fire'): f0, f1 = f0 - .02, f1 + .02
        pt = (lambda u, v: (u, v)) if X else (lambda u, v: (v, u))
        def mk(u0, u1, top): out.append(dict(poly=[pt(u0, f0), pt(u1, f0), pt(u1, f1), pt(u0, f1)], lo=lo, hi=top, h=h, kind=h['kind'], ext=h['ext'], far=(pt(-99, far), pt(99, far)) if h['ext'] else None))
        if h['arch'] is None: mk(a, b, hi); continue
        n = 20; m, rx, sp = (a + b) / 2, (b - a) / 2, h['arch'] + (e if h['h0'] else 0)
        P = [(m - rx * math.cos(math.pi * i / n), sp + (hi - sp) * math.sin(math.pi * i / n)) for i in range(n + 1)]
        for (u0, z0), (u1, z1) in zip(P, P[1:]):
            g = (z1 - z0) / (u1 - u0); mk(u0, u1, (g, 0, z0 - g * u0) if X else (0, g, z0 - g * u0))
    for w in K.H['envWin']:
        i = next(i for i, p in enumerate(ENV) if math.dist(p, w['p']) < .2); p, q = Vector(ENV[i]), Vector(ENV[(i + 1) % len(ENV)]); u = (q - p).normalized(); n = Vector((-u.y, u.x))
        if _in(*((p + q) / 2 + n * .2)): n = -n
        a, b = w['a'] + INSET, w['b'] - INSET
        out.append(dict(poly=[tuple(p + u * a), tuple(p + u * b), tuple(p + u * b + n * REV), tuple(p + u * a + n * REV)], lo=w['h0'] + INSET, hi=w['h1'] - INSET, h=dict(kind='win', n=w['n'], c=None), kind='win', ext=True, far=(tuple(p + n * REV - u * 9), tuple(p + n * REV + u * 9))))
    for s in K.SEGS:
        if s.get('door'): out.append(dict(poly=_seg_poly(s, *s['door']), lo=0, hi=6.8, h=dict(kind='door', n=s['n'], c=None, seg=s), kind='door', ext=False, far=None, seg=True))
    return out
_HC = None
def _hole_cells():
    global _HC
    if _HC is None:
        _HC = _cells_of_holes()
        for h in _HC:
            xs, ys = zip(*h['poly']); h['bb'] = (min(xs), max(xs), min(ys), max(ys)); cx, cy = sum(xs) / 4, sum(ys) / 4; around = []
            for r in (.35, .75, 1.1):
                for i in range(16):
                    z = _base(cx + r * math.cos(i * math.pi / 8), cy + r * math.sin(i * math.pi / 8))
                    if z not in ('wall', 'out') and z not in around: around.append(z)
            h['rooms'] = around; h['room'] = next((z for z in around if R[z]['floor'] == 'tile'), around[0] if around else None)
    return _HC
def _hole_at(X, Y): return [h for h in _hole_cells() if h['bb'][0] < X < h['bb'][1] and h['bb'][2] < Y < h['bb'][3] and _in(X, Y, h['poly'])]

# ---------- ceilings ----------
def _foyer_h(X, Y): a, z0, b, z1 = FOYER; return min(z1, z0 + (z1 - z0) * (Y - a) / (b - a))
def _ceil_of(room, X, Y):
    if room == 'primary':
        z = 8.5
        for poly, h in TRAY:
            if _in(X, Y, poly): z = h
        return z
    if room == 'foyer': return _foyer_h(X, Y)
    if room == 'foyer2': return 12.5                           # the great room vault starts at the gallery line
    return RF.ceil_h(X, Y, R[room]['ch'], room)
def _plane(f, X, Y, e=1e-4):
    z = f(X, Y); gx = (f(X + e, Y) - f(X - e, Y)) / (2 * e); gy = (f(X, Y + e) - f(X, Y - e)) / (2 * e)
    gx, gy = (0 if abs(v) < 1e-5 else v for v in (gx, gy)); return (gx, gy, z - gx * X - gy * Y)
def _well(X, Y):
    """Top of a skylight well over a plan point: 'open' under the glass, else the height function of a flared end; None outside the wells."""
    for a, b, c, d in WELLS:
        if a < X < b and c < Y < d:
            if GLASS[0] < Y < GLASS[1]: return 'open'
            y0, y1 = (c, GLASS[0]) if Y < GLASS[0] else (d, GLASS[1]); xm = (a + b) / 2; z0, z1 = RF.ceil_h(xm, y0, 12.5), RF.roof_h(xm, y1)
            return lambda x, y: z0 + (z1 - z0) * (y - y0) / (y1 - y0)
def _shelf(X, Y): return 36.9 < X and 18.5 < Y < SHELF_END and X < (39 if Y < 30.2 else 38.1)

def column(X, Y):
    """Air at a plan point: (kind, [interval...]); interval = dict(lo, hi plane, room, top, floor). kind: room | hole | wall | out"""
    b = _base(X, Y); iv = []; kind = b if b in ('wall', 'out') else 'room'; hs = []
    if kind != 'room':
        hs = _hole_at(X, Y)
        if b == 'wall' and any(_in(X, Y, q) for q in SEGP): hs = [h for h in hs if h.get('seg')]
        hs = [h for h in hs if h['ext'] == (b == 'out')]
    if kind == 'room':
        well = b == 'family' and _well(X, Y); fl = b; top = RF.roof_h if well == 'open' else well or (lambda x, y: _ceil_of(b, x, y))
        if b == 'living' and any(p['room'] == 'foyer' and _in(X, Y, p['pts']) for p in PATCH): fl = 'foyer'
        iv.append(dict(lo=0, hi=_plane(top, X, Y), room=b, top='open' if well == 'open' else 'ceil', floor=fl, bot='floor'))
    elif hs:
        kind = 'hole'
        for h in hs:
            hi, top = h['hi'], 'head'
            if h['kind'] == 'open':
                ch = 8.5 if 'bay' in h['rooms'] else 8 if 'primary' in h['rooms'] else max(R[r]['ch'] for r in h['rooms'])
                if h['h']['c'] in (32.1, 39.35) and h['h']['d'] == 'Y': hi, top = _plane(_foyer_h, X, Y), 'ceil'      # level with the foyer ceiling
                elif hi >= 12.5 or hi >= RF.ceil_h(X, Y, ch) - .01: hi, top = _plane(lambda x, y: RF.ceil_h(x, y, ch), X, Y), 'ceil'
            if not isinstance(hi, tuple): hi = (0, 0, hi)
            iv.append(dict(lo=h['lo'], hi=hi, room=h['room'], top=top, floor=h['room'], bot='floor' if h['lo'] == 0 else 'sill', hole=h))
    if _shelf(X, Y) and b != 'out':
        iv.append(dict(lo=LEDGE, hi=_plane(lambda x, y: RF.ceil_h(x, y, 12.5), X, Y), room='gallery' if Y < 29.2 else 'family', top='ceil', floor=None, bot='sill', shelf=True))
    return kind, iv
def _z(pl, p): return pl[0] * p[0] + pl[1] * p[1] + pl[2]
def ceiling(X, Y):
    k, iv = column(X, Y); return max(_z(i['hi'], (X, Y)) for i in iv) if iv else None

def _creases():
    """Pieces of the lines along which a ceiling really bends, found by testing every meeting line of two planes."""
    hr = RF.HEADROOM; P = [(a, b, c - hr) for a, b, c in RF.PLANES]; out = []
    work = [(lambda x, y: RF.ceil_h(x, y, 9), [(0, 0, 9)]), (lambda x, y: RF.ceil_h(x, y, 12.5) if x < 39.09 and y > 12.41 else None, [(0, 0, RF.GREAT_TOP), (0, 0, 11.0), RF.GREAT, (0, 0, 12.5)])]
    for rm, (pl, top) in RF.SLOPED.items():
        r = R[rm]; work.append((lambda x, y, rm=rm, r=r: RF.ceil_h(x, y, 99, rm) if r['x0'] - .5 < x < r['x1'] + .5 and r['y0'] - .5 < y < r['y1'] + .5 else None, [pl, (0, 0, top)]))
    for fn, extra in work:
        Q = P + extra
        for i in range(len(Q)):
            for j in range(i):
                a, b, c = (Q[i][k] - Q[j][k] for k in range(3)); n = math.hypot(a, b)
                if n < 1e-9: continue
                a, b, c = a / n, b / n, c / n; x0, y0 = -a * c, -b * c; dx, dy = -b, a; run = None
                def bend(t):
                    x, y = x0 + dx * t, y0 + dy * t
                    if not (-.2 < x < 59.2 and -2.2 < y < 52.1): return False
                    f = [fn(x + a * s, y + b * s) for s in (.02, -.02, 0)]
                    return None not in f and abs(f[0] + f[1] - 2 * f[2]) > .001
                for t in range(-900, 901):
                    t *= .1; g = bend(t)
                    if g and run is None: run = t
                    if not g and run is not None: out.append(tuple((x0 + dx * s, y0 + dy * s) for s in (run - .12, t + .02))); run = None
    return out

# ---------- plan arrangement ----------
def arrangement(grid=0):
    """Triangles of the plan. grid > 0 also cuts it along lines that far apart (wall tops need short cells)."""
    pts, eds = [], []
    def poly(q, closed=True):
        i0 = len(pts); pts.extend(Vector((float(a), float(b))) for a, b in q); n = len(q)
        eds.extend((i0 + i, i0 + (i + 1) % n) for i in range(n if closed else n - 1))
    rect = lambda x0, x1, y0, y1: poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    poly(ENV)
    for s in STRIPS: rect(*s[2])
    for r in R.values():                                        # sides carried 0.35 ft past the corners so they meet the envelope squarely
        for x in (r['x0'], r['x1']): poly([(x, r['y0'] - .35), (x, r['y1'] + .35)], False)
        for y in (r['y0'], r['y1']): poly([(r['x0'] - .35, y), (r['x1'] + .35, y)], False)
    for q in [p['pts'] for p in PATCH] + SEGP + [h['poly'] for h in _hole_cells()] + [q for q, _ in TRAY]: poly(q)
    for a, b, c, d in WELLS: rect(a, b, c, GLASS[0]); rect(a, b, *GLASS); rect(a, b, GLASS[1], d)
    rect(*STUB)
    rect(36.9, 39, 18.5, 30.2); rect(36.9, 38.1, 30.2, SHELF_END); poly([(36.8, 29.2), (39.1, 29.2)], False)
    for c in _creases(): poly(c, False)
    if grid:
        for i in range(int(63 / grid)): t = -2.93 + i * grid; poly([(t, -2.5), (t, 52.5)], False); poly([(-.5, t), (59.5, t)], False)
    v, e, f, *_ = delaunay_2d_cdt(pts, eds, [], 0, 1e-4); cells = []
    for t in f:
        c = (v[t[0]] + v[t[1]] + v[t[2]]) / 3; t = list(t)
        if (v[t[1]] - v[t[0]]).cross(v[t[2]] - v[t[0]]) < 0: t.reverse()
        k, iv = column(c.x, c.y); cells.append(dict(t=t, c=c, kind=k, iv=iv))
    return v, cells

def faces():
    """All surfaces as (points, kind, room, hole kind or None), kind: floor | wall | ceil. Points run anticlockwise seen from the air."""
    v, cells = arrangement(); out = []; emap = {}; runs = []; void = dict(kind='out', iv=[])
    for i, c in enumerate(cells):
        t = c['t']; P = [v[j] for j in t]
        for a, b in zip(t, t[1:] + t[:1]): emap[a, b] = i
        for n in c['iv']:
            hk = n['hole']['kind'] if 'hole' in n else None
            out.append(([(p.x, p.y, n['lo']) for p in P], 'floor' if n['bot'] == 'floor' else 'wall', n['floor'] or n['room'], hk))
            if n['top'] != 'open': out.append(([(p.x, p.y, _z(n['hi'], p)) for p in P][::-1], 'ceil' if n['top'] == 'ceil' else 'wall', n['room'], hk))
    at = lambda l, t: l[0] + (l[1] - l[0]) * t
    for (a, b), i in emap.items():
        A = cells[i]
        if not A['iv']: continue
        j = emap.get((b, a)); B = cells[j] if j is not None else void; pa, pb = v[a], v[b]
        lv = lambda c: [((n['lo'], n['lo']), (_z(n['hi'], pa), _z(n['hi'], pb)), n) for n in c['iv']]
        fa, fb = lv(A), lv(B); L = [q[k] for q in fa + fb for k in (0, 1)]; ts = {0., 1.}
        for x in range(len(L)):
            for y in range(x):
                d0, d1 = L[x][0] - L[y][0], L[x][1] - L[y][1]
                if d0 * d1 < 0 and abs(d0) > 1e-3 and abs(d1) > 1e-3: ts.add(d0 / (d0 - d1))
        ts = sorted(ts)
        for t0, t1 in zip(ts, ts[1:]):
            tm = (t0 + t1) / 2; S = sorted(L, key=lambda l: at(l, tm))
            for l0, l1 in zip(S, S[1:]):
                if at(l1, tm) - at(l0, tm) < 2e-3: continue
                z = (at(l0, tm) + at(l1, tm)) / 2; ina = next((q[2] for q in fa if at(q[0], tm) < z < at(q[1], tm)), None)
                if ina is None or any(at(q[0], tm) < z < at(q[1], tm) for q in fb): continue
                h = ina.get('hole'); m = (pa + pb) / 2
                if h and h['ext'] and B['kind'] == 'out':       # the outer end of a reveal stays open
                    f0, f1 = Vector(h['far'][0]), Vector(h['far'][1])
                    if abs((m - f0).cross((f1 - f0).normalized())) < 2e-3: continue
                p0, p1 = pa.lerp(pb, t0), pa.lerp(pb, t1)
                q = [(p1.x, p1.y, at(l0, t1)), (p0.x, p0.y, at(l0, t0)), (p0.x, p0.y, at(l1, t0)), (p1.x, p1.y, at(l1, t1))]
                same = B['kind'] == A['kind'] == 'room' and B['iv'][0]['room'] == ina['room'] and not ina.get('shelf') and z > at(fb[0][1], tm) - .001
                out.append((q, 'ceil' if same else 'wall', ina['room'], h['kind'] if h else None))
                if at(l0, tm) < .01 and not same: runs.append((tuple(p1), tuple(p0), ina['room'], h['kind'] if h else None))
    return v, cells, out, runs, emap

# ---------- mesh helpers ----------
def _emit(name, polys, mat):
    """polys: (points, normals). Builds an object with exact normals and feet-based UVs that run along the wall."""
    V, F, N, U, ix = [], [], [], [], {}
    for P, nn in polys:
        g = Vector((0, 0, 0))
        for i in range(len(P)): g += Vector(P[i]).cross(Vector(P[(i + 1) % len(P)]))
        if g.length < 1e-9: continue
        g.normalize(); f = []; h = Vector((-g.y, g.x, 0)); hor = h.length > .75
        if hor:
            h.normalize()
            if (h.x if abs(h.x) > abs(h.y) else h.y) < 0: h = -h
        for p, n in zip(P, nn):
            k = tuple(round(c, 4) for c in p)
            if k not in ix: ix[k] = len(V); V.append(p)
            if ix[k] in f: continue
            f.append(ix[k]); N.append(tuple(n)); U.append((p[0] * h.x + p[1] * h.y, p[2]) if hor else (p[0], p[1]))
        if len(f) < 3: del N[len(N) - len(f):], U[len(U) - len(f):]; continue
        F.append(f)
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(K.M(mat)); uv = me.uv_layers.new(name='UVMap')
    for i, u in enumerate(U): uv.data[i].uv = u
    me.shade_smooth(); me.normals_split_custom_set(N); me.update()
    return K.link(bpy.data.objects.new(name, me))

HK = [None, *DOORS, 'win', 'obs', 'block', 'open', 'fire', 'recess']
def _solid_mesh(F):
    """Weld, mend T-junctions, merge flat areas, round the drywall corners. Returns polys per (kind, room)."""
    import numpy as np
    V, grid, polys = [], {}, []
    def vid(p):
        c = [int(math.floor(x / .004)) for x in p]
        for i in (0, -1, 1):
            for j in (0, -1, 1):
                for k in (0, -1, 1):
                    for w in grid.get((c[0] + i, c[1] + j, c[2] + k), ()):
                        if math.dist(V[w], p) < .0012: return w
        V.append(p); grid.setdefault(tuple(c), []).append(len(V) - 1); return len(V) - 1
    for P, kind, room, hk in F:
        f = list(dict.fromkeys(vid(p) for p in P))
        if len(f) > 2: polys.append((f, kind, room, hk))
    A = np.array(V); done = {}
    def between(i, j):
        if (j, i) in done: return done[j, i][::-1]
        if (i, j) not in done:
            d = A[j] - A[i]; L = np.linalg.norm(d); u = d / L; r = A - A[i]; t = r @ u; e = np.linalg.norm(r - t[:, None] * u, axis=1)
            k = np.nonzero((e < .0012) & (t > .001) & (t < L - .001))[0]; done[i, j] = [int(x) for x in k[np.argsort(t[k])]]
        return done[i, j]
    keys = {}; bm = bmesh.new(); bv = [bm.verts.new(p) for p in V]; hkl = bm.faces.layers.int.new('hk'); ark = bm.faces.layers.int.new('round'); bad = 0
    for f, kind, room, hk in polys:
        g = []
        for a, b in zip(f, f[1:] + f[:1]): g += [a] + between(a, b)
        try: fc = bm.faces.new([bv[i] for i in dict.fromkeys(g)])
        except ValueError: bad += 1; continue
        fc.material_index = keys.setdefault((kind, room), len(keys)); fc[hkl] = HK.index(hk)
    names = {i: k for k, i in keys.items()}; bm.normal_update()
    # keep hole surfaces apart from room surfaces while merging, so doors and rounds stay addressable
    for f in bm.faces: f.material_index = f.material_index * 20 + f[hkl]
    bmesh.ops.dissolve_limit(bm, angle_limit=.002, use_dissolve_boundaries=False, verts=bm.verts, edges=bm.edges, delimit={'MATERIAL'})
    bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context='VERTS')
    for f in bm.faces: f.material_index //= 20
    bm.normal_update()
    print(f'   shell: {bad} faces dropped, {sum(len(e.link_faces) == 1 for e in bm.edges)} open edges (outer ends of outside openings and skylight tops), {sum(len(e.link_faces) > 2 for e in bm.edges)} edges shared by more than two')
    def pick(kinds, no):
        es = []
        for e in bm.edges:
            if len(e.link_faces) != 2 or e.calc_length() < .12: continue
            a, b = e.link_faces; ka, kb = names[a.material_index][0], names[b.material_index][0]
            if 'floor' in (ka, kb) or (ka == 'ceil') != (kb == 'ceil') or a.normal.angle(b.normal, 0) < math.radians(40): continue
            la = next(l for l in a.loops if l.edge == e); d = a.normal.cross(la.link_loop_next.vert.co - la.vert.co)     # points into face a
            if d.dot(b.normal) > -1e-6: continue                 # only corners that stick out into the room
            hs = {HK[a[hkl]], HK[b[hkl]]}
            if hs & set(no) or (kinds and not hs & set(kinds)): continue
            es.append(e)
        return es
    glass = ('win', 'obs')
    for w, kinds, no in ((.03, glass, DOORS), (BULL, None, DOORS + glass + ('fire', 'block'))):
        es = pick(kinds, no)
        r = bmesh.ops.bevel(bm, geom=es, offset=w, segments=4, profile=.5, affect='EDGES', clamp_overlap=False, material=-1)
        for f in r['faces']: f[ark] = 1
    bm.normal_update(); res = {}
    def loopn(f, x):
        """Flat faces stay flat; rounds run from one flat to the next; curved heads blend along the curve."""
        nz = abs(f.normal.z); curved = HK[f[hkl]] in ('win', 'entry') and .02 < nz < .99995
        if not f[ark] and not curved: return f.normal
        if f[ark]:
            fl = [g for g in x.link_faces if not g[ark] and g.normal.dot(f.normal) > .9]
            if fl: return max(fl, key=lambda g: g.calc_area()).normal
        s = Vector((0, 0, 0))
        for g in x.link_faces:
            if g[ark] == f[ark] and g.normal.dot(f.normal) > .8: s += g.normal
        return s.normalized() if s.length else f.normal
    for f in bm.faces:
        if f.calc_area() > 1e-8: res.setdefault(names[f.material_index], []).append(([tuple(x.co) for x in f.verts], [tuple(loopn(f, x)) for x in f.verts]))
    bm.free(); return res

# ---------- baseboard and chair rail ----------
BASE = [(.052, 0), (.052, .205), (.049, .222), (.040, .236), (.034, .25), (.031, .272), (.022, .292), (.013, .305), (.010, .32), (0, .32)]
RAIL = [(0, -.09), (.018, -.09), (.03, -.07), (.034, -.045), (.05, -.03), (.066, -.012), (.07, .008), (.064, .028), (.045, .042), (.036, .058), (.02, .072), (.012, .09), (0, .09)]
def _moulding(path, prof, z=0):
    """Open-backed moulding along a wall line, room side to the right of travel. The profile runs from the bottom up."""
    P = [Vector((p[0], p[1], 0)) for p in path]; n = len(P); dirs = [(P[i + 1] - P[i]).normalized() for i in range(n - 1)]; rows = []; out = []
    for i in range(n):
        d0, d1 = dirs[max(0, i - 1)], dirs[min(n - 2, i)]; r0, r1 = Vector((d0.y, -d0.x, 0)), Vector((d1.y, -d1.x, 0)); m = r0 + r1
        m = r0 if m.length < .1 else m.normalized(); s = 1 / max(.3, m.dot(r0)); rows.append([P[i] + m * (o * s) + Vector((0, 0, u + z)) for o, u in prof])
    pn = [Vector((b[1] - a[1], a[0] - b[0])).normalized() for a, b in zip(prof, prof[1:])]
    vn = lambda j, seg: sum((pn[k] for k in (j - 1, j) if 0 <= k < len(pn) and pn[k].dot(pn[seg]) > .76), Vector((0, 0))).normalized()   # hard where it turns more than 40 degrees
    for i in range(n - 1):
        r = Vector((dirs[i].y, -dirs[i].x, 0)); W = lambda w: tuple(r * w.x + Vector((0, 0, w.y)))
        for j in range(len(prof) - 1):
            a, b = W(vn(j, j)), W(vn(j + 1, j)); out.append(([tuple(rows[i][j]), tuple(rows[i + 1][j]), tuple(rows[i + 1][j + 1]), tuple(rows[i][j + 1])], [a, a, b, b]))
    for i, d in ((0, -dirs[0]), (n - 1, dirs[-1])):
        f = [tuple(p) for p in rows[i]] + ([tuple(P[i] + Vector((0, 0, prof[0][1] + z)))] if prof[0][0] else []); g = Vector((0, 0, 0))
        for p, q in zip(f, f[1:] + f[:1]): g += Vector(p).cross(Vector(q))
        out.append((f if g.dot(d) > 0 else f[::-1], [tuple(d)] * len(f)))
    return out
NOBASE = [(36, 40, 36.6, 42.2), (55.4, 59.1, 47.5, 51)]          # fireplace, shower
def _base_paths(runs):
    """Chains of wall line at the floor, per room, broken at doors with 0.27 ft kept clear for casings."""
    rk = lambda p: (round(p[0], 2), round(p[1], 2)); dk, segs, out = {}, {}, []
    for a, b, room, hk in runs:
        a, b = rk(a), rk(b)
        if hk in DOORS or hk == 'recess':
            for p in (a, b): dk[p] = 'recess' if 'recess' in (hk, dk.get(p)) else hk
        elif room not in ('garage', 'garage2', 'hallcl') and a != b: segs.setdefault(a, []).append((b, room))
    inc = {b for l in segs.values() for b, _ in l}
    for s in [p for p in segs if p not in inc] + [p for p in segs if p in dk] + list(segs):
        while segs.get(s):
            rm = segs[s][0][1]; p = s; path = [s]; own = {}      # runs on round open corners; the longest stretch names the room
            while segs.get(p):
                nx = next((q for q in segs[p] if q[1] == rm), segs[p][0])
                segs[p].remove(nx); rm = nx[1]; own[rm] = own.get(rm, 0) + math.dist(p, nx[0]); p = nx[0]; path.append(p)
                if p in dk or p == s: break
            rm = max(own, key=own.get)
            P = [Vector(q) for q in path]; i = 1
            while i < len(P) - 1:
                u, w = P[i] - P[i - 1], P[i + 1] - P[i]
                if u.length < .012 or (abs(u.normalized().cross(w.normalized())) < .02 and u.dot(w) > 0): P.pop(i)
                else: i += 1
            for e in (0, -1):
                k = dk.get(path[e])
                if k is None or len(P) < 2: continue
                clr = .05 if k in ('slider', 'recess') else .27; nb = P[1] if e == 0 else P[-2]; L = (nb - P[e]).length
                if L <= clr + .03: P.pop(e)
                else: P[e] = P[e] + (nb - P[e]) / L * clr
            if len(P) < 2: continue
            Q = [P[0]]                                          # turn outside corners in two steps, as trim is cut around rounded drywall
            for a, b, c in zip(P, P[1:], P[2:]):
                u, w = b - a, c - b; cr = u.normalized().cross(w.normalized())
                Q += [b - u.normalized() * BULL, b + w.normalized() * BULL] if cr > .6 and min(u.length, w.length) > .15 else [b]
            Q.append(P[-1]); cur = []
            for a, b in zip(Q, Q[1:]):
                n = max(1, int((b - a).length / .1)); i = 0
                ok = [not any(x0 < m.x < x1 and y0 < m.y < y1 for x0, x1, y0, y1 in NOBASE) for m in (a.lerp(b, (k + .5) / n) for k in range(n))]
                while i < n:
                    if not ok[i]:
                        if len(cur) > 1: out.append((rm, cur))
                        cur = []; i += 1; continue
                    k = i
                    while k < n and ok[k]: k += 1
                    cur = cur or [a.lerp(b, i / n)]; cur.append(a.lerp(b, k / n)); i = k
            if len(cur) > 1: out.append((rm, cur))
    return [(rm, P) for rm, P in out if sum((b - a).length for a, b in zip(P, P[1:])) > .12]

# ---------- tops of the walls, seen only when the roof and ceilings are lifted off ----------
def _tops():
    """Each short piece of wall is capped at the ceiling of the rooms right beside it, and never closer than 0.3 ft to the top of the roof."""
    v, cells = arrangement(1.1); emap = {}
    for i, c in enumerate(cells):
        for a, b in zip(c['t'], c['t'][1:] + c['t'][:1]): emap[a, b] = i
    memo, cap, out = {}, {}, []
    great = lambda q: RF.ceil_h(min(39.05, max(20.1, q[0])), min(46.3, max(12.45, q[1])), 12.5)
    def hgt(z, q): return 8.5 if z == 'primary' else great(q) if z in ('shelf', 'kitchen', 'gallery', 'family') else _ceil_of(z, *q)
    def around(p):                                              # rooms touching the wall at this point
        k = (round(p[0], 2), round(p[1], 2))
        if k not in memo:
            memo[k] = set()
            for i in range(8):
                for r in (.23, .45):
                    q = (p[0] + r * math.cos(i * math.pi / 4 + .1), p[1] + r * math.sin(i * math.pi / 4 + .1)); z = _base(*q)
                    if z not in ('wall', 'out'): memo[k].add(z)
                    if z != 'out' and _shelf(*q): memo[k].add('shelf')
        return memo[k]
    for i, c in enumerate(cells):
        iv = c['iv']
        if not (c['kind'] == 'wall' and not iv or c['kind'] == 'hole' and iv[-1]['top'] == 'head' and not iv[-1]['hole']['ext']): continue
        P = [v[j] for j in c['t']]; rs = set(around(c['c']))
        for x in range(3): rs |= around(P[x].lerp(c['c'], .5))
        cap[i] = [min(max([hgt(z, p) for z in rs] or [8.0]) + .03, (RF.roof_h(p.x, p.y) or 99) - .3) for p in P]; out.append([(p.x, p.y, q) for p, q in zip(P, cap[i])])
    for (a, b), i in emap.items():
        j = emap.get((b, a))
        if i not in cap or j is None: continue
        t = cells[i]['t']; za, zb = cap[i][t.index(a)], cap[i][t.index(b)]; B = cells[j]
        if j in cap: ya, yb = cap[j][B['t'].index(a)], cap[j][B['t'].index(b)]
        elif B['iv'] and B['kind'] != 'out': ya, yb = (_z(B['iv'][-1]['hi'], v[k]) for k in (a, b))
        else: continue
        if za - ya < .04 and zb - yb < .04: continue
        out.append([(v[a].x, v[a].y, min(ya, za)), (v[b].x, v[b].y, min(yb, zb)), (v[b].x, v[b].y, zb), (v[a].x, v[a].y, za)])
    res = []
    for P in out:
        g = (Vector(P[1]) - Vector(P[0])).cross(Vector(P[2]) - Vector(P[0])) + (Vector(P[2]) - Vector(P[0])).cross(Vector(P[-1]) - Vector(P[0]))
        if g.length > 1e-7: res.append((P, [tuple(g.normalized())] * len(P)))
    return res

# From photos: the hall baths have square gray tile, the primary baths beige tile laid on the diagonal.
BATHTILE = {**{r: ('floor_tile_gray', 0) for r in ('bath3', 'bath4')}, **{r: ('floor_tile_beige', math.pi / 4) for r in ('tubbathA', 'tubbathB', 'showerA', 'showerB', 'wcshower', 'wctub')}}
def _turn_uv(o, a):
    c, s = math.cos(a), math.sin(a)
    for d in o.data.uv_layers['UVMap'].data: u, v = d.uv; d.uv = (c * u - s * v, s * u + c * v)
    return o
FLOOR = dict(tile=('tile', 'floor_tile'), carpet=('carpet', 'carpet_brown'), concrete=('slab', 'garage_slab'))
def build(K_=None):
    v, cells, F, runs, emap = faces(); solid = _solid_mesh(F)
    for h in holes():                                           # floor carried under the outside doors, through the thickness of the block
        if h['ext'] and h['h0'] == 0:
            s = 1 if h['faces'][1] > h['c'] + .1 else -1; c0, c1 = sorted((h['c'] + s * REV, h['c'] + s * .75)); X = h['d'] == 'X'; m = (h['a'] + h['b']) / 2 + .01; i = h['c'] + s * .2
            q = [(h['a'], c0), (h['b'], c0), (h['b'], c1), (h['a'], c1)] if X else [(c0, h['a']), (c1, h['a']), (c1, h['b']), (c0, h['b'])]
            solid['floor', _hole_at(*((m, i) if X else (i, m)))[0]['room']].append(([(x, y, 0) for x, y in q], [(0, 0, 1)] * 4))
    for (kind, room), polys in sorted(solid.items()):
        r = R[room]; nm = r['name']; gar = room.startswith('garage')
        if kind == 'floor':
            c, m = FLOOR[r['floor']]; m, turn = BATHTILE.get(room, (m, 0)); K.tag(_turn_uv(_emit(f'floor_{room}', polys, m), turn), c, f'{nm} slab' if gar else f'{nm} floor', 'shell', room, f'floor:{room}')
        elif kind == 'wall':
            K.tag(_emit(f'walls_{room}', polys, 'drywall_raw_yellow' if gar else 'wall_paint'), 'framing' if gar else 'ipaint', f'{nm} walls', 'shell', room, f'walls:{room}')
        else: K.tag(_emit(f'ceil_{room}', polys, 'ceiling'), 'framing', f'{nm} ceiling', 'ceil', room)
    bb = {}
    for rm, P in _base_paths(runs): bb.setdefault(rm, []).extend(_moulding(P, BASE))
    for rm, polys in bb.items(): K.tag(_emit(f'baseboard_{rm}', polys, 'trim_white'), 'trim', f'{R[rm]["name"]} baseboard', 'shell', rm)
    # chair rail in the nook: from the dining opening round the corner to the gallery opening (kitchen2.jpg, foyer.jpg)
    K.tag(_emit('chair_rail', _moulding(CHAIR, RAIL, 2.99), 'trim_white'), 'trim', 'Chair rail in the nook', 'shell', 'kitchen')
    K.tag(_emit('wall_tops', _tops(), 'wall_paint'), 'framing', 'Top of an interior wall', 'shell')
    n = len(ENV); grow = []
    for i in range(n):
        a, b, c = (Vector(ENV[(i + k) % n]) for k in (-1, 0, 1)); n0, n1 = (Vector(((q - p).y, -(q - p).x)).normalized() for p, q in ((a, b), (b, c)))
        if _in(*((a + b) / 2 + n0 * .2)): n0, n1 = -n0, -n1
        m = (n0 + n1).normalized(); grow.append(tuple(b + m * (.73 / m.dot(n0))))
    K.tag(K.prism('slab', grow, -.42, -.03, 'garage_slab'), 'slab', 'Concrete slab on grade', 'shell')
CHAIR = [(32.0, 18.52), (32.0, 13.4), (25.37, 13.4)]

# ---------- check: PYTHONPATH=tools/v2 python3 tools/v2/parts/shell.py [plan.png] ----------
def check(plan=None):
    import build as B
    from mathutils.bvhtree import BVHTree
    B.build(['shell'], strict=True); VV, FF = [], []; tris = 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith(('wall_tops', 'slab')): continue
        n = len(VV); VV += [x.co.copy() for x in o.data.vertices]; o.data.calc_loop_triangles(); FF += [[n + i for i in t.vertices] for t in o.data.loop_triangles]
    bvh = BVHTree.FromPolygons(VV, FF); tot = leaks = back = 0
    def legal(o, d):
        for h in _hole_cells():
            if not h['ext']: continue
            f0, f1 = Vector(h['far'][0]), Vector(h['far'][1]); n = Vector((f1.y - f0.y, f0.x - f1.x)); den = n.dot(d.xy)
            if abs(den) < 1e-9: continue
            t = (f0 - o.xy).dot(n) / den; p = o + d * t
            if t > 0 and h['bb'][0] - .02 < p.x < h['bb'][1] + .02 and h['bb'][2] - .02 < p.y < h['bb'][3] + .02 and h['lo'] - .03 < p.z < (_z(h['hi'], p) if isinstance(h['hi'], tuple) else h['hi']) + .03: return True
        for a, b, c, e in [(w[0], w[1], *GLASS) for w in WELLS]:
            for i in range(500):
                p = o + d * (i * .1); r = RF.roof_h(p.x, p.y)
                if r is None or p.z > r - .06: break
            if a - .1 < p.x < b + .1 and c - .1 < p.y < e + .1 and p.z > 12: return True
        return False
    for r in R.values():
        o = Vector(((r['x0'] + r['x1']) / 2, (r['y0'] + r['y1']) / 2, 4.1)); o.x += next(dx for dx in (0, .8, -.8) if ceiling(o.x + dx, o.y)); miss, rev = [], []
        for i in range(4000):
            z = 1 - 2 * (i + .5) / 4000; a = i * 2.399963; s = math.sqrt(1 - z * z); d = Vector((s * math.cos(a), s * math.sin(a), z)); hit = bvh.ray_cast(o, d); tot += 1
            if hit[0] is None:
                if not legal(o, d): miss.append(tuple(round(c, 2) for c in d))
            elif hit[1].dot(d) > 1e-4 and not legal(o, d): rev.append(tuple(round(c, 2) for c in hit[0]))
        leaks += len(miss); back += len(rev)
        if miss or rev: print('  GAP', r['id'], len(miss), 'misses', miss[:3], len(rev), 'back faces', rev[:3])
    print(f'check: {tot} rays, {leaks} leaks, {back} back-face hits')
    for a, b in (((34.2, 5.2, 5), (33.7, 46.4, 5)), ((35.6, 5.2, 4), (35.6, 46.4, 4))): h = bvh.ray_cast(Vector(a), (Vector(b) - Vector(a)).normalized()); print('sight line', a, '->', b, 'first hit', h[0], '(None = clear)')
    for h in holes(): print(f"  {h['kind']:7}{h['d']} c={h['c']:<6} {h['a']:.2f}-{h['b']:.2f} h {h['h0']}-{h['h1']} arch {h['arch']} faces {h['faces']} {h['n']}")
    if plan:
        from PIL import Image, ImageDraw
        s = 26; im = Image.new('RGB', (56 * s, 62 * s), 'white'); dr = ImageDraw.Draw(im); v, cells = arrangement(); q = lambda p: ((53 - p[1]) * s, (60.5 - p[0]) * s); ids = list(R)
        for c in cells:
            i = ids.index(c['iv'][0]['room']) if c['iv'] else 0
            col = {'wall': (50, 50, 50), 'out': (255, 255, 255), 'hole': (255, 150, 40)}.get(c['kind']) or (150 + i * 37 % 90, 150 + i * 61 % 90, 150 + i * 83 % 90); dr.polygon([q(v[i]) for i in c['t']], fill=col)
        for r in R.values(): dr.text(q(((r['x0'] + r['x1']) / 2, (r['y0'] + r['y1']) / 2)), r['id'], fill='black')
        im.save(plan)
if __name__ == '__main__':
    import sys
    import build, parts.shell as S
    S.check(sys.argv[1] if len(sys.argv) > 1 else None)
