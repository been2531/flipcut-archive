E="/workspace/xshorts/v5/ev/"
B="/workspace/xshorts/v5_bg/"
HEAD=("주식 3.3배 · 주당 매출 4배","이 희석, 나쁜 것만일까?")
GAP=0.3; HOLD=1.0
LINES=["1년 만에 평균 주식 수가 [[3.3배]]가 됐어요","온다스 2분기 가중평균 주식 수예요","보통은 내 몫이 그만큼 [[얇아져요]]",
 "그런데 주당 매출은 0.04달러에서 [[0.17달러]]","주식보다 매출이 더 빨리 늘었어요","대신 주식 보상도 [[비용]]이에요",
 "상반기에만 [[8,875만 달러]]였어요","이 희석, [[대가]]만큼 남을까요?"]
Q="출처: Ondas 10-Q (2026.6.30 분기) 자본변동표"
I="출처: Ondas 10-Q (2026.6.30 분기) 손익계산서"
C="출처: Ondas 10-Q (2026.6.30 분기) 현금흐름표"
BEATS=[
 dict(lines=(0,0),kind="stat",top="온다스 2분기 가중평균 주식 수 (기본)",main="×3.3",count=False,rows=["1억 5,065만 주 → 5억 71만 주","2025 2Q → 2026 2Q"],src=I),
 dict(lines=(1,1),kind="evid",img=E+"ep04_rps.png",title="Ondas 10-Q · 손익계산서 · Basic = 가중평균 주식 수 (천 주)",msg="가중평균 1억 5,065만 → 5억 71만 주",src=I),
 dict(lines=(2,2),kind="card",top="보통은",main="내 몫이 얇아져요",slot=8,dark=0.82),
 dict(lines=(3,3),kind="evid",img=E+"ep04_rps.png",title="Ondas 10-Q · 2분기 매출(천 달러) · 가중평균 주식 수(천 주)",msg="$0.042 → $0.167",src=I),
 dict(lines=(4,4),kind="bars",title="1년 변화 (2분기)",items=[("가중평균 주식 수","×3.3",3.32),("매출","×13.4",13.35)],src=I),
 dict(lines=(5,5),kind="card",top="대신",main="주식 보상도 비용",slot=B+"ep03/scene6.png",dark=0.6),
 dict(lines=(6,6),kind="evid",img=E+"ep04_sbc.png",title="Ondas 10-Q · 현금흐름표 상반기 (천 달러) 2026 · 2025",msg="주식 보상 8,875만 달러",src=C,frac=(0,0.5)),
 dict(lines=(6,6),frac=(0.5,1),kind="bars",title="상반기 주식 보상",items=[("2025 상반기","375만 달러",3.751),("2026 상반기","8,875만 달러",88.753)],src=C),
 dict(lines=(7,7),kind="card",top="이 희석,",main="대가만큼 남을까요?",slot=B+"ep03/scene11.png",dark=0.6),
]
