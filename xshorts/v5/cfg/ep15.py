E="/workspace/xshorts/v5/ev/"
HEAD=("숫자는 전부 SEC 공시에서","이 숫자, 어디서 오는 걸까?")
GAP=0.3; HOLD=1.0
LINES=["이 시리즈 숫자는 [[전부]] 공시에서 와요","미국 상장사는 분기마다 [[10-Q]]를 내요","실적 발표 날엔 [[8-K]]가 함께 나와요",
 "주식 보상은 현금흐름표에 [[따로]] 적혀 있어요","조정 이익은 회사가 [[빼고]] 계산한 숫자예요","여러분은 어떤 숫자를 [[먼저]] 보세요?"]
BEATS=[
 dict(lines=(0,0),kind="card",top="이 시리즈 숫자는",main="전부 공시에서",slot=1,dark=0.6),
 dict(lines=(1,1),kind="evid",img=E+"ep15_10q.png",title="Ondas 10-Q 표지 (2026.6.30 분기)",msg="10-Q = 분기 보고서",src="출처: Ondas 10-Q (2026.6.30 분기)"),
 dict(lines=(2,2),kind="evid",img=E+"ep15_8k.png",title="Ondas 8-K 표지 (2026.3.12)",msg="8-K = 수시 보고서 · 실적 발표 첨부",src="출처: Ondas 8-K (2026.3.12)"),
 dict(lines=(3,3),kind="evid",img=E+"ep04_sbc.png",title="Ondas 10-Q · 현금흐름표 상반기 (천 달러) 2026 · 2025",msg="주식 보상 8,875만 달러",src="출처: Ondas 10-Q (2026.6.30 분기) 현금흐름표"),
 dict(lines=(4,4),kind="evid",img=E+"ep06_rec.png",title="Palantir · GAAP→Non-GAAP 조정표 (천 달러)",msg="조정 영업이익 = 영업이익 + 주식 보상 + 관련 세금",src="출처: Palantir 8-K Ex.99.1 (2026년 2분기 실적)"),
 dict(lines=(5,5),kind="card",top="여러분은 어떤 숫자를",main="먼저 보세요?",slot=5,dark=0.6),
]
