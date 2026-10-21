E="/workspace/xshorts/v5/ev/"
HEAD=("Open-market buys (P): 0","When did insiders buy?")
GAP=0.3; HOLD=1.0
LINES=["When did Ondas insiders actually buy?","Since 2025: [[43]] Form 4 filings.",
 "170 transaction lines. The top code is [[M]],","exercises and conversions of stock awards.",
 "Open-market buys, code [[P]]: zero.","The CEO's June 2 filing shows [[S]], a sale.",
 "But footnote 2 says: shares sold for [[tax withholding]].","Will the next Form 4 show a [[P]]?"]
Q="Source: Form 4 · Ondas, 43 filings (2025 – Oct 16, 2026)"
BEATS=[
 dict(lines=(0,1),kind="stat",top="Ondas insider Form 4s (since 2025)",main="43",count=False,rows=["170 transaction lines","Read them by code"],src=Q),
 dict(lines=(2,3),kind="bars",title="Lines by transaction code",items=[("F tax","17",17),("A grant","17",17),("S sale","30",30),("M exercise","104",104)],src=Q),
 dict(lines=(4,4),kind="stat",top="P = open-market purchase",main="0 lines",count=False,rows=["G gift 1 · J other 1","Same period · same 43 filings"],src=Q),
 dict(lines=(5,5),kind="evid",img=E+"ep107_row.png",title="Form 4 · Eric A. Brock · Table I (filed Jun 2, 2026)",msg="Code S · 2,378,245 shares · $13.43",src=Q),
 dict(lines=(6,6),kind="evid",img=E+"ep107_fn.png",title="Same Form 4 · footnote (2)",msg="Sold to cover tax withholding",src=Q),
 dict(lines=(7,7),kind="card",top="Reading a Form 4",main="Will the next one show P?",slot=5,dark=0.6),
]
LINES_KO=["온다스 내부자는 언제 실제로 샀을까요?","2025년부터 Form 4 [[43건]]",
 "거래 170줄 중 가장 많은 코드는 [[M]],","주식보상의 행사·전환이에요",
 "장내 매수 코드 [[P]]는 0줄","CEO의 6월 2일 신고엔 [[S]], 매도",
 "그런데 각주 2: [[세금 원천징수]]용 매도예요","다음 Form 4엔 [[P]]가 찍힐까요?"]
