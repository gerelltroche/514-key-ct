"""Export out/scene.blend to app/v2/assets/house.glb (geometry only) and report stats.   python3 tools/v2/export.py"""
import sys, os, json, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); AS = os.path.abspath(os.path.join(HERE, '..', '..', 'app', 'v2', 'assets')); A = sys.argv
if '--assets' in A: AS = os.path.abspath(A[A.index('--assets') + 1])
os.makedirs(AS, exist_ok=True)
OUT = os.path.abspath(A[A.index('--out') + 1] if '--out' in A else os.path.join(HERE, 'out'))
import bpy
bpy.ops.wm.open_mainfile(filepath=OUT + '/scene.blend')
for o in list(bpy.data.objects):
    if o.type != 'MESH': bpy.data.objects.remove(o)
for m in bpy.data.materials:            # names only: the viewer builds the materials from materials.json
    nt = m.node_tree
    if nt: [nt.nodes.remove(n) for n in list(nt.nodes) if n.type not in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL')]
raw = OUT + '/raw.glb'
bpy.ops.export_scene.gltf(filepath=raw, export_format='GLB', export_extras=True, export_yup=True, export_apply=False, export_texcoords=True, export_normals=True, export_tangents=False, export_materials='EXPORT', export_image_format='NONE',
    export_vertex_color='NONE', export_animations=False, export_skins=False, export_morph=False, export_cameras=False, export_lights=False, export_attributes=False, export_shared_accessors=True)
glb = os.path.join(AS, 'house.glb')
subprocess.check_call(['node', os.path.join(HERE, 'pack', 'pack.mjs'), raw, glb])
r = json.load(open(os.path.join(HERE, 'data', 'routes.json')))
def rnd(v): return round(v, 2) if isinstance(v, float) else [rnd(x) for x in v] if isinstance(v, list) else {k: rnd(x) for k, x in v.items()} if isinstance(v, dict) else v
json.dump(rnd(r), open(os.path.join(AS, 'routes.json'), 'w'), separators=(',', ':'), ensure_ascii=False)
lawn = os.path.join(HERE, 'data', 'lawn.json')
if os.path.exists(lawn): json.dump(rnd(json.load(open(lawn))), open(os.path.join(AS, 'lawn.json'), 'w'), separators=(',', ':'))
