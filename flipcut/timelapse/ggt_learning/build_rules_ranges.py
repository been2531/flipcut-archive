#!/usr/bin/env python3
"""Write measured ranges into rules.yaml between generated markers (deterministic).

Sources (committed): ggt_scene_type_ranges.json (scene segmentation, GGT n=56),
geoglobetales_presets.json (per-playlist GGT samples), biblical_reference_ranges.json
(10 biblical map Shorts from other channels). Re-run after any re-measurement:
  python3 build_rules_ranges.py [--check]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = HERE / "rules.yaml"
BEGIN, END = "# >>> GENERATED measured_ranges (build_rules_ranges.py) >>>", "# <<< GENERATED measured_ranges <<<"


def r(v, nd=3):
    return None if v is None else round(float(v), nd)


def rng(d: dict | None, nd=3):
    if not d:
        return None
    return [r(d.get("p10"), nd), r(d.get("median"), nd), r(d.get("p90"), nd)]


def yl(v):
    if v is None:
        return "null"
    if isinstance(v, list):
        return "[" + ", ".join(yl(x) for x in v) + "]"
    return json.dumps(v)


def block() -> str:
    seg = json.loads((HERE / "ggt_scene_type_ranges.json").read_text())["aggregate"]
    pre = json.loads((HERE / "geoglobetales_presets.json").read_text())
    bib = json.loads((HERE / "biblical_reference_ranges.json").read_text())
    L = [BEGIN, "# All values [p10, median, p90] from real measurements; 1080x1920 grid; zoom %/s, pan frame-H/s.",
         "scene_type_ranges:", f"  source: ggt_scene_type_ranges.json (segment_scenes.py, GGT n={seg['n_videos']})"]
    keys = [("duration_s", "duration_s", 3), ("zoom_pct_s_median", "zoom_abs_pct_s_median", 2),
            ("zoom_pct_s_p90", "zoom_abs_pct_s_p90", 2), ("pan_h_s_median", "pan_h_s_median", 3),
            ("pan_h_s_p90", "pan_h_s_p90", 3), ("net_scale", "net_scale", 3), ("hold_s", "hold_s", 3),
            ("text_lines_max", "text_lines_max", 1), ("label_cap_pct_h_max", "label_cap_pct_h_max", 2)]
    for t, st in seg["scene_types"].items():
        L.append(f"  {t}:")
        L.append(f"    n_segments: {st['n_segments']}")
        L.append(f"    share_of_videos: {r(st['share_of_videos'])}")
        for out_k, in_k, nd in keys:
            L.append(f"    {out_k}: {yl(rng(st.get(in_k), nd))}")
    tr = seg["transitions"]
    L.append("  transitions:")
    L.append(f"    counts: {{{', '.join(f'{k}: {v}' for k, v in tr['counts'].items())}}}")
    L.append(f"    per_10s_per_video: {yl(rng(tr['per_10s_per_video']))}")
    L.append(f"    dissolve_dur_s: {yl(rng(tr['dissolve_dur_s']))}")
    ty = seg["typography_per_video_medians"]
    L.append("  typography:")
    for k, v in ty.items():
        L.append(f"    {k}: {yl(rng(v))}")
    L.append("playlist_measured:")
    for name, pl in pre["playlists"].items():
        s = pl.get("ggt_analog_sample") or {}
        L.append(f"  {name}:")
        L.append(f"    ggt_measured_n: {s.get('n', 0)}")
        if s.get("n"):
            tc = s.get("tempo_and_camera", {})
            L.append(f"    duration_s: {yl(rng(s.get('duration_s'), 2))}")
            for k in ("moving_frac", "zoom_pct_s_median", "pan_h_s_p90", "hold_median_s", "hold_max_s"):
                L.append(f"    {k}: {yl(rng(tc.get(k)))}")
    a = bib["aggregate"]
    tc, au, co, pal = a["tempo_and_camera"], a["audio"], a["composition"], a["palette"]
    bs = bib["scene_segmentation"]
    L += ["  biblical_other_channels:",
          f"    n: {a['n']}  # biblical map Shorts from other channels (GGT has 0 biblical episodes); see biblical_reference_ranges.json",
          f"    duration_s: {yl(rng(a['duration_s'], 2))}",
          f"    hook_burst_count: {yl(rng(a['hook_0_3s']['burst_count'], 1))}"]
    for k in ("moving_frac", "zoom_pct_s_median", "pan_h_s_median", "pan_h_s_p90", "hold_median_s", "hold_max_s"):
        L.append(f"    {k}: {yl(rng(tc.get(k)))}")
    L.append(f"    ocean_frac_median: {yl(rng(pal.get('ocean_frac_median')))}")
    L.append(f"    map_label_proxy_p90: {yl(rng(co.get('map_label_proxy_p90'), 1))}")
    for k in ("pause_median_ms", "pause_max_ms", "onsets_per_s", "speech_active_frac"):
        L.append(f"    {k}: {yl(rng(au.get(k)))}")
    L.append(f"    transitions_per_10s: {yl(rng(bs['transitions']['per_10s_per_video']))}")
    L.append(f"    number_or_title_cap_pct_h: {yl(rng(bs['typography_per_video_medians'].get('number_or_title_cap_pct_h')))}")
    L.append(f"    place_label_cap_pct_h: {yl(rng(bs['typography_per_video_medians'].get('place_label_cap_pct_h')))}")
    L.append("    use: slower pacing reference for the biblical playlist only (longer holds, fewer transitions);"
             " GGT camera/typography bounds stay the house style")
    L.append(END)
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    s = RULES.read_text()
    b = block()
    if BEGIN in s:
        i0, i1 = s.index(BEGIN), s.index(END) + len(END) + 1
        new = s[:i0] + b + s[i1:]
    else:
        new = s.rstrip("\n") + "\n\n" + b
    if args.check:
        ok = new == s
        print("OK" if ok else "rules.yaml generated block is stale")
        return 0 if ok else 1
    RULES.write_text(new)
    print(f"updated {RULES.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
