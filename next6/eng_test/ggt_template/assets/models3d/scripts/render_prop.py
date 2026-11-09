"""
GlobeFlip house-look prop renderer (Blender 4.x headless).
Keeps each mesh's natural / material colors (matte, not glossy emoji),
adds shaded sides/top via key+fill lights, soft cast shadow, 3/4 top-down.
Outputs:
  props/<name>.png          — model only (alpha)
  props/<name>_shadow.png   — soft cast shadow (black + alpha)
  props/<name>_yNNN.png     — yaw variants
"""
import bpy
import math
import os
import sys
import argparse
from mathutils import Vector

argv = sys.argv
argv = argv[argv.index("--") + 1:] if "--" in argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--input", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--size", type=int, default=512)
ap.add_argument("--yaws", default="0")
ap.add_argument("--color", default="keep")  # keep | white | grey | red
ap.add_argument("--samples", type=int, default=24)
args = ap.parse_args(argv)

FLAT = {
    "white": (0.92, 0.92, 0.94, 1.0),
    "grey":  (0.78, 0.78, 0.80, 1.0),
    "red":   (0.85, 0.18, 0.18, 1.0),
}
YAWS = [float(x) for x in args.yaws.split(",") if x.strip() != ""]

def reset_scene(engine="CYCLES"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = engine
    if engine == "CYCLES":
        scene.cycles.device = "CPU"
        scene.cycles.samples = args.samples
        scene.cycles.use_denoising = True
        scene.cycles.preview_samples = args.samples
    else:
        scene.eevee.taa_render_samples = max(16, args.samples)
    scene.render.film_transparent = True
    scene.render.resolution_x = args.size
    scene.render.resolution_y = args.size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (0, 0, 0, 1)
    bg.inputs[1].default_value = 0.0
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs[0], out.inputs[0])
    return scene

def import_model(path):
    ext = os.path.splitext(path)[1].lower()
    before = set(bpy.data.objects)
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    else:
        raise RuntimeError(f"unsupported: {ext}")
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    if not meshes:
        raise RuntimeError("no mesh")
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    for o in list(bpy.data.objects):
        if o != obj:
            bpy.data.objects.remove(o, do_unlink=True)
    return obj

def make_matte(color):
    mat = bpy.data.materials.new("HouseMatte")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.12
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return mat

def _avg_viewport_color(mat):
    """Best-effort solid color from an existing material."""
    if mat is None:
        return (0.72, 0.70, 0.66, 1.0)
    if hasattr(mat, "diffuse_color"):
        c = mat.diffuse_color
        return (float(c[0]), float(c[1]), float(c[2]), 1.0)
    return (0.72, 0.70, 0.66, 1.0)


def fix_missing_textures(obj, input_path):
    """Kenney GLBs reference Textures/colormap.png which may be missing after pack cleanup.
    Reload car/water colormaps from raw/_tex based on stem heuristics."""
    root=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'raw', '_tex')
    stem=os.path.basename(input_path).lower()
    if any(x in stem for x in ('ship','boat','water','pirate')):
        tex=os.path.join(root, 'kenney_water_colormap.png')
    elif any(x in stem for x in ('car_','truck','van','ambulance','taxi','suv','firetruck')):
        tex=os.path.join(root, 'kenney_car_colormap.png')
    else:
        tex=os.path.join(root, 'kenney_car_colormap.png')
    # also try sidecar next to input
    sidecar=os.path.join(os.path.dirname(input_path), 'Textures', 'colormap.png')
    for img in list(bpy.data.images):
        if img.size[0] == 0 or img.size[1] == 0:
            for cand in (sidecar, tex):
                if cand and os.path.isfile(cand):
                    try:
                        img.filepath = cand
                        img.reload()
                        print('RELOADED_TEX', img.name, '<-', cand, 'size', list(img.size))
                        if img.size[0] > 0:
                            break
                    except Exception as e:
                        print('TEX_FAIL', cand, e)

def harden_matte_keep_color(obj):
    """Keep base colors / textures; force matte non-metallic (no glossy emoji)."""
    if args.color != "keep":
        flat = FLAT.get(args.color, FLAT["white"])
        mat = make_matte(flat)
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        return
    if not obj.data.materials:
        # try vertex colors
        if obj.data.color_attributes:
            mat = bpy.data.materials.new("VCMatte")
            mat.use_nodes = True
            nt = mat.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            vc = nt.nodes.new("ShaderNodeVertexColor")
            vc.layer_name = obj.data.color_attributes[0].name
            nt.links.new(vc.outputs[0], bsdf.inputs["Base Color"])
            bsdf.inputs["Roughness"].default_value = 0.85
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.12
            bsdf.inputs["Metallic"].default_value = 0.0
            nt.links.new(bsdf.outputs[0], out.inputs[0])
            obj.data.materials.append(mat)
            return
        obj.data.materials.append(make_matte((0.75, 0.72, 0.68, 1.0)))
        return
    for i, mat in enumerate(list(obj.data.materials)):
        if mat is None:
            obj.data.materials[i] = make_matte((0.72, 0.70, 0.66, 1.0))
            continue
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            # rebuild around existing color / first image texture
            base = _avg_viewport_color(mat)
            img = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image), None)
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            if img is not None:
                tex = nt.nodes.new("ShaderNodeTexImage")
                tex.image = img.image
                nt.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
            else:
                bsdf.inputs["Base Color"].default_value = base
            nt.links.new(bsdf.outputs[0], out.inputs[0])
        # matte-ify in place; leave Base Color sockets/links alone
        bsdf.inputs["Roughness"].default_value = max(0.75, float(bsdf.inputs["Roughness"].default_value))
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.12
        if "Specular" in bsdf.inputs:
            try:
                bsdf.inputs["Specular"].default_value = 0.15
            except Exception:
                pass
        met = bsdf.inputs["Metallic"].default_value
        bsdf.inputs["Metallic"].default_value = min(float(met), 0.25)
        # kill emission glow (emoji look)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 0.0
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.0
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.0

def normalize_object(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bbox = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    min_v = Vector((min(v.x for v in bbox), min(v.y for v in bbox), min(v.z for v in bbox)))
    max_v = Vector((max(v.x for v in bbox), max(v.y for v in bbox), max(v.z for v in bbox)))
    size = max_v - min_v
    longest = max(size.x, size.y, size.z) or 1.0
    obj.scale = (2.0 / longest,) * 3
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bbox = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    min_v = Vector((min(v.x for v in bbox), min(v.y for v in bbox), min(v.z for v in bbox)))
    max_v = Vector((max(v.x for v in bbox), max(v.y for v in bbox), max(v.z for v in bbox)))
    center = (min_v + max_v) * 0.5
    obj.location -= Vector((center.x, center.y, min_v.z))
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    return obj

def setup_camera(scene):
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 3.2
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    elev = math.radians(55)
    azim = math.radians(-40)
    dist = 6.0
    cam.location = (
        dist * math.cos(elev) * math.sin(azim),
        -dist * math.cos(elev) * math.cos(azim),
        dist * math.sin(elev),
    )
    direction = Vector((0, 0, 0.55)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return cam

def setup_lights(scene):
    key_data = bpy.data.lights.new("Key", type="SUN")
    key_data.energy = 3.5
    key_data.angle = math.radians(8)
    key_data.color = (1.0, 0.98, 0.95)
    key = bpy.data.objects.new("Key", key_data)
    scene.collection.objects.link(key)
    key.rotation_euler = (math.radians(50), math.radians(0), math.radians(-40))

    fill_data = bpy.data.lights.new("Fill", type="SUN")
    fill_data.energy = 0.55
    fill_data.angle = math.radians(40)
    fill = bpy.data.objects.new("Fill", fill_data)
    scene.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(70), 0, math.radians(140))
    return key, fill

def render_to(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

def main():
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    scene = reset_scene("CYCLES")
    obj = import_model(args.input)
    fix_missing_textures(obj, args.input)
    harden_matte_keep_color(obj)
    normalize_object(obj)
    setup_camera(scene)
    setup_lights(scene)

    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    plane = bpy.context.active_object
    plane.name = "ShadowCatcher"
    plane.is_shadow_catcher = True
    plane.visible_glossy = False
    plane.visible_diffuse = True

    for yaw in YAWS:
        suffix = "" if abs(yaw) < 1e-6 else f"_y{int(round(yaw)):03d}"
        obj.rotation_euler = (0, 0, math.radians(yaw))
        bpy.context.view_layer.update()

        plane.hide_render = True
        obj.hide_render = False
        scene.render.film_transparent = True
        render_to(f"{args.out}{suffix}.png")

        plane.hide_render = False
        obj.hide_render = False
        obj.is_holdout = True
        render_to(f"{args.out}{suffix}_shadow.png")
        obj.is_holdout = False

    print("DONE", args.out, "color="+args.color)

main()
