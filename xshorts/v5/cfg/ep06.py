E="/workspace/xshorts/v5/ev/"
HEAD=("매출 +93% · 순이익률 55%","팔란티어, 이 이익 진짜일까?")
GAP=0.3; HOLD=1.0
LINES=["팔란티어 매출, [[93%]] 늘었어요","2분기 매출 [[19억 3,500만 달러]]예요","순이익은 [[10억 6,200만 달러]]",
 "매출 100달러에 [[55달러]]가 남았어요","회사가 내세우는 조정 영업이익은 [[11억 9,400만 달러]]","그 차이 대부분이 [[주식 보상]]이에요",
 "현금은 안 나가도 주주 몫은 [[얇아져요]]","주식 보상까지 비용으로 보면, 이 이익 [[충분할까요?]]"]
X="출처: Palantir 8-K Ex.99.1 (2026년 2분기 실적)"
BEATS=[
 dict(lines=(0,0),kind="stat",top="팔란티어 2분기 매출 (전년 대비)",main="+93%",rows=["Revenue grew 93% year-over-year","2026년 2분기"],src=X),
 dict(lines=(1,1),kind="evid",img=E+"ep06_rev.png",title="Palantir 실적 발표 · Highlights",msg="매출 19억 3,500만 달러",src=X),
 dict(lines=(2,2),kind="evid",img=E+"ep06_ni.png",title="Palantir 실적 발표 · Highlights",msg="순이익 10억 6,200만 달러 · 55%",src=X),
 dict(lines=(3,3),kind="stat",top="매출 100달러 중 순이익",main="55달러",rows=["순이익 10억 6,189만 ÷ 매출 19억 3,546만","GAAP 기준"],src=X),
 dict(lines=(4,4),kind="bars",title="2분기 영업이익 (억 달러)",items=[("회계 기준","9.1억",912.0),("조정 기준","11.9억",1194.5)],src=X),
 dict(lines=(5,5),kind="evid",img=E+"ep06_rec.png",title="Palantir · GAAP→Non-GAAP 조정표 (천 달러)",msg="주식 보상 2억 6,521만 달러",src=X),
 dict(lines=(6,6),kind="card",top="현금은 안 나가도",main="주주 몫은 얇아져요",slot=6,dark=0.6),
 dict(lines=(7,7),kind="card",top="주식 보상까지 비용으로 보면",main="충분할까요?",slot=7,dark=0.6),
]
