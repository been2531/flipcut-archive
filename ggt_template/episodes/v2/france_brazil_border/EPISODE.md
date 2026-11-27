# france_brazil_border — France's longest land border is with Brazil

First **original** episode for @globeflipx (not a remake of a reference video):
70.0 s, 16 beats, 201 spoken words (192 wpm inside the speech, 172 wpm overall).

| | |
|---|---|
| story | `story_v2.json` (built by `make_story.py`, `--fit` re-scales the overlay windows to the measured beat lengths) |
| timeline | `out/master_timeline.json` — Supertonic M1 1.13x + Whisper alignment (matched 201/201) |
| plates | `eu_wide`, `eu_west_z8`, `guiana_mid_z7`, `france_guiana_z8`, `guiana_s2_z10`, `oyapock_z12`, `kourou_z12`, `world_z4` |
| QC | **87/89** gates (`ggt.py qc france_brazil_border`) |
| render | 2100 frames, 1080×1920 / 30 fps, AAC 48 kHz, −14.2 LUFS |

## The facts the script rests on

* France–Brazil border: **730.4 km** — 303.2 km along the watershed of the Guiana
  plateau and 427.2 km down the **Oyapock**. Longest of France's land borders;
  the shortest of Brazil's ten. (fr.wikipedia « Frontière entre le Brésil et la
  France », IGN figures; CNES Geoimage gives 730 km with 430 km of Oyapock.)
* Metropolitan France, longest first: **Spain 623 km**, Belgium 620, Switzerland
  573, Italy 488, Germany 451, Luxembourg 73, Andorra 57, Monaco 4.4
  (CIA World Factbook 2025: 2,892.4 km metropolitan total).
* French Guiana: département since **1946**, 83,000 km² (the largest), an EU
  outermost region, the euro. Paris–Cayenne ≈ 7,078 km (great circle).
* 1900: the Franco-Brazilian dispute over the land between the Oyapock and the
  Araguari was settled by Swiss arbitration in Bern — the line went to the
  Oyapock.
* The Oyapock bridge (378 m, opened 2017) is the only road crossing between
  France and Brazil: Oiapoque (Amapá) ↔ Saint-Georges-de-l'Oyapock.

## Geometry

`border_geom.json` is the France–Brazil boundary chained from the OpenStreetMap
boundary ways (mouth of the Oyapock 4.508 N 51.637 W → Suriname tripoint
2.340 N 54.506 W), split where the official 303.2 km watershed leg ends.
`spain_geom.json` is the France–Spain boundary from Natural Earth 10m boundary
lines, stitched across Andorra.

Every `measure` carries `text` + `basis: official` + `basis_note`, because a
polyline drops the meanders and its drawn span is shorter than the traced
length: 730.4 → 636 km, 427.2 → 389, 303.2 → 247, 623 → 577. `MEASURE_BASIS`
reports those deltas instead of the label arguing with the line.

## What still fails (measured, not hidden)

* `PAUSE_BAND` — 0.946 s against a 0.9 s limit: the voice holds after
  "…at six hundred and twenty," in b03. Rewording the clause did not move it;
  the pause lives inside that take.
* `PROP_DENSITY` — the episode carries no 3D props (no rocket bake for Kourou,
  nothing that earns its place in the Europe beats), so the gate that wants an
  icon on screen for half of every caption window fails. chile / dingo /
  greenland fail the same gate.

## Devices used

`measure` on a polyline (both border legs and the Pyrenees), `route` draw-on for
the border, `label` / `capital`, `chip`, `number`, `pin`, plate fills of France,
Spain, Belgium, Switzerland, French Guiana and Amapá (the 1900 claim), the
`cruise` ease across the Atlantic and one `cut` into Guiana.
