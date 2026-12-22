"""Preview render:  tools/v2/shot.sh out.png --eye X,Y,h --at X,Y,h [--parts a,b] [--fov 70] [--size 960x600] [--spp 24] [--light day|gold|night|clay] [--hide roof,ceil,furn]
Use shot.sh, not this file: it queues renders so agents sharing two CPU cores do not starve each other."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B, bpy, kit as K
from mathutils import Vector
def arg(n, d=None): a = sys.argv; return a[a.index('--' + n) + 1] if '--' + n in a else d
def lighting(mode):
    """Sun azimuths are compass degrees. Plan north is +x, west is +y."""
    s = bpy.context.scene; w = bpy.data.worlds.new('W'); s.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    sky = {'day': ('#a9c8ee', 1.0), 'gold': ('#b7bfe0', .55), 'night': ('#1a2740', .03), 'clay': ('#ffffff', .9)}[mode]
    bg.inputs[0].default_value = K.srgb(sky[0]) + [1]; bg.inputs[1].default_value = sky[1]
    sun = {'day': (150, 52, 4.5, '#fff3e0'), 'gold': (247, 17, 3.6, '#ffc58a')}.get(mode)
    if sun:
        d = bpy.data.lights.new('Sun', 'SUN'); d.energy = sun[2]; d.color = K.srgb(sun[3]); d.angle = math.radians(.6); o = bpy.data.objects.new('Sun', d); s.collection.objects.link(o)
        az, el = math.radians(sun[0]), math.radians(sun[1]); v = Vector((math.cos(az) * math.cos(el), -math.sin(az) * math.cos(el), math.sin(el))); o.rotation_euler = v.to_track_quat('Z', 'Y').to_euler()
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.get('g') == 'light': o.hide_render = mode != 'night'
if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]); parts = arg('parts'); B.build(parts.split(',') if parts else None)
    mode = arg('light', 'day'); lighting(mode); s = bpy.context.scene
    hide = (arg('hide') or '').split(',')
    for o in bpy.data.objects:
        if o.get('g') in hide: o.hide_render = True
    e, t = [Vector([float(v) for v in arg(k).split(',')]) for k in ('eye', 'at')]
    c = bpy.data.cameras.new('C'); c.sensor_width = 36; c.angle = math.radians(float(arg('fov', '70'))); c.clip_start = .1; c.clip_end = 2000
    o = bpy.data.objects.new('C', c); o.location = e; o.rotation_euler = (t - e).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(o); s.camera = o
    w, h = arg('size', '960x600').split('x'); s.render.resolution_x, s.render.resolution_y = int(w), int(h)
    s.render.engine = 'CYCLES'; cy = s.cycles; cy.samples = int(arg('spp', '24')); cy.max_bounces = 6; cy.diffuse_bounces = 4; cy.use_adaptive_sampling = True
    try: cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception as ex: print('no denoiser', ex)
    s.view_settings.view_transform = 'AgX'; s.view_settings.exposure = float(arg('exposure', '0'))
    s.render.image_settings.file_format = 'PNG'; s.render.filepath = out; bpy.ops.render.render(write_still=True)
