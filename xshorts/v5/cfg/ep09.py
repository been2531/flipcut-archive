E="/workspace/xshorts/v5/ev/"
HEAD=("미국 기업 매출 +149%","팔란티어가 따른 책의 순서")
GAP=0.4; HOLD=1.2
LINES=["『제로 투 원』은 [[경쟁하지 말라]]고 해요","작은 시장을 먼저 [[독점]]하래요","팔란티어는 [[정부]]부터 잡았어요","고객은 적지만 깊었어요",
 "그다음 [[기업]]으로 넓혔어요","지금 미국 기업 매출 [[+149%]]","작게 이기고 크게 넓히기예요","책의 순서 그대로예요","다음 시장에서도 [[독점]]할 수 있을까요?"]
B="출처: 피터 틸 『Zero to One』"
BEATS=[
 dict(lines=(0,0),kind="card",top="『제로 투 원』",main="경쟁하지 마라",slot=1,dark=0.8,src=B),
 dict(lines=(1,1),kind="card",top="작은 시장을 먼저",main="독점",slot=2,src=B),
 dict(lines=(2,2),kind="card",top="팔란티어는",main="정부부터",slot=3),
 dict(lines=(3,3),kind="card",top="고객은 적지만",main="깊게",slot=4),
 dict(lines=(4,4),kind="card",top="그다음",main="기업으로",slot=5),
 dict(lines=(5,5),kind="evid",img=E+"ep09_us.png",title="Palantir 8-K 실적 발표 (2026.8.3)",msg="미국 기업 매출 +149% · 7억 6,400만 달러",src="출처: Palantir 8-K Ex.99.1 (2026년 2분기)"),
 dict(lines=(6,6),kind="card",top="작게 이기고",main="크게 넓히기",slot=7),
 dict(lines=(7,7),kind="card",top="책의 순서",main="그대로",slot=8,dark=0.62),
 dict(lines=(8,8),kind="card",top="다음 시장에서도",main="독점할 수 있을까요?",slot=9),
]
