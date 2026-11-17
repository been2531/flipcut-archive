E="/workspace/xshorts/v5/ev/"
HEAD=("필름 부문 매출 2년 새 −32%","선두를 지킨 코닥, 왜 무너졌을까?")
GAP=0.3; HOLD=1.0
LINES=["코닥 필름 부문 매출, 2년 만에 [[32%]] 줄었어요","시장은 줄어도 [[선두 자리]]는 지킨다고 적었어요",
 "22억 6,200만에서 17억 6,200만, 다시 [[15억 4,700만 달러]]","10-K 표에 그대로 남아 있어요",
 "그리고 2012년 1월 19일, [[파산보호]]를 신청했어요","작아지는 시장의 1등, [[무엇으로 버틸 수 있을까요?]]"]
Q="출처: Eastman Kodak 10-K (2011 회계연도, 2012.2.29 제출) · 필름·인화·엔터테인먼트(FPEG) 부문 매출"
BEATS=[
 dict(lines=(0,0),kind="stat",top="코닥 필름·인화·엔터테인먼트 부문 매출",main="−32%",count=False,rows=["2009년 → 2011년","같은 10-K 안의 같은 부문 기준"],src=Q),
 dict(lines=(1,1),kind="evid",img=E+"ep105_lead.png",title="Kodak 10-K · 사업 설명 (FPEG)",msg="시장은 감소, 선두 지위는 유지",src=Q),
 dict(lines=(2,2),kind="bars",title="FPEG 부문 매출 (억 달러)",items=[("2009","22.6억",22.62),("2010","17.6억",17.62),("2011","15.5억",15.47)],src=Q),
 dict(lines=(3,3),kind="evid",img=E+"ep105_seg.png",title="Kodak 10-K · FPEG 부문 매출 (백만 달러) 2011 · 2010 · 2009",msg="15억 4,700만 달러",src=Q),
 dict(lines=(4,4),kind="evid",img=E+"ep105_ch11.png",title="Kodak 10-K · 법적 절차 (2012.1.19)",msg="챕터 11 파산보호 신청",src=Q),
 dict(lines=(5,5),kind="card",top="작아지는 시장의 1등",main="무엇으로 버틸까?",slot=5,dark=0.6),
]
