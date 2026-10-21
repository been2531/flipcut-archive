"""camprof.py video out.json [fps] : per-frame camera motion (similarity fit, ORB+RANSAC, caption band and top 8% masked)
-> t, dlogscale/frame, dx,dy (frame widths/frame), rot. Works for refs (360w) and ours (any size, resized to 360w)."""
import sys,json,cv2,numpy as np,subprocess
v=sys.argv[1]; out=sys.argv[2]; fps=float(sys.argv[3]) if len(sys.argv)>3 else 30
t0=float(sys.argv[4]) if len(sys.argv)>4 else 0; t1=float(sys.argv[5]) if len(sys.argv)>5 else 1e9
W,H=360,640
p=subprocess.Popen(["ffmpeg","-v","error","-ss",str(t0),"-i",v,"-t",str(min(t1-t0,1e5)),"-vf",f"fps={fps},scale={W}:{H}","-f","rawvideo","-pix_fmt","gray","-"],stdout=subprocess.PIPE)
orb=cv2.ORB_create(1500,fastThreshold=10); bf=cv2.BFMatcher(cv2.NORM_HAMMING,crossCheck=True)
mask=np.full((H,W),255,np.uint8); mask[int(0.62*H):int(0.80*H)]=0; mask[:int(0.06*H)]=0
prev=None; R=[]; i=0
while True:
    b=p.stdout.read(W*H)
    if len(b)<W*H: break
    g=np.frombuffer(b,np.uint8).reshape(H,W); k,d=orb.detectAndCompute(g,mask)
    rec=dict(t=round(t0+i/fps,3),ok=0)
    if prev is not None and d is not None and prev[1] is not None and len(k)>20:
        m=bf.match(prev[1],d)
        if len(m)>15:
            a=np.float32([prev[0][x.queryIdx].pt for x in m]); c=np.float32([k[x.trainIdx].pt for x in m])
            M,inl=cv2.estimateAffinePartial2D(a,c,ransacReprojThreshold=2.0)
            if M is not None and inl.sum()>12:
                s=float(np.hypot(M[0,0],M[1,0])); rot=float(np.degrees(np.arctan2(M[1,0],M[0,0])))
                # translation of the frame centre
                cx,cy=W/2,H/2; nx=M[0,0]*cx+M[0,1]*cy+M[0,2]; ny=M[1,0]*cx+M[1,1]*cy+M[1,2]
                rec.update(ok=1,dls=float(np.log(s)),dx=float((nx-cx)/W),dy=float((ny-cy)/W),rot=rot,inl=int(inl.sum()),n=len(m))
    # global luma change for cut detection
    if prev is not None: rec["mad"]=float(np.abs(g.astype(np.int16)-prev[2].astype(np.int16)).mean())
    R.append(rec); prev=(k,d,g); i+=1
json.dump(dict(video=v,fps=fps,frames=R),open(out,"w"))
print(out,len(R),sum(r["ok"] for r in R))
