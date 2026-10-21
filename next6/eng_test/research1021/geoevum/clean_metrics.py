import cv2,numpy as np,glob,os,json
R='/workspace/next6/eng_test/research1021'
sets={}
for d in sorted(glob.glob(R+'/geoevum/frames/*/')): sets['geoevum/'+d.split('/')[-2]]=sorted(glob.glob(d+'*.jpg'))
for d in sorted(glob.glob(R+'/ggt/frames/*/')): sets['ggt/'+d.split('/')[-2]]=sorted(glob.glob(d+'*.jpg'))
sets['ours/korea-shelters']=sorted(glob.glob(R+'/geoevum/ours_frames/*.jpg'))
def fm(p):
    im=cv2.imread(p); h,w=im.shape[:2]
    # normalise to 360 wide, crop central 9:16-ish region excluding top/bottom 3%
    im=cv2.resize(im,(360,int(360*h/w)),interpolation=cv2.INTER_AREA)
    lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
    L=lab[...,0]*100/255; a=lab[...,1]-128; b=lab[...,2]-128; C=np.hypot(a,b)
    hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
    acc=(C>45)&(L>25)   # saturated accent pixels (slabs, flags, glow)
    # accent groups: hue buckets (30deg) with >0.8% coverage
    hue=(np.degrees(np.arctan2(b,a))%360)[acc]
    hb=np.bincount((hue//30).astype(int),minlength=12)/acc.size if acc.any() else np.zeros(12)
    n_acc_hues=int((hb>0.008).sum())
    # connected accent blobs > 0.3% of frame
    n,lbl,st,_=cv2.connectedComponentsWithStats(acc.astype(np.uint8),8)
    blobs=int((st[1:,cv2.CC_STAT_AREA]>0.003*acc.size).sum())
    # palette size: colours needed to cover 90% pixels after quantising to 4-bit/channel
    q=(im//32).reshape(-1,3); _,cnt=np.unique(q[:,0]*64+q[:,1]*8+q[:,2],return_counts=True)
    cs=np.sort(cnt)[::-1].cumsum()/cnt.sum(); pal90=int(np.searchsorted(cs,0.9)+1)
    # background = non-accent, non-white pixels
    bg=~acc & (L<85)
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    edges=cv2.Canny(g,80,160); ed=float(edges.mean()/255)
    lap=float(cv2.Laplacian(g,cv2.CV_64F).var())
    white=float(((L>90)&(C<10)).mean())
    return dict(L=float(L.mean()),Lbg=float(L[bg].mean()) if bg.any() else 0,Cbg=float(C[bg].mean()) if bg.any() else 0,Lsd=float(L.std()),
        acc_frac=float(acc.mean()),acc_hues=n_acc_hues,acc_blobs=blobs,pal90=pal90,edge=ed,lap=lap,white=white,
        bg_hex='#%02x%02x%02x'%tuple(int(v) for v in np.median(im[bg],0)[::-1]) if bg.any() else '')
out={}
for k,fs in sets.items():
    if not fs: continue
    ms=[fm(p) for p in fs[::2]]
    agg={m:round(float(np.median([x[m] for x in ms])),3) for m in ms[0] if m!='bg_hex'}
    agg['acc_hues_p90']=float(np.percentile([x['acc_hues'] for x in ms],90)); agg['acc_blobs_p90']=float(np.percentile([x['acc_blobs'] for x in ms],90))
    agg['bg_hex']=ms[len(ms)//2]['bg_hex']; out[k]=agg
    print(k,agg,flush=True)
grp={}
for k,v in out.items():
    g=k.split('/')[0]; grp.setdefault(g,[]).append(v)
summ={g:{m:round(float(np.median([x[m] for x in vs])),3) for m in vs[0] if m!='bg_hex'} for g,vs in grp.items()}
print('SUMMARY');[print(g,s) for g,s in summ.items()]
json.dump(dict(per=out,summary=summ),open(R+'/geoevum/clean_metrics.json','w'),indent=1)
