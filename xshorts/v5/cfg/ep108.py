E="/workspace/xshorts/v5/ev/"
HEAD=("기업가치 140억 → 610억 달러","앤듀릴, 상장 전에 알아둘 숫자")
GAP=0.3; HOLD=1.0
LINES=["앤듀릴이 발표한 기업가치, 2년 만에 [[4.4배]]가 됐어요","2024년 8월 시리즈 F 때는 [[140억 달러]]",
 "올해 5월 시리즈 H에서 [[610억 달러]]로 평가받았어요","회사는 2025년 매출을 [[22억 달러]]라고 밝혔어요, 감사받은 숫자는 아니에요",
 "3월 육군 계약은 최대 [[200억 달러]], 상한액이고 자금은 주문마다 정해져요","이익, 감사 재무제표, 상장 시점은 [[아직 공개되지 않았어요]]",
 "상장 서류가 나오면, [[어떤 숫자부터]] 확인할까요?"]
Q="출처: anduril.com 공식 발표 (2024.8.7 · 2026.5.13) · war.gov 계약 공시 (2026.3.13)"
BEATS=[
 dict(lines=(0,0),kind="stat",top="앤듀릴 발표 기업가치",main="4.4배",count=False,rows=["140억 → 610억 달러","2024년 8월 → 2026년 5월 · 회사 발표 기준"],src=Q),
 dict(lines=(1,1),kind="evid",img=E+"ep108_f.png",url=["https://www.anduril.com/news/anduril-raises-usd1-5-billion-to-rebuild-the-arsenal-of-democracy"],title="anduril.com 시리즈 F 발표 · 게시일 2024-08-07 · 원문 그대로",msg="기업가치 140억 달러",src=Q),
 dict(lines=(2,2),kind="evid",img=E+"ep108_h.png",url=["https://www.anduril.com/news/anduril-announces-usd5b-series-h-raise"],title="anduril.com 시리즈 H 발표 · 게시일 2026-05-13 · 원문 그대로",msg="기업가치 610억 달러",src=Q),
 dict(lines=(3,3),kind="evid",img=E+"ep108_rev.png",url=["https://www.anduril.com/news/anduril-announces-usd5b-series-h-raise"],title="anduril.com 같은 발표문 · 게시일 2026-05-13 · 원문 그대로",msg="2025년 매출 22억 달러 (회사 발표, 비감사)",src=Q),
 dict(lines=(4,4),kind="evid",img=E+"ep108_dod.png",url=["https://www.war.gov/News/Contracts/Contract/Article/4434754/contracts-for-march-13-2026/"],title="war.gov 계약 공시 · 게시일 2026-03-13 · 원문 그대로",msg="계약 상한 200억 달러 · 2036년까지",src=Q),
 dict(lines=(5,5),kind="card",top="아직 모르는 것",main="이익 · 감사 재무 · 상장 시점",slot=4,dark=0.6),
 dict(lines=(6,6),kind="card",top="상장 서류가 나오면",main="어떤 숫자부터 볼까?",slot=6,dark=0.6),
]
