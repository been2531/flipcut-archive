E="/workspace/xshorts/v5/ev/"
HEAD=("Backlog: about $613M","How fast does it become revenue?")
GAP=0.3; HOLD=1.0
LINES=["How fast does backlog become revenue?","Ondas reports about [[$613M]] in backlog.",
 "That's [[7.3x]] its Q2 revenue.","Part of it came from [[acquisitions]].",
 "The 2026 target: [[$525M–$550M]].","First-half revenue: [[$133.9M]].",
 "The low end needs [[$391.1M]] more.","Can the second half [[keep up]]?"]
Q="Source: 8-K (Q2 2026) · 10-Q (Q2 2026)"
BEATS=[
 dict(lines=(0,1),kind="evid",img=E+"ep102_bl.png",title="Ondas 8-K · as of June 30, 2026",msg="Reported backlog: about $613M",src=Q),
 dict(lines=(2,2),kind="bars",title="Same date ($M)",items=[("Q2 revenue","83.8",83.772),("Backlog","~613",613)],src=Q),
 dict(lines=(3,3),kind="evid",img=E+"ep102_acq.png",title="Ondas 8-K · what drove the backlog",msg="Includes acquired businesses",src=Q),
 dict(lines=(4,4),kind="evid",img=E+"ep102_tgt.png",title="Ondas 8-K · 2026 revenue target",msg="Target: $525M–$550M",src=Q),
 dict(lines=(5,6),kind="bars",title="2026 revenue ($M) · vs. low end of target",items=[("H1 actual","133.9",133.894),("H2 needed","391.1",391.106)],src=Q),
 dict(lines=(7,7),kind="card",top="Backlog → revenue",main="Will H2 keep up?",slot=5,dark=0.6),
]
LINES_KO=["잔고는 얼마나 빨리 매출이 될까요?","온다스의 공시 잔고는 약 [[6억 1,300만 달러]]",
 "2분기 매출의 [[7.3배]]예요","일부는 [[인수]]로 늘어난 몫이에요",
 "2026년 목표 [[5억 2,500만~5억 5,000만 달러]]","상반기 매출 [[1억 3,389만 달러]]",
 "목표 하단까지 [[3억 9,111만 달러]]가 남아요","하반기가 [[따라잡을 수]] 있을까요?"]
assert len(LINES_KO)==len(LINES)
