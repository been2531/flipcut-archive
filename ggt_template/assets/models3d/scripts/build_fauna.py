"""Original GlobeFlip animals and a galleon. No imported geometry.

Materials, proportions and meshes are reproducible. bake_pbr.py lights them
with the same rig as the tank (AgX, warm key from the upper left, contact shadow).

    blender -b -P build_fauna.py -- /tmp/fauna
"""
import math
import os
import sys

import bpy
from mathutils import Vector

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/fauna"
os.makedirs(OUT, exist_ok=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, col, metal=0.0, rough=0.55):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    return m


def link(ob, m):
    ob.data.materials.append(m)
    return ob


def sphere(name, loc, scale, m, segs=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=segs // 2, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for p in o.data.polygons:
        p.use_smooth = True
    return link(o, m)


def cube(name, loc, dim, m, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = dim
    if rot:
        o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return link(o, m)


def cyl(name, loc, r, depth, m, rot=None, verts=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc)
    o = bpy.context.object
    o.name = name
    if rot:
        o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return link(o, m)


def cone(name, loc, r, depth, m, rot=None):
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=r, depth=depth, location=loc)
    o = bpy.context.object
    o.name = name
    if rot:
        o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return link(o, m)


def export(path):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True)
    print("WROTE", path)


def dingo():
    reset()
    tan = mat("tan", (0.62, 0.40, 0.18), rough=0.62)
    cream = mat("cream", (0.78, 0.62, 0.38), rough=0.7)
    dark = mat("dark", (0.10, 0.07, 0.05), rough=0.45)
    ear = mat("ear", (0.45, 0.26, 0.12), rough=0.6)
    sphere("body", (0, 0, 0.52), (0.95, 0.32, 0.36), tan)
    sphere("chest", (0.42, 0, 0.42), (0.28, 0.22, 0.20), cream)
    sphere("head", (0.95, 0, 0.78), (0.28, 0.22, 0.22), tan)
    sphere("snout", (1.22, 0, 0.68), (0.26, 0.12, 0.12), cream)
    sphere("nose", (1.44, 0, 0.70), (0.07, 0.055, 0.05), dark)
    sphere("eyeL", (1.08, 0.12, 0.86), (0.045, 0.035, 0.04), dark)
    sphere("eyeR", (1.08, -0.12, 0.86), (0.045, 0.035, 0.04), dark)
    cone("earL", (0.82, 0.14, 1.08), 0.09, 0.28, ear, (0.3, 0.2, 0.2))
    cone("earR", (0.82, -0.14, 1.08), 0.09, 0.28, ear, (0.3, -0.2, -0.2))
    for i, x in enumerate((-0.45, -0.1, 0.35, 0.62)):
        y = 0.16 if i % 2 == 0 else -0.16
        cyl(f"leg{i}", (x, y, 0.22), 0.07, 0.44, tan)
        sphere(f"paw{i}", (x, y, 0.04), (0.08, 0.06, 0.04), dark)
    # a tail that lifts, three joints
    sphere("tail0", (-0.85, 0, 0.62), (0.22, 0.09, 0.09), tan)
    sphere("tail1", (-1.08, 0, 0.78), (0.16, 0.07, 0.07), tan)
    sphere("tail2", (-1.22, 0, 0.96), (0.11, 0.06, 0.06), cream)
    export(os.path.join(OUT, "dingo.glb"))


def sheep():
    reset()
    wool = mat("wool", (0.86, 0.84, 0.78), rough=0.85)
    face = mat("face", (0.08, 0.07, 0.06), rough=0.5)
    hoof = mat("hoof", (0.05, 0.04, 0.04), rough=0.4)
    sphere("body", (0, 0, 0.72), (0.62, 0.42, 0.42), wool)
    for i, (x, y, z) in enumerate((
        (0.15, 0.22, 0.85), (-0.2, -0.2, 0.9), (0.25, -0.15, 0.55),
        (-0.35, 0.12, 0.6), (0.05, 0.0, 1.05),
    )):
        sphere(f"wool{i}", (x, y, z), (0.28, 0.26, 0.24), wool, segs=16)
    sphere("head", (0.72, 0, 0.95), (0.22, 0.18, 0.20), face)
    sphere("muzzle", (0.92, 0, 0.88), (0.12, 0.10, 0.09), face)
    cube("earL", (0.62, 0.22, 1.05), (0.06, 0.16, 0.10), face, (0, 0, 0.4))
    cube("earR", (0.62, -0.22, 1.05), (0.06, 0.16, 0.10), face, (0, 0, -0.4))
    sphere("eyeL", (0.82, 0.08, 1.02), (0.035, 0.03, 0.03), wool)
    sphere("eyeR", (0.82, -0.08, 1.02), (0.035, 0.03, 0.03), wool)
    for i, (x, y) in enumerate(((-0.28, 0.18), (-0.28, -0.18), (0.28, 0.18), (0.28, -0.18))):
        cyl(f"leg{i}", (x, y, 0.28), 0.055, 0.42, face)
        cube(f"hoof{i}", (x, y, 0.05), (0.07, 0.06, 0.06), hoof)
    export(os.path.join(OUT, "sheep.glb"))


def kangaroo():
    reset()
    fur = mat("fur", (0.55, 0.32, 0.16), rough=0.6)
    belly = mat("belly", (0.72, 0.55, 0.36), rough=0.7)
    dark = mat("dark", (0.12, 0.08, 0.05), rough=0.45)
    # body leans back, the way a kangaroo stands
    sphere("torso", (0.05, 0, 0.95), (0.38, 0.28, 0.55), fur)
    sphere("belly", (0.18, 0, 0.78), (0.22, 0.18, 0.32), belly)
    sphere("hip", (-0.15, 0, 0.62), (0.32, 0.26, 0.28), fur)
    sphere("thighL", (-0.05, 0.18, 0.42), (0.22, 0.14, 0.28), fur)
    sphere("thighR", (-0.05, -0.18, 0.42), (0.22, 0.14, 0.28), fur)
    cyl("shinL", (0.22, 0.16, 0.22), 0.07, 0.36, fur, (0, 1.1, 0))
    cyl("shinR", (0.22, -0.16, 0.22), 0.07, 0.36, fur, (0, 1.1, 0))
    cube("footL", (0.42, 0.16, 0.06), (0.42, 0.10, 0.06), dark)
    cube("footR", (0.42, -0.16, 0.06), (0.42, 0.10, 0.06), dark)
    sphere("head", (0.28, 0, 1.48), (0.20, 0.16, 0.22), fur)
    sphere("snout", (0.48, 0, 1.40), (0.14, 0.10, 0.10), belly)
    sphere("nose", (0.60, 0, 1.42), (0.04, 0.035, 0.03), dark)
    sphere("eyeL", (0.38, 0.09, 1.56), (0.035, 0.03, 0.03), dark)
    sphere("eyeR", (0.38, -0.09, 1.56), (0.035, 0.03, 0.03), dark)
    cone("earL", (0.18, 0.10, 1.82), 0.07, 0.32, fur, (0.15, -0.1, 0.15))
    cone("earR", (0.18, -0.10, 1.82), 0.07, 0.32, fur, (0.15, 0.1, -0.15))
    cyl("armL", (0.28, 0.16, 1.05), 0.045, 0.34, fur, (0.2, 0.4, 0))
    cyl("armR", (0.28, -0.16, 1.05), 0.045, 0.34, fur, (0.2, -0.4, 0))
    # tail on the ground, tapering
    for i, (x, z, s) in enumerate(((-0.45, 0.48, 0.16), (-0.78, 0.32, 0.12),
                                   (-1.05, 0.18, 0.09), (-1.28, 0.10, 0.06))):
        sphere(f"tail{i}", (x, 0, z), (s * 1.4, s, s), fur, segs=16)
    export(os.path.join(OUT, "kangaroo.glb"))


def galleon():
    reset()
    wood = mat("wood", (0.32, 0.16, 0.08), rough=0.55)
    dark = mat("darkwood", (0.16, 0.08, 0.04), rough=0.5)
    sail = mat("sail", (0.86, 0.80, 0.66), rough=0.75)
    gold = mat("gold", (0.72, 0.52, 0.12), metal=0.6, rough=0.35)
    sea = mat("sea", (0.05, 0.12, 0.16), rough=0.4)
    # hull: tapered bow, high stern
    pts = [(-2.4, -0.15), (-2.1, -0.55), (-0.6, -0.72), (1.3, -0.62),
           (2.15, -0.28), (2.35, 0.0), (2.15, 0.28), (1.3, 0.62),
           (-0.6, 0.72), (-2.1, 0.55), (-2.4, 0.15)]
    vs = [(x, y, 0.02) for x, y in pts] + [(x * 0.92, y * 0.78, 0.85) for x, y in pts]
    n = len(pts)
    fs = [tuple(range(n - 1, -1, -1)), tuple(range(n, n * 2))]
    fs += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    me = bpy.data.meshes.new("hull")
    me.from_pydata(vs, [], fs)
    me.materials.append(wood)
    hull = bpy.data.objects.new("hull", me)
    bpy.context.collection.objects.link(hull)
    cube("keel", (0, 0, 0.04), (4.4, 0.08, 0.08), dark)
    cube("deck", (0.1, 0, 0.88), (3.6, 1.05, 0.08), dark)
    cube("sterncastle", (-1.55, 0, 1.25), (1.15, 1.15, 0.7), wood)
    cube("forecastle", (1.55, 0, 1.15), (0.7, 0.85, 0.45), wood)
    cube("sternwin", (-2.05, 0, 1.35), (0.08, 0.7, 0.28), gold)
    for i, x in enumerate((-0.4, 0.35, 1.05)):
        cyl(f"mast{i}", (x, 0, 2.15), 0.045, 2.5, dark)
        cube(f"yard{i}", (x, 0, 2.55 - i * 0.15), (0.08, 1.15, 0.05), dark)
        # sail hangs under the yard, slightly billowed by two thin boards
        cube(f"sail{i}", (x - 0.02, 0, 2.05 - i * 0.12), (0.06, 0.95, 0.85), sail)
    cyl("bowsprit", (2.15, 0, 1.15), 0.035, 1.3, dark, (0, math.radians(78), 0))
    cube("jib", (2.35, 0, 1.55), (0.7, 0.04, 0.45), sail, (0, math.radians(28), 0))
    for i, x in enumerate((-0.9, -0.2, 0.5, 1.15)):
        for y in (-0.62, 0.62):
            cube(f"port{i}{y}", (x, y, 0.48), (0.16, 0.06, 0.12), sea)
    cone("flag", (-1.7, 0, 3.15), 0.01, 0.35, gold, (0, math.radians(90), 0))
    export(os.path.join(OUT, "galleon.glb"))


if __name__ == "__main__":
    dingo()
    sheep()
    kangaroo()
    galleon()
