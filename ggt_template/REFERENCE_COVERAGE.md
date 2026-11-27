# REFERENCE_COVERAGE

Read-only audit of whether GlobeFlip reference-analysis findings actually live in the factory modules, and whether the Red Sea pilot uses them the way the references and the owner's house rules require.

- Date: 2026-11-11 (Asia/Seoul, KST)
- Worktree: `ggt_template/` on `box/ggt-factory-modules-ready`
- Audit written this morning; first-pass P0 and second-pass P0/P1/P2-cheap module/story fixes implemented the same day (Asia/Seoul). Approved VO/caption/title were not rewritten.
- 17 harvest proofs re-run after those fixes: 4/17 absolute pass, SSIM Δ = 0 vs `43588fc` (within the frozen drift bar).
- Same day, later (Asia/Seoul): layout solver (pill safe-area + slam clearance + per-toponym dedupe), named-country framing with on-frame cover/flag-contrast gates, loop-rhyme camera (last close returns near hook), CLOSE_PULLOUT scores the largest zoom-out so a hook-rhyme zoom-in is allowed, BTR pairs by beat genre (2-col, ≥360 px tiles). 17 proofs via `render_overlays(load_register())`: 4/17 absolute, SSIM identical to `252b32d`. Approved VO/caption/title unchanged.
- Own-channel uploads were **not** used as a quality bar (owner correction t1046u). Comparisons are against high-performing **reference** videos.

## How to read the status

| Status | Meaning |
|---|---|
| **OK** | Implemented in a factory module, a harvest proof frame exists, `compile_story` / `call_module` can invoke it, and `REFERENCE_APPLIED` has a checker for that row. |
| **PARTIAL** | The drawing code (and usually a proof) exists, but wiring, the checker, or the reference behaviour is incomplete. |
| **MISSING** | Not in the factory modules (it may still exist in the older template `anim.py`). |
| **SKIP** | Observed in a reference and deliberately not harvested (licence, house rule, or QC forbid). Not counted as a gap. |

An OK row can still be **misused** or left unused in an episode. That is covered in the per-shot section, not by downgrading the module itself.

---

## Counts

Harvestable rows in `HARVEST_TRACE.md`: **51**
(1–20, A–J, GGT-1/2/2b/2c/3/4/5/6, EXIST-1–9, REF3-1, REF2-1, REF1-1, REF1-2)

| Bucket | Count |
|---|---|
| OK | 40 (24 original + 16 that only lacked a checker) |
| PARTIAL | 11 |
| MISSING (inside the 51 harvest rows) | 0 |
| Intentionally not harvested (X1–X9) | 9 (SKIP) |
| Extra house-rule / analysis findings **not** given their own harvest row | 5 (now all **OK**) |

**Combined list used for the user-facing totals (51 harvest + 5 extras = 56):**

- **OK 45**
- **PARTIAL 11** (rows whose visual/measurement bar is still richer than a presence checker: 3, 5, 6, 7, 9, 11, A, I, GGT-2b, GGT-2c, REF1-1)
- **MISSING 0**

Proof spot-check: 41 named harvest-proof stills cited below were present under `QA/harvest_proof/` (59 jpgs in that folder). `QA/flow_copy_overlay.jpg` and `QA/flow_cloud_crop.jpg` are also present.

---

## A. Harvestable techniques

| ID | Technique | Module evidence | Proof | Wired via `compile_story` / `call_module` | `REFERENCE_APPLIED` checker | Status | What's needed to close |
|---|---|---|---|---|---|---|---|
| 1 | CAM_TILT_ROLL | `core.plan_glides` / `core.glide_roll`; `GLIDE_ROLL_DEG_S=0` (harvest 4.5), `HOLD_ROT_DEG_S=0` (harvest 0.55), `GLIDE_ROLL_MAX_DEG=8` | `QA/harvest_proof/camera_{copy,ours}_t4.0.jpg` | Automatic on every glide | Yes (`max \|roll\|` cap + corner mean) | **OK** | House default is now locked. Harvest/copy keeps the frozen roll. `check_camera` fails an unrequested dwell bank. |
| 2 | DIVE_THROUGH | `core.plan_glides` key `dive_through=True` | `camera_{copy,ours}_t9.2.jpg` | Beat flag `dive_through` | Yes (beat/focus `dive_through`) | **OK** | Checker is a presence/flag test; a measured no-whip duration bar can still be tightened. |
| 3 | MUTE_OUTSIDE | `boundary.mute_outside` / `MuteOutside` | `heatmap_*_t4.0.jpg`, `network_*_t4.0.jpg` | `engine: boundary, action: mute` | Yes, but it only looks at `network.mute` + rings, not a `MuteOutside` element | **PARTIAL** | Checker should measure outside-vs-inside saturation on the still, as `HARVEST_SPEC` specified. |
| 4 | TARGET_RINGS | `extras.TargetRings` | `label_*_t4.0.jpg`, `camera_*_t9.2.jpg` | `engine: rings` | Yes (TargetRings present) | **OK** | Outer-px / post-land timing can still be tightened. |
| 5 | FACTION_TINT | `boundary.FactionTint` / `fill_rings` | `boundary_*_t4.0.jpg` | `engine: boundary` default action (tint) | Yes (tint/fill elements) | **PARTIAL** | Still a colour wash, not a flag texture — `FlagFill` is the named-country path. IoU-on-still can be tightened. |
| 6 | FRONT_STEAMROLL | `boundary.FrontLine` + `Steamroll` | `boundary_*_t4.0.jpg` (pins), `t6.8.jpg` (advance) | `action: front` / `steamroll` | Yes (front/steamroll present) | **PARTIAL** | Presence only; advance-distance on the polyline can still be tightened. |
| 7 | POST_LAND_CHAIN | `story.instantiate_modules` starts extras at `t0+0.25` | `camera_*_t4.0.jpg` vs `t9.2.jpg` | Automatic | Yes, but only “stamp vs first cut beat” | **PARTIAL** | Check every graphic against its own landing, not just the stamp. |
| 8 | CAM_REACT_DIVE | `core.apply_reacts` `zoom_log`; network cut and timeline year emit reacts | `network_*_t6.8.jpg` | Automatic from network `cut.t` | Yes (`cut_t` + `cam_reacts` non-empty) | **OK** | Checker should also require a measured zoom in `[t, t+0.55]`. |
| 9 | SEQUENTIAL_LIGHTUP | `flow._head_ll` / `flow._seq_lightup` | `flow_*_t6.8.jpg` | Flow engine (not a network episode) | Yes (flow `highlight_at` / `year_at`) | **PARTIAL** | Keys exist; region-lights-at-crossing on the still can still be tightened. |
| 10 | NODE_WEIGHT + CUT_HOLD | `network.draw` `node_d` 90–130 (default 110); cut → red dashed | `network_*_t4.0.jpg`, `t6.8.jpg` | `engine: network` | Yes (`node_d` band + hold ≥ 1.2 s) | **OK** as code; **misuse-prone default**: if `cut.until` is omitted the failed state runs to the end of the video (pilot hold 23.63 s). | Default `until` to the end of the cut shot sequence (see `cut_label_until`). Fail a cut glow that is still on during `close`. |
| 11 | CHOICE_FORK | Network/flow can hold two branches; EIA helper `route_ids` | `flow_*_t4.0.jpg` | Network `links` or `flow.routes` | Yes, but it only string-matches `cape_town` and `jeddah`/`suez` in link ids | **PARTIAL** | Require both branches visible together ≥ 1.2 s, with destination markers. |
| 12 | CURVED_THREAT | `extras.CurvedArrow` (`bulge=0.22`, `stroke=22`) | `extras_curvedarrow_{copy,ours}.jpg` | `engine: arrow` | Yes (CurvedArrow present) | **OK** | Bulge/stroke values can still be tightened. |
| 13 | COUNT_GRID | `extras.CountGrid` | `label_copy_t6.8.jpg`, `extras_countgrid_{copy,ours}.jpg` | `engine: count` | Yes (`n≥12`) | **OK** | Flat-silhouette on the still can still be tightened. |
| 14 | PROHIBITION_STAMP | `extras.Stamp` (`d=180`) | `extras_stamp_{copy,ours}.jpg` | `engine: stamp` | Yes (`d` 160–200) | **OK** | Also bind lifetime to the event beat (pilot stamp/glow remnant is still visible on the detour and close frames). |
| 15 | DATE_FLIP | `extras.format_date`; `timeline.draw` | `label_*_t4.0.jpg`, `camera_*_t9.2.jpg` | `engine: timeline` / `date` | Yes (timeline present) | **OK** | Pill-height / single-instance can still be tightened. |
| 16 | MEDALLION_PAIR | `extras.Medallion` `shape='octagon'` | `label_*_t6.8.jpg`, `timeline_*_t9.2.jpg` | `engine: medallion` | Yes (medallion present) | **OK** | Size/gap/pill-overlap can still be tightened. |
| 17 | KINETIC_SENTENCE | `extras.KineticTrail` | `label_*_t4.0.jpg` | `engine: kinetic`; captions reuse this helper at y=1288 | Yes (mid-frame kinetic, y<1100, distinct from caption band) | **OK** | Colour/typewriter details can still be tightened. |
| 18 | CLOSE_PULLOUT | `story.compile_story` forces first close `hd ≥ 1.8×` previous | `timeline_*_t9.2.jpg` | Automatic on role `close` | Yes (hd ratio ≥ 1.8) | **OK** | Also require the last glide ≥ 0.75 s (checker notes duration but does not fail on it). |
| 19 | CHOKE_CALIPER | `extras.Caliper` / `flow._maybe_caliper` | `flow_*_t4.0.jpg` | `engine: caliper` | Yes (Caliper present) | **OK** | Font-size / opposite-coast can still be tightened. |
| 20 | LIBRARY_PROP | `flow.draw` `_ship_on` | `flow_*_t4.0.jpg` | Flow engine | Yes (`_ship_on` or `factory_prop`) | **OK** | Highlighted-route binding can still be tightened. |
| A | Orthogonal network layers | `network.Corridor` / `_draw_straight_corridor`; landing-net flag `orthogonal` | `network_*_t4.0.jpg` | `orthogonal: true` on the network module | Yes (`orthogonal` plus orange/teal ink on stills when present) | **PARTIAL** | Still not a delayed E–W then N–S timing check. |
| B | Shockwave / ExplosionGlow | `extras.ExplosionGlow` / `photo_blast_sprite` | `heatmap_*_t4.0.jpg` | `engine: explosion` | Yes (counts explosion elements) | **OK** | Also check radius and that it does not outlive the event beat. |
| C | FlagPin | `extras.FlagPin` → `rising_sun_pin` / `solid_pin` | `extras_flagpin_{copy,ours}.jpg` | `engine: flag_pin` | Yes (FlagPin present) | **OK** | Still a disc pin, not a national-flag country fill. |
| D | RoadSign | `extras.RoadSign` | `extras_roadsign_{copy,ours}.jpg` | `engine: road_sign` | Yes (RoadSign present) | **OK** | Size/dwell can still be tightened. |
| E | ShapeDrop | `extras.ShapeDrop` | `boundary_*_t4.0.jpg` | `engine: shape_drop` | Yes (ShapeDrop present) | **OK** | Offset/fill can still be tightened. |
| F | InsetCard | `extras.InsetCard` | `timeline_*_t6.8.jpg` | `engine: inset` | Yes (InsetCard present) | **OK** | Title+rows / safe-area can still be tightened. Inset now allows three rows. |
| G | StatPills | `extras.StatPills` (max 3) | `timeline_*_t6.8.jpg` | `engine: stat_pills` | Yes (StatPills must carry spoken figures; N/A “figures live in captions” is rejected) | **OK** | Content rule is live on row G. |
| H | HatchZone | `extras.HatchZone` | `boundary_*_t6.8.jpg` | `engine: hatch` | Yes (HatchZone present) | **OK** | Clip-to-rings on the still can still be tightened. |
| I | Living motion | `core.live_float` on medals/pins/blasts; pulses on rings/arrows | `label_*_t4.0.jpg` | Draw path | Yes (`traveler==pulse` and `draw_dur>0`) | **PARTIAL** | Still does not measure bob/pulse on medals/pins. |
| J | Caption band at ~67% H | `story._apply_captions` → `KineticTrail` at `(W/2, 1288)`, `fs=80`, white | `label_*_t6.8.jpg` | Automatic from beat `caption` | Yes (y, fs 72–88, white, still band covers 1288) | **OK** | Keep. Do not let this stand in for on-map country labels. |
| GGT-1 | Real political polygons | `boundary.country_rings` / `nile_subject_rings` from `data/ne_rings.json` | `boundary_*_t4.0.jpg`, `heatmap_*_t4.0.jpg` | `subject` / `rings` on boundary extras | Yes (flag/country fills covering named countries; N/A blocked when a country is named) | **OK** | Named-country pack is the required treatment. |
| GGT-2 | Fine sea route | `searoute.smooth_sea_path`; `sea_only` | `flow_*_t4.0.jpg` | `sea_only: true` + link vias | Yes (`sea_only` and every link has a `path`) | **OK** | Egypt’s Suez–Alexandria hop is a real land crossing named in the VO; do not sea-route that hop away. |
| GGT-2b | Colour grade + drifting clouds | `extras.ColorGrade` presets `brazil_warm` / `ref4_mute` / `ge_teal`; `extras.CloudVignette` | `QA/flow_copy_overlay.jpg` | Grade: top-level `color_grade` (pilot uses `ge_teal`). Clouds: **not** a `call_module` engine | Yes (ColorGrade present) | **PARTIAL** | `CloudVignette` still not a story engine. Grade checker added. |
| GGT-2c | Puffy self-shaded cumulus | `extras.draw_clouds` (domain-warped billow + lighting) | `QA/flow_cloud_crop.jpg`, `QA/flow_copy_overlay.jpg` | Only via `CloudVignette`, which story beats cannot name | Yes (cloud element present) | **PARTIAL** | Same wiring gap as GGT-2b. Valid N/A on this corridor. |
| GGT-3 | Gold historic meridian | `extras.Meridian(..., dashed=False)` | `meridian_solid.jpg` | `engine: meridian` | Yes (Meridian present) | **OK** | Stroke/colour can still be tightened. |
| GGT-4 | Dashed date-line | `extras.Meridian(..., dashed=True)` + mute | `meridian_dashed.jpg` | `engine: meridian` `dashed: true` | Yes (Meridian present) | **OK** | Same. |
| GGT-5 | Large 0° country / place labels | `modules.labels.propose` + `flush` | `network_*_t6.8.jpg` | Network `labels` list, plus auto `"{name} cut"` callout | Yes (cut-label style + on-map labels for named countries) | **OK** | Pilot now authors landing-city `labels` and country MapLabels. |
| GGT-6 | Two-colour opposing fills | `FactionTint` per ring set | `boundary_*_t4.0.jpg` | Two boundary tint calls | Yes (≥2 tints) | **OK** | Presence of two fills; colour opposition can still be tightened. |
| EXIST-1 | Legal glides ≥ 0.55 s | `core.plan_glides` `GLIDE_MIN` | any camera proof | Automatic | Yes | **OK** | — |
| EXIST-2 | CAM_SMOOTH caps | `core` `PAN_CAP` 0.35 H/s, `ZOOM_CAP` 40%/s | all seven demo proofs | Automatic | Yes (findings mention CAM_SMOOTH / PAN / ZOOM / CAM_JITTER) | **OK** | Roll rate is not part of this checker (see row 1). |
| EXIST-3 | HOLD_DRIFT, no hold zoom | `core.apply_hold_drift`; house `HOLD_PAN_H_S=0` (harvest 0.021) | `label_*_t4.0.jpg` | Automatic on every hold | Yes (`n` holds ≥ 1) | **OK** as harvested code; **conflicts with locked-camera house rule** | Default holds to locked (`roll=0`, `hold_drift=0`) unless a beat opts in. |
| EXIST-4 | One persistent Flow | `flow.FlowRoutes` + year/highlight keys | `timeline_*_t4.0.jpg` | `engine: flow` | Yes (flow element present) | **OK** | No-redraw can still be tightened. Fair N/A on a network-only episode. |
| EXIST-5 | Heatmap clipped to land | `heatmap.draw` + land clip | `heatmap_*_t4.0.jpg` | `engine: heatmap` | Yes (heatmap element present) | **OK** | Ocean-alpha can still be tightened. Fair N/A here (no heatmap). |
| EXIST-6 | Label house rules | `modules.labels` (≤3 words, 1 figure, ≤3 labels, no leaders) | `network_*_t6.8.jpg` | Automatic + network `labels` | Yes (1–3 authored map labels) | **OK** | Empty list now fails. Pilot uses Jeddah / Aden / Suez. |
| EXIST-7 | Story roles hook→build→twist→close | `story.compile_story` / `call_module` | `timeline_*_t4.0.jpg`, `t9.2.jpg` | Required by `validate` | Yes (all four roles + elements) | **OK** | Does not check that each beat’s *content* instantiated a fitting graphic (see per-shot). |
| EXIST-8 | Hook 1.7× fly-in | `plan_glides` hook key | `camera_*_t4.0.jpg` | Automatic | Yes (ratio 1.35–1.95, same lon/lat) | **OK** | — |
| EXIST-9 | Network mute + faction backdrop | `network.draw` `mute` / `rings` | `network_*_t4.0.jpg` | `mute` / `faction_fill` kwargs | Yes (`mute` boolean) | **OK** as code | Full-colour satellite corridor refs (`network_ours_t4.0.jpg`, GGT `6yqQ2N7Yy1Q`) genuinely do not mute the world. N/A on this pilot is fair. |
| REF3-1 | Charcoal name pill on medallion | `extras.draw_medallion` | `label_*_t6.8.jpg` | Part of `Medallion` | Yes (medallion present) | **OK** | Fair N/A (no people). |
| REF2-1 | Portrait badge, not a floating headshot | `extras.Medallion` | `label_*_t6.8.jpg` | `engine: medallion` | Yes (medallion present) | **OK** | Same. Fair N/A (no people). |
| REF1-1 | Surroundings muted so the subject reads | `boundary.mute_outside` | `heatmap_*_t4.0.jpg` | `engine: boundary, action: mute` | Yes (proxy: `net.mute` + rings) | **PARTIAL** | Same measurement gap as row 3. N/A on a full-colour corridor is fair. |
| REF1-2 | Geo-anchored labels (nothing floats) | Timeline geo-anchors dates; `labels.propose` needs a point; stamp/cut take `lon/lat` | `label_*_t4.0.jpg` | Automatic + `at:` city resolve | Yes (geo lon on stamp/cut) plus `qc.check_overlay_lock` ≤ 1.5 px | **OK** | Two-frame overlay-vs-map test is now in `check_clip`. |

---

## B. Extra findings (in the analysis / house rules, no harvest row)

| ID | Technique | Evidence it was learned | Factory status | Status | What's needed |
|---|---|---|---|---|---|
| FLAG_FILL | When a country (or region) is named, draw its real outline and fill the interior with that country’s flag, or a light tint | Owner (t1040–t1042); `research/ggt_refs/TYPES.md` fill emphasis `flag` (t873u/t874u); Spain ref `f3DnZlduEoE` (~47M views) hook strip paints Spain terracotta and stamps **SPAIN** on the land; template `anim.FlagFill` / `anim.CountryFill(mode='flag')` / `flag_texture` | **Not ported.** `call_module` has no `flag` / `flagfill` action. Factory `FactionTint` is a flat colour wash. `FlagPin` is a 50 px disc, not a fill. `HARVEST_TRACE` never gave this its own row (HARVEST_SPEC only mentioned the old template helpers in passing). | **OK** | Ported to `extras.FlagFill` / `CountryFill` / `CountryPack` + `call_module` (`flag`, `flagfill`, `country_pack`). Wikimedia PD flags cached in `assets/flags/{YE,EG,SA}.png`. Named-country RA fails a shot without outline+fill+label. |
| NAMED_COUNTRY_PACK | Country named → outline + flag-or-tint + on-map name. Place named → pin/callout | Same owner notes; LAYOUT.md 0° Title-Case country labels; GGT-1 + GGT-5 + FLAG_FILL together | No compiler policy. Beats can omit all three and still pass REFERENCE_APPLIED 20/20. | **OK** | `compile_story._ensure_named_country_packs` plus `check_named_country_pack`. VO/caption country names (Yemen, Egypt, Saudi Arabia) require outline + flag-or-tint + on-map label or review fails. |
| CAM_LOCKED_OR_SINGLE | Dwell shots are locked, or one slow move in a single direction; no needless jitter | Owner t1020 / later camera notes; harvest instead installed tilt-roll + hold-drift as defaults | Defaults always bank (`GLIDE_ROLL_DEG_S=4.5`) and creep (`HOLD_PAN_H_S=0.021`, `HOLD_ROT_DEG_S=0.55`). Pilot even *declares* row 1 on hook, Indian Ocean, detour and close. Jitter reversals were 0, but `max_rot_rate` was 13.08°/s. | **OK** | `HOLD_PAN_H_S` / `HOLD_ROT_DEG_S` / `GLIDE_ROLL_DEG_S` default to 0. Harvest/copy style keeps the frozen rates. `check_camera` fails a dwell that banks when roll is not opted in. |
| GEO_LOCK_MEASURE | Lines, stamps, pins and labels stay on map coordinates while the camera moves | Owner: “the lines slide with the camera”; REF1-2 only checks that a lon exists | Projection *should* geo-lock; there is no still-to-still measurement. Cut glow *does* stay over the Red Sea into the world pull-out (geo-lock working, lifetime wrong). | **OK** | `qc.check_overlay_lock` ≤ 1.5 px (Cam vs independent `basemap_project` / R_{+rot}). Two-frame HUD-lock test. Synthetic Cam at rot=3.03° proves the 43588fc R_{-rot} formula fails (~6 px at harvest merc, 23–55 px on the 21248 plate). |
| BGM_SFX | VO + BGM about −18 to −20 dB under voice, a few SFX on the beat, mix ≈ −14 LUFS; Supertonic M1 at 0.90× | Owner pipeline notes; `REF_GAPS.md` still lists a real whoosh-per-pop pack as deferred | `modules.narrate`: M1 0.90× (pilot yes). `BED_REL_DB=-19`. Pilot mix: BGM −21.03 dB under voice (a bit quieter than the band), 18 synthetic SFX (open whoosh, cut stamp, a `popb` on every caption, close whoosh), −14.3 LUFS. SFX are generated sine/noise, not a semantic pack keyed to each graphic. | **OK** | `BED_REL_DB=-19`, `DUCK_DB=0` so the measured bed lands in the −18 to −20 band. `graphic_sfx_events` keys stamp / boom / fill / label / whoosh off graphic kinds (caption pops are quieter). |

### Intentionally not harvested (SKIP, not gaps)

X1 Esri/Google-Earth tiles · X2 raising zoom/pan caps · X3 hold-zoom > 1.22 · X4 tilted country ribbons (owner ROT / t881u) · X5 leader lines (t892u) · X6 Coggnize watermark · X7 whip-blur · X8 3D people counts · X9 hammer-and-sickle emblem.

**2026-11-15 revision (see `HARVEST_TRACE.md` rows R1–R8):** X4 is bounded, not banned — a *place name* may be set as rotated serif type (`MapLabel(angle_deg, style='text')`, gate `TILT_LABEL`), while tilted ribbons stay forbidden. X5 is bounded to the `IconBubble` stand (gate `ICON_BUBBLE`). `NO_FLAG_CARD` is bounded to "a small flag card beside a fill of the same country" (gate `FLAG_CARD`). The rationale is the 2026-11-12 UK Short `X4xOSvcREyI`, which uses all three as its main grammar; our rule set was stricter than the reference and that is one reason our frames read flatter.

---

## C. `REFERENCE_APPLIED` cannot answer the owner's question by itself

The Red Sea review pack reported **20/20 applied (100%)** and 40 not-applicable. That number is not “every reference lesson is on screen.”

1. The gate only measures **declared** rows. Anything listed under `reference.not_applicable` is an automatic pass.
2. Dedicated checkers exist for **24 of 51** harvest rows. Declaring any of the other 27 fails with `no checker for declared technique`. The incentive is to mark those N/A.
3. Several checkers test a plan flag, not the frame (`orthogonal=True`, `traveler=='pulse'`, `cut_label_size>=60`, `len(labels)<=3`).
4. The pilot marked **GGT-1** (real country polygons) N/A with “country outline rings would paint political fills over the satellite plate.” That reason contradicts the owner’s rule and the Spain reference (47M views) that fills and labels a country the moment it is named.
5. Row **G** (stat pills) was marked N/A (“figures live in captions”) even though the hook and the 25% beat are number beats.
6. `shot_type_refs` in `story.json` all point at **our own** harvest proofs (`network_ours_t4.0.jpg`, `extras_stamp_ours.jpg`, …), not at the reference frames they were copied from.

Compiled element kinds for this pilot (from `out/result.json`): `factory_network`, `factory_stamp`, `factory_explosion`, `factory_basemap`, `factory_grade`, and fifteen `factory_kinetic` captions. No boundary, no flag fill, no on-map country label, no stat card.

---

## D. Red Sea pilot — should vs actual, shot by shot

Timings from `out/shot_list.md` after TTS bind (duration 42.88 s). Review frames in `out/review_frames/0{1-6}_*.jpg` (encoded 10:07 KST) plus `out/red-sea-europe-asia-cables.mp4`.

House rules used to decide “should”: country named → outline + flag or light tint + on-map name; place named → pin/callout; route → geo-locked network lines; number spoken → big stat card/counter; event → stamp/explosion that dies with the event; dwell → locked or one slow single-direction move; grade/clouds per basemap preset.

| # | Beat (time, VO) | Should use | Actually used | In-range? | Verdict |
|---|---|---|---|---|---|
| 1 | `hook_number` 0.15–5.07s · “Over ninety percent … one sea.” | Hook 1.7× fly-in; satellite + `ge_teal`; network sea-routes with named ends; **stat card / count-up for 90%**; pulse traveler; captions at 1288 | Network (orthogonal, sea_only, pulse, `labels: []`); grade `ge_teal`; basemap satellite; white caption “Over 90% of / Europe–Asia capacity”; no stat card; generic white nodes, no city names | Node d=110 (90–130) OK; caption fs/y OK; BGM a bit quiet; fly-in declared | **Gap:** number lives only in the caption. Ref corridor chrome (named pins, land-crossing marks, a hook question that sits on the graphic) is missing. |
| 2 | `crossroads` 5.07–7.47s · “The Red Sea is a key cable crossroads.” | Hold (locked) on the same corridor; maybe a place label “Red Sea” | Hold + caption “A key cable / crossroads”; same network; no new graphic | Hold exists; roll/drift still on by default | **Gap:** caption-only beat. |
| 3 | `not_backup` 7.47–8.67s · “Not a backup path.” | Same hold; no extra chrome needed | Caption “Not a backup” | OK | Acceptable as a short punch line **if** neighbouring beats carry the graphics. |
| 4 | `highway` 8.67–9.49s · “The highway.” | Same; nodes/links at full weight | Caption “The highway”; network already on | node_d in range | Caption-only. |
| 5 | `indian_ocean` 9.49–11.61s · “The lines come out of the Indian Ocean.” | Gentle single-direction move toward the Arabian Sea; sea-routed lines; optional “Indian Ocean” water label | Camera to (48, 14, hd 52); caption “From the / Indian Ocean”; technique 1 (tilt-roll) declared | Sea-only paths OK | **Gap:** tilt-roll declared against the locked-or-one-way rule. No water label. |
| 6 | `yemen` 11.61–13.07s · “They hug the coast of Yemen.” | **Yemen outline + flag or light tint + on-map “Yemen”**; cables hugging that coast | Caption “Along Yemen’s / coast” only. Frame `02_yemen.jpg`: no fill, no outline, no “Yemen” type on the land | — | **Fail vs house rule and vs Spain ref.** GGT-1 / FLAG_FILL / GGT-5 should have applied. Marking GGT-1 N/A was wrong for this shot. |
| 7 | `egypt` 13.07–15.49s · “Then they cross Egypt to the Mediterranean.” | **Egypt outline + flag or light tint + on-map “Egypt”**; terrestrial Suez–Alexandria hop (this *should* cross land); camera on Egypt | Camera authored at (32.5, 28.5, hd 32). Frame `03_egypt.jpg`: caption “Across Egypt” sits over Arabia; Egypt is the upper-left mass with no fill and no name. Cyan hop across the isthmus is visible | Land hop is correct for this sentence | **Fail** on the country pack. Caption is not an on-map label. |
| 8 | `cut` 15.49–19.75s · “In February 2024, multiple Red Sea cables were cut.” | CAM_REACT on “cut”; stamp (160–200 px) + explosion at Jeddah; **“Jeddah” pin/callout**; cut links go red-dashed and **hold for this sequence only**; post-land ~0.25 s | Stamp d=180 at Jeddah + explosion r=160; react recorded; frame `04_cut.jpg` shows a large blast and a prohibition sign over the Red Sea, caption “Cables cut / February 2024”. No visible “Jeddah” type on that still (the plan asks for a 60 px white cut label; it may be under the blast or faded) | Stamp diameter OK; post-land 0.25 s OK | **Partial.** Event graphics exist. Place name is weak/hidden. Blast dominates the frame. |
| 9 | `three_systems` 19.75–24.14s · “Three systems failed: AAE-1, EIG, and SEACOM.” | Three named system marks or pills (clutter cap 3); keep the cut state | Caption “Three systems / failed” only — the names are spoken, not shown | — | **Gap:** named systems never appear as type. |
| 10 | `traffic_hit` 24.14–28.20s · “About twenty-five percent …” | **Stat card / count-up for 25%** | Caption “25% of / Asia–Europe traffic” | — | **Gap:** another number left in the caption. Row G should not have been N/A. |
| 11 | `detour` 28.20–31.12s · “Operators rushed traffic onto longer detours.” | Pull back; show the live Cape bypass next to the dead Red Sea path; label the bypass (Cape Town / Africa); cut glow fading | Frame `05_detour.jpg`: cyan Africa bypass is visible (good) but a **red cut remnant** is still sitting on the Red Sea; no Cape Town / Lisbon labels; caption “Longer detours” | Two branches exist in the data (10 edges) | **Partial.** Fork is drawn. Destination labels missing. Cut remnant should have died with the cut sequence. |
| 12 | `cannot_reroute` 31.12–34.96s · “You cannot quickly reroute all …” | Hold on the two-path map | Caption “Cannot fully / reroute” (VO says “cannot quickly reroute all”) | — | Caption-only. Wording mismatch vs VO is minor and already noted earlier. |
| 13 | `satellites` 34.96–36.37s · “Satellites look modern.” | Hold; no extra graphic required | Caption “Satellites / look modern” | — | Acceptable short line. |
| 14 | `narrow_sea` 36.37–41.57s · “hair-thin glass fibers on one narrow sea floor.” | Close pull-out ≥ 1.8× (measured 1.81); cut chrome gone; optional kinetic closer | Frame `06_close.jpg`: world pull-out works, but the **red cut marker is still on the Red Sea**; caption “Hair-thin / glass fibers”; technique 1 declared again | Pull ratio OK; last hop 2.78 s OK | **Partial.** Pull-out is real. Event chrome overstays. |
| 15 | `loop` 41.57–42.88s · “Still this sea.” | Locked hold on the pulled-out sea; pulse OK | Caption “Still this sea”; same leftover cut glow | — | Same leftover-chrome issue. |

**Camera / sound / plate (whole clip):** dwell reversals 0 (the new jitter metric). `max_rot_rate` 13.08°/s and `max_jerk` 18.62 show the camera is still banking. Grade `ge_teal` on NASA Blue Marble + NE bathymetry at mercator width 19200 — appropriate satellite preset; thick Brazil clouds correctly omitted. Mix −14.3 LUFS, M1 0.90×, 18 SFX, BGM −21.03 dB under voice.

---

## E. Beats-the-reference (pilot vs matched high-performing refs)

Own-channel videos were not used. Matches are by story move, using the measured GGT / Coggnize refs already in `research/ggt_refs` and `QA/refs/`.

View counts in `research/ggt_refs/list.txt` (the scrape bundled with the analysis, not a live API pull).

| Pilot beat | Matched reference | What the reference does that the pilot does not |
|---|---|---|
| Hook / corridor (90%, “one sea”) | GGT `6yqQ2N7Yy1Q` (~22M) “Longest Distance to Swim Without Touching Land?”, frame `QA/refs/ggt_6yqQ_corridor_t5.jpg` | A single bold question sits on a clean world plate. Endpoints are **red pins**. Land crossings are marked with **red X**. A yellow **?** sits on the open-ocean claim. The line is one readable corridor, not a necklace of anonymous white discs. The pilot’s hook number is only caption type — no count-up, no named ends (Mumbai / Marseille / London), no X on a false land hop. |
| Country named (Yemen, Egypt) | GGT `f3DnZlduEoE` (~47M) “Spain’s Strangest Borders”, hook strip `next6/eng_test/research1021/hook_f3DnZlduEoE.jpg` | The moment Spain is spoken, the country is **filled** (terracotta hatch) with a large on-map **SPAIN** and a crisp outline. Later cards add a second callout (“NOT as simple as it looks”). The pilot says “Yemen” and “Egypt” only in the lower caption; the land stays bare satellite. This is the widest gap versus the references the factory was built from. |
| Event / cut | HARVEST row 10 / Bible M2 / NEXT3 “4 Cables Cut”; Coggnize ref4 stamp at 40.3 s (stays for **that hold**, ~180 px, over the subject) | The cut is a readable, lasting mark: failed links stay red-dashed, a stamp or spark sits on the break, and a **place name** is visible. It does not keep glowing after the story has moved on. The pilot has stamp+explosion (correct instinct) but the blast swallows the place, and the red remnant is still on the detour and close frames (`05_detour.jpg`, `06_close.jpg`). |
| Number beats (90%, 25%, three system names) | Bible Part 4 stacked stat pills; TYPES.md hooks that count-up the key figure; GGT unit-count language in row 13 | A spoken figure becomes a **big on-map number or a 1–3 pill stack**, not only karaoke. The pilot put both percentages in the caption band and never wrote AAE-1 / EIG / SEACOM on screen. |
| Detour / second path | Same `6yqQ` corridor language; GGT Brazil `_t8ujQL3xnY` (~917k) `QA/refs/ggt_brazil_cape_t25.jpg` (dashed Cape route, travelling ship, destination countries filled); ref4 50–54 s dual labelled arrows | The alternate path is labelled at its ends and held beside the original. Brazil also fills the destination countries. The pilot draws the cyan bypass but names nothing on it. (Brazil’s thick cumulus is a parchment-history device — fair to skip on this satellite plate.) |
| Close pull-out | Coggnize ref4 70.50–73.00 s (Asia + Australia, kinetic closer, ~0.6 s after the last word); Dimension A “zoom out to the whole path only at the end” | The world frame is clean: event chrome is gone, the closer line is a sentence, the corridor still reads. The pilot’s pull-out ratio is legal (1.81×) but the cut glow rides into the world view and the closer is another caption. |
| Graphic density / pacing | Contact strips `research/ggt_refs/layout/ov_ref3_Fbc6mTjcDqg.jpg` (ref3, 79 s) and `ov_ref_v-LJaB8y438.jpg` (GGT, ~34M): a new fill, label, count, pin or icon on almost every beat | Refs treat each spoken noun as a graphic entrance after the camera settles (Bible Part 5 / row 7). The pilot’s shot list marks beats 2–7 and 9–15 as “hold / caption” except the single cut stamp+explosion. That is why the finished clip feels thinner than the videos we studied, even though the module shelf is full. |

Clouds, parchment and two-colour war fills are **not** listed as misses for this episode: the plate is modern satellite infrastructure, and `ge_teal` + Blue Marble is the matching preset.

---

## F. Proposed gate: `beats-the-reference`

Add a factory step (after caption review, before or beside `REFERENCE_APPLIED`) that compares **our mid-beat frame** to a **matched reference frame of the same story move**, and fails closed if the reference chrome that move requires is absent.

Suggested pairing table (store it on the episode as `reference.beat_refs`, not as pointers to our own proofs):

| `shot_type` | Reference frame to pair | Must-have chrome (fail if missing) |
|---|---|---|
| `hook` (network / corridor) | `QA/refs/ggt_6yqQ_corridor_t5.jpg` | Named endpoints or a hook figure as a graphic (stat pill / count-up), not caption-only; corridor readable |
| `corridor` whose VO names a country | `research1021/hook_f3DnZlduEoE.jpg` (Spain fill+name) | Real admin-0 outline + flag or light tint + on-map country label |
| `cut` / event | ref4 stamp hold / network cut proof `QA/refs` + `network` t6.8 **source** still (GGT corridor t12) | Stamp or equivalent on the place; place name visible; failed links red; all of it gone by the next non-cut shot |
| `detour` / fork | `ggt_6yqQ_corridor_t5.jpg` and/or `ggt_brazil_cape_t25.jpg` | Both branches visible ≥ 1.2 s; destination labelled |
| `close` | ref4 closer pull-out (documented 70.5–73 s) | hd ≥ 1.8× previous; no leftover event chrome; caption/kinetic readable |

Output: `out/beats_the_reference.jpg` (one row per beat: ref thumb \| our thumb \| pass/fail chips) and `out/beats_the_reference.json`.

Do **not** use SSIM against Esri/Google-Earth-like refs as the pass bar — `HARVEST_TRACE` already recorded that legal Blue Marble plates cannot hit SSIM 0.80 against those. The gate is a **chrome checklist + a side-by-side strip for human review**.

`REFERENCE_APPLIED` should also change: a harvestable row that fits the shot type cannot be N/A just to avoid a missing checker, and “figures live in captions” is not an acceptable reason on a number beat.

---

## G. Misuse-prone module defaults

Addressed 2026-11-11 (Asia/Seoul): camera rates default to 0 (harvest/copy opt-in); stamp/explosion/cut-glow `until` = last `shot_type: cut` beat; `FactionTint` no longer defaults to `japan`; EXIST-6 requires 1–3 on-screen labels; SFX fire from graphic entrances.


- `HOLD_ROT_DEG_S = 0.55` and `GLIDE_ROLL_DEG_S = 4.5` apply to every episode. There is no story flag for “locked camera.”
- Network `cut.until` defaults to “never” → the failed node/glow runs to `total` (pilot 23.63 s). `cut_label_until` only trims the text callout.
- `extras.Stamp` / `ExplosionGlow` take the beat’s `t1` and have no compiler pass that ends them when `shot_type` leaves `cut`.
- `call_module(..., engine='boundary')` defaults `faction='japan'` if the beat omits `faction`. Dangerous on a Red Sea episode.
- Network `traveler` defaults to `'plane'` unless the story sets `'pulse'` (this pilot did set it).
- Network `labels: []` is treated as “author intended no names,” and EXIST-6 passes.
- `FactionTint` default alpha 0.70 is a war-map wash. A named-country beat on a satellite plate wants a lighter tint or a flag texture, not crimson Japan.
- SFX events in `make_episode.py` fire on caption onsets, not on graphic entrances, so a stamp-less caption beat still pops and a label-less graphic may stay silent.

---

## H. Prioritized fixes

**Implemented 2026-11-11 (Asia/Seoul)** in the factory modules and Red Sea `story.json` (narration/captions unchanged). Re-run of the 17 harvest proofs: 4/17 pass the absolute bar, SSIM Δ = 0 vs `43588fc`.


### Module / compiler / gate (do these in the shared pipeline)

1. **P0.** Port `FlagFill` / `CountryFill` (flag texture, or light tint, plus a 3–5 px outline on real NE rings) into `extras` and `call_module`. Add a harvest row and a proof against the Spain hook strip.
2. **P0.** Named-country pack: if the VO or caption names a country, the compiled plan must include that country’s outline + flag-or-tint + on-map label, or the review run fails.
3. **P0.** Geo-lock measurement: two frames, same overlay lon/lat, fail screen-space slide. (The other worker’s coordinate fix should make this pass; the check keeps it from regressing.)
4. **P0.** Camera house default: locked, or one slow single-direction move. Tilt-roll and hold-drift become opt-in. Fail a dwell that banks when the beat did not ask.
5. **P0.** Event lifetime: stamp, explosion and cut-glow `until` = end of the last `shot_type: cut` beat (reuse `cut_label_until`). Fail if they are still visible on `detour` or `close`.
6. **P1.** Give the 27 unchecked harvest rows real checkers, or stop advertising 100% applied. Refuse N/A reasons that hide a named country or a spoken figure.
7. **P1.** `beats-the-reference` strip (section F). Point `shot_type_refs` at the actual reference frames, not only our proofs.
8. **P1.** Mix: keep M1 0.90× and −14 LUFS; land BGM in the −18 to −20 dB band; key SFX off graphic entrances.
9. **P2.** Stop defaulting `FactionTint` to `japan`. Default network traveler to `pulse` on Hidden Networks stories.

### `story.json` data (this pilot, after the modules can express it)

1. **P0.** `yemen`: `boundary` + flag or light tint on Yemen, plus on-map “Yemen”. Un-mark GGT-1 (and the new FLAG_FILL row) as N/A.
2. **P0.** `egypt`: same pack for Egypt. Keep the overland hop — the sentence is “across Egypt.”
3. **P0.** `hook_number`: `stat_pills` or `inset` for “Over 90%.” Un-mark G as N/A.
4. **P0.** `traffic_hit`: a 25% stat card.
5. **P0.** `three_systems`: on-map type for AAE-1, EIG, SEACOM (within the 3-label cap, or a single three-line inset).
6. **P1.** Network `labels`: landing-city names (Jeddah, Suez, Aden, …), not `[]`. Jeddah must read during the cut.
7. **P1.** `detour`: label the Cape bypass. Do not declare technique 1 (tilt-roll) on dwells.
8. **P1.** Drop row 1 from hook / Indian Ocean / detour / close until roll is opt-in.
9. **P2.** Optional light edge vignette only if it matches the satellite corridor refs — do not drop Brazil cumulus onto this plate.

---

## Sources opened for this audit

- `ggt_template/HARVEST_TRACE.md`, `HARVEST_SPEC.md`, `MODULES_READY.md`, `REF_GAPS.md`, `FACTORY.md`, `QC_RULES.md`
- `research/ggt_refs/{TYPES,LAYOUT,MOTION,COMPARE,GGT_UNIFIED_SPEC,QC_RULES,list}.txt` and layout overlays
- `ggt_template/modules/{reference_applied,story,extras,boundary,network,flow,core,narrate,basemap_style,__init__}.py`
- Template leftovers: `ggt_template/anim.py` `FlagFill` / `CountryFill` / `OutlineDraw` / `FillWipe` / `CountUp`
- Pilot: `pilots/red-sea-europe-asia-cables/{story.json,script.md,out/shot_list.md,out/reference_applied.json,out/result.json,out/review_frames/*,out/red-sea-europe-asia-cables.mp4}`
- Reference stills: `QA/refs/ggt_6yqQ_corridor_t5.jpg`, `QA/refs/ggt_brazil_cape_t25.jpg`, `next6/eng_test/research1021/hook_f3DnZlduEoE.jpg`, `QA/harvest_proof/*`, `research/ggt_refs/layout/ov_ref3_Fbc6mTjcDqg.jpg`

Statuses updated after the P0 module/story implementation the same day. Pilot review frames in section D describe the pre-fix encode and will be superseded by the new `make_episode` render.

---

## Second pass

Independent gap-hunt, 2026-11-11 ~10:40 KST (Asia/Seoul). Originally read-only; statuses below were updated the same morning after the P0/P1/P2-cheap implementations. This section lists **only items the first pass did not catalogue**. Own-channel videos were not used. Approved VO, captions, and title were not changed.

Sources opened that the first pass used lightly or not at all: `research/ggt_refs/COMPARE.md`, `next6/eng_test/research1021/GGT_PLAYBOOK.md` (R1–R24), `research/thumb_frame_check/notes.md`, `research/ggt_refs/TYPES.md` leftovers, older `ggt_template/{anim,engine,director}.py` constructors and `STATIC` / `cover_t` checks, `ggt_template/QC_RULES.md` vs live `modules/qc.py`, `modules/caption_review.py`, shared owner memory (rejections of 2026-11-10/11 and house rules from 2026-10-20 through 2026-11-11), and the matched ref frames already cited above.

### Newly found techniques / rules

| ID | What it is | Source | Status in factory modules | Red Sea pilot needs it? |
|---|---|---|---|---|
| COVER_FRAME | The YouTube cover is a frame from the video (not a custom illustrated thumb). High-performing map Shorts pick a designed opening/mid scene: GGT covers match the video at 2–11 s (e.g. Spain `f3DnZlduEoE` at 3.25 s, SSIM 0.986). Old engine wrote `cover_t` ≈ 1.15 s into `scene_info.json`. | `research/thumb_frame_check/notes.md` (30-video check, 2026-11-04); owner profile 2026-11-04; `COMPARE.md` item 2; old `director.py` `COVER_T` | **OK.** `make_episode.export_cover_frame` writes `out/cover.jpg` + `out/cover_t.json` from the designed opening beat (after hook fly-in settle / first-beat mid). After encode, `extract_cover_from_mp4` replaces it with a real decoded frame. File only — never calls YouTube `thumbnails.set`. | **Yes.** Implemented. |
| COVER_SAFE_CROP | Mobile Shorts *grid* crops the top ~130 px and ~70 px on each side of a 9:16 cover. Title-like type must sit in y ≥ 160, x 90–990. | Owner 2026-10-26 (text like “ONE ISLAND” / “33 KM WALL” was clipped); `preflight.py` was supposed to enforce this on thumbs | **OK.** `preflight_cover` fails title-like chrome (CountUp, kinetic anchor, on-map labels) outside x 90–990 / y ≥ 160 at `cover_t`. In-video `SAFE_AREA` still protects playback UI separately. | **Yes.** Implemented. |
| NO_BURNED_TITLE | English map Shorts carry no on-screen title bar. The title lives in YouTube metadata; the hook is narration plus big captions. This replaced an earlier two-line top title. References also have no burned title (playbook R1: no intro, no logo). | Owner 2026-10-20; `GGT_PLAYBOOK.md` R1 / R5 | **OK** as behaviour (`compile_story` does not draw a title bar) but there is **no checker** that would fail if someone added one. | Already followed. A gate would stop a regression. |
| TITLE_KEYWORDS | A GlobeFlip title should contain the searchable country / place / key number. | Owner profile 2026-11-03 | **OK.** `check_title_keywords` requires the title to contain “red sea” and “90”. Current title already passes; no rewrite. | Already present; now gated. |
| HOOK_SPEAKS_TITLE | Retention research: the first line should speak the title’s question within ~4 s (5/5 measured refs did). Opening drop was our weak point when VO stated a fact while the title asked “Why…”. | `COMPARE.md` item 2 | No factory check that VO line 1 matches the title question. Hook fly-in exists (EXIST-8). | **Optional / ask first.** The title is a Why-question; approved VO opens with the 90% claim. `script.md` says it follows the “number or ‘this’ in the first 1.5–3.5 s” hook study, which is also a documented GGT pattern (playbook R1 lists both questions and claims). Changing it would need a new script OK. |
| FIRST_WORD_FAST | First spoken word at 0.00–0.20 s. No cold open, logo, or silence. All 15 playbook videos do this. | `GGT_PLAYBOOK.md` R1; `COMPARE.md` item 2 | **OK.** `check_first_word` fails if the first spoken span starts after 0.20 s. Pilot shot list starts VO at 0.15 s. | Already OK; now gated. |
| PLACE_MARK_EVERY_NOUN | Every *narrated* place or region — not only countries — gets a natural on-screen marker (sea, ocean, city, strait). | Owner t899u (2026-11-05) | **OK.** `narrated_places` + `check_toponyms` + `_ensure_place_markers` add a colour-pill `MapLabel` (or country pack) for every spoken toponym. Pilot also carries explicit labels for Red Sea, Indian Ocean, Mediterranean, Jeddah, and Cape (the last two are not spoken but were requested). | **Yes.** Implemented. |
| NO_PLANE_ON_CABLES | Hidden-networks cables must not be ridden by a plane icon. | Owner rejection 2026-11-10 (journal: “the plane icon used for cables”); later swap to data pulses | **OK.** `compile_story` injects `traveler='pulse'` when a story omits it. `check_no_plane` fails any `sea_only` network whose traveler is `'plane'`. Harvest `from_landing_data()` still omits the key so copy demos keep the frozen `'plane'` draw and the 17 proofs do not drift. | Gate: **yes.** This episode: pulse. |
| NO_STRAY_POLY | No unexplained polygon (the rejected “odd Atlantic polygon” on the final shot). | Owner rejection 2026-11-10 | **OK.** `check_stray_polygons` fails unexpected filled shapes (GeoPoly / leftover FactionTint / unknown rings) that overlap the close window. Named country fills and FlagFills are allow-listed. | Gate: **yes**. |
| NO_FLAG_CARD | Do not float a country’s flag as a small icon card; fill the country area itself. | Owner 2026-11-03; bounded 2026-11-15 against UK `X4xOSvcREyI` t≈16 | **OK, BOUNDED.** A flag card is still not a substitute for the fill: `check_flag_cards` requires a visible fill of the same country overlapping in time, w 108–195 px, and `check_no_flag_card` still blocks badges / flag pins. Named countries keep `FlagFill` / `CountryFill`; `refdevices.FlagCard` only sits *beside* that fill. | Gate: **yes** (`FLAG_CARD`). Proof `QA/hook_proof/flag_card.jpg`. |
| LOOP_PAYOFF | Ending returns to the opening number or question so a replay loops. COMPARE called this a way we can beat the refs (Egypt: close “95%…4%” then open “Why do 95%…”). Playbook R5: payoff on a held frame, **no CTA / subscribe card**, VO stops 1–5 s before the end (median 2.6 s) so the tail meets the first frame. Factory close-pulloff wants a much shorter 0.45–0.90 s tail. | `COMPARE.md` items 4 and “Where we can beat them”; `GGT_PLAYBOOK.md` R5; this pilot’s own `script.md` (“loop payoff that returns to the opening fact”) | **OK.** `check_loop_payoff` requires the opening spoken figure to return as a late CountUp (or matching graphic). Pilot close beat now slams 90% again. No CTA is drawn. Camera pull-out vs hook frame match is still a by-eye item (hd 235 vs 55), not a gate. | **Yes.** 90% returns on the close. |
| RED_HOOK_WORD | Hook emphasis words land in glowing red (e.g. Spain “NOT as simple as it looks”, Korea “ENEMIES”). | `GGT_PLAYBOOK.md` R21; Spain hook strip | **OK.** `KineticTrail` accepts `highlights=`; `compile_story` paints hook “90%” in `(255, 56, 56)`. | **Yes.** Hook “90%” is red. |
| LABEL_COLOR_PILL | Map names sit in Title Case on the polygon, or on an opaque pastel pill that matches the territory colour — not all-white type floating in the caption band. | `GGT_PLAYBOOK.md` R19; `COMPARE.md` item 5; `LAYOUT.md` | **OK.** Factory `MapLabel` draws Title Case on an opaque colour pill (`LABEL_PILL`, per-place pastel). Used for Yemen, Egypt, Red Sea, Indian Ocean, Mediterranean, Jeddah, Cape. | **Yes.** Implemented. |
| BIG_NUMBER_SLAM | Spoken figures slam on at **120–200 px** with a scale overshoot; counters tick up. Different from left-margin glass `StatPills`. | `GGT_PLAYBOOK.md` R20; `COMPARE.md` (first 3 s must carry the title number) | **OK.** Factory `CountUp` (`call_module` engine `countup`) slams at 120–200 px with a 0.55→1.18→1.0 overshoot and a tick-up. Pilot uses it for hook 90%, traffic-hit 25%, and the close 90% payoff — no parallel StatPills. | **Yes.** Implemented. |
| FIBER_INSET | Refs spend 20–40 % of some runtimes on an off-map insert (cross-section, magnified detail). The close VO “hair-thin glass fibers” is exactly that kind of beat. A subsea-cable cross-section plate already exists in the archival asset set. | `COMPARE.md` item 6 (left open then); `GGT_PLAYBOOK.md` R23; archival `subsea_cable_cross_section.jpg` | **OK.** Factory `ImageInset` (`call_module` engine `image_inset`) draws a titled plate. Pilot `narrow_sea` uses original factory-authored `assets/graphics/fiber_cross_section.png` (concentric-layer diagram). The unchecked archival `geo_template/assets/archival/subsea_cable_cross_section.jpg` is unused. Row F on `three_systems` remains the AAE-1/EIG/SEACOM `InsetCard`. | **Yes.** Implemented with an original diagram, not the archival plate. |
| STATIC_GFX | Old engine: blocking if the camera is still > 3.5 s *and* no new graphic entered (later reconciled: a locked hold is allowed when a new graphic carries the motion). Factory `qc.py` has no equivalent “map chrome per caption line” check (karaoke captions would not count). | `engine.py` STATIC comment (t899u / MOTION.md); `GGT_PLAYBOOK.md` R3 | **MISSING** from factory QC. | **Yes** as a gate: it would have failed the run of caption-only holds. |
| CountUp, Loop (circle pointer), TypeLabel, DateBanner, Handshake, FlashBurn, Warship, ConflictSplatter, Connector, DoubleArrow, FacingPair, Hero, PathProp, YearTicker, InvasionArrow, Flash, Carry, Badge, Dot, GeoPoly | Older template constructors never ported into factory `extras` / `call_module`. (Whip is intentionally not harvested.) | `anim.py` / `engine.py` | **MISSING** from the factory dispatcher (cousins exist for some: Timeline ≈ YearTicker, Flow ship ≈ PathProp, CurvedArrow ≈ some arrows). | This episode would use **CountUp** (or BIG_NUMBER_SLAM) and optionally **Loop** to point at the Red Sea and an **Inset** on the fiber line. The war/people props are N/A here. |

### Gates observed in `qc.py` on this pass (not listed as their own rows in pass one)

These are **not new gaps**. They are checks that now exist and should stay:

- `CAM_LOCKED` — a dwell that banks without a roll opt-in fails. (Pass one treated locked-camera as having no gate. If this landed while modules were being edited, the *default* may still bank; the checker is new.)
- `CAPTION_REVEAL` — a partial word held on screen fails (the “Across Egy” class of bug).
- `CABLE_SEA` — interior `land_frac` of network paths, with a landing-point exemption (and a later pixel check around Suez/Egypt).
- `plate_streak_score` inside `plate_qc` — vertical basemap streaks.
- In-video `SAFE_AREA` / `UI` (not the cover-grid crop).
- `caption_review` complete-phrase / overflow / locked-number checks (does **not** require every spoken toponym or system name to appear on the map).

### Owner rules from past feedback that still have **no** automated gate

Includes pass-one gaps when they remain ungated. A human by-eye review is not a gate.

1. Named country or region → outline + flag or light tint + on-map name (t873u / t874u / t1040–t1042).
2. Every narrated place (seas and cities too) gets a marker (t899u).
3. Overlay lines/markers stay locked to map coordinates — measured on two moving frames (t1040u).
4. Dwell camera is locked or one slow single-direction move *as the default* (t1020u). `CAM_LOCKED` now exists, but roll can still be opted in by declaring harvest row 1, and hold-drift may still creep.
5. Do not ride cables with a plane icon (rejected 2026-11-10).
6. No unexplained leftover polygons (rejected 2026-11-10).
7. Do not float small flag icon cards; fill the country (2026-11-03).
8. Cover is a video frame at a recorded `cover_t`, inside the Shorts *grid* safe area, with no extra cover lettering (2026-10-26 / 2026-11-04).
9. No burned-in title bar (2026-10-20) — followed, not checked.
10. Title contains the searchable place and number (2026-11-03).
11. Ending restates the opening number/fact so a replay loops (`COMPARE.md`, this `script.md`).
12. Spoken figures become a large on-map number (stat card *or* 120–200 px slam), not caption-only.
13. Hook emphasis word may be red (playbook R21) — house choice, ungated.
14. BGM lands in the −18 to −20 dB-under-voice band (mixer aims at −19; a −21 result still passes).
15. SFX fire on graphic entrances, not only caption onsets.
16. Weak `not_applicable` reasons cannot hide a named country or a spoken figure (`REFERENCE_APPLIED` accepts any one-line reason).
17. Do not upload until the owner has OK’d the picture by eye (process rule, correctly ungated).

### Second-pass priorities

**P0 (modules / gates)** — done

1. Export a cover frame (`cover_t` in the first designed beat) and preflight it against the Shorts grid crop (y ≥ 160, x 90–990).
2. Gate: every toponym in the VO (admin-0, seas, landing cities) has an on-map marker or label.
3. Gate: Hidden Networks / `sea_only` networks may not use `traveler='plane'`.
4. Gate: unexpected filled polygons on the close / world frame.
5. Gate: no small flag-card badges (keep pushing the still-missing flag-*fill*).

**P1 (this episode’s data + a few drawables)** — done

6. Visual loop payoff: bring the 90% figure back on the close, or end on a frame that can meet the hook.
7. One large on-map number for 90% and 25% (`CountUp` / slam, or the already-noted stat card — pick one).
8. Red emphasis on the hook “90%” or “one sea”.
9. Colour-pill (or in-polygon) type once country/place labels exist.
10. Consider a licensed cable-fiber cross-section inset on the close line; do not ship an unchecked archival plate.

**P2**

11. First-word-before-0.20 s checker shipped (`check_first_word`). No-CTA remains followed in practice, not a dedicated gate.
12. Title-keyword checker shipped (`check_title_keywords`); current title already contains “90%” / “Red Sea”.
13. Approved opening VO was **not** rewritten to a Why-question. Title asks “Why…”. VO opens with the 90% claim (script.md hook-study pattern). Documented mismatch, left as approved.
14. `CountUp` and `ImageInset` ported into factory `extras` / `call_module`. War/people leftovers and the circle `Loop` pointer were left unported.

Statuses updated 2026-11-11 (Asia/Seoul) after the implementations above. Approved narration, captions, and title were not changed.
