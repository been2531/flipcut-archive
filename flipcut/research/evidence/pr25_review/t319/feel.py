import sys,json,subprocess,numpy as np,cv2
W,H=135,240; FPS=4
def frames(path):
    p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-i',path,'-vf',f'fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE)
    n=W*H*3
    while True:
        b=p.stdout.read(n)
        if len(b)<n:break
        yield np.frombuffer(b,np.uint8).reshape(H,W,3)
def run(name,path):
    prev=None; sat=[];val=[];std=[];chg=[];nmov=[];coh=[]
    for f in frames(path):
        hsv=cv2.cvtColor(f,cv2.COLOR_BGR2HSV); g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY)
        body=slice(0,int(H*0.78))      # exclude the caption band
        sat.append(hsv[body,:,1].mean()/255); val.append(hsv[body,:,2].mean()/255); std.append(g[body].std()/255)
        if prev is not None:
            chg.append(np.abs(g[body].astype(float)-prev[body].astype(float)).mean()/255*FPS)   # mean luma change per second
            fl=cv2.calcOpticalFlowFarneback(prev,g,None,0.5,2,15,2,5,1.1,0)[body]
            med=np.median(fl.reshape(-1,2),axis=0); res=np.hypot(*(fl-med).transpose(2,0,1))
            m=(res>0.6).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
            n,_,st,_=cv2.connectedComponentsWithStats(m)
            nmov.append(int(sum(1 for i in range(1,n) if st[i][4]>=25)))
            coh.append(float(np.mean(m)))
        prev=g
    q=lambda a,p:round(float(np.percentile(a,p)),3)
    return {'sat_mean':q(sat,50),'val_mean':q(val,50),'rms_contrast_p50':q(std,50),'luma_change_per_s_p50':q(chg,50),'luma_change_per_s_p90':q(chg,90),
            'independent_movers_p50':q(nmov,50),'independent_movers_p90':q(nmov,90),'moving_area_frac_p50':q(coh,50),'dur_s':round(len(sat)/FPS,1)}
out={}
R='/workspace/research/ggt_refs/'
L=[('RFJ','/workspace/research/ggt_japan/RFJhzBwVFSs.mp4'),('6yq',R+'ref_6yqQ2N7Yy1Q.mp4'),('Djh',R+'ref_DjhZuN0woDY.mp4'),('Fm',R+'ref_FmWxPKSGdms.mp4'),('mtX',R+'ref_mtXDt-TJht4.mp4'),('odf',R+'ref_odfKkOyob24.mp4'),
 ('ours_red_sea_pr','/workspace/ci_run46229268084/red_sea.mp4'),('ours_panama_d','/workspace/ci_run46214952304/panama_canal.mp4'),('ours_hormuz_d','/workspace/ci_run46214952304/hormuz_strait.mp4')]
for n,p in L:
    out[n]=run(n,p); print(n,json.dumps(out[n]),flush=True); json.dump(out,open('/workspace/ref_cmp/feel.json','w'),indent=1)
print('done')
