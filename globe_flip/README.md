# GlobeFlip Modular Pipeline (v4, 2026-11)

Automated end-to-end shorts production pipeline reverse-engineered from `@GeoGlobeTales` and `@Coggnize`.

## Architecture

- **`core/camera.py`**: 3-state camera engine:
  - `Glide`: 5th-degree minimum-jerk S-curve transition + parabolic altitude arc (1.2~1.5s).
  - `Hold`: Rock-steady explanation hold with $\le 5\%$ breathing drift.
  - `Cut`: High-res satellite instant hardcut.
- **`core/fx.py`**: 5-stage optical deep glow, kinetic neon paths, continuous travelling light pulses, radial whip blur, and dark-tech vignetting.
- **`core/hud.py`**: High-impact numeric odometers, frosted acrylic glassmorphism cards, circular gold-rim hero portrait medallions, and pulsing subscribe CTA buttons.
- **`modules/scene_modules.py`**: The 7 Standard Scene Modules:
  - `M1`: Cosmic Hook Dive (3D zoom-in dive with radial whip blur)
  - `M2`: Flag & Territory (Country polygon with flag texture and 20px neon deep glow)
  - `M3`: Kinetic Chokepoint Vector (corridor with travelling light pulses)
  - `M4`: 3D Hero Medallion (MacArthur / leaders / warships)
  - `M5`: Odometer & Split Scale Comparison (rolling numbers & 2-way comparison)
  - `M6`: Micro-Site Hardcut (satellite cut + reticle/coordinates HUD)
  - `M7`: Bold Outro & Pulsing CTA
- **`pipeline.py`**: 11-stage end-to-end orchestrator:
  - CLI: `python3 -m globe_flip.pipeline --topic "..."`
  - QA Gate: Enforces 35s~65s duration, zero camera jerk, and text boundary checks.
