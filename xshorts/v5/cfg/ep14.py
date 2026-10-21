E="/workspace/xshorts/v5/ev/"
HEAD=("캐리스 적자 7,179만 → 64만","이 성장, 누가 먼저 흑자일까?")
GAP=0.3; HOLD=1.0
LINES=["분기 적자가 [[64만 달러]]까지 줄었어요","캐리스 2분기, 매출은 [[45%]] 늘었고요","클라우드플레어는 매출 [[36%]] 성장",
 "그런데 영업손실은 [[2억 570만 달러]]로 커졌어요","템퍼스는 매출 [[22%]], 영업손실은 7,591만 달러","같은 성장주라도 손익 방향은 [[제각각]]이에요",
 "다음 분기, 누가 먼저 [[흑자]]일까요?"]
A="출처: Caris Life Sciences 10-Q (2026.6.30 분기)"
N="출처: Cloudflare 10-Q (2026.6.30 분기)"
T="출처: Tempus AI 10-Q (2026.6.30 분기)"
BEATS=[
 dict(lines=(0,0),kind="stat",top="캐리스 2분기 순손실",main="64만 달러",rows=["7,179만 → 64만 달러","2025 2Q → 2026 2Q"],src=A),
 dict(lines=(1,1),kind="evid",img=E+"ep14_cai.png",labels=["매출","순손실"],title="Caris 10-Q · 2026 2Q · 2025 2Q (천 달러)",msg="매출 1억 8,140만 → 2억 6,371만 달러",src=A),
 dict(lines=(2,2),kind="evid",img=E+"ep14_net.png",labels=["매출","영업손실"],title="Cloudflare 10-Q · 2026 2Q · 2025 2Q (천 달러)",msg="매출 5억 1,232만 → 6억 9,606만 달러",src=N),
 dict(lines=(3,3),kind="bars",title="클라우드플레어 2분기 영업손실",items=[("2025 2Q","6,726만",67.26),("2026 2Q","2억 570만",205.7)],src=N),
 dict(lines=(4,4),kind="evid",img=E+"ep14_tem.png",labels=["매출","영업손실"],title="Tempus 10-Q · 2026 2Q · 2025 2Q (천 달러)",msg="매출 +22% · 영업손실 7,591만 달러",src=T),
 dict(lines=(5,5),kind="bars",title="2분기 매출 성장률 (전년 대비)",items=[("템퍼스","+22%",21.6),("클라우드플레어","+36%",35.9),("캐리스","+45%",45.4)],src="출처: Caris · Cloudflare · Tempus 각 10-Q (2026.6.30 분기)"),
 dict(lines=(6,6),kind="card",top="다음 분기",main="누가 먼저 흑자?",slot=6,dark=0.6),
]
