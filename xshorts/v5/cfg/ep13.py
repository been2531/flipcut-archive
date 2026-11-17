E="/workspace/xshorts/v5/ev/"
HEAD=("Regna AI, 처음엔 온다스 100%","이 연결, 팔란티어 지분일까?")
GAP=0.3; HOLD=1.0
LINES=["같이 일한다고 [[지분]]이 생기진 않아요","2026년 3월, 온다스는 팔란티어와 [[3자 제휴]]를 맺었어요","10월엔 팔란티어 AIP 위에 [[Regna AI]]를 세웠어요",
 "그럼 팔란티어 회사일까요?","공시엔 처음엔 [[온다스 100%]] 소유라고 적혀 있어요","[[처음엔]] 100%, 앞으로도 그럴까요?"]
M="출처: Ondas 8-K (2026.3.12)"
R="출처: Ondas 8-K Ex.99.2 주주 서한 (2026.10.12)"
BEATS=[
 dict(lines=(0,0),kind="card",top="같이 일한다고",main="지분이 생길까?",slot=1,dark=0.6),
 dict(lines=(1,1),kind="evid",img=E+"ep13_mar.png",title="Ondas 8-K (2026.3.12)",msg="팔란티어 · 온다스 · World View 3자 제휴",src=M),
 dict(lines=(2,2),kind="evid",img=E+"ep13_aip.png",title="Ondas 주주 서한 (2026.10.12)",msg="Regna AI · 팔란티어 AIP 기반",src=R),
 dict(lines=(3,3),kind="card",top="그럼",main="팔란티어 회사?",slot=3,dark=0.6),
 dict(lines=(4,4),kind="evid",img=E+"ep13_own.png",title="Ondas 주주 서한 (2026.10.12)",msg="처음엔 온다스 100% 소유",src=R),
 dict(lines=(5,5),kind="card",top="처음엔 100%",main="앞으로도?",slot=5,dark=0.6),
]
