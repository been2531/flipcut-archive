"""fontfit.py -> fontfit/scores.json + fontfit/sheet.jpg : which free serif matches GGT's map lettering.
Orig crops: 'PORTUGAL' (42.8 s, close-up) and '1493' (20.4 s). Each candidate renders the same string; both are binarised (dark ink),
cropped to the ink bbox, resized to the orig crop size and scored by IoU of ink masks (+ aspect-ratio term)."""
import os,glob,json,subprocess,numpy as np,skia
from PIL import Image,ImageDraw
G="/usr/share/fonts/truetype/sand-box/google"
FAM=["IM Fell English SC","IM Fell French Canon","Cormorant Garamond","Cormorant SC","EB Garamond","Libre Caslon Text","Old Standard TT","Playfair Display","Playfair Display SC",
     "Sorts Mill Goudy","Cinzel","Crimson Pro","Crimson Text","Cardo","Prata","Gilda Display","Marcellus","Vollkorn","Libre Baskerville","Alegreya SC","Bodoni Moda","Rasa","Forum","Della Respira","Ovo","Newsreader","Petrona"]
def files(f):
    fs=[p for p in glob.glob(f"{G}/{f}/**/*.ttf",recursive=True) if "Italic" not in p]
    st=[p for p in fs if "static" in p]; return (st or fs)
def orig(t,box):
    raw=subprocess.run(['ffmpeg','-v','error','-ss',str(t),'-i','orig.mp4','-frames:v','1','-vf','scale=1080:1920:flags=lanczos','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    a=np.frombuffer(raw,np.uint8).reshape(1920,1080,3); x0,y0,x1,y1=[int(v) for v in box]; return a[y0:y1,x0:x1]
def ink(a,thr=80):
    m=a.max(-1)<thr; ys,xs=np.nonzero(m)
    return m[ys.min():ys.max()+1,xs.min():xs.max()+1] if len(xs) else m
REF={"PORTUG":(48.6,(400,1620,800,1790)),"1493":(20.4,(200,780,880,1080))}
def deskew(a,deg):
    return np.asarray(Image.fromarray(a).rotate(deg,resample=Image.BICUBIC,fillcolor=(40,140,30)))
R={"PORTUG":ink(deskew(orig(*REF["PORTUG"]),-4.5)),"1493":ink(orig(*REF["1493"]))}
def render(path,txt,size=200):
    tf=skia.Typeface.MakeFromFile(path); f=skia.Font(tf,size); w=int(f.measureText(txt))+40; s=skia.Surface(w,int(size*1.6)); c=s.getCanvas(); c.clear(skia.ColorWHITE)
    c.drawString(txt,20,size*1.15,f,skia.Paint(AntiAlias=True,Color=skia.ColorBLACK)); return s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)[...,:3]
out=[]; thumbs=[]
for fam in FAM:
    for p in files(fam)[:6]:
        nm=os.path.basename(p)
        if any(x in nm for x in("Thin","Light","ExtraLight")) : continue
        sc={}
        for k,m in R.items():
            g=ink(render(p,k),128); gi=np.asarray(Image.fromarray((g*255).astype(np.uint8)).resize((m.shape[1],m.shape[0]),Image.BILINEAR))>127
            iou=(gi&m).sum()/max(1,(gi|m).sum()); ar=(g.shape[1]/g.shape[0])/(m.shape[1]/m.shape[0]); sc[k]=round(float(iou),3); sc[k+"_sx"]=round(1/ar,2)
        out.append(dict(font=nm,fam=fam,**sc,score=round((sc["PORTUG"]*2+sc["1493"])/3,3)))
out.sort(key=lambda d:-d["score"]); json.dump(out,open("fontfit/scores.json","w"),indent=0)
for d in out[:8]: print(d)
# sheet: orig + top 6
rows=[]
def tile(m,w=420,h=110):
    im=Image.fromarray(((~m)*255).astype(np.uint8)).convert('RGB'); im.thumbnail((w,h)); c=Image.new('RGB',(w,h),'white'); c.paste(im,(0,0)); return c
sheet=Image.new('RGB',(900,(len(out[:7])+1)*130),'white'); d=ImageDraw.Draw(sheet)
sheet.paste(tile(R["PORTUG"]),(0,18)); sheet.paste(tile(R["1493"],300),(440,18)); d.text((2,2),"ORIGINAL",fill='red')
paths={os.path.basename(p):p for fam in FAM for p in files(fam)}
for i,dd in enumerate(out[:7]):
    y=(i+1)*130; p=paths[dd["font"]]
    sheet.paste(tile(ink(render(p,"PORTUG"),128)),(0,y+18)); sheet.paste(tile(ink(render(p,"1493"),128),300),(440,y+18)); d.text((2,y+2),f'{dd["font"]}  score {dd["score"]}',fill='black')
sheet.save("fontfit/sheet.jpg",quality=85)
