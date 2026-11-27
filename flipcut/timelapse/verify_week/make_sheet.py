#!/usr/bin/env python3
"""One contact sheet for the 7 verified @globeflipx episodes (week of 2026-11-20).

Rows = episodes, columns = cuts, all drawn from the data named in the plan.
    python3 make_sheet.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import verify3 as V
from shapely.ops import unary_union

OUT = Path("/workspace/downloads")

DE = [("1871", "cs:1886-06-01", ["Germany (Prussia)"]),
      ("1919", "cs:1919-07-01", ["Germany (Prussia)"]),
      ("1938", "cs:1939-06-01", ["Germany (Prussia)", "Austria"]),
      ("1945", "hb:1945", ["Germany (Soviet)", "Germany (UK)", "Germany (USA)", "Germany (France)"]),
      ("1949", "cs:1955-06-01", ["German Federal Republic", "German Democratic Republic"]),
      ("1990", "cs:1995-06-01", ["German Federal Republic"])]

AH = [("1914", "cs:1914-06-01", ["Austria-Hungary"]),
      ("1918", "cs:1918-11-20", ["Austria", "Hungary"]),
      ("1919", "cs:1919-10-01", ["Austria", "Hungary"]),
      ("1920", "cs:1921-06-01", ["Hungary"]),
      ("1939", "cs:1939-06-01", ["Hungary"]),
      ("1947", "cs:1950-01-01", ["Hungary"])]

OT = [("1700", "hb:1700", ["Ottoman Empire"]),
      ("1800", "hb:1800", ["Ottoman Empire"]),
      ("1886", "cs:1900-01-01", ["Turkey (Ottoman Empire)"]),
      ("1913", "cs:1913-06-01", ["Turkey (Ottoman Empire)"]),
      ("1920", "cs:1920-06-01", ["Turkey (Ottoman Empire)"]),
      ("1923", "cs:1925-01-01", ["Turkey (Ottoman Empire)"])]

BO = [("1886", "cs:1900-01-01", ["Bolivia", "Paraguay"]),
      ("1903", "cs:1904-06-01", ["Bolivia", "Paraguay"]),
      ("1932", "cs:1932-06-01", ["Bolivia", "Paraguay"]),
      ("1935", "cs:1938-06-01", ["Bolivia", "Paraguay"]),
      ("1938", "cs:1940-06-01", ["Bolivia", "Paraguay"]),
      ("2020", "cs:2015-06-01", ["Bolivia", "Paraguay"])]

CN = [("1800", "hb:1800", ["Qing Empire"]),
      ("1860", "cs:1890-06-01", ["China"]),
      ("1886", "cs:1886-06-01", ["China"]),
      ("1913", "cs:1913-06-01", ["China"]),
      ("1921", "cs:1921-06-01", ["China"]),
      ("1950", "cs:1951-06-01", ["China"])]

IN = [("1886", "cs:1886-06-01", ["India"]),
      ("1937", "cs:1937-06-01", ["India"]),
      ("1947-08-14", "cs:1947-08-14", ["India"]),
      ("1947-08-15", "cs:1947-08-15", ["India", "Pakistan"]),
      ("1949", "cs:1949-06-01", ["India", "Pakistan"]),
      ("1971", "cs:1972-06-01", ["India", "Pakistan", "Bangladesh"])]

ROWS = [
    ("G1 GERMANY 1871-1990", V.Cam(4.5, 24.5, 55.6), DE,
     [("BERLIN", 13.40, 52.52), ("KÖNIGSBERG", 20.51, 54.71), ("VIENNA", 16.37, 48.21)]),
    ("G2 AUSTRIA-HUNGARY 1914-1947", V.Cam(9.0, 27.0, 51.6), AH,
     [("VIENNA", 16.37, 48.21), ("BUDAPEST", 19.04, 47.50), ("PRAGUE", 14.42, 50.09)]),
    ("G3 OTTOMAN 1700-1923", V.Cam(14.0, 52.0, 50.0), OT,
     [("ISTANBUL", 28.98, 41.01), ("CAIRO", 31.24, 30.04), ("BAGHDAD", 44.36, 33.31)]),
    ("G4 BOLIVIA-PARAGUAY 1886-2020", V.Cam(-74.0, -54.0, 0.0), BO,
     [("LA PAZ", -68.15, -16.50), ("ASUNCIÓN", -57.63, -25.26)]),
    ("G5 CHINA 1800-1950", V.Cam(73.0, 135.0, 53.0, 1080, 760), CN,
     [("BEIJING", 116.40, 39.90), ("LHASA", 91.14, 29.65), ("URGA", 106.90, 47.90)]),
    ("G6 INDIA 1886-1971", V.Cam(60.0, 100.0, 37.0, 1080, 1120), IN,
     [("DELHI", 77.20, 28.60), ("KARACHI", 67.00, 24.90), ("DHAKA", 90.40, 23.80)]),
]

MXCUTS = None


def mexico_row(ax_list):
    cam = V.Cam(-120.0, -88.0, 38.0)
    mx, cess, gad, tex = V.mexico_shapes()
    full = V.clean(mx.union(cess).union(gad).union(tex))
    m1836 = V.clean(mx.union(cess).union(gad))
    m1848 = V.clean(mx.union(gad))
    us = V.ne_country("United States of America")
    labs = [("MEXICO CITY", -99.13, 19.43), ("SAN FRANCISCO", -122.42, 37.77)]
    seq = [("1821", full), ("1836", m1836), ("1845", m1836),
           ("1848", m1848), ("1853", mx), ("2020", mx)]
    for ax, (y, g) in zip(ax_list, seq):
        V.draw(ax, cam, {"USA": us}, [(y, g)], labs, y, "", two_tone=False)
    return cam


def main():
    fig, axes = plt.subplots(len(ROWS) + 1, 6, figsize=(7.6, 13.4), dpi=160)
    fig.patch.set_facecolor(V.PAPER)
    for r, (label, cam, cuts, labs) in enumerate(ROWS):
        for c, (y, src, names) in enumerate(cuts):
            ax = axes[r][c]
            if src.startswith("hb:"):
                bg = V.hb(int(src[3:]), cam.region())
            else:
                bg, _ = V.cs(src.split(":")[1], cam.region())
            focus = [(n, bg[n]) for n in names if n in bg]
            V.draw(ax, cam, bg, focus, labs, y, "", two_tone=len(names) > 1)
            if c == 0:
                ax.text(-0.06, 0.5, label, transform=ax.transAxes, rotation=90,
                        va="center", ha="right", fontsize=5.4, color="#3a3024", fontweight="bold")
    mexico_row([axes[len(ROWS)][c] for c in range(6)])
    axes[len(ROWS)][0].text(-0.06, 0.5, "G7 MEXICO 1821-1853", transform=axes[len(ROWS)][0].transAxes,
                            rotation=90, va="center", ha="right", fontsize=5.4,
                            color="#3a3024", fontweight="bold")
    fig.suptitle("globeflipx | 7 episodes x 6 fixed-camera cuts | CShapes 2.0 / historical-basemaps / Natural Earth 10m",
                 fontsize=6.4)
    fig.tight_layout(rect=(0.02, 0, 1, 0.985), h_pad=0.3, w_pad=0.2)
    p = OUT / "globeflipx_week_sheet_2026-11-20.png"
    fig.savefig(p, facecolor=V.PAPER)
    print(p)


if __name__ == "__main__":
    main()
