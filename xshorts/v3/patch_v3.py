s=open("/workspace/xshorts/v2/build_v2.py").read()
rep=[
('WK="/workspace/xshorts/work/ep02"; O="/workspace/xshorts/v2/ep02"','WK="/workspace/xshorts/work/ep02"; O="/workspace/xshorts/v3/ep02"'),
('OUT="/workspace/xshorts/out/v2/ep02.mp4"','OUT="/workspace/xshorts/out/v3/ep02.mp4"'),
('subs=json.load(open(f"{WK}/subs.json")); T=subs[-1]["end"]; N=int(round(T*FPS))',
'''import soundfile as _sf
_s0=json.load(open(f"{WK}/subs.json")); subs=[]; _t=0.0
for _i,_x in enumerate(_s0):
    _d=len(_sf.read(f"{O}/a/v{_i:02d}.wav")[0])/SR; _sl=max(_d+0.12,1.25) if _i<len(_s0)-1 else _d+1.6
    subs.append(dict(start=round(_t,3),end=round(_t+_sl,3),text=_x["text"])); _t+=_sl
json.dump(subs,open(f"{O}/subs.json","w"),ensure_ascii=False); T=subs[-1]["end"]; N=int(round(T*FPS))'''),
('''    v=1-0.55*''','''    kind=seed%4
    if kind==1:
        for _ in range(3):
            a=r.uniform(-.6,.6); o=r.uniform(0,BW); dd=np.abs((xx-o)*np.cos(a)+(yy-BHh/2)*np.sin(a)); img+=np.exp(-(dd/r.uniform(40,120))**2)[...,None]*np.array(hue,np.float32)*0.9
    elif kind==2:
        cx,cy=r.uniform(.3,.7)*BW,r.uniform(.3,.6)*BHh; rr=np.hypot(xx-cx,yy-cy); img+=(np.sin(rr/38)>0.97)[...,None]*np.array(hue,np.float32)/4
    elif kind==3:
        hz=r.uniform(.55,.7)*BHh; img+=np.exp(-((yy-hz)/90)**2)[...,None]*np.array(hue,np.float32)*1.3
        fl=(yy>hz)&(np.abs(((xx-BW/2)/np.maximum(yy-hz,1))*60)%30<1.2); img+=fl[...,None]*9.0
    v=1-0.55*'''),
('HUES=[(20,60,90),(70,25,30),(15,70,55),(55,40,90),(80,60,15)]\nBGS=[mkbg(i,HUES[i%5]) for i in range(8)]',
'''HUES=[(20,60,95),(85,22,28),(15,75,55),(60,40,100),(90,65,15),(10,80,90),(95,35,70),(40,60,25),(30,45,110)]
BGS=[mkbg(i,HUES[i%9]) for i in range(16)]
import os as _o
def scene_bg(li,j):
    p=f"/workspace/xshorts/v2_bg/scene{li+1}.png"
    if _o.path.exists(p):
        im=Image.open(p).convert("RGB"); sc=max(BW/im.width,BHh/im.height); im=im.resize((int(im.width*sc)+1,int(im.height*sc)+1))
        im=im.crop(((im.width-BW)//2,(im.height-BHh)//2,(im.width-BW)//2+BW,(im.height-BHh)//2+BHh))
        return Image.blend(im,Image.new("RGB",im.size,(0,0,0)),0.45)
    return BGS[j%len(BGS)]
_bgc={}'''),
('    if len(pts)>1:','    ctext(d,x1,y0-30,"개념도",F,30,(150,154,166),a="rm")\n    if len(pts)>1:'),
('def s0(im,d,t,D):  # hook\n    pop_text(im,"주식 수 ↓",F,230,R,W/2,CY-40,t/0.25 if t>0 else 1)\n    ctext(d,W/2,CY-230,"AI 1등 NVIDIA",F,70,(220,222,230)); sparkline(d,0.35+t/D*0.65)',
'''def s0(im,d,t,D):
    L="AI 1등인데 주식 수 −0.8%"; s=fit(d,L,F,112,1010); w1=d.textlength("AI 1등인데 ",font=fo(F,s)); w=d.textlength(L,font=fo(F,s)); x=(W-w)/2
    d.text((x,CY-60),"AI 1등인데 ",font=fo(F,s),fill=Wc,anchor="lm",stroke_width=6,stroke_fill=(0,0,0)); d.text((x+w1,CY-60),"주식 수 −0.8%",font=fo(F,s),fill=R,anchor="lm",stroke_width=6,stroke_fill=(0,0,0))
    sparkline(d,0.35+t/D*0.65)'''),
('    dotgrid(d,int(24+ease(t/D)*24),(150,155,170),y0=CY-20)','    dotgrid(d,int(24+ease(t/D)*24),(150,155,170),y0=CY-20); ctext(d,W/2,CY+330,"개념도",F,30,(150,154,166))'),
('"기존 주주 몫 ↓"','"기존 주주 몫 ↓ · 개념도"'),
('    dotgrid(d,48,G,removed=int(ease((t-0.2)/1.4)*10),y0=CY)','    dotgrid(d,48,G,removed=int(ease((t-0.2)/1.4)*10),y0=CY); ctext(d,W/2,CY+300,"개념도",F,30,(150,154,166))'),
('def title(d):\n    ctext(d,W/2,150,TITLE[0],BH,78,Wc,stroke=3); ctext(d,W/2,250,TITLE[1],BH,78,(255,214,10),stroke=3)',
'''def title(d,t):
    k=ease((t-1.9)/0.35)
    if k<1:
        s=78*(1-k)+30*k; ctext(d,W/2,150-90*k,TITLE[0],BH,s,Wc+(int(255*(1-k)),),stroke=3); ctext(d,W/2,250-150*k,TITLE[1],BH,s,(255,214,10,int(255*(1-k))),stroke=3)
    if k>0:
        tag="NVIDIA · 주식을 찍어낸 걸까?"; s=34; w=d.textlength(tag,font=fo(F,s))
        d.rounded_rectangle([(W-w)/2-24,72,(W+w)/2+24,128],radius=28,fill=(0,0,0,int(140*k))); ctext(d,W/2,100,tag,F,s,(235,235,240,int(255*k)))'''),
('    if b-a>2.0 and i<len(subs)-1:','    if b-a>1.6 and i<len(subs)-1:'),
('    bg=kb(BGS[j%len(BGS)],(t-a)/(b-a),zin=j%2==0).convert("RGBA")',
'''    u=(t-a)/(b-a); u=1-(1-u)**1.8
    if (li,j) not in _bgc: _bgc[(li,j)]=scene_bg(li,j)
    bg=kb(_bgc[(li,j)],u,zin=j%2==0).convert("RGBA")'''),
('    panel(d,(70,430,1010,1340),110)\n',''),
('    title(d); caption(d,s["text"],tl if li==0 else tl)','    title(d,t)\n    if li>0: caption(d,s["text"],tl)'),
('    im=Image.alpha_composite(bg,ov); return im.convert("RGB")',
'''    im=Image.alpha_composite(bg,ov).convert("RGB")
    dt=t-a
    if j>0 and dt<0.22:
        z=1+0.10*(1-ease(dt/0.22)); w,h=int(W/z),int(H/z); im=im.crop(((W-w)//2,(H-h)//2,(W-w)//2+w,(H-h)//2+h)).resize((W,H),Image.BILINEAR)
    if j>0 and dt<0.10 and shots[j-1][2]!=li:
        k=1-dt/0.10; off=int(90*k)*(1 if j%2 else -1); a_=np.asarray(im).astype(np.float32); acc=np.zeros_like(a_)
        for q in range(6): acc+=np.roll(a_,int(off*q/5),axis=1)
        im=Image.fromarray((acc/6).astype(np.uint8))
    return im'''),
]
for a,b in rep:
    assert a in s,a[:60]; s=s.replace(a,b)
open("build_v3.py","w").write(s)
a=open("/workspace/xshorts/v2/audio_v2.py").read()
a=a.replace('O="/workspace/xshorts/v2/ep02"','O="/workspace/xshorts/v3/ep02"').replace('subs=json.load(open(f"{WK}/subs.json"))','subs=json.load(open(f"{O}/subs.json"))').replace('T=770/30','T=subs[-1]["end"]').replace('sf.read(f"{WK}/v{i:02d}.wav")','sf.read(f"{O}/a/v{i:02d}.wav")')
open("audio_v3.py","w").write(a)
