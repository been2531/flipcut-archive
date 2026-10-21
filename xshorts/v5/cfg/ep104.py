E="/workspace/xshorts/v5/ev/"
HEAD=("제로 투 원 ③ 라스트 무버","온다스에 맞을까?")
GAP=0.3; HOLD=1.0
LINES=["피터 틸은 처음이 아니라 [[마지막 주자]]가 되라고 해요","한 시장의 마지막 큰 발전을 이루고, [[오래]] 이익을 누리는 쪽이요",
 "온다스 2분기 매출은 1년 새 [[13.4배]], 8,377만 달러예요","매출총이익률은 53%에서 [[43%]]로 내려왔어요",
 "영업손실은 [[1억 6,295만 달러]]예요","이 성장이 [[오래 남는 이익]]이 될까요?"]
Q="출처: Ondas 10-Q (2026.6.30 분기) · GAAP · 2026 2Q vs 2025 2Q"
B="참고: Peter Thiel, Zero to One (2014) 11장 요지"
BEATS=[
 dict(lines=(0,0),kind="card",top="제로 투 원 ③",main="라스트 무버의 법칙",slot=0,dark=0.6,src=B),
 dict(lines=(1,1),kind="card",top="핵심",main="마지막 큰 발전 → 오래 남는 이익",slot=1,dark=0.6,src=B),
 dict(lines=(2,2),kind="evid",img=E+"ep104_rev.png",title="Ondas 10-Q · 손익 (천 달러) · 2026 2Q · 2025 2Q",msg="매출 13.4배",src=Q),
 dict(lines=(3,3),kind="bars",title="매출총이익률 (분기)",items=[("2025 2Q","53.1%",53.1),("2026 2Q","43.1%",43.1)],src=Q),
 dict(lines=(4,4),kind="evid",img=E+"ep104_op.png",title="Ondas 10-Q · 손익 (천 달러) · 2026 2Q · 2025 2Q",msg="영업손실 1억 6,295만 달러",src=Q),
 dict(lines=(5,5),kind="card",top="라스트 무버",main="오래 남는 이익이 될까?",slot=5,dark=0.6),
]
