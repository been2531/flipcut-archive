"""sheets_g3.py -> ggt/qc/sheet_1s_ggt3_vs_ggt2.jpg (1 s: ggt2 | ggt3)"""
import sys,subprocess,numpy as np
from PIL import Image,ImageDraw
def frames(p,cw=180,ch=320):
    raw=subprocess.run(['ffmpeg','-v','error','-i',p,'-vf',f'fps=1,scale={cw}:{ch}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(-1,ch,cw,3)
O=frames("korea-shelters_ggt2.mp4"); N=frames("korea-shelters.mp4"); n=max(len(O),len(N)); per=6; cw,ch=180,320; cell=2*cw+8
S=Image.new('RGB',(per*cell,((n+per-1)//per)*(ch+18)),'black'); d=ImageDraw.Draw(S)
for i in range(n):
    x=(i%per)*cell; y=(i//per)*(ch+18)
    if i<len(O): S.paste(Image.fromarray(O[i]),(x,y+18))
    if i<len(N): S.paste(Image.fromarray(N[i]),(x+cw,y+18))
    d.text((x+2,y+3),f"{i}-{i+1}s  ggt2 | ggt3",fill='yellow')
S.save("ggt/qc/sheet_1s_ggt3_vs_ggt2.jpg",quality=85); print(S.size)
