E="/workspace/xshorts/v5/ev/"
HEAD=("수주 잔고 7억 5,700만 달러","이 잔고, 진짜 돈일까?")
GAP=0.3; HOLD=1.0
LINES=["온다스 수주 잔고, [[7억 5,700만 달러]]예요","2분기 매출의 [[9배]]가 넘어요","그런데 앞에 [[프로포마]]가 붙어요",
 "인수한 회사 주문까지 합친 숫자예요","인수 전 잔고는 [[6억 1,300만 달러]]","잔고는 약속이지 아직 [[현금]]은 아니에요",
 "현금과 단기투자는 [[13억 8,450만 달러]]","이 잔고, 얼마나 빨리 [[매출]]이 될까요?"]
X="출처: Ondas 8-K Ex.99.1 (2026.8.13)"
Q="출처: Ondas 10-Q (2026.6.30 분기)"
BEATS=[
 dict(lines=(0,0),kind="stat",top="온다스 수주 잔고 (프로포마)",main="7.57억 달러",rows=["Pro forma backlog $757 million","2026.6.30 기준"],src=X),
 dict(lines=(1,1),kind="bars",title="2분기 매출 vs 수주 잔고",items=[("2분기 매출","8,377만 달러",83.772),("수주 잔고","7억 5,700만 달러",757)],src="출처: Ondas 10-Q 손익계산서 · 8-K Ex.99.1"),
 dict(lines=(2,2),kind="evid",img=E+"ep05_pf.png",title="Ondas 8-K 실적 발표 (2026.8.13)",msg="Pro forma = 인수 회사 포함",src=X),
 dict(lines=(3,3),kind="card",top="DZYNE · Cyberhawk",main="인수 회사 포함",slot=3,dark=0.6,src=X),
 dict(lines=(4,4),kind="bars",title="수주 잔고 (2026.6.30)",items=[("공시 잔고","6억 1,300만",613),("프로포마","7억 5,700만",757)],src=X),
 dict(lines=(5,5),kind="card",top="잔고는 약속",main="아직 현금 아님",slot=5,dark=0.6),
 dict(lines=(6,6),kind="evid",img=E+"ep05_cash.png",title="Ondas 10-Q · 재무상태표 (천 달러)",msg="6억 5,791만 + 7억 2,659만 달러",src=Q),
 dict(lines=(7,7),kind="card",top="이 잔고, 얼마나 빨리",main="매출이 될까요?",slot=7,dark=0.6),
]
