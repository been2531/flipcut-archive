# New template capabilities (all opt-in, backward compatible)
Existing episodes (Korea clean2, Tokyo, NL) render unchanged: these are new registries, new kwargs and a new module.

| capability | where | what |
|---|---|---|
| `Base.styles` registry | gt.py | named base map styles; checked first, falls back to old behaviour |
| `M.GRADES` registry | mapr3.py | named colour grades; clean1/clean2 fallback kept |
| `grade_ggt` | ggt_kit.py | teal seas, land desaturated 28%, contrast |
| `"ggt"` history base | ggt_kit.py | parchment sea #6D8280, land (173,150,130), grain overlay 0.30, scratch lines |
| `KeyCam` | ggt_kit.py | per-shot PCHIP camera keys with true hard cuts between shots |
| `set_captions("ggt")` | ggt_kit.py | Roboto 500, 40 px, y=0.713H, `*word*` = italic |
| Cutout `tex_fit="stretch"` | gt.py | flag stretched over the country bbox (fixes white-band France) |
| Cutout `label_tf` / `label_track` | gt.py | label font and tracking per cutout |
| `Terr` | ggt_kit.py | territory fill with cut, fade or wipe-in, flag texture |
| `SerifText` | ggt_kit.py | IM Fell map labels that scale with zoom (`scale_ref`/`scale_pow`), optional leader line |
| `FlagChar` | ggt_kit.py | waving flag character: googly eyes, sad/shout face, arms, pole |
| `Face`, `YearText`, `GStamp`, `DashMeasure`, `OpenRing`, `BigTag` | ggt_kit.py | face sticker; big keyframed year (bold stroke); grunge stamp slam; dashed distance line; open highlight ring; big tag label |
| `Icon` + vector ICONS | ggt_kit.py | temple_x, gold_x, columbus, galleon, caravel(flag), jungle, mosquito, hand, passport, euro, baguette, dust, reserved |
| 14 RGBA flags; mosaics atl5/sam6/guy8 | maps3/ | PD flags (Wikimedia) and s2cloudless EOX mosaics |

# How to apply them to Korea next (our own version, not a copy)
1. **Hard-cut shot structure.** Use `KeyCam`: 5–7 shots, each with a short push-in, then a hard cut instead of long pans. GGT cuts every 5–15 s, and held frames are only 19%.
2. **Korean flag territory.** `Terr`/Cutout with `tex_fit="stretch"` for South Korea vs a North Korea fill, wipe-in on the reveal line. Seoul gets a `SerifText` label with `scale_ref` so it grows as we zoom.
3. **Characters.** A `FlagChar` South Korea flag reacting (shout at the siren beat, sad at the "no shelters" beat), plus a `Face` sticker for the hook.
4. **Numbers.** Big `YearText` for the hook stat (e.g. shelter count). `GStamp` "SHELTER" or "17,000+" slam on the payoff, `DashMeasure` for the DMZ→Seoul distance, and `OpenRing` on subway stations.
5. **Captions.** `set_captions("ggt")` (Roboto 500 at 0.713H, italic for asides) as an A/B option against the clean2 captions.
6. **Look.** Keep the clean2 sat grade for modern shots. Optionally use the `"ggt"` history base for a "1950s/Korean War" flashback shot.
7. **Our own elements on top:** FlipCut branding, our VO, our music and SFX library, and the shelter-icon design. Don't reuse GGT's script, props or story beats.

Korea `meta.json` keeps `doNotUpload: true`. I haven't changed the Korea episode yet; this is the plan.

## Round 2 (passes 5–6), all opt-in
| capability | where | what |
|---|---|---|
| layout QC | `geo_template/qc_kit.py` (`collect`, `check`, `summarize`, `auto_place`) | per-frame element masks and bboxes. Flags text overlap (IoU>0), elements smaller than a reference size, and anything outside safe margins (motion-aware). Auto-places a label offset |
| globe camera | `ggt_kit.GlobeEpisode(globe=[(t,g)])`, `globe_compose`, `globe_point` | curved earth with limb and atmosphere; unrolls continuously to the flat map |
| LUT grade | `ggt_kit.make_lut_grade(name, base, lut.json)` | histogram-matched sea/land LUT on top of any grade |
| serif font | `ggt_kit.set_serif(font, sx, year_font, sx)`, SerifText `off`/`sx` | Playfair Display SC fit |
| labels | Cutout `label_dxy`/`label_leader`; Label `off`/`leader`/`tf`/`track` | offset labels with leaders |
| cuts | `ggt_kit.clip_to_shots(actors, cam)` | nothing survives a hard cut |
| dim | `ggt_kit.Dim` | screen dim under chosen actors |
| characters/props | FlagChar `face=angry/talk`, `hat="party"`; Icon `rot`; v2 illustrated icons | |
| captions | `ggt_kit.set_captions(style, size=)` | |
| audio | mixkit2 music `tempo`; SFX `"cat#k"` explicit variants | |

How this applies to Korea:
- Run `qc.py` on the episode and fix any flags.
- Use `GlobeEpisode` with low g for the intro wide shot.
- Keep `doNotUpload: true`.

## Pass 7 additions (all opt-in; existing episodes render unchanged)
- `ggt_kit.GlobeEpisode(..., roll=[(t,deg),…])`: camera roll about (W/2, CY). Shapes are drawn rotated; Cut-out labels and other text stay upright at their rotated positions (`draw_actor`, `ROLL_SHAPES`). QC collection respects roll.
- `gt.Cutout(label_late=True)`: the label is drawn after all map actors, so later cut-outs never cover it. Also opt-in: `tex_tint=(r,g,b[,desat])`, `edge_w`, `edge_a`.
- mapr3 per-mosaic grade hook: `GRADES["<grade>:<layer>"]` overrides `GRADES["<grade>"]` for that mosaic (`K.make_lut_grade(name,base,lut.json)`).
- `geo_template/projections.py`: mercator, equirect, miller, natural_earth, equal_earth, robinson, winkel and ortho, plus rotate, for landmark analysis.
- Registration tools (research1021/replica):
  - `widefit.py` / `widefit_run.py t0 t1 step tag` (mercator + roll fit of a reference video by land/sea mask);
  - `widefit2.py` (excludes cut-out pixels);
  - `widekeys.py` → `fit/wide_keys.json`;
  - `gradefit3.py` (per-mosaic LUT);
  - `widecrops.py` (orig | before | after sheet).
- `place.py KEEP=1 PFPS=5 ONLY=…`: re-place only some labels while keeping the others' placements.
- ep_replica env switches: `RWIDE=0` (pass-6 camera/grade/flags), `WIDE_SKIP`, `RGRADE`, `ALIFT`, `ASCALE`, `AFS`, `HLIFT`, `HSCALE`.

## Destreak (pass 9, 2026-10-21)
- `mapr3.set_preclean(dict(chroma=4.0, sea=0.008, sea_px=40, dither=0.5, land_destripe=0.85))` — opt-in mosaic pre-clean before the LUT grade (chroma deblock, sea smoothing, land swath destripe, dither); cached per `PRECLEAN_VER`.
- `geo_template/streak_qc.py ours.mp4 ref.mp4|- [fps] [out.json]` — streak/seam QC (sea `v`, land `vl`), flags half-seconds vs the reference.
- Prewarm the grade cache in one process before a parallel render (8 workers precleaning at once ran out of memory once).

## Seam-free land (pass 10–11)
- `mapr3.set_preclean(dict(..., land_src="bmng", land_match=1.0, land_layers="sam6+guy8"))` blends NASA Blue Marble NG (public domain; tiles fetched by `maps3/bmng.py` into `maps3/<layer>_bmng.jpg`) over land on z≤9 layers. Leave out `land_layers` to apply it to every layer, as Korea does.
- Attribution line: "Land colour: Blue Marble Next Generation, NASA Earth Observatory / NASA GIBS (public domain)". EOX s2cloudless 2018+ is CC BY-NC-SA: don't use it.
- QC: `streak_qc.py ours.mp4 ref.mp4 2 out.json` → `land_flagged` uses `land_steps` v2 (straight, block-consistent land luminance/colour steps).

## PNG prop icons (2026-10-21, opt-in)
- `geo_template/icons_hf.py`: `icons_hf.enable()` registers `ggt_kit.ICONS["hf:<name>"]` for the 18 PNGs in `geo_template/assets/icons_hf/` (siren, shelter_sign, subway_entrance, apartment, underground_parking, phone_pin, magnifier, map_pin, person_walking, timer, bunker, tree, warning, coin, scroll, ship, plane, factory). Use them as `K.Icon(t0,t1,"hf:siren",pos,size=r)`; the longest side is 2r. Icon kwargs (ikw): `shadow`, `shadow_a`, `anchor="bottom"`, `tilt`, `glow=(r,g,b)`. `enable(override={"bunker2":"bunker"})` swaps a vector name, opt-in only. Nothing changes without `enable()`.
- Regenerate keying/sheets: `/workspace/.venv-rembg/bin/python geo_template/tools_icons_hf.py` (rembg isnet + hole fill + style pass). `manifest.json` holds the prompts.
- GGT size guide at 1080w: markers 110–160 px, props 250–350 px, hero 450–600 px (research1021/GGT_PLAYBOOK.md R16).
