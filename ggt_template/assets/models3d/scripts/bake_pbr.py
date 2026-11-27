"""GlobeFlip premium prop bake (Blender 4.x, Cycles CPU, headless).

Keeps the model's own materials (no white-matte override), lights it with one
consistent rig (warm key sun from upper-left, cool sky fill, rim), and bakes a
soft contact shadow into the alpha via a shadow catcher. Rigged characters are
posed from their walk/idle action.

blender -b -P bake_pbr.py -- --input m.glb --out props/name --yaws 0,45 \
        [--elev 32] [--size 512] [--samples 48] [--action walk] [--frame 0.3]
Writes <out>.png (+ _yNNN.png). Post (crop, outline) is done by bake_post.py.
"""
import bpy, math, os, sys, argparse
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--input", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--size", type=int, default=512)
ap.add_argument("--yaws", default="0")
ap.add_argument("--elev", type=float, default=32.0)
ap.add_argument("--azim", type=float, default=-35.0)
ap.add_argument("--samples", type=int, default=48)
ap.add_argument("--action", default="walk,idle")
ap.add_argument("--frame", type=float, default=0.3)
ap.add_argument("--exposure", type=float, default=0.0)
ap.add_argument("--sat", type=float, default=1.0)
a = ap.parse_args(argv)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = a.samples
# Official Blender ships OpenImageDenoise. The apt build often does not, and
# asking it to denoise aborts the render. The light rig is unchanged.
denoisers = []
try:
    denoisers = [i.identifier for i in sc.cycles.bl_rna.properties["denoiser"].enum_items]
except Exception:
    denoisers = []
sc.cycles.use_denoising = "OPENIMAGEDENOISE" in denoisers
sc.cycles.max_bounces = 6
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = a.size
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "AgX"
try:
    sc.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass
sc.view_settings.exposure = a.exposure

w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs[0].default_value = (0.55, 0.68, 0.85, 1); bg.inputs[1].default_value = 0.55
o = nt.nodes.new("ShaderNodeOutputWorld"); nt.links.new(bg.outputs[0], o.inputs[0])

ext = os.path.splitext(a.input)[1].lower()
before = set(bpy.data.objects)
if ext in (".glb", ".gltf"):
    bpy.ops.import_scene.gltf(filepath=a.input)
elif ext == ".obj":
    bpy.ops.wm.obj_import(filepath=a.input)
elif ext == ".fbx":
    bpy.ops.import_scene.fbx(filepath=a.input)
new = [ob for ob in bpy.data.objects if ob not in before]

# pose rigged characters from a walk / idle action
arms = [ob for ob in new if ob.type == "ARMATURE"]
if arms and bpy.data.actions:
    acts = list(bpy.data.actions)
    pick = None
    for key in a.action.split(","):
        for ac in acts:
            n = ac.name.lower()
            if key in n and "run" not in n and "gun" not in n:
                pick = ac; break
        if pick: break
    pick = pick or acts[0]
    for arm in arms:
        arm.animation_data_create(); arm.animation_data.action = pick
    f0, f1 = pick.frame_range
    sc.frame_set(int(f0 + (f1 - f0) * a.frame))

root = bpy.data.objects.new("Root", None); sc.collection.objects.link(root)
for ob in new:
    if ob.parent is None:
        ob.parent = root
bpy.context.view_layer.update()

def world_bbox():
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for ob in new:
        if ob.type != "MESH":
            continue
        ev = ob.evaluated_get(dg); me = ev.to_mesh()
        mw = ev.matrix_world
        pts += [mw @ v.co for v in me.vertices]
        ev.to_mesh_clear()
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi

lo, hi = world_bbox()
k = 2.0 / max(hi - lo)
root.scale = (k, k, k); bpy.context.view_layer.update()
lo, hi = world_bbox()
root.location -= Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)); bpy.context.view_layer.update()

# gentle saturation lift on the model's own materials (low-poly packs read grey under AgX)
if abs(a.sat - 1.0) > 1e-3:
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                inp = n.inputs["Base Color"]
                if inp.is_linked:
                    src = inp.links[0].from_socket
                    hsv = m.node_tree.nodes.new("ShaderNodeHueSaturation")
                    hsv.inputs["Saturation"].default_value = a.sat
                    m.node_tree.links.new(src, hsv.inputs["Color"])
                    m.node_tree.links.new(hsv.outputs["Color"], inp)
                else:
                    import colorsys
                    r, g, b, al = inp.default_value
                    h, s, v = colorsys.rgb_to_hsv(r, g, b)
                    inp.default_value = (*colorsys.hsv_to_rgb(h, min(1, s * a.sat), v), al)
                n.inputs["Roughness"].default_value = max(0.35, min(0.8, n.inputs["Roughness"].default_value))

cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam)
cam.data.type = "ORTHO"; sc.camera = cam
el, az = math.radians(a.elev), math.radians(a.azim)
D = 8.0
cam.location = (D * math.cos(el) * math.sin(az), -D * math.cos(el) * math.cos(az), D * math.sin(el))
cam.rotation_euler = (Vector((0, 0, 0.6)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.ortho_scale = 3.0

def sun(name, energy, rot, col, ang):
    L = bpy.data.lights.new(name, "SUN"); L.energy = energy; L.color = col; L.angle = math.radians(ang)
    ob = bpy.data.objects.new(name, L); sc.collection.objects.link(ob)
    ob.rotation_euler = tuple(math.radians(r) for r in rot)
sun("Key", 4.2, (42, 0, -42), (1.0, 0.95, 0.88), 6)       # upper-left -> shadow lower-right
sun("Rim", 1.6, (60, 0, 150), (0.80, 0.88, 1.0), 12)

bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
pl = bpy.context.active_object; pl.is_shadow_catcher = True

for yaw in [float(x) for x in a.yaws.split(",") if x.strip()]:
    root.rotation_euler = (0, 0, math.radians(yaw)); bpy.context.view_layer.update()
    suf = "" if abs(yaw) < 1e-6 else f"_y{int(round(yaw)):03d}"
    sc.render.filepath = f"{a.out}{suf}.png"
    bpy.ops.render.render(write_still=True)
print("DONE", a.out)
