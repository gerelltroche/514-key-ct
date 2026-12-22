"""Build the scene:  python3 tools/v2/build.py [--parts shell,kitchen] [--save out.blend]
Each tools/v2/parts/<name>.py defines build(K) and is the only file its author edits."""
import sys, os, importlib, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import kit as K
ALL = ['shell', 'openings', 'exterior', 'site', 'pool', 'kitchen', 'baths', 'living', 'garage', 'lights']
STAGED = '--staged' in sys.argv   # the listing's staged furniture and the seller's loose things; the owners' house is built without them
if STAGED: ALL.insert(-1, 'furniture')
def build(parts=None, strict=False):
    for p in parts or ALL:
        if not os.path.exists(os.path.join(K.V2, 'parts', p + '.py')): print('-- no part yet:', p); continue
        t = time.time(); n = len(bpy.data.objects)
        try: importlib.import_module('parts.' + p).build(K)
        except Exception:
            traceback.print_exc()
            if strict: raise
        print(f'-- {p}: {len(bpy.data.objects) - n} objects, {time.time() - t:.1f}s')
    if not STAGED:
        for o in [o for o in bpy.data.objects if o.get('g') == 'furn']: bpy.data.objects.remove(o)
    for o in bpy.data.objects:
        if o.type == 'MESH' and 'g' not in o: print('!! untagged object', o.name)
    if K._missing: print('!! unknown materials:', sorted(K._missing))
    tris = {}
    for o in bpy.data.objects:
        if o.type == 'MESH': tris[o.get('g', '?')] = tris.get(o.get('g', '?'), 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    print('-- triangles', tris, 'total', sum(tris.values()))
if __name__ == '__main__':
    a = sys.argv
    build(a[a.index('--parts') + 1].split(',') if '--parts' in a else None)
    if '--save' in a: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[a.index('--save') + 1]))
