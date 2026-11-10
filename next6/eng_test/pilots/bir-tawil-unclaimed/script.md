# Pilot — Earth's Glitches
**Slug:** `bir-tawil-unclaimed`
**Working title:** The Desert Neither Egypt Nor Sudan Will Claim
**Target length:** 40–45 s (~105 spoken words)
**Playlist:** Earth's Glitches
**Engine group:** E03 Geography
**Reuse:** Boundary morph grammar from diomede / spain-africa; desert basemap

## Narration (English)

**HOOK (0–8s)**
Zoom into the Egypt–Sudan border and you will find a blank.
About two thousand seventy-two square kilometers of desert called Bir Tawil—
claimed by neither country.

**BUILD (8–24s)**
In eighteen ninety-nine, Britain drew a straight line on the twenty-second parallel.
In nineteen oh two, it drew a different administrative line for tribal lands.
Egypt still argues for eighteen ninety-nine.
Sudan still argues for nineteen oh two.

**TWIST (24–36s)**
Those two lines swap two prizes.
The valuable Hala’ib Triangle on the Red Sea is claimed by both.
Bir Tawil is claimed by neither—
because taking it would mean giving up Hala’ib.

**CLOSE (36–45s)**
So the map keeps a hole on purpose.
Not lost—just unwanted, on paper.
Earth’s glitch, drawn in ink.

## Beat list (modules + props)

| # | t (s) | Beat | Modules | ggt calls / graphics | models3d props |
|---|---|---|---|---|---|
| 1 | 0–4 | NE Africa approach | World Map, Camera | `DiveZoom` Egypt–Sudan border | — |
| 2 | 4–8 | Reveal blank polygon | Boundary, Label | `GeoPoly`/`OutlineDraw` Bir Tawil; `TypeLabel` “UNCLAIMED” | `rock_large`, `tree_palm` |
| 3 | 8–14 | 1899 straight parallel | Timeline (partial), Boundary | draw 22nd-parallel line; `DateBanner` “1899” | — |
| 4 | 14–20 | 1902 administrative kink | Timeline, Boundary | morph to 1902 line; `DateBanner` “1902” | — |
| 5 | 20–24 | Dual claims anim | Label, Story | `FlagPin` EG vs SD; `FacingPair` optional portraits skipped (keep map-first) | `flag_pole` ×2 |
| 6 | 24–30 | Hala’ib highlight | Boundary, Camera | `TerritoryTint` Hala’ib (both-claim); `Focus` Red Sea coast | `pp_oil_rig` optional (resource cue — only if VO mentions value, else skip) |
| 7 | 30–36 | Bir Tawil reject | Story | `ProhibitionStamp` / both flags pull away; `RoadSign` TOP=HALA’IB BOTTOM=BIR TAWIL | — |
| 8 | 36–42 | Purposeful hole | Label | hold outline; `TypeLabel` “STATUS UNDETERMINED” (Britannica wording) | — |
| 9 | 42–45 | Close drift | Camera | HOLD_DRIFT; series endcard “Earth’s Glitches” | — |

## Fact locks
- Bir Tawil / Biʾr Ṭawīl area ~2,072 km²; Britannica “status undetermined”.
- Hala’ib Triangle ~20,580 km²; claimed by Sudan, de facto Egypt (Britannica).
- Cause: 1899 political vs 1902 administrative lines; claiming Bir Tawil undercuts preferred Hala’ib claim (Britannica / Al Jazeera explainer).
- Avoid “only terra nullius on Earth” absolute unless carefully qualified (Antarctica exception); script uses “claimed by neither country”.

## QC reminders
- Boundary morph must be readable on phone (thick outline, high contrast).
- No fake population or mineral numbers.
- Portrait medallions not required for this glitch.
