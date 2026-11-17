"""opening_sig.py <ep_ggt.py> [--register] : opening signature (camera path 0-2 s sampled every 0.25 s as lon,lat,frame-km + zoom/pan
direction + declared OPENING_STYLE) of a GGT episode. --register stores it in openings.json (keyed by episode, with COUNTRY iso).
Used by preflight (lesson q): openings of episodes about the same country must differ."""
import sys,os,json,math,importlib
REG=os.path.join(os.path.dirname(os.path.abspath(__file__)),"openings.json")
def sig_of(E,W):
    cam=E.cam; out=[]
    for i in range(9):
        t=i*0.25; v=cam.view(t); lat=math.degrees(2*math.atan(math.exp(v[1]))-math.pi/2)
        out.append([round(t,2),round(math.degrees(v[0]),3),round(lat,3),round(W*6371*math.cos(math.radians(lat))/v[2],1)])
    return out
def compare(a,b):
    """mean centre offset in frame widths, mean |log frame-km ratio|, same zoom direction, pan direction difference (deg)"""
    dc=[];dk=[]
    for p,q in zip(a,b):
        kk=(p[3]+q[3])/2; dx=(p[1]-q[1])*111.32*math.cos(math.radians((p[2]+q[2])/2)); dy=(p[2]-q[2])*110.6
        dc.append(math.hypot(dx,dy)/kk); dk.append(abs(math.log(p[3]/q[3])))
    za=a[-1][3]/a[0][3]; zb=b[-1][3]/b[0][3]; samez=(za>1.03)==(zb>1.03) and (za<0.97)==(zb<0.97)
    def pan(s):
        dx=(s[-1][1]-s[0][1])*math.cos(math.radians(s[0][2])); dy=s[-1][2]-s[0][2]; return math.hypot(dx,dy),math.degrees(math.atan2(dy,dx))
    (ma,aa),(mb,ab)=pan(a),pan(b); dpan=abs((aa-ab+180)%360-180) if min(ma,mb)>0.05 else (0.0 if max(ma,mb)<=0.05 else 180.0)
    return dict(center=round(sum(dc)/len(dc),3),logk=round(sum(dk)/len(dk),3),same_zoom=samez,pan_diff=round(dpan,1))
def too_similar(c,sa=None,sb=None):
    cam=c["center"]<0.12 and c["logk"]<0.25 and c["same_zoom"] and c["pan_diff"]<60
    style=bool(sa) and bool(sb) and sa.get("flag")==sb.get("flag") and sa.get("focus")==sb.get("focus")
    return cam or (style and c["center"]<0.25)
if __name__=="__main__":
    src=os.path.abspath(sys.argv[1]); d=os.path.dirname(src); sys.path.insert(0,d); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
    os.chdir(d); sys.argv=[src]; E=importlib.import_module(os.path.basename(src)[:-3]); import gt
    ep=os.path.basename(os.path.dirname(d)) if os.path.basename(d)=="ggt" else os.path.basename(d)
    s=dict(ep=ep,country=getattr(E,"COUNTRY",None) or os.environ.get("CTRY"),path=sig_of(E,gt.W),style=getattr(E,"OPENING_STYLE",None) or (json.loads(os.environ["STYLE"]) if os.environ.get("STYLE") else None))
    print(json.dumps(s))
    if "--register" in sys.argv[2:] or os.environ.get("REG")=="1":
        R=json.load(open(REG)) if os.path.exists(REG) else {}; R[ep]=s; json.dump(R,open(REG,"w"),indent=1); print("registered",ep)
