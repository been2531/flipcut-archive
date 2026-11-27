# 🏛️ FlipCut · Civilization-style Tabletop Asset Bank

A reusable, style-locked library of **60 transparent RGBA pieces** for the
biblical / historical / modern / future map Shorts: military units, civilians,
biblical figures, ships and caravans, cities, markers, FX and terrain props —
plus a small **Civ UI kit** (city banner, glow border, era plaque) and a
composer that grounds every piece with a **faction ring + contact shadow**.

Built 2026-11-22. No MP4 was rendered and nothing was pushed to GitHub.

---

## 1 · What is in the bank

| era | count | pieces |
|---|---|---|
| `ancient` | 25 | Egypt / Assyria-Babylon / Persia / Rome / Macedon units, exodus, builders, harvesters, Paul, king-prophet, Jesus, Moses, galley, merchant ship, camel caravan, Second Temple, Solomon's Temple, house-church, basilica, fortress, harbour, Levant city, ziggurat city, pyramid city, classical city |
| `medieval` | 6 | knight/halberdier, Polish winged hussar, covered wagon, caravel, castle, gothic cathedral |
| `modern` | 9 | MBT + infantry, 1940s infantry, stealth fighters, aircraft carrier, container ship, glass skyline, radar battery, refugee column, border checkpoint |
| `future` | 9 | drone swarm, recon satellite, walker mech, arcology, spaceport, AI data centre, cyber node, colonists, autonomous freighter |
| `universal` | 11 | crowned kingdom, crossed swords, treaty scroll, Cyrus decree, fire & smoke, clash burst, trade node, palms/olive, mountain pass, ruins, obelisk-altar |

| category | count |
|---|---|
| `military` | 13 | `civilian` | 6 | `figure` | 4 |
| `naval_trade` | 7 | `city` | 7 | `marker` | 15 | `fx` | 8 |

Every asset carries `era` and `category` tags in `manifest.json`.
Total: **60 pieces** — ancient 25 · medieval 6 · modern 9 · future 9 · universal 11.

## 2 · Style lock (this is what makes 56 separate generations read as one set)

All prompts share one sentence, so the look is method, not luck:

> hand-painted 3D tabletop strategy board-game miniature piece, chunky slightly
> stylized proportions like a Civilization VI game piece, 3/4 isometric top-down
> view, warm matte paint, aged bronze and gold accents, muted earthy palette,
> crisp clean silhouette, soft studio key light from the upper left …

…rendered on a flat **#00FF00-magenta key** (`#FF00FF`) with no ground plane,
then matted here. Sources are kept in `raw/` as the generation record.

## 3 · Files

```
work/timelapse/assets_civ/
  specs.py            master spec: id, era, category, fit-px, KR label, prompt
  gen_assets.py       runs `images` for every spec (resumable, --only/--force)
  normalize.py        key matte → 512×512 RGBA + manifest.json + QC
  civ_assets.py       runtime: compose_unit, place_column, ring, route, swatch
  ui_kits.py          runtime: city_banner, glow_border, era_plaque, chip
  build_inmap.py      7 real 9:16 in-map cuts on the FlipCut plates
  build_catalog.py    the catalogue sheets
  assets/<id>.png     60 × 512×512 RGBA sprites (the deliverable)
  raw/<id>.png        the raw generated plates on the magenta key
  out_civ/            in-map cuts + QC crops
  manifest.json       id → file, canvas, bbox, anchor, foot, era, category, qc
```

Generated sheets (in `/workspace/downloads`):

* `flipcut_civ_assets_catalog_sheet.png` — 60 pieces, split ocean/desert swatch,
  ring + shadow, KR name, id, era chip
* `flipcut_civ_assets_inmap_sheet.png` — 7 real 9:16 cuts (Paul, Jerusalem 586,
  Roman east, crusader Levant, exodus, modern Suez, future corridor)
* `flipcut_civ_asset_ui_kit_sheet.png` — city banners, glow borders, era
  plaques, and 1:1 edge QC on dark / light / alpha checker

## 4 · Using a piece on a map

```python
import civ_assets as CA
import ui_kits as UK

cam, plate = ...                      # any BE.Cam + graded plate (or any PIL RGBA image)

# feet land exactly on (x, y); faction ring + contact shadow are automatic
CA.compose_unit(img, "unit_army_rome", x, y, "rome", scale=1.0)

# a 3-piece Civ stack, back-left → front-right
CA.place_column(img, "unit_army_medieval", x, y, "medieval", scale=0.9, n=3)

# city banner with capital star, leader and auto-fit Cinzel text
UK.city_banner(img, x, y, "JERUSALEM", CA.colour("israel"), capital=True, size=26)

# territory border from any mask or polygon
UK.glow_border(img, mask, (176, 212, 240), outer=16, inner=3)

# slim bronze title plaque (no heavy black box)
UK.era_plaque(img, W/2, 250, "JERUSALEM FALLS", "586 BC · THE BABYLONIAN EXILE")
```

Sizing rule of thumb used by the in-map cuts — `scale = frac × frame_height / max(size)`:

| element | frac of 9:16 frame height |
|---|---|
| figure / army / civilian | 0.052 – 0.072 |
| ship / caravan | 0.048 – 0.063 |
| city | 0.062 – 0.085 |
| marker | 0.028 – 0.050 |
| FX / prop | 0.028 – 0.060 |

`compose_unit` also takes `ring_on`, `ring_style` (`"disc"` / `"pool"` /
`"none"`), `pulse` (animated ring glow), `ring_scale`, `tint` (faction warm
re-light) and `glow`.

## 5 · Manifest schema

```json
{
 "id": "unit_army_rome",
 "ko": "로마 군단병",
 "era": "ancient",
 "category": "military",
 "file": "assets_civ/assets/unit_army_rome.png",
 "canvas": [512, 512],
 "bbox": [x0, y0, x1, y1],
 "size": [w, h],
 "anchor": [256, 488],
 "foot": [256, 470],
 "fit": 400,
 "prompt": "…",
 "raw": "assets_civ/raw/unit_army_rome.png",
 "source": "AI-generated with the `images` command (flat #FF00FF key, matted here)",
 "license": "AI-generated for this workspace — no third-party asset licence",
 "qc": {"edge_pink": 19.3, "halo_ratio": 0.0, "soft_ratio": 0.011,
        "corner_alpha": 0.0, "halo_ok": true}
}
```

* `anchor` — where the sprite is placed on the canvas (bottom centre).
* `foot` — the **visual ground line**: computed from the row-coverage profile so
  a thin baked shadow strip or a spear tip cannot float the piece off its ring.
* `halo_ratio` — share of half-alpha rim pixels still carrying key colour;
  **0.0000 on all 60 assets**.

## 6 · Background removal — why there is no pink or white fringe

1. the key colour is measured from the image border (median), never assumed;
2. alpha comes from magenta-ness `min(R,B) − G`, but a pixel may only become
   transparent if it is genuinely close to the key — purple robes, red seals and
   warm skin keep their opacity;
3. small enclosed holes are filled, big through-gaps (between legs, under a gate)
   stay transparent;
4. **colour bleed** — every semi-transparent pixel takes the colour of the
   nearest opaque pixel, so stored RGB contains no key colour at all
   (un-premultiplying instead is what recreates the classic pink rim);
5. RGB and alpha are resized separately, alpha below 3 % is zeroed, the sprite is
   cropped to its alpha bbox, scaled to the spec `fit`, centred and stamped so
   its feet sit on y=488;
6. QC measures the finished 512 sprite; anything above 1 % key-coloured rim
   fails the build (`normalize.py` exits 2).

## 7 · Regenerating / extending

```bash
cd work/timelapse/assets_civ
python3 gen_assets.py                 # only missing raws, 4 in parallel
python3 gen_assets.py --force unit_army_egypt
python3 normalize.py --sheet          # assets/ + manifest.json + contact sheet
python3 build_inmap.py --sheet        # 7 in-map cuts
python3 build_catalog.py --all        # the three catalogue sheets
```

Add a piece by appending one tuple to `SPECS` in `specs.py`
(`id, era, category, fit_px, KR label, prompt subject`) and re-running steps 1–3.

## 8 · Known limits

* Generated pieces sometimes ship their own sculpted plinth or a faint painted
  shadow; both are kept and read as part of the miniature. The composer's
  `foot` line keeps the ring under the model rather than under that shadow.
* Ships and city assets are wide, so at the same `frac` they occupy more width
  than a figure — that is intentional (Civ does the same).
* Everything here is AI-generated inside this workspace; no third-party sprite,
  icon pack or font-outline asset was imported, so there is no external licence
  to track.
