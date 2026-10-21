E="/workspace/xshorts/v5/ev/"
HEAD=("Zero to One (3): Last mover","Does it fit Ondas?")
GAP=0.3; HOLD=1.0
LINES=["Does the last-mover idea fit Ondas?","Thiel says: aim to be the [[last mover]].",
 "Make the last big step in a market,","then earn profits for [[a long time]].",
 "Ondas Q2 revenue: up [[13.4x]] in a year.","Gross margin: 53% down to [[43%]].",
 "Operating loss: [[$162.9M]].","Will this growth become [[lasting profit]]?"]
Q="Source: 10-Q (Q2 2026) · GAAP, Q2 vs Q2"
B="Ref: Zero to One (2014), ch. 11, paraphrased"
BEATS=[
 dict(lines=(0,1),kind="card",top="Zero to One (3)",main="The last-mover law",slot=0,dark=0.6,src=B),
 dict(lines=(2,3),kind="card",top="The idea",main="Last big step → lasting profit",slot=1,dark=0.6,src=B),
 dict(lines=(4,4),kind="evid",img=E+"ep104_rev.png",title="Ondas 10-Q · income statement ($K) · Q2 2026 · Q2 2025",msg="Revenue up 13.4x",src=Q),
 dict(lines=(5,5),kind="bars",title="Gross margin (quarter)",items=[("Q2 2025","53.1%",53.1),("Q2 2026","43.1%",43.1)],src=Q),
 dict(lines=(6,6),kind="evid",img=E+"ep104_op.png",title="Ondas 10-Q · income statement ($K) · Q2 2026 · Q2 2025",msg="Operating loss: $162.9M",src=Q),
 dict(lines=(7,7),kind="card",top="Last mover",main="Lasting profit?",slot=5,dark=0.6),
]
LINES_KO=["라스트 무버 이론, 온다스에 맞을까요?","틸은 [[마지막 주자]]가 되라고 해요",
 "한 시장의 마지막 큰 발전을 이루고,","[[오래]] 이익을 누리는 쪽이요",
 "온다스 2분기 매출, 1년 새 [[13.4배]]","매출총이익률은 53%에서 [[43%]]로",
 "영업손실 [[1억 6,295만 달러]]","이 성장이 [[오래 남는 이익]]이 될까요?"]
