"""compare.py ours.mp4 tag -> cmp/<tag>_sbs.mp4 (orig left | ours right, L=orig audio R=ours audio), cmp/<tag>_sheet.jpg (1 s pairs),
cmp/<tag>_gaps.json (per-second gap scores)"""
import sys,subprocess,json,numpy as np
from PIL import Image,ImageDraw,ImageFilter
ours,tag=sys.argv[1],sys.argv[2]
def frames(path,fps=4,w=90,h=160):
    raw=subprocess.run(['ffmpeg','-v','error','-i',path,'-vf',f'fps={fps},scale={w}:{h}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(-1,h,w,3).astype(np.float32)
A=frames('orig.mp4'); B=frames(ours); n=min(len(A),len(B))
def grad(x):
    g=x.mean(-1); gx=np.abs(np.diff(g,axis=1))[:-1]; gy=np.abs(np.diff(g,axis=0))[:,:-1]; return gx+gy
rows=[]
for s in range(int(n/4)):
    sc=[]
    for i in range(s*4,min(n,s*4+4)):
        a,b=A[i],B[i]
        a_=np.asarray(Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))).astype(np.float32); b_=np.asarray(Image.fromarray(b.astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))).astype(np.float32)
        mad=np.abs(a_-b_).mean(); ga,gb=grad(a).ravel(),grad(b).ravel(); cor=np.corrcoef(ga,gb)[0,1]
        sc.append((mad,cor))
    mad=float(np.mean([x[0] for x in sc])); cor=float(np.mean([x[1] for x in sc]))
    rows.append(dict(sec=s,mad=round(mad,1),edge_corr=round(cor,3),gap=round(0.5*min(1,mad/60)+0.5*(1-max(0,cor)),3)))
json.dump(rows,open(f'cmp/{tag}_gaps.json','w'),indent=0)
g=[r['gap'] for r in rows]; print('mean gap',round(float(np.mean(g)),3),'worst',sorted(rows,key=lambda r:-r['gap'])[:8])
# sheet: every 1 s at s+0.5
cw,ch=144,256; per=10; ts=[s+0.5 for s in range(len(rows))]
sh=Image.new('RGB',(per*(cw*2+6),((len(ts)+per-1)//per)*(ch+14)),'black'); d=ImageDraw.Draw(sh)
fa=frames('orig.mp4',fps=1,w=cw,h=ch); 
fb=frames(ours,fps=1,w=cw,h=ch)
for i,t in enumerate(ts):
    if i>=min(len(fa),len(fb)): break
    x=(i%per)*(cw*2+6); y=(i//per)*(ch+14)
    sh.paste(Image.fromarray(fa[i].astype(np.uint8)),(x,y+14)); sh.paste(Image.fromarray(fb[i].astype(np.uint8)),(x+cw,y+14))
    d.text((x+2,y+1),f'{i}s gap {rows[i]["gap"]:.2f}',fill='yellow')
sh.save(f'cmp/{tag}_sheet.jpg',quality=82)
# side by side
subprocess.run(['ffmpeg','-v','error','-y','-i','orig.mp4','-i',ours,'-filter_complex',
 '[0:v]scale=1080:1920:flags=lanczos,setsar=1[a];[1:v]setsar=1[b];[a][b]hstack=inputs=2,scale=1440:1280[v];[0:a]aresample=48000,pan=mono|c0=0.5*c0+0.5*c1[oa];[1:a]aresample=48000,pan=mono|c0=0.5*c0+0.5*c1[ua];[oa][ua]join=inputs=2:channel_layout=stereo[au]',
 '-map','[v]','-map','[au]','-c:v','libx264','-crf','22','-preset','medium','-c:a','aac','-b:a','192k','-shortest',f'cmp/{tag}_sbs.mp4'],check=True)
print('wrote',f'cmp/{tag}_sbs.mp4')
