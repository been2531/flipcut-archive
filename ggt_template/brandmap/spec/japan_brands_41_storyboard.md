# Japan 41 — National-coverage BrandMap storyboard

## Deliverable target

- Vertical 9:16, 1080×1920, 30 fps. The initial target was about 48 seconds. The measured Supertonic 3 M1 narration currently needs 55.865 seconds of speech and a complete, collision-free timing plan of 64.3 seconds; this is longer than requested and needs the user's direction before final rendering.
- Coverage: 41 selected brands/entities across **41 distinct prefectures**, ordered from Hokkaido to Okinawa. This is a 41-of-47 prefecture coverage result, not a claim that every prefecture is represented. The six exclusions and their reasons are preserved in `japan_brands_41_national_coverage.json`.
- Location rule: use the official corporate/head-office or registered-head-office basis in the evidence record. Explicit multi-head-office and parent/subsidiary caveats remain visible in the record and description. No company-specific latitude/longitude or fabricated ward-level pin is required.
- The on-map wordmark is exact brand text from the evidence record. It may use a verified logo asset when one is cleared; absent that, render the name as typography and do not invent a logo.

## Shot plan

| State | Picture and motion | Wordmark, caption, audio |
|---|---|---|
| Hook, about 0–4.7 s | Whole-Japan satellite view and the title `41 BRANDS / 41 PREFECTURES`. No prefecture is pre-filled. | Measured intro narration lasts 4.148 s; the title clears before the first brand beat. |
| Brand sequence, 4.878–59.533 s | Travel north to south through the 41 selected ISO-coded prefectures. Each verified prefecture fills on its first arrival and stays filled. Regional cuts avoid asking a long pan to complete inside each beat. | Show **one active brand wordmark at a time**. Keep it inside the highlighted prefecture when it clears the readable-size threshold. When the true polygon is too small or tapers sharply, use a leader-linked callout anchored to its geometry-derived seat. Sync the wordmark and `Brand — Prefecture` caption to the measured voice line. |
| Pullback and whole-map hold, 60.004–64.3 s | Pull back to Japan and preserve all 41 fills. The six unselected prefectures remain unfilled; do not paint them merely to make a complete-looking map. | Fade the active wordmark before the whole-map hold. Close with `41 brands · 41 prefectures` and a CTA. |

## Editorial and QC constraints

- The evidence dataset is `japan_brands_41_national_coverage.json`; the render input is `japan_brands_41_national_coverage_episode.json`. The episode input carries official ISO codes, source links, sequence, captions, camera framing targets, and provisional timing. Camera framing targets are derived from prefecture polygons and are not company HQ coordinates.
- Validate that the selected ISO codes are unique, resolve to the Japan Admin-1 boundary set, and correspond to the official region stated in the evidence record. A company is not mapped to another prefecture simply to increase coverage.
- The fill is keyed by ISO code and drawn once on first arrival. Repeated arrivals or camera cuts must not reset or double-paint a previously filled prefecture.
- The active-wordmark policy replaces the previous brand when the next beat starts; the old 41-logo accumulation deck is not used for this episode. At `logo_off`, all brand marks are gone while the 41 fills remain.
- Every callout must point to a point inside the true prefecture polygon. It identifies the prefecture only and does not imply an exact street address or HQ point.
- Measure TTS takes first. The first complete 44-line measurement produced 55.865 seconds of speech and a 64.3-second timeline. `japan_brands_41_audio_measurement.json` records those measured takes. The episode spec has been rebaked from those measurements; do not report the original 48-second estimate as achieved. Keep speech intact and re-measure if the narration is revised.
- QC checks one beat per selected entity, 41 unique prefecture codes, source coverage, cumulative fill persistence, exactly one visible active wordmark, wordmark containment or valid callout, subtitle safe area, TTS overruns, audio/video duration, and final-map coverage. Keep raw footage, downloaded reference video, and analysis logs out of the PR.
