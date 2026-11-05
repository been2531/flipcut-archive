# REF_GAPS — systematic ref vs ours (t932u / 2026-11-05 KST)

Method: LAYOUT.md + MOTION.md + layout/annot + motion/inspect vs template + one alaska render sample. Released eps not rebuilt.

## Implemented + blocking
- icons: house style → Lucide ISC in white disc + red ring (`icon_disc-v1`); ICON_QUALITY — was busy Fluent silhouettes
- icon size grid: 65/86/108 px; ICON_QUALITY — refs discs 4–16% W
- icon motion meaning: semantic presets (sail/fly/sun_rays/board/…); ICON_MOTION_MEANING — refs act out meaning, not generic bob
- hold alive: HOLD_DRIFT pan+bearing, zoom fixed — refs never fully freeze holds
- cam reacts to entrances: CAM_REACT ≤0.35s nudge — refs ~210–240ms sync
- cam smooth: CAM_SMOOTH pan≤0.35H/s zoom≤40%/s — refs glide medians with headroom
- living actors: LIVING MAD≥0.05 — already
- no hold zoom: HOLD_ZOOM ≤1.22 — already
- glide-then-hold grammar: GLIDE/HOLD_EMPTY — already
- labels attach to graphic, no leader/dot: LDIST/LLINE/LDOT/LEADER — already

## TODO (reason)
- type-path polish on released eps: ship wake along PathProp — no rebuild (alaska/spain/egypt with Routinizer)
- icon_style rubric still scores glossy3d-v1 — defer until episodes adopt discs
- photoreal raw_* story props still freeform cutouts — keep for story objects; only UI/map icons use discs
- color grade: refs slightly warmer/teal ocean vs our S2-2016 — needs graded LUT test; risk to basemap licence path
- SFX sync to icon pops: measurable gaps in beat_sync share on some refs (0–0.24); ours snap_to_words exists but per-icon whoosh not wired — needs asset pack
- transition whip rarity: refs hard-cuts rare; Flash reserved — OK, no change
- pacing: hold_no_entrance caps exist; mid-episode density vs GGT still lower on some beats — director mid-glide helps; full retime after usage reset
- region hatch style (ref_b-2l red/blue hatch): we use flag/glow fills — different language, intentional; document only
- portrait medallion already matches ref3 — OK
