import json,os
P='/workspace/wt-pair1/video/projects/'
N='/workspace/next6/'
neg=" Vertical 9:16, photorealistic, cinematic. No readable text, no logos, no brand names, no identifiable faces."
D=[
dict(slug='app-112',title='이 112 전화, 진짜 경찰인 걸까?',tb='이 112 전화,\n진짜 경찰인 걸까?',credit='금융위원회·금감원 · AI 재현(Grok Imagine)',
src=['금융위원회·금감원 보도자료(추석 전후 보이스피싱 주의): 악성앱 감염 시 사기범이 휴대폰에 마음대로 접근, 의심해 경찰(112)·금감원(1332)에 문의 전화를 걸어도 사기범에 연결. 전원 끄기/비행기모드 후 이동통신사에서 삭제·초기화 — https://www.fsc.go.kr/no010101/87779'],
subs=[("이 112 전화, 진짜 경찰일까",None),("수상해서 직접 {red}112{/red}에 걸었어","수상해서 직접 일일이에 걸었어"),("근데 받은 건 사기범이야",None),("링크 하나에 {red}악성앱{/red}이 깔렸거든",None),("폰을 사기범이 마음대로 써",None),("{red}112{/red}도 {red}1332{/red}도 가로채","일일이도 일삼삼이도 가로채"),("내 손으로 건 전화인데도",None),("그럴 땐 폰부터 {red}꺼{/red}",None),("아니면 {red}비행기모드{/red}",None),("통신사 매장에서 앱 지워",None),("확인은 다른 전화로 해",None),("다시 봐도, 진짜 경찰일까",None)],
desc="직접 건 112도 사기범이 받을 수 있어요.\n휴대폰에 악성앱이 깔리면 경찰(112)이나 금감원(1332)에 건 전화도 사기범에게 연결될 수 있어요. 의심되면 휴대폰을 끄거나 비행기모드로 바꾸고 통신사 매장에서 앱을 지우세요.\n\n출처 금융위원회·금융감독원",
tags=['shorts','보이스피싱','악성앱','사기예방','스미싱'],
pr=["A hand holding a smartphone in a dim room; in the first second the screen lights up with an incoming call glow and the phone vibrates, camera pushes in slowly. Screen shows only abstract shapes, no numbers.",
"Macro shot inside a smartphone: glowing data streams suddenly turn red and a dark shadowy silhouette slips through the circuitry, rerouting a beam of light that was heading outward. Tense, fast motion from the first frame.",
"A hand presses the side button and the smartphone screen fades to black; the room's cold blue light turns warm as the phone is set face-down on a wooden table. Calm relief, gentle camera pull-back."]),
dict(slug='refund-sms',title='이 보상금 문자, 진짜 받을 돈인 걸까?',tb='이 보상금 문자,\n진짜 받을 돈인 걸까?',credit='금융위원회 · AI 재현(Grok Imagine)',
src=['금융위원회 2026-10-06 보도자료: 금융권 개인정보 유출 2차 피해 주의, 소비자경보 주의, 10/6부터 한 달 특별대응기간. 금융회사·당국은 전화·문자로 비밀번호·인증번호 요구, 피해보상 명목 이체 요구 안 함. 대출 선입금·앱 설치 요구 없음 — https://www.fsc.go.kr/no010101/87882','KISA 보호나라 피해보상금 사칭 피싱 주의 권고(보안뉴스) — https://www.boannews.com/news/articleView.html?idxno=146240'],
subs=[("이 보상금 문자, 받을 돈일까",None),("개인정보 유출 {red}피해보상금{/red}",None),("링크 눌러서 신청하래",None),("근데 이거 {red}사기{/red}야",None),("유출 소식을 노린 문자거든",None),("금융당국이 {red}소비자경보{/red} 냈어",None),("금융사는 문자로 링크 안 보내",None),("{red}선입금{/red}도 요구 안 해",None),("앱 깔라는 것도 {red}사기{/red}야",None),("확인은 공식 앱이나 대표번호로",None),("링크는 누르지 말고 지워",None),("다시 봐도, 받을 돈일까",None)],
desc="보상금 준다는 문자, 그 링크가 함정이에요.\n최근 금융권 개인정보 유출을 노린 '피해보상금·특별대출' 문자에 금융당국이 소비자경보 '주의'를 냈어요. 금융회사와 당국은 문자로 링크·선입금·앱 설치를 요구하지 않아요.\n\n출처 금융위원회·한국인터넷진흥원",
tags=['shorts','스미싱','개인정보유출','보상금사기','사기예방'],
pr=["Close-up of a smartphone on a bedside table at night; in the first second a notification bubble with a glowing golden coin icon pops up and the screen brightens the room. No text.",
"The golden coin icon on a phone screen zooms toward camera and cracks apart, revealing a dark hook and tangled red wires behind it; shards fly outward in slow motion.",
"A hand swipes the notification away; the phone screen dims to calm blue and the hand sets it down beside a cup of tea, camera drifts back. Peaceful mood."]),
dict(slug='parcel-sms',title='이 택배 문자, 진짜 택배사인 걸까?',tb='이 택배 문자,\n진짜 택배사인 걸까?',credit='금융위원회·정책브리핑 · AI 재현(Grok Imagine)',
src=['금융위원회 보도자료: 택배 주소지 오류·배송불가 등 문자 URL 클릭 시 악성앱 설치, 개인정보·금융정보 탈취. 공식 홈페이지·앱·대표번호로 확인 — https://www.fsc.go.kr/no010101/87779','정책브리핑: 택배사 사칭 문자 예시(배송주소 불일치로 배송 취소 등), 운송장 번호로 공식 앱 확인 — https://www.korea.kr/news/policyNewsView.do?newsId=148971632'],
subs=[("이 택배 문자, 진짜 택배사일까",None),("주소가 틀려서 {red}배송 취소{/red}래",None),("링크 눌러서 고치래",None),("마침 기다리던 택배도 있어",None),("근데 이거 {red}스미싱{/red}이야",None),("링크 누르면 {red}악성앱{/red}이 깔려",None),("개인정보랑 금융정보가 털려",None),("택배가 많은 때를 노려",None),("문자 속 링크는 {red}누르지 마{/red}",None),("운송장 번호로 공식 앱에서 봐",None),("모르는 앱 설치는 막아 둬",None),("다시 봐도, 진짜 택배사일까",None)],
desc="주소 고치라는 택배 문자, 누르면 안 돼요.\n'배송 주소 불일치', '배송 불가' 문자 속 링크를 누르면 악성앱이 깔려 개인정보와 금융정보가 털릴 수 있어요. 배송 조회는 운송장 번호로 택배사 공식 앱에서 하세요.\n\n출처 금융위원회·금융감독원",
tags=['shorts','택배문자','스미싱','사기예방','악성앱'],
pr=["A cardboard parcel box slides across a doorstep floor in the first second while a smartphone beside it lights up with a notification glow. Warm hallway light, no text, no logos.",
"A finger hovers over a glowing link button on a phone screen; as it taps, dark tendrils spread from the screen across the phone and toward a floating wallet and ID card icon. Fast, ominous motion.",
"The finger stops just before touching the screen, pulls back, and the hand instead opens the cardboard box calmly; camera rises gently. Relief, soft daylight."]),
dict(slug='mat-fold',title='이 전기장판, 접어 두면 괜찮은 걸까?',tb='이 전기장판,\n접어 두면 괜찮은 걸까?',credit='국가기술표준원·한국소비자원 · AI 재현(Grok Imagine)',
src=['국가기술표준원·한국소비자원 2023-11-07 보도자료 「전기매트류 화재사고 소비자 안전주의보」: 화재 2020 242건, 2021 179건, 2022 242건, 2023.10 177건(소방청 국가화재정보). 라텍스 매트리스 위 사용, 장기간 접어서 보관해 열선 접힘 부위 손상이 주요 원인 — https://kats.go.kr/content.do?cmsid=240&mode=view&page=1','정책브리핑 같은 내용 — https://www.korea.kr/news/policyNewsView.do?newsId=148922343','주의: 최신 통계는 2023년 10월까지. 2024~2026 수치는 미확인.'],
subs=[("이 전기장판, 접어 둬도 될까",None),("작년에 접어서 넣어 둔 거",None),("꺼내서 바로 깔았어",None),("근데 접힌 자리가 {red}위험{/red}해",None),("속 {red}열선{/red}이 꺾여서 상하거든",None),("전기매트 화재 한 해 {red}242건{/red}","전기매트 화재 한 해 이백사십이 건"),("또 하나는 {red}라텍스{/red} 위",None),("열이 빠지질 못해",None),("보관할 땐 접지 말고 {red}말아{/red}",None),("라텍스 위엔 깔지 마",None),("{red}KC{/red} 인증도 확인해","케이씨 인증도 확인해"),("다시 봐도, 접어 둬도 될까",None)],
desc="접어 둔 전기장판, 그 접힌 자리가 문제예요.\n전기매트 화재는 2020년과 2022년에 각각 242건이었어요. 오래 접어 보관해 열선이 상하거나 라텍스 매트리스 위에서 쓴 게 주요 원인이에요. 보관은 말아서, 라텍스 위에선 쓰지 마세요.\n\n출처 국가기술표준원·한국소비자원",
tags=['shorts','전기장판','화재예방','겨울철안전','생활안전'],
pr=["Hands pull a tightly folded electric heating blanket out of a closet in the first second, dust drifting in a beam of light; camera follows as it unfolds. Cozy bedroom, no text, no logos.",
"X-ray style cutaway of the blanket: thin heating wires inside glow orange, and at the sharp fold line one wire kinks and flares bright red with tiny sparks. Dramatic slow push-in.",
"Hands calmly roll the heating blanket into a loose cylinder and place it on a shelf; warm, safe lighting, gentle camera pull-back."]),
dict(slug='egg-shell',title='이 달걀, 껍데기만 만졌는데 괜찮은 걸까?',tb='이 달걀,\n껍데기만 만졌는데 괜찮은 걸까?',credit='질병관리청·식약처 · AI 재현(Grok Imagine)',
src=['질병관리청 감염병 표본감시(10/8 주간소식지): 40주(9/27~10/3) 살모넬라균 감염증 275명, 전주 142명 대비 93.7% 증가, 1~40주 누적 4,028명(전년 3,414명, 18%↑), 추석 이후 크게 증가 — 머니투데이 https://www.mt.co.kr/thebio/2026/10/12/2026101208380281251','디지털데일리: 세균성 장관감염증 중 살모넬라 비중 55%, 식약처는 교차오염·상온 방치를 주요 위험요인으로 — https://www.ddaily.co.kr/page/view/2026101211345492279','주의: 질병청 원문 주간소식지 URL은 직접 열어보지 않음(보도 2건으로 교차확인).'],
subs=[("이 달걀, 만지기만 했는데",None),("껍데기 깨고 손은 그냥 뒀어",None),("그 손으로 샐러드를 만졌어",None),("여기서 {red}살모넬라{/red}가 옮겨가",None),("추석 지나고 한 주 만에",None),("환자가 {red}93.7%{/red} 늘었어","환자가 구십삼 점 칠 퍼센트 늘었어"),("손이랑 도마로 번지는 거야",None),("달걀 만지면 손부터 {red}씻어{/red}",None),("날재료 도마는 따로 써",None),("익힌 음식은 상온에 오래 두지 마",None),("달걀은 충분히 익혀",None),("다시 봐도, 만지기만 했을까",None)],
desc="달걀 만진 손, 그대로 샐러드 만지면 안 돼요.\n추석 이후 살모넬라균 감염증 환자가 한 주 만에 93.7% 늘었어요. 달걀 껍데기를 만진 손이나 씻지 않은 도마로 균이 옮겨갈 수 있어요. 손을 씻고 도마는 따로 쓰세요.\n\n출처 질병관리청·식품의약품안전처",
tags=['shorts','살모넬라','식중독','달걀','생활안전'],
pr=["A hand cracks an egg on the rim of a bowl in the first second, yolk dropping in slow motion in a bright home kitchen. Only hands visible, no text, no logos.",
"Stylized glowing green specks spread from the eggshell to the fingertips, then onto a cutting board and fresh salad leaves as the hand moves, tracing the path in slow motion.",
"Hands wash under running water with soap foam; the green specks rinse away, and a second clean cutting board slides into frame. Fresh, bright, reassuring."]),
dict(slug='flu-insure',title='이 독감 증상, 검사부터 해야 하는 걸까?',tb='이 독감 증상,\n검사부터 해야 하는 걸까?',credit='질병관리청 · AI 재현(Grok Imagine)',
src=['질병관리청: 2026-2027절기 인플루엔자 유행주의보 9/11 0시 발령, 예년보다 이른 유행. 발령 시 고위험군(소아, 임신부, 65세 이상, 면역저하자, 대사장애, 심장·폐·간·혈액·신경계 질환 등)은 의심 증상만으로 항바이러스제 처방 시 건강보험 요양급여 적용. 의사환자 기준 38℃ 이상 발열 + 기침 또는 인후통 — https://www.korea.kr/news/policyNewsView.do?newsId=148971832 / https://www.kdca.go.kr/bbs/kdca/42/309662/download.do','주의: "검사 없이"라는 표현 대신 공식 문구인 "의심 증상만으로"를 사용. 처방 여부는 의사 판단.'],
subs=[("이 독감 증상, 검사부터 할까",None),("열이 {red}38도{/red}에 기침까지","열이 삼십팔 도에 기침까지"),("검사 결과 나와야 약 주는 줄",None),("근데 올해는 좀 달라",None),("독감 {red}유행주의보{/red}가 일찍 떴어",None),("{red}9월 11일{/red}부터야","구월 십일일부터야"),("고위험군은 {red}의심 증상만으로{/red}",None),("항바이러스제에 {red}건강보험{/red} 적용",None),("어린이, 임신부, 65세 이상","어린이, 임신부, 육십오 세 이상"),("만성질환 있는 사람도 포함이야",None),("증상 있으면 바로 병원 가",None),("다시 봐도, 검사부터 할까",None)],
desc="독감 고위험군은 의심 증상만으로도 보험이 돼요.\n올해 인플루엔자 유행주의보가 9월 11일 예년보다 일찍 발령됐어요. 어린이·임신부·65세 이상 등 고위험군은 의심 증상만으로 항바이러스제를 처방받아도 건강보험이 적용돼요.\n\n출처 질병관리청",
tags=['shorts','독감','인플루엔자','유행주의보','건강정보'],
pr=["A digital thermometer's display glow climbs and flashes red in the first second as a hand pulls it away; blurred cozy bedroom with a blanket in the background. No readable numbers or text.",
"Animated microscopic view: flu virus particles drift and multiply, then a wave of blue medicine molecules sweeps through and stops them. Fluid, fast motion from the first frame.",
"A hand receives a small white paper medicine pouch across a pharmacy counter (only hands visible); warm light, camera pulls back gently. No text, no logos."]),
]
allp=[]
for d in D:
  s=d['slug'];p=P+s+'/';os.makedirs(p,exist_ok=True)
  subs=[];t=0.0
  for txt,say in d['subs']:
    e={"start":round(t,1),"end":round(t+2.4,1),"text":txt}
    if say:e["say"]=say
    subs.append(e);t+=2.4
  json.dump(subs,open(p+s+'.subs.json','w'),ensure_ascii=False,indent=1)
  json.dump({"kind":"clip","slug":s,"title":d['title'],"source":f"../../refs/{s}/{s}-work.mp4","segment":{"start":0,"end":29.0},"layout":"letterbox","look":"r3c1","titleBar":{"title":d['tb']},"audio":"source","subtitles":s+".subs.json","subtitleTimebase":"clip","credit":{"text":d['credit'],"position":"bottom-right"},"style":{"marginBottom":540},
   "upload":{"title":d['title'],"description":d['desc']+"\n\n"+" ".join('#'+x for x in d['tags']),"tags":d['tags'],"category":"Education","madeForKids":False,"visibility":"private"},
   "audioNote":"Planned: Supertonic M1 narration over self-made tense bed (make_mood.py --mood tense, 0.55), ducked. Source = 3 stitched Grok Imagine 10s clips (prompts in /workspace/next6/prompts.json). generate-source.sh not yet written.","letterbox":{"grayscale":False}},open(p+s+'.clip.json','w'),ensure_ascii=False,indent=2)
  open(p+'SOURCES.md','w').write(f"# {s} — 출처와 권리\n\nnext6 묶음.\n\n## 사실\n"+"\n".join('- '+x for x in d['src'])+"\n\n## 화면\n- Grok Imagine AI 영상 3클립(9:16, 10초). 실존 인물 얼굴·로고·글자 없음. 'AI 재현' 표시, Studio 변경·합성 콘텐츠 '예'.\n\n## 소리\n- Supertonic M1 + FlipCut 자체 제작 tense 배경음.\n")
  open(p+'PLAN.md','w').write(f"# {s} — {d['tb'].replace(chr(10),' / ')}\n\nnext6 묶음, Grok Imagine 영상 3클립(각 10초) 이어붙임 → 29초.\n\n## 나레이션\n"+"\n".join(f"- {e['text']}" for e in subs)+"\n\n## 클립\n"+"\n".join(f"{i+1}. {x}" for i,x in enumerate(d['pr']))+"\n")
  for i,x in enumerate(d['pr']):allp.append({"slug":s,"clip":i+1,"prompt":x+neg})
json.dump(allp,open(N+'prompts.json','w'),ensure_ascii=False,indent=1)
print(len(allp))
