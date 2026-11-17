E="/workspace/xshorts/v5/ev/"
HEAD=("Op. margin 47% vs −17%","Where does the gap come from?")
GAP=0.3; HOLD=1.0
LINES=["Where does this margin gap come from?","Palantir: [[47%]] operating margin.","Snowflake: [[−17%]].",
 "Palantir: [[$912.0M]] operating income,","on $1.935B in revenue.","Snowflake: [[67%]] gross margin.","And a 17% operating loss.",
 "Split by share of revenue,","the biggest gap is [[R&D: 26.7 points]].","On G&A, Palantir spends [[2.3 points]] more.","Will this gap [[shrink]] as they scale?"]
Q="Source: PLTR 10-Q (Q2 2026) · SNOW 10-Q (Jul 31, 2026) · GAAP"
BEATS=[
 dict(lines=(0,2),kind="stat",top="Latest quarter · GAAP operating margin",main="47% vs −17%",count=False,rows=["Palantir 47.1% · Snowflake −17.0%","Gap: about 64 points · each company's latest quarter"],src=Q),
 dict(lines=(3,4),kind="evid",img=E+"ep103_p.png",title="Palantir 10-Q · income statement ($K) · Q2 2026",msg="Operating margin 47.1%",src=Q),
 dict(lines=(5,6),kind="evid",img=E+"ep103_s.png",title="Snowflake 10-Q · % of revenue · quarter ended Jul 31, 2026",msg="Gross margin 67% · operating loss 17%",src=Q),
 dict(lines=(7,8),kind="bars",title="Operating-margin gap by line (points of revenue)",items=[("Gross margin","17.6",17.6),("Sales & mktg","22.0",22.0),("R&D","26.7",26.7)],src=Q),
 dict(lines=(9,9),kind="stat",top="G&A as % of revenue",main="+2.3 pts",count=False,rows=["Palantir 10.1% · Snowflake 7.8%","Palantir is higher on this line"],src=Q),
 dict(lines=(10,10),kind="card",top="Margin gap",main="Will it shrink?",slot=5,dark=0.6),
]
LINES_KO=["이 마진 차이는 어디서 올까요?","팔란티어 영업이익률 [[47%]]","스노우플레이크는 [[−17%]]",
 "팔란티어 영업이익 [[9억 1,200만 달러]],","매출 19억 3,546만 달러에서 나왔어요","스노우플레이크 매출총이익률 [[67%]]","영업손실률은 17%",
 "매출 대비 비율로 나누면,","가장 큰 차이는 [[연구개발 26.7%p]]","일반관리비는 팔란티어가 [[2.3%p]] 더 써요","규모가 커지면 이 차이가 [[좁혀질까요?]]"]
