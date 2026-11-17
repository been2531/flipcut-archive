E="/workspace/xshorts/v5/ev/"
HEAD=("매출 −13%인데 전망 +64%","이 가이던스, 믿을 수 있었을까?")
GAP=0.3; HOLD=1.0
LINES=["매출이 [[줄던]] 회사가 +64%를 예고했어요","2023년 5월 NVIDIA, 1분기 매출은 [[−13%]]","그런데 다음 분기 전망은 [[110억 달러]]",
 "1년 전 같은 분기는 67억 달러였어요","과거 숫자만 봤다면 [[놓쳤을]] 신호예요","석 달 뒤 실제 매출은 [[135억 달러]]",
 "전망보다도 [[23%]] 더 컸어요","다음 가이던스도 [[믿어도]] 될까요?"]
C="출처: NVIDIA 8-K Ex.99.2 CFO 코멘터리 (2023.5.24)"
Q="출처: NVIDIA 10-Q (2023.7.30 분기) 손익계산서"
BEATS=[
 dict(lines=(0,0),kind="stat",top="NVIDIA 2023년 5월",main="−13% → +64%",rows=["1분기 매출 전년 대비 −13%","2분기 전망 전년 대비 +64%"],src=C),
 dict(lines=(1,1),kind="evid",img=E+"ep11_dn.png",title="NVIDIA CFO 코멘터리 · 1분기 FY24",msg="매출 71.9억 달러 · 전년 대비 −13%",src=C),
 dict(lines=(2,2),kind="evid",img=E+"ep11_ol.png",title="NVIDIA CFO 코멘터리 · Outlook",msg="2분기 전망 110억 달러 ±2%",src=C),
 dict(lines=(3,3),kind="bars",title="2분기 매출 (억 달러)",items=[("1년 전","67억",67.04),("전망","110억",110)],src="출처: NVIDIA 10-Q 손익계산서 · 8-K Ex.99.2"),
 dict(lines=(4,4),kind="card",top="과거 숫자만 봤다면",main="놓쳤을 신호",slot=4,dark=0.6),
 dict(lines=(5,5),kind="evid",img=E+"ep11_act.png",title="NVIDIA 10-Q · 손익계산서 (백만 달러)",msg="실제 135억 달러 · 1년 전 67억",src=Q),
 dict(lines=(6,6),kind="bars",title="2분기 매출 (억 달러)",items=[("1년 전","67억",67.04),("전망","110억",110),("실제","135억",135.07)],src="출처: NVIDIA 10-Q 손익계산서 · 8-K Ex.99.2"),
 dict(lines=(7,7),kind="card",top="다음 가이던스도",main="믿어도 될까요?",slot=7,dark=0.6),
]
