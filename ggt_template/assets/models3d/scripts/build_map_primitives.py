"""Original CC0 GlobeFlip miniatures. Run in Blender; exports temporary GLBs.
No imported geometry. Materials, bevels and primitive meshes are reproducible.
Use bake_pbr.py to render them with the same rig as the curated CC0 models.
"""
import bpy, math, sys, os
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else '/tmp/mapprops'
os.makedirs(OUT, exist_ok=True)
M={}
def mat(name,col,metal=0,rough=.5):
 m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*col,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough;M[name]=m
for name,col,met in [('navy',(.025,.045,.065),.35),('red',(.55,.055,.035),.2),('white',(.82,.85,.82),.2),('grey',(.21,.28,.30),.45),('deck',(.28,.32,.29),.25),('blue',(.025,.23,.43),.3),('green',(.07,.28,.12),.2),('yellow',(.85,.55,.045),.3),('black',(.012,.018,.02),.05),('glass',(.035,.16,.22),.6),('sand',(.48,.42,.29),.1),('steel',(.37,.43,.44),.65),('money',(.15,.40,.22),0),('cream',(.81,.78,.63),0)]:mat(name,col,met)
def use(ob,m):ob.data.materials.append(M[m]);return ob
def cube(n,p,s,m='grey',bev=.04):
 bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.name=n;o.dimensions=s;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);use(o,m)
 if bev:
  b=o.modifiers.new('Edge highlights','BEVEL');b.width=bev;b.segments=3;o.modifiers.new('Normals','WEIGHTED_NORMAL')
 return o
def cyl(n,p,r,d,m='grey',axis=None,verts=24):
 bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=d,location=p);o=bpy.context.object;o.name=n;use(o,m)
 if axis:o.rotation_euler=axis
 b=o.modifiers.new('Bevel','BEVEL');b.width=min(r*.13,.025);b.segments=2;o.modifiers.new('Normals','WEIGHTED_NORMAL');return o
def beam(n,a,b,r,m='steel'):
 a,b=Vector(a),Vector(b);d=b-a;o=cyl(n,(a+b)/2,r,d.length,m);o.rotation_euler=d.to_track_quat('Z','Y').to_euler();return o
def sphere(n,p,s,m):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=p);o=bpy.context.object;o.name=n;o.scale=s;use(o,m)
 for f in o.data.polygons:f.use_smooth=True
 return o
def hull(n,L=6,W=1.45,H=.65,m='navy'):
 # closed, faceted ship hull with a tapered bow and a rounded/tapered stern
 pts=[(-L*.5,-W*.30),(-L*.43,-W*.49),(L*.29,-W*.50),(L*.43,-W*.33),(L*.50,0),(L*.43,W*.33),(L*.29,W*.50),(-L*.43,W*.49),(-L*.50,W*.30)]
 vs=[(x*.92,y*.68,.03) for x,y in pts]+[(x,y,H) for x,y in pts];N=len(pts)
 fs=[tuple(range(N-1,-1,-1)),tuple(range(N,N*2))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.materials.append(M[m]);o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o)
 b=o.modifiers.new('Hull bevel','BEVEL');b.width=.055;b.segments=3;o.modifiers.new('Normals','WEIGHTED_NORMAL');return o
def windows(x,z,w=.95):
 for y in [-1,1]:
  for xx in [x-.23,x,x+.23]:cube('bridge window',(xx,y*w*.505,z),(.17,.02,.12),'glass',.008)
def superstructure(x,z=1.1):
 cube('accommodation',(x,0,z),(.8,1.05,.9),'white');cube('bridge',(x+.08,0,z+.55),(1,1.23,.26),'white');windows(x+.08,z+.55,1.23)
 cyl('funnel',(x-.15,0,z+.87),.16,.45,'red');cyl('funnel cap',(x-.15,0,z+1.12),.17,.08,'black');beam('mast',(x+.2,0,z+.7),(x+.2,0,z+1.45),.024,'steel')
def shiprails(L=6,W=1.45,z=.72):
 for y in [-W*.45,W*.45]:
  beam('railing',(-L*.39,y,z+.14),(L*.3,y,z+.14),.012,'white')
  for i in range(14):beam('stanchion',(-L*.39+i*L*.69/13,y,z),(-L*.39+i*L*.69/13,y,z+.14),.009,'white')
def tanker():
 hull('tanker',m='red');cube('deck',(0,0,.66),(5.25,1.25,.10),'deck');superstructure(-2,1.16);shiprails()
 for x in [-1.2,-.5,.2,.9,1.6]:
  cyl('cargo hatch',(x,0,.77),.14,.13,'white')
 for y in [-.32,.32]:beam('deck pipeline',(-1.55,y,.80),(2.15,y,.80),.045,'yellow')
 for x in [-1,.25,1.4]:
  beam('cross pipe',(x,-.45,.83),(x,.45,.83),.038,'red')
  for y in [-.32,.32]:cyl('valve wheel',(x,y,.96),.1,.025,'red')
def container_ship():
 hull('cargo hull',m='navy');cube('deck',(0,0,.67),(5.2,1.25,.10),'deck');superstructure(-2.1,1.17);shiprails()
 cols=['red','blue','yellow','green']
 for ix,x in enumerate([-1.25,-.25,.75,1.75]):
  for iy,y in enumerate([-.36,.36]):
   for iz in range(2):
    co=cols[(ix+iy+iz)%4];z=.95+iz*.42;cube('container',(x,y,z),(.89,.64,.4),co,.025)
    for k in range(6):cube('corrugation',(x-.36+k*.145,y-.327,z),(.025,.012,.33),'steel',.002)
def warship():
 hull('warship',W=1.25,H=.5,m='grey');cube('deck',(0,0,.52),(5.1,1.05,.08),'deck');cube('bridge',(-.2,0,.93),(1, .75,.8),'grey');windows(-.2,1.1,.75)
 cyl('smokestack',(-1.1,0,1),.22,.75,'grey');cyl('stack cap',(-1.1,0,1.4),.23,.06,'black')
 for x in [1.3,-2.1]:
  cube('gun turret',(x,0,.85),(.6,.6,.38),'grey');beam('gun barrel',(x,0,.91),(x+(.9 if x>0 else -.9),0,.99),.048,'black')
 beam('mast',(.2,0,1.3),(.2,0,2.25),.035,'steel');beam('radar',(.2,-.4,2.12),(.2,.4,2.12),.035,'steel');shiprails(6,1.25,.58)
def carrier():
 hull('carrier hull',L=6.4,W=1.65,H=.6,m='grey');cube('flight deck',(0,0,.72),(6.45,1.85,.18),'deck',.10)
 for x in [-2.5,-1.5,-.5,.5,1.5,2.5]:cube('runway dash',(x,-.2,.822),(.65,.025,.005),'white',0)
 cube('island',(-.7,.69,1.1),(1.25,.4,.65),'grey');windows(-.7,1.2,.4)
 beam('mast',(-.7,.69,1.4),(-.7,.69,2.1),.03,'steel')
 for x in [-1.9,-.7,.6,1.9]:
  sphere('plane fuselage',(x,.15,.93),(.28,.045,.045),'navy');cube('plane wings',(x,.15,.94),(.13,.52,.035),'navy',.015);cube('plane tail',(x-.23,.15,.98),(.06,.22,.03),'navy',.01)
def landing_craft():
 hull('flat landing hull',L=3.5,W=1.5,H=.5,m='grey');cube('well floor',(0,0,.48),(2.7,1.15,.08),'deck')
 for y in [-.65,.65]:cube('side wall',(0,y,.77),(3.1,.14,.6),'grey')
 cube('bow ramp',(1.6,0,.65),(.12,1.3,.75),'grey');cube('rear bridge',(-1.2,0,.92),(.55,1,.9),'grey');windows(-1.2,1.12,1)
 mat('olive',(.10,.13,.05),.1)
 for x in [-.55,-.05,.45,.95]:
  for y in [-.3,.3]:sphere('troop helmet',(x,y,.66),(.17,.17,.11),'olive')
def submarine():
 sphere('pressure hull',(0,0,.45),(3,.48,.48),'navy');cube('sail',(-.2,0,1.06),(.8,.3,.7),'navy',.10)
 beam('periscope',(-.1,0,1.37),(-.1,0,1.92),.025,'steel');beam('scope head',(-.1,0,1.92),(.04,0,1.92),.025,'steel')
 cube('stern fins',(-2.5,0,.47),(.48,1.3,.06),'navy');cube('vertical tail',(-2.6,0,.65),(.42,.05,.8),'navy')
def oil_rig():
 for x in [-.8,.8]:
  for y in [-.65,.65]:
   cyl('pylon',(x,y,.7),.13,1.4,'yellow');beam('brace',(x,y,.1),(-x,y,1.35),.045,'red')
 cube('platform',(0,0,1.45),(2.4,2.1,.22),'grey');cube('quarters',(-.6,-.1,1.8),(.75,1,.6),'white')
 # tapered derrick tower
 for x in [-1,1]:
  for y in [-1,1]:beam('derrick',(.5+x*.42,.2+y*.42,1.55),(.5+x*.08,.2+y*.08,3.8),.045,'yellow')
 for z,w in [(1.8,.38),(2.4,.28),(3,.18),(3.6,.1)]:
  for y in [-1,1]:beam('derrick brace',(.5-w,.2+y*w,z),(.5+w,.2+y*w,z),.025,'yellow')
 cube('helipad',(-1.15,.35,1.6),(1.0,1.1,.08),'green');cube('H',(-1.15,.35,1.65),(.5,.08,.01),'white',0)
def refinery():
 cube('base',(0,0,.06),(3.1,2.2,.12),'grey')
 for x,y,r,h in [(-1,-.5,.38,1.1),(-.1,-.5,.38,1.1),(.9,.4,.16,2.5),(.3,.5,.22,1.9),(-.5,.5,.18,1.6)]:
  cyl('column',(x,y,h/2+.12),r,h,'steel');sphere('dome',(x,y,h+.12),(r,r,r*.5),'steel')
  for z in [.4,.8,1.2,1.6,2]:
   if z<h:cyl('column ring',(x,y,z),r*1.06,.04,'yellow')
 for x in [-1,-.3,.4,1.1]:beam('pipe',(x,-.85,.3),(x,.75,.3),.045,'red')
def pipeline():
 for i,x in enumerate([-1.8,-.6,.6,1.8]):
  cyl('pipe',(x,0,.45),.22,1.22,'steel',axis=(0,math.pi/2,0));cyl('flange',(x+.59,0,.45),.27,.06,'grey',axis=(0,math.pi/2,0));cube('support',(x,0,.15),(.14,.65,.3),'grey')
 beam('valve stem',(.2,0,.6),(.2,0,1.0),.05,'red');cyl('valve wheel',(.2,0,1.03),.25,.06,'red')
def cash_stack():
 for z in range(3):
  for x in [-.65,.65]:
   zz=.12+z*.24;cube('banknotes',(x,z*.06,zz),(1.2,.63,.22),'cream',.018)
   cube('green bill',(x,z*.06,zz+.117),(1.16,.60,.018),'money',.01);cube('band',(x,z*.06,zz+.13),(.2,.63,.025),'white',.002)
   # printed portrait oval
   sphere('print',(x-.29,z*.06,zz+.13),(.12,.17,.004),'green')
def road():
 cube('road',(0,0,.1),(4.5,1.2,.18),'black')
 for x in [-1.7,-.85,0,.85,1.7]:cube('lane stripe',(x,0,.2),(.5,.035,.008),'yellow',0)
 for y in [-.5,.5]:cube('road edge',(0,y,.2),(4.4,.025,.008),'white',0)
def rail():
 for x in [-1.8,-1.4,-1,-.6,-.2,.2,.6,1,1.4,1.8]:cube('sleeper',(x,0,.05),(.16,1.1,.1),'sand')
 for y in [-.34,.34]:cube('rail',(0,y,.16),(4,.08,.2),'steel',.01)
def cable():
 for y in [-.2,0,.2]:cyl('cable',(0,y,.25),.07,3.6,'black',axis=(0,math.pi/2,0))
 for x in [-1.3,1.3]:cube('clamp',(x,0,.25),(.15,.7,.2),'yellow')
def tide_gauge():
 cube('gauge',(0,0,1.3),(.3,.14,2.6),'white');cube('base',(0,0,.06),(.9,.9,.12),'grey')
 for i in range(12):cube('tick',(.04,-.075,.2+i*.19),(.18 if i%3==0 else .11,.015,.025),'red' if i%3==0 else 'black',0)
 cube('water',(0,0,.55),(1.4,1.1,.06),'blue');cube('float',(.5,0,.66),(.28,.28,.2),'yellow')
def crane():
 for x in [-.8,.8]:
  for y in [-.7,.7]:
   cube('leg',(x,y,1),(.14,.14,2),'yellow');cube('foot',(x,y,.1),(.5,.35,.2),'grey')
 cube('crossbeam',(0,0,2),(1.9,1.6,.25),'yellow');beam('boom',(-.8,0,2.4),(2.6,0,2.4),.10,'yellow')
 for x in [-.7,-.1,.5,1.1,1.7,2.3]:beam('boom brace',(x,0,2.35),(x+.3,0,2.65),.025,'yellow')
 beam('boom top',(-.8,0,2.65),(2.6,0,2.65),.05,'yellow');beam('cable',(2.3,0,2.4),(2.3,0,.6),.018,'black');cube('spreader',(2.3,0,.6),(1,.5,.1),'yellow')
def airplane():
 sphere('fuselage',(0,0,.6),(1.7,.16,.19),'grey');sphere('cockpit',(.7,0,.76),(.42,.14,.12),'glass')
 for y in [-1,1]:
  o=cube('swept wing',(-.2,y*.7,.57),(.8,1.4,.065),'grey');o.rotation_euler[2]=y*-.45
  o=cube('tailplane',(-1.25,y*.3,.67),(.4,.7,.05),'grey');o.rotation_euler[2]=y*-.4
 cube('tailfin',(-1.25,0,.9),(.5,.05,.65),'grey')
 cyl('exhaust',(-1.5,0,.6),.15,.16,'black',axis=(0,math.pi/2,0))
builders={'tanker':tanker,'container_ship':container_ship,'warship':warship,'carrier':carrier,'landing_craft':landing_craft,'submarine':submarine,'oil_rig':oil_rig,'refinery':refinery,'pipeline':pipeline,'cash_stack':cash_stack,'road':road,'rail':rail,'cable':cable,'tide_gauge':tide_gauge,'port_crane':crane,'fighter_jet':airplane}
for name,fn in builders.items():
 for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
 fn();bpy.ops.object.select_all(action='SELECT');bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,name+'.glb'),export_format='GLB',use_selection=True,export_apply=True)
print('DONE',len(builders))
