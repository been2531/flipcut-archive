# Tall short pipeline: opt-in flags + HostShort (v1, 2026-10-20 KST)

Both flags live in the episode's `video/projects/<slug>/<slug>-tall.clip.json` and are read by the existing
renderer (`cd /workspace/wt-pair1 && npm run -s render -- <clip.json>`, code in `packages/render/src/clip.ts`).
**If you leave them out, the output is unchanged.** Regression check on 10/20: re-rendering `humid-mist-tall` gave
the same video as the 10/17 render (PSNR = inf).
The standing rules still hold. The audio is stream-copied, so loudness and true peak stay as the mix made them
(−17 LUFS, ≤ −1.8 dBTP). The first frame keeps no text in the picture.

## 1. `loopEnd`: the last frame leads back into the first frame
```json
"loopEnd": true
"loopEnd": { "seconds": 0.5, "zoom": 1.0 }
```
- What it does: after the normal render, a post-pass cross-fades the last `seconds` (default 0.5, clamped to 0.2…dur/4)
  into **frame 0 of the same render**. The final frame equals the first frame, so a replay reads as one loop.
  Measured on the demo: the mean abs pixel difference between the first and last frame was 0.7 on a 0–255 scale.
- `zoom > 1` (for example 1.06) also eases the picture window from `zoom` down to 1.0. It is off by default because the
  window also holds captions and, on long titles, the wrapped punch line, which then ghost during the fade.
- Interaction with the end CTA: the silent CTA (line 10, last 2.0 s) is fully visible for the first 1.5 s.
  It then fades out with the cross-fade.
- Cost: one extra video encode (crf 16), about 10 s. The audio is copied.
- Writing tip: the loop works best when line 10 (CTA) and line 1 (the hook) connect as a sentence,
  for example …"저장해 둬" → "이 하얀 김, 깨끗한 걸까?".

## 2. `sourceLine`: on-screen source (agency name only)
```json
"sourceLine": true
"sourceLine": { "text": "질병관리청 2025", "start": 2.2, "end": 19.0, "position": "top-left" }
```
- What it shows: a small dark pill, `출처 · 보건복지부 · 질병관리청`, at the top-left inside the picture window.
  - It avoids the "AI 재현 이미지" label at the top-right.
  - It moves down automatically when a wrapped r3c1 punch title spills into the window.
- `text` defaults to `credit.text` with the AI and generator parts removed (anything containing AI, 재현, Seedream, Grok,
  Imagine, Higgsfield, 생성 or 이미지). If you pass your own text, give the agency only, with no URL.
- Timing: from `start` (default **2.2 s**, the Rule A safety-info start, so the opening frames stay text-free in the
  picture) until the end-CTA start (or `end`).
- The small credit line under the window stays as it is.

## 3. HostShort (반창곰 host) picture track — updated 2026-10-20 KST
The 삐뽀 placeholder host is retired. The library is now **반창곰** (12 real poses). The 삐뽀 files are archived in
`/workspace/next6/host/archive_pippo/` (public/host poses, anchors, manifest and demo; src/host v1; old tools).

Remotion code: `packages/kinetic/src/host/`
- `HostShort.tsx`: the composition. Also passes the previous cue's band-aid count.
- `HostLayer.tsx`: squash/overshoot on pose change, envelope bounce, seeded blinks (off for the bear: `eyes: []`), flip,
  contact shadow, rim light, and **`BandAids`**.
- `BandAids.tsx` (new): extra band-aids on the head. There are 5 slots in head-local units (`BANDAID_SLOTS`):
  right forehead, left forehead, vertical through the X, right ear, left ear. They follow head tilt, squash and flip.
  When the count rises, the new ones slap on (scale 1.7→1 with a wobble) 8 frames into the cue, then 5 frames apart.
- `ParallaxBackground.tsx`, `PropSlot.tsx`, `Mouth.tsx` (v2, off), `useEnvelope.ts`, `camera.ts`, `types.ts`

It is registered in `src/Root.tsx` as `HostShort` (props `{"timeline": "host/ep/<slug>/timeline.json"}`) and as `HostShortDemo`.
`public/host/demo/plan.yaml` is re-mapped to the bear poses. HostShort renders **only the silent 1080×1200 picture**.

### Pose library (`public/host/manifest.json`, `"character": "bancheonggom"`)
| id | pose | default roles |
|---|---|---|
| P01 | smug wave | hook (2nd), neutral |
| P02 | shocked, paws on cheeks | **hook** |
| P03 | proud thumbs-up | **right** |
| P04 | point upper-right | **tip** |
| P05 | arms crossed = no / forbidden | **warning** |
| P06 | thinking | neutral |
| P07 | palms-up offering (hand prop slot) | tip (2nd) |
| P08 | lying lazily (sleep / hibernate) | **sleep** |
| P09 | facepalm | **wrong** |
| P10 | teary sorry | wrong (2nd) |
| P11 | one finger, "one thing!" | **number** |
| P12 | wave goodbye / wink | **cta** |

`manifest.roles` = `{hook:[P02,P01], warning:[P05], wrong:[P09,P10], right:[P03], number:[P11], tip:[P04,P07], cta:[P12], sleep:[P08], neutral:[P06,P01]}`.

### Per episode
```bash
P=/workspace/wt-pair1/packages/kinetic/public/host/ep/<slug>; mkdir -p $P   # E0.jpg (twist plate), E1.png (cutout.py prop), label.png
python3 /workspace/next6/host/tools/envelope.py <voice.wav> $P/envelope.json --dur 21
python3 /workspace/next6/host/tools/host_timeline.py video/projects/<slug>/<slug>-tall.subs.json $P/plan.yaml $P/timeline.json   # system python3 (has yaml)
cd /workspace/wt-pair1/packages/kinetic && npx remotion render src/index.ts HostShort <O>/video.mp4 \
  --props='{"timeline":"host/ep/<slug>/timeline.json"}' --muted --concurrency=4
# then the unchanged mix + TP loop + mux, then npm run -s render -- <clip.json>
```
Working template: `public/host/ep/bear-demo/plan.yaml`, built with `/workspace/next6/host/test/bear_demo/build_bear_demo.sh`.
That script also places a soft "pat" SFX at each band-aid slap.

Plan entries, one per subtitle cue:
- Cue 0: `{full: E0, cam: punch}`
- Cues 1–8: `pose: Pxx` **or** `role: hook|warning|wrong|right|number|tip|cta|sleep|neutral`, plus `bg`, and optionally
  `prop`, `propSlot` (`hand`: P07/P04/P11 have real hand anchors; `side`; `center`, which covers the head, so prefer `side`),
  `flip`, `cam`, `bandaids: 0..5`, `bandaidAt`, `dim`.
- Cue 9: the CTA role (P12) with `dim: 0.6`.

`host_timeline.py`:
- refuses a pose used more than 2× in one episode, and refuses unknown pose, bg or role ids
- fills `role` with the first default pose that isn't used up and isn't the same as the previous cue
- carries `bandaids` forward
- warns about placeholder bgs

Band-aid story rule: the count only goes up during a "사고" episode. In a "제대로 한" episode, start at 1–2 and drop one at the
`right` cue. Removal has no animation yet; the band-aid just disappears at the cue cross-fade.

### Asset manifest
`packages/kinetic/public/host/`
- `poses/P01.png … P12.png`: RGBA cut-outs (rembg isnet-general-use, trimmed). Source: `/workspace/next6/host/poses/cut/`.
- `overlay/bandaid.png`: 560×176 single strip, drawn by `tools/make_bandaid.py` in colours sampled from the pose art
- `bgs/Bxx.jpg` and `bgs.json`: B01 부엌, B02 침실, B03 욕실, B04 거실, B05 겨울 거리, B06 현관 are real. B07–B10 are still placeholders.
- `anchors.json`: per pose, normalised 0..1 to the pose image
  - `head {x,y,rot,w}`: centre and tilt of the drawn X; `w` is a **normalised** X width, so band-aids have the same on-screen size in every pose
  - `face`, `muzzle`, `foot`, `hand {x,y,rot}`, `heightFrac` (keeps one pixel scale across poses; P08 lying is 0.43), `px`, `eyes: []`
  - Generated by `tools/bear_anchors.py` (colour/alpha detection). Hand-fixes go in `poses/cut/anchors_overrides.json`.
- `manifest.json`: poses, roles, overlay, bgs

To rebuild or reinstall after re-cutting a pose or editing overrides, run `tools/build_bear_library.py`. It is idempotent and
also syncs any real `host/bgs/Bxx.jpg`. `sync_host_assets.sh` still works for new bg plates.
`make_placeholders.py` now leaves the bear poses and anchors alone and only fills missing bg placeholders.

QC sheets are in `host/poses/cut/`:
- `QC_navy.jpg`: cut-outs
- `QC_anchors.jpg`: head/face/foot/hand marks
- `QC_bandaids5_*.jpg`: all 12 poses with 5 extra band-aids, rendered by Remotion from `public/host/test/anchors12.json`

### Test outputs (`/workspace/next6/host/test/`)
- `bear_demo_final.mp4`: 반창곰 demo on the multitap-heater voice/script. Full 1080×1920 through the existing renderer with
  `loopEnd` + `sourceLine`. Measured −17.1 LUFS and −1.8 dBTP true peak. **Not for upload**: the clip spec has
  `doNotUpload: true` and a `[TEST]` title.
- `bear_demo_video.mp4`: the HostShort picture only. `bear_demo_contact.jpg`: 12 frames.
- `host_demo_*`, `contact_sheet.jpg`, `flags_sheet.jpg`, `still_*.jpg`: the old 삐뽀 placeholder demo, kept for reference.
