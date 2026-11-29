import sys,json,subprocess,numpy as np,cv2
sys.path.insert(0,'/workspace/ref_cmp/t319')
from text_contrast import contrast
W,H=540,960; FPS=8
def frames(path):
    p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-i',path,'-vf',f'fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE)
    n=W*H*3;i=0
    while True:
        b=p.stdout.read(n)
        if len(b)<n:break
        yield i/FPS,np.frombuffer(b,np.uint8).reshape(H,W,3);i+=1
def blobs(f):
    hsv=cv2.cvtColor(f,cv2.COLOR_BGR2HSV)
    m=((hsv[...,0]>=20)&(hsv[...,0]<=34)&(hsv[...,1]>=150)&(hsv[...,2]>=200)).astype(np.uint8)   # #FBEA2D family
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_RECT,(21,7)))
    n,lab,st,cen=cv2.connectedComponentsWithStats(m)
    out=[]
    for i in range(1,n):
        x,y,w,h,a=st[i]
        if h<14 or h>120 or w<14 or a<150 or y>H*0.80: continue     # not captions (bottom band), not specks
        out.append((x,y,w,h,cen[i]))
    return out
name,path=sys.argv[1],sys.argv[2]
prev=None;pg=None;tracks=[];rows=[];heights=[];cons=[]
for t,f in frames(path):
    g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY).astype(np.float32)
    shift=(0,0)
    if pg is not None:
        (sx,sy),resp=cv2.phaseCorrelate(pg,g); shift=(sx,sy)
    B=blobs(f)
    for (x,y,w,h,c) in B:
        heights.append(h/H)
        if len(cons)<400 and (int(t*FPS))%3==0:
            r=contrast(f,(x,y,x+w,y+h),pad=8)
            if r: cons.append(r['ratio'])
    if prev is not None:
        for (x,y,w,h,c) in B:
            best=None
            for (px_,py_,pw,ph,pc) in prev:
                d=np.hypot(c[0]-pc[0],c[1]-pc[1])
                if d<25 and abs(h-ph)<=4 and (best is None or d<best[0]): best=(d,pc)
            if best:
                gm=np.hypot(*shift)*FPS
                rows.append({'t':t,'blob_speed':best[0]*FPS*2,'cam_speed':gm*2,'rel_speed':np.hypot(c[0]-best[1][0]-shift[0],c[1]-best[1][1]-shift[1])*FPS*2})   # *2 -> 1080 px
    prev=B;pg=g
rows_np=np.array([[r['blob_speed'],r['cam_speed'],r['rel_speed']] for r in rows]) if rows else np.zeros((0,3))
res={'name':name,'n_blob_steps':len(rows),'text_h_pct_p50':round(float(np.median(heights))*100,2) if heights else None,
 'text_h_pct_p90':round(float(np.percentile(heights,90))*100,2) if heights else None,
 'contrast_ratio_p10_med':[round(float(np.percentile(cons,10)),2),round(float(np.median(cons)),2)] if cons else None}
if len(rows_np):
    still=rows_np[:,1]<4.0   # camera (global shift) almost still
    res['blob_speed_px_s_p50_p90']=[round(float(np.percentile(rows_np[:,0],50)),1),round(float(np.percentile(rows_np[:,0],90)),1)]
    res['rel_to_map_px_s_p50_p90']=[round(float(np.percentile(rows_np[:,2],50)),1),round(float(np.percentile(rows_np[:,2],90)),1)]
    res['n_still_cam_steps']=int(still.sum())
    if still.sum()>=5: res['still_cam_blob_speed_px_s_p50_p90']=[round(float(np.percentile(rows_np[still,0],50)),1),round(float(np.percentile(rows_np[still,0],90)),1)]
json.dump(res,open(f'/workspace/ref_cmp/t319/yellow_{name}.json','w'))
print(json.dumps(res))
