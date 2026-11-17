E="/workspace/xshorts/v5/ev/"
HEAD=("SPAC 투자 · 계약 7.68억 달러","팔란티어, 인맥이 실적일까?")
GAP=0.3; HOLD=1.0
LINES=["투자하고 [[계약]]을 받으면, 실적일까요?","2021년 팔란티어는 [[SPAC]] 회사들에 투자했어요","그 회사들과 맺은 계약은 총 [[7억 6,790만 달러]]",
 "그해 투자 증권 미실현 손실은 [[7,280만 달러]]","같은 해 매출은 [[15억 4,200만 달러]]","2025년엔 [[44억 7,500만 달러]]까지 컸어요",
 "관계로 받은 계약과 본업 성장, [[어떻게]] 구분할까요?"]
K="출처: Palantir 10-K FY2021"
BEATS=[
 dict(lines=(0,0),kind="card",top="투자하고 계약을 받으면",main="실적일까?",slot=1,dark=0.6),
 dict(lines=(1,1),kind="evid",img=E+"ep12_spac.png",title="Palantir 10-K FY2021",msg="SPAC 등에 전략 투자",src=K),
 dict(lines=(2,2),kind="evid",img=E+"ep12_con_q.png",title="Palantir 10-K FY2021",msg="투자 대상과 계약 총 7억 6,790만 달러",src=K),
 dict(lines=(3,3),frac=(0,0.5),kind="stat",top="2021년 투자 증권 미실현 손실",main="7,280만 달러",rows=["net unrealized losses of $72.8 million"],src=K),
 dict(lines=(3,3),frac=(0.5,1),kind="evid",img=E+"ep12_loss_q.png",title="Palantir 10-K FY2021 · 시장 위험",msg="미실현 손실 7,280만 달러",src=K),
 dict(lines=(4,4),kind="evid",img=E+"ep12_rev.png",title="Palantir 10-K FY2021 · 손익계산서 (천 달러) 2021 · 2020",msg="2021년 매출 15억 4,189만 달러",src=K),
 dict(lines=(5,5),kind="bars",title="팔란티어 연간 매출 (억 달러)",items=[("2021","15.4억",15.42),("2025","44.8억",44.75)],src="출처: Palantir 10-K FY2021 · FY2025 손익계산서"),
 dict(lines=(6,6),kind="card",top="관계로 받은 계약 vs 본업 성장",main="어떻게 구분할까?",slot=6,dark=0.6),
]
