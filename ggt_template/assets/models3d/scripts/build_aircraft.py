"""Original CC0 GlobeFlip aircraft / missile miniatures (no imported geometry).

Lofted fuselages (smooth cross-section stations), airfoil-section wings and
fins, nacelles, propellers and rotors, in the same material palette as
build_map_primitives.py, so bake_pbr.py lights them like the ships and tanks.
Nose / flight direction is +X; vertical stacks stand on Z=0.

blender -b -P build_aircraft.py -- OUT_DIR [name,name]
Writes OUT_DIR/<name>.glb for fighter_jet, airliner, bomber_b29, helicopter,
ballistic_missile, cruise_missile, rocket.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = args[0] if args else '/tmp/aircraft'
ONLY = set(args[1].split(',')) if len(args) > 1 else None
os.makedirs(OUT, exist_ok=True)

M = {}
def mat(name, col, metal=0.0, rough=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    m.diffuse_color = (*col, 1); M[name] = m
for n, c, me, r in [
        ('jetgrey', (.075, .09, .105), .12, .5), ('jetdark', (.10, .12, .14), .3, .5),
        ('white', (.86, .88, .90), .12, .32), ('blue', (.05, .28, .72), .15, .32),
        ('sky', (.12, .48, .88), .12, .28),
        ('alu', (.45, .47, .48), .55, .38), ('olive', (.075, .10, .04), .1, .55),
        ('black', (.012, .015, .018), .1, .45), ('glass', (.02, .07, .10), .6, .08),
        ('grey', (.21, .26, .28), .45, .45), ('red', (.55, .05, .03), .2, .4),
        ('steel', (.37, .42, .44), .7, .35), ('orange', (.75, .30, .04), .2, .45),
        ('yellow', (.85, .55, .045), .3, .45)]:
    mat(n, c, me, r)

def _obj(name, vs, fs, m, smooth=True, sub=0):
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.materials.append(M[m])
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = smooth
    if sub:
        s = ob.modifiers.new('Sub', 'SUBSURF'); s.levels = s.render_levels = sub
    return ob

def loft(name, st, m, n=28, axis='x', sub=1, sq=2.0):
    """st: (pos, ry, rz, zc[, yc]) stations along the axis. Zero radius closes
    to a point. sq > 2 squares the section (super-ellipse)."""
    vs, fs, rings = [], [], []
    for s in st:
        p, ry, rz, zc = s[:4]; yc = s[4] if len(s) > 4 else 0.0
        if ry < 1e-4 and rz < 1e-4:
            rings.append([len(vs)]); vs.append(_ax(axis, p, yc, zc)); continue
        ring = []
        for k in range(n):
            a = 2 * math.pi * k / n
            c, si = math.cos(a), math.sin(a)
            e = 2.0 / sq
            y = yc + ry * math.copysign(abs(c) ** e, c)
            z = zc + rz * math.copysign(abs(si) ** e, si)
            ring.append(len(vs)); vs.append(_ax(axis, p, y, z))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        if len(r0) == 1:
            fs += [(r0[0], r1[(k + 1) % n], r1[k]) for k in range(n)]
        elif len(r1) == 1:
            fs += [(r0[k], r0[(k + 1) % n], r1[0]) for k in range(n)]
        else:
            fs += [(r0[k], r0[(k + 1) % n], r1[(k + 1) % n], r1[k]) for k in range(n)]
    if len(rings[0]) > 1: fs.append(tuple(rings[0]))
    if len(rings[-1]) > 1: fs.append(tuple(rings[-1]))
    return _obj(name, vs, fs, m, True, sub)

def _ax(axis, p, y, z):
    return (p, y, z) if axis == 'x' else (y, z, p) if axis == 'y' else (z, y, p)

FOIL = [(0, 0), (.04, .55), (.12, .85), (.28, 1), (.48, .88), (.72, .52), (1, .04)]
def wing(name, x, z, root, tip, span, sweep, m, thick=.11, dih=0.0, vertical=False,
         y0=0.0, both=True, y=0.0):
    """Airfoil-section wing. Leading edge at x (root), runs aft by chord.
    Spans +-span along Y (both) or up Z (vertical)."""
    ts = [-1, -.5, 0, .5, 1] if both else [0, .5, 1]
    vs, fs, rows = [], [], []
    for t in ts:
        a = abs(t); c = root + (tip - root) * a
        le = x - sweep * a
        sp = y0 + span * t if not vertical else 0
        row = []
        for f, h in FOIL + [(f, -h) for f, h in reversed(FOIL[1:-1])]:
            px = le - f * c; ht = h * thick * c * .5
            if vertical:
                row.append(len(vs)); vs.append((px, y + ht, z + span * a))
            else:
                row.append(len(vs)); vs.append((px, y + sp, z + dih * a + ht))
        rows.append(row)
    k = len(rows[0])
    for r0, r1 in zip(rows, rows[1:]):
        fs += [(r0[i], r0[(i + 1) % k], r1[(i + 1) % k], r1[i]) for i in range(k)]
    fs += [tuple(rows[0]), tuple(rows[-1])]
    return _obj(name, vs, fs, m, True, 0)

def box(name, p, s, m, rot=(0, 0, 0), bev=.02):
    bpy.ops.mesh.primitive_cube_add(size=1, location=p); o = bpy.context.object; o.name = name
    o.dimensions = s; o.rotation_euler = rot
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(M[m])
    if bev:
        b = o.modifiers.new('Bevel', 'BEVEL'); b.width = bev; b.segments = 2
    return o

def cyl(name, p, r, d, m, rot=(0, 0, 0), v=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=p)
    o = bpy.context.object; o.name = name; o.rotation_euler = rot; o.data.materials.append(M[m])
    for f in o.data.polygons: f.use_smooth = True
    b = o.modifiers.new('Bevel', 'BEVEL'); b.width = min(r * .15, .02); b.segments = 2
    o.modifiers.new('WN', 'WEIGHTED_NORMAL')
    return o

def tube(name, a, b, r, m):
    a, b = Vector(a), Vector(b); d = b - a
    o = cyl(name, (a + b) / 2, r, d.length, m, v=12)
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); return o

def ellip(name, p, s, m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=14, location=p)
    o = bpy.context.object; o.name = name; o.scale = s; o.data.materials.append(M[m])
    for f in o.data.polygons: f.use_smooth = True
    return o

ROTY = (0, math.pi / 2, 0)

def fighter_jet():
    Z = .55
    loft('fuselage', [(2.15, 0, 0, Z), (1.95, .05, .05, Z), (1.55, .13, .13, Z + .01), (1.0, .21, .21, Z + .02),
                      (.4, .30, .22, Z), (-.6, .32, .21, Z), (-1.5, .25, .19, Z), (-1.95, .17, .16, Z)],
         'jetgrey', sq=2.6)
    ellip('canopy', (1.0, 0, Z + .2), (.5, .13, .12), 'glass')
    for s in (-1, 1):
        loft(f'intake{s}', [(.95, .1, .12, Z - .05, s * .33), (.3, .12, .13, Z - .05, s * .3),
                            (-.4, .1, .11, Z - .02, s * .26)], 'jetgrey', n=16, sq=3)
        box(f'intake mouth{s}', (.94, s * .33, Z - .05), (.03, .18, .2), 'black', bev=.005)
        cyl(f'missile{s}', (-.15, s * 1.12, Z - .1), .04, 1.0, 'white', ROTY, 12)
        loft(f'missile nose{s}', [(.45, .04, .04, Z - .1, s * 1.12), (.6, 0, 0, Z - .1, s * 1.12)], 'white', n=12, sub=0)
    wing('wing', .75, Z - .04, 2.1, .38, 1.55, 1.3, 'jetgrey', .06)
    wing('stab', -1.3, Z - .02, .8, .3, .85, .45, 'jetgrey', .07, dih=-.04)
    for s in (-1, 1):
        wing(f'fin{s}', -1.0, Z + .12, .95, .35, .8, .55, 'jetgrey', .07, vertical=True, y=s * .2)
    cyl('nozzle', (-2.05, 0, Z), .16, .3, 'jetdark', ROTY)
    cyl('nozzle dark', (-2.2, 0, Z), .12, .04, 'black', ROTY)
    for s in (-1, 1):
        box(f'pylon{s}', (-.1, s * 1.12, Z - .05), (.3, .03, .07), 'jetdark', bev=.005)

def airliner():
    Z = .75
    loft('fuselage', [(3.2, 0, 0, Z - .04), (3.12, .12, .12, Z - .05), (2.85, .27, .28, Z - .02), (2.4, .34, .36, Z),
                      (-1.6, .34, .36, Z), (-2.5, .26, .27, Z + .1), (-3.0, .12, .13, Z + .2), (-3.15, 0, 0, Z + .23)],
         'white', n=32)
    for s in (-1, 1):
        box(f'cockpit{s}', (2.9, s * .2, Z + .13), (.2, .14, .08), 'glass', (0, 0, s * .5), bev=.01)
        box(f'cheatline{s}', (.2, s * .345, Z - .06), (4.6, .01, .07), 'blue', bev=0)
        for i in range(20):
            box(f'win{s}{i}', (2.1 - i * .2, s * .343, Z + .1), (.07, .01, .08), 'glass', bev=0)
        loft(f'nacelle{s}', [(.95, .17, .17, Z - .4, s * 1.05), (.5, .19, .19, Z - .4, s * 1.05),
                             (-.1, .14, .14, Z - .38, s * 1.05), (-.3, .07, .07, Z - .37, s * 1.05)], 'blue', n=20, sub=1)
        cyl(f'fan{s}', (.96, s * 1.05, Z - .4), .14, .02, 'white', ROTY)
        box(f'pylon{s}', (.35, s * 1.05, Z - .24), (.6, .05, .2), 'white', bev=.01)
    wing('wing', .75, Z - .2, 1.5, .4, 3.0, 1.35, 'sky', .11, dih=.22)
    wing('stab', -2.45, Z + .16, .7, .28, 1.05, .55, 'sky', .08, dih=.08)
    wing('fin', -2.15, Z + .25, 1.1, .45, 1.15, .85, 'sky', .08, vertical=True)

def bomber_b29():
    Z = .65
    loft('fuselage', [(3.0, .05, .05, Z), (2.92, .2, .2, Z), (2.7, .3, .3, Z), (2.3, .33, .33, Z),
                      (-1.6, .33, .33, Z), (-2.6, .22, .24, Z + .05), (-3.0, .08, .1, Z + .1), (-3.08, 0, 0, Z + .1)],
         'alu', n=32)
    ellip('glazed nose', (2.78, 0, Z), (.26, .29, .29), 'glass')
    for k in range(5):
        box(f'frame{k}', (2.86 - k * .07, 0, Z), (.012, .6, .6), 'alu', bev=0)
    for x, zz in [(1.7, Z + .33), (.2, Z + .33), (-.2, Z - .33), (1.4, Z - .33)]:
        ellip('gun blister', (x, 0, zz), (.13, .1, .07), 'glass')
    wing('wing', 1.0, Z - .02, 1.25, .45, 3.5, .45, 'alu', .12, dih=.12)
    for s in (-1, 1):
        for yy in (.95, 1.85):
            y = s * yy; zc = Z - .02 + .12 * yy / 3.5
            loft(f'nacelle{s}{yy}', [(1.55, .1, .1, zc), (1.4, .16, .16, zc), (.9, .15, .15, zc), (.3, .05, .06, zc + .02)],
                 'alu', n=18, sub=1)
            for o in [bpy.data.objects[f'nacelle{s}{yy}']]:
                o.location.y = y
            cyl(f'cowl ring{s}{yy}', (1.45, y, zc), .165, .06, 'black', ROTY)
            ellip(f'spinner{s}{yy}', (1.6, y, zc), (.08, .06, .06), 'alu')
            for b in range(4):
                a = math.pi / 4 + b * math.pi / 2
                box(f'blade{s}{yy}{b}', (1.63, y + .22 * math.cos(a), zc + .22 * math.sin(a)), (.02, .06, .44), 'black',
                    (a - math.pi / 2, 0, 0), bev=.005)
    wing('stab', -2.45, Z + .08, .8, .35, 1.25, .3, 'alu', .1)
    wing('fin', -1.9, Z + .25, 1.35, .55, 1.3, .8, 'alu', .1, vertical=True)
    for s in (-1, 1):
        cyl(f'star{s}', (-1.3, s * .331, Z + .02), .13, .01, 'blue', (math.pi / 2, 0, 0))
        box(f'star bar{s}', (-1.3, s * .336, Z + .02), (.4, .006, .07), 'white', bev=0)
    box('tail band', (-2.2, 0, Z + .9), (.5, .03, .14), 'black', bev=0)

def helicopter():
    Z = .55
    loft('cabin', [(1.25, 0, 0, Z + .05), (1.2, .2, .22, Z + .05), (1.0, .38, .4, Z + .08), (.5, .44, .48, Z + .12),
                   (-.3, .43, .46, Z + .14), (-.75, .28, .32, Z + .2), (-.95, .12, .14, Z + .3)], 'olive', n=28, sq=2.6)
    loft('tailboom', [(-.8, .14, .16, Z + .3), (-2.6, .06, .07, Z + .4), (-2.75, .05, .06, Z + .42)], 'olive', n=16)
    ellip('windscreen', (.92, 0, Z + .22), (.3, .36, .26), 'glass')
    for s in (-1, 1):
        box(f'door window{s}', (.25, s * .445, Z + .26), (.4, .02, .22), 'glass', bev=.01)
        tube(f'skid{s}', (1.0, s * .5, .05), (-.9, s * .5, .05), .035, 'black')
        tube(f'skid tip{s}', (1.0, s * .5, .05), (1.15, s * .5, .16), .035, 'black')
        for x in (.55, -.45):
            tube(f'strut{s}{x}', (x, s * .5, .05), (x, s * .3, Z - .2), .028, 'black')
    loft('engine', [(.2, .2, .14, Z + .55), (-.75, .18, .12, Z + .52)], 'olive', n=16, sq=3)
    cyl('mast', (0, 0, Z + .75), .05, .35, 'black')
    cyl('hub', (0, 0, Z + .92), .11, .07, 'black')
    for a in (.9, .9 + math.pi):
        box(f'rotor{a}', (1.2 * math.cos(a), 1.2 * math.sin(a), Z + .93), (2.4, .09, .02), 'black', (0, 0, a), bev=.004)
    wing('vfin', -2.45, Z + .38, .45, .3, .55, .3, 'olive', .1, vertical=True)
    wing('hstab', -1.9, Z + .38, .3, .2, .3, .05, 'olive', .1)
    cyl('trotor hub', (-2.6, .09, Z + .78), .05, .04, 'black', (math.pi / 2, 0, 0))
    for a in (0, math.pi / 2):
        box(f'trotor{a}', (-2.6, .1, Z + .78), (.5 * abs(math.cos(a)) + .04, .015, .5 * abs(math.sin(a)) + .04), 'black', bev=.003)
    box('star', (-.2, 0, Z + .62), (.25, .9, .01), 'olive', bev=0)
    bpy.data.objects.remove(bpy.data.objects['star'])

def ballistic_missile():
    loft('body', [(.32, .21, .21, 0), (2.4, .21, .21, 0), (2.9, .17, .17, 0), (3.3, .08, .08, 0), (3.55, 0, 0, 0)],
         'olive', n=32, axis='z', sub=1)
    loft('warhead', [(2.9, .172, .172, 0), (3.3, .082, .082, 0), (3.56, 0, 0, 0)], 'white', n=32, axis='z', sub=1)
    for z, m in [(1.25, 'black'), (2.35, 'black')]:
        cyl(f'band{z}', (0, 0, z), .215, .14, m)
    cyl('engine skirt', (0, 0, .3), .24, .2, 'grey')
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        o = wing(f'fin{k}', .0, .38, .6, .3, .38, .3, 'black', .08, vertical=True)
        o.rotation_euler = (0, 0, a)
        o.location = (0, 0, 0)
        bpy.context.view_layer.update()
        for v in o.data.vertices:
            v.co.x += .2
        o.data.update()
    cyl('pad', (0, 0, .07), .7, .14, 'grey', v=32)
    for k in range(4):
        a = k * math.pi / 2
        tube(f'clamp{k}', (.55 * math.cos(a), .55 * math.sin(a), .14), (.24 * math.cos(a), .24 * math.sin(a), .55), .03, 'steel')

def cruise_missile():
    Z = .35
    loft('body', [(1.75, 0, 0, Z), (1.6, .08, .08, Z), (1.3, .14, .14, Z), (-1.3, .14, .14, Z), (-1.5, .1, .1, Z), (-1.6, .06, .06, Z)],
         'white', n=28, sub=1)
    box('nose band', (1.25, 0, Z), (.06, .29, .29), 'black', bev=0)
    box('mid band', (-.2, 0, Z), (.05, .285, .285), 'orange', bev=0)
    wing('wing', .2, Z + .1, .36, .2, .95, .15, 'grey', .1)
    loft('intake', [(-.6, .06, .05, Z - .15), (-1.1, .07, .06, Z - .14)], 'grey', n=12, sq=3)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        o = wing(f'tail{k}', -1.15, 0, .32, .18, .3, .12, 'grey', .1, vertical=True)
        o.rotation_euler = (a, 0, 0); o.location = (0, 0, Z)
        for v in o.data.vertices: v.co.z += .12
        o.data.update()
    cyl('nozzle', (-1.62, 0, Z), .05, .06, 'black', ROTY)

def rocket():
    loft('core', [(.45, .3, .3, 0), (3.2, .3, .3, 0), (3.3, .26, .26, 0), (3.9, .26, .26, 0),
                  (4.3, .18, .18, 0), (4.6, .07, .07, 0), (4.72, 0, 0, 0)], 'white', n=36, axis='z', sub=1)
    for z in (1.2, 2.25, 3.25):
        cyl(f'band{z}', (0, 0, z), .305, .12, 'black')
    for k in range(4):
        a = k * math.pi / 2
        box(f'roll{k}', (.25 * math.cos(a + .4), .25 * math.sin(a + .4), .75), (.12, .12, .55), 'black', (0, 0, a), bev=.01)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        o = wing(f'fin{k}', 0, .45, .7, .35, .42, .35, 'black', .08, vertical=True)
        o.rotation_euler = (0, 0, a)
        for v in o.data.vertices: v.co.x += .25
        o.data.update()
    for k in range(5):
        x, y = (0, 0) if k == 4 else (.15 * math.cos(k * math.pi / 2 + .78), .15 * math.sin(k * math.pi / 2 + .78))
        loft(f'bell{k}', [(.45, .05, .05, x, y), (.22, .11, .11, x, y)], 'steel', n=16, axis='z', sub=0)
    cyl('pad', (0, 0, .06), .85, .12, 'grey', v=32)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        bx, by = .46 * math.cos(a), .46 * math.sin(a)
        loft(f'booster{k}', [(.3, .15, .15, bx, by), (2.0, .15, .15, bx, by), (2.35, .1, .1, bx, by),
                             (2.55, 0, 0, bx, by)], 'white', n=24, axis='z', sub=1)
        cyl(f'booster band{k}', (bx, by, 1.5), .155, .08, 'black')
        loft(f'booster bell{k}', [(.3, .07, .07, bx, by), (.14, .11, .11, bx, by)], 'steel', n=16, axis='z', sub=0)

builders = dict(fighter_jet=fighter_jet, airliner=airliner, bomber_b29=bomber_b29, helicopter=helicopter,
                ballistic_missile=ballistic_missile, cruise_missile=cruise_missile, rocket=rocket)
for name, fn in builders.items():
    if ONLY and name not in ONLY:
        continue
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    fn()
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + '.glb'), export_format='GLB',
                              use_selection=True, export_apply=True)
print('DONE', OUT)
