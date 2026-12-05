# Japan 41 — National-coverage BrandMap storyboard

## Deliverable target

- Vertical 9:16, 1080×1920, 30 fps. Final episode target is **48.433 seconds** (about 48.4 s), rebaked from a measured Supertonic 3 M1 plan. The measured plan contains 44 spoken lines (hook + 41 brand names + outro + CTA) and 32.595 seconds of speech. `japan_brands_41_audio_measurement.json` retains the per-line timing plan; the render input is `japan_brands_41_national_coverage_episode.json`.
- Coverage: 41 selected brands/entities across **41 distinct Japanese prefectures**, ordered Hokkaido to Okinawa. This is 41 of 47 prefectures, not complete 47-prefecture coverage. The six omitted prefectures and selection reasons are in `japan_brands_41_national_coverage.json`.
- Location rule: each selected item uses the official company/head-office address and evidence URL in the selection dataset. The displayed camera anchor is a representative seat derived from the real ISO-coded prefecture polygon; it is not a company-specific coordinate or an invented pin.
- Asset rule: show the exact Latin-script name in neutral typography. Do not imitate a proprietary logo. Use an image only after exact brand identity, file-level rights, provenance, quality and attribution are documented. The current per-brand manifest records text fallback for all items; no image asset is cleared for this render.
- Wordmark geometry: each mark is anchored inside its actual prefecture. This episode explicitly allows up to 5% of the rendered glyph alpha-ink area outside the polygon for readability; actual alpha-mask overlap is measured by QC. During the individual brand beat, target width is at least 360 px and height at least 60 px. During the national pullback the mark scales with the map and may become too small to read; do not enlarge it as a fixed overlay or move it to a false location.

## Shot plan

| State | Picture and motion | Wordmark, caption, audio |
|---|---|---|
| Hook, 0–2.26 s | Whole-Japan satellite view and `41 BRANDS / 41 PREFECTURES`. No prefecture is pre-filled. | Measured hook narration; title clears before the first brand arrival. |
| Brand sequence, 2.55–41.952 s | Move north-to-south between polygon-framed views keyed by real Japan Admin-1 ISO codes. Each verified prefecture fills on its first arrival and remains filled. | Show exactly one active Latin-script wordmark at a time on its highlighted prefecture. Synchronize its appearance and the `Brand — Prefecture` caption with the brand-name-only voice line. No cards, leaders or Japanese-only labels. |
| Final brand hold, 41.952–42.654 s | Hold on Okinawa through the end of the measured `Orion Beer` narration, with a short 0.15 s visual linger. | `Orion Beer` remains fully readable at its local beat scale until the spoken line ends. |
| National pullback and hold, map arrival 44.352 s; video ends 48.433 s | Pull back smoothly to Japan while preserving all 41 fills. The six unselected prefectures remain unfilled. | The final active `Orion Beer` wordmark remains attached to its true Okinawa seat through the pullback and final hold, scaling down with the map. It must not be screen-fixed, relocated or replaced by a detached callout. The measured outro narration is 44.452–46.631 s; CTA narration is 46.781–48.072 s, leaving 361 ms before the last frame. |

## Editorial and QC constraints

- Validate 41 unique selected ISO codes against the actual Japan Admin-1 boundary set and the HQ/prefecture evidence in `japan_brands_41_national_coverage.json`. Never reassign an entity to a different prefecture to increase coverage.
- The fill is keyed by ISO code and drawn once on first arrival. Repeated arrivals and camera cuts must not reset or double-paint a previously filled prefecture.
- Wordmark policy is `active`: only one brand mark at a time. The final mark stays active through the national hold (`logo_off` is after the 48.433 s end), and is geospatially locked. Minimum width/height apply to the individual brand beat; they do not require a geographically false large label at national scale.
- Strict pre-render QC covers unique ISO codes, actual polygon/alpha-ink overlap (maximum 5% outside), interior anchor, active-mark count, minimum mark width/height at the brand beat, caption safe area, cumulative fill persistence, final-map coverage, camera motion, TTS overruns and media duration.
- The referenced YouTube Shorts URL could not be reliably inspected frame by frame in this run; prior automated analysis output conflicted with the user-provided description. This storyboard uses the user's description as the reference brief and does **not** claim that the source video was visually learned or reproduced frame-for-frame. The production goal is a measured, reproducible implementation of the stated roughly 48-second, sequential-prefecture and whole-Japan-reveal structure.
- Keep downloaded reference footage, temporary render logs, mockups and frame sheets out of the PR. Include only reusable code, verified episode data, documentation and the per-brand rights-status manifest.
