#!/usr/bin/env python3
"""Build the `historical_war` geo bank: border sources, indexed and pre-cut.

Three border sources are indexed, with their licence status recorded because it
decides whether the frame can be monetised:

  cliopatria       Seshat/Cliopatria v0.21, -3400..2024, 13,797 polity rows
                   CC BY 4.0  -> commercial OK   (geo_bank/historical_war/cliopatria*)
  cshapes          CShapes 2.0 (ETH Zurich), 1886..2019, 710 country-periods
                   CC BY-NC-SA 4.0 -> NON-COMMERCIAL only  (reference/QA only)
  historical_basemaps  aourednik/historical-basemaps, ~100 BC..1994 key years
                   GPL-3.0 -> commercial use allowed, copyleft on redistribution

Existing files (not copied, only indexed):
  work/timelapse/data/cliopatria/cliopatria_polities_only_v021.geojson
  work/timelapse/data/cshapes/CShapes-2.0.shp (+ .dbf/.shx/.prj)
  work/timelapse/data/world_*.geojson            (historical-basemaps extracts)

Writes:
  historical_war/SOURCE.json
  historical_war/cliopatria_index.json
  historical_war/cliopatria_snapshots/<year>.geojson
  historical_war/cshapes_index.json
  historical_war/cshapes_snapshots/<year>.geojson
  historical_war/historical_basemaps_index.json
  historical_war/borders.py            (unified reader; also rewritten here check)

    python3 geo_bank/build_historical.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data"
OUT = HERE / "historical_war"

CURATED_YEARS = [1886, 1900, 1914, 1918, 1920, 1939, 1945, 1960, 1989, 1994, 2019]
CSHAPES_AS_OF = "{y}-07-01"          # mid-year: after January treaty dates, before autumn wars

CLIOPATRIA = DATA / "cliopatria" / "cliopatria_polities_only_v021.geojson"
CSHAPES = DATA / "cshapes" / "CShapes-2.0.shp"

PROPS_RE = re.compile(r'"properties":\s*\{(.*?)\}\s*,\s*"geometry"')


# ---------------------------------------------------------------- cliopatria
def _num(props: str, key: str):
    m = re.search(r'"%s":\s*(?:"([^"]*)"|(-?[\d.]+))' % key, props)
    if not m:
        return None
    return m.group(1) if m.group(1) is not None else float(m.group(2))


def read_cliopatria():
    """Yield (properties dict, feature dict) one row at a time (one line per feature)."""
    with open(CLIOPATRIA, encoding="utf-8") as f:
        for line in f:
            if '"type": "Feature"' not in line:
                continue
            feat = json.loads(line.strip().rstrip(","))
            p = feat["properties"]
            yield {
                "name": p.get("Name"),
                "from_year": p.get("FromYear"),
                "to_year": p.get("ToYear"),
                "area_km2": round(p["Area"]) if p.get("Area") is not None else None,
                "type": p.get("Type"),
                "wikipedia": p.get("Wikipedia") or None,
                "wikidata": p.get("Wikidata") or None,
                "components": p.get("Components") or None,
            }, feat


def _round_geom(geom, nd=3):
    def rr(coords):
        if isinstance(coords[0], (int, float)):
            return [round(coords[0], nd), round(coords[1], nd)]
        return [rr(c) for c in coords]
    if geom is None:
        return None
    return {"type": geom["type"], "coordinates": rr(geom["coordinates"])}


def _npoints(geom) -> int:
    def count(coords):
        if isinstance(coords[0], (int, float)):
            return 1
        return sum(count(c) for c in coords)
    return count(geom["coordinates"]) if geom else 0


def build_cliopatria():
    index, snap = [], {y: [] for y in CURATED_YEARS}
    n_rows = 0
    for props, feat in read_cliopatria():
        n_rows += 1
        geom = feat.get("geometry")
        if props["type"] == "POLITY":
            index.append({k: props[k] for k in
                          ("name", "from_year", "to_year", "area_km2", "wikidata", "components")})
        fy, ty = props["from_year"], props["to_year"]
        if fy is None or ty is None:
            continue
        for y in CURATED_YEARS:
            if fy <= y <= ty and props["type"] == "POLITY":
                g = _round_geom(geom)
                if g and _npoints(g) >= 4:
                    snap[y].append({
                        "type": "Feature",
                        "properties": {"name": props["name"], "area_km2": props["area_km2"],
                                       "wikidata": props["wikidata"]},
                        "geometry": g,
                    })

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "cliopatria_snapshots").mkdir(exist_ok=True)
    with open(OUT / "cliopatria_index.json", "w", encoding="utf-8") as f:
        json.dump({
            "dataset": "Cliopatria v0.21 (Seshat: Global History Databank)",
            "file": str(CLIOPATRIA.relative_to(ROOT)),
            "licence": "CC BY 4.0",
            "attribution": "Borders: Cliopatria v0.21 (Seshat) — CC BY 4.0",
            "commercial_ok": True,
            "resolution": "one polygon per polity per period; FromYear/ToYear are year-granular",
            "count": len(index),
            "polities": index,
        }, f, ensure_ascii=False, indent=0)

    sizes = {}
    for y, feats in snap.items():
        path = OUT / "cliopatria_snapshots" / f"{y}.geojson"
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"type": "FeatureCollection",
                       "licence": "CC BY 4.0",
                       "attribution": "Borders: Cliopatria v0.21 (Seshat) — CC BY 4.0",
                       "as_of": y, "features": feats}, f, ensure_ascii=False)
        sizes[y] = path.stat().st_size
    print(f"cliopatria: {n_rows} rows -> index {len(index)}, snapshots "
          + ", ".join(f"{y}:{len(snap[y])}" for y in CURATED_YEARS))
    return sizes, snap


# ---------------------------------------------------------------- cshapes
def build_cshapes():
    import shapefile

    r = shapefile.Reader(str(CSHAPES), encoding="latin-1")
    fields = [f[0] for f in r.fields[1:]]
    rows, shapes = [], []
    for rec, shp in zip(r.iterRecords(), r.iterShapes()):
        d = dict(zip(fields, rec))
        b = [round(x, 3) for x in shp.bbox]
        rows.append(dict(
            name=str(d["cntry_name"]).strip(),
            gwcode=int(d["gwcode"]),
            area_km2=round(float(d["area"])),
            capital=(str(d["capname"]).strip() or None),
            capital_lonlat=[round(float(d["caplong"]), 4), round(float(d["caplat"]), 4)]
            if d["caplong"] is not None and d["caplat"] is not None else None,
            start=f"{int(d['gwsyear']):04d}-{int(d['gwsmonth'] or 1):02d}-{int(d['gwsday'] or 1):02d}",
            end=f"{int(d['gweyear']):04d}-{int(d['gwemonth'] or 12):02d}-{int(d['gweday'] or 28):02d}",
            bbox=b,
        ))
        shapes.append(shp)

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "cshapes_snapshots").mkdir(exist_ok=True)
    with open(OUT / "cshapes_index.json", "w", encoding="utf-8") as f:
        json.dump({
            "dataset": "CShapes 2.0",
            "file": str(CSHAPES.relative_to(ROOT)),
            "source": "https://icr.ethz.ch/data/cshapes/",
            "citation": "Schvitz, Girardin, Ruegger, Weidmann, Cederman & Gleditsch 2022, "
                        "Journal of Conflict Resolution 66(1):144-161",
            "licence": "CC BY-NC-SA 4.0",
            "licence_evidence": "Paper: 'available free of charge for academic and other "
                                "non-commercial purposes'; third-party citations give CC BY-NC-SA 4.0. "
                                "The ETH download page has an empty License section and the codebook "
                                "states no licence.",
            "commercial_ok": False,
            "use_policy": "reference/QA only — do not put in a monetised video",
            "coverage": "1886-01-01 .. 2019-12-31, independent states + dependencies, de jure borders",
            "count": len(rows),
            "countries": len({x["name"] for x in rows}),
            "periods": rows,
        }, f, ensure_ascii=False, indent=0)

    sizes = {}
    for y in CURATED_YEARS:
        date = CSHAPES_AS_OF.format(y=y)
        feats = []
        for row, shp in zip(rows, shapes):
            if not (row["start"] <= date <= row["end"]):
                continue
            g = _round_geom(shp.__geo_interface__)
            if not g or _npoints(g) < 4:
                continue
            feats.append({"type": "Feature",
                          "properties": {"name": row["name"], "area_km2": row["area_km2"],
                                         "capital": row["capital"], "gwcode": row["gwcode"]},
                          "geometry": g})
        path = OUT / "cshapes_snapshots" / f"{y}.geojson"
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"type": "FeatureCollection",
                       "licence": "CC BY-NC-SA 4.0 (NON-COMMERCIAL)",
                       "as_of": date, "features": feats}, f, ensure_ascii=False)
        sizes[y] = (len(feats), path.stat().st_size)
    print("cshapes: " + ", ".join(f"{y}:{n}" for y, (n, _) in sizes.items()))
    return sizes


# ---------------------------------------------------------------- historical baseline maps
def build_hbm():
    years = []
    for p in sorted(DATA.glob("world_*.geojson")):
        name = p.stem                      # world_bc1000 / world_1800
        m = re.match(r"world_(bc)?(\d+)$", name)
        if not m:
            continue
        y = int(m.group(2)) * (-1 if m.group(1) else 1)
        d = json.loads(p.read_text(encoding="utf-8"))
        names = []
        for ft in d.get("features", []):
            nm = (ft.get("properties") or {}).get("NAME")
            if nm and nm not in names:
                names.append(nm)
        years.append({"year": y, "file": str(p.relative_to(ROOT)),
                      "bytes": p.stat().st_size, "features": len(d.get("features", [])),
                      "names": names[:60], "n_names": len(names)})
    years.sort(key=lambda x: x["year"])
    with open(OUT / "historical_basemaps_index.json", "w", encoding="utf-8") as f:
        json.dump({
            "dataset": "historical-basemaps (aourednik)",
            "source": "https://github.com/aourednik/historical-basemaps",
            "licence": "GPL-3.0",
            "commercial_ok": True,
            "licence_caution": "GPL-3.0 is copyleft: redistributing a derived dataset obliges the "
                               "same licence. Keep it as a rendering source or replace with "
                               "Cliopatria/OHM where possible.",
            "note": "Project self-describes as work in progress; the archive found identical "
                    "geometry for Egypt/Assyria/Babylonia across bc1500/bc1000/bc700, so these "
                    "files are not reliable for BC empire borders.",
            "count": len(years),
            "years": years,
        }, f, ensure_ascii=False, indent=1)
    print(f"historical-basemaps: {len(years)} years "
          f"({years[0]['year']}..{years[-1]['year']})" if years else "historical-basemaps: none")
    return years


# ---------------------------------------------------------------- source record
def write_source(csize, hbm):
    src = {
        "playlist": "historical_war",
        "coordinate_order": "lon,lat",
        "primary_border_source": {
            "id": "cliopatria",
            "licence": "CC BY 4.0",
            "commercial_ok": True,
            "attribution": "Borders: Cliopatria v0.21 (Seshat) — CC BY 4.0",
            "why": "only global -3400..2024 border set with a commercial-OK licence",
        },
        "sources": [
            {"id": "cliopatria", "licence": "CC BY 4.0", "commercial_ok": True,
             "path": "data/cliopatria/cliopatria_polities_only_v021.geojson",
             "coverage": "-3400..2024, 13,797 polity periods",
             "limitations": ["year-granular rows (no exact change dates)",
                             "no front lines, only polity extents",
                             "polity naming is historiographic, not diplomatic"]},
            {"id": "cshapes", "licence": "CC BY-NC-SA 4.0", "commercial_ok": False,
             "path": "data/cshapes/CShapes-2.0.shp",
             "coverage": "1886..2019, 710 country periods, 252 countries, de jure borders",
             "limitations": ["NON-COMMERCIAL — reference/QA only",
                             "no front lines", "drops changes < 10,000 km2",
                             "ignores unrecognised secessions and wartime reversals"]},
            {"id": "historical_basemaps", "licence": "GPL-3.0", "commercial_ok": True,
             "path": "data/world_*.geojson",
             "coverage": f"{hbm[0]['year']}..{hbm[-1]['year']}, {len(hbm)} key-year files",
             "limitations": ["copyleft", "work in progress", "not reliable for BC empires"]},
            {"id": "natural_earth", "licence": "Public domain", "commercial_ok": True,
             "path": "work/timelapse/data/ne_rivers + flipcut-archive/ggt_template/data/ne_rings.json",
             "note": "present-day coastlines/borders only; used as the modern reference layer"},
            {"id": "openhistoricalmap", "licence": "CC0", "commercial_ok": True,
             "path": "data/ohm/rel_*.json (Poland region only)",
             "coverage": "hand-picked relations, not a global layer",
             "limitations": ["coverage varies by region/date", "not indexed as a time series here"]},
        ],
        "snapshot_dates": {"cshapes": CSHAPES_AS_OF, "cliopatria": "{year} (year row)"},
        "front_line_gap": "No open dataset in hand maps war front lines over time. "
                          "Battle/front overlays must be authored per episode (as the Poland "
                          "render did with the 28 Sep 1939 treaty line).",
        "cshapes_snapshot_sizes": {str(k): {"features": v[0], "bytes": v[1]} for k, v in csize.items()},
        "curated_years": CURATED_YEARS,
    }
    with open(OUT / "SOURCE.json", "w", encoding="utf-8") as f:
        json.dump(src, f, ensure_ascii=False, indent=1)


def main():
    build_cliopatria()
    csize = build_cshapes()
    hbm = build_hbm()
    write_source(csize, hbm)
    for p in sorted(OUT.glob("*snapshots/*.geojson")):
        print(f"  {p.relative_to(OUT)}  {p.stat().st_size/1024:.0f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
