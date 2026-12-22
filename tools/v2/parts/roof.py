"""The roof as numbers: which planes there are, where each block of roof stands, and what lies under it. No meshes here.
exterior.py builds the shingles, eaves and gables from it; shell.py and others ask it how much room there is under the roof.

Read by eye from photos, front and above. Plan positions are good to about 1 ft, heights to about 0.7 ft. Nobody has put a tape on it.
  main    two long hips under one north-south ridge, low eaves (9.0) south, west and over the north wing
  garage  gable to the street, low eave
  dining  hip end behind the portico, eave 3 ft higher
  living  gable to the street; its north slope is the main north slope carried down to a middle eave (10.85)
  portico small gable in front of the doors; its south slope is the living gable's south slope carried on
A block's top is the lowest of its planes; the roof is the highest block over a point. Every ridge, hip and valley falls out of that."""
LOW, HIGH = 9.0, 12.0                     # eave heights at the shingle edge
NS, EW, FR = .5, 12 / 29.5, 9.0 / 17.5    # slopes: north and south faces 6/12, long east and west faces about 5/12, the dining hip's street face also about 6/12
X0, XN, XW = -1.5, 57.4, 61.1             # eave lines: south, north (front part), north wing
YE, YW, YWING = -1.5, 57.5, 23            # eave lines: front, lanai; where the north wing starts
GX1, GYF = 21.5, -3.5                     # garage gable: north eave, front edge
DX, DY = 19.1, -1.5                       # dining block: south eave, front eave
LX, LY = 29.1, -1.75                      # living and portico blocks: south eave; front edge of the living gable
PX1, PYF = 42.0, -2.9                     # portico: north eave, front edge
YS, XS = 47.9, 12.8                       # rear edge of the south wing, south edge of the lanai roof
YNW, XNW = 52.4, 50.4                     # rear edge of the north wing, north edge of the lanai roof
KX, KY = 19.62, .47                       # where the garage roof stops against the taller dining walls

S = (NS, 0, LOW - NS * X0); N = (-NS, 0, LOW + NS * XW); W = (0, -EW, LOW + EW * YW); E = (0, EW, LOW - EW * YE)
GN = (-NS, 0, LOW + NS * GX1)
DS = (NS, 0, HIGH - NS * DX); DF = (0, FR, HIGH - FR * DY)
VS = (NS, 0, HIGH - NS * LX); PN = (-NS, 0, HIGH + NS * PX1)
PLANES = [S, N, W, E, GN, DS, DF, VS, PN]
MAIN, WING = ((X0, XN, YE, YW), [S, N, W, E]), ((XN, XW, YWING, YW), [N, W])
GARAGE = ((X0, GX1, GYF, 14), [S, GN])
DINING = ((DX, XN, DY, YW), [DS, DF, N, W])
LIVING = ((LX, XN, LY, 20), [VS, N])
PORTICO = ((LX, PX1, PYF, 20), [VS, PN])
SOLIDS = [MAIN, WING, GARAGE, DINING, LIVING, PORTICO]
CUTBACK = [(X0 - 2, XS, YS, YW + 3), (XNW, XW + 2, YNW, YW + 3)]
# lower roof that runs on under a higher overhang until it meets a wall: (plan rectangle, blocks, plane of the roof above it)
UNDER = [((DX, GX1, DY, KY), [GARAGE], DS), ((DX, KX, KY, 7), [MAIN, GARAGE], DS), (((LX + PX1) / 2, PX1, LY, -.73), [PORTICO], VS)]
RIDGE = LOW + EW * (YW - YE) / 2          # 21.0
GARX, PORX, LIVX = (X0 + GX1) / 2, (LX + PX1) / 2, (N[2] - VS[2]) / (2 * NS)     # gable centre lines
SKY, SKYL, SKYW = [(22.2, 42.0), (28.1, 42.0), (34.0, 42.0)], 3.6, 2.0            # skylight centres, length up the slope in plan, width
HEADROOM = .7                                     # ceilings stay at least this far under the top of the shingles

def pz(p, x, y): return p[0] * x + p[1] * y + p[2]
def in_cut(x, y): return any(a < x < b and c < y < d for a, b, c, d in CUTBACK)
def top_of(blocks, x, y, eps=1e-5):
    v = [min(pz(p, x, y) for p in pl) for (x0, x1, y0, y1), pl in blocks if x0 - eps <= x <= x1 + eps and y0 - eps <= y <= y1 + eps]
    return max(v) if v else None
def roof_h(x, y):
    """Top of shingles over a plan point (the roof you would land on), or None outside the roof."""
    return None if in_cut(x, y) else top_of(SOLIDS, x, y)
def under_h(x, y):
    """Lower roof beneath a higher overhang, or None where there is only one roof."""
    for (x0, x1, y0, y1), bl, over in UNDER:
        if x0 < x < x1 and y0 < y < y1 and pz(over, x, y) > top_of(bl, x, y): return top_of(bl, x, y)
    return None

# ---------- ceilings that slope ----------
# Each rule: room -> function of X, Y. What photos show, and what is a guess:
#  dining, living: dining.jpg shows the ceiling low over the window and rising inward. The rise and the top are scaled by eye; living is assumed to match.
#  bed2: it slopes; how much and which way are guesses (rising inward from the window, under the same roof slope), about 10 ft on average.
#  great room (kitchen, gallery, family): kitchen3.jpg, skylights.jpg: falls toward the slider wall and meets it about 4.5 ft above the slider head.
GREAT = (0, -.25, 11 + .25 * 46.3); GREAT_TOP = 14.0
SLOPED = {'dining': ((0, .28, 10 - .28 * 1.2), 11.6), 'living': ((0, .28, 10.0), 11.0), 'bed2': ((-.15, 0, 9.2 + .15 * 55.7), 99)}
def ceil_h(x, y, ch, room=None):
    """Finished ceiling over a plan point for a room whose nominal ceiling is ch."""
    if room in SLOPED: p, top = SLOPED[room]; ch = min(pz(p, x, y), top)
    elif ch > 12.4 and 20 <= x <= 39.1 and 12.4 < y <= 46.4: ch = min(GREAT_TOP, max(11.0, pz(GREAT, x, y)))
    r = roof_h(x, y); return ch if r is None else min(ch, r - HEADROOM)
