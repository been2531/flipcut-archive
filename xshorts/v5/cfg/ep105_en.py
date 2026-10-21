E="/workspace/xshorts/v5/ev/"
HEAD=("Film sales: −32% in two years","Kodak kept the lead. Why did it fall?")
GAP=0.3; HOLD=1.0
LINES=["Kodak kept the lead. So why did it fall?","Film segment sales fell [[32%]] in two years.",
 "Kodak said it kept [[leading positions]],","even as the market shrank.",
 "2009: $2.262B.","2010: $1.762B.","2011: [[$1.547B]].","It's right there in the 10-K table.",
 "On January 19, 2012, it filed for [[Chapter 11]].","How does the leader of a shrinking market [[hold on]]?"]
Q="Source: Kodak 10-K (FY2011, filed Feb 2012)"
BEATS=[
 dict(lines=(0,1),kind="stat",top="Kodak Film, Photofinishing & Entertainment",main="−32%",count=False,rows=["2009 → 2011","Same segment, same 10-K"],src=Q),
 dict(lines=(2,3),kind="evid",img=E+"ep105_lead.png",title="Kodak 10-K · business description (FPEG)",msg="Market in decline, lead kept",src=Q),
 dict(lines=(4,6),kind="bars",title="FPEG segment sales ($B)",items=[("2009","2.262",22.62),("2010","1.762",17.62),("2011","1.547",15.47)],src=Q),
 dict(lines=(7,7),kind="evid",img=E+"ep105_seg.png",title="Kodak 10-K · FPEG sales ($M) · 2011 · 2010 · 2009",msg="$1.547B",src=Q),
 dict(lines=(8,8),kind="evid",img=E+"ep105_ch11.png",title="Kodak 10-K · legal proceedings (Jan 19, 2012)",msg="Chapter 11 filing",src=Q),
 dict(lines=(9,9),kind="card",top="Leader of a shrinking market",main="How does it hold on?",slot=5,dark=0.6),
]
LINES_KO=["선두를 지킨 코닥, 왜 무너졌을까요?","필름 부문 매출, 2년 새 [[32%]] 감소",
 "코닥은 [[선두 자리]]를 지킨다고 적었어요,","시장이 줄어드는 와중에도요",
 "2009년 22억 6,200만 달러","2010년 17억 6,200만 달러","2011년 [[15억 4,700만 달러]]",
 "10-K 표에 그대로 남아 있어요","2012년 1월 19일, [[챕터 11]] 파산보호 신청","작아지는 시장의 1등, 어떻게 [[버틸까요?]]"]
