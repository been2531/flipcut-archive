"""Cabin, hand and sailing ship for the v2 stage.

Original geometry, same material palette as build_map_primitives.py.
The cabin is a lit interior (perspective camera, the tank sun rig).
The hand and the ship are exported as GLBs for bake_pbr.py.

blender -b -P build_stage_props.py -- OUT_DIR
"""
import bpy, math, os, sys
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = args[0] if args else "/tmp/stageprops"
os.makedirs(OUT, exist_ok=True)

M = {}

def mat(name, col, metal=0.0, rough=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    M[name] = m

def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M.clear()
    for n, c, me, r in [
        ("white", (0.82, 0.84, 0.86), 0.05, 0.4),
        ("navy", (0.04, 0.07, 0.16), 0.15, 0.45),
        ("wood", (0.28, 0.14, 0.06), 0.05, 0.55),
        ("sailc", (0.86, 0.82, 0.72), 0.0, 0.6),
        ("skin", (0.62, 0.40, 0.28), 0.0, 0.5),
        ("skin2", (0.45, 0.26, 0.16), 0.0, 0.55),
        ("orange", (0.75, 0.32, 0.06), 0.05, 0.45),
        ("blue", (0.05, 0.18, 0.42), 0.1, 0.4),
        ("glass", (0.45, 0.62, 0.75), 0.1, 0.08),
        ("wall", (0.78, 0.72, 0.64), 0.0, 0.7),
        ("floor", (0.22, 0.26, 0.38), 0.05, 0.45),
        ("seat", (0.08, 0.12, 0.28), 0.05, 0.5),
        ("black", (0.02, 0.02, 0.025), 0.2, 0.4),
        ("paper", (0.9, 0.9, 0.88), 0.0, 0.6),
        ("red", (0.55, 0.06, 0.04), 0.1, 0.45),
    ]:
        mat(n, c, me, r)

def use(ob, m):
    ob.data.materials.append(M[m])
    return ob

def cube(n, p, s, m="white", bev=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1, location=p)
    o = bpy.context.object
    o.name = n
    o.dimensions = s
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    use(o, m)
    if bev:
        b = o.modifiers.new("Bevel", "BEVEL")
        b.width = bev
        b.segments = 2
    return o

def cyl(n, p, r, d, m="white", rot=(0, 0, 0), v=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=p)
    o = bpy.context.object
    o.name = n
    o.rotation_euler = rot
    use(o, m)
    for f in o.data.polygons:
        f.use_smooth = True
    return o

def sph(n, p, s, m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=p)
    o = bpy.context.object
    o.name = n
    o.scale = s
    use(o, m)
    for f in o.data.polygons:
        f.use_smooth = True
    return o

def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def export(name):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + ".glb"),
                              export_format="GLB", use_selection=True, export_apply=True)

def hand():
    fresh()
    # palm
    cube("palm", (0, 0, 0.35), (0.55, 0.72, 0.18), "skin", 0.04)
    # fingers
    for i, x in enumerate((-0.18, -0.06, 0.06, 0.18)):
        h = 0.55 - i * 0.04
        cyl(f"f{i}", (x, 0.42, 0.42), 0.055, h, "skin", (math.radians(80), 0, 0), 12)
        sph(f"tip{i}", (x, 0.42 + h * 0.48, 0.55), (0.06, 0.06, 0.05), "skin")
    # thumb
    cyl("thumb", (-0.32, 0.05, 0.32), 0.06, 0.38, "skin2", (math.radians(40), math.radians(70), 0), 12)
    # a small ballot card pinched in the fingers
    cube("card", (0.02, 0.55, 0.62), (0.28, 0.02, 0.18), "paper", 0.005)
    cube("rule", (0.02, 0.56, 0.66), (0.16, 0.015, 0.012), "red", 0)
    export("hand")

def ship():
    fresh()
    # hull
    pts = [(-2.4, -0.35), (-2.1, -0.62), (1.3, -0.7), (2.15, -0.28), (2.45, 0),
           (2.15, 0.28), (1.3, 0.7), (-2.1, 0.62), (-2.4, 0.35)]
    vs = [(x * 0.96, y * 0.72, 0.02) for x, y in pts] + [(x, y, 0.55) for x, y in pts]
    N = len(pts)
    fs = [tuple(range(N - 1, -1, -1)), tuple(range(N, N * 2))]
    fs += [(i, (i + 1) % N, (i + 1) % N + N, i + N) for i in range(N)]
    me = bpy.data.meshes.new("hull")
    me.from_pydata(vs, [], fs)
    me.materials.append(M["wood"])
    o = bpy.data.objects.new("hull", me)
    bpy.context.collection.objects.link(o)
    b = o.modifiers.new("Bevel", "BEVEL")
    b.width = 0.04
    b.segments = 2
    cube("deck", (0, 0, 0.58), (4.2, 1.15, 0.06), "navy", 0.01)
    # masts and square sails
    for i, x in enumerate((-0.9, 0.35, 1.35)):
        cyl(f"mast{i}", (x, 0, 1.55), 0.035, 2.0, "wood", v=8)
        h = 1.15 - i * 0.12
        cube(f"sail{i}", (x + 0.02, 0, 1.35), (0.04, 0.85 - i * 0.1, h), "sailc", 0.01)
        cyl(f"yard{i}", (x, 0, 1.35 + h * 0.45), 0.02, 0.9, "wood", (0, math.radians(90), 0), 8)
    cyl("bowsprit", (2.3, 0, 0.85), 0.03, 1.1, "wood", (0, math.radians(70), 0), 8)
    cube("flag", (-2.15, 0, 2.15), (0.02, 0.28, 0.16), "red", 0)
    export("sail")

def suns(scene):
    def sun(name, energy, rot, col, ang):
        L = bpy.data.lights.new(name, "SUN")
        L.energy = energy
        L.color = col
        L.angle = math.radians(ang)
        ob = bpy.data.objects.new(name, L)
        scene.collection.objects.link(ob)
        ob.rotation_euler = tuple(math.radians(r) for r in rot)
    sun("Key", 4.2, (42, 0, -42), (1.0, 0.95, 0.88), 6)
    sun("Rim", 1.6, (60, 0, 150), (0.80, 0.88, 1.0), 12)

def cabin():
    fresh()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 8
    sc.cycles.use_denoising = bool(getattr(bpy.app.build_options, "openimagedenoise", False))
    sc.render.film_transparent = False
    sc.render.resolution_x = 720
    sc.render.resolution_y = 1280
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (0.55, 0.68, 0.85, 1)
    bg.inputs[1].default_value = 0.35
    o = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs[0], o.inputs[0])
    # shell
    cube("floor", (0, 0, 0), (3.2, 2.4, 0.08), "floor", 0.01)
    cube("ceiling", (0, 0, 2.15), (3.2, 2.4, 0.08), "wall", 0.01)
    cube("wallL", (-1.55, 0, 1.05), (0.08, 2.4, 2.1), "wall", 0.01)
    cube("wallR", (1.55, 0, 1.05), (0.08, 2.4, 2.1), "wall", 0.01)
    cube("wallB", (0, 1.15, 1.05), (3.2, 0.08, 2.1), "wall", 0.01)
    # windows
    for x in (-1.15, 1.15):
        cube(f"win{x}", (x, 1.12, 1.35), (0.55, 0.04, 0.42), "glass", 0)
    # seats
    for x in (-0.28, 0.28):
        cube(f"seat{x}", (x, 0.22, 0.38), (0.5, 0.55, 0.55), "seat", 0.03)
        cube(f"back{x}", (x, 0.46, 0.78), (0.5, 0.1, 0.62), "seat", 0.02)
    def person(x, shirt, vest=None):
        sph(f"head{x}", (x, -0.05, 1.15), (0.2, 0.18, 0.22), "skin")
        cube(f"hair{x}", (x, 0.0, 1.32), (0.32, 0.24, 0.1), "skin2", 0.02)
        cube(f"body{x}", (x, -0.04, 0.78), (0.34, 0.24, 0.5), shirt, 0.02)
        if vest:
            cube(f"vest{x}", (x, -0.14, 0.82), (0.22, 0.08, 0.38), vest, 0.01)
        sph(f"eyeL{x}", (x - 0.07, -0.2, 1.16), (0.045, 0.03, 0.04), "black")
        sph(f"eyeR{x}", (x + 0.07, -0.2, 1.16), (0.045, 0.03, 0.04), "black")
    person(-0.32, "navy", "blue")
    person(0.32, "orange", None)
    cube("camera", (0.48, -0.08, 0.95), (0.14, 0.08, 0.1), "black", 0.005)
    cyl("lens", (0.48, -0.16, 0.95), 0.035, 0.04, "glass", (math.radians(90), 0, 0), 16)
    suns(sc)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 36
    cam.location = (0.0, -1.15, 1.15)
    target = __import__("mathutils").Vector((0.0, -0.05, 1.12))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x = 1080
    sc.render.resolution_y = 1920
    sc.render.filepath = os.path.join(OUT, "cabin.png")
    bpy.ops.render.render(write_still=True)
    print("CABIN", sc.render.filepath)

only = args[1] if len(args) > 1 else "all"
if only in ("all", "meshes"):
    hand()
    ship()
if only in ("all", "cabin"):
    cabin()
print("DONE", OUT)
