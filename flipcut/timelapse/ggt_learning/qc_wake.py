#!/usr/bin/env python3
"""QC gate: ship-wake direction, length-vs-speed, and texture repeat.

Prefers a renderer sidecar (*.wake.json) with per-frame ship pose + wake
geometry. Video-only mode is a weaker check (foam aspect + heading proxy).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ggt_env as GE  # noqa: E402

RULES_DEFAULT = Path(__file__).resolve().parent / "rules.yaml"


def evaluate(sidecar: Path, rules: dict) -> dict:
    data = json.loads(sidecar.read_text())
    samples = data.get("samples") or []
    heading_err = [s["heading_err_deg"] for s in samples if s.get("heading_err_deg") is not None]
    length_ratio = [s["length_over_speed"] for s in samples if s.get("length_over_speed") is not None]
    hold = float(rules.get("stopped_hold_s", 1.6))
    energy_when_stopped = [s["energy"] for s in samples
                           if s.get("speed_px_s", 99) < rules.get("stopped_speed_px_s", 8)
                           and s.get("stopped_for_s", 0) >= hold]
    tile = [s.get("tile_score", 0) for s in samples]

    def p90(xs):
        if not xs:
            return 0.0
        import numpy as np
        return float(np.quantile(np.array(xs, dtype=float), 0.90))

    max_err = max(heading_err) if heading_err else 0.0
    stopped_p90 = p90(energy_when_stopped)
    tile_p90 = p90(tile)
    fail_err = float(rules.get("heading_err_deg_fail", 28))
    warn_err = float(rules.get("heading_err_deg_warn", 18))
    fail_stop = float(rules.get("stopped_energy_fail", 0.55))
    warn_stop = float(rules.get("stopped_energy_warn", 0.35))
    fail_tile = float(rules.get("tile_score_fail", 0.62))
    flags = []
    status = "PASS"
    if max_err >= fail_err:
        flags.append(f"heading_err_deg={max_err:.1f}>={fail_err}")
        status = "FAIL"
    elif max_err >= warn_err:
        flags.append(f"heading_err_deg={max_err:.1f}>={warn_err}")
        status = "WARN"
    if stopped_p90 >= fail_stop:
        flags.append(f"stopped_energy_p90={stopped_p90:.2f}>={fail_stop}")
        status = "FAIL"
    elif stopped_p90 >= warn_stop and status != "FAIL":
        flags.append(f"stopped_energy_p90={stopped_p90:.2f}>={warn_stop}")
        status = "WARN" if status == "PASS" else status
    if tile_p90 >= fail_tile:
        flags.append(f"tile_score_p90={tile_p90:.2f}>={fail_tile}")
        status = "FAIL"
    return dict(
        status=status, flags=flags, n_samples=len(samples),
        heading_err_deg_max=round(max_err, 2),
        stopped_energy_p90=round(stopped_p90, 3),
        tile_score_p90=round(tile_p90, 3),
        length_over_speed_p90=round(p90(length_ratio), 3),
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sidecar", type=Path, required=True)
    ap.add_argument("--rules", type=Path, default=RULES_DEFAULT)
    ap.add_argument("--out-json", type=Path, default=None)
    args = ap.parse_args()
    rules = yaml.safe_load(args.rules.read_text())["wake_qc"]
    if not args.sidecar.is_file():
        print("Wake QC: FAIL | missing sidecar", args.sidecar)
        return 2
    data = json.loads(args.sidecar.read_text())
    out = args.out_json or GE.out_dir() / "qc_wake_report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if data.get("enabled") is False:
        report = dict(
            status="SKIP", reason=data.get("reason") or "wake module off",
            n_samples=len(data.get("samples") or []),
            heading_err_deg_max=0.0, stopped_energy_p90=0.0, tile_score_p90=0.0,
            flags=[],
        )
        out.write_text(json.dumps(report, indent=2))
        print(f"Wake QC: SKIP | reason={report['reason']}")
        print("Report:", out)
        return 0
    report = evaluate(args.sidecar, rules)
    out.write_text(json.dumps(report, indent=2))
    print(f"Wake QC: {report['status']} | heading_err_max={report['heading_err_deg_max']} "
          f"stopped_energy_p90={report['stopped_energy_p90']} tile_p90={report['tile_score_p90']} "
          f"flags={report['flags'] or '-'}")
    print("Report:", out)
    return 0 if report["status"] != "FAIL" else 2


if __name__ == "__main__":
    raise SystemExit(main())
