
## ep03 re-render (Seedream)
- Mapped old-numbered images: scene8 boardroom -> "공시 숫자 아직 없음" card (dark 0.78), scene7 fortress -> ending question card. scene6 key / scene11 scale unused (no matching beat in the rewritten script; reserve for later eps).
- evid.py keep-mode: now hides empty cells too; table border ticks from neighbouring cells still leak on highlighted rows -> ep04 share rows need a manual crop.

## ep04
- Weakness found: hand-cropping was needed for the equity-statement row (border ticks from hidden cells). Fixed by composing label + number crops and painting stray white to the highlight colour.
- Improvement over ep03: leftover Seedream images get reused (build_ep slot now accepts a path) -> 2 of 3 cards have a real image instead of a code gradient.
- Improvement: evid beats with a short strip (SBC row) left a big empty window; split the line into evid (first half) + bars (second half). Apply to every single-row evidence beat from now on.
- Tried splitting the opening stat with the same evidence as the next beat -> duplicated image for 4.5s; reverted. Rule: never show the same evidence in back-to-back beats.

## ep10
- Improvement: tight.py crops phrase screenshots to the highlighted lines (snapped to blank rows) and narrower render width (330px css) -> paragraph evidence text ~40px instead of ~28px.
- Improvement: multi-year bars from three 10-Ks (470만→590만→750만) give a trend from primary filings, not a single number.
- Weakness: 4 evid beats in a row of similar white paragraph crops look samey; next ep alternate evid/stat/bars.

## ep05
- Improvement: alternated beat kinds (stat, bars, evid, card, bars, card, evid, card) after ep10's run of 4 similar crops; no two evidence screenshots back-to-back.
- Improvement: bars beat used for scale comparison (매출 vs 잔고, 공시 vs 프로포마) so the "pro forma" caveat is visible, not just voiced.
- Weakness: stat beats open ~3.5s on a static number (no motion beyond 2% push). Next: open with the evidence crop half and the stat half (frac split) when the evidence isn't reused later.
- Fixed: mixed "$7.57억" unit -> "7.57억 달러".

## ep11
- Improvement: the episode now shows the outcome (10-Q actual 135억 vs guide 110억 vs prior 67억) as a 3-bar build, so the open question rests on a checked result, not a claim.
- Fix in evid.py: table highlight now paints the td cells too (some filings give td their own green/grey background, which hid the orange row). Solid rgb(255,188,152) = same tone as before.
- Weakness: opening stat ~4s static again. ep06 onward: line 0 must be ≤2.5s of audio or split into two beats.

## ep06 (rewritten, no ranking)
- New script: Palantir Q2 2026 GAAP vs adjusted profit, reconciliation table shows SBC 2억 6,521만 as the gap. Ties back to ep04's "SBC is a cost" so the series has a through-line.
- Improvement: 3 kinds of primary evidence in one ep (highlights bullet, reconciliation table, computed stat with the division shown).
- Weakness: phrase crops of one-line bullets have no surrounding context; and the 2 closing cards run ~7.5s together. Next: end with only one card, put the penultimate opinion line over the last evidence beat.

## ep07 (rewritten, no option-slot scores)
- New script: three small caps compared only on 10-Q numbers (revenue multiple, operating loss direction), ends on one open question card (ep06 lesson applied: one closing card, not two).
- Improvement: evid.py `vw` option renders the filing at a narrower viewport so wide financial tables come out ~35% narrower -> bigger text after fit. Use vw 640 for any table with >2 numeric columns.
- Fix: a line naming two companies now shows both filings (frac split), not just the second.
- Weakness: 3 bars beats in this ep; bars look identical in style. Next: vary with an evidence-crop + stat pair.

## ep13 (no-score check passed; was already score-free in substance)
- Improvement: the open question is built from the filing's own wording ("Initially wholly owned") -> the ending is sourced, not rhetorical.
- Improvement: card / evid alternation (card, evid, evid, card, evid, card) keeps every image different; shortest ep so far (20.0s).
- Weakness: 3 phrase crops in the same serif style; ex99-2 crops for aip and own share a paragraph. Acceptable because a card sits between them.

## ep09 re-render (Seedream 1-5,7-9)
- Numbering matches the v5 prompts 1:1. scene1 chess darkened to 0.8 (busy), scene8 cropped (right 75% / bottom 75%, rescaled) to remove the top-left light slit + dark 0.62.
- Backport: one-line bullet crops now rendered at css width 230 + tight.py -> evidence text ~1.6x larger. Re-rendered ep09_us, ep06_rev, ep06_ni.

## ep08 / ep14 (rewritten, no scores)
- ep08: SpaceX 10-Q segment table (Starlink only profitable segment; AI capex 158억 in one quarter). Bars put the subject item last so the orange highlight lands on it (fixed: Starlink was grey, AI orange).
- ep14: three growth names compared only on 10-Q revenue + loss rows; Tempus needed two separate row crops (MD&A revenue table + income statement loss) stacked.
- Weakness (both): segment / wide tables still render ~30px text because the label column is wide; next step would be a "keep" mask on label width. Opening stat still ~3s.

## ep12 (rewritten from FY2021/FY2025 10-K)
- Improvement: found a stronger primary number while cropping (10-K FY2021: commercial contracts with investees total $767.9M) and promoted it to the headline. Lesson: read the paragraph around every crop.
- Weakness: three paragraph crops back-to-back (lines 1-3) - repeats the ep10 sameness problem. Fix later by turning line 3 into a stat beat.

## Motion pass (10/16 evening, all build_ep episodes)
- stat beats: count-up of every number in the main value (0.9s ease-out), 0.82→1.0 punch-in, orange underline sweep 0.6–1.2s, detail rows rise in one by one (0.9s+). `count=False` for years (ep10 "2006년").
- card beats: background push-in ~6% in the first 1.5s, title fade, main 0.84→1.0 punch-in, orange underline sweep.
- evid beats: crop eases in from 94% → 100% over 1.2s, with an orange underline sweep under the message.
- ep08/ep14 wide tables: evid.py `nolabel` + `keep` hide the filing's long label column and the six-month columns; squeeze.py removes the empty bands; Korean row labels drawn in Pretendard on the left (evid `labels`/`hdr`). Measured digit height ~40–45px (was ~25–30).
- ep10: line 5 is now a stat ("2006년", no count-up) followed by a tight one-line quote crop; the libraries crop is a tight quote too, so the run of four paragraph crops is broken up.
- ep12: the contract crop is a tight quote; line 3 is now stat ("7,280만 달러") + tight quote, so there are no longer three paragraph crops in a row.
- ep07 backport: squeeze.py on both table crops.
- ep02 not touched (separate build_v5 builder; its opener already draws the share-count line in over the first 2s).
- Interruption note: the box restarted during the batch; every episode had already finished (checked mtimes 17:21–17:32), and ep15 was re-run.

## ep04 share-count basis fix (10/16 23:00 KST, urgent)
- Bug: opener/narration/headline used shares outstanding (equity statement, 206,732,666 → 529,838,610 = ×2.6) while the bars and revenue-per-share used weighted-average basic shares (150,653천 → 500,709천 = ×3.3). Two bases, same label "주식 수", no explanation.
- Fix: ONE basis everywhere = 2Q weighted-average basic shares from the 10-Q income statement (same denominator as 주당 매출 $0.042 → $0.167). Headline "주식 3.3배 · 주당 매출 4배"; lines 0-1 re-voiced with Supertonic M1 ("평균 주식 수가 3.3배", "2분기 가중평균 주식 수예요"); opener evidence is now the income-statement Basic row; bars/titles say "가중평균 주식 수". The ×2.6 outstanding figure is no longer shown.
- Also disabled count-up on this opener (it flashed "×2.6" mid-count).
- LESSON: every repeated metric must use one basis across headline, narration, stat, evidence, bars and captions; if two bases are needed, label each explicitly. Count-up must not pass through a number that means something else in the episode.
- ep02_final_sheet.png regenerated from the current no-verdict out/v5/ep02.mp4 (ends on "10년 뒤에도 CUDA가 지켜 줄까요?"; no MONOPOLY).

## New series ep101–ep108 (2026-10-17)
- Percent-of-revenue is a clean single basis for cross-company margin comparisons (ep103); state that fiscal quarters differ (PLTR 6/30 vs SNOW 7/31).
- Backlog bases drift quarter to quarter (OAS/consolidated/reported/pro forma). Pick "reported" and say acquisitions are included (ep102).
- For a historical case, keep every number inside ONE filing (Kodak FY2011 10-K, 3-year segment table) to avoid restatement mismatches (ep105).
- Form 4: always count by transactionCode and read the footnotes; an "S" can be a company-run tax-withholding sale (ep107).
- Split cells such as "2,378,245(2)" need the exact cell text in keep.
- When gov/company pages block automated fetch (war.gov Akamai, anduril.com JS JSON), render a labeled "원문 발췌" HTML with verbatim text + URL/date and crop that; label it as an excerpt (ep108).
- SEIBro/KSD: TLS fails from the box. Needs a manual export via a real browser session (ep106 on hold).
- Set count=False on every stat headline in this series (no count-ups through intermediate numbers).
- Excerpt renders must be complete original sentences, matched character for character against the fetched source. Show the full URL at 30px or larger and the post date in the title. Never stitch two spans together (ep108 v1 did; fixed).
- war.gov blocks Playwright and default curl; curl with a full Chrome UA, Accept headers and --compressed works.
- Background images belong in /workspace/xshorts/v5_bg/epNNN (not v5/v5_bg).
- Seedream bg defects (ep104 scene0 "ND" track marking, flag): blur-fill plus feathered darkening, kept under the subtitle band. Original saved as v5/scene0_ep104_orig.png.

## Global (EN-first) switch (2026-10-17)
- From now on, build every episode in two versions: cfg/epNNN.py (KO) and cfg/epNNN_en.py (EN). Run `build_ep.py NNN --en` to get out/v5/epNNN_en.mp4; the KO file is copied to epNNN_ko.mp4, and the old epNNN.mp4 path is kept.
- EN narration: Supertonic M1, lang='en', steps 10, speed 1.0. Text goes through say.say_en ($xM/$xB → dollars, x → times, pp → points, Q2 → "Q two").
- Supertonic EN: the leading soft "H" ("How…") was trimmed by silenceremove at −45dB. EN now uses −62dB.
- Keep EN lines short (one clause each). Long number strings ("$1.935B") make 5–6s lines, so split them.
- The source line must fit at a readable size. Use the "Source: 10-Q (Q2 2026)" form and keep it under ~60 characters, otherwise it shrinks or clips.
- Numbers must match the KO version (same rounding); verbatim excerpts stay in the original English.

## Standard switch: ONE bilingual-subtitle video per episode (2026-10-17 12:53)
- Supersedes the two-version (_en/_ko) rule above. Each episode is ONE file, out/v5/epNNN_bi.mp4: English narration (Supertonic M1, lang=en), English on-screen text, and dual subtitles (English line, plus a smaller Korean translation directly under it with the same timing).
- Build with `build_ep.py NNN --bi`, using cfg/epNNN_en.py, which must define LINES_KO with the same length as LINES. Numbers in LINES_KO must match the EN line (unit wording only).
- Layout: EN line up to 58px; KO line Pretendard Medium 44px (36px floor, max width 960), both in one box near the window bottom. The bi build shrinks evidence crops (540px max, 420px with a URL) so the msg/URL never sit under the subtitle box. The disclaimer stays at 40px below the window.
- Check with v5/kochk.py (`python3 kochk.py NNN`) width checks before rendering, then one full-size frame per line.
