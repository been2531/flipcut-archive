import sys,re,importlib.util as u
from PIL import ImageFont,Image,ImageDraw
PM="/usr/share/fonts/truetype/sand-box/custom/Pretendard/Pretendard-Medium.otf";PD=PM.replace("Medium","Bold")
d=ImageDraw.Draw(Image.new('RGB',(9,9)))
for e in sys.argv[1:]:
    sp=u.spec_from_file_location('c',f'cfg/ep{e}_en.py');c=u.module_from_spec(sp);sp.loader.exec_module(c)
    assert len(c.LINES_KO)==len(c.LINES)
    for en,ko in zip(c.LINES,c.LINES_KO):
        fk=re.sub(r"\[\[|\]\]","",ko); s=44
        while s>36 and d.textlength(fk,font=ImageFont.truetype(PM,s))>960: s-=2
        w=d.textlength(fk,font=ImageFont.truetype(PM,s))
        fe=re.sub(r"\[\[|\]\]","",en); s1=58
        while s1>30 and d.textlength(fe,font=ImageFont.truetype(PD,s1))>960: s1-=4
        w1=d.textlength(fe,font=ImageFont.truetype(PD,s1))
        flag="  <<OVER" if w>960 or w1>960 else ""
        print(e,s1,s,int(w),fk,flag)
