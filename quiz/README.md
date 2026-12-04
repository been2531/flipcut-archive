# 3-Second Quiz (② 국기·로고 3초 퀴즈)

A vertical quiz line that sits **beside** the FlipCut map factory, not inside it.
One image, three seconds, one answer — the loop `@CyanQuizz` proved (18.1만 구독 ·
27편 · 국기 퀴즈 974만 회 · 좋아요 38만 · 댓글 26,633). Nothing here touches the map
camera, the boundary module or the documentary bed; the only factory inputs are
the fonts, the Blue Marble plate and `ggt_template/modules/globe_proj.py` (the
space-and-planet backdrop), plus `modules/narrate.py` for the voice and loudness.

```
quiz/
  engine.py        frame grammar + QC (header, title, card, gauge, answer, outro)
  audio.py         bed + tick/bell/boom, cached TTS lines, mix, encode, mux
  render.py        build CLI: spec → mp4 + report (+ review sheet)
  paths.py         paths, fonts, shared inputs
  spec/            one JSON per episode (flag / logo / shape)
  assets/          flags, logos, country silhouettes, manifest.json (licences)
  tools/           fetch_assets.py (Wikimedia Commons), build_shapes.py (NE rings)
  tests/           unittest suite (specs, plan, frames, audio)
  QA/              review sheets + build reports for the three pilots
  build/           output (mp4/wav/sheet) — git-ignored, media goes to Releases
```

## The format

| segment | length | on screen |
|---|---|---|
| intro | 2.0 s | title, gold rule, hook, "6 QUESTIONS · 3 SECONDS EACH" |
| question ×6 | 4.05 s | card + 3 s gauge (3-2-1) → answer (0.18 s slide) held 1.05 s |
| outro | 2.6 s | "HOW MANY DID YOU GET? / 6 · COMMENT YOUR SCORE" |

1080×1920 · 30 fps · h264 yuv420p + AAC 192 kbps 48 kHz · **28.9 s** per episode.
Everything but the two spoken lines is generated in-repo (CC0): a 100 BPM pulse
bed, a tick on each countdown second, a bell on the answer, a low boom at the cut.

Difficulty tiers escalate EASY → MEDIUM → HARD → BRUTAL in every episode, and the
progress rail (6 segments under the header) makes the escalation visible.

**Logo hiding** (spec `reveal.mode`):
- `silhouette` — the mark as one flat fill, colour on reveal.
- `mask` — a paper curtain covers one side (`side`, `frac`) and retracts inside
  the card on reveal.
- `window` — only a narrow slice of the mark is visible (`frac`), the window opens
  on reveal. The Brutal slot uses this.

## Build

```bash
python3 quiz/tools/fetch_assets.py           # flags + logos from Commons (cached)
python3 quiz/tools/build_shapes.py           # silhouettes from Natural Earth rings
python3 -m quiz.render --all --sheet         # 3 episodes + review sheets
python3 -m quiz.render logo_quiz --no-tts    # one episode, bed + SFX only
python3 -m unittest discover -s quiz/tests -t . -v
```

`render.py` refuses a spec that fails `engine.validate` (question count 4–8,
unique answers, tier spelling, logo reveal mode, spoken lines present). A build
writes `build/<id>.json` with the cut plan, duration, LUFS, true peak, frame QC
and render time, so a rerun can be diffed against the previous one.

Voice: Supertonic M1 through `ggt_template/modules/narrate.py` at speed 1.05,
synthesised once into `assets/audio/<id>_line{0,1}.wav` and reused (that cache is
git-ignored). Without `/workspace/venv-supertonic` the build still renders and
says `voice_notes: supertonic runtime missing`.

## QC gates

- `engine.qc_frames` scans every 0.2 s: no blank frame (outside the 0.45 s closing
  fade), card contrast ≥ 4, answer band luminance < 78 (type on a dark backdrop).
- Audio targets −14 LUFS integrated with true peak ≤ −1.0 dBTP (`narrate.loudness_to`).
- The sheet (`--sheet`) shows intro, every count, every answer and the outro plus a
  gauge strip at 0.5 s steps — the eyeball pass the owner asks for.

## Assets

`assets/manifest.json` records, per file, the Commons title, file page, licence
string, artist and the sha256 of the bytes used (flags and brand marks are
public-domain files; the marks are used as plain infographic subjects). Country
silhouettes are rendered from the repo's Natural Earth rings — no third-party art.

Adding an episode is a spec: pick 6 assets, answer + one-line detail + tier, and
the same grammar, gauge and audio come for free.
