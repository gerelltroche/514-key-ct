"""Seating: sofas, chairs, stools, benches, ottomans. All original designs at ordinary sizes. Sizes here are in feet; `i` is one inch.
Most pieces finish with fit(), which centres them and trims the last percent to the size in seating.json."""
from itemkit import *
i = 1 / 12
OAK, WAL, DARK = 'wood_oak', 'wood_walnut', 'wood_dark'
def cov(o, n='Upholstery'): return slot(o, 'fabric', n)
def wood(o, n='Legs'): return slot(o, 'wood', n)

# ================================================================ sofas
def loveseat():
    """Slim arms on a visible wood rail, two buttoned backs, one bench seat."""
    m, W, D = 'tweed_moss', 60 * i, 32 * i; z0 = .72; a = .3; iw = W - 2 * a; o = []
    o.append(softbox('deck', W - .08, D - .16, .3, m, r=.06, n=(14, 8, 3), wob=.004, z=z0))
    o.append(softbox('back', W - .06, .36, 1.62, m, r=.13, puff=(0, .03, .02), n=(18, 5, 9), wob=.008, z=z0 + .1, shape=lambda q: (q.x, q.y + D / 2 - .3 + .13 * (q.z - z0), q.z)))
    for s in (-1, 1): o.append(softbox('arm', a, D - .1, 1.12, m, r=.12, puff=(.02, .02, .02), n=(5, 14, 7), seed=s, wob=.006, z=z0, shape=lambda q, s=s: (q.x + s * (W / 2 - a / 2 - .02 + .05 * (q.z - z0)), q.y + .02 * (q.z - z0), q.z + .06 * (q.y + D / 2) / D)))
    o.append(moved(cushion('seat', iw - .02, D - .72, .38, m, crown=.09, rc=.09, sag=.02, seed=2, n=(26, 14), bottom=False), 0, -.2, z0 + .29))
    cw = iw / 2
    for k in (0, 1): o.append(stood(cushion('bk', cw - .02, 1.28, .36, m, crown=.1, rc=.13, seed=4 + k, n=(18, 14), tuft=[(-.32, .12), (.32, .12)]), -iw / 2 + cw * (k + .5), D / 2 - .5, z0 + .66, lean=.2))
    f = [wbox('rail', -W / 2 + .14, W / 2 - .14, y - .04, y + .04, z0 - .13, z0 + .01, WAL, .012) for y in (-D / 2 + .16, D / 2 - .2)] + [wbox('rail', x - .04, x + .04, -D / 2 + .16, D / 2 - .2, z0 - .12, z0, WAL, .012) for x in (-W / 2 + .2, W / 2 - .2)]
    f.append(legs4('legs', W - .56, D - .5, z0 - .02, WAL, r=.085, r1=.045, splay=.1, y=-.02)); return fit([cov(join(o, 'body')), wood(join(f, 'legs'), 'Wood base')], 60, 33, 32)
def low3():
    """Low and wide: broad flat arms, two long seat cushions, a shadow-gap plinth."""
    m, W, D = 'boucle_ivory', 90 * i, 38 * i; a = .72; z0 = .2; iw = W - 2 * a; o = [softbox('deck', W - .04, D - .04, .62, m, r=.09, n=(20, 10, 4), wob=.005, z=z0), softbox('back', W - .06, .62, 1.62, m, r=.16, puff=(0, .02, .03), n=(24, 6, 9), z=z0 + .3, seed=1, shape=lambda q: (q.x * .985, q.y + D / 2 - .345, q.z))]
    for s in (-1, 1): o.append(softbox('arm', a, D - .06, 1.42, m, r=.17, puff=(.02, .02, .035), n=(8, 16, 7), seed=3 + s, wob=.008, z=z0 + .2, shape=lambda q, s=s: (q.x + s * (W / 2 - a / 2 - .02), q.y, q.z)))
    cw = iw / 2
    for k in (0, 1):
        x = -iw / 2 + cw * (k + .5); o.append(moved(cushion('seat', cw - .015, D - .74, .46, m, crown=.1, rc=.13, sag=.025, seed=5 + k, n=(22, 18), welt=0, bulge=.055, bottom=False), x, -.33, z0 + .6))
        o.append(stood(cushion('bk', cw - .04, 1.02, .42, m, crown=.13, rc=.17, seed=8 + k, n=(22, 12), welt=0, bulge=.06, wrinkle=.018), x, D / 2 - .62, z0 + 1.12, lean=.2))
    p = wbox('plinth', -W / 2 + .3, W / 2 - .3, -D / 2 + .3, D / 2 - .2, 0, z0 + .02, DARK, .006); return fit([cov(join(o, 'body')), label(p, 'Plinth')], 90, 38, 29)
def skirt(W, D, h, m, n=10):
    """Slipcover skirt: four soft panels to the floor with an inverted pleat at each corner."""
    P, UV = [], []; run = 0; L = 2 * (W + D)
    def out(s):                                             # point and normal on the rectangle at distance s
        s %= L
        if s < W: return (-W / 2 + s, -D / 2), (0, -1), min(s, W - s)
        s -= W
        if s < D: return (W / 2, -D / 2 + s), (1, 0), min(s, D - s)
        s -= D
        if s < W: return (W / 2 - s, D / 2), (0, 1), min(s, W - s)
        s -= W; return (-W / 2, D / 2 - s), (-1, 0), min(s, D - s)
    N = 200; S = [L * k / N for k in range(N)] + [c + e for c in (0, W, W + D, 2 * W + D) for e in (.0, .012, .03, .06, .1)] + [c - e for c in (W, W + D, 2 * W + D, L) for e in (.012, .03, .06, .1)]
    for s in sorted(set(round(q, 4) for q in S)) + [L]:
        (x, y), (nx, ny), c = out(s); pl = -.05 * math.exp(-(c / .025) ** 2) + .012 * math.exp(-((c - .06) / .03) ** 2); row = []
        for k in range(7): t = k / 6; w = pl * (1 - .5 * t) + (1 - t) * (.012 * math.sin(s * 5.1) + .010 * math.sin(s * 11.3 + 1) + .03); row.append((x + nx * w, y + ny * w, h * t + .008))
        P.append(row); UV.append([(s, h * k / 6) for k in range(7)])
    return sharp(surface('skirt', P, m, uv=UV), 75)
def deep3():
    """Slipcovered, deep and loose: sloped soft arms, a skirt to the floor, three plump pillow backs."""
    m, W, D = 'fabric_cream', 90 * i, 41 * i; a = .56; z0 = .78; iw = W - 2 * a; o = [skirt(W - .12, D - .12, z0 + .02, m), softbox('deck', W - .06, D - .06, .34, m, r=.07, n=(20, 10, 3), wob=.008, z=z0 - .05), softbox('back', W - .1, .52, 1.95, m, r=.2, puff=(0, .03, .05), n=(24, 6, 10), seed=2, wob=.016, z=z0 + .1, shape=lambda q: (q.x, q.y + D / 2 - .36 + .07 * (q.z - z0), q.z))]
    for s in (-1, 1): o.append(softbox('arm', a, D - .06, 1.28, m, r=.24, puff=(.03, .02, .04), n=(9, 18, 8), seed=4 + s, wob=.016, z=z0, shape=lambda q, s=s: (q.x + s * (W / 2 - a / 2 - .03 + .02 * (q.z - z0)), q.y, q.z + .1 * max(0, q.y / D) * (q.z > z0 + .6))))
    o.append(welt_rect(W - .06, D - .06, z0 - .03, m)); cw = iw / 3
    for k in range(3):
        x = -iw / 2 + cw * (k + .5); o.append(moved(cushion('seat', cw - .012, D - .74, .5, m, crown=.13, rc=.1, sag=.045, seed=6 + k, n=(17, 20), wrinkle=.02, bottom=False), x, -.33, z0 + .28))
        o.append(leaning(scaled(pillow('bk', cw * 1.02, 1.5, m, thick=1.25, kind=k % 2), 1, 1, 1.12), x + (.03, -.02, .02)[k], D / 2 - .98, z0 + 1.46, face=(.03, -.02, -.04)[k], lean=.27, roll=(.02, -.015, .02)[k]))
    return fit([cov(join(o, 'body'), 'Slipcover')], 90, 41, 35)
def welt_rect(w, d, z, m, r=.013): return pipe('welt', [(x, y, z) for x, y in rrect(w, d, .07, 3)], r, m, res=6, cyclic=True)
def sectional(side):
    """Sofa with a chaise at one end. side = +1: the chaise is at x > 0 (on your left as you sit, on the right as you face it)."""
    m, W, D, C = 'fabric_gray', 104 * i, 38 * i, 64 * i; a = .4; z0 = .42; iw = W - 2 * a; cw = 2.35; sw = (iw - cw) / 2; yb = C / 2; yf = yb - D; o = []
    o.append(softbox('deck', W - .03, D - .03, .5, m, r=.05, n=(22, 9, 3), wob=.004, z=z0, shape=lambda q: (q.x, q.y + yb - D / 2, q.z))); xc = W / 2 - (a + cw) / 2; o.append(softbox('deck2', a + cw - .03, C - D + .5, .5, m, r=.05, n=(10, 9, 3), wob=.004, z=z0, shape=lambda q: (q.x + xc - .008, q.y - C / 2 + (C - D + .5) / 2, q.z * .994 + .004)))
    o.append(softbox('back', W - .05, .5, 1.72, m, r=.1, puff=(0, .02, .02), n=(26, 5, 9), wob=.006, z=z0 + .3, shape=lambda q: (q.x, q.y + yb - .27, q.z)))
    o.append(softbox('arm', a, D - .03, 1.3, m, r=.09, puff=(.012, .012, .02), n=(5, 14, 7), wob=.005, z=z0 + .3, shape=lambda q: (q.x - W / 2 + a / 2 + .01, q.y + yb - D / 2, q.z))); o.append(softbox('arm2', a, D - .03, 1.3, m, r=.09, puff=(.012, .012, .02), n=(5, 14, 7), wob=.005, seed=2, z=z0 + .3, shape=lambda q: (q.x + W / 2 - a / 2 - .01, q.y + yb - D / 2, q.z)))
    for k in (0, 1):
        x = -iw / 2 + sw * (k + .5); o.append(moved(cushion('seat', sw - .012, D - .68, .48, m, crown=.09, rc=.08, sag=.03, seed=6 + k, n=(18, 18), bottom=False), x, yf + (D - .68) / 2 - .015, z0 + .49))
        o.append(stood(cushion('bk', sw - .03, 1.4, .42, m, crown=.13, rc=.14, seed=9 + k, n=(18, 14), wrinkle=.018), x, yb - .47, z0 + .96, lean=.22))
    x = iw / 2 - cw / 2; dl = C - .68
    n1 = moved(cushion('chaise', cw - .012, dl, .48, m, crown=.09, rc=.08, sag=.03, seed=12, n=(18, 26), bottom=False), x, -C / 2 + dl / 2 - .015, z0 + .49); o.append(n1); o.append(softbox('ledge', a - .02, C - D + .04, .46, m, r=.09, puff=(0, .01, .03), n=(4, 10, 4), seed=5, wob=.005, z=z0 + .47, shape=lambda q: (q.x + W / 2 - a / 2 - .005, q.y - C / 2 + (C - D) / 2 + .01, q.z)))
    o.append(stood(cushion('bk', cw - .03, 1.4, .42, m, crown=.13, rc=.14, seed=11, n=(18, 14), wrinkle=.018), x, yb - .47, z0 + .96, lean=.22))
    L = [(-W / 2 + .3, yf + .28), (-W / 2 + .3, yb - .28), (W / 2 - .3, yb - .28), (W / 2 - .3, -C / 2 + .28), (W / 2 - a - cw + .28, -C / 2 + .28), (-.5, yf + .28), (-.5, yb - .28)]; f = join([leg('leg', x, y, z0 + .02, OAK, 'square', .085, .06) for x, y in L], 'legs'); b = join(o, 'body')
    if side < 0:
        for q in (b, f): q.data.transform(Matrix.Diagonal((-1, 1, 1, 1))); q.data.flip_normals()
    return fit([cov(b), wood(f)], 104, 64, 34)
def arcsweep(name, prof, C, a0, a1, mat, n=40, cap=.3, m=None):
    """Sweep prof(t) -> [(radius, z), ...] round a centre at (0, -C) from angle a0 to a1 (0 = straight back), with rounded ends."""
    S, UV = [], []; ts = [(-1, math.pi / 2 * (1 - k / 6)) for k in range(6)] + [(k / n * 2 - 1, 0) for k in range(n + 1)] + [(1, math.pi / 2 * (k / 6)) for k in range(1, 7)]
    for t, th in ts:
        Q = np.array(prof(t)); c = Q.mean(0); k = max(.03, math.cos(th) ** .62); Q = c + (Q - c) * k; a = a0 + (a1 - a0) * (t + 1) / 2 + _sgn(t) * math.sin(th) * cap / c[0]; S.append([(r * math.sin(a), -C + r * math.cos(a), z) for r, z in Q]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); UV.append([(a * c[0], l) for l in L])
    M_ = len(S[0]); ring = lambda rows: [list(r) + [r[0]] for r in rows]; flat = lambda k: [(math.hypot(x, y + C) + 3 * (k > 9), z) for x, y, z in ring([S[k]])[0]]     # round ends get flat cloth, not a pinched swirl
    def part(a, b, uv, **c): return surface(name, ring(S[a:b]), mat, uv=uv, **c)
    body = part(5, len(S) - 5, [[(u[0][0], q[1]) for q in u] + [(u[0][0], u[-1][1] + .05)] for u in UV[5:-5]]); e0 = part(0, 6, [flat(k) for k in range(6)]); e1 = part(len(S) - 6, len(S), [flat(k) for k in range(len(S) - 6, len(S))]); t0, t1 = (K.mesh(name, S[k], [tuple(range(M_))], mat) for k in (0, -1))
    o = K.join([body, e0, e1, t0, t1], name); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.shade_smooth(); return sharp(o, 80)
def _sgn(t): return 1 if t > 0 else -1
def rprof(r0, r1, z0, z1, rad=.12, crown=.03, n=5):
    """Rounded upright profile between radii r0 (front) and r1 (back)."""
    P = rrect(r1 - r0, z1 - z0, rad, n, (r0 + r1) / 2, (z0 + z1) / 2); out = []
    for (x, z), (x2, z2) in zip(P, P[1:] + P[:1]):
        out.append((x, z)); L = math.dist((x, z), (x2, z2)); k = int(L / .16)
        for j in range(1, k): u = j / k; b = crown * math.sin(PI * u); nx, nz = (z2 - z) / L, -(x2 - x) / L; out.append((x + (x2 - x) * u + nx * b, z + (z2 - z) * u + nz * b))
    return out
def curved():
    """A crescent: seat and back follow one arc, the back sinks toward the ends."""
    m = 'boucle_tangerine'; C = 1.7; R = 5.0; a = .72; z0 = .22
    base = arcsweep('base', lambda t: rprof(2.62, R - .12, z0, .86, .1, .01), C, -a, a, m, cap=.2)
    seat = arcsweep('seat', lambda t: rprof(2.5, R - .62, .82, 1.36, .19, .05), C, -a + .01, a - .01, m, cap=.28)
    H = lambda t: 1.62 + .78 * (1 - abs(t) ** 2.2); 
    def bp(t): h = H(t); P = rprof(R - .78, R, .5, h, .26, .05); return [(r + .13 * (z - .9) * (1 if z > .9 else 0), z) for r, z in P]
    m0 = 40
    def bpf(t):
        P = bp(t)
        q = np.array(P); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([q, q[:1]]), axis=0), axis=1))]); s = np.linspace(0, d[-1], m0, endpoint=False); q2 = np.vstack([q, q[:1]]); return [(np.interp(x, d, q2[:, 0]), np.interp(x, d, q2[:, 1])) for x in s]
    back = arcsweep('back', bpf, C, -a - .02, a + .02, m, cap=.34)
    p = arcsweep('plinth', lambda t: rprof(2.95, R - .45, 0, z0 + .02, .02, 0), C, -a + .06, a - .06, DARK, cap=.02)
    return fit([cov(join([base, seat, back], 'body')), label(p, 'Plinth')], 86, 40, 29)
def roll_arm(m, x, s, y0, y1, z0, h, r=.33, w=.36, welt_mat=None):
    """Rolled arm: a scroll overhanging outward on a flat panel."""
    P = [(-w / 2, 0)]; cz = h - r; cx = .03; P += [(-w / 2, cz * .5), (-w / 2, cz - .06)]
    for a in np.linspace(PI * 1.0, -PI * .42, 18): P.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    P += [(w / 2, cz - r * 1.05), (w / 2, cz * .4), (w / 2, 0)]; Q = [(x + s * px, z0 + pz) for px, pz in P]; return puffpanel('arm', Q, y0, y1, m, crown=.03, welt_mat=welt_mat, seam=.014)
def tuft_sofa():
    """Velvet, deep diamond buttoning, arms as high as the back, one long seat cushion, brass-capped turned legs."""
    m, W, D = 'vel_ruby', 88 * i, 37 * i; z0 = .5; H = 2.46; o = [softbox('deck', W - .5, D - .16, .5, m, r=.05, n=(20, 8, 3), wob=.003, z=z0 + .014)]; r = .31; iw = W - 1.36
    for s in (-1, 1): o += _l(roll_arm(m, s * (W / 2 - .36), s, -D / 2 + .08, D / 2 - .1, z0, H - z0, r))
    yb = D / 2 - .42; cy = yb + .15; H -= .07; cz = H - r; zb = z0 + .5; R2 = r - .035     # back: a rolled top all along, with a buttoned face that climbs over it
    Q = [(-.13, .02), (-.13, .5), (-.13, cz - z0)] + [(.15 + R2 * math.cos(a), cz - z0 + R2 * math.sin(a)) for a in np.linspace(PI * .95, -PI * .4, 16)] + [(.27, 1.0), (.27, .02)]
    o.append(sharp(loft('back', [[(x, yb + a, z0 + z) for a, z in Q] for x in np.linspace(-W / 2 + .3, W / 2 - .3, 24)], m), 60)); L = cz - zb; roll = r * 1.75
    def over(z, out):                                        # height along the panel -> (depth in front of the roll centre, height)
        if z <= L: return r + out, zb + z
        a = (z - L) / r; return (r + out) * math.cos(a), cz + (r + out) * math.sin(a)
    def place(x, z, out): q, h = over(z, out); return (x, cy - q, h)
    o.append(tufted('tuft', iw + .42, L + roll, m, sx=.5, sy=.36, crown=.085, r=.03, res=8, place=place, edge=.07))
    for s in (-1, 1):
        xc = s * (W / 2 - .33)
        def pa(u, z, out, s=s, xc=xc): q, h = over(z, out); return (xc - s * q, u - .1, h)
        t = tufted('tufta', D - .74, L + roll, m, sx=.5, sy=.36, crown=.07, r=.03, res=8, place=pa, edge=.07); k = np.mean([p.normal.x * p.area for p in t.data.polygons if p.center.z < cz])
        if k * s > 0: t.data.flip_normals()
        o.append(t)
    o.append(moved(cushion('seat', iw - .02, D - .62, .46, m, crown=.1, rc=.1, sag=.02, seed=3, n=(34, 16), bottom=False), 0, -.24, z0 + .46)); b = join(o, 'body')
    L = [leg('leg', sx * (W / 2 - .42), sy * (D / 2 - .3), z0 + .02, DARK, 'turned', .1, .06) for sx in (-1, 0, 1) for sy in (-1, 1)]; c = [lathe('cap', [(.003, 0), (.06, 0), (.066, .015), (.062, .1), (.05, .105)], 'brass', 16, sx * (W / 2 - .42), sy * (D / 2 - .3), sharp_deg=50) for sx in (-1, 0, 1) for sy in (-1, 1)]
    return fit([cov(b), wood(join(L, 'legs')), label(join(c, 'caps'), 'Brass caps')], 88, 37, 30)
def _l(o): return o if isinstance(o, list) else [o]
def sleeper():
    """Pull-out: slim flared arms, two seat cushions over the bed drawer, two bolsters."""
    m, W, D = 'tweed_smoke', 80 * i, 37 * i; a = .36; z0 = .36; iw = W - 2 * a; o = [softbox('deck', W - .1, D - .5, .56, m, r=.05, n=(18, 8, 3), wob=.003, z=z0, shape=lambda q: (q.x, q.y + .2, q.z))]
    o.append(softbox('drawer', iw - .03, .3, .7, m, r=.04, puff=(0, .012, 0), n=(18, 3, 5), wob=.003, z=z0 + .02, shape=lambda q: (q.x, q.y - D / 2 + .2, q.z)))
    o.append(softbox('back', W - .1, .5, 1.95, m, r=.12, puff=(0, .02, .02), n=(22, 5, 10), wob=.006, z=z0 + .3, shape=lambda q: (q.x, q.y + D / 2 - .36 + .08 * (q.z - z0), q.z)))
    for s in (-1, 1): o.append(softbox('arm', a, D - .08, 1.62, m, r=.1, puff=(.015, .012, .015), n=(5, 14, 9), seed=s, wob=.004, z=z0, shape=lambda q, s=s: (q.x + s * (W / 2 - a / 2 - .06 + .04 * (q.z - z0)), q.y, q.z)))
    cw = iw / 2
    for k in (0, 1):
        x = -iw / 2 + cw * (k + .5); o.append(moved(cushion('seat', cw - .012, D - .66, .44, m, crown=.09, rc=.09, sag=.02, seed=5 + k, n=(20, 16), bottom=False), x, -.29, z0 + .72)); o.append(stood(cushion('bk', cw - .03, 1.26, .36, m, crown=.12, rc=.12, seed=8 + k, n=(20, 13)), x, D / 2 - .5, z0 + 1.15, lean=.2))
    for s in (-1, 1): q = moved(softbox('bol', 1.35, .5, .5, m, r=.245, puff=(.02, 0, 0), n=(10, 8, 8), wob=.006, seed=9 + s), rz=PI / 2 + s * .04); o.append(moved(q, s * (iw / 2 - .28), -.12, z0 + 1.24))
    tab = wbox('tab', -.2, .2, -D / 2 - .005, -D / 2 + .035, z0 + .6, z0 + .655, 'black_metal', .008); f = join([leg('leg', sx * (W / 2 - .28), sy * (D / 2 - .3), z0 + .02, OAK, 'taper', .075, .05) for sx in (-1, 1) for sy in (-1, 1)], 'legs'); return fit([cov(join(o, 'body')), wood(f), label(tab, 'Pull bar')], 80, 37, 34)

# ================================================================ armchairs and accent chairs
def paddle_arm(m, x, s, y0, y1, z):
    """Shaped wood armrest: wide and flat at the hand, slim at the back."""
    S = []
    for k in range(15):
        t = k / 14; y = y0 + (y1 - y0) * t; w = .19 * (1 - .52 * t ** 1.3) * (math.sin(PI * min(1, t * 6 + .28) / 2)) ** .5; h = .075; zz = z + .05 * math.sin(PI * t) - .1 * t; S.append([(x + s * .03 * math.sin(PI * t) + w * math.copysign(abs(math.cos(b)) ** .6, math.cos(b)), y, zz + h / 2 * math.copysign(abs(math.sin(b)) ** .6, math.sin(b))) for b in np.linspace(0, TAU, 14, endpoint=False)])
    return grain(loft('arm', S, m, sharp_deg=60), 1)
def wood_lounge():
    """Open walnut frame, shaped arms, two loose cushions on slats."""
    w = WAL; m = 'tweed_rust'; o = []; X = 1.12
    for s in (-1, 1):
        o += [bar('fl', (s * (X + .02), -1.18, 0), (s * X, -1.08, 1.76), .1, .12, w, a1=.13, b1=.15), bar('bl', (s * (X + .02), 1.12, 0), (s * X, .74, 1.78), .1, .12, w, a1=.13, b1=.15), bar('rail', (s * X, -1.12, 1.12), (s * X, .92, .84), .09, .2, w), paddle_arm(w, s * X, s, -1.3, .98, 1.79)]
        o.append(bar('up', (s * (X - .16), .62, .8), (s * (X - .16), 1.22, 2.46), .09, .14, w, a1=.07, b1=.1))
    o += [wbox('fr', -X, X, -1.16, -1.08, 1.02, 1.2, w, .012), wbox('br', -X, X, .8, .88, .78, .96, w, .012), bar('tr', (-X + .14, 1.2, 2.42), (X - .14, 1.2, 2.42), .09, .16, w)]
    for k in range(5): z = 1.2 + k * .25; y = .62 + (z - .8) * .361; o.append(wbox('sl', -X + .16, X - .16, y - .03, y + .02, z, z + .09, w, .01))
    for k in range(4): y = -.9 + k * .45; z = 1.07 - (y + 1.12) * .137; o.append(wbox('ss', -X + .04, X - .04, y - .09, y + .09, z, z + .06, w, .01))
    c = [moved(cushion('seat', 1.94, 1.9, .38, m, crown=.09, rc=.09, sag=.02, seed=2), 0, -.27, 1.115, rx=-.137), stood(cushion('bk', 1.9, 1.5, .32, m, crown=.1, rc=.11, seed=4), 0, .56, 1.36, lean=.35)]
    return fit([wood(join(o, 'frame'), 'Frame'), cov(join(c, 'cush'), 'Cushions')], 31, 31, 34)
def round_cush(w, d, h, m, **k): return cushion('seat', w, d, h, m, rc=min(w, d) * .47, **k)
def barrel():
    """Swivel tub: one thick wall that wraps the sitter, on a hidden turntable."""
    m = 'boucle_ivory'; o = [tubshell('wall', m, 1.13, .36, 1.72, 1.12, .6, open_a=.62, lean=.045, n=36, m=18, power=.6), lathe('drum', [(.3, .15), (1.16, .16), (1.24, .22), (1.27, .34), (1.27, .62), (1.22, .74), (.3, .76)], m, 44, sharp_deg=80)]
    c = moved(round_cush(1.92, 1.96, .46, m, crown=.1, bulge=.05, welt=.012, sag=.02, seed=2, n=(20, 20), bottom=False), 0, -.17, .76); p = stood(cushion('bk', 1.34, .92, .3, m, crown=.13, rc=.24, welt=0, bulge=.06, seed=5, n=(16, 12), wrinkle=.016, shape=lambda q: (q.x, q.y, q.z + .34 * q.x * q.x)), 0, .8, 1.26, lean=.2)
    return fit([cov(join(o + [c, p], 'body')), label(K.cyl('base', 0, 0, 0, .17, .94, 'black_metal', n=44, bevel=.015), 'Swivel base')], 32, 32, 29)
def wing():
    """Tall wing chair in a botanical print, buttoned back, contrast piping."""
    m, w2 = 'print_garden', 'vel_saffron'; z0 = .62; W = 2.5; o, p = [], []
    o.append(softbox('deck', 2.24, 2.3, .5, m, r=.06, n=(12, 12, 4), wob=.004, z=z0 + .014, shape=lambda q: (q.x * (1 - .06 * (q.y + 1.15) / 2.3), q.y - .08, q.z)))
    zc, H = z0 + .4, 2.62; ln = lambda z: .16 * (z - zc)
    def bk(q): u = abs(q.x) / 1.05; z = q.z - .16 * max(0, u - .2) ** 2 * (q.z > zc + H - .5); return (q.x * (1 - .05 * (1 - (q.z - zc) / H)), q.y + .78 + ln(q.z), z)
    o.append(softbox('back', 2.1, .42, H, m, r=.15, puff=(0, .02, .05), n=(16, 5, 18), wob=.006, z=zc, shape=bk)); o.append(tufted('tb', 1.6, 1.62, m, sx=.52, sy=.4, crown=.07, res=6, place=lambda x, z, out: (x, .535 + ln(z + 1.62) - out, z + 1.62), btn_mat=m, edge=.22))
    for s in (-1, 1):
        def wg(q, s=s):                                      # wing: deep at the top, melts into the arm
            t = (q.z - 1.95) / 1.5; k = math.sin(PI * min(1, max(0, .16 + t * .74))) ** .8; f = (q.y + .5); return (s * (1.02 + .07 * (.5 - f)) + q.x, .9 + ln(q.z) + (f - 1) * (.36 + .62 * k), q.z)
        o.append(softbox('wing', .24, 1, 1.6, m, r=.1, puff=(.02, 0, 0), n=(5, 9, 12), wob=.004, seed=3 + s, z=1.88, shape=wg)); a, wl = roll_arm(m, s * 1.02, s, -1.12, 1.0, z0, 1.41, .2, .28, w2); o.append(a); p.append(wl)
    c, wl = cushion('seat', 1.72, 1.98, .42, m, crown=.1, rc=.09, sag=.02, seed=2, welt_mat=w2, bottom=False); moved([c, wl], 0, -.24, z0 + .47); o.append(c); p.append(wl)
    L = [leg('leg', s * 1.02, -.98, z0 + .03, DARK, 'turned', .1, .055) for s in (-1, 1)] + [bar('leg', (s * .92, 1.2, 0), (s * .92, .92, z0 + .1), .08, .08, DARK, a1=.13) for s in (-1, 1)]
    return fit([cov(join(o, 'body')), slot(join(p, 'piping'), 'trim', 'Piping'), wood(join(L, 'legs'))], 31, 32, 44)
def rattan():
    """Hoop-back lounge chair of bent poles, woven seat deck, striped cushions."""
    m = 'rattan_pole'; f = 'stripe_ticking'; o = []; R = 1.14
    H = lambda a: 1.72 + .82 * ((1 - math.cos(a)) / 2) ** 1.6     # top rail: arm height in front, high at the back
    top = [(1.17 * math.sin(a), -1.12 * math.cos(a) + .06 + .13 * (H(a) - 1.72), H(a)) for a in np.linspace(.62, TAU - .62, 30)]; low = [(1.08 * math.sin(a), -1.05 * math.cos(a), 1.02) for a in np.linspace(.5, TAU - .5, 30)]
    o += [pipe('top', top, .058, m, res=10), pipe('top2', [(x * .985, y - .02, z - .13) for x, y, z in top], .036, m, res=8)]
    for k in range(2, 28): a = .62 + (TAU - 1.24) * k / 29; b = .5 + (TAU - 1.0) * k / 29; t = np.array((1.17 * math.sin(a), -1.12 * math.cos(a) + .06 + .13 * (H(a) - 1.72), H(a))); q = np.array((1.08 * math.sin(b), -1.05 * math.cos(b), 1.0)); mid = (t + q) / 2 * [1.03, 1.03, 1]; o.append(pipe('sp', [q, mid, t], .02, m, res=6, bend=3))
    ring = [(1.08 * math.sin(a), -1.05 * math.cos(a), 1.02) for a in np.linspace(0, TAU, 40, endpoint=False)]; o += [pipe('ring', ring, .055, m, res=9, cyclic=True), pipe('ring2', [(x * .98, y * .98, .52) for x, y, z in ring], .034, m, res=8, cyclic=True)]
    for a in (.62, PI - .62, PI + .62, TAU - .62): p = lambda k, z: (1.08 * k * math.sin(a), -1.05 * k * math.cos(a), z); o.append(pipe('leg', [p(1.05, 0), p(1.0, .5), p(.99, 1.02)] + ([(1.17 * math.sin(a), -1.12 * math.cos(a) + .06, 1.4), (1.17 * math.sin(a), -1.12 * math.cos(a) + .06, 1.72)] if abs(math.cos(a)) > .5 and math.cos(a) > 0 else []), .055, m, res=10, bend=4))
    for x, y, z in [(1.17 * math.sin(a), -1.12 * math.cos(a) + .06, 1.64) for a in (.62, TAU - .62)] + [(1.08 * math.sin(a), -1.05 * math.cos(a), 1.02) for a in (.62, PI - .62, PI + .62, TAU - .62)]: o.append(lathe('wrap', [(.058, -.09), (.072, -.08), (.072, .08), (.058, .09)], 'rattan_pole', 12, x, y, z))
    d = slab('deck', ellipse(2.1, 2.04, 40), 1.0, 1.05, 'st_weave', 'ease', along=0); c = [moved(round_cush(1.98, 1.96, .36, f, crown=.1, bulge=.04, sag=.02, seed=2, n=(20, 20)), 0, -.03, 1.05), leaning(pillow('bk', 1.55, 1.3, f, thick=1.2), 0, .6, 2.02, lean=.3)]
    return fit([slot(join(o, 'frame'), 'wood', 'Poles'), label(d, 'Woven deck'), cov(join(c, 'cush'), 'Cushions')], 29, 29, 31)
def pod():
    """Fluted shell on a chrome disc: a lounge chair from a future that never came."""
    m = 'vel_orange'; z0 = .92; o = []; R = 1.2
    def P(x, z, out):                                       # x runs round the shell, z up it
        a = x / R; k = 1 - (abs(a) / 1.95) ** 2.4; h = (.78 + .92 * k) * z; rr = R - .2 + .2 * (z) ** .7 + .16 * z * k - out; return (rr * math.sin(a), rr * .98 * math.cos(a), z0 + .14 + h)
    o.append(tufted('in', 2 * R * 1.92, 1.0, m, sx=.29, crown=.075, kind='channel', res=6, place=P, edge=.06, buttons=False))
    aim(o[0], False)
    N = 60; out = [[P(x, z, -.17 if 0 < z < 1 else -.12) for z in np.linspace(-.0, 1, 7)] for x in np.linspace(-R * 1.92, R * 1.92, N + 1)]; s = aim(surface('out', out, m)); o.append(sharp(s, 80))
    rim = [np.array(P(x, 1, -.06)) for x in np.linspace(-R * 1.92, R * 1.92, N + 1)]; e0 = [np.array(P(-R * 1.92, z, -.06)) for z in np.linspace(0, 1, 7)[:-1]]; e1 = [np.array(P(R * 1.92, z, -.06)) for z in np.linspace(1, 0, 7)[1:]]; o.append(pipe('rim', [tuple(q) for q in e0 + rim + e1], .083, m, res=10))
    o.append(lathe('pan', [(.02, z0 - .16), (.5, z0 - .15), (.95, z0 - .02), (1.14, z0 + .14), (1.12, z0 + .24), (.02, z0 + .25)], m, 48, sharp_deg=80)); o.append(moved(round_cush(1.9, 1.92, .4, m, crown=.12, bulge=.06, sag=.02, seed=3, n=(20, 20), bottom=False), 0, -.12, z0 + .2))
    c = [lathe('disc', [(.003, 0), (.86, 0), (.88, .012), (.87, .03), (.6, .055), (.2, .08), (.1, .13), (.085, .3), (.085, z0 - .2), (.34, z0 - .17), (.36, z0 - .13), (.003, z0 - .12)], 'chrome', 52, sharp_deg=50)]
    return fit([cov(join(o, 'body')), slot(join(c, 'base'), 'metal', 'Base')], 34, 31, 34)
def slipper():
    """Armless and low, tight waist, box-pleated skirtless seat in velvet with contrast piping."""
    m, t = 'vel_peacock', 'vel_saffron'; o, p = [], []; z0 = .56
    o.append(softbox('deck', 2.1, 2.1, .42, m, r=.06, n=(12, 12, 4), wob=.004, z=z0, shape=lambda q: (q.x, q.y - .18, q.z))); c, w = cushion('seat', 2.12, 2.12, .4, m, crown=.12, rc=.12, sag=.02, seed=2, welt_mat=t, bottom=False, front=.03); moved([c, w], 0, -.2, z0 + .4); o.append(c); p.append(w)
    def sh(q): z = q.y + .9; k = 1 + .05 * math.sin(PI * z / 1.8) - .04 * z; return (q.x * k, q.y - .1 * (q.x / 1.05) ** 2 * (z / 1.8) ** 2, q.z + .1 * q.x * q.x)
    b, w = cushion('back', 2.06, 1.82, .34, m, crown=.1, rc=.26, seed=5, welt_mat=t, n=(20, 18), shape=sh, tuft=[(-.5, .28), (0, .28), (.5, .28), (-.25, -.12), (.25, -.12)]); stood([b, w], 0, .98, z0 + .3, lean=.2); o.append(b); p.append(w)
    L = [leg('leg', s * .88, -1.02, z0 + .02, DARK, 'turned', .09, .05) for s in (-1, 1)] + [bar('leg', (s * .84, 1.14, 0), (s * .84, .72, z0 + .06), .07, .07, DARK, a1=.12) for s in (-1, 1)]; return fit([cov(join(o, 'body')), slot(join(p, 'pipe'), 'trim', 'Piping and buttons'), wood(join(L, 'legs'))], 26, 32, 33)
def sling():
    """Black tube frame, one long piece of leather."""
    b = 'black_metal'; r = .036; X = 1.12; o = []
    for s in (-1, 1): o += [pipe('side', [(s * X, -1.2, r), (s * X, 1.2, r)], r, b, res=10), pipe('f', bent([(s * X, -1.12, r), (s * X, -.8, 2.02), (s * X, .82, 1.88)], .2, 7), r, b, res=10), pipe('b', [(s * X, 1.12, r), (s * X, .7, 1.1)], r, b, res=10), pipe('u', [(s * X, -1.02, 1.3), (s * X, .3, .86), (s * X, .56, .92), (s * X, .72, 1.3), (s * X, 1.22, 2.56)], r, b, res=10, bend=4)]
    o += [pipe('x', [(-X, y, z), (X, y, z)], r * .9, b, res=10) for y, z in ((-1.12, r), (1.12, r), (-1.02, 1.3), (1.22, 2.56), (.42, .8))]
    path = spline([(-1.08, 1.31), (-.98, 1.36), (-.5, 1.12), (.1, .92), (.4, .92), (.6, 1.12), (.82, 1.62), (1.05, 2.18), (1.19, 2.6), (1.27, 2.62), (1.27, 2.54)], 5); P = [[(x, y + .05 * (1 - (x / 1.02) ** 2) * math.sin(PI * min(1, max(0, k - 22) / 16)), z - .07 * (1 - (x / 1.02) ** 2) * math.sin(PI * min(1, k / 26))) for x in np.linspace(-1.02, 1.02, 15)] for k, (y, z) in enumerate(path)]
    h = surface('hide', P, 'hide_cognac'); h.data.flip_normals() if np.mean([p.normal.z for p in h.data.polygons]) < 0 else None; h = sharp(twosided(h, .018), 75); H = [h]
    for s in (-1, 1): H.append(pipe('edge', [(s * 1.02, y, z - .009) for y, z in path], .013, 'hide_cognac', res=6))
    H.append(moved(softbox('head', 1.9, .62, .16, 'hide_cognac', r=.075, puff=(0, 0, .05), n=(12, 6, 4), wob=.006), 0, 0, 0)); moved(H[-1], rx=PI / 2 - .42, x=0, y=1.03, z=2.24)
    A = [wbox('pad', s * X - .085, s * X + .085, -.6, .36, 1.985, 2.045, WAL, .016) for s in (-1, 1)]; [warp(q, lambda v: (v.x, v.y, v.z - .088 * (v.y + .5))) for q in A]
    return fit([label(join(o, 'frame'), 'Frame'), cov(join([q for q in H if q], 'leather'), 'Leather'), wood(join(A, 'pads'), 'Arm pads')], 28, 30, 32)
def recliner():
    """Big soft leather chair: three rolls up the back, pillow arms, the footrest folded away in front."""
    m = 'hide_tobacco'; z0 = .2; o = [softbox('body', 2.5, 2.5, .95, m, r=.1, n=(10, 10, 5), wob=.006, z=z0, shape=lambda q: (q.x, q.y + .05, q.z))]
    for s in (-1, 1): o += [softbox('arm', .5, 2.66, 1.52, m, r=.13, puff=(.02, .02, .02), n=(6, 14, 8), wob=.008, seed=s, z=z0, shape=lambda q, s=s: (q.x + s * 1.12, q.y - .02, q.z)), softbox('pad', .56, 2.5, .34, m, r=.16, puff=(.01, .02, .05), n=(8, 16, 5), wob=.014, seed=3 + s, z=z0 + 1.42, shape=lambda q, s=s: (q.x + s * 1.12, q.y - .08, q.z - .05 * max(0, -q.y)))]
    o.append(moved(cushion('seat', 1.72, 2.06, .5, m, crown=.13, rc=.14, sag=.03, bulge=.06, welt=.01, seed=2, wrinkle=.02, n=(18, 20), bottom=False, front=.05), 0, -.42, z0 + .8)); o.append(softbox('foot', 1.7, .3, .86, m, r=.12, puff=(0, .06, 0), n=(12, 5, 8), wob=.014, seed=6, z=z0 + .06, shape=lambda q: (q.x, q.y - 1.3, q.z)))
    ln = .26; o.append(softbox('shell', 1.95, .34, 2.4, m, r=.14, n=(10, 5, 12), wob=.006, z=.9, shape=lambda q: (q.x, q.y + .86 + ln * (q.z - .9), q.z)))
    for k, (h, z, th) in enumerate(((.66, 1.36, .46), (.66, 1.96, .4), (.72, 2.56, .5))): o.append(stood(cushion('roll', 1.84 - .05 * k, h + .06, th * .6, m, crown=.17, rc=.2, welt=0, bulge=.07, seed=10 + k, n=(18, 9), wrinkle=.022), 0, .74 + ln * (z - .9), z, lean=ln))
    return fit([cov(join(o, 'body')), label(join([wbox('sk', s * .85 - .1, s * .85 + .1, -.95, 1.05, 0, z0 + .03, DARK, .012) for s in (-1, 1)], 'runners'), 'Base')], 34, 38, 41)

# ================================================================ ottomans, poufs, benches
def ottoman():
    """Round, buttoned top, straight sides, short legs."""
    m = 'vel_blush'; R = 1.25; z0 = .38; pr = [(.02, z0), (R - .06, z0), (R - .01, z0 + .04), (R, z0 + .2), (R + .01, z0 + .6), (R - .005, z0 + .76)]; o = [lathe('side', pr, m, 64, sharp_deg=60), pipe('w1', [(1.01 * R * math.cos(a), 1.01 * R * math.sin(a), z0 + .77) for a in np.linspace(0, TAU, 60, endpoint=False)], .016, m, res=6, cyclic=True), pipe('w0', [(R * math.cos(a), R * math.sin(a), z0 + .06) for a in np.linspace(0, TAU, 60, endpoint=False)], .014, m, res=6, cyclic=True)]
    B = [(0, 0)] + [(.5 * math.cos(a), .5 * math.sin(a)) for a in np.linspace(0, TAU, 6, endpoint=False)] + [(.94 * math.cos(a + .26), .94 * math.sin(a + .26)) for a in np.linspace(0, TAU, 12, endpoint=False)]; P, UV = [], []
    for k in range(97):
        a = TAU * k / 96; row, ur = [], []
        for r in [.003, .06, .12, .2, .3, .4, .47, .53, .6, .7, .8, .88, .94, 1.0, 1.08, 1.15, 1.2, 1.24, R + .012]:
            x, y = r * math.cos(a), r * math.sin(a); d = sorted(math.hypot(x - bx, y - by) for bx, by in B); fold = d[1] - d[0]; z = z0 + .78 + .17 * (1 - (r / (R + .012)) ** 5) ** .6 - .085 * math.exp(-d[0] ** 2 / .012) - .035 * math.exp(-(fold / .06) ** 2) * (r < 1.12); row.append((x, y, z)); ur.append((x, y))
        P.append(row); UV.append(ur)
    t = surface('top', P, m, uv=UV); t.data.flip_normals() if np.mean([p.normal.z for p in t.data.polygons]) < 0 else None; o.append(sharp(t, 80)); o += [button('b', x, y, z0 + .897 - (.03 if (x or y) and math.hypot(x, y) > .8 else 0), .036, m) for x, y in B]
    return fit([cov(join(o, 'body')), wood(join([leg('leg', .86 * math.cos(a), .86 * math.sin(a), z0 + .02, WAL, r=.075, r1=.045, splay=(.08 * math.cos(a), .08 * math.sin(a))) for a in (PI / 4, 3 * PI / 4, 5 * PI / 4, 7 * PI / 4)], 'legs'))], 30, 30, 16)
def pouf():
    """Leather floor pouf: eight stitched gores, slumped with use."""
    m = 'hide_cognac'; N = 8; P, UV = [], []
    for k in range(N * 12 + 1):
        a = TAU * k / (N * 12); g = abs(math.sin(N * a / 2)); row, ur = [], []
        for j in range(25):
            t = -PI / 2 + PI * j / 24; c, s = math.cos(t), math.sin(t); r = .93 * abs(c) ** .62 * (1 - .055 * (1 - g ** .5) * abs(c) ** .5) + .014 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, s * 2))); z = .56 + .56 * math.copysign(abs(s) ** .72, s); z += -.045 * math.exp(-(r / .45) ** 2) * (s > 0) + .012 * (g - .5) * (s > 0); row.append((max(.004, r) * math.cos(a), max(.004, r) * math.sin(a), max(0, z))); ur.append((a * .93, j * .085))
        P.append(row); UV.append(ur)
    b = surface('body', P, m, uv=UV); o = [sharp(b, 75)]
    for k in range(N):
        i0 = k * 12; o.append(pipe('seam', [tuple(np.array(P[i0][j]) * [1.004, 1.004, 1]) for j in range(2, 22)], .0085, m, res=5))
    ztop = max(q[2] for row in P for q in row if math.hypot(q[0], q[1]) < .17); o.append(moved(lathe('cap', [(.003, -.03), (.13, -.02), (.135, .0), (.12, .012), (.003, .016)], m, 24), 0, 0, ztop + .004)); return fit([cov(join(o, 'body'), 'Leather')], 22, 22, 13)
def entry_bench():
    """Oak bench with a spindle shelf below and a thin tied cushion."""
    w = OAK; W, D, H = 4.0, 1.25, 1.36; o = [slab('seat', rrect(W, D, .06), H - .12, H, w, 'ease', .02)]; 
    for sx in (-1, 1):
        for sy in (-1, 1): o.append(bar('leg', (sx * (W / 2 - .12), sy * (D / 2 - .1), 0), (sx * (W / 2 - .3), sy * (D / 2 - .2), H - .1), .1, .1, w, a1=.15))
        o.append(wbox('ap', sx * (W / 2 - .29) - .045, sx * (W / 2 - .29) + .045, -D / 2 + .2, D / 2 - .2, H - .28, H - .11, w, .008)); o.append(bar('st', (sx * (W / 2 - .19), -D / 2 + .15, .5), (sx * (W / 2 - .19), D / 2 - .15, .5), .08, .08, w))
    o += [pipe('sl', [(-W / 2 + .17, y, .53), (W / 2 - .17, y, .53)], .03, w, res=10) for y in np.linspace(-D / 2 + .22, D / 2 - .22, 6)] + [wbox('ap', -W / 2 + .3, W / 2 - .3, s * (D / 2 - .22) - .035, s * (D / 2 - .22) + .035, H - .26, H - .11, w, .008) for s in (-1, 1)]
    c = moved(cushion('pad', W - .12, D - .1, .13, 'fabric_beige', crown=.055, rc=.07, seed=2, n=(36, 12), bulge=.012, bottom=False, tuft=[(x, 0) for x in (-1.2, -.4, .4, 1.2)]), 0, 0, H - .002); return fit([wood(join(o, 'frame'), 'Frame'), cov(c, 'Cushion')], 48, 15, 18)
def bed_bench():
    """Velvet bench with channelled sides and scrolled ends, brass feet."""
    m = 'vel_forest'; W, D = 52 * i, 19 * i; z0 = .5; o = [softbox('body', W - .5, D - .1, .5, m, r=.06, n=(20, 8, 4), wob=.003, z=z0 + .014)]
    for s in (-1, 1): o += _l(roll_arm(m, s * (W / 2 - .28), s, -D / 2 + .07, D / 2 - .07, z0, 1.42, .23, .28))
    for s in (-1, 1): t = tufted('ch', W - .72, .42, m, sx=.24, kind='channel', crown=.05, res=6, buttons=False, edge=.03); moved(t, 0, -D / 2 + .06, z0 + .04); (moved(t, rz=PI) if s > 0 else None); o.append(t)
    o.append(moved(cushion('seat', W - .84, D - .06, .3, m, crown=.1, rc=.07, seed=3, n=(26, 12), bottom=False), 0, 0, z0 + .48))
    f = join([lathe('foot', [(.003, 0), (.035, 0), (.04, .015), (.05, .3), (.085, .44), (.09, z0 + .02), (.003, z0 + .02)], 'brass', 18, sx * (W / 2 - .34), sy * (D / 2 - .24)) for sx in (-1, 1) for sy in (-1, 1)], 'feet'); return fit([cov(join(o, 'body')), slot(f, 'metal', 'Feet')], 52, 19, 23)

# ================================================================ dining chairs
def bow(name, w, y, z, h, t, m, sag=.1, n=12, lean=0, mid=0):
    """Curved back slat. mid: extra height in the middle."""
    P = []
    for k in range(n + 1): u = k / n * 2 - 1; q = 1 - u * u; hh = h + mid * q; P.append([(u * w / 2, y + sag * q + dy + lean * dz, z + dz) for dy, dz in ((-t / 2, 0), (-t / 2, hh * .5), (-t / 2, hh), (t / 2, hh), (t / 2, hh * .5), (t / 2, 0))])
    return grain(loft(name, P, m, sharp_deg=40), 0)
def dine_slat():
    """Solid oak, curved slats, shaped wood seat."""
    w = OAK; o = []; zs = 1.44
    for s in (-1, 1): o += [lathe('fl', [(.003, 0), (.045, 0), (.05, .015), (.075, 1.0), (.07, 1.36), (.003, 1.37)], w, 16, s * .72, -.7), pipe('bl', [(s * .66, .84, 0), (s * .67, .74, .7), (s * .68, .7, 1.4), (s * .7, .76, 2.0), (s * .72, .94, 2.72)], .062, w, res=12, bend=5), pipe('sr', [(s * .72, -.7, .72), (s * .67, .74, .72)], .034, w, res=10), wbox('sa', s * .69 - .035, s * .69 + .035, -.68, .7, 1.22, 1.38, w, .008)]
    o += [wbox('fa', -.7, .7, -.735, -.665, 1.22, 1.38, w, .008), wbox('ba', -.66, .66, .66, .73, 1.22, 1.38, w, .008), pipe('hs', [(-.7, 0, .72), (.7, 0, .72)], .03, w, res=10)]
    S = slab('seat', [(x * (1 - .05 * (y + .8) / 1.6), y) for x, y in rrect(1.66, 1.62, .16, 6, 0, -.02)], zs - .1, zs, w, 'ease', .03, along=1); o.append(S)
    for z, h in ((1.86, .14), (2.14, .14), (2.42, .3)): o.append(bow('slat', 1.42, .72 + (z - 1.8) * .25, z, h, .05, w, .1, lean=.25, mid=.03 if h > .2 else 0))
    c = moved(cushion('pad', 1.5, 1.44, .1, 'fabric_cream', crown=.06, rc=.14, seed=2, n=(14, 14), bulge=.012, bottom=False), 0, -.03, zs - .003); return fit([wood(join(o, 'frame'), 'Frame'), cov(c, 'Seat pad')], 20, 22.5, 33)
def canepanel(w, h, m, pitch=.052, t=.012, th=.003):
    """Woven cane as real strands: uprights, crossings and both diagonals, in the x-z plane centred on the origin."""
    V, F = [], []
    def strip(a, b, y, hw):
        a, b = np.array(a), np.array(b); d = b - a; L = np.linalg.norm(d)
        if L < .02: return
        n = np.array([-d[1], d[0]]) / L * hw; k = len(V)
        for q in (a + n, a - n, b - n, b + n): V.append((q[0], y - th, q[1]))
        for q in (a + n, a - n, b - n, b + n): V.append((q[0], y + th, q[1]))
        F.extend([(k, k + 1, k + 2, k + 3), (k + 7, k + 6, k + 5, k + 4)])
    x0, z0 = w / 2, h / 2; nx, nz = round(w / pitch), round(h / pitch)
    for k in range(nx + 1): x = -x0 + w * k / nx; strip((x, -z0), (x, z0), -.002, t * .42)
    for k in range(nz + 1): z = -z0 + h * k / nz; strip((-x0, z), (x0, z), .002, t * .42)
    p2 = pitch * 1.0
    for sg in (1, -1):
        c = -x0 - z0
        while c < x0 + z0:
            pts = []                                        # x - sg z = c clipped to the panel
            for z in (-z0, z0):
                x = c + sg * z
                if -x0 <= x <= x0: pts.append((x, z))
            for x in (-x0, x0):
                z = (x - c) * sg
                if -z0 < z < z0: pts.append((x, z))
            if len(pts) >= 2: strip(pts[0], pts[1], .005 * sg, t * .5)
            c += p2
    return K.mesh('cane', V, F, m)
def dine_cane():
    """Walnut frame, a cane back panel, upholstered seat."""
    w = WAL; o = []; zs = 1.4; ln = .2
    for s in (-1, 1): o += [bar('fl', (s * .74, -.74, 0), (s * .74, -.7, 1.4), .085, .085, w, a1=.13), bar('bl', (s * .72, .98, 0), (s * .72, .72, 1.4), .085, .1, w, a1=.12, b1=.13), bar('bu', (s * .72, .72, 1.38), (s * .72, .72 + ln * 1.24, 2.62), .12, .11, w, a1=.09, b1=.08), wbox('sa', s * .74 - .04, s * .74 + .04, -.7, .72, 1.2, 1.38, w, .008)]
    o += [wbox('fa', -.74, .74, -.755, -.67, 1.2, 1.38, w, .008), wbox('ba', -.72, .72, .68, .76, 1.2, 1.38, w, .008)]
    y = lambda z: .72 + ln * (z - 1.38)
    for z, h in ((1.8, .1), (2.52, .12)): b = wbox('r', -.69, .69, -.045, .045, z, z + h, w, .012, along=0); warp(b, lambda v: (v.x, v.y + y(v.z), v.z)); o.append(b)
    p = canepanel(1.34, .68, 'cane_natural'); warp(p, lambda v: (v.x, v.y + y(v.z + 2.2), v.z + 2.2)); r = join([bar('spl', (s * .648, y(1.86), 1.86), (s * .648, y(2.54), 2.54), .03, .05, w, bevel=.006) for s in (-1, 1)], 'spl'); o.append(r)
    c = moved(cushion('seat', 1.56, 1.5, .16, 'tweed_ivory', crown=.09, rc=.1, seed=2, n=(16, 16), bulge=.02, sag=.01, bottom=False), 0, -.03, zs - .03); return fit([wood(join(o, 'frame'), 'Frame'), label(p, 'Cane'), cov(c, 'Seat')], 20, 22, 32)
def dine_velvet():
    """Curved channel back that hugs the seat, velvet, brass-tipped legs."""
    m = 'vel_midnight'; z0 = 1.12; R = .8; o = []; A = 1.62
    def P(x, z, out): a = x / R; k = max(0, 1 - (abs(a) / A) ** 2.6); h = (.34 + 1.02 * k) * z; rr = R + .02 + .17 * z * (.4 + .6 * k) - out; return (rr * math.sin(a) * 1.02, rr * math.cos(a) + .02, z0 + .26 + h)
    t = tufted('in', 2 * R * A, 1, m, sx=.2, kind='channel', crown=.05, res=6, buttons=False, place=P, edge=.05); aim(t, False); o.append(t); X = np.linspace(-R * A, R * A, 49)
    s = aim(surface('out', [[P(x, z, -.1) for z in np.linspace(-.22, 1, 7)] for x in X], m)); o.append(sharp(s, 80))
    rim = [P(-R * A, z, -.04) for z in np.linspace(-.22, 1, 6)[:-1]] + [P(x, 1, -.04) for x in X] + [P(R * A, z, -.04) for z in np.linspace(1, -.22, 6)[1:]]; o.append(pipe('rim', rim, .055, m, res=10))
    o.append(sharp(slab('pan', rrect(1.6, 1.62, .55, 9), z0, z0 + .24, m, 'ease', .07, 4), 80)); o.append(moved(cushion('seat', 1.58, 1.62, .2, m, crown=.12, rc=.4, seed=3, bulge=.03, n=(18, 18), bottom=False), 0, -.06, z0 + .2))
    L = []; tips = []
    for sx in (-1, 1):
        for sy in (-1, 1): L.append(leg('leg', sx * .62, sy * .62, z0 + .04, 'black_metal', r=.055, r1=.032, splay=(sx * .12, sy * .16))); k = lambda z: 1 - z / (z0 + .04); tips.append(warp(lathe('tip', [(.003, 0), (.034, 0), (.036, .01), (.041, .2), (.036, .205)], 'brass', 16), lambda v, sx=sx, sy=sy: (v.x + sx * .62 + sx * .12 * k(v.z), v.y + sy * .62 + sy * .16 * k(v.z), v.z)))
    return fit([cov(join(o, 'body')), label(join(L, 'legs'), 'Legs'), label(join(tips, 'tips'), 'Brass tips')], 24, 24, 33)
def dine_chrome():
    """Two bent chrome loops, a floating pill-shaped back and a drum seat."""
    m = 'hide_cream'; o = []; r = .037
    for s in (-1, 1): o.append(pipe('loop', bent([(s * .74, -.88, r), (s * .74, .86, r), (s * .74, .66, 1.3), (s * .74, -.7, 1.3)], .16, 7, True), r, 'chrome', res=10, cyclic=True))
    o.append(pipe('hoop', [(-.62, .1, 1.3), (-.62, .5, 1.32), (-.62, .68, 1.52), (-.6, .8, 2.0), (-.52, .9, 2.42), (-.3, .93, 2.52), (.3, .93, 2.52), (.52, .9, 2.42), (.6, .8, 2.0), (.62, .68, 1.52), (.62, .5, 1.32), (.62, .1, 1.3)], r, 'chrome', res=10, bend=5)); o += [pipe('x', [(-.74, y, 1.3), (.74, y, 1.3)], r * .85, 'chrome', res=8) for y in (-.3, .3)]
    c = [moved(cushion('seat', 1.62, 1.56, .24, m, crown=.09, rc=.36, seed=2, bulge=.05, n=(18, 18)), 0, -.08, 1.33), stood(cushion('bk', 1.52, .74, .2, m, crown=.08, rc=.34, seed=4, bulge=.045, n=(18, 12), shape=lambda q: (q.x, q.y, q.z + .13 * q.x * q.x)), 0, .8, 1.98, lean=.17)]; return fit([slot(join(o, 'frame'), 'metal', 'Frame'), cov(join(c, 'pads'), 'Seat and back')], 21, 22.5, 34)

# ================================================================ stools (the raised kitchen bar is about 44 in high: seats at 29 to 30 in)
def stool_wood():
    """Walnut, low curved back, padded seat, brass foot rail."""
    w = WAL; H = 2.36; o = []
    for sx in (-1, 1): o += [bar('fl', (sx * .72, -.72, 0), (sx * .56, -.52, H), .085, .085, w, a1=.12), pipe('bl', [(sx * .74, .76, 0), (sx * .66, .62, 1.2), (sx * .6, .54, 2.2), (sx * .62, .6, 2.7), (sx * .66, .7, 3.02)], .055, w, res=12, bend=5)]
    f = lambda z, y0, y1: y0 + (y1 - y0) * z / H; z = .72; o += [bar('s', (sx * .665, -.655, 1.05), (sx * .672, .64, 1.05), .055, .09, w) for sx in (-1, 1)] + [bar('s', (-.66, .665, 1.0), (.66, .665, 1.0), .055, .09, w)]
    o += [wbox('ap', -.56, .56, s * .53 - .035, s * .53 + .035, H - .2, H - .02, w, .008) for s in (-1, 1)] + [wbox('ap', s * .57 - .035, s * .57 + .035, -.52, .52, H - .2, H - .02, w, .008) for s in (-1, 1)]; o.append(bow('back', 1.36, .62, 2.76, .32, .055, w, .16, lean=.22, mid=.05, n=16))
    rail = pipe('rail', [(-.665, -.66, z), (.665, -.66, z)], .036, 'brass', res=12); c = moved(cushion('seat', 1.36, 1.28, .17, 'hide_cognac', crown=.1, rc=.22, seed=2, bulge=.025, n=(16, 16), bottom=False), 0, -.01, H - .03); return fit([wood(join(o, 'frame'), 'Frame'), label(rail, 'Foot rail'), cov(c, 'Seat')], 19, 19, 38)
def stool_chrome():
    """Swivel stool: chrome pedestal, fluted band round a thick round seat, half-moon back."""
    m = 'vel_saffron'; z0 = 2.14; R = .7; o = [lathe('band', [(.02, z0), (R - .03, z0), (R, z0 + .03), (R, z0 + .26), (R - .03, z0 + .29)], m, 96, rib=.022, ribn=32, sharp_deg=80), moved(round_cush(1.36, 1.36, .12, m, crown=.12, bulge=.03, seed=2, n=(18, 18), bottom=False), 0, 0, z0 + .28)]
    def P(x, z, out): a = x / .74; k = max(0, 1 - (abs(a) / 1.3) ** 2.2); rr = .72 + .12 * z - out; return (rr * math.sin(a), rr * math.cos(a), z0 + .46 + (.2 + .42 * k ** .8) * z)
    t = tufted('in', 2 * .74 * 1.3, 1, m, sx=.16, kind='channel', crown=.04, res=6, buttons=False, place=P, edge=.04); aim(t, False); X = np.linspace(-.74 * 1.3, .74 * 1.3, 37); s = aim(surface('out', [[P(x, z, -.09) for z in np.linspace(0, 1, 5)] for x in X], m))
    rim = [P(x, 1, -.035) for x in X] + [P(x, 0, -.035) for x in X[::-1]]; o += [t, sharp(s, 80), pipe('rim', rim, .05, m, res=9, cyclic=True)]
    c = [lathe('ped', [(.003, 0), (.74, 0), (.76, .015), (.75, .035), (.45, .07), (.16, .12), (.095, .2), (.085, .5), (.085, 1.2), (.062, 1.22), (.062, z0 - .1), (.3, z0 - .06), (.32, z0 + .01), (.003, z0 + .01)], 'chrome', 48, sharp_deg=45), pipe('foot', [(.52 * math.cos(a), .52 * math.sin(a), .82) for a in np.linspace(0, TAU, 40, endpoint=False)], .034, 'chrome', res=10, cyclic=True)] + [pipe('sp', [(.07 * math.cos(a), .07 * math.sin(a), .82), (.5 * math.cos(a), .5 * math.sin(a), .82)], .022, 'chrome', res=8) for a in (0, TAU / 3, 2 * TAU / 3)] + [pipe('arm', [(s * .3, .5, z0 + .02), (s * .3, .82, z0 + .08), (s * .3, .85, z0 + .5), (s * .3, .84, z0 + .7)], .026, 'chrome', res=8, bend=4) for s in (-1, 1)]
    return fit([cov(join(o, 'seat')), slot(join(c, 'base'), 'metal', 'Base')], 21.5, 20.5, 39)
def stool_woven():
    """Backless saddle stool, oak with a woven rope seat."""
    w = OAK; H = 2.42; o = []
    for sx in (-1, 1):
        for sy in (-1, 1): o.append(bar('leg', (sx * .7, sy * .58, 0), (sx * .6, sy * .42, H + .06), .085, .085, w, a1=.115))
        x = lambda z: .7 - .1 * z / H; y = lambda z: .58 - .16 * z / H; o += [bar('s', (sx * x(z), -y(z), z), (sx * x(z), y(z), z), .06, .08, w) for z in (1.0, 1.7)]
    o += [bar('s', (-x(z), s * y(z), z), (x(z), s * y(z), z), .06, .09, w) for z, s in ((.72, -1), (.72, 1))]
    P = []
    for k in range(25):
        u = k / 24 * 2 - 1; row = []
        for q in range(20): a = TAU * q / 20; row.append((u * .69, .5 * math.copysign(abs(math.cos(a)) ** .5, math.cos(a)), H + .07 * u * u + .06 * math.copysign(abs(math.sin(a)) ** .7, math.sin(a)) + .004 * math.sin(k * PI)))
        P.append(row)
    s = sharp(turn_uv(surface('seat', P, 'st_weave', closev=True, cap0=True, cap1=True)), 60); r = [pipe('r', [(sg * .66, -.44, H + .07), (sg * .66, .44, H + .07)], .06, w, res=10) for sg in (-1, 1)]; return fit([wood(join(o + r, 'frame'), 'Frame'), slot(s, 'fabric', 'Woven seat')], 18, 15, 30)
def office():
    """Task chair: knitted back on a slim frame, padded seat, five-star base."""
    b = 'plastic_black'; f = 'tweed_smoke'; o = []; me = []
    for k in range(5): a = PI / 2 + TAU * k / 5; c, s = math.cos(a), math.sin(a); q = bar('arm', (.1 * c, .1 * s, .36), (.98 * c, .98 * s, .22), .14, .1, 'steel_brushed', bevel=.02, a1=.09, b1=.06); me.append(q); o.append(castor('cast', 1.0 * c, 1.0 * s, b, .085))
    me.append(lathe('hub', [(.003, .28), (.13, .28), (.14, .3), (.13, .42), (.075, .44), (.075, .9), (.045, .92), (.045, 1.24), (.003, 1.24)], 'steel_brushed', 24)); o += [wbox('mech', -.3, .3, -.3, .42, 1.2, 1.36, b, .03), pipe('lev', [(.2, 0, 1.27), (.72, 0, 1.25)], .018, b, res=8)]
    o.append(softbox('pan', 1.6, 1.54, .1, b, r=.045, n=(10, 10, 2), wob=0, z=1.34, shape=lambda q: (q.x, q.y - .02, q.z))); st = moved(cushion('seat', 1.66, 1.6, .2, f, crown=.08, rc=.3, seed=2, bulge=.04, welt=.01, n=(18, 18), front=.08, shape=lambda q: (q.x, q.y, q.z + .05 * (abs(q.x) / .8) ** 2.5)), 0, -.03, 1.41)
    y = lambda z: .74 + .1 * math.sin((z - 1.6) * 2.2) * 1 + .16 * (z - 1.6); hw = lambda t: .66 + .1 * math.sin(PI * t) - .06 * t; P = []
    for k in range(21): t = k / 20; z = 1.78 + 1.24 * t; P.append([(u * hw(t), y(z) - .14 * u * u, z) for u in np.linspace(-1, 1, 17)])
    m = surface('mesh', P, 'mesh_black'); m.data.flip_normals() if np.mean([p.normal.y for p in m.data.polygons]) > 0 else None; m = twosided(m, .02); rim = [P[0][j] for j in range(0, 17)] + [P[k][16] for k in range(1, 21)] + [P[20][j] for j in range(15, -1, -1)] + [P[k][0] for k in range(19, 0, -1)]; o.append(pipe('rim', [(x, yy + .01, z) for x, yy, z in rim], .034, b, res=8, cyclic=True))
    o.append(pipe('spine', [(0, .3, 1.27), (0, .8, 1.28), (0, .96, 1.5), (0, y(2.0) + .1, 2.0), (0, y(2.4) + .03, 2.4)], .05, b, res=10, bend=5)); o.append(wbox('bar', -.62, .62, y(2.36) - .02, y(2.36) + .06, 2.32, 2.42, b, .015)); warp(o[-1], lambda v: (v.x, v.y - .14 * (v.x / .72) ** 2, v.z))
    for s in (-1, 1): o += [pipe('ab', [(s * .3, .1, 1.3), (s * .86, .1, 1.31), (s * .94, .1, 1.42), (s * .94, .08, 2.06)], .036, b, res=8, bend=4), softbox('pad', .24, .84, .09, b, r=.042, n=(5, 10, 3), wob=0, z=2.05, shape=lambda q, s=s: (q.x + s * .94, q.y - .02, q.z))]
    return fit([label(join(o, 'frame'), 'Frame'), label(join(me, 'base'), 'Base'), label(m, 'Mesh back'), cov(st, 'Seat')], 25, 25, 37)
ITEMS = {'sofa-loveseat': loveseat, 'sofa-low-3': low3, 'sofa-deep-3': deep3, 'sectional-right': lambda: sectional(1), 'sectional-left': lambda: sectional(-1), 'sofa-crescent': curved, 'sofa-buttoned': tuft_sofa, 'sofa-sleeper': sleeper,
         'chair-wood-lounge': wood_lounge, 'chair-barrel': barrel, 'chair-wing': wing, 'chair-rattan': rattan, 'chair-pod': pod, 'chair-slipper': slipper, 'chair-sling': sling, 'recliner': recliner,
         'ottoman-round': ottoman, 'pouf-leather': pouf, 'bench-entry': entry_bench, 'bench-bed-end': bed_bench,
         'dining-slat': dine_slat, 'dining-cane': dine_cane, 'dining-velvet': dine_velvet, 'dining-chrome': dine_chrome, 'stool-bar-wood': stool_wood, 'stool-bar-swivel': stool_chrome, 'stool-bar-woven': stool_woven, 'chair-office': office}
