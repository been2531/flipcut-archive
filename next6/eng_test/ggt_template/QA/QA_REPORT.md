# Factory module harvest — visual scores vs ref4 (OwwIxhPXheI)

Scored side-by-side against `/workspace/research/ggt_refs/frames/ref4_6fps` (`f_0025` mute+fire, `f_0055` amber rings+date, `f_0169` crimson fill+red pins). Bar is ref4 look, not “7/10 good enough.” Scores are honest; none were inflated to 9.

Sheets: `QA/{network,flow,heatmap,timeline,boundary,label,camera,story}_vs_ref.jpg`
Samples: `samples/sample_{network,flow,heatmap,timeline,boundary,label,camera}.mp4` @ 30 fps
Contact sheet: `MODULES_sheet.jpg`
Blocking QC (`modules.qc.run_demos`): all 8 clips `n_block=0`

## Scores

| Module | Score | What matches ref4 | What still misses 9 |
|---|---|---|---|
| Network | 8.5/10 | Big red ring pins (D≈110 px) read like f_0169’s rising-sun hubs; travelling library plane; Alexandria cut holds with red-dashed links + CAM_REACT_DIVE; tilted camera. | No mute/faction backdrop (pins sit on raw sat); leftover cyan stubs at frame edges. |
| Flow | 8.5/10 | Thick amber fork (Suez vs Cape), library cargo ship ~17% W, Hormuz caliper “39 km”, tilt, staged draw-on. Rectangular seq-lightup boxes were removed after they painted square blobs. | 1.5° A* still jags through the Red Sea; caliper can overlap the route stroke. |
| Heatmap | 8.5/10 | Grey muted outside (desat 0.82 / dim 0.70), bold saturated Nile fill, 4 px white outline, 3 amber target rings, “Cairo 11.9M” after land. | Delta is still a kite hull of NE cities (no country shapefile); not f_0169’s political-border tightness. |
| Timeline | 8.5/10 | Year pill ≈ 9% H, DATE_FLIP 2023→2024, geo-anchored + clamped, drives one persistent Flow. | Demo uses a red year pill, not f_0055’s gold “August 9, 1945” title (that lives on Label). |
| Story | 8.5/10 | `compile_story` + `call_module` emit Timeline+Flow; CLOSE_PULLOUT bumps close hd to 1.8× (95→171); POST_LAND offsets year keys +0.25 s. | Same visual as the timeline clip; beat JSON does not yet stage rings/stamp/medallions (API is ready). |
| Boundary | 8/10 | Mute + crimson FactionTint + white outline (f_0169 language); steamroll advances red markers and a contact smear over ≥ 2 s. | Markers are plain discs, not rising-sun pins; path is a stand-in Sinai line, not a real border polygon. |
| Label | 8/10 | `August 9, 1945` date title, prohibition stamp, kinetic sentence, Hirohito/Truman medallion pair, rings. | Medallions are flat placeholder busts (no library portraits); the date pill covers the subject instead of growing out of the rings like f_0055. |
| Camera / Director | 8.5/10 | Glide roll ~4.5 °/s (CAM_TILT_ROLL); legal DIVE_THROUGH into Cairo (28→9 hd); mute + fill stay locked to the dive; rings after land. | Mid-dive bank is steep (black corners at t=6.8 s); date chrome appears during the glide because Timeline.active shows the first key early. |

Nothing scored 9. Reaching a true 9 on Heatmap/Boundary needs real subject rings (country/coast shapefiles, not a city-point corridor). Flow 9 needs a finer sea grid or a visually smoothed draw that still passes `SEA_ROUTE`. Label 9 needs portrait medallions and a gold date that sits *beside* the rings, not a pill that covers them.

## Techniques landed (HARVEST_SPEC top 20)

1. CAM_TILT_ROLL — `HOLD_ROT_DEG_S=0.55`, `glide_roll` 4.5 °/s, QC `CAM_ROLL`
2. DIVE_THROUGH — `plan_glides` accepts `{dive_through: true}`, stretches ≥ 0.75 s when scale > 4×
3. MUTE_OUTSIDE — land-only, default desat=0.82 / dim=0.70 / 4 px outline
4. TARGET_RINGS — n=3, outer 240–320 px, stroke 5, amber, spin 20 °/s
5. FACTION_TINT — japan/red, ussr/yellow, usa/blue; ocean clipped; alpha 0.55–0.85
6. FRONT_STEAMROLL — marker rows + ≥ 2 s advance + CAM_REACT
7. POST_LAND_CHAIN — story year keys at t_land+0.25
8. CAM_REACT_DIVE — `zoom_log` / `dive_react` on network cuts (peak ~32 %/s)
9. SEQUENTIAL_LIGHTUP — records `e['_seq_crossed']` (no bbox paint after visual fail)
10. NODE_WEIGHT + CUT_HOLD — D 90–130, red ring pins, cut ≥ 1.2 s, dive react
11. CHOICE_FORK — Suez vs Cape drawn together
12. CURVED_THREAT — `extras.CurvedArrow` (bulge ≥ 0.15, stroke ≥ 14)
13. COUNT_GRID — `extras.CountGrid` flat silhouettes, n≥12
14. PROHIBITION_STAMP — D 160–200, spring pop
15. DATE_FLIP — `1945-08-09` → “August 9, 1945”; pill 7–11 % H
16. MEDALLION_PAIR — dual faction discs, thin grey ring, name pill
17. KINETIC_SENTENCE — 3–8 words, fs≥36, CAPGAP
18. CLOSE_PULLOUT — compile_story enforces close hd ≥ 1.8× previous
19. CHOKE_CALIPER — opposite-coast ticks, number ≥ 42 px, hidden if off-screen
20. LIBRARY_PROP — airplane on network, cargo ship on flow (S/M/L 11/15/19 % W, up to 17 % here)

Do-not-harvest respected: no Esri tiles, no ZOOM/PAN cap raise, no hold-zoom, no slanted labels, no leader lines, no Coggnize watermark, counts stay flat.

## Episode API (ready — episode folders not touched)

`modules.story.call_module(engine, action, t0, t1, focus=, host=, **kw)` and `compile_story(beat.json)` both emit the same elements. `scenes.py` can also import constructors (`Network`, `FlowRoutes`, `Heatmap`, `Timeline`, `MuteOutside`, `FactionTint`, `FrontLine`, `Steamroll`, `TargetRings`, `Stamp`, `CountGrid`, `Medallion`, `KineticTrail`, `Caliper`, `CurvedArrow`) and `plan_glides` / `pose_at`. Camera is the beat `focus` plus optional `dive_through: true`.

## Full-73 s refmeasure

Original AV1 would not decode in OpenCV; transcoded with libdav1d → `ref4_OwwIxhPXheI_full_h264.mp4` (72.97 s). Re-ran `refmeasure.py ref coggnize_japan1945 … --group cog --types borders,why,people` into the factory `refs_metrics.json` only (GGT primary thresholds untouched).

Recorded: `cam_moves_per_10s=3.02`, `moving_frac=0.856`, `zoom_pct_s_median=2.96`, `glide_dur_med=0.67`, `hold_ratio_max=1.055`, `settle_delay_ms=533`, transitions `dive_zoom_through=3`, `hard_cut=2`, `whip_blur=0`.
