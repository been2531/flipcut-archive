from PIL import Image, ImageDraw, ImageFont
import os, glob

F='work/ggt_recent_analysis/frames'
KR='research/fonts/NotoSansKR-Regular.ttf'
EN='research/fonts/Montserrat-Bold.ttf'

rows=[
 ("uk_f000","UK?v=X4xOSvcREyI  t≈0.0s (83s)","대형 세리프 워드마크가 GB 적색 성형 위에. 위성판(Blue Marble)"),
 ("uk_f008","t≈8s","워드마크 글자 사이로 다이브(초근접)"),
 ("uk_f016","t≈16s","잉글랜드 적색 · 웨일스 녹색 + 국기 카드·왕관·속도선"),
 ("uk_f024","t≈24s","같은 구도 + 곡선 화살표 추가"),
 ("uk_p041","t=41s","영국 전체 적색 · 중앙 자막, 대륙 풀아웃"),
 ("uk_p049","t=49s","아일랜드 크림색 + 회전 세리프 'Ireland'"),
 ("uk_p058","t=58s","아일랜드 금색 + 세관 3D·깃발 프롭, Dublin/London 라벨"),
 ("uk_p066","t=66s","Dublin→Britain 흰 화살표 추가"),
 ("sen_s0crop","House/Senate?ZwZo-3ZLbA4 ≈7s (114s)","북미 위성 + '?' 3개 + 기록사진 카드 슬라이드인"),
 ("sen_s1","≈12s","아카이브 사진 카드 전환(모션블러) 'WHITE HOUSE'"),
 ("sen_s2","≈21s","청사진 그리드 인포그래픽: WHITE HOUSE→CONGRESS 커넥터·브래킷"),
 ("sen_s3","≈32s","브래킷 확대: HOUSE/SENATE 탭, 실루엣 그리드, 435·100, 기울어진 스크립트"),
 ("sen_s4","≈43s","NY 위성 다이브: 선거구 1~26 번호 채색 + 세리프 라벨 + 20,000,000 필"),
 ("sen_s5","≈54s","미국 위성 + 페넌트 깃발 7개 + 실루엣"),
 ("tz_s0","TimeZones?v2SCcxmWckI ≈5s (67s)","시간대 3색 밴드 + 글로우 경계 + 검정 시간 필"),
 ("tz_s1","≈17s","북미 풀아웃 5색 밴드 + 도시 필(Calgary/Destin)"),
 ("tz_s2","≈28s","화이트 타깃 링 + 시간 필"),
 ("tz_s3","≈40s","밴쿠버/시애틀 다이브: 점선 경로+교통 아이콘, 'VAC 1:00 / SEA 4:00' 전광판"),
 ("dingo_s0","DingoFence?iZS0b9U9UPs ≈6s (62s)","아웃백 극접사 + 글로우 펜스 라인 + 블러 자막"),
 ("dingo_s1","≈12s","호주/아시아 광역 + 네온 시안 펜스 + 해저지형 글로우"),
 ("dingo_s2","≈17s","평면 그라데이션 + 구글아이 컷아웃 개그(딩고·캥거루)"),
 ("dingo_s3","≈22s","평면 모래색 지도 + 딩고/양 아이콘 산포"),
 ("nola_s0","NewOrleans?iaeYlPNeZio ≈6s (93s)","다크 위성 + 도시경계 황색 성형 + 대형 흰 라벨"),
 ("nola_s1","≈17s","평면 모래판 + 시안 강 + 3D 바지선 프롭"),
 ("nola_s2","≈28s","세피아 사료지도: 4세력 성형 + 국기 아이콘 + 소형 세리프 라벨"),
 ("asia_s0","AsiaRegions?fkAESEp1ZiA ≈8s (98s)","3개 지역 성형 + 볼드 라벨 + 대각 분할선"),
]
paths={}
for p in glob.glob(F+'/*.png'):
    name=p.split('/')[-1]
    key=name.split('-2026-')[0].replace('.png','')
    paths[key]=p

CW, CH = 246, 300   # cell
pad=8; lab_h=58
cols=4
rowsn=(len(rows)+cols-1)//cols
W=cols*(CW+pad)+pad
H=rowsn*(CH+lab_h+pad)+pad+56
sheet=Image.new('RGB',(W,H),(18,18,20))
d=ImageDraw.Draw(sheet)
fnum=ImageFont.truetype(EN,26)
fs=ImageFont.truetype(KR,13)
fb=ImageFont.truetype(EN,13)
d.text((pad,14),"GeoGlobeTales recent Shorts — captured frames (2026-11-15, browser 720p)",font=fnum,fill=(240,240,240))

for i,(key,when,note) in enumerate(rows):
    r,c=divmod(i,cols)
    x=pad+c*(CW+pad); y=56+pad+r*(CH+lab_h+pad)
    p=paths.get(key)
    if p:
        im=Image.open(p).convert('RGB')
        im.thumbnail((CW-2,CH-2))
        sheet.paste(im,(x+(CW-im.width)//2,y+(CH-im.height)//2))
        d.rectangle([x,y,x+CW-1,y+CH-1],outline=(70,70,75))
    d.text((x,y+CH+2),when,font=fb,fill=(255,214,102))
    # wrap note
    words=note; line=""; k=0
    for ch in words:
        if d.textlength(line+ch,font=fs) > CW-4:
            d.text((x,y+CH+18+k*16),line,font=fs,fill=(225,225,225)); line=ch; k+=1
        else: line+=ch
    if line: d.text((x,y+CH+18+k*16),line,font=fs,fill=(225,225,225))

sheet.save('downloads/ggt_recent_shorts_sheet.png')
print('saved', sheet.size)
