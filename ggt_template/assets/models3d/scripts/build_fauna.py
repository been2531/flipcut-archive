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


def _dingo_body(tan, cream, dark, ear, run=False):
    """Side-on dingo. `run` drops the chest and reaches the legs forward."""
    z = 0.42 if run else 0.58
    pitch = 0.22 if run else 0.0
    sphere("body", (0.0, 0, z), (0.62, 0.20, 0.24), tan)
    sphere("chest", (0.42, 0, z - 0.02), (0.26, 0.16, 0.18), cream)
    sphere("hip", (-0.46, 0, z + 0.02), (0.24, 0.18, 0.20), tan)
    sphere("neck", (0.58, 0, z + 0.22), (0.14, 0.11, 0.16), tan)
    sphere("head", (0.78, 0, z + 0.38), (0.18, 0.14, 0.16), tan)
    # long wedge snout — the read that separates a dingo from a pig or a sheep
    sphere("snout", (1.08, 0, z + 0.28), (0.28, 0.09, 0.08), cream)
    sphere("nose", (1.34, 0, z + 0.30), (0.055, 0.045, 0.04), dark)
    sphere("eye", (0.88, 0.10, z + 0.46), (0.04, 0.03, 0.035), dark)
    cone("ear", (0.70, 0.08, z + 0.66), 0.055, 0.32, ear, (0.15, 0.05, 0.05))
    # bushy tail held out, a taper not a pom-pom
    for i, (x, zz, s) in enumerate((
        (-0.72, z + 0.10, 0.13), (-0.92, z + 0.20, 0.12),
        (-1.08, z + 0.32, 0.10), (-1.20, z + 0.42, 0.08),
    )):
        sphere(f"tail{i}", (x, 0, zz), (s * 1.15, s * 0.85, s), tan, segs=14)
    if run:
        legs = ((0.55, 0.16, 0.22, 0.9), (0.22, 0.16, 0.16, 0.4),
                (-0.15, 0.16, 0.20, -0.7), (-0.42, 0.16, 0.28, -1.1))
    else:
        legs = ((-0.38, 0.12, 0.28, 0.0), (-0.10, 0.12, 0.28, 0.0),
                (0.22, 0.12, 0.28, 0.05), (0.46, 0.12, 0.28, 0.08))
    for i, (x, y, h, tilt) in enumerate(legs):
        cyl(f"leg{i}", (x, y, h * 0.55), 0.05, h, tan, (0, tilt, 0))
        sphere(f"paw{i}", (x + tilt * 0.12, y, 0.04), (0.07, 0.04, 0.035), dark)
    # the unused pitch keeps a standing and a reaching pose distinct in the file
    del pitch


def dingo():
    """Standing dingo in profile: long snout, pointed ears, bushy tail."""
    reset()
    tan = mat("tan", (0.72, 0.40, 0.14), rough=0.5)
    cream = mat("cream", (0.90, 0.74, 0.48), rough=0.55)
    dark = mat("dark", (0.06, 0.04, 0.03), rough=0.4)
    ear = mat("ear", (0.48, 0.22, 0.10), rough=0.5)
    _dingo_body(tan, cream, dark, ear, run=False)
    export(os.path.join(OUT, "dingo.glb"))


def dingo_run():
    """The same dingo reaching forward, the pose beside the kangaroo."""
    reset()
    tan = mat("tan", (0.72, 0.40, 0.14), rough=0.5)
    cream = mat("cream", (0.90, 0.74, 0.48), rough=0.55)
    dark = mat("dark", (0.06, 0.04, 0.03), rough=0.4)
    ear = mat("ear", (0.48, 0.22, 0.10), rough=0.5)
    _dingo_body(tan, cream, dark, ear, run=True)
    export(os.path.join(OUT, "dingo_run.glb"))


def hand():
    """A right hand gripping a handle, lit like the other bakes."""
    reset()
    skin = mat("skin", (0.86, 0.62, 0.48), rough=0.55)
    nail = mat("nail", (0.92, 0.78, 0.72), rough=0.35)
    sphere("palm", (0, 0, 0.22), (0.42, 0.34, 0.16), skin)
    for i, y in enumerate((-0.16, -0.05, 0.07, 0.17)):
        cyl(f"finger{i}", (0.28, y, 0.34), 0.055, 0.42, skin, (0, math.radians(100), 0))
        sphere(f"knuckle{i}", (0.18, y, 0.42), (0.07, 0.055, 0.05), skin)
        sphere(f"tip{i}", (0.46, y, 0.22), (0.06, 0.045, 0.04), nail)
    cyl("thumb", (0.05, -0.28, 0.28), 0.065, 0.36, skin, (math.radians(80), 0.2, 0.4))
    sphere("thumbtip", (0.22, -0.38, 0.18), (0.07, 0.05, 0.045), nail)
    cyl("wrist", (-0.38, 0, 0.12), 0.16, 0.36, skin, (0, math.radians(90), 0))
    export(os.path.join(OUT, "hand.glb"))


def treadmill():
    reset()
    steel = mat("steel", (0.55, 0.58, 0.62), metal=0.7, rough=0.28)
    belt = mat("belt", (0.08, 0.08, 0.09), rough=0.6)
    rubber = mat("rubber", (0.04, 0.04, 0.04), rough=0.7)
    cube("deck", (0, 0, 0.18), (1.7, 0.7, 0.08), steel)
    cube("belttop", (0, 0, 0.24), (1.45, 0.52, 0.04), belt)
    cube("railL", (0, 0.38, 0.28), (1.55, 0.05, 0.12), steel)
    cube("railR", (0, -0.38, 0.28), (1.55, 0.05, 0.12), steel)
    cyl("rollerF", (0.7, 0, 0.16), 0.08, 0.62, rubber, (math.radians(90), 0, 0))
    cyl("rollerB", (-0.7, 0, 0.16), 0.08, 0.62, rubber, (math.radians(90), 0, 0))
    export(os.path.join(OUT, "treadmill.glb"))


def settler():
    reset()
    skin = mat("skin", (0.90, 0.72, 0.58), rough=0.55)
    blue = mat("blue", (0.12, 0.22, 0.48), rough=0.5)
    cream = mat("cream", (0.86, 0.78, 0.58), rough=0.55)
    hat = mat("hat", (0.10, 0.08, 0.07), rough=0.45)
    brown = mat("brown", (0.28, 0.16, 0.08), rough=0.55)
    cyl("body", (0, 0, 0.55), 0.28, 0.7, blue)
    cube("coat", (0.02, 0, 0.62), (0.42, 0.36, 0.55), cream)
    sphere("head", (0, 0, 1.15), (0.22, 0.20, 0.22), skin)
    # tricorn: a wide brim and a pinched crown
    cyl("brim", (0, 0, 1.32), 0.38, 0.06, hat)
    sphere("crown", (0, 0, 1.42), (0.18, 0.16, 0.12), hat)
    cube("gun", (0.15, 0.05, 0.85), (0.7, 0.06, 0.06), brown)
    export(os.path.join(OUT, "settler.glb"))


def trap():
    reset()
    iron = mat("iron", (0.45, 0.48, 0.50), metal=0.75, rough=0.32)
    dark = mat("dark", (0.12, 0.12, 0.13), metal=0.4, rough=0.45)
    cyl("base", (0, 0, 0.04), 0.28, 0.06, dark)
    # two jaws
    cyl("jawL", (-0.05, 0.12, 0.16), 0.22, 0.04, iron, (math.radians(70), 0, 0))
    cyl("jawR", (-0.05, -0.12, 0.16), 0.22, 0.04, iron, (math.radians(-70), 0, 0))
    for i, a in enumerate(range(-2, 3)):
        cube(f"tooth{i}", (0.12, 0.02 * a, 0.22), (0.04, 0.03, 0.08), dark)
    export(os.path.join(OUT, "trap.glb"))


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
    fur = mat("fur", (0.62, 0.38, 0.18), rough=0.55)
    belly = mat("belly", (0.82, 0.68, 0.48), rough=0.6)
    dark = mat("dark", (0.08, 0.05, 0.04), rough=0.4)
    white = mat("white", (0.95, 0.95, 0.93), rough=0.3)
    # upright, side view, big ears and eyes so it reads as a kangaroo
    sphere("torso", (0.0, 0, 0.85), (0.28, 0.22, 0.48), fur)
    sphere("belly", (0.12, 0, 0.72), (0.16, 0.16, 0.32), belly)
    sphere("hip", (-0.08, 0, 0.48), (0.22, 0.18, 0.22), fur)
    cyl("thigh", (0.05, 0, 0.32), 0.12, 0.36, fur)
    cyl("shin", (0.22, 0, 0.16), 0.06, 0.28, fur, (0, 1.0, 0))
    cube("foot", (0.42, 0, 0.05), (0.46, 0.12, 0.06), dark)
    sphere("head", (0.16, 0, 1.42), (0.18, 0.16, 0.18), fur)
    sphere("snout", (0.34, 0, 1.28), (0.12, 0.09, 0.08), belly)
    # two cartoon eyes on the front of the face
    sphere("eyeL", (0.30, 0.09, 1.52), (0.075, 0.065, 0.08), white)
    sphere("eyeR", (0.30, -0.09, 1.52), (0.075, 0.065, 0.08), white)
    sphere("pupilL", (0.37, 0.09, 1.52), (0.032, 0.028, 0.032), dark)
    sphere("pupilR", (0.37, -0.09, 1.52), (0.032, 0.028, 0.032), dark)
    cone("ear", (0.06, 0.07, 1.78), 0.07, 0.42, fur, (0.15, -0.15, 0))
    cone("ear2", (0.06, -0.07, 1.76), 0.065, 0.40, fur, (0.15, 0.15, 0))
    cyl("arm", (0.22, 0.08, 0.95), 0.04, 0.32, fur, (0.3, 0.5, 0))
    for i, (x, z, s) in enumerate(((-0.28, 0.42, 0.12), (-0.48, 0.28, 0.09), (-0.64, 0.16, 0.06))):
        sphere(f"tail{i}", (x, 0, z), (s * 1.3, s, s), fur, segs=12)
    export(os.path.join(OUT, "kangaroo.glb"))


def _kangaroo_unused():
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
    dingo_run()
    sheep()
    kangaroo()
    galleon()
    hand()
    treadmill()
    settler()
    trap()
