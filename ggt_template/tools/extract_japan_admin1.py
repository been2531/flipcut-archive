#!/usr/bin/env python3
"""Extract the 47 Japan admin-1 units from the pinned Natural Earth 10m archive.

Usage:
    python3 tools/extract_japan_admin1.py /path/to/ne_10m_admin_1_states_provinces.zip

The output is the Japan-only shapefile consumed by modules.brandmap. The upstream
archive is public domain; its exact source SHA-256 and version are pinned below.
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import tempfile
import zipfile
from pathlib import Path

import shapefile

VERSION = "5.1.1"
SOURCE_SHA256 = "efc59726337323058f9446210adc96673179cd344e053666ee3d28cb58ba2b05"
SOURCE_BASENAME = "ne_10m_admin_1_states_provinces"
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "data" / "boundaries" / "natural_earth_10m_admin1_japan_v5.1.1"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def extract(source: Path, output: Path = OUTPUT_DIR) -> int:
    if sha256(source) != SOURCE_SHA256:
        raise SystemExit(f"source SHA-256 mismatch: {source} (expected Natural Earth {VERSION})")
    with tempfile.TemporaryDirectory() as temp:
        tempdir = Path(temp)
        with zipfile.ZipFile(source) as zf:
            members = [n for n in zf.namelist()
                       if Path(n).name.startswith(SOURCE_BASENAME + ".")]
            if not any(n.endswith(".shp") for n in members):
                raise SystemExit("archive does not contain the expected Natural Earth shapefile")
            zf.extractall(tempdir, members=members)
        shp = next(tempdir.rglob(SOURCE_BASENAME + ".shp"))
        reader = shapefile.Reader(str(shp))
        fields = reader.fields[1:]
        field_names = [field[0] for field in fields]
        selected = [(record, shape) for record, shape in zip(reader.iterRecords(), reader.iterShapes())
                    if dict(zip(field_names, record)).get("admin") == "Japan"
                    and str(dict(zip(field_names, record)).get("iso_3166_2", "")).startswith("JP-")]
        codes = {str(dict(zip(field_names, record))["iso_3166_2"]) for record, _ in selected}
        if len(selected) != 47 or len(codes) != 47:
            raise SystemExit(f"expected 47 unique Japan prefectures; found {len(selected)} rows / {len(codes)} codes")
        output.mkdir(parents=True, exist_ok=True)
        base = output / SOURCE_BASENAME
        writer = shapefile.Writer(str(base), shapeType=reader.shapeType, encoding="utf-8")
        writer.fields = fields
        for record, shape in selected:
            writer.shape(shape)
            writer.record(*record)
        writer.close()
        for suffix in (".prj", ".cpg"):
            sidecar = shp.with_suffix(suffix)
            if sidecar.exists():
                shutil.copyfile(sidecar, base.with_suffix(suffix))
    (output / "VERSION.txt").write_text(
        f"Natural Earth {VERSION} — 10m Admin-1 subset: Japan (47 prefectures)\n"
        f"Source archive SHA-256: {SOURCE_SHA256}\n", encoding="utf-8")
    return len(selected)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_zip", type=Path, help="pinned Natural Earth 10m Admin-1 ZIP archive")
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR)
    args = parser.parse_args()
    count = extract(args.source_zip, args.output)
    print(f"Extracted {count} Japan prefectures to {args.output}")


if __name__ == "__main__":
    main()
