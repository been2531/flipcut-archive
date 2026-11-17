E="/workspace/xshorts/v5/ev/"
HEAD=("민간 +110% · 정부 +79%","팔란티어, 어느 쪽이 더 빨리 클까?")
GAP=0.3; HOLD=1.0
LINES=["팔란티어 민간 매출이 1년 만에 [[110%]] 늘었어요","정부 매출은 [[79%]], 둘 다 빨랐어요","금액은 아직 정부가 커요",
 "그런데 둘의 차이는 1억 227만에서 [[4,460만 달러]]로 줄었어요","남는 비율은 민간 [[78%]], 정부 71%예요","다음 분기, 민간이 [[정부를 넘을까요?]]"]
Q="출처: Palantir 10-Q (2026.6.30 분기) 부문 정보"
BEATS=[
 dict(lines=(0,0),kind="stat",top="팔란티어 2분기 민간(Commercial) 매출",main="+110%",count=False,rows=["4억 5,071만 → 9억 4,543만 달러","2025 2Q → 2026 2Q · 전 세계 부문 매출"],src=Q),
 dict(lines=(1,1),kind="evid",img=E+"ep101_seg.png",title="Palantir 10-Q · 부문 매출 (천 달러) 2026 2Q · 2025 2Q · 증감률",msg="민간 +110% · 정부 +79%",src=Q),
 dict(lines=(2,2),kind="bars",title="2026 2Q 부문 매출 (억 달러)",items=[("민간","9.45억",9.4543),("정부","9.90억",9.9003)],src=Q),
 dict(lines=(3,3),kind="bars",title="정부 − 민간 매출 차이 (2분기)",items=[("2025 2Q","1억 227만",102.27),("2026 2Q","4,460만",44.60)],src=Q),
 dict(lines=(4,4),kind="evid",img=E+"ep101_cm.png",title="Palantir 10-Q · 부문 공헌이익 (천 달러) · 공헌이익률 2026 2Q",msg="공헌이익률 민간 78% · 정부 71%",src=Q),
 dict(lines=(5,5),kind="card",top="다음 분기",main="민간이 정부를 넘을까?",slot=5,dark=0.6),
]
