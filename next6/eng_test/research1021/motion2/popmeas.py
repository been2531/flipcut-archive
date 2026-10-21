"""popmeas.py events.json out.json : measure icon entrances/exits on GGT refs (or ours).
event = {id, video, t (approx time it is fully on), x,y (frac centre), r (search radius frac W), mode 'in'|'out'}
Background = reference frame (before entrance / after exit) warped to each frame by an ORB similarity fit; the new object is the
largest diff component inside the search circle. Returns per-frame bbox w,h (px @1080w), onset, time-to-full, overshoot, settle."""
import sys,json,cv2,numpy as np,subprocess
EV=json.load(open(sys.argv[1])); OUT=sys.argv[2]; W,H=360,640; FPS=30
def frames(v,t0,t1):
    p=subprocess.run(["ffmpeg","-v","error","-ss",str(max(0,t0)),"-i",v,"-t",str(t1-t0),"-vf",f"fps={FPS},scale={W}:{H}","-f","rawvideo","-pix_fmt","bgr24","-"],capture_output=True).stdout
    n=len(p)//(W*H*3); return np.frombuffer(p[:n*W*H*3],np.uint8).reshape(n,H,W,3)
orb=cv2.ORB_create(2000,fastThreshold=8); bf=cv2.BFMatcher(cv2.NORM_HAMMING,crossCheck=True)
def fit(a,b,m):
    ka,da=orb.detectAndCompute(cv2.cvtColor(a,cv2.COLOR_BGR2GRAY),m); kb,db=orb.detectAndCompute(cv2.cvtColor(b,cv2.COLOR_BGR2GRAY),m)
    if da is None or db is None: return None
    mm=bf.match(da,db)
    if len(mm)<12: return None
    A=np.float32([ka[x.queryIdx].pt for x in mm]); B=np.float32([kb[x.trainIdx].pt for x in mm])
    M,inl=cv2.estimateAffinePartial2D(A,B,ransacReprojThreshold=2.0); return M
res=[]; strips=[]
for e in EV:
    t=e["t"]; t0=t-1.3; t1=t+1.3; F=frames(e["video"],t0,t1); n=len(F)
    cx,cy,r=e["x"]*W,e["y"]*H,e.get("r",0.3)*W
    m=np.full((H,W),255,np.uint8); cv2.circle(m,(int(cx),int(cy)),int(r*1.1),0,-1); m[int(0.62*H):int(0.8*H)]=0
    ref=F[0] if e.get("mode","in")=="in" else F[-1]
    win=np.zeros((H,W),np.uint8); cv2.circle(win,(int(cx),int(cy)),int(r),255,-1)
    rows=[]
    for i in range(n):
        M=fit(ref,F[i],m)
        wr=cv2.warpAffine(ref,M,(W,H),borderMode=cv2.BORDER_REPLICATE) if M is not None else ref
        d=np.abs(F[i].astype(np.int16)-wr.astype(np.int16)).max(-1).astype(np.uint8)
        b=((d>48)&(win>0)).astype(np.uint8); b=cv2.morphologyEx(b,cv2.MORPH_OPEN,np.ones((3,3),np.uint8)); b=cv2.morphologyEx(b,cv2.MORPH_CLOSE,np.ones((7,7),np.uint8))
        nl,lab,st,cen=cv2.connectedComponentsWithStats(b)
        if nl>1:
            j=1+np.argmax(st[1:,4]); x,y,w,h,a=st[j]; rows.append(dict(t=round(t0+i/FPS,3),w=int(w)*3,h=int(h)*3,a=int(a)*9,cx=round((x+w/2)/W,3),cy=round((y+h/2)/H,3)))
        else: rows.append(dict(t=round(t0+i/FPS,3),w=0,h=0,a=0,cx=None,cy=None))
    sz=np.array([max(r_["w"],r_["h"]) for r_ in rows],float)
    if e.get("mode","in")=="in":
        settled=float(np.median(sz[int(n*0.62):])) if n else 0
        on=next((i for i in range(n) if sz[i]>0.15*settled),None); full=next((i for i in range(on or 0,n) if sz[i]>=0.95*settled),None)
        pk=int(np.argmax(sz[:int(n*0.85)])) if n else 0
        ov=float(sz[pk]/settled) if settled else 0
        st_=next((i for i in range(pk,n) if abs(sz[i]-settled)<0.04*settled),None)
        out=dict(onset=round(t0+on/FPS,3) if on is not None else None,to_full=round((full-on)/FPS,3) if full is not None and on is not None else None,
                 overshoot=round(ov,3),peak_t=round((pk-(on or 0))/FPS,3),settle=round((st_-(on or 0))/FPS,3) if st_ is not None else None,size_px=round(settled))
    else:
        settled=float(np.median(sz[:int(n*0.38)])); off=next((i for i in range(n-1,-1,-1) if sz[i]>0.15*settled),None); start=next((i for i in range(n) if sz[i]<0.93*settled and i>n*0.3),None)
        out=dict(gone=round(t0+off/FPS,3) if off is not None else None,exit_dur=round((off-start)/FPS,3) if off is not None and start is not None else None,size_px=round(settled))
    c=[r_ for r_ in rows if r_["cx"] is not None][-5:] if e.get("mode","in")=="in" else [r_ for r_ in rows if r_["cx"] is not None][:5]
    out.update(cx=round(float(np.median([q["cx"] for q in c])),3) if c else None,cy=round(float(np.median([q["cy"] for q in c])),3) if c else None)
    res.append(dict(e,**out,rows=rows)); print(e["id"],out,flush=True)
    # strip of 12 crops for visual check
    idx=np.linspace(0,n-1,14).astype(int); crops=[]
    for i in idx:
        im=F[i].copy(); rr=rows[i]
        if rr["w"]: x0=int(rr["cx"]*W-rr["w"]/6); y0=int(rr["cy"]*H-rr["h"]/6); cv2.rectangle(im,(x0,y0),(x0+rr["w"]//3,y0+rr["h"]//3),(0,255,255),1)
        cv2.circle(im,(int(cx),int(cy)),int(r),(255,0,255),1); cv2.putText(im,f"{t0+i/FPS:.2f}",(5,20),0,0.6,(255,255,255),2)
        crops.append(cv2.resize(im,(180,320)))
    strips.append(np.hstack(crops))
json.dump(res,open(OUT,"w"),indent=0); cv2.imwrite(OUT.replace(".json","_strips.jpg"),np.vstack(strips),[cv2.IMWRITE_JPEG_QUALITY,80])
