"""sheets.py new.mp4 -> qc/beats_new_vs_clean2.jpg (1 s: clean v2 | new) and qc/parity_orig_replica_new.jpg (1 s: original | replica | new)"""
import sys,subprocess,json,numpy as np
from PIL import Image,ImageDraw
R="/workspace/next6/eng_test/research1021/replica"
new=sys.argv[1]; old=sys.argv[2]
def frames(path,n,cw=180,ch=320):
    raw=subprocess.run(['ffmpeg','-v','error','-i',path,'-vf',f'fps=1,scale={cw}:{ch}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    a=np.frombuffer(raw,np.uint8).reshape(-1,ch,cw,3); return a
def caps(ep_lines):
    return None
def sheet(cols,names,out,per=6,cw=180,ch=320,notes=None):
    n=max(len(c) for c in cols); k=len(cols); cellw=k*cw+8
    sh=Image.new('RGB',(per*cellw,((n+per-1)//per)*(ch+18)),'black'); d=ImageDraw.Draw(sh)
    for i in range(n):
        x=(i%per)*cellw; y=(i//per)*(ch+18)
        for j,c in enumerate(cols):
            if i<len(c): sh.paste(Image.fromarray(c[i]),(x+j*cw,y+18))
        d.text((x+2,y+3),f"{i}-{i+1}s  "+" | ".join(names)+(f"  {notes[i]}" if notes and i<len(notes) else ""),fill='yellow')
    sh.save(out,quality=85); print(out,sh.size)
N=frames(new,0); O=frames(old,0)
lines=json.load(open("/workspace/next6/eng_test/country/korea-shelters/ggt/lines.json"))
sheet([O,N],["clean v2","GGT new"],"ggt/qc/beats_new_vs_clean2.jpg",per=6)
OR=frames(f"{R}/orig.mp4",0); RP=frames(f"{R}/replica_DO_NOT_UPLOAD.mp4",0)
n=len(N); sheet([OR[:n],RP[:n],N],["orig","replica","new"],"ggt/qc/parity_orig_replica_new.jpg",per=4)
