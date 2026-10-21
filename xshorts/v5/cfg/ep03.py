E="/workspace/xshorts/v5/ev/"
HEAD=("주당 매출 +302%","온다스, 진짜 독점일까?")
LINES=["주당 매출 [[+302%]], 1년 만이에요","온다스 2026년 2분기예요","매출은 627만 달러에서 [[8,377만 달러]]",
 "주식도 늘었지만 매출이 더 빨리 늘었어요","수주 잔고는 [[6억 1,300만 달러]]","고객이 못 떠난다는 공시 숫자는 아직 없어요","10년 뒤에도 [[독점]]일까요?"]
GAP=0.3
HOLD=1.0
Q="출처: Ondas 10-Q (2026.6.30 분기) 손익계산서"
BEATS=[
 dict(lines=(0,0),kind="stat",top="온다스 주당 매출 (2분기)",main="+302%",rows=["$0.042 → $0.167","매출 ÷ 가중평균 주식 수(기본)"],src=Q,frac=(0,0.5)),
 dict(lines=(0,0),frac=(0.5,1),kind="evid",img=E+"ep03_sh.png",title="Ondas 10-Q · 매출(천 달러) · 주식 수(천 주)",msg="주당 매출 +302%",src=Q),
 dict(lines=(1,1),kind="evid",img=E+"ep03_rev.png",title="Ondas 10-Q · 손익계산서 (천 달러)",msg="2026년 2분기 매출",src=Q),
 dict(lines=(2,2),kind="bars",title="온다스 분기 매출",items=[("2025 2Q","627만 달러",6.273),("2026 2Q","8,377만 달러",83.772)],src=Q,frac=(0,0.5)),
 dict(lines=(2,2),frac=(0.5,1),kind="stat",top="1년 만에 매출",main="×13.4",rows=["627만 달러 → 8,377만 달러","2025년 2분기 → 2026년 2분기"],src=Q),
 dict(lines=(3,3),kind="evid",img=E+"ep03_sh.png",title="Ondas 10-Q · 매출(천 달러) · 주식 수(천 주)",msg="주식 ×3.3 · 매출 ×13.4",src=Q),
 dict(lines=(4,4),kind="evid",img=E+"ep03_bl.png",title="Ondas 8-K 실적 발표 (2026.8.13)",msg="수주 잔고 약 6억 1,300만 달러",src="출처: Ondas 8-K Ex.99.1 (2026.8.13)"),
 dict(lines=(5,5),kind="card",top="고객이 못 떠난다는",main="공시 숫자 아직 없음",slot=8,dark=0.78),
 dict(lines=(6,6),kind="card",top="10년 뒤에도",main="독점일까요?",slot=7),
]
