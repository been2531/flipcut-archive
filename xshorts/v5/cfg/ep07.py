E="/workspace/xshorts/v5/ev/"
HEAD=("매출 ×13.4 · ×7.6 · +24%","빨리 크면, 이익도 따라올까?")
GAP=0.3; HOLD=1.0
LINES=["같은 분기, 매출 성장이 [[이렇게]] 달라요","온다스 [[13.4배]], 파이어플라이 [[7.6배]]","유니티는 [[24%]]예요",
 "그런데 파이어플라이 영업손실은 [[9,520만 달러]]로 커졌어요","유니티는 영업손실을 [[3,222만 달러]]로 줄였어요",
 "빨리 크는 회사와 손실을 줄이는 회사","어느 쪽이 먼저 [[이익]]을 낼까요?"]
F="출처: Firefly Aerospace 10-Q (2026.6.30 분기)"
U="출처: Unity Software 10-Q (2026.6.30 분기)"
A="출처: Ondas · Firefly · Unity 각 10-Q (2026.6.30 분기)"
BEATS=[
 dict(lines=(0,0),kind="bars",title="2분기 매출, 1년 전 대비 (배)",items=[("온다스","×13.4",13.35),("파이어플라이","×7.6",7.57),("유니티","×1.24",1.24)],src=A),
 dict(lines=(1,1),frac=(0,0.45),kind="evid",img=E+"ep03_rev.png",title="Ondas 10-Q · 손익계산서 (천 달러)",msg="매출 627만 → 8,377만 달러",src="출처: Ondas 10-Q (2026.6.30 분기)"),
 dict(lines=(1,1),frac=(0.45,1),kind="evid",img=E+"ep07_fly.png",title="Firefly 10-Q · 2026 2Q · 2025 2Q (천 달러)",msg="매출 1,555만 → 1억 1,768만 달러",src=F),
 dict(lines=(2,2),kind="evid",img=E+"ep07_u.png",title="Unity 10-Q · 2026 2Q · 2025 2Q (천 달러)",msg="매출 4억 4,094만 → 5억 4,647만 달러",src=U),
 dict(lines=(3,3),kind="bars",title="파이어플라이 2분기 영업손실",items=[("2025 2Q","5,435만",54.35),("2026 2Q","9,520만",95.2)],src=F),
 dict(lines=(4,4),kind="bars",title="유니티 2분기 영업손실",items=[("2025 2Q","1억 1,875만",118.75),("2026 2Q","3,222만",32.22)],src=U),
 dict(lines=(5,6),kind="card",top="빨리 크는 회사 vs 손실을 줄이는 회사",main="누가 먼저 이익?",slot=5,dark=0.6),
]
