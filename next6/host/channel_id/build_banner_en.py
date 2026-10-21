# English tagline variants of banner A (red band-aid pattern). Draft only.
import sys, re
src=open('build.py').read()
# reuse helpers + bannerA geometry from build.py without re-rendering avatars/banners
helpers=src.split('# ---------- avatars ----------')[0]
exec(helpers)
BW,BHt=2560,1440; SX,SY,SW,SHh=507,508,1546,423
def font(sz): return ImageFont.truetype(BH,sz)
def wordmark(c,x,y,sz,flip_col,cut_col):
    d=ImageDraw.Draw(c); f=font(sz)
    d.text((x,y),'Flip',font=f,fill=flip_col); w=d.textlength('Flip',font=f)
    d.text((x+w+6,y),'Cut',font=f,fill=cut_col)
    return w+6+d.textlength('Cut',font=f)
def bannerA_en(tag):
    c=radial((BW,BHt),(232,66,60),RED_D,cy=.5,rad=.9)
    pat=Image.new('RGBA',(BW,BHt),(0,0,0,0)); x0=bandaidX(.55,.10,(255,255,255))
    for j,y in enumerate(range(-60,BHt,230)):
        for x in range(-60+(j%2)*190,BW,380): pat.alpha_composite(x0,(x,y))
    c.alpha_composite(pat)
    p=pose('P01'); sc=(SHh-10)/(p.height+48)
    place(c,p,sc,(SX+120,SY+4),ol=(7,(255,255,255)))
    tw=wordmark(c,SX+560,SY+70,190,(255,255,255),(58,16,20))
    d=ImageDraw.Draw(c)
    # pill: same height/left/font as KR version; width fits text, min 640, max keeps inside safe area
    fs=60; maxw=SX+SW-40-(SX+566)
    while True:
        tl=d.textlength(tag,font=font(fs))
        if tl+120<=maxw or fs<=44: break
        fs-=2
    pw=max(640,int(tl+120)); x0p=SX+566
    d.rounded_rectangle((x0p,SY+290,x0p+pw,SY+380),radius=45,fill=CREAM)
    d.text((x0p+pw/2,SY+335),tag,font=font(fs),fill=RED_D,anchor='mm')
    assert x0p+pw<=SX+SW, 'pill outside safe area'
    return c
OPTS=[('EN1_everyday_facts_flipped','Everyday facts, flipped'),
      ('EN2_flip_it_know_it','Flip it. Know it.'),
      ('EN3_facts_you_think_you_know','Facts you think you know')]
if __name__=='__main__':
    for n,t in OPTS:
        bannerA_en(t).convert('RGB').save(f'banner_A_{n}.png'); print('saved',n)
