import json,os
T=[0,2.2,4.2,6.3,8.4,10.5,12.6,14.7,16.8]
STYLE=("Vertical 9:16, 3D Pixar-style render. {CHAR}, big round cartoon eyes and mouth, white gloved hands, white sneakers. "
 "{ACTION}, expression: {EMO}. Setting: {SET}, warm orange lamp + cool blue rim light, shallow depth of field. "
 "Character centered in the upper-middle of the frame; bottom area: dark navy floor/desk, plain, not red. "
 "No text, no letters, no numbers, no logos, no brand marks, no labels, no readable screen UI.")
EP=[
 dict(slug='hotpack-sleep',slot='2026-10-20 12:00 KST',title='이 핫팩, 붙이고 자도 괜찮은 걸까?',bgm='Sneaky Business',
  char='A cartoon disposable hot pack character (plain white rectangular pouch, soft quilted texture, faint orange inner glow, NO printed text or logo)',
  set='dark bedroom at night, rumpled blanket',
  src=['한국소비자원 소비자안전주의보 「핫팩 사용 시 저온화상 주의」 (CISS 2015–2018.6 핫팩 위해 226건, 화상 197건, 2·3도 92.2%, 최고 70℃·40–70℃ 장시간): https://www.kca.go.kr/home/sub.do?menukey=4006&mode=view&no=1002740937',
       '소비자24 피해주의보 「핫팩 사용 시 저온화상 주의해야」 (직접 피부 부착 금지·침구 안 주의·장시간 한 부위 금지·전기매트와 함께 사용 금지): https://www.consumer.go.kr/user/ftc/consumer/cnsmrBBS/740/selectInfoCDMGCSLCDetail.do?cntntsId=00000347&infoId=01034764'],
  lines=[('따뜻할 뿐인데, [[화상]]이라고?',None,'VISUAL TWIST: the hot pack lies cozily on a sleeping person\'s bare calf under a blanket; seen closer, the skin under it glows angry red-orange in a perfect rectangle (heat-map style glow, no wound, no blood)','shocked, wide eyes'),
   ('나 핫팩, 최고 [[70도]]','나 핫팩, 최고 칠십 도','the hot pack stands on the bed, orange heat waves rising high above it like a flame aura','proud but nervous'),
   ('뜨거운 줄 [[모르고]] 데어',None,'a sleeping person\'s blurred arm rests on the hot pack; the hot pack waves its hands trying to wake them','alarmed'),
   ('이게 [[저온화상]]이야',None,'the hot pack points at a glowing red rectangular imprint on a pillow (no skin), magnified by a soft glow ring','serious'),
   ('화상 열에 아홉은 [[2·3도]]','화상 열에 아홉은 이도, 삼도','the hot pack holds up a large red warning triangle sign (no symbols inside)','grim'),
   ('[[맨살]]에 바로 붙이지 마',None,'the hot pack crosses its arms in an X in front of a bare forearm','firm, stern'),
   ('붙이고 [[자면]] 안 돼',None,'the hot pack pulls itself out from under a blanket next to a sleeping pillow','worried'),
   ('[[전기장판]]이랑 같이 쓰지 마',None,'the hot pack backs away from a glowing electric heating pad on the bed','scared'),
   ('한 곳에 [[오래]] 두지 마',None,'the hot pack moves itself to a jacket pocket on top of clothing, giving a thumbs-up','relieved, smiling')],
  comment='핫팩, 붙이고 주무신 적 있어요? 다음 날 빨갛게 된 적은요?'),
 dict(slug='multitap-heater',slot='2026-10-21 12:00 KST',title='이 멀티탭, 히터 꽂아도 괜찮은 걸까?',bgm='Sneaky Business',
  char='A cartoon power strip character shaped like a friendly octopus (white plastic body, its tentacles are electric cords ending in plain plugs, NO logos)',
  set='dark living room at night, wooden floor',
  src=['국가기술표준원·국립소방연구원·한국소비자원 소비자안전주의보 (2025.09.04, 정책브리핑): 멀티탭·콘센트·플러그 사고 5년(2020–2024) 387건, 화상 48.3%, 멀티탭에 멀티탭 연결 금지, 소비전력 확인·정격용량 초과 금지, 온열기는 벽면 전용·단독 콘센트: https://www.korea.kr/news/policyNewsView.do?newsId=148948664',
       '소방청 보도자료 (같은 주의보): https://www.nfa.go.kr/nfa/news/pressrelease/press/?boardId=bbs_0000000000000010&cntId=2666&mode=view',
       '행정안전부·소방청 국가화재정보시스템 (정책브리핑 2023): 전열기 화재 2018–2022 2,390건, 12·1월 42%, 자리 비울 때·사용 후 전원 끄기: https://www.korea.kr/news/policyNewsView.do?newsId=148923306'],
  lines=[('이 문어, 사실 [[멀티탭]]?',None,'VISUAL TWIST: at first glance a cute octopus in dim light; its eight tentacles are clearly electric cords plugged into heaters, a kettle and a hair dryer around it','sly grin, then surprised'),
   ('다리마다 [[히터]]까지 꽂았어',None,'every tentacle plug is in use, a glowing electric heater pulls hard on one tentacle','strained'),
   ('용량 넘으면 [[과열]]돼',None,'the octopus power strip body glows orange-hot, faint smoke wisps rising (no flames)','panicking, sweating'),
   ('멀티탭 사고 [[387건]]','멀티탭 사고 삼백팔십칠 건','the octopus stands in front of a tall pile of melted, blackened plugs','sad'),
   ('다친 사람 절반은 [[화상]]',None,'the octopus holds a first-aid kit (plain white box, no cross symbol in red)','worried'),
   ('멀티탭에 멀티탭 [[연결 금지]]',None,'one octopus power strip plugged into another smaller octopus power strip, both shaking their heads','stern'),
   ('히터는 [[벽 콘센트]]에 혼자',None,'a heater plugged alone directly into a wall outlet, the octopus pointing at it approvingly','calm, approving'),
   ('[[소비전력]] 먼저 확인해',None,'the octopus inspects the back of a heater with a magnifying glass (no readable label)','focused'),
   ('자리 비우면 [[전원]] 꺼',None,'the octopus pulls out its own plug near a door as someone leaves','relieved, waving')],
  comment='집에 멀티탭에 멀티탭 꽂아 쓰는 곳 있어요? 히터는 어디에 꽂으세요?'),
 dict(slug='humid-mist',slot='2026-10-22 12:00 KST',title='이 가습기, 물만 채워 써도 괜찮은 걸까?',bgm='Sneaky Business',
  char='A cartoon ultrasonic humidifier character (rounded white tank body with a mist nozzle on top, NO logos)',
  set='dark bedroom at night, bedside table',
  src=['질병관리청 「레지오넬라증 Q&A」 (정책브리핑): 가습기 매일 물 교체, 청소 후 완전히 건조된 상태로 사용: https://www.korea.kr/news/policyNewsView.do?newsId=148918621',
       '보건복지부·질병관리본부 가습기 세척요령 (정책브리핑 2011.11.04): 하루 지난 물 교체, 물통·진동자 이틀마다, 주 1회 중성세제, 3회 이상 헹굼, 락스·비누 금지, 가습기살균제 사용 금지 권고: https://www.korea.kr/news/healthView.do?newsId=148721624',
       '질병관리청 국가건강정보포털 「겨울철 한파대비 건강수칙」: 실내습도 40–50%: https://health.kdca.go.kr/healthinfo/biz/health/gnrlzHealthInfo/gnrlzHealthInfo/gnrlzHealthInfoView.do?cntnts_sn=2048'],
  lines=[('이 하얀 김, [[깨끗한]] 걸까?',None,'VISUAL TWIST: soft white mist billows from the humidifier like a clean cloud, but inside the mist tiny glowing green germ blobs float','proud at first, then noticing the germs, startled'),
   ('고인 물엔 [[세균]]이 자라',None,'cutaway of the humidifier tank showing murky water with glowing green germ blobs multiplying','disgusted'),
   ('하루 지난 물도 [[버려]]',None,'the humidifier pours old water from its tank into a sink','determined'),
   ('물은 [[매일]] 새로',None,'the humidifier fills its tank with fresh sparkling clear water from a tap','happy'),
   ('물통·진동자 [[이틀]]마다 닦아',None,'the humidifier wipes its inner parts with a soft sponge','focused'),
   ('주 1회 [[중성세제]]로 씻어','일주일에 한 번 중성세제로 씻어','the humidifier holds a plain unlabeled detergent bottle, soap bubbles around','cheerful'),
   ('[[세 번]] 넘게 헹궈',None,'the humidifier rinses its tank under running water, three water splashes','careful'),
   ('물에 [[살균제]] 넣지 마',None,'the humidifier pushes away a plain unlabeled chemical bottle','alarmed, firm'),
   ('습도는 [[40~50%]]면 충분','습도는 사십에서 오십 퍼센트면 충분','the humidifier rests beside a plain round hygrometer dial with no numbers, gentle thin mist','relaxed, smiling')],
  comment='가습기 물, 매일 갈아 주세요? 아니면 채워서 계속 쓰세요?'),
 dict(slug='drink-warm',slot='2026-10-22 18:00 KST',title='이 술 한 잔, 몸 녹여 주는 걸까?',bgm='Sneaky Business',
  char='A cartoon small clear shot-glass character filled with clear liquid (plain glass, NO label, NO bottle, NO brand)',
  set='snowy street at night, outdoor table under a warm street lamp',
  src=['질병관리청 국가건강정보포털 「저체온증」: 체온 35℃ 미만, 음주 시 말초혈관 확장으로 열손실 증가: https://health.kdca.go.kr/healthinfo/biz/health/gnrlzHealthInfo/gnrlzHealthInfo/gnrlzHealthInfoView.do?cntnts_sn=3690',
       '질병관리청 「한랭질환 응급실감시체계」 자료 (2026.2): 전년도 한랭질환자 21.3%가 음주 상태, 체온 저하 인지 못함: https://www.kdca.go.kr/bbs/kdca/42/305343/download.do',
       '질병관리청 「겨울철 저체온증 예방요령」: 따뜻한 물·단 음료, 술·카페인 피하기, 모자·목도리: https://health.kdca.go.kr/healthinfo/biz/health/gnrlzHealthInfo/gnrlzHealthInfo/gnrlzHealthInfoView.do?cntnts_sn=2049'],
  lines=[('이 한 잔, 몸을 [[데워]] 줄까?',None,'VISUAL TWIST: the shot glass glows warm orange like a tiny heater in the snow, but the person-shaped silhouette holding it is covered in blue frost crystals spreading from the fingertips','smug, then shocked'),
   ('마시면 [[후끈]]하지?',None,'the shot glass fans itself, cheeks flushed red-orange','tipsy grin'),
   ('사실은 열이 [[빠져나가]]',None,'orange heat wisps escaping from a blurred person\'s hands into the cold night air, the glass watching','worried'),
   ('추운 줄도 [[모르게]] 돼',None,'the shot glass sits dozing in the snow while snowflakes pile on it','drowsy, unaware'),
   ('환자 5명 중 1명은 [[음주]]','환자 다섯 중 하나는 음주','five plain hospital beds in a row in a dim ER, one with a tiny shot glass beside it','grim'),
   ('[[35도]] 아래면 저체온증','삼십오 도 아래면 저체온증','the shot glass beside a plain thermometer with a blue cold glow (no numbers)','alarmed'),
   ('추운 날엔 [[따뜻한 물]]',None,'the shot glass hands over a steaming mug of warm water','kind'),
   ('[[모자·목도리]]로 열 지켜',None,'the shot glass wraps a tiny knitted scarf and hat on itself','cozy'),
   ('떨리고 흐려지면 [[119]]','떨리고 정신이 흐려지면 일일구','the shot glass holds up a phone with a glowing call screen (no readable numbers), ambulance lights in the distance','urgent')],
  comment='추운 날 술 마시면 몸이 따뜻해진다고 생각하셨어요?'),
 dict(slug='oyster-raw',slot='2026-10-23 12:00 KST',title='이 굴, 생으로 먹어도 괜찮은 걸까?',bgm='Sneaky Business',
  char='A cartoon oyster character (rough grey shell, opened slightly like a mouth, NO logos)',
  set='dark kitchen counter at night',
  src=['식품의약품안전처 「겨울철 노로바이러스 주의…가열조리용 굴은 반드시 익혀야」 (정책브리핑): 노로 감염 주요 원인 익히지 않은 어패류, 가열조리용·익혀 먹는 표시 → 중심 85℃ 1분 이상: https://www.korea.kr/news/policyNewsView.do?newsId=148936609',
       '식품의약품안전처 (정책브리핑 2024.02.02): 노로바이러스 11월~4월 주로 발생, 비누로 30초 이상 손씻기, 의심 증상 시 조리 금지: https://www.korea.kr/news/policyNewsView.do?newsId=148925536',
       '식약처 카드뉴스 「겨울철 굴, 안전하게 먹는 법」: 굴국밥·굴전 등 가열 조리 권장: https://www.korea.kr/news/policyNewsView.do?newsId=148939513'],
  lines=[('이 굴 속 진주, [[진주]] 맞아?',None,'VISUAL TWIST: an opened oyster reveals a glowing pearl, but close up the pearl is a spiky glowing green virus-like sphere','proudly showing it, then horrified'),
   ('겨울엔 [[노로바이러스]] 조심',None,'the oyster shivers on crushed ice while small glowing green virus spheres float around','scared'),
   ('[[익히지 않은]] 굴이 주원인',None,'a raw oyster plate on the counter with a soft green glow over it, the oyster character pointing at it','serious'),
   ('[[11월~4월]]에 주로 돌아','십일월부터 사월까지 주로 돌아','the oyster flips through a plain wall calendar with snowflake pictures (no numbers)','worried'),
   ('포장에 [[가열조리용]] 보이면',None,'the oyster inspects a plain plastic oyster package with a blank sticker using a magnifier (no readable text)','focused'),
   ('속까지 [[85도]] 1분 이상','속까지 팔십오 도, 일 분 이상','the oyster stands next to a bubbling pot on a stove, steam rising, a plain kitchen timer','determined'),
   ('굴국밥·[[굴전]]이 안전해',None,'the oyster presents a steaming bowl of oyster rice soup and a plate of golden oyster pancakes','happy'),
   ('손은 비누로 [[30초]]','손은 비누로 삼십 초','the oyster washes its little gloved hands with soap foam at a sink','cheerful'),
   ('토하고 설사하면 [[조리 금지]]',None,'the oyster blocks a stove with its arms, a queasy blurred person in the background holding their stomach','firm')],
  comment='굴은 생굴파세요, 익혀 드세요?'),
]
plan=['# 2026-10-17 신규 5편 (생활·계절, 규칙 A 오프닝)','','| 슬롯 | slug | 제목 | BGM |','|---|---|---|---|']
for e in EP:
    d=e['slug'];os.makedirs(d,exist_ok=True)
    v=[]
    for i,(t,say,act,emo) in enumerate(e['lines']):
        c={'start':T[i],'end':(T[i+1] if i<8 else 19.0),'text':t}
        if say:c['say']=say
        v.append(c)
    json.dump(v,open(f'{d}/{d}-tall.voice.json','w'),ensure_ascii=False,indent=1)
    pre=d[:2].upper()
    md=[f'# {e["title"]} — Seedream 4.5 image requests ({d})','',f'Slot: {e["slot"]} · Higgsfield Seedream 4.5, **Unlimited ON (check before EVERY generation)**, 9:16, 1 image each, credits 0.',
        f'Save as /workspace/next6/new3/img/{d}/{pre}0.png … {pre}8.png. Generate {pre}0 first, then attach {pre}0 as reference for {pre}1–{pre}8 to lock the character.',
        'Rule A: S0 is the visual twist — it must read in 0.5s without text (what you think it is vs what it is).','']
    for i,(t,say,act,emo) in enumerate(e['lines']):
        md+=[f'## {pre}{i} — line {T[i]}s: {t.replace("[[","").replace("]]","")}','```',STYLE.format(CHAR=('The SAME character as the attached reference: ' if i else '')+e['char'],ACTION=act[0].upper()+act[1:],EMO=emo,SET=e['set']),'```','']
    md+=['CTA (19–21s, silent): reuse S8 darkened (build does this).']
    open(f'{d}/image_requests.md','w').write('\n'.join(md))
    sc=[f'# {e["title"]}',f'Slot {e["slot"]} · 21s tall talking-object · Supertonic M1 · BGM {e["bgm"]} −20 dB · CTA 19–21s silent','','| t | 대사 (빨강=[[ ]]) | 장면 |','|---|---|---|']
    for i,(t,say,act,emo) in enumerate(e['lines']): sc.append(f'| {T[i]} | {t} | {pre}{i}: {act} |')
    sc+=['| 19.0 | (CTA, 무음) | S8 dark |','','## 출처 (공식)']+['- '+s for s in e['src']]+['',f'## 질문 댓글','- '+e['comment']]
    open(f'{d}/SCRIPT.md','w').write('\n'.join(sc))
    plan.append(f'| {e["slot"]} | {d} | {e["title"]} | {e["bgm"]} |')
plan+=['','중복 확인: 기존 FlipCut 제목·projects 전체에 핫팩·멀티탭·가습기·술/저체온·굴/노로 없음 (전기장판=접어 보관 화재, 텐트 난로=일산화탄소와 겹치지 않음).',
 '각 폴더: SCRIPT.md (대사·장면·출처·댓글), <slug>-tall.voice.json (TTS용), image_requests.md (Seedream 4.5 프롬프트 9장).']
open('PLAN.md','w').write('\n'.join(plan));print('ok')
