"""Shared kit for the v2 house model. Read tools/v2/CONTRACT.md first.
Plan coordinates ARE Blender coordinates, in feet: x = X (north), y = Y (west, toward the pool), z = height above finished floor.
The front door faces -y (east). glTF/three.js then sees (X, h, -Y), the same frame as the v1 viewer."""
import bpy, bmesh, json, math, os, subprocess
from mathutils import Vector, Matrix

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
V2 = os.path.join(ROOT, 'tools', 'v2')
ASSETS = os.path.join(ROOT, 'app', 'v2', 'assets')

def _house():
    js = ("global.window={};require(%s);require(%s);process.stdout.write(JSON.stringify(window.HOUSE))"
          % (json.dumps(ROOT + '/app/data.js'), json.dumps(ROOT + '/app/data2.js')))
    return json.loads(subprocess.check_output(['node', '-e', js]))
H = _house()
ROOMS = {r[0]: dict(id=r[0], name=r[1], x0=r[2], x1=r[3], y0=r[4], y1=r[5], floor=r[6], ch=r[7], note=r[8]) for r in H['rooms']}
ENV, CUTS, SEGS = H['envelope'], H['cuts'], H['segs']
# data.js draws the family room sliders 8 ft high; kitchen3.jpg and rear.jpg show a standard door of about 6.7 to 6.8 ft (Seen, scaled).
for _c in CUTS:
    if _c['k'] == 'slider': _c['h1'] = 6.8

# ---------- roof (same surface as v1) ----------
PITCH = 5 / 12
def _hip(X, Y, x0, x1, y0, y1, base):
    return None if (X < x0 or X > x1 or Y < y0 or Y > y1) else base + PITCH * min(X - x0, x1 - X, Y - y0, y1 - Y)
def roof_h(X, Y):
    """Top-of-shingle height over plan point, or None outside the roof."""
    c = [_hip(X, Y, -1.5, 58, -1.5, 57.5, 9), _hip(X, Y, 30, 61.1, 23, 57.5, 9)]
    if -1.5 <= X <= 21.5 and -3.5 <= Y <= 16: c.append(9 + PITCH * min(X + 1.5, 21.5 - X))
    if 30.5 <= X <= 41.1 and 1.2 <= Y <= 18: c.append(10.6 + PITCH * min(X - 30.5, 41.1 - X))
    c = [v for v in c if v is not None]
    return max(c) if c else None
def ceil_h(X, Y, ch):
    """Ceiling height at a plan point for a room whose nominal ceiling is ch: the vault follows the roof 0.9 ft below it."""
    r = roof_h(X, Y)
    if ch > 12.4 and 20 <= X <= 39.1 and 12.4 < Y <= 46.4:
        # Great room (kitchen, gallery, family): kitchen3.jpg and skylights.jpg show the ceiling falling toward the slider wall.
        # Scaled from the 9.7 ft slider it meets that wall about 4.5 ft above the slider head. Slope and peak are estimates.
        ch = min(14.0, 11.0 + 0.25 * max(0, 46.3 - Y))
    return ch if r is None else min(ch, r - 0.9)

def inside(X, Y, poly=ENV):
    c, j = False, len(poly) - 1
    for i in range(len(poly)):
        a, b = poly[i], poly[j]
        if (a[1] > Y) != (b[1] > Y) and X < (b[0] - a[0]) * (Y - a[1]) / (b[1] - a[1]) + a[0]: c = not c
        j = i
    return c

# ---------- materials: always by name; the look lives in app/v2/assets/materials.json ----------
_MJ = os.path.join(ASSETS, 'materials.json')
MATS = json.load(open(_MJ)) if os.path.exists(_MJ) else {}
_missing = set()
def srgb(hexs):
    h = hexs.lstrip('#'); v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
def M(name):
    """Material by name from materials.json. Unknown names build magenta so they are caught in review."""
    m = bpy.data.materials.get(name)
    if m: return m
    d = MATS.get(name)
    if d is None:
        _missing.add(name); d = dict(color='#ff00ff', rough=.6)
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); L = nt.links
    col = srgb(d.get('color', '#ffffff')) + [1]
    b.inputs['Base Color'].default_value = col; b.inputs['Roughness'].default_value = d.get('rough', .6)
    b.inputs['Metallic'].default_value = d.get('metal', 0)
    if d.get('transmission'):
        b.inputs['Transmission Weight'].default_value = d['transmission']; b.inputs['IOR'].default_value = d.get('ior', 1.45)
    if d.get('opacity', 1) < 1: b.inputs['Alpha'].default_value = d['opacity']
    if d.get('emissive'):
        b.inputs['Emission Color'].default_value = srgb(d['emissive']) + [1]; b.inputs['Emission Strength'].default_value = d.get('emissiveStrength', 1)
    t = d.get('tex')
    if t:
        uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; mp = nt.nodes.new('ShaderNodeMapping')
        ft = d.get('tile', [1, 1]); mp.inputs['Scale'].default_value = (1 / ft[0], 1 / ft[1], 1); L.new(uv.outputs[0], mp.inputs[0])
        def img(kind, cs):
            p = os.path.join(ASSETS, 'tex', f'{t}_{kind}.webp')
            if not os.path.exists(p): return None
            n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(p, check_existing=True); n.image.colorspace_settings.name = cs
            L.new(mp.outputs[0], n.inputs[0]); return n
        a = img('a', 'sRGB')
        if a:
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
            L.new(a.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = col; L.new(mx.outputs[2], b.inputs['Base Color'])
        r = img('r', 'Non-Color')
        if r: L.new(r.outputs[0], b.inputs['Roughness'])
        n = img('n', 'Non-Color')
        if n:
            nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs[0].default_value = d.get('normalScale', 1); L.new(n.outputs[0], nm.inputs[1]); L.new(nm.outputs[0], b.inputs['Normal'])
    return m

# ---------- objects ----------
GROUPS = ('shell', 'ceil', 'roof', 'door', 'fix', 'furn', 'site', 'light')
def tag(o, comp, label, grp, room=None, slot=None, **extra):
    """comp: id in H['C'] (or None for furniture and scenery). label: what a person sees when they tap it. grp: one of GROUPS.
    slot: what the finish swapper changes: 'floor:<room>', 'walls:<room>', 'counter', 'cab', 'roof', 'exterior'."""
    assert grp in GROUPS, grp
    assert comp is None or comp in H['C'], f'unknown component {comp}'
    o['c'] = comp or ''; o['l'] = label; o['g'] = grp
    if room: o['room'] = room
    if slot: o['slot'] = slot
    for k, v in extra.items(): o[k] = v
    return o
def link(o, col='House'):
    c = bpy.data.collections.get(col)
    if not c: c = bpy.data.collections.new(col); bpy.context.scene.collection.children.link(c)
    c.objects.link(o); return o

def box_uv(me):
    """UV0 in FEET from object-space position, by dominant normal axis, so one texture runs unbroken across neighbouring meshes."""
    uv = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        n = p.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (v.y, v.z) if ax == 0 else (v.x, v.z) if ax == 1 else (v.x, v.y)
def mesh(name, verts, faces, mat, uv=True, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.validate(); me.update()
    me.materials.append(M(mat) if isinstance(mat, str) else mat)
    if uv: box_uv(me)
    if smooth: me.shade_smooth()
    return link(bpy.data.objects.new(name, me))
def from_bm(name, bm, mat, uv=True, smooth=False):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    me.materials.append(M(mat) if isinstance(mat, str) else mat)
    if uv: box_uv(me)
    if smooth: me.shade_smooth()
    return link(bpy.data.objects.new(name, me))
def bevel_bm(bm, w, seg=2, angle=30):
    if w <= 0: return
    es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(angle)]
    if es: bmesh.ops.bevel(bm, geom=es, offset=w, segments=seg, profile=.6, affect='EDGES', clamp_overlap=True)
def box(name, x0, x1, y0, y1, z0, z1, mat, bevel=0, seg=2, rot=0, pivot=None):
    """Axis-aligned box in plan feet; bevel in feet (0.01 = 1/8 in.); rot = radians about z around pivot (default centre)."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector(((v.co.x + .5) * (x1 - x0) + x0, (v.co.y + .5) * (y1 - y0) + y0, (v.co.z + .5) * (z1 - z0) + z0))
    bevel_bm(bm, bevel, seg)
    if rot:
        p = Vector(pivot or ((x0 + x1) / 2, (y0 + y1) / 2, 0)); p.z = 0
        bmesh.ops.transform(bm, matrix=Matrix.Translation(p) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Translation(-p), verts=bm.verts)
    o = from_bm(name, bm, mat, smooth=bevel > 0)
    if bevel > 0: o.data.set_sharp_from_angle(angle=math.radians(35))
    return o
def cyl(name, x, y, z0, z1, r, mat, r2=None, n=32, bevel=0, axis='Z'):
    """Cylinder/cone along z (or centred at x,y,z0 running along 'X'/'Y' for length z1)."""
    bm = bmesh.new(); L = (z1 - z0) if axis == 'Z' else z1
    bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=L)
    bevel_bm(bm, bevel, 2, 50)
    if axis == 'Z': mt = Matrix.Translation((x, y, z0 + L / 2))
    else: mt = Matrix.Translation((x, y, z0)) @ Matrix.Rotation(math.pi / 2, 4, 'Y' if axis == 'X' else 'X')
    bmesh.ops.transform(bm, matrix=mt, verts=bm.verts)
    o = from_bm(name, bm, mat, smooth=True); o.data.set_sharp_from_angle(angle=math.radians(40)); return o
def prism(name, pts, z0, z1, mat, bevel=0, holes=()):
    """Extruded plan polygon (any winding), optional holes, optional bevel."""
    from mathutils.geometry import tessellate_polygon
    loops = [[Vector((p[0], p[1], 0)) for p in q] for q in ([pts] + list(holes))]
    flat = [v for q in loops for v in q]; tris = tessellate_polygon(loops); n = len(flat)
    bm = bmesh.new(); lo = [bm.verts.new((v.x, v.y, z0)) for v in flat]; hi = [bm.verts.new((v.x, v.y, z1)) for v in flat]
    for a, b, c in tris: bm.faces.new((hi[a], hi[b], hi[c])); bm.faces.new((lo[c], lo[b], lo[a]))
    k = 0
    for q in loops:
        m = len(q)
        for i in range(m): bm.faces.new((lo[k + i], lo[k + (i + 1) % m], hi[k + (i + 1) % m], hi[k + i]))
        k += m
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.dissolve_limit(bm, angle_limit=.001, verts=bm.verts, edges=bm.edges)
    bevel_bm(bm, bevel)
    return from_bm(name, bm, mat, smooth=bevel > 0)
def tube(name, pts, r, mat, res=6, bend=0, cyclic=False):
    """Round pipe through 3D points (pipes, rails, frames, wires)."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = max(0, res // 2 - 1); cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER' if bend else 'POLY')
    if bend:
        sp.bezier_points.add(len(pts) - 1)
        for p, c in zip(sp.bezier_points, pts): p.co = c; p.handle_left_type = p.handle_right_type = 'AUTO'
        cu.resolution_u = 6
    else:
        sp.points.add(len(pts) - 1)
        for p, c in zip(sp.points, pts): p.co = (*c, 1)
    sp.use_cyclic_u = cyclic
    return _curve(name, cu, mat)
def sweep(name, path, profile, mat, cyclic=False):
    """Sweep a 2D profile [(out, up), ...] along a horizontal plan path [(x, y, z), ...] with mitred corners. +out is to the RIGHT of travel.
    Use it for baseboard, casing, crown, gutters, fascia, coping, counter edges."""
    n = len(path); P = [Vector(p) for p in path]; V, F = [], []; k = len(profile)
    for i in range(n):
        d0 = (P[i] - P[i - 1]) if (i > 0 or cyclic) else None; d1 = (P[(i + 1) % n] - P[i]) if (i < n - 1 or cyclic) else None
        d0 = (d0 or d1).normalized(); d1 = (d1 or d0).normalized()
        r0 = Vector((d0.y, -d0.x, 0)).normalized(); r1 = Vector((d1.y, -d1.x, 0)).normalized(); m = (r0 + r1).normalized(); s = 1 / max(.2, m.dot(r0))
        for o, u in profile: V.append(P[i] + m * (o * s) + Vector((0, 0, u)))
    for i in range(n if cyclic else n - 1):
        a, b = i * k, ((i + 1) % n) * k
        for j in range(k): F.append((a + j, a + (j + 1) % k, b + (j + 1) % k, b + j))
    if not cyclic: F += [tuple(range(k))[::-1], tuple((n - 1) * k + j for j in range(k))]
    o = mesh(name, V, F, mat, uv=False); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); box_uv(o.data); return o
def _curve(name, cu, mat):
    ob = bpy.data.objects.new(name + '_c', cu); bpy.context.scene.collection.objects.link(ob)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    me.name = name; me.materials.clear(); me.materials.append(M(mat) if isinstance(mat, str) else mat); box_uv(me); me.shade_smooth()
    return link(bpy.data.objects.new(name, me))
def join(objs, name=None):
    """Join meshes (materials are kept as slots). Tag the result."""
    objs = [o for o in objs if o]
    if len(objs) > 1:
        with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, selected_objects=objs): bpy.ops.object.join()
    if name: objs[0].name = name; objs[0].data.name = name
    return objs[0]
def area_light(name, x, y, z, size, watts, color='#ffd9ad', sizey=None, target=None, kind='AREA'):
    """Lamp-layer light source. It is baked, never exported. watts is Blender watts in this feet-as-units scene (start near 60 for a room)."""
    d = bpy.data.lights.new(name, kind); d.energy = watts; d.color = srgb(color)
    if kind == 'AREA':
        d.shape = 'RECTANGLE' if sizey else 'DISK'; d.size = size
        if sizey: d.size_y = sizey
    else: d.shadow_soft_size = size
    o = bpy.data.objects.new(name, d); o.location = (x, y, z); o['g'] = 'light'
    if target: o.rotation_euler = (Vector(target) - Vector((x, y, z))).to_track_quat('-Z', 'Y').to_euler()
    return link(o, 'Lamps')
