"""Normalise a downloaded CC0 / public-domain model for bake_pbr.py.

blender -b -P import_cc0.py -- IN.(glb|blend) OUT.glb [--object NAME] [--yaw DEG]
        [--recolor 'mat=r,g,b,metal,rough;mat2=...']
Picks one object (and its children) out of a .blend pack, applies transforms,
centres it, turns the nose to +X (--yaw), optionally re-tints the pack's flat
greys to the house palette, and writes a GLB.
Sources used (see ASSET_LICENSES.json): OpenGameArt Captain_Ahab_62 jet packs
(CC0), NASA 3D Resources (public domain).
"""
import bpy, sys, math, argparse
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out')
ap.add_argument('--object'); ap.add_argument('--yaw', type=float, default=0.0)
ap.add_argument('--recolor', default='')
a = ap.parse_args(argv)
if a.src.endswith('.blend'):
    bpy.ops.wm.open_mainfile(filepath=a.src)
    o = bpy.data.objects[a.object]
    keep = [o] + list(o.children_recursive)
    sc = bpy.context.scene
    col = bpy.data.collections.new('EXP'); sc.collection.children.link(col)
    for x in keep:
        for c in list(x.users_collection): c.objects.unlink(x)
        col.objects.link(x)
    for c in list(sc.collection.children):
        if c != col: sc.collection.children.unlink(c)
    for x in list(sc.collection.objects): sc.collection.objects.unlink(x)
    bpy.context.view_layer.update()
    tmp = a.out + '.tmp.glb'
    bpy.ops.object.select_all(action='DESELECT')
    for x in keep: x.hide_set(False); x.hide_render = False; x.select_set(True)
    bpy.ops.export_scene.gltf(filepath=tmp, export_format='GLB', use_selection=True, export_apply=True)
    src = tmp
else:
    src = a.src
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
obs = [o for o in bpy.data.objects if o.type == 'MESH']
for o in obs: o.select_set(True)
bpy.context.view_layer.objects.active = obs[0]
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
pts = [o.matrix_world @ v.co for o in obs for v in o.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)); s = 4.0 / max(hi - lo)
for o in obs:
    for v in o.data.vertices: v.co = (v.co - c) * s
    o.data.update(); o.rotation_euler = (0, 0, math.radians(a.yaw))
bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
for spec in filter(None, a.recolor.split(';')):
    key, vals = spec.split('='); r, g, b, me, ro = map(float, vals.split(','))
    for m in bpy.data.materials:
        if m.name.split('.')[0] == key and m.use_nodes:
            bs = m.node_tree.nodes.get('Principled BSDF')
            bs.inputs['Base Color'].default_value = (r, g, b, 1)
            bs.inputs['Metallic'].default_value = me; bs.inputs['Roughness'].default_value = ro
for m in bpy.data.materials:
    m.blend_method = 'OPAQUE' if hasattr(m, 'blend_method') else None
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=a.out, export_format='GLB', use_selection=True, export_apply=True)
print('OK', a.out, tuple(round(x, 1) for x in (hi - lo)))
