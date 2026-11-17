# Pro-style study: finance/tech explainer shorts on X (and Korean shorts), compared with ep02 v3
Date: 2026-10-16. Researcher: Grok Bot. Bottom line: **v3 reads amateur mainly because it's a code-drawn infographic slideshow. The finance videos that get views on X are built on real-world evidence: footage, charts, filings and headlines.**

## 1. Sample and method
- **X search** (x `search_posts_all`, has:videos, relevancy, since 2025-10): queries were NVIDIA/NVDA + buyback/dilution/share count (EN), 엔비디아/자사주/주식/희석 (KO), and "explained"/"here's why" + stock (EN).
- **Downloaded 11 videos with yt-dlp** (in `/workspace/xshorts/study/`). The top performers by impressions:

| # | Account | Impr / likes | Format |
|---|---|---|---|
| A | @MikeLongTerm (AMD thesis) | 121k / 117 | 16:9 broadcast clip (CNBC-style lower thirds, live ticker) + panel footage |
| B | @trylimitlessfin (NVDA largest buyback) | 20.7k / 29 | 16:9 chart screen-recording with a round facecam bubble, red headline |
| C | @kitttttty_ma (KR semis) | 4.7k / 57 | **Korean news-short template**: black 9:16, 2-line headline on top (orange line 1, white line 2), 16:9 real B-roll in the middle, date stamp, white subtitle on a dark box |
| D | @BtcPicture (엔비디아 FCF 50% 환원) | 5.5k / 10 | Vertical phone footage of the keynote stage + big Korean translated subtitle in a rounded black box |
| E | @EMoneyYouTube (Nvidia buyback) | 369 | Talking head, word-by-word white ALL-CAPS caption with a black stroke, centre-low |
| F | @DeFi_Hanzo (S&P bubble) | 17k / 42 | Chart screenshot (long-term index line) + presenter cut-out |
| G–K | BtcPicture podcast, briteresi, darvinxq, MikeLongTerm#2 | 2k–204k | Podcast/lecture/stage clips with subtitles |

- **YouTube Shorts** (슈카월드 /shorts top 1.8M views, How Money Works, CNBC shorts): I listed them but **couldn't download them**. YouTube requires sign-in, and our YouTube cookies are approved only for research audio, so I didn't use them for video. Their notes below come from titles and general knowledge, not frame analysis.
- **Frame grids:** `study/all_a.png` and `study/all_b.png` (12 frames per video, one row pair per video); full-size detail frames in `study/detail.png` (C, E, D).
- **Cut counting:** ffmpeg scene detection (threshold 0.15–0.3).

## 2. Breakdown (what high-engagement examples actually do)
| Dimension | What the examples do |
|---|---|
| Layout | KR finance shorts: **black 9:16 frame, 2-line headline fixed at the top for the whole video**, 16:9 or 4:5 footage in the middle, subtitle box over the bottom of the footage. EN on X: often plain 16:9 clips (X doesn't penalise landscape) |
| Fonts | Heavy Korean gothic (Gmarket Sans Bold / Pretendard Black type) for headlines; medium-weight subtitles. EN: Impact/Anton-like condensed caps for word captions |
| Colour | Headline line 1 in **orange/red (#FF5A1F-ish)**, line 2 white, on pure black. Subtitles white on a semi-transparent black box, or white text with a thick black stroke. Accents are few; the footage provides the colour |
| Numbers & charts | **Real artefacts**: broadcast tickers, TradingView/Yahoo screenshots, screen recordings of charts, IR slides, news headlines, filings. Numbers appear as the headline itself ("40조 환원") or in the subtitle. I saw no hand-drawn vector bar charts in any top sample |
| B-roll | Real: aerial of the fab, keynote stage, press photos, interview footage. It's the main source of credibility |
| Transitions | Mostly **hard cuts**. No whips, no zoom punches, no glow. Pros don't decorate |
| Caption style | Either a big subtitle box (2–4 lines, KR) or word-by-word kinetic caps (EN) |
| Pacing | Scene changes are **slow** (0–0.12 cuts/s measured; C had 5 cuts in 47s). Energy comes from the voice and from the content changing inside the footage, not from cuts |
| Voice | **Human** every time (anchor, CEO, presenter, podcast). No TTS among the high-engagement samples. TTS shows up in low-performing auto-channels |
| Music | Often none, or a faint bed. Loudness ranged from −29 to −15 LUFS; nobody relies on music |
| Ending | No CTA cards. The video just ends or loops. The CTA sits in the post text |

## 3. Why ep02 v3 reads amateur (blunt)
1. **Zero real evidence on screen.** Every frame is a drawn shape (dots, pie, lock icon, gauge). The examples earn trust with real charts, filings and footage. Ours looks like a template app.
2. **The decoration is template-like:** particles, grids, glow rings, a whip on every cut, punch-ins, a progress bar. Pros use hard cuts on real material. Our motion reads as "Canva/CapCut preset".
3. **The TTS voice** is the strongest amateur signal for anyone with sound on, and none of the top samples use one.
4. **Icon metaphors replace facts.** A shrinking pie or disappearing dots (labelled 개념도) tells the viewer nothing they can verify. Pros show the actual number source (the 10-Q line).
5. **Inconsistent layout:** headline, big graphic and caption all move around each scene. Pro KR shorts keep a fixed frame (headline top, media window, subtitle) so the eye never hunts.
6. **Too many colours and fonts** (green, red, cyan, yellow, purple and orange backgrounds; BlackHanSans + Pretendard). Pros use 1 accent colour + white on black.
7. **The CTA card** with a fake button and cursor is a YouTube habit. On X it reads as low-effort, and the last 2s is wasted.
8. **The hard cuts every ~1.2s** don't help retention when nothing new is shown; they add noise.

## 4. Proposed pro-level spec (code + Seedream, no real faces or logos)
**Format: "KR finance news-short" template**, which is the most transferable format and doesn't need people.
- **Frame:** 1080x1920, pure black #000.
- **Top headline:** fixed at y≈150–420 for the whole video, 2 lines, Pretendard Black (or Gmarket Sans Bold) at 88–100px. Line 1 in accent orange #FF6A1A with the hook number ("주식 수 −0.8%"); line 2 white ("AI 1등 엔비디아가 한 일"). It appears complete at frame 0, which gives the muted hook for free.
- **Media window:** 1080x1080 (or 1080x810, 4:3) centred at y≈480–1560. Sharp edges, no rounded panel, no glow. A small date/source stamp sits top-right inside the window, Pretendard Medium 34px, white at 80%.
- **Subtitle:** inside the bottom of the window, white Pretendard Bold 58–64px, with a 6px black stroke or a 70% black box, 1–2 lines. Keyword in accent orange, not yellow.
- **Palette:** black, white, ONE accent (#FF6A1A); red/green only on the chart line itself.
- **Media per beat** (one asset per sentence, 2–3s each, **hard cuts**, slow 3–5% Ken Burns on stills only):
  1. **Real filing evidence (code, no logo):** render the actual NVIDIA 10-Q share-count line from SEC EDGAR as a document crop. Headless Chrome is at `/usr/bin/google-chrome`. Use the table page only (it has no logo), add an animated yellow highlighter sweep over the number, then zoom in. This one asset does more for credibility than all of v3.
  2. **Real data chart (code):** a clean TradingView-style line of quarterly diluted share count from the 10-Q/10-K series. Thin 4px line on dark grey, axis labels, a single labelled end point, drawn left to right over 1.5s. Use real data points; no "개념도" curves.
  3. **Seedream photo-real B-roll** (unlimited) for the abstract beats: an unbranded GPU die macro, a server-hall aisle, a printing press (for 주식 발행), a vault tray (자사주 매입), developer desk monitors with blurred non-text code. All dark, no people, no logos, no readable text.
  4. **Headline-style text cards** in place of icons: one statement per card, e.g. "번 돈으로 자사주 매입", white on black inside the window, like a news chyron. No pie or dot metaphors.
- **Motion:** only (a) the chart line draw, (b) the highlighter sweep, (c) slow Ken Burns, (d) counters where a real number lands. Drop particles, grid backgrounds, glow rings, whips, punch-ins and the progress bar.
- **Pacing:** 2–3s per visual, hard cuts. Total 20–25s.
- **Voice:** a human voice is the single biggest upgrade. Options: (a) 중현 님 records the 12 lines on a phone (about 2 minutes); (b) a higher-quality Korean neural voice. Supertonic M1 isn't good enough. **This can't be solved with images.**
- **Music:** very faint (−24 to −26 dB under voice) or none; −16 LUFS integrated. Muted viewers get everything from the headline and subtitle.
- **Ending:** no CTA card. Hold the final verdict frame ("판정: MONOPOLY", plus "출처 NVIDIA 10-Q 2026 · 투자 권유 아님" at 40px) for 1.5s, then a hard cut so it loops cleanly. Put "팔로우" in the post text.

## 5. What can't be done under the constraints (honest)
- **Real footage of NVIDIA or Jensen (keynotes, fabs, broadcasts)** is what most top X finance clips use. It's banned for us (faces, logos, rights). Seedream B-roll is a partial stand-in and will still look "stock".
- **Human presenter / facecam** isn't possible (no real faces). The data-first news template is the best faceless alternative.
- **Human voice** needs the user's recording or a better TTS. Code and images can't fix it.
- **Real broadcast tickers/logos** (CNBC style): no. A neutral ticker strip we draw ourselves is possible but adds little.

## 6. Files
- Study videos: `/workspace/xshorts/study/*.mp4` (11, research only, not for reuse)
- Frame grids: `/workspace/xshorts/study/all_a.png` (C/D/B/F/E/A), `/workspace/xshorts/study/all_b.png` (podcast/stage/presenter samples), per-video grids in `/workspace/xshorts/study/grids/`, detail frames `/workspace/xshorts/study/detail.png`
- Our v3 for comparison: `/workspace/xshorts/out/v3/ep02_sheet.png`, `/workspace/xshorts/out/v3/ep02_4fps_sheet.png`
