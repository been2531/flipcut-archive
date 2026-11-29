import json,sys,cv2,numpy as np,collections
def lin(c):
    c=c/255.0; return np.where(c<=0.03928,c/12.92,((c+0.055)/1.055)**2.4)
def Y(rgb): l=lin(np.asarray(rgb,np.float64)); return 0.2126*l[...,0]+0.7152*l[...,1]+0.0722*l[...,2]
def ratio(a,b):
    ya,yb=Y(a),Y(b); hi,lo=max(ya,yb),min(ya,yb); return float((hi+0.05)/(lo+0.05))
def contrast(frame,box,pad=14):
    H,W=frame.shape[:2]; x0,y0,x1,y1=[int(v) for v in box]; x0=max(0,x0);y0=max(0,y0);x1=min(W,x1);y1=min(H,y1)
    if x1-x0<4 or y1-y0<4: return None
    X0,Y0,X1,Y1=max(0,x0-pad),max(0,y0-pad),min(W,x1+pad),min(H,y1+pad)
    reg=frame[Y0:Y1,X0:X1][:,:,::-1].astype(np.float64)   # RGB
    m=np.ones(reg.shape[:2],bool); m[y0-Y0:y1-Y0, x0-X0:x1-X0]=False
    if m.sum()<50: return None
    bg=np.median(reg[m],axis=0)
    ink=frame[y0:y1,x0:x1][:,:,::-1].astype(np.float64).reshape(-1,3)
    ly=Y(ink); by=float(Y(bg)); d=ly-by
    # text fill = the extreme-luma tail on whichever side departs more from the background
    hi=np.percentile(ly,95); lo=np.percentile(ly,5)
    side='light' if (hi-by)>=(by-lo) else 'dark'
    sel=ink[ly>=hi] if side=='light' else ink[ly<=lo]
    fg=np.median(sel,axis=0)
    return {'ratio':round(ratio(fg,bg),2),'dY':round(float(abs(Y(fg)-by)),3),'side':side,'fg':[int(v) for v in fg],'bg':[int(v) for v in bg]}
if __name__=='__main__':
    R=sys.argv[1]; ep=sys.argv[2]
    d=json.load(open(f'{R}/{ep}.label_traces.json'))['traces']
    cap=cv2.VideoCapture(f'{R}/{ep}.mp4'); fps=cap.get(cv2.CAP_PROP_FPS)
    rows=[]
    for r in d:
        if r['alpha']<0.5: continue
        cap.set(cv2.CAP_PROP_POS_FRAMES,int(round(r['t']*fps))); ok,f=cap.read()
        if not ok: continue
        c=contrast(f,r['ink'])
        if c: rows.append({'id':r['id'],'kind':r['kind'],'text':r['text'],'t':r['t'],'alpha':r['alpha'],'h_px':r['ink'][3]-r['ink'][1],**c})
    json.dump(rows,open(f'contrast_{ep}_{R.rstrip("/").split("/")[-1]}.json','w'))
    by=collections.defaultdict(list)
    for r in rows: by[r['kind']].append(r)
    for k,v in by.items():
        ra=[x['ratio'] for x in v]; print(ep,k,'n',len(v),'ratio p10/med/min',round(float(np.percentile(ra,10)),2),round(float(np.median(ra)),2),min(ra),'lt3 frac',round(float(np.mean([x<3 for x in ra])),2),'alpha med',np.median([x['alpha'] for x in v]),'h_px med',np.median([x['h_px'] for x in v]))
