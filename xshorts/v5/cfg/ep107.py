E="/workspace/xshorts/v5/ev/"
HEAD=("장내 매수(P) 0줄","내부자는 언제 샀을까? Form 4 읽는 법")
GAP=0.3; HOLD=1.0
LINES=["온다스 내부자가 2025년부터 낸 Form 4, [[43건]]이에요","거래 170줄 중 가장 많은 건 [[M]], 주식보상 행사·전환이에요",
 "장내에서 직접 산 [[P]]는 한 줄도 없어요","에릭 브록 CEO의 6월 2일 기록엔 [[S]], 매도가 찍혀 있어요",
 "그런데 각주를 보면, [[세금 원천징수]]를 위해 회사가 판 주식이에요","다음 Form 4엔 [[P]]가 찍힐까요?"]
Q="출처: SEC EDGAR · Ondas Holdings Form 4 (2025.1.1~2026.10.16 제출분, 43건)"
BEATS=[
 dict(lines=(0,0),kind="stat",top="온다스 내부자 Form 4 (2025년~)",main="43건",count=False,rows=["거래 기록 170줄","코드별로 읽어야 해요"],src=Q),
 dict(lines=(1,1),kind="bars",title="거래 코드별 줄 수",items=[("F 세금","17",17),("A 지급","17",17),("S 매도","30",30),("M 행사","104",104)],src=Q),
 dict(lines=(2,2),kind="stat",top="P = 장내 매수 (Open market purchase)",main="0줄",count=False,rows=["G 증여 1 · J 기타 1","같은 기간 · 같은 43건 기준"],src=Q),
 dict(lines=(3,3),kind="evid",img=E+"ep107_row.png",title="Form 4 · Eric A. Brock · Table I (2026.6.2 제출)",msg="코드 S · 2,378,245주 · $13.43",src=Q),
 dict(lines=(4,4),kind="evid",img=E+"ep107_fn.png",title="같은 Form 4 · 각주 (2)",msg="세금 원천징수용 매도",src=Q),
 dict(lines=(5,5),kind="card",top="Form 4 읽는 법",main="다음엔 P가 찍힐까?",slot=5,dark=0.6),
]
