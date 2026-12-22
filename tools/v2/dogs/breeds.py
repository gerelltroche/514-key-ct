"""Shapes of the two dogs. Feet. x = the dog's left, y = up, z = the way it faces (three.js frame at rot 0).
Everything is a list of rounded cones: P(bone, from, to, r0, r1). The surface is their smooth union; `fur` is hair length, `comb` the way hair lies.
Sizes follow the published breed standards: standard poodle square (length = height), about 23 in at the withers, elbow just above half
height, muzzle as long as the skull; shih tzu at most 10.5 in, longer than tall, big round head, muzzle about 1 in, tail carried over the back."""
DOWN, BACK = (0, -1, -.15), (0, -.35, -1)

def P(bone, a, b, r0, r1, fur=.05, comb=BACK, k=.05, s=(1, 1, 1), patch=0, point=0, mirror=False, curl=1, part='body'):
    return dict(bone=bone, a=a, b=b, r0=r0, r1=r1, fur=fur, comb=comb, k=k, s=s, patch=patch, point=point, mirror=mirror, curl=curl, part=part)

def risa():
    J = dict(  # joint: (parent, position)
        root=(None, (0, 0, 0)), hips=('root', (0, 1.60, -.52)), spine1=('hips', (0, 1.63, -.26)), spine2=('spine1', (0, 1.62, .04)), chest=('spine2', (0, 1.60, .34)),
        neck1=('chest', (0, 1.64, .66)), neck2=('neck1', (0, 1.94, .80)), head=('neck2', (0, 2.24, .93)), jaw=('head', (0, 2.27, 1.10)),
        tail1=('hips', (0, 1.72, -.84)), tail2=('tail1', (0, 1.87, -.92)), tail3=('tail2', (0, 2.03, -.98)), tail4=('tail3', (0, 2.20, -1.02)),
        earL1=('head', (.135, 2.40, 1.02)), earL2=('earL1', (.185, 2.21, 1.01)),
        armL=('chest', (.19, 1.30, .70)), foreL=('armL', (.205, 1.06, .42)), handL=('foreL', (.19, .40, .47)), pawFL=('handL', (.19, .11, .51)),
        thighL=('hips', (.15, 1.50, -.54)), shinL=('thighL', (.20, 1.06, -.32)), hockL=('shinL', (.18, .50, -.86)), pawHL=('hockL', (.18, .11, -.80)))
    B, L = .05, .062
    prims = [
        P('chest', (0, 1.42, .56), (0, 1.43, .16), .315, .31, B, s=(.70, 1, 1), k=.1), P('chest', (0, 1.66, .56), (0, 1.72, .2), .15, .13, B, k=.1),
        P('chest', (0, 1.38, .74), (0, 1.40, .6), .19, .22, B, (0, -1, .1), k=.1, s=(.85, 1, 1)),
        P('spine2', (0, 1.46, .16), (0, 1.52, -.08), .30, .26, B, s=(.74, 1, 1), k=.1), P('spine1', (0, 1.52, -.08), (0, 1.57, -.34), .255, .22, B, s=(.8, 1, 1), k=.1),
        P('hips', (0, 1.57, -.34), (0, 1.54, -.66), .235, .225, B, s=(.86, 1, 1), k=.1), P('hips', (0, 1.72, -.2), (0, 1.70, -.62), .11, .12, B, k=.1),
        P('armL', (.12, 1.66, .46), (.19, 1.30, .68), .13, .13, B, DOWN, k=.09, mirror=True), P('armL', (.19, 1.30, .68), (.205, 1.08, .43), .135, .115, B, DOWN, k=.08, mirror=True),
        P('foreL', (.205, 1.08, .43), (.19, .62, .455), .10, .076, L, DOWN, k=.05, mirror=True), P('foreL', (.19, .62, .455), (.19, .42, .47), .076, .072, L, DOWN, k=.05, mirror=True),
        P('handL', (.19, .42, .47), (.19, .20, .50), .070, .068, L, DOWN, k=.04, mirror=True), P('handL', (.19, .20, .50), (.19, .12, .52), .058, .055, .007, DOWN, k=.02, mirror=True, curl=0),
        P('thighL', (.13, 1.50, -.52), (.185, 1.14, -.40), .20, .135, B, DOWN, k=.09, s=(.66, 1, 1), mirror=True), P('thighL', (.14, 1.48, -.72), (.18, 1.18, -.58), .14, .10, B, DOWN, k=.08, s=(.75, 1, 1), mirror=True),
        P('shinL', (.195, 1.08, -.36), (.185, .78, -.60), .108, .082, L, DOWN, k=.06, mirror=True), P('shinL', (.185, .78, -.60), (.18, .52, -.84), .080, .062, L, DOWN, k=.05, mirror=True),
        P('hockL', (.18, .52, -.84), (.18, .21, -.82), .062, .066, L, DOWN, k=.04, mirror=True), P('hockL', (.18, .21, -.82), (.18, .12, -.79), .054, .052, .007, DOWN, k=.02, mirror=True, curl=0),
        P('neck1', (0, 1.60, .62), (0, 1.92, .80), .205, .165, B, (0, -1, -.3), k=.1), P('neck2', (0, 1.92, .80), (0, 2.26, .94), .16, .135, .045, (0, -1, -.3), k=.08), P('neck1', (0, 1.68, .42), (0, 1.94, .72), .13, .12, B, BACK, k=.12),
        # head: clean face, topknot
        P('head', (0, 2.36, .98), (0, 2.37, 1.12), .142, .118, .012, BACK, k=.05, s=(.98, 1, 1), curl=.2), P('head', (0, 2.33, 1.12), (0, 2.285, 1.50), .092, .060, .007, BACK, k=.05, s=(.86, 1, 1), curl=0, point=.6),
        P('head', (0, 2.325, 1.44), (0, 2.315, 1.53), .044, .040, .005, BACK, k=.03, curl=0, point=.8), P('head', (.045, 2.265, 1.2), (.036, 2.255, 1.47), .046, .036, .006, BACK, k=.03, mirror=True, curl=0, point=.7),
        P('head', (.07, 2.30, 1.04), (.05, 2.29, 1.16), .07, .05, .008, BACK, k=.05, mirror=True, curl=0),
        P('head', (.058, 2.405, 1.165), (.03, 2.40, 1.13), .034, .04, .008, BACK, k=.03, mirror=True, curl=0),
        P('head', (0, 2.50, .93), (0, 2.525, 1.07), .165, .145, .055, (0, .6, -.2), k=.035, s=(.95, 1, 1)), P('head', (0, 2.38, .84), (0, 2.46, .88), .13, .15, .05, (0, -.4, -1), k=.06),
        # ears: long, wide, hanging, feathered
        P('earL1', (.125, 2.42, .99), (.19, 2.24, 1.0), .085, .115, .05, (.12, -1, 0), k=.02, s=(.38, 1, 1), mirror=True, patch=1, point=.8, part='ear'),
        P('earL2', (.19, 2.24, 1.0), (.215, 2.00, 1.0), .115, .125, .06, (.05, -1, 0), k=.03, s=(.38, 1, 1), mirror=True, patch=1, point=1, part='ear'),
        # tail: short clean base, plume
        P('tail1', (0, 1.68, -.74), (0, 1.87, -.92), .075, .048, .02, (0, 1, -.3), k=.05), P('tail2', (0, 1.87, -.92), (0, 2.03, -.98), .046, .05, .022, (0, 1, -.1), k=.02),
        P('tail3', (0, 2.05, -.985), (0, 2.18, -1.02), .075, .10, .055, (0, 1, -.1), k=.04), P('tail4', (0, 2.18, -1.02), (0, 2.27, -1.045), .105, .085, .06, (0, 1, -.1), k=.03),
        # lower jaw, its own closed surface so the mouth can open
        P('jaw', (0, 2.235, 1.10), (0, 2.225, 1.44), .046, .030, .006, BACK, k=.03, s=(1.05, 1, 1), curl=0, point=.6, part='jaw')]
    toes = lambda bone, z, x: [P(bone, (x + dx, .055, z + dz), (x + dx * 1.15, .042, z + dz + .075), .038, .031, .004, BACK, k=.012, mirror=True, curl=0) for dx, dz in ((-.052, .0), (-.018, .035), (.018, .035), (.052, .0))] + [P(bone, (x, .10, z - .05), (x, .05, z - .01), .052, .045, .005, BACK, k=.03, mirror=True, curl=0)]
    prims += toes('pawFL', .545, .19) + toes('pawHL', -.765, .18)
    return dict(id='risa', J=J, prims=prims, vox=.0125, verts=6400, eye=dict(at=(.066, 2.392, 1.198), r=.0235, dir=(.62, .08, 1), socket=.026), nose=dict(at=(0, 2.318, 1.572), w=.040, h=.032, d=.030),
        claws=[('pawFL', .19, .545), ('pawHL', .18, -.765)], collar=dict(bone='neck1', at=(0, 1.82, .755), n=(0, .90, .40), r=.190, h=.07), mouth=(0, 2.225, 1.30), withers=1.92)

def mud():
    J = dict(root=(None, (0, 0, 0)), hips=('root', (0, .56, -.28)), spine1=('hips', (0, .58, -.14)), spine2=('spine1', (0, .58, .02)), chest=('spine2', (0, .57, .17)),
        neck1=('chest', (0, .62, .32)), neck2=('neck1', (0, .71, .40)), head=('neck2', (0, .81, .47)), jaw=('head', (0, .82, .62)),
        tail1=('hips', (0, .65, -.44)), tail2=('tail1', (0, .75, -.51)), tail3=('tail2', (0, .87, -.55)), tail4=('tail3', (0, .99, -.57)),
        earL1=('head', (.165, .985, .52)), earL2=('earL1', (.225, .87, .53)),
        armL=('chest', (.12, .47, .33)), foreL=('armL', (.135, .36, .20)), handL=('foreL', (.13, .15, .235)), pawFL=('handL', (.13, .055, .25)),
        thighL=('hips', (.11, .50, -.30)), shinL=('thighL', (.14, .34, -.19)), hockL=('shinL', (.13, .18, -.40)), pawHL=('hockL', (.13, .055, -.36)))
    B, L = .052, .056
    prims = [
        P('chest', (0, .49, .26), (0, .50, .10), .195, .195, B, s=(.98, 1, 1), k=.08), P('chest', (0, .46, .36), (0, .48, .28), .13, .14, B, (0, -1, .2), k=.08, s=(1.05, 1, 1)), P('chest', (0, .62, .26), (0, .62, .1), .11, .11, B, k=.08),
        P('spine2', (0, .50, .10), (0, .505, -.06), .195, .185, B, k=.08), P('spine1', (0, .505, -.06), (0, .51, -.2), .185, .178, B, k=.08), P('hips', (0, .51, -.2), (0, .51, -.36), .178, .172, B, k=.08), P('hips', (0, .6, -.2), (0, .59, -.36), .1, .1, B, k=.08),
        P('armL', (.09, .55, .25), (.12, .46, .32), .09, .09, B, DOWN, k=.06, mirror=True), P('armL', (.12, .46, .32), (.135, .36, .21), .088, .078, B, DOWN, k=.06, mirror=True),
        P('foreL', (.135, .36, .21), (.13, .16, .235), .078, .070, L, DOWN, k=.04, mirror=True), P('handL', (.13, .16, .235), (.13, .085, .25), .072, .070, .05, DOWN, k=.03, mirror=True),
        P('pawFL', (.13, .062, .26), (.13, .052, .315), .062, .052, .026, (0, -.3, 1), k=.03, s=(1.1, 1, 1), mirror=True),
        P('thighL', (.095, .50, -.29), (.13, .37, -.22), .135, .105, B, DOWN, k=.07, s=(.8, 1, 1), mirror=True), P('shinL', (.135, .35, -.21), (.13, .2, -.37), .095, .074, L, DOWN, k=.05, mirror=True),
        P('hockL', (.13, .19, -.385), (.13, .09, -.365), .072, .070, .05, DOWN, k=.03, mirror=True), P('pawHL', (.13, .062, -.35), (.13, .052, -.295), .062, .052, .026, (0, -.3, 1), k=.03, s=(1.1, 1, 1), mirror=True),
        P('neck1', (0, .58, .28), (0, .70, .39), .165, .155, B, (0, -1, -.4), k=.08), P('neck2', (0, .70, .39), (0, .84, .47), .155, .155, B, (0, -1, -.4), k=.08),
        # head: broad, round, short nose, hair grows out from the nose like a chrysanthemum
        P('head', (0, .915, .50), (0, .925, .57), .175, .165, .05, (0, .15, -1), k=.05, s=(1.03, 1, 1)), P('head', (.08, .87, .56), (.075, .845, .62), .115, .10, .055, (.9, -.8, -.3), k=.05, mirror=True),
        P('head', (0, 1.035, .515), (0, 1.04, .585), .108, .09, .062, (0, .55, -.6), k=.05, s=(1.15, 1, 1)),
        P('head', (0, .855, .66), (0, .853, .735), .078, .058, .018, (0, .5, -.8), k=.035, s=(1.2, 1, 1), point=.8, curl=0), P('head', (.034, .838, .722), (.076, .785, .69), .044, .052, .062, (.9, -1, .1), k=.028, mirror=True, point=.5, curl=0),
        P('head', (.092, .840, .675), (.105, .77, .65), .054, .052, .07, (.6, -1, -.1), k=.03, mirror=True, point=.2, curl=0),
        P('earL1', (.15, .995, .515), (.222, .875, .515), .056, .068, .05, (.25, -1, 0), k=.02, s=(.5, 1, 1), mirror=True, patch=1, point=1, curl=0, part='ear'), P('earL2', (.222, .875, .515), (.245, .745, .515), .068, .066, .075, (.1, -1, 0), k=.02, s=(.5, 1, 1), mirror=True, patch=1, point=1, curl=0, part='ear'),
        P('tail1', (0, .62, -.40), (0, .75, -.51), .062, .044, .05, (0, 1, -.4), k=.04, curl=0), P('tail2', (0, .75, -.51), (0, .87, -.55), .044, .048, .075, (0, .5, -1), k=.02, curl=0, patch=.3),
        P('tail3', (0, .87, -.55), (0, .99, -.57), .048, .046, .095, (0, .35, -1), k=.02, curl=0, patch=.2), P('tail4', (0, .99, -.57), (0, 1.08, -.58), .046, .03, .10, (0, .7, -.8), k=.02, curl=0),
        P('jaw', (0, .800, .60), (0, .793, .712), .055, .040, .045, (0, -1, .1), k=.03, s=(1.45, 1, 1), curl=0, point=.2, part='jaw')]
    # low to the ground, head carried close to the shoulders
    HB = ('head', 'jaw', 'earL1', 'earL2')
    def low(b, v): x, y, z = v; y = y * .87 if y < .36 else y - .047; return (x * 1.07, y - .062, z - .012) if b in HB else (x, y - .031 * (b == 'neck2'), z)
    for q in prims: q['a'], q['b'] = low(q['bone'], q['a']), low(q['bone'] if q['bone'] != 'neck2' else 'head', q['b'])
    J = {k: (a, low(k, c)) for k, (a, c) in J.items()}; J['head'] = ('neck2', (0, .725, .455))
    return dict(id='mud', J=J, prims=prims, vox=.0082, verts=5600, eye=dict(at=(.0865, .807, .7065), r=.0315, dir=(.42, .02, 1), socket=.034), nose=dict(at=(0, .775, .763), w=.034, h=.026, d=.024),
        claws=[], collar=dict(bone='neck1', at=(0, .595, .345), n=(0, .70, .66), r=.194, h=.05), mouth=(0, .694, .688), withers=.76)
DOGS = dict(risa=risa, mud=mud)
