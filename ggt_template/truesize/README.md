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

## Beat grammar (`scenes[].kind`)

| kind | what it does |
|---|---|
| `merc_open` | familiar Mercator frame, both countries filled and labelled |
| `merc_hold` | same projection, pushing in — the "lie" beat |
| `ee_compare` | Equal Earth, entered through a moving wipe: the shapes correct in place |
| `transplant` | country A keeps its pixel size and slides onto B |
| `tiles` | B fills progressively with A; the counter runs to the ratio |
| `overflow` | the part of B that does not fit inside A, drawn hot |
| `verdict` | full-frame card: the ratio, both published areas, the sources |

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
