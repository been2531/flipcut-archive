# FlipCut lessons ledger

Generated from LESSONS.json by `flipcut.py add-lesson` - edit the JSON, not this file. enforcement: `preflight:<gate>` FAILs
automatically, `actor:<module>` is embodied in shared code/defaults, `review:<item>` is checked by eye on the 12-up sheet.

| id | date | rule | enforcement | quote |
|---|---|---|---|---|
| L001 | 2026-10-29 | No 2D procedural shapes/lines/circles for art: 3D shaded assets, FBM shader textures, real-sea pixel displacement only. | `preflight:no-2d-procedural-art` | (backfilled standing rule from earlier briefs; exact wording not recorded) (t661u-t665u) |
| L002 | 2026-10-28 | No emoji / glyphs the bundled fonts cannot render (tofu). | `preflight:no-tofu-emoji` | (backfilled standing rule from earlier briefs; exact wording not recorded) (t645u-t648u) |
| L003 | 2026-10-28 | All visuals stay at y <= 1060 px (subtitle-safe zone). | `preflight:subtitle-safe-zone` | (backfilled standing rule from earlier briefs; exact wording not recorded) (t645u-t648u) |
| L004 | 2026-10-28 | No pill/flag/photo box over core graphics or during fast camera moves. | `preflight:box-occlusion` | (backfilled standing rule from earlier briefs; exact wording not recorded) (t645u-t648u) |
| L004b | 2026-10-28 | Static boxes fade out before fast camera dives/pans. | `preflight:camera-pan-zoom-box` | (backfilled standing rule from earlier briefs; exact wording not recorded) (t645u-t648u) |
| L005 | 2026-10-28 | Duration 41.0-43.5 s, default gap <= 0.08 s. | `preflight:naro-pacing` | (backfilled standing rule from earlier briefs; exact wording not recorded) (t645u-t648u) |
| L006 | 2026-10-28 | On-map first: at most 1 archival photo per episode. | `preflight:no-photo-spam` | (backfilled standing rule from earlier briefs; exact wording not recorded) (t645u-t648u) |
| L007 | 2026-10-29 (backfill) | Curves/areas follow real coastlines: >= 20-pt Catmull-Rom or real shoreline contour, no stiff polygons. | `preflight:polygon-box-ban` | (backfilled standing rule from earlier briefs; exact wording not recorded) (backfill (pre-ledger)) |
| L008 | 2026-10-29 | Fonts >= 36 px. | `preflight:font-size-floor` | (backfilled standing rule from earlier briefs; exact wording not recorded) (t678u brief) |
| L009 | 2026-10-29 (backfill) | Key visual actors animate continuously during holds. | `preflight:living-motion` | (backfilled standing rule from earlier briefs; exact wording not recorded) (backfill (pre-ledger)) |
| L010 | 2026-10-29 | No overlay element may stay pixel-identical for > 2 s. | `preflight:static-element` | (backfilled standing rule from earlier briefs; exact wording not recorded) (t680u brief) |
| L010b | 2026-10-29 | Ending frame shows both story endpoints (e.g. Europe AND Kourou), never an empty-ocean ending. | `preflight:ending-endpoints` | (backfilled standing rule from earlier briefs; exact wording not recorded) (t678u brief) |
| L011 | 2026-10-29 | No 2 s window that is mostly land with almost no moving graphics; frame the sea and moving elements. | `preflight:land-only` | 애꿎은 땅만 많이 보이고 (t678u) |
| L012 | 2026-10-29 | Hero 3D subjects get a camera close-up (fc_hero.HeroTrackCam via camera.track) then a pull-back: ship >= 300 px long, rocket >= 250 px tall. | `preflight:hero-size` | 화물선 3D로 뽑으면 뭐해 저리 작아서 보이기나 잘보여? (t679u) |
| L013 | 2026-10-29 | High graphic density per beat: every beat has a moving focal element (hero actor, FBM FX, flowing splines, count-ups); close-ups get SeaSurfaceFX. | `actor:fc_actors.HeroShipFX/HeroLaunchFX/SpeedPinsFX/HurricaneBeltFX/SeaSurfaceFX` | 점점 발전을 해야지. 고퀄리티 그래픽이 있어야 쇼츠 시간이 짧아보이지. (t679u) |
| L014 | 2026-10-29 | Icon/graphic share floor 0.42 counts moving geo graphics; static icons capped at 0.63 (moving graphics uncapped). | `preflight:icon-share` | 많이 아쉬운데? 볼거리가 없어 (t678u) |
| L015 | 2026-10-29 (backfill) | Realistic 3D assets, not toy emoji or flat vector clip-art (flat-fill patch gate). | `preflight:flat-vector` | (backfilled standing rule from earlier briefs; exact wording not recorded) (backfill (pre-ledger)) |
| L016 | 2026-10-29 (backfill) | Thumbnail baked into frame 0 of the mp4. | `review:thumb-frame0` | (backfilled standing rule from earlier briefs; exact wording not recorded) (backfill (pre-ledger)) |
| L017 | 2026-10-29 (backfill) | Max 2 polish iterations on one look before changing approach. | `review:polish-iterations` | (backfilled standing rule from earlier briefs; exact wording not recorded) (backfill (pre-ledger)) |
| L018 | 2026-10-29 | Reusable hero assets/FX live in assets/hero_lib + HERO_LIB.json; episodes reference them by id ("hero": "<id>"), prefer approved items. | `actor:fc_spec.hero-lib` | 고퀄리티 그래픽이 3D가 잘 표현되기 시작하면 그건 또 재사용하던지 (t681u) |
| L019 | 2026-10-29 | Every user correction becomes a ledger entry with an enforcement (gate/actor/review) via flipcut.py add-lesson. | `review:ledger-updated` | 이런 개선 내용이 다음 작업을 개선시키고 선순환되어야지 (t680u) |
| L020 | 2026-10-29 | Never re-voice a finished episode unless asked: the TTS stage is non-destructive (--force tts backs up). | `actor:flipcut.st_tts` | (backfilled standing rule from earlier briefs; exact wording not recorded) (phase-1 brief (TTS incident)) |
| L021 | 2026-10-29 | VO nouns must match on-screen visuals: when the narration names a concrete thing (rocket, stage, ship, storm, telescope, Europe, Kourou, equator) that thing must be visible in the same beat (word -0.3 s .. +0.4 s); declare coverage via actor 'shows' | `preflight:vo-noun-match` | 로켓이라면서 화물선이 지나고 있는데? (t682u) |
| L022 | 2026-10-29 | Hero 3D assets must be photoreal, not low-poly toy: textured heroes (ships, wakes, sea plates) need real surface detail (weathering, AO, shadows, foam); flat-fill share must stay <= 0.10 | `preflight:hero-photoreal` | 물결도 그렇고 화물선도 아직 약해 (t682u) |
| L023 | 2026-10-29 | Deferred kourou-rocket weaknesses for next episodes: (1) a deck/hero rocket must read as a rocket without a text label — visible nose cone/fairing, interstage bands, engine bell/nozzle detail, not a plain white cylinder; (2) falling boosters/stages at map scale must be larger (>=180px on screen) and photoreal, not thin sticks; (3) at map-ocean <-> photo-ocean transitions, match hue/value so no green/teal blend band appears (colour-match or crossfade through a matched grade). | `review:hero-readability-and-ocean-blend` | 확실히 좋아졌어 아쉬운점은 다음에 (t684u) |
