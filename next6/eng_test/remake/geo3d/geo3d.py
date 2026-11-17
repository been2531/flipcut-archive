"""geo3d: headless 3D terrain + structure renderer (moderngl / EGL llvmpipe).
Local ENU metres around (lon0,lat0): x east, y north, z up. Mercator mosaics map linearly onto x,y.
Terrain = DEM (Terrain Tiles terrarium) heights, textured with satellite/aerial mosaics. Meshes = boxes, cylinders, custom.
Features: sun shadows (PCF), aerial-perspective haze, sky, cutaway box (terrain discard + soil section walls), transparent water
with animated normals, additive glow points (particles), screen projection for labels."""
import math, json, numpy as np, moderngl
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
RE=6378137.0
M3="/workspace/next6/eng_test/maps3"
def mercy(lat): return np.log(np.tan(np.pi/4+np.radians(lat)/2))
class Frame:
    """local frame helper"""
    def __init__(s,lon0,lat0): s.lon0,s.lat0=lon0,lat0; s.k=RE*math.cos(math.radians(lat0)); s.my0=float(mercy(lat0))
    def xy(s,lon,lat): return (np.radians(np.asarray(lon,float)-s.lon0))*s.k, (mercy(np.asarray(lat,float))-s.my0)*s.k
    def mx(s,x): return math.radians(s.lon0)+np.asarray(x)/s.k          # local x -> merc x (rad)
    def my(s,y): return s.my0+np.asarray(y)/s.k
    def ll(s,x,y): return s.lon0+np.degrees(np.asarray(x)/s.k), np.degrees(2*np.arctan(np.exp(s.my0+np.asarray(y)/s.k))-np.pi/2)
def perspective(fovy,aspect,n,f):
    t=1/math.tan(math.radians(fovy)/2); M=np.zeros((4,4),np.float32)
    M[0,0]=t/aspect; M[1,1]=t; M[2,2]=(f+n)/(n-f); M[2,3]=2*f*n/(n-f); M[3,2]=-1; return M
def ortho(l,r,b,t,n,f):
    M=np.eye(4,dtype=np.float32); M[0,0]=2/(r-l); M[1,1]=2/(t-b); M[2,2]=-2/(f-n); M[0,3]=-(r+l)/(r-l); M[1,3]=-(t+b)/(t-b); M[2,3]=-(f+n)/(f-n); return M
def look_at(eye,tgt,up=(0,0,1)):
    eye=np.asarray(eye,float); tgt=np.asarray(tgt,float); f=tgt-eye; f/=np.linalg.norm(f)
    u=np.asarray(up,float)
    if abs(np.dot(f,u/np.linalg.norm(u)))>0.999: u=np.array([0,1.0,0])
    s_=np.cross(f,u); s_/=np.linalg.norm(s_); u=np.cross(s_,f)
    M=np.eye(4,dtype=np.float32); M[0,:3]=s_; M[1,:3]=u; M[2,:3]=-f; M[0,3]=-s_@eye; M[1,3]=-u@eye; M[2,3]=f@eye; return M
def T(x=0,y=0,z=0): M=np.eye(4,dtype=np.float32); M[:3,3]=(x,y,z); return M
def S(sx,sy=None,sz=None): sy=sx if sy is None else sy; sz=sx if sz is None else sz; return np.diag([sx,sy,sz,1]).astype(np.float32)
def Rz(a):
    c,s_=math.cos(a),math.sin(a); M=np.eye(4,dtype=np.float32); M[0,0]=c; M[0,1]=-s_; M[1,0]=s_; M[1,1]=c; return M
def Rx(a):
    c,s_=math.cos(a),math.sin(a); M=np.eye(4,dtype=np.float32); M[1,1]=c; M[1,2]=-s_; M[2,1]=s_; M[2,2]=c; return M
# ---------------------------------------------------------------- geometry builders (pos, nrm) float32 arrays [N,3]
def box(x0,y0,z0,x1,y1,z1,faces="xXyYzZ"):
    P=[];N=[]
    def quad(a,b,c,d,n): P.extend([a,b,c,a,c,d]); N.extend([n]*6)
    if "x" in faces: quad((x0,y0,z0),(x0,y0,z1),(x0,y1,z1),(x0,y1,z0),(-1,0,0))
    if "X" in faces: quad((x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1),(1,0,0))
    if "y" in faces: quad((x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1),(0,-1,0))
    if "Y" in faces: quad((x0,y1,z0),(x0,y1,z1),(x1,y1,z1),(x1,y1,z0),(0,1,0))
    if "z" in faces: quad((x0,y0,z0),(x0,y1,z0),(x1,y1,z0),(x1,y0,z0),(0,0,-1))
    if "Z" in faces: quad((x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1),(0,0,1))
    return np.array(P,np.float32),np.array(N,np.float32)
def cyl(cx,cy,z0,z1,r,n=32,caps=True,inside=False,axis="z",length=None):
    P=[];N=[]
    for i in range(n):
        a0,a1=2*math.pi*i/n,2*math.pi*(i+1)/n
        p=[(math.cos(a0),math.sin(a0)),(math.cos(a1),math.sin(a1))]
        A=(cx+r*p[0][0],cy+r*p[0][1]); B=(cx+r*p[1][0],cy+r*p[1][1])
        sg=-1 if inside else 1
        n0=(sg*p[0][0],sg*p[0][1],0); n1=(sg*p[1][0],sg*p[1][1],0)
        tri=[(A[0],A[1],z0),(B[0],B[1],z0),(B[0],B[1],z1),(A[0],A[1],z0),(B[0],B[1],z1),(A[0],A[1],z1)]
        nn=[n0,n1,n1,n0,n1,n0]
        if inside: tri=[tri[0],tri[2],tri[1],tri[3],tri[5],tri[4]]; nn=[nn[0],nn[2],nn[1],nn[3],nn[5],nn[4]]
        P+=tri; N+=nn
        if caps:
            P+=[(cx,cy,z1),(A[0],A[1],z1),(B[0],B[1],z1)]; N+=[(0,0,1)]*3
            P+=[(cx,cy,z0),(B[0],B[1],z0),(A[0],A[1],z0)]; N+=[(0,0,-1)]*3
    P=np.array(P,np.float32); N=np.array(N,np.float32)
    if axis=="x":   # rotate z-axis cylinder to lie along x (centre stays cx,cy as y,z)
        P=P[:,[2,0,1]]; N=N[:,[2,0,1]]
    elif axis=="y":
        P=P[:,[0,2,1]]; N=N[:,[0,2,1]]
    return P,N
def sphere(cx,cy,cz,r,n=24):
    P=[];N=[]
    for i in range(n):
        t0,t1=math.pi*i/n,math.pi*(i+1)/n
        for j in range(2*n):
            p0,p1=2*math.pi*j/(2*n),2*math.pi*(j+1)/(2*n)
            v=lambda t,p:(math.sin(t)*math.cos(p),math.sin(t)*math.sin(p),math.cos(t))
            a,b,c,d=v(t0,p0),v(t1,p0),v(t1,p1),v(t0,p1)
            for q in (a,b,c,a,c,d): P.append((cx+r*q[0],cy+r*q[1],cz+r*q[2])); N.append(q)
    return np.array(P,np.float32),np.array(N,np.float32)
def prism(poly,z0,z1):
    """extrude convex/simple polygon (list of xy, CCW) — side walls + fan caps"""
    P=[];N=[]; poly=list(poly); n=len(poly)
    for i in range(n):
        a=poly[i]; b=poly[(i+1)%n]; dx,dy=b[0]-a[0],b[1]-a[1]; L=math.hypot(dx,dy) or 1; nn=(dy/L,-dx/L,0)
        P+=[(a[0],a[1],z0),(b[0],b[1],z0),(b[0],b[1],z1),(a[0],a[1],z0),(b[0],b[1],z1),(a[0],a[1],z1)]; N+=[nn]*6
    for i in range(1,n-1):
        P+=[(poly[0][0],poly[0][1],z1),(poly[i][0],poly[i][1],z1),(poly[i+1][0],poly[i+1][1],z1)]; N+=[(0,0,1)]*3
        P+=[(poly[0][0],poly[0][1],z0),(poly[i+1][0],poly[i+1][1],z0),(poly[i][0],poly[i][1],z0)]; N+=[(0,0,-1)]*3
    return np.array(P,np.float32),np.array(N,np.float32)
def merge(*parts):
    return np.concatenate([p[0] for p in parts]),np.concatenate([p[1] for p in parts])
def tube(path,r,n=16):
    """swept circle along polyline path (Nx3)"""
    path=np.asarray(path,float); P=[];N=[]
    for k in range(len(path)-1):
        a,b=path[k],path[k+1]; d=b-a; d/=np.linalg.norm(d)
        u=np.cross(d,[0,0,1.0]); 
        if np.linalg.norm(u)<1e-6: u=np.cross(d,[0,1.0,0])
        u/=np.linalg.norm(u); v=np.cross(d,u)
        for i in range(n):
            t0,t1=2*math.pi*i/n,2*math.pi*(i+1)/n
            n0=u*math.cos(t0)+v*math.sin(t0); n1=u*math.cos(t1)+v*math.sin(t1)
            q=[a+r*n0,a+r*n1,b+r*n1,a+r*n0,b+r*n1,b+r*n0]; nn=[n0,n1,n1,n0,n1,n0]
            P+=q; N+=nn
    return np.array(P,np.float32),np.array(N,np.float32)
# ---------------------------------------------------------------- shaders
TER_VS="""#version 330
uniform mat4 mvp; uniform mat4 lmvp; uniform float tz; in vec3 in_pos; in vec3 in_nrm; in vec2 in_uv;
out vec3 v_pos; out vec3 v_nrm; out vec2 v_uv; out vec4 v_ls;
void main(){ vec3 p=in_pos+vec3(0.0,0.0,tz); v_pos=p; v_nrm=in_nrm; v_uv=in_uv; v_ls=lmvp*vec4(p,1.0); gl_Position=mvp*vec4(p,1.0);}"""
COMMON_FS="""
uniform sampler2D shadow; uniform vec3 sun; uniform vec3 eye; uniform vec3 fogc; uniform float fogd; uniform float shadow_on;
float shadowf(vec4 ls){ if(shadow_on<0.5) return 1.0; vec3 p=ls.xyz/ls.w*0.5+0.5; if(p.x<0.0||p.x>1.0||p.y<0.0||p.y>1.0||p.z>1.0) return 1.0;
  float s=0.0; vec2 ts=1.0/vec2(textureSize(shadow,0)); for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++){ float d=texture(shadow,p.xy+vec2(i,j)*ts*1.5).r; s+= (p.z-0.0015>d)?0.0:1.0;} return s/9.0;}
vec3 haze(vec3 col,vec3 pos){ float dist=length(pos-eye); float f=1.0-exp(-dist/fogd); return mix(col,fogc,clamp(f,0.0,0.92)); }
"""
TER_FS="""#version 330
uniform sampler2D tex; uniform vec4 hole; uniform float hole_on; uniform vec4 cut2a; uniform vec2 cut2b; uniform float cut2_on; uniform float talpha; uniform float twave; uniform float ttime; uniform vec3 ttint; uniform vec4 cut; uniform float cut_on; uniform float bright; uniform vec3 grade; uniform float relief; uniform float night;
in vec3 v_pos; in vec3 v_nrm; in vec2 v_uv; in vec4 v_ls; out vec4 f_col;"""+COMMON_FS+"""
void main(){
 if(cut_on>0.5 && v_pos.x>cut.x && v_pos.x<cut.z && v_pos.y>cut.y && v_pos.y<cut.w) discard;
 if(hole_on>0.5 && v_pos.x>hole.x && v_pos.x<hole.z && v_pos.y>hole.y && v_pos.y<hole.w) discard;
 if(cut2_on>0.5){ vec2 d=v_pos.xy-cut2a.xy; float u=dot(d,cut2a.zw); float w=dot(d,vec2(-cut2a.w,cut2a.z)); if(abs(u)<cut2b.x && abs(w)<cut2b.y) discard; }
 vec4 tc=texture(tex,v_uv); if(tc.a<0.004) discard; vec3 c=tc.rgb; vec3 n=normalize(v_nrm);
 float d=max(dot(n,sun),0.0); float sh=shadowf(v_ls);
 float lit=mix(1.0,(0.62+0.55*d),relief)*mix(0.72,1.0,sh);
 vec3 col=c*lit*bright*grade*ttint;
 if(twave>0.0){ float w1=sin(v_pos.x*0.11+ttime*2.3+sin(v_pos.y*0.05)*2.0)*sin(v_pos.y*0.09-ttime*1.7); float w2=sin((v_pos.x+v_pos.y)*0.23-ttime*3.1);
   float w=0.6*w1+0.4*w2; col*=1.0+twave*0.22*w; col+=twave*vec3(0.85,0.9,0.95)*pow(max(w,0.0),6.0)*0.35; }
 col=mix(col, col*vec3(0.25,0.32,0.55), night);
 f_col=vec4(haze(col,v_pos),tc.a*talpha);}"""
MESH_VS="""#version 330
uniform mat4 mvp; uniform mat4 model; uniform mat4 lmvp; in vec3 in_pos; in vec3 in_nrm;
out vec3 v_pos; out vec3 v_nrm; out vec4 v_ls;
void main(){ vec4 w=model*vec4(in_pos,1.0); v_pos=w.xyz; v_nrm=mat3(model)*in_nrm; v_ls=lmvp*w; gl_Position=mvp*w;}"""
MESH_FS="""#version 330
uniform vec4 color; uniform vec3 emis; uniform float spec; uniform float soil; uniform float fresnel; uniform float time; uniform float wave; uniform float unlit; uniform float pat; uniform vec3 porg;
in vec3 v_pos; in vec3 v_nrm; in vec4 v_ls; out vec4 f_col;"""+COMMON_FS+"""
float hsh(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
void main(){
 vec3 n=normalize(v_nrm);
 if(wave>0.0){ n=normalize(n+wave*vec3(0.06*sin(v_pos.x*0.08+time*1.7)+0.04*sin(v_pos.y*0.13-time*1.1+v_pos.x*0.03), 0.06*cos(v_pos.y*0.09+time*1.3)+0.04*cos(v_pos.x*0.11+time*2.1),0.0)); }
 if(!gl_FrontFacing) n=-n;
 vec3 base=color.rgb;
 if(soil>0.0){ float z=v_pos.z; float b=0.5+0.5*sin(z*0.9)+0.25*sin(z*2.7+v_pos.x*0.05);
   vec3 s1=vec3(0.42,0.31,0.20), s2=vec3(0.55,0.43,0.29), s3=vec3(0.33,0.25,0.18);
   base=mix(mix(s1,s2,b*0.5), s3, clamp(-z/60.0,0.0,1.0)*0.6); }
 vec3 em2=vec3(0.0);
 if(pat>0.5){ vec3 q3=v_pos-porg; vec3 an=abs(n); float hu= an.x>an.y ? q3.y : q3.x;
   if(pat<1.5){ vec2 q= an.z>0.5 ? q3.xy/3.0 : vec2(hu/4.0,q3.z/3.0); vec2 f=fract(q); float seam=min(step(f.x,0.03)+step(f.y,0.04),1.0);
     base*=(0.90+0.10*hsh(floor(q)))*(1.0-0.22*seam); }
   else if(pat<2.5){ if(an.z<0.5){ vec2 q=vec2(hu/3.3,q3.z/3.0); vec2 f=fract(q); vec2 id=floor(q);
       float w=step(0.16,f.x)*step(f.x,0.84)*step(0.28,f.y)*step(f.y,0.86); float lit=step(0.42,hsh(id+floor(porg.xy*0.01)));
       base=mix(base,vec3(0.14,0.18,0.26),w); em2=w*lit*vec3(1.0,0.80,0.50)*(0.45+0.45*hsh(id+7.0)); base*=1.0-0.28*step(f.y,0.08); } }
   else if(pat<3.5){ if(an.z>0.5){ vec2 q=q3.xy/1.6; vec2 f=fract(q); float seam=min(step(f.x,0.05)+step(f.y,0.05),1.0);
       base*=(0.88+0.12*hsh(floor(q)))*(1.0-0.25*seam); }
     else { vec2 q=vec2(hu/1.2,q3.z/0.6); vec2 f=fract(q); float seam=min(step(f.x,0.06)+step(f.y,0.08),1.0); base*=(0.93+0.07*hsh(floor(q)))*(1.0-0.18*seam); } }
   else { if(an.z<0.5){ vec2 q=vec2(hu/1.5,q3.z/3.4); vec2 f=fract(q); float mull=min(step(f.x,0.05)+step(f.y,0.07),1.0);
       base=mix(vec3(0.16,0.22,0.30)*(0.75+0.5*f.y)*(0.85+0.3*hsh(floor(q)+3.0)),vec3(0.75,0.78,0.82),mull); em2=(1.0-mull)*step(0.7,hsh(floor(q)))*vec3(0.9,0.8,0.6)*0.35; } }
 }
 float d=max(dot(n,sun),0.0); float sh=shadowf(v_ls);
 vec3 v=normalize(eye-v_pos); vec3 h=normalize(sun+v); float sp=pow(max(dot(n,h),0.0),48.0)*spec*sh;
 vec3 col= unlit>0.5 ? base : base*(0.38+0.75*d*mix(0.35,1.0,sh)) + sp;
 col+=emis+em2;
 float a=color.a;
 if(fresnel>0.0){ float fr=pow(1.0-max(dot(n,v),0.0),3.0); col=mix(col,fogc*1.05,fr*fresnel); a=mix(a,1.0,fr*fresnel*0.6); }
 f_col=vec4(haze(col,v_pos),a);}"""
SKY_VS="""#version 330
in vec2 in_pos; out vec2 v; void main(){ v=in_pos; gl_Position=vec4(in_pos,0.9999,1.0);}"""
SKY_FS="""#version 330
uniform vec3 cf; uniform vec3 cr; uniform vec3 cu; uniform vec2 tf; uniform vec3 top; uniform vec3 hor; uniform vec3 sun; in vec2 v; out vec4 f_col;
void main(){ vec3 d=normalize(cf+v.x*tf.x*cr+v.y*tf.y*cu); float e=clamp(d.z,0.0,1.0);
 vec3 c=mix(hor,top,pow(e,0.5)); float s=max(dot(d,sun),0.0); c+=vec3(1.0,0.9,0.7)*pow(s,200.0)*0.8+vec3(1.0,0.85,0.6)*pow(s,8.0)*0.12;
 if(d.z<0.0) c=hor; f_col=vec4(c,1.0);}"""
PT_VS="""#version 330
uniform mat4 mvp; uniform float psize; uniform float vh; in vec3 in_pos; in vec4 in_col; out vec4 v_col;
void main(){ vec4 p=mvp*vec4(in_pos,1.0); gl_Position=p; gl_PointSize=clamp(psize*vh/p.w,1.0,64.0); v_col=in_col;}"""
PT_FS="""#version 330
in vec4 v_col; out vec4 f_col; void main(){ vec2 q=gl_PointCoord*2.0-1.0; float r=dot(q,q); if(r>1.0) discard; f_col=vec4(v_col.rgb, v_col.a*(1.0-r)*(1.0-r));}"""
SH_VS="""#version 330
uniform mat4 lmvp; uniform mat4 model; in vec3 in_pos; void main(){ gl_Position=lmvp*model*vec4(in_pos,1.0);}"""
SH_FS="""#version 330
void main(){}"""
class Mesh:
    def __init__(s,eng,P,N,color=(0.8,0.8,0.8,1),emis=(0,0,0),spec=0.2,soil=0.0,fresnel=0.0,wave=0.0,unlit=False,shadow=True,pat=0.0,porg=(0.0,0.0,0.0)):
        s.e=eng; s.pat=pat; s.porg=porg; v=np.hstack([P,N]).astype(np.float32); s.vbo=eng.ctx.buffer(v.tobytes()); s.n=len(P)
        s.vao=eng.ctx.vertex_array(eng.pm,[(s.vbo,"3f 3f","in_pos","in_nrm")])
        s.svao=eng.ctx.vertex_array(eng.psh,[(s.vbo,"3f 12x","in_pos")])
        s.model=np.eye(4,dtype=np.float32); s.color=list(color); s.emis=emis; s.spec=spec; s.soil=soil; s.fresnel=fresnel; s.wave=wave; s.unlit=unlit
        s.visible=True; s.cast=shadow; s.transparent=color[3]<0.999
class Engine:
    def __init__(s,W=1080,H=1920,samples=4,shadow_res=2048):
        s.W,s.H=W,H; s.ctx=moderngl.create_standalone_context(backend="egl"); c=s.ctx
        s.pt=c.program(vertex_shader=TER_VS,fragment_shader=TER_FS); s.pm=c.program(vertex_shader=MESH_VS,fragment_shader=MESH_FS)
        s.psky=c.program(vertex_shader=SKY_VS,fragment_shader=SKY_FS); s.pp=c.program(vertex_shader=PT_VS,fragment_shader=PT_FS)
        s.psh=c.program(vertex_shader=SH_VS,fragment_shader=SH_FS)
        s.msfbo=c.framebuffer(color_attachments=[c.renderbuffer((W,H),4,samples=samples)],depth_attachment=c.depth_renderbuffer((W,H),samples=samples))
        s.rfbo=c.framebuffer(color_attachments=[c.renderbuffer((W,H),4)])
        s.shtex=c.depth_texture((shadow_res,shadow_res)); s.shtex.compare_func=""; s.shtex.repeat_x=False; s.shtex.repeat_y=False
        s.shfbo=c.framebuffer(depth_attachment=s.shtex)
        q=np.array([-1,-1,1,-1,1,1,-1,-1,1,1,-1,1],np.float32); s.skyvao=c.vertex_array(s.psky,[(c.buffer(q.tobytes()),"2f","in_pos")])
        s.terrains=[]; s.meshes=[]; s.points=None
        s.sun=np.array([-0.45,-0.55,0.70]); s.sun/=np.linalg.norm(s.sun)
        s.fogc=(0.72,0.80,0.90); s.fogd=60000.0; s.sky_top=(0.30,0.50,0.85); s.sky_hor=(0.78,0.85,0.93)
        s.cut=None; s.bright=1.0; s.grade=(1,1,1); s.night=0.0; s.time=0.0; s.shadow_box=None
    # ------------------------------------------------------------ terrain
    def add_terrain(s,frame,texname,demname=None,grid=257,bounds=None,zscale=1.0,zoff=0.0,relief=0.6,tex_img=None,priority=0,flat=None,feather=0.0):
        """bounds = local (x0,y0,x1,y1) to mesh (defaults to texture extent)"""
        tj=json.load(open(f"{M3}/{texname}.json"))
        img=tex_img if tex_img is not None else np.asarray(Image.open(f"{M3}/{texname}.jpg").convert("RGB"))
        if feather>0:
            h_,w_=img.shape[:2]; fx=np.clip(np.minimum(np.arange(w_),w_-1-np.arange(w_))/(feather*w_),0,1); fy=np.clip(np.minimum(np.arange(h_),h_-1-np.arange(h_))/(feather*h_),0,1)
            al=(255*np.outer(fy*fy*(3-2*fy),fx*fx*(3-2*fx))).astype(np.uint8); img=np.dstack([img[...,:3],al])
        nc=img.shape[2] if img.ndim==3 else 1
        tex=s.ctx.texture((img.shape[1],img.shape[0]),nc,np.ascontiguousarray(img).tobytes()); tex.build_mipmaps(); tex.filter=(moderngl.LINEAR_MIPMAP_LINEAR,moderngl.LINEAR); tex.anisotropy=8.0
        tex.repeat_x=False; tex.repeat_y=False
        tx0=(tj["x0"]-math.radians(frame.lon0))*frame.k; tx1=(tj["x1"]-math.radians(frame.lon0))*frame.k
        ty0=(tj["ybot"]-frame.my0)*frame.k; ty1=(tj["ytop"]-frame.my0)*frame.k
        x0,y0,x1,y1=bounds or (tx0,ty0,tx1,ty1)
        gx=np.linspace(x0,x1,grid); gy=np.linspace(y0,y1,grid); X,Y=np.meshgrid(gx,gy)
        Z=np.zeros_like(X)
        if demname:
            dj=json.load(open(f"{M3}/{demname}.json")); D=np.load(f"{M3}/{demname}.npy")
            mx=frame.mx(X); my=frame.my(Y)
            u=(mx-dj["x0"])/(dj["x1"]-dj["x0"])*D.shape[1]-0.5; v=(dj["ytop"]-my)/(dj["ytop"]-dj["ybot"])*D.shape[0]-0.5
            u=np.clip(u,0,D.shape[1]-1.001); v=np.clip(v,0,D.shape[0]-1.001); i0=v.astype(int); j0=u.astype(int); fu=u-j0; fv=v-i0
            Z=D[i0,j0]*(1-fu)*(1-fv)+D[i0,j0+1]*fu*(1-fv)+D[i0+1,j0]*(1-fu)*fv+D[i0+1,j0+1]*fu*fv
            Z=np.maximum(Z,0)*zscale
        if flat is not None: Z=Z*0+flat
        Z=Z+zoff
        dzx=np.gradient(Z,gx,axis=1); dzy=np.gradient(Z,gy,axis=0)
        Nn=np.dstack([-dzx,-dzy,np.ones_like(Z)]); Nn/=np.linalg.norm(Nn,axis=2,keepdims=True)
        U=(X-tx0)/(tx1-tx0); V=1-(Y-ty0)/(ty1-ty0)
        V_=np.dstack([X,Y,Z,Nn,U,V]).reshape(-1,8).astype(np.float32)
        idx=[]
        g=grid
        a=np.arange(g*g).reshape(g,g); q0=a[:-1,:-1].ravel(); q1=a[:-1,1:].ravel(); q2=a[1:,1:].ravel(); q3=a[1:,:-1].ravel()
        I=np.stack([q0,q1,q2,q0,q2,q3],1).ravel().astype(np.int32)
        vbo=s.ctx.buffer(V_.tobytes()); ibo=s.ctx.buffer(I.tobytes())
        vao=s.ctx.vertex_array(s.pt,[(vbo,"3f 3f 2f","in_pos","in_nrm","in_uv")],ibo)
        svao=s.ctx.vertex_array(s.psh,[(vbo,"3f 20x","in_pos")],ibo)
        t=dict(vao=vao,svao=svao,tex=tex,relief=relief,visible=True,Z=Z,gx=gx,gy=gy,priority=priority,alpha=1.0,offset=0.0,wave=0.0,tint=(1.0,1.0,1.0),shadow=True,hole=None,extent=(x0,y0,x1,y1))
        s.terrains.append(t); s.terrains.sort(key=lambda q:q["priority"]); return t
    def punch(s,lower,upper,inset=0.08):
        """discard `lower` terrain under the interior of `upper` (avoids z-fighting between patches of different resolution)"""
        x0,y0,x1,y1=upper["extent"]; dx=(x1-x0)*inset; dy=(y1-y0)*inset; lower["hole"]=(x0+dx,y0+dy,x1-dx,y1-dy)
    def height(s,x,y):
        for t in sorted(s.terrains,key=lambda q:-q["priority"]):
            gx,gy,Z=t["gx"],t["gy"],t["Z"]
            if gx[0]<=x<=gx[-1] and gy[0]<=y<=gy[-1]:
                j=np.interp(x,gx,np.arange(len(gx))); i=np.interp(y,gy,np.arange(len(gy))); return float(Z[int(round(i)),int(round(j))])
        return 0.0
    def add(s,P,N,**kw):
        m=Mesh(s,P,N,**kw); s.meshes.append(m); return m
    def set_points(s,pos,col):
        data=np.hstack([pos,col]).astype(np.float32)
        if s.points is None or s.points[2]<len(data):
            vbo=s.ctx.buffer(reserve=max(len(data),1)*28*2); vao=s.ctx.vertex_array(s.pp,[(vbo,"3f 4f","in_pos","in_col")]); s.points=[vbo,vao,max(len(data),1)*2,0]
        s.points[0].write(data.tobytes()); s.points[3]=len(data)
    # ------------------------------------------------------------ render
    def render(s,eye,tgt,fov=45.0,up=(0,0,1),psize=3.0,near=None,far=None):
        c=s.ctx; W,H=s.W,s.H; eye=np.asarray(eye,float); tgt=np.asarray(tgt,float)
        dist=np.linalg.norm(tgt-eye); alt=max(eye[2]-0,1.0)
        n=near or max(0.5,min(dist,alt)*0.01); f=far or max(dist*60,alt*80,5000)
        V=look_at(eye,tgt,up); Pm=perspective(fov,W/H,n,f); MVP=Pm@V
        s.last=(MVP,eye)
        # shadow pass (ortho from sun around target)
        L=s.shadow_box or max(400.0,dist*1.4); sc=tgt.copy(); lv=look_at(sc+s.sun*L*3,sc,(0,0,1) if abs(s.sun[2])<0.99 else (0,1,0))
        LP=ortho(-L,L,-L,L,0.1,L*8)@lv
        s.shfbo.use(); c.viewport=(0,0)+s.shtex.size; s.shfbo.clear(depth=1.0); c.enable(moderngl.DEPTH_TEST); c.disable(moderngl.BLEND)
        s.psh["lmvp"].write(LP.T.tobytes())
        s.psh["model"].write(np.eye(4,dtype=np.float32).T.tobytes())
        for t in s.terrains:
            if t["visible"] and t["shadow"]: t["svao"].render()
        for m in s.meshes:
            if m.visible and m.cast and not m.transparent: s.psh["model"].write(m.model.T.tobytes()); m.svao.render()
        # main
        s.msfbo.use(); c.viewport=(0,0,W,H); s.msfbo.clear(0,0,0,1,depth=1.0)
        c.disable(moderngl.DEPTH_TEST)
        th=math.tan(math.radians(fov)/2); s.psky["cf"].value=tuple(map(float,-V[2,:3])); s.psky["cr"].value=tuple(map(float,V[0,:3])); s.psky["cu"].value=tuple(map(float,V[1,:3])); s.psky["tf"].value=(th*W/H,th)
        s.psky["top"].value=tuple(s.sky_top); s.psky["hor"].value=tuple(s.sky_hor); s.psky["sun"].value=tuple(map(float,s.sun))
        s.skyvao.render()
        c.enable(moderngl.DEPTH_TEST); s.shtex.use(1)
        for p in (s.pt,s.pm):
            p["mvp"].write(MVP.T.tobytes()); p["lmvp"].write(LP.T.tobytes()); p["sun"].value=tuple(s.sun); p["eye"].value=tuple(eye)
            p["fogc"].value=tuple(s.fogc); p["fogd"].value=float(s.fogd); p["shadow"].value=1; p["shadow_on"].value=1.0
        s.pt["tex"].value=0; s.pt["bright"].value=float(s.bright); s.pt["grade"].value=tuple(s.grade); s.pt["night"].value=float(s.night)
        if s.cut is not None: s.pt["cut"].value=tuple(s.cut); s.pt["cut_on"].value=1.0
        else: s.pt["cut_on"].value=0.0
        c2=getattr(s,"cut2",None)
        if c2 is not None: s.pt["cut2a"].value=tuple(map(float,c2[:4])); s.pt["cut2b"].value=tuple(map(float,c2[4:6])); s.pt["cut2_on"].value=1.0
        else: s.pt["cut2_on"].value=0.0
        def ter(i,t):
            c.polygon_offset=(-1.0*i,-2.0*i) if i>0 else (0.0,0.0)
            if i>0 or t["alpha"]<0.999: c.enable(moderngl.BLEND); c.blend_func=moderngl.SRC_ALPHA,moderngl.ONE_MINUS_SRC_ALPHA
            t["tex"].use(0); s.pt["relief"].value=float(t["relief"]); s.pt["talpha"].value=float(t["alpha"]); s.pt["tz"].value=float(t["offset"])
            if t["hole"] is not None: s.pt["hole"].value=tuple(map(float,t["hole"])); s.pt["hole_on"].value=1.0
            else: s.pt["hole_on"].value=0.0
            s.pt["twave"].value=float(t["wave"]); s.pt["ttime"].value=float(s.time); s.pt["ttint"].value=tuple(map(float,t["tint"])); t["vao"].render()
            c.disable(moderngl.BLEND)
        for i,t in enumerate(s.terrains):
            if t["visible"] and t["alpha"]>=0.999: ter(i,t)
        c.polygon_offset=(0.0,0.0)
        s.pm["time"].value=float(s.time)
        def draw(m):
            s.pm["model"].write(m.model.T.tobytes()); s.pm["color"].value=tuple(m.color); s.pm["emis"].value=tuple(m.emis); s.pm["spec"].value=float(m.spec)
            s.pm["soil"].value=float(m.soil); s.pm["fresnel"].value=float(m.fresnel); s.pm["wave"].value=float(m.wave); s.pm["unlit"].value=1.0 if m.unlit else 0.0
            s.pm["pat"].value=float(m.pat); s.pm["porg"].value=tuple(map(float,m.porg)); m.vao.render()
        for m in s.meshes:
            if m.visible and not m.transparent: draw(m)
        xr=[(i,t) for i,t in enumerate(s.terrains) if t["visible"] and t["alpha"]<0.999]
        if xr:
            c.depth_mask=False
            for i,t in xr: ter(i,t)
            c.depth_mask=True; c.polygon_offset=(0.0,0.0)
        c.enable(moderngl.BLEND); c.blend_func=moderngl.SRC_ALPHA,moderngl.ONE_MINUS_SRC_ALPHA; c.depth_mask=False
        tr=[m for m in s.meshes if m.visible and m.transparent and m.color[3]>0.003]
        tr.sort(key=lambda m:-np.linalg.norm(m.model[:3,3]-eye))
        for m in tr: draw(m)
        if s.points is not None and s.points[3]>0:
            c.blend_func=moderngl.SRC_ALPHA,moderngl.ONE; c.enable(moderngl.PROGRAM_POINT_SIZE)
            s.pp["mvp"].write(MVP.T.tobytes()); s.pp["psize"].value=float(psize); s.pp["vh"].value=float(H)
            s.points[1].render(moderngl.POINTS,vertices=s.points[3])
        c.depth_mask=True; c.disable(moderngl.BLEND)
        c.copy_framebuffer(s.rfbo,s.msfbo)
        a=np.frombuffer(s.rfbo.read(components=4),np.uint8).reshape(H,W,4)[::-1].copy(); a[...,3]=255
        return a
    def project(s,p):
        MVP,eye=s.last; p=np.asarray(p,float); q=MVP@np.r_[p,1.0]
        if q[3]<=0: return None
        return (q[0]/q[3]*0.5+0.5)*s.W, (1-(q[1]/q[3]*0.5+0.5))*s.H, q[3]
def topdown_height(mpp,H=1920,fov=45.0): return H*mpp/(2*math.tan(math.radians(fov)/2))
