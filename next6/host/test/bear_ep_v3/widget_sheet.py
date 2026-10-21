from PIL import Image, ImageDraw, ImageFont
F=lambda s: ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",s,index=1)
TW,TH=330,330
rows=[
 ("StampX 붓 도장 X (#7): 슬램 오버슈트 → 임팩트 링·파편 → 정착", [(379,(540,600),760),(382,(540,600),760),(386,(540,600),760),(420,(540,600),760)]),
 ("CheckBadge 정답 배지 (#8): 팝 → 체크 드로잉+광선 → 스파클·하이라이트", [(458,(842,324),380),(463,(842,324),380),(475,(842,324),380)]),
 ("ElectricTrace 전류 트레이스 (#3): 스파크 헤드+잔불 → 완료 후 전류 펄스", [(80,(540,600),1200),(95,(540,600),1200),(115,(540,600),1200)]),
 ("Gauge 정격 용량 미터 (#4): 등장 → 바늘 오버슈트 → 과부하 경고 점멸", [(135,(356,408),640),(152,(356,408),640),(175,(356,408),640)]),
 ("FullNumberCard (#5): 티커 롤 → 막대 이징 성장 → 최다 배지 / StatCard (#6)", [(196,(540,600),1200),(205,(540,600),1200),(240,(540,600),1200),(290,(324,220),520)]),
 ("이모트 (#2/#6): ! 그라데이션·키라인, 임팩트 쐐기, 광택 땀방울, 연기 퍼프", [(40,(390,420),620),(46,(390,420),620),(350,(640,500),640),(263,(300,800),520)]),
 ("EndCard 고정 엔드카드 (#10): 구독→좋아요→알림 눌림·색 변화·벨 흔들 → 휩팬 루프", [(578,(540,600),1200),(583,(540,600),1200),(598,(540,600),1200),(613,(540,600),1200),(626,(540,600),1200)]),
]
cols=5; pad=12; lab=44
W=pad+cols*(TW+pad); H=70+len(rows)*(TH+lab+pad)
sh=Image.new("RGB",(W,H),(18,18,24)); d=ImageDraw.Draw(sh)
d.text((pad,16),"반창곰 v3 그래픽 컴포넌트 클로즈업 (Remotion 프레임 원본 1080×1200에서 크롭, 숫자 = 프레임)",font=F(28),fill=(255,255,255))
y=70
for title,items in rows:
    d.text((pad,y+6),title,font=F(22),fill=(255,214,0))
    for i,(fr,(cx,cy),sz) in enumerate(items):
        im=Image.open(f"/tmp/ws/f{fr}.png").convert("RGB")
        x0=max(0,min(1080-sz,cx-sz//2)); y0=max(0,min(1200-sz,cy-sz//2)); sz2=min(sz,1200)
        t=im.crop((x0,y0,x0+sz2,y0+sz2)).resize((TW,TH),Image.LANCZOS)
        X=pad+i*(TW+pad); sh.paste(t,(X,y+lab)); d.text((X+6,y+lab+4),f"f{fr}",font=F(18),fill=(255,255,0),stroke_width=2,stroke_fill=(0,0,0))
    y+=TH+lab+pad
sh.save("/workspace/next6/host/test/bear_ep_v3_components.jpg",quality=90); print(sh.size)
