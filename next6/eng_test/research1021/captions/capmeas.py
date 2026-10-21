"""capmeas.py video... -> caption text-line metrics at 360x640 (same proxy for GGT refs and ours, so biases cancel).
Per sampled frame (2 fps): white-ish pixels (min(RGB)>185, max-min<40) in band 0.60-0.82H, central 80% width; rows with >=3 px form the line.
Reports line height (asc-desc) p10/p50/p90 as % of H, centre y, width %, text colour, shadow darkness under glyphs."""
import sys,json,subprocess,numpy as np
def frames(v,fps=2):
    raw=subprocess.run(["ffmpeg","-v","error","-i",v,"-vf",f"fps={fps},scale=360:640","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(-1,640,360,3)
out={}
for v in sys.argv[1:]:
    F=frames(v); H=[];Y=[];Wd=[];C=[];Sh=[]
    for f in F:
        b=f[384:525,36:324].astype(int); mn=b.min(2); mx=b.max(2)
        m=(mn>185)&(mx-mn<40)
        rows=np.where(m.sum(1)>=3)[0]
        if len(rows)<4: continue
        # largest contiguous run (allow 1-row gaps)
        runs=[];s=rows[0];p=rows[0]
        for r in rows[1:]:
            if r-p>2: runs.append((s,p)); s=r
            p=r
        runs.append((s,p)); s,e=max(runs,key=lambda q:q[1]-q[0]); h=e-s+1
        if h<5 or h>40: continue
        cols=np.where(m[s:e+1].sum(0)>=1)[0]; w=cols[-1]-cols[0]+1
        if w<30: continue
        H.append(h);Y.append(384+(s+e)/2);Wd.append(w);C.append(b[s:e+1][m[s:e+1]].mean(0))
        # shadow: mean luma 1-2 px below-right of glyph pixels that are not glyph vs local median
        g=np.argwhere(m[s:e+1]);L=b.mean(2)
        sh=[L[s+y+2,x+1] for y,x in g if s+y+2<b.shape[0] and x+1<b.shape[1] and not m[s+y+2,x+1]]
        Sh.append(np.median(sh)/max(1,np.median(L[max(0,s-10):s-2])) if sh and s>12 else np.nan)
    H=np.array(H)
    out[v.split('/')[-2] if v.endswith('ref.mp4') else v.split('/')[-1]]=dict(n=len(H),
      line_h_pct=[round(float(np.percentile(H,q))/640*100,2) for q in (10,50,90)],
      centre_y_pct=round(float(np.median(Y))/640*100,1),width_pct_p50=round(float(np.median(Wd))/360*100,1),
      text_rgb=[int(x) for x in np.median(np.array(C),0)],shadow_ratio=round(float(np.nanmedian(Sh)),2))
    print(json.dumps({k:out[k] for k in list(out)[-1:]}))
json.dump(out,open("/workspace/next6/eng_test/research1021/captions/capmeas.json","w"),indent=1)
