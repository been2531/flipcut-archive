from mapr import *
def fill_world(c):
    k=c["cls"]; return HI if k=="hi" else LO if k=="lo" else GREY
for name,view in [("world",mview(150,22,172)),("korea",mview(127.8,36.0,7000))]:
    s=skia.Surface(W,H); cv=s.getCanvas(); draw_map(cv,0,view,fill_world if name=="world" else (lambda c: HI if c["iso"]=="KOR" else LAND),kor_glow=1 if name=="korea" else 0)
    if name=="korea": draw_dots(cv,view,0,lambda i:(0xFFFFE08A,1,1))
    s.makeImageSnapshot().save(f"/tmp/b1_{name}.png")
s=globe(105,22,0.43*W,kor=1); s.makeImageSnapshot().save("/tmp/b1_globe0.png")
s=globe(127.8,36.2,3.2*W,kor=0.8); s.makeImageSnapshot().save("/tmp/b1_globe1.png")
