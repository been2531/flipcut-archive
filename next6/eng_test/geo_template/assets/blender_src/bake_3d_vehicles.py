"""Bakes 512x512 RGBA top-down 3D renders (Cycles, PBR) for GGT on-map vehicles.
Native heading for every asset = +X (bow / nose points RIGHT in the PNG, 0 deg) so on-map rot_deg == heading."""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector
OUT="/workspace/lean_main/next6/eng_test/geo_template/assets/icons_hf"
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene; sc.render.engine="CYCLES"; sc.cycles.device="CPU"; sc.cycles.samples=64
    try: sc.cycles.use_denoising=True
    except Exception: pass
    sc.render.film_transparent=True; sc.render.resolution_x=512; sc.render.resolution_y=512
    sc.render.image_settings.file_format="PNG"; sc.render.image_settings.color_mode="RGBA"
    sc.view_settings.view_transform="Standard"
    w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True
    bg=w.node_tree.nodes["Background"]; bg.inputs[0].default_value=(0.55,0.65,0.8,1); bg.inputs[1].default_value=0.55
    return sc
def mat(name,col,metal=0.0,rough=0.45,spec=0.5):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*col,1); b.inputs["Metallic"].default_value=metal; b.inputs["Roughness"].default_value=rough
    return m
def put(o,m): o.data.materials.append(m); return o
def box(loc,dims,m,bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc); o=bpy.context.object; o.scale=(dims[0]/2,dims[1]/2,dims[2]/2)
    bpy.ops.object.transform_apply(scale=True)
    if bevel>0:
        md=o.modifiers.new("b","BEVEL"); md.width=bevel; md.segments=2
    bpy.ops.object.shade_smooth() if bevel>0 else None
    return put(o,m)
def cyl(loc,r,depth,m,rot=(0,math.pi/2,0),verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=depth,location=loc,rotation=rot); o=bpy.context.object
    bpy.ops.object.shade_smooth(); return put(o,m)
def cone(loc,r1,r2,depth,m,rot=(0,math.pi/2,0)):
    bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=r1,radius2=r2,depth=depth,location=loc,rotation=rot); o=bpy.context.object
    bpy.ops.object.shade_smooth(); return put(o,m)
def lights_cam(sc,ortho,cx=0.0):
    bpy.ops.object.light_add(type="SUN",rotation=(math.radians(38),math.radians(-28),math.radians(-35))); s=bpy.context.object; s.data.energy=4.2; s.data.angle=math.radians(4)
    bpy.ops.object.camera_add(location=(cx,0,30),rotation=(0,0,0)); c=bpy.context.object; c.data.type="ORTHO"; c.data.ortho_scale=ortho; sc.camera=c
def render(path):
    bpy.context.scene.render.filepath=path; bpy.ops.render.render(write_still=True)

# ------------------------------------------------------------------ container ship (top-down, bow +X)
def ship():
    sc=reset(); random.seed(7)
    L,B,D=9.0,1.45,0.55
    red=mat("hull_red",(0.04,0.045,0.05),rough=0.5); deck=mat("deck",(0.30,0.07,0.06),rough=0.65)
    white=mat("white",(0.92,0.93,0.95),rough=0.35); dark=mat("dark",(0.05,0.06,0.08),rough=0.3)
    # hull outline: square-ish stern, long fine bow
    pts=[(-L/2,-B/2*0.92),(-L/2+0.25,-B/2),(L/2-2.3,-B/2),(L/2-0.9,-B/2*0.62),(L/2,0.0),(L/2-0.9,B/2*0.62),(L/2-2.3,B/2),(-L/2+0.25,B/2),(-L/2,B/2*0.92)]
    me=bpy.data.meshes.new("hull"); bm=bmesh.new()
    vs=[bm.verts.new((x,y,0)) for x,y in pts]; f=bm.faces.new(vs)
    r=bmesh.ops.extrude_face_region(bm,geom=[f]); top=[e for e in r["geom"] if isinstance(e,bmesh.types.BMVert)]
    for v in top: v.co.z=D
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    h=bpy.data.objects.new("hull",me); bpy.context.collection.objects.link(h); h.data.materials.append(red); h.data.materials.append(deck)
    for p in h.data.polygons:
        if p.normal.z>0.9: p.material_index=1
    md=h.modifiers.new("b","BEVEL"); md.width=0.06; md.segments=3
    # container bays
    cols=[(0.70,0.10,0.08),(0.08,0.25,0.62),(0.10,0.45,0.25),(0.85,0.45,0.05),(0.75,0.72,0.70),(0.35,0.12,0.45),(0.05,0.45,0.60),(0.80,0.65,0.10)]
    cms=[mat(f"c{i}",c,rough=0.55) for i,c in enumerate(cols)]
    x=-L/2+1.65
    while x<L/2-2.0:
        rows=6 if x<L/2-2.9 else 4
        for j in range(rows):
            y=(j-(rows-1)/2)*(B*0.82/6)
            hgt=D+0.18*random.randint(2,5)
            box((x,y,hgt/2+D/2),(0.56,B*0.82/6*0.94,hgt-D*0.0),cms[random.randrange(len(cms))],bevel=0.012)
        x+=0.62
    # bridge tower at stern, funnel, radar mast
    box((-L/2+0.85,0,D+0.75),(0.55,B*0.98,1.5),white,bevel=0.03)
    box((-L/2+1.05,0,D+1.2),(0.08,B*1.02,0.18),dark)        # bridge window band
    box((-L/2+0.45,0,D+0.95),(0.32,0.42,1.9),mat("fun",(0.6,0.07,0.05)),bevel=0.04) # funnel
    cyl((-L/2+0.80,0,D+1.8),0.03,0.9,white,rot=(0,0,0),verts=12)
    box((-L/2+0.80,0,D+2.2),(0.05,0.55,0.05),white)
    lights_cam(sc,L*1.08)
    render(f"{OUT}/cargo_ship_3d_topdown.png")

# ------------------------------------------------------------------ Ariane-style launcher (side view lying along +X, nose right)
def ariane():
    sc=reset()
    white=mat("w",(0.93,0.94,0.96),metal=0.15,rough=0.3); grey=mat("g",(0.55,0.58,0.62),metal=0.6,rough=0.35)
    darkr=mat("d",(0.06,0.07,0.09),rough=0.35); noz=mat("n",(0.18,0.16,0.15),metal=0.85,rough=0.28)
    # core stage
    cyl((0,0,0),0.42,6.2,white)
    for xr in (-1.6,0.9,2.6): cyl((xr,0,0),0.425,0.07,grey)   # panel seam rings
    cyl((3.25,0,0),0.43,0.28,darkr)                            # dark interstage ring
    # upper stage + ogive fairing
    cyl((3.75,0,0),0.46,0.75,white)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=1,location=(4.12,0,0)); o=bpy.context.object
    o.scale=(1.25,0.46,0.46); bpy.ops.object.shade_smooth(); put(o,white)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.object.mode_set(mode="OBJECT")
    for v in o.data.vertices:                                 # keep only nose half (ogive)
        if v.co.x<0: v.co.x=0
    # core nozzle (gimbal bell)
    cone((-3.35,0,0),0.34,0.16,0.5,noz,rot=(0,-math.pi/2,0))
    # twin solid rocket boosters (SRB)
    for sy in (-1,1):
        cyl((-0.55,sy*0.66,0),0.24,5.0,white)
        cyl((-0.1,sy*0.66,0),0.245,0.06,grey); cyl((1.2,sy*0.66,0),0.245,0.06,grey)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=1,location=(1.95,sy*0.66,0)); n=bpy.context.object
        n.scale=(0.55,0.24,0.24); bpy.ops.object.shade_smooth(); put(n,white)
        for v in n.data.vertices:
            if v.co.x<0: v.co.x=0
        cone((-3.2,sy*0.66,0),0.22,0.13,0.42,noz,rot=(0,-math.pi/2,0))
    for o in bpy.data.objects:
        if o.type=="MESH": o.rotation_euler.x+=math.radians(0)
    lights_cam(sc,10.4,cx=0.85)
    render(f"{OUT}/ariane_rocket_3d.png")
    # spent booster: single SRB
    sc=reset()
    white=mat("w",(0.93,0.94,0.96),metal=0.15,rough=0.3); grey=mat("g",(0.55,0.58,0.62),metal=0.6,rough=0.35); noz=mat("n",(0.18,0.16,0.15),metal=0.85,rough=0.28)
    cyl((0,0,0),0.24,5.0,white); cyl((0.45,0,0),0.245,0.06,grey); cyl((-1.0,0,0),0.245,0.06,grey)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=1,location=(2.5,0,0)); n=bpy.context.object
    n.scale=(0.55,0.24,0.24); bpy.ops.object.shade_smooth(); put(n,white)
    for v in n.data.vertices:
        if v.co.x<0: v.co.x=0
    cone((-2.7,0,0),0.22,0.13,0.42,noz,rot=(0,-math.pi/2,0))
    lights_cam(sc,6.4)
    render(f"{OUT}/ariane_booster_3d.png")

which=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else ["ship","ariane"]
if "ship" in which: ship()
if "ariane" in which: ariane()
