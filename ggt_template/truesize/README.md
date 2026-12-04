# truesize/ — ③ True Size Comparison

The viral format where two countries are drawn to scale on one map, first the way
a Mercator web map lies about them, then again in an equal-area projection so the
eye can compare area without the latitude stretch. Reference: `@DestruktorWorld`
「The Real Sizes Of Countries Will Shock You! Part 2」 (9.17 M views, 30.9 k subs).

Three episode pilots ship in `specs/`:

| spec | pair | published ratio | apparent ratio on Mercator | apparent ratio, equal area |
|---|---|---|---|---|
| `ep01_greenland_africa` | Greenland vs Africa | **14.0×** | 1.08 : 1 | 13.3 : 1 |
| `ep02_russia_china` | Russia vs China | **1.78×** | 4.81 : 1 | 1.73 : 1 |
| `ep03_alaska_lower48` | Alaska vs the Lower 48 | **5.18×** | 1.65 : 1 | 5.05 : 1 |

The middle column is not an opinion: `qc.py` counts filled pixels for each
country in the Mercator beat and in the equal-area beat. On Mercator, Greenland
covers as many pixels as Africa (1.08 : 1) — that is the hook, measured.

## v4 — the BrandMap-grade frame (`v4.py`)

The stills under `specs/v4_compositions.json` are the direction the format moves
to after v3: one fixed frame grammar borrowed from BrandMap, per episode the
payoff cut only. `v4.py` renders them; nothing here is an MP4 yet.

```bash
python3 -m ggt_template.truesize.v4 --all --dest /workspace/downloads   # the three stills
python3 -m ggt_template.truesize.v4 --sheets --compare                   # review sheets
```

| rule | what it pins down |
|---|---|
| **A header** | `TRUE SIZE` kicker + one bold white title, left-aligned at y=82/126, closed by a 1 px amber rule at y=222 — inside the top 12 %, identical in every cut |
| **B no zoom-out** | the pair's bounding box hangs from y=264 and is fitted to 55–75 % of the frame height; the map is full-bleed and a wide country (Russia, the Lower 48) is cropped by the frame edge instead of shrinking the picture |
| **C two colours** | the measured country is amber `#FFC94E` with its relief kept, the second country is cyan re-lit from the ground's luminance, labels are black pills, no flag drape, BrandMap navy sea over desaturated land |
| **D number on map** | the ratio (`14.0×`) is set on clean ground found by `best_number_spot` (a low-res land mask of the whole world for that camera); the 140 px result card is gone, the bottom keeps one caption line and the source line |

Scale evidence is white dotted: the equator where it is in shot, plus a vertical
1,000/2,000 km measure at the right edge (Equal Earth's y axis is true ground
distance, so a vertical bar is honest at any latitude — a horizontal one is not).

## v5 — the overlay frame (`v5.py`)

v4 put the two countries side by side in their own places and coloured them;
that is a comparison, not the thing the format is famous for. v5 **carries the
smaller country onto the larger one** at one uniform Equal Earth scale and keeps
the frame to the references' minimum: full-bleed map, two labels, one caption.

```bash
python3 -m ggt_template.truesize.v5 --cut v5_ep01 --dest /workspace/downloads/x.png
python3 -m ggt_template.truesize.v5 --all --sheets --compare --dest /workspace/downloads
```

| rule | what it pins down |
|---|---|
| **1 overlay at true area** | both shapes are drawn with one camera, so one screen pixel is the same km² for both; the small country is only *moved* (an offset in km), never resized — the anchor is the area centroid, not the bbox centre |
| **2 no sticker, no rule** | the `14.0×` / `REAL AREA RATIO` block and the vertical `km` dotted measure are gone; the number lives in the caption sentence |
| **3 full bleed, minimum text** | no kicker, title, amber rule, area table or source line; the map runs to every edge and the frame carries two letterspaced caps labels (no pills) and one white caption line |
| **4 house tone** | BrandMap navy/teal sea over desaturated land; ground country = cyan wash + cyan-white rim, carried country = flat amber + white rim and a soft contact shadow |

Geometry is generalised where a still needs it: `ring_tol_km` (Douglas–Peucker in
*projected* km — the only pass that removes Equal Earth's polar "comb" without
eating area), `simplify_deg`, `smooth_km` (buffer open/close), `clip`, and
`min_ring_km2`. Mask opening/closing is left to the raster side (`open_px`,
`close_px` in `shape_mask`). Labels find their own spot with `auto_spot` — the
deepest point inside the country that the carried country does not cover.

QC of the shipped stills (drawn area through the projection vs the published
figure that goes on screen):

| cut | base drawn / published | carried drawn / published | drawn ratio | published ratio |
|---|---|---|---|---|
| **ep01** Greenland on Africa | 29.97 M / 30.37 M (98.7 %) | 2.06 M / 2.17 M (95.7 %) | 14.5 | 14.02 |
| **ep02** China on Russia | 16.78 M / 17.10 M (98.1 %) | 9.36 M / 9.60 M (97.6 %) | 1.79 | 1.78 |
| **ep03** Alaska on the Lower 48 | 7.93 M / 7.65 M (103.6 %, polygon carries inland water) | 1.43 M / 1.48 M (96.6 %) | 5.56 | 5.18 |

## v5 in motion — the three shorts (`v5motion.py`)

The still is a frame; the format is a video. `v5motion.py` animates the same cut
and imports the still's grade, masks, fills, rims, labels, caption and grain, so
the last frame of the video **is** the shipped still. Two timelines render the
same look: the **three-beat** cut the other two episodes ship, and the
**tempo-first** cut a spec can ask for with a `beats` list (below).

| beat | what moves | what it holds |
|---|---|---|
| **hook** | the camera opens 10 % wider than the payoff and pushes in | the pair at one scale, each in its own place |
| **scale** | the push continues | the two labels arrive |
| **land** | the smaller country lifts off its own ground and is carried onto the larger one (a translation in km — never a resize, never a rotation) and lands with a contact shadow | the v5 frame, held to the end |

Rules the motion keeps, beyond the four above: **k never rises** (the frame only
gains detail); the carried country's label leaves with it and is re-set on its
new ground; the answer caption is held back until the country has actually
landed; the camera is hung inside the plate body, because a 9:16 frame wide
enough to hold Greenland *and* Africa also holds the straight cut where the
plate's land ends at the pole — the one line a full-bleed frame cannot hide.

### tempo-first cut — `beats` in the motion spec

The three-beat cut above is right on a long-form feed and wrong on a shorts one:
measured on the 2026-12-04 sheet, ep01 held its opening framing for **11.6 s**
with the carried country hanging off the top-left corner before the flight
started — on a phone the viewer is gone inside the first second. A cut with a
`beats` list is rendered by `HookRenderer` instead, and the clock is turned
inside out:

| beat | time | what happens |
|---|---|---|
| **fling** | 0.00 – 2.2 s | the country is already in the air on frame 0 (`flight_q0` = 22 % of the travel) and lands at **1.45 s**; the camera opens on the pair at one scale and pushes onto the still's camera so the push and the flight end together |
| **land** | 2.2 – 6.0 s | the landing camera *is* the shipped still; `AFRICA` at 0.75 s, `GREENLAND` at 1.55 s, the answer caption at 2.2 s |
| **why / scale / close** | 6.0 – 18.2 s | explanation: one caption per beat, the push continues and each beat starts with a quicker settle than the last, so every caption change has a movement under it |

What keeps the hook clean:

* **The flight is front-loaded** (`q = 1 − (1 − x)^2.2`): the country is moving on
the first frame and decelerates onto the ground, so no frame of the cut is a
still and the landing still has a held beat to land in.
* **It does not open on the country's own place.** Greenland's own place is the
one spot in Equal Earth that touches the pole, and a frame that holds it also
shows the straight cut where the plate's land ends. Starting 22 % into the
flight keeps the whole frame inside the body and gives frame 0 a country in
motion instead of a country on a shelf (a top gradient, strongest on the wide
opening and gone by the payoff camera, closes what little seam is left).
* **The zoom rate stays inside the house cap.** A 1.4 s push from k 9.98 to 6.5
is 0.43 log-zoom in total; eased it peaks at 0.68/s, over the 0.40 cap, so the
flight camera is mixed near-linear (0.8·x + 0.2·smooth) and peaks at 0.33/s.
* **Labels and the answer arrive on the landing, not before it**: a caption that
promises `14 Greenlands fit inside Africa` while the shape is in the air spends
the reveal early, and a label on a country that is still moving reads as a bug.

```bash
# one cut, end to end (TTS → mix → frames → mp4 → 0.4 s sheet)
python3 -m ggt_template.truesize.v5motion --episode v5m_ep01 --jobs 2
# long cuts can be split; the segments are joined and muxed by --finish
python3 -m ggt_template.truesize.v5motion --episode v5m_ep01 --prepare
python3 -m ggt_template.truesize.v5motion --episode v5m_ep01 --segment 0:370
python3 -m ggt_template.truesize.v5motion --episode v5m_ep01 --finish
# the same cut through the episode entry point
python3 -m ggt_template.truesize.render --episode ep02_russia_china --style v5
```

## v5 combo — three pairs in one 25 s cut (`combo.py`)

Both cuts above spend a whole short on one pair. Measured on the same 2026-12-04
sheet, the reference channels cut the format the other way round: a new country
arrives every five to eight seconds, each flight lands inside ~1.3 s, and the
caption changes only two or three times per pair. That is what `combo.py` does —
it chains three finished stills and leaves the look to `HookRenderer`.

| part | time | pair | claim on screen |
|---|---|---|---|
| 1 | 0.0 – 8.0 s | Greenland → Africa | `14 Greenlands fit inside Africa.` |
| 2 | 8.0 – 16.5 s | China → Africa | `3 Chinas fit inside Africa.` |
| 3 | 16.5 – 25.0 s | Alaska → the Lower 48 | `Alaska is 20% of the Lower 48.` |

Every part opens with its own shape already in the air (`flight_q0` 22 %) and
lands at **1.30 s**; k never rises; one caption per beat, the number in amber;
the last caption is held to the cut, so the next combo arrives on a hard cut with
the new shape already moving. A part may name its opening zoom (`open_k`) and how
far to lean towards the pair's centre (`open_at`): a pair spread across 7–8,000 km
of Asia or North America fits a 9:16 frame only as a strip, so the opening is
sized to the frame rather than to the pair's bounding box.

```bash
python3 -m ggt_template.truesize.combo --stills 0,1.3,8.5,17.8   # look first
python3 -m ggt_template.truesize.combo --prepare                 # TTS + mix + timeline
python3 -m ggt_template.truesize.combo --segment 0:300           # segments join in order
python3 -m ggt_template.truesize.combo --finish --name truesize_v5_combo1
```

**Why part 2 is China on Africa, not China on Russia.** The brief allowed either.
The shipped ep02 pair cannot hold its claim in a combo: at any zoom where China is
legible (k ≤ 9.4) only ~40 % of Russia is inside the frame, so China reads *bigger*
than its ground while the caption says 56 %. Russia on Africa needs k ≈ 10.6, where
the 9:16 frame is taller than the map body — a third of the picture is open ocean,
the plate's Antarctic edge shows at the bottom and Chukotka is clipped at the right.
Africa as the ground holds China whole with margins at k = 6.9, and "a giant lands
on Africa" is the brief's own beat (Greenland in part 1, a second giant in part 2).

Three fixes came out of this cut:

* **`fast_mask(edge_pad=16)`** — `GaussianBlur` used to fade the last pixels of a
  country that runs off the frame to black, so the fill stopped ~4 px short of the
  border and `fast_rim` drew its white band along that inner line: a vertical
  hairline on a shape entering frame (t = 8.1 s). The silhouette is now blurred and
  morphologically opened on an edge-replicated canvas and cropped back; the
  interior is bit-identical to before.
* **`south_fade`** — a combo opening has to show the carried country's own place,
  which makes the frame taller than the map body; the baked plate's smeared
  Antarctic coast then sat under the caption for the first second. It fades to the
  plate's deep water exactly like the northern polar night (`polar_fade`), and
  costs nothing when the frame does not reach that far.
* **`sheet_exact`** — `qc.extract_frames`'s `fps=1/step` resampler dropped one frame
  at a segment join, so every label after 14 s on the review sheet sat 0.4 s early
  (the 16.4 s cell already showed the next combo). The combo sheet selects frames
  by number, `n = round(t·fps)`, so a label cannot drift from its frame.

Delivered (`downloads/truesize_v5_combo1.mp4`, 25.00 s / 750 frames / −14.5 LUFS on
the master, −2.6 dBTP / speech 57 %).

Audio is the archive line end to end: `modules.narrate` (Supertonic M1) for the
three spoken lines, its synthetic SFX bank on the beat table (`whoosh` on the
lift, `boom` on the landing), the CC0 docu bed at −22 dB under the voice, then a
gain-plus-limiter solve to the shorts delivery target — **−14.5 LUFS, True Peak
≤ −2.0 dBTP**.  Linear `loudnorm` alone stops ~2 dB short on this material (the
landing hit reaches the peak ceiling before the loudness does), so the transients
are shaved with a lookahead limiter and the gain is solved against the measured
integrated loudness.

Delivered 2026-12-04 (`downloads/truesize_v5_ep0*.mp4`):

| cut | length | frames | integrated | true peak | speech | drawn ratio / published |
|---|---|---|---|---|---|---|
| ep01 Greenland on Africa (tempo-first, re-cut) | 18.23 s | 547 | −14.5 LUFS | −2.3 dBTP | 52 % | 14.5 / 14.02 |
| ep02 China on Russia | 25.00 s | 750 | −14.5 LUFS | −2.3 dBTP | 49 % | 1.79 / 1.78 |
| ep03 Alaska on the Lower 48 | 25.29 s | 759 | −14.6 LUFS | −2.4 dBTP | 53 % | 5.56 / 5.18 |

ep01 was re-cut the same day on the tempo note above (was 25.86 s / 776 frames /
−14.4 LUFS, with the flight starting at 12.0 s). Its three lines became five so
every beat carries its own sentence; ep02 and ep03 still ship the three-beat cut
and are re-cut one at a time.

Two still corrections came with this cut:

* **ep01 label** — `label_fit` replaces the bare deepest-point search, so the
  `GREENLAND` label is placed against the label's own box and keeps an inner
  margin instead of sitting on the amber's left edge.
* **ep02 anchor** — at `k=6.2` the China overlay ran off both frame edges and
  Russia read as a strip, so the pair was carried north-east
  (`over_anchor −249 / +22`) and the camera opened to `k=7.0`; the caption says
  `56 %` rather than `1.8 … fit inside`, because China's shape does not sit
  inside Russia's outline and the picture has to agree with the sentence.

## Run

```bash
# once: bake both base plates (Mercator + Equal Earth) — ~40 s, cached
python3 -m ggt_template.truesize.basemap

# one episode: TTS → timeline → frames → mp4  (out/<id>/)
python3 -m ggt_template.truesize.render --episode ep01_greenland_africa

# stills only, for a look before a full render
python3 -m ggt_template.truesize.render --episode ep02_russia_china \
        --stills 1.5,7.4,9.6,13.0 --no-audio --dry-run

# QC: 0.4 s contact sheet + label/area/motion/audio gates
python3 -m ggt_template.truesize.qc --all --dest /workspace/downloads

# data-only gate (what CI runs, no render, no ffmpeg)
python3 -m ggt_template.truesize.qc --static
```

`ffmpeg`/`ffprobe` must be on `PATH`; on the bot box they live in `/workspace/bin`
(`audio.py` prepends it). TTS is the archive's Supertonic M1 through
`modules/narrate` — the same voice as every other FlipCut episode.

## Look rules (v3, from the reference channels)

The three pilots are cut to the rules the genre's top channels actually use —
measured off playback frames from @Forceman Big World (106만 views) and
@histriphy (3.0 M views), captured for this PR:

* **The map is the design.** One big centred title, nothing else on the map.
  `spec['hud']` turns the projection chip, the scale bar and the small kicker on
  per format; this one keeps all three off.
* **Quiet ground, loud subject.** The base plate is desaturated (`mute`, 0.55):
  the only saturated colour on screen is the country being measured.
* **Flag drape for countries, flat fill for continents.** `subjects.<a|b>.fill =
  {mode: 'flag', flag: 'RU'}` stretches the national flag across the territory
  bbox, clips it to the outline, multiplies the plate's luminance into it (so it
  lies on the terrain instead of floating), and adds a dark inner ring plus a
  bright rim — the same grammar as `v2core.border.paint_flag_fill` and the
  ranking-map format. A continent (Africa) has no flag and stays a clean flat
  fill. Flags ship in `truesize/assets/flags/` (flagcdn w1280, public-domain
  artwork) so the module renders standalone.
* **Two masses must not merge.** In `transplant` the destination keeps a 0.8
  ghost of its flag, the traveller is 0.97 with a heavier rim and a contact
  shadow; far-flung islets (the Aleutians) are left out of the drape and the
  stroke so a flag never smears into a white line.
* **No dark ending.** The verdict keeps the finished map at full brightness and
  lays a 140 px result bar in the bottom margin (ratio + the two measured
  areas). Nothing dims the frame: `qc.verdict_gate` proves it by re-rendering the
  verdict with the bar suppressed and comparing the frame outside the bar
  (must stay within 3 %).
* **Framing leaves air.** Each camera keeps both territories inside the middle
  ~50–55 % of the frame; `Plate.crop` feathers the edge of the baked plate and
  `Renderer._polar_haze` fades above 74° N, so a wide 9:16 frame never shows a
  straight horizon where the map ends.

## Beat grammar (`scenes[].kind`)

| kind | what it does |
|---|---|
| `merc_open` | familiar Mercator frame, both countries filled and labelled |
| `merc_hold` | same projection, pushing in — the "lie" beat |
| `ee_compare` | Equal Earth, entered through a moving wipe: the shapes correct in place |
| `transplant` | country A keeps its pixel size and slides onto B |
| `tiles` | B fills progressively with A; the counter runs to the ratio |
| `overflow` | the part of B that does not fit inside A, drawn hot |
| `verdict` | finished comparison held, 140 px result bar in the bottom margin |

A projection change is never a cut: the outgoing state and the incoming state are
both rendered and a feathered boundary sweeps across, so the correction reads as
one continuous move.

House rules this respects: the top keyword (`TRUE SIZE` + the pair) is fixed and
identical in every scene; captions sit on one baseline; labels are clamped inside
the safe area and audited for overlap; the scale bar is always on screen, which is
what makes a "same size in pixels" claim checkable.

## Fidelity

* Geometry: Natural Earth 10m admin-0 (`flipcut/legacy/geoglobe/assets/`), public
  domain, simplified once to `cache/countries_ne10.json` (0.02°).
* Area is measured *through Equal Earth* (`geodata.area_km2`), i.e. the area the
  frame actually draws; `geodata.PUBLISHED` carries the citable figure that goes
  on the label with its source. `qc.area_audit` keeps the two within 6 % — the
  polygons are land outlines, so they land 1–2 % under a total-area figure.
* No shape is ever scaled after the projection: the transplant moves a polygon
  and nothing else, which is the only honest way to answer "how many fit".
* Imagery: the repo's Mercator NE2 plate, re-projected once into Equal Earth
  (`basemap.build_ee`) with the same grade applied to both, so the only thing that
  changes between the beats is the projection.

## Known limits

* The NE2 source is 4096 px wide; a frame narrower than ~6,000 km will show soft
  ground detail (the vector coastline stroke keeps the edge crisp). Upgrading the
  plate to NE2 HR is a one-file change in `basemap.MERC`.
* Above ~82° the source is only a smeared ice edge, so the plate fades to deep
  water there (`build_ee`), and the Arctic ice edge still shows as a soft band at
  ~72° N in Alaska/Russia frames.
* Europe as a composite is clipped to the continent box with Russia only west of
  60° E; it is not used by the three pilots (see the PR note on why Indonesia vs
  Europe was not made).
