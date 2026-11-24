#!/usr/bin/env python3
"""Episode timeline sheet for the three hybrid pilots — one row per episode.

    python3 scenarios/hybrid_v2/hybrid_timeline.py

Writes work/timelapse/out_hybrid_v2/hybrid_timeline.png and a copy in downloads/.
Bars are drawn from the JSON's own `seconds`/`tail_s`, so the picture cannot disagree
with the files: a bar that ends past 58 s or a tail that leaves 0.5–0.7 s is visible.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle

_KFONT = "/workspace/.local/share/fonts/NotoSansKR.ttf"
if Path(_KFONT).exists():
    font_manager.fontManager.addfont(_KFONT)
    plt.rcParams["font.family"] = font_manager.FontProperties(fname=_KFONT).get_name()

HERE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "out_hybrid_v2"
DOWNLOADS = Path("/workspace/downloads")

EPISODES = [
    ("bible_01_hezekiah_sennacherib", "성경 · 히스기야 vs 산헤립"),
    ("past_01_hannibal_cannae", "과거 전쟁 · 한니발 칸나이"),
    ("modern_01_hormuz_tsmc_chokepoint", "현대 지정학 · 호르무즈/대만"),
]
MAP_C, VIG_C, TAIL_C = "#2f4f6f", "#b4692a", "#e0b070"


def blend(hex_a, hex_b, t=0.45):
    a = tuple(int(hex_a[i:i + 2], 16) for i in (1, 3, 5))
    b = tuple(int(hex_b[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def main():
    OUT.mkdir(exist_ok=True)
    docs = [(eid, label, json.loads((HERE / f"{eid}.json").read_text(encoding="utf-8")))
            for eid, label in EPISODES]
    fig, axes = plt.subplots(3, 1, figsize=(17, 9.2),
                             gridspec_kw={"height_ratios": [1, 1, 1]})
    fig.patch.set_facecolor("#12100e")
    for ax, (eid, label, doc) in zip(axes, docs):
        ax.set_facecolor("#12100e")
        t = 0.0
        for c in doc["cuts"]:
            col = MAP_C if c["scene"] == "map" else VIG_C
            ax.add_patch(Rectangle((t, 0), c["seconds"], 1, color=col, ec="#0e0c0a", lw=1.2))
            # sentence-end tail drawn as a gold bar along the bottom edge
            ax.add_patch(Rectangle((t + c["seconds"] - c["tail_s"], 0.0), c["tail_s"], 1.0,
                                   facecolor=blend("#2f4f6f" if c["scene"] == "map" else "#b4692a",
                                                   TAIL_C), edgecolor="none"))
            ax.text(t + 0.12, 0.82, f"{c['n']}", color="#f7e9d7", fontsize=11, weight="bold")
            ax.text(t + 0.12, 0.60, c["year_label"], color="#cfd9e6", fontsize=8)
            sub = c["subtitle_1line"]
            if len(sub) > 31:
                sub = sub[:30].rstrip() + "…"
            ax.text(t + 0.12, 0.30, sub, color="#f2e6da", fontsize=6.8)
            tag = (c["backdrop"].replace("bg_", "").replace("_", " ")[:22]
                   if c["scene"] == "vignette" else c["zoom"])
            ax.text(t + 0.12, 0.09, tag, color="#e6b98a" if c["scene"] == "vignette" else "#9fb6cc",
                    fontsize=6.5, style="italic")
            t += c["seconds"]
        ax.axvline(55, color="#b9ab98", lw=1.1, ls="--", alpha=0.8)
        ax.axvline(58, color="#b9ab98", lw=1.1, ls="--", alpha=0.8)
        ax.text(55.1, 1.02, "55 s", color="#b9ab98", fontsize=7)
        ax.text(58.1, 1.02, "58 s", color="#b9ab98", fontsize=7)
        ax.set_xlim(0, 60)
        ax.set_ylim(0, 1)
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_color("#3a332e")
        ax.tick_params(colors="#9d8f84", labelsize=8)
        ax.set_title(f"{label}   —   {doc['duration_target_s']} s · {len(doc['cuts'])} cuts "
                     f"({sum(1 for c in doc['cuts'] if c['scene'] == 'map')} map / "
                     f"{sum(1 for c in doc['cuts'] if c['scene'] == 'vignette')} vignette)",
                     color="#f6e7d8", fontsize=10.5, loc="left")
    axes[-1].set_xlabel("seconds (dashed: 55 / 58 s playlist window; translucent gold strip at each cut end: 0.5–0.7 s tail)",
                        color="#9d8f84", fontsize=9)
    fig.suptitle("flipcut-hybrid/2.0 — 3 pilots, 55–58 s, map cuts + film vignettes",
                 color="#fbf1e5", fontsize=13)
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    p = OUT / "hybrid_timeline.png"
    fig.savefig(p, dpi=120, facecolor=fig.get_facecolor())
    plt.close(fig)
    DOWNLOADS.mkdir(exist_ok=True)
    shutil.copy2(p, DOWNLOADS / "flipcut_hybrid_timeline.png")
    print("timeline:", p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
