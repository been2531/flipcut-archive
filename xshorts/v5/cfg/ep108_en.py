E="/workspace/xshorts/v5/ev/"
HEAD=("Valuation: $14B → $61B","Anduril: what do we actually know?")
GAP=0.3; HOLD=1.0
LINES=["What do we actually know about Anduril?","Its announced valuation rose [[4.4x]] in two years.",
 "Series F, August 2024: [[$14B]].","Series H, May 2026: [[$61B]].",
 "The company says 2025 revenue was [[$2.2B]].","That figure is not audited.",
 "In March, an Army contract with a ceiling of [[$20B]].","It's a ceiling; funding is set order by order.",
 "Profit, audited financials, IPO timing: [[not disclosed]].","When the filing comes, which number will you [[check first]]?"]
Q="Source: company posts (2024, 2026) · war.gov notice (2026)"
BEATS=[
 dict(lines=(0,1),kind="stat",top="Anduril's announced valuation",main="4.4x",count=False,rows=["$14B → $61B","Aug 2024 → May 2026 · as announced by the company"],src=Q),
 dict(lines=(2,2),kind="evid",img=E+"ep108_f.png",title="anduril.com Series F post · Posted 2024-08-07 · verbatim",msg="Valuation: $14B",url=["https://www.anduril.com/news/anduril-raises-usd1-5-billion-to-rebuild-the-arsenal-of-democracy"],src=Q),
 dict(lines=(3,3),kind="evid",img=E+"ep108_h.png",title="anduril.com Series H post · Posted 2026-05-13 · verbatim",msg="Valuation: $61B",url=["https://www.anduril.com/news/anduril-announces-usd5b-series-h-raise"],src=Q),
 dict(lines=(4,5),kind="evid",img=E+"ep108_rev.png",title="anduril.com same post · Posted 2026-05-13 · verbatim",msg="2025 revenue $2.2B (company-stated, unaudited)",url=["https://www.anduril.com/news/anduril-announces-usd5b-series-h-raise"],src=Q),
 dict(lines=(6,7),kind="evid",img=E+"ep108_dod.png",title="war.gov contract notice · Posted 2026-03-13 · verbatim",msg="Ceiling $20B · through 2036",url=["https://www.war.gov/News/Contracts/Contract/Article/4434754/contracts-for-march-13-2026/"],src=Q),
 dict(lines=(8,8),kind="card",top="Still unknown",main="Profit · audited financials · IPO timing",slot=4,dark=0.6),
 dict(lines=(9,9),kind="card",top="When the filing comes",main="Which number first?",slot=6,dark=0.6),
]
LINES_KO=["앤듀릴에 대해 실제로 아는 건 뭘까요?","발표된 기업가치, 2년 만에 [[4.4배]]",
 "2024년 8월 시리즈 F: [[140억 달러]]","2026년 5월 시리즈 H: [[610억 달러]]",
 "회사가 밝힌 2025년 매출 [[22억 달러]]","감사받은 숫자는 아니에요",
 "3월 육군 계약, 상한 [[200억 달러]]","상한액이고, 자금은 주문마다 정해져요",
 "이익·감사 재무제표·상장 시점: [[미공개]]","상장 서류가 나오면, 어떤 숫자부터 [[확인할까요?]]"]
