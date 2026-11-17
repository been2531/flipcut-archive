#!/usr/bin/env python3
"""Negative proof for the 2026-11-15 device gates — each gate must *fire*.

A gate that never blocks anything is decoration. This script builds the defect
case for every device gate and prints the finding it produces, so the bound in
`QC_RULES.md` is demonstrated rather than asserted.

    python3 QA/hook_gates_proof.py            # run, print, write QA/hook_gates_proof.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.core import W, H, plan_glides  # noqa: E402
from modules import boundary, extras  # noqa: E402
from modules import refdevices as rd  # noqa: E402
from modules import qc  # noqa: E402

TOTAL = 10.0


def _keys(hd0=8.4, hd1=8.4):
    return plan_glides([(0.5, 127.2, 38.0, hd0), (8.0, 127.2, 38.0, hd1)], TOTAL)


def _fill(host, alpha=0.7):
    boundary.FactionTint(boundary.country_rings('North Korea'), 0.1, TOTAL,
                         faction='red', alpha=alpha, border_pins=False, host=host,
                         country='North Korea')


CASES = []


def case(name, expect, fn):
    CASES.append((name, expect, fn))


# --- wordmark ---------------------------------------------------------------
def wm_sans():
    el = []
    _fill(el)
    rd.WordmarkHook('Korea', 0.1, TOTAL, fs=170, lon=127.4, lat=38.0, hd_ref=8.4,
                    font='montserrat', host=el)
    return qc.check_wordmark(*_keys(), el, TOTAL)


def wm_small():
    el = []
    _fill(el)
    rd.WordmarkHook('Korea', 0.1, TOTAL, fs=54, lon=127.4, lat=38.0, hd_ref=8.4, host=el)
    return qc.check_wordmark(*_keys(), el, TOTAL)


def wm_long():
    el = []
    rd.WordmarkHook('Korea is a peninsula divided by a line that nobody agreed on '
                    'and everybody drew', 0.1, TOTAL, fs=140, lon=127.4, lat=38.0,
                    hd_ref=8.4, host=el)
    return qc.check_wordmark(*_keys(), el, TOTAL)


def wm_caption():
    el = []
    rd.WordmarkHook('Korea', 0.1, TOTAL, fs=150, lon=127.4, lat=35.2, hd_ref=8.4, host=el)
    return qc.check_wordmark(*_keys(), el, TOTAL)


# --- tilted label ----------------------------------------------------------
def tilt_pill():
    el = [extras.MapLabel('Korea', 127.2, 38.0, 0.1, TOTAL, fs=70, angle_deg=12)]
    return qc.check_tilted_labels(el, TOTAL)


def tilt_flat():
    el = [extras.MapLabel('Korea', 127.2, 38.0, 0.1, TOTAL, fs=70, angle_deg=2,
                          style='text', font='playfair_bold')]
    return qc.check_tilted_labels(el, TOTAL)


def tilt_two():
    el = [extras.MapLabel('Korea', 127.2, 38.0, 0.1, TOTAL, fs=70, angle_deg=20,
                          style='text', font='playfair_bold'),
          extras.MapLabel('Pusan', 129.0, 35.2, 0.1, TOTAL, fs=70, angle_deg=-20,
                          style='text', font='playfair_bold')]
    return qc.check_tilted_labels(el, TOTAL)


# --- icon bubble -----------------------------------------------------------
def bubble_big():
    el = []
    rd.IconBubble('balance_scale', 127.2, 38.0, 0.1, TOTAL, d=220, host=el)
    return qc.check_icon_bubbles(el, TOTAL)


def bubble_missing_icon():
    el = []
    rd.IconBubble('gavel_that_does_not_exist', 127.2, 38.0, 0.1, TOTAL, host=el)
    return qc.check_icon_bubbles(el, TOTAL)


def bubble_bar_stand():
    el = []
    rd.IconBubble('scroll', 127.2, 38.0, 0.1, TOTAL, stroke=9, host=el)
    return qc.check_icon_bubbles(el, TOTAL)


# --- flag card -------------------------------------------------------------
def flag_no_fill():
    el = []
    rd.FlagCard('South Korea', 127.4, 36.6, 0.1, TOTAL, host=el)
    return qc.check_flag_cards(el, TOTAL)


def flag_huge():
    el = []
    extras.CountryFill('South Korea', 0.1, TOTAL, mode='tint', alpha=0.4, host=el)
    el.append(rd.FlagCard('South Korea', 127.4, 36.6, 0.1, TOTAL, w=320, host=el,
                          fill_from='South Korea'))
    return qc.check_flag_cards(el, TOTAL)


# --- bloom -----------------------------------------------------------------
def bloom_noop():
    el = []
    rd.Bloom(0.1, TOTAL, strength=0.0, host=el)
    return qc.check_bloom(*_keys(), el, TOTAL)


def bloom_haze():
    el = []
    rd.Bloom(0.1, TOTAL, threshold=0.05, strength=0.5, host=el)
    return qc.check_bloom(*_keys(), el, TOTAL)


# --- plate -----------------------------------------------------------------
def plate_unknown():
    el = []
    rd.PlateStyle('satellite', 0.0, TOTAL, host=el)
    return qc.check_plates(_keys()[0], _keys()[1], el, TOTAL)


def plate_close_zoom():
    el = []
    rd.PlateStyle('sand', 0.0, TOTAL, host=el)
    return qc.check_plates(*plan_glides([(0.5, 127.2, 38.0, 1.2), (8.0, 127.2, 38.0, 1.2)],
                                       TOTAL), el, TOTAL)


# --- archive card ----------------------------------------------------------
def archive_missing():
    el = []
    rd.ArchivePhotoCard('not_a_library_photo.jpg', 0.2, TOTAL, host=el)
    return qc.check_archive_cards(*_keys(), el, TOTAL)


def archive_pop():
    el = []
    rd.ArchivePhotoCard('hirohito_emperor_showa_1928.jpg', 0.2, TOTAL, w=430,
                        xy=(W * 0.5, H * 0.45), slide=(0, 0), tilt=-6, host=el)
    return qc.check_archive_cards(*_keys(), el, TOTAL)


def archive_tilt():
    el = []
    rd.ArchivePhotoCard('hirohito_emperor_showa_1928.jpg', 0.2, TOTAL, w=430,
                        xy=(W * 0.5, H * 0.45), tilt=-40, host=el)
    return qc.check_archive_cards(*_keys(), el, TOTAL)


# --- font licence ----------------------------------------------------------
def font_unlicensed():
    el = [dict(kind='factory_kinetic', text='x', a=0, b=1,
               font_path='/tmp/SomeRandom-Unlicensed.ttf')]
    return qc.check_font_license(el)


case('WORDMARK_SERIF (sans hook)', 'WORDMARK_SERIF', wm_sans)
case('WORDMARK_SIZE (54 px)', 'WORDMARK_SIZE', wm_small)
case('WORDMARK_WORDS (16 words)', 'WORDMARK_WORDS', wm_long)
case('WORDMARK_CAPTION (over the band)', 'WORDMARK_CAPTION', wm_caption)
case('TILT_LABEL (tilted pill)', 'TILT_LABEL', tilt_pill)
case('TILT_LABEL (2° = not tilted)', 'TILT_LABEL', tilt_flat)
case('TILT_LABEL (two at once)', 'TILT_LABEL', tilt_two)
case('ICON_BUBBLE (d 220)', 'ICON_BUBBLE', bubble_big)
case('ICON_BUBBLE (icon not in library)', 'ICON_BUBBLE', bubble_missing_icon)
case('ICON_BUBBLE (9 px bar)', 'ICON_BUBBLE', bubble_bar_stand)
case('FLAG_CARD (no fill)', 'FLAG_CARD', flag_no_fill)
case('FLAG_CARD (w 320)', 'FLAG_CARD', flag_huge)
case('BLOOM (strength 0)', 'BLOOM has no visible effect', bloom_noop)
case('BLOOM (global lift)', 'BLOOM covers', bloom_haze)
case('PLATE_STYLE (not a plate)', 'PLATE_STYLE', plate_unknown)
case('PLATE_STYLE (hd 1.2° WARN)', 'WARN PLATE_STYLE', plate_close_zoom)
case('ARCHIVE_CARD (no image)', 'ARCHIVE_CARD', archive_missing)
case('ARCHIVE_CARD (pops in)', 'slides only', archive_pop)
case('ARCHIVE_CARD (tilt 40°)', 'ARCHIVE_CARD', archive_tilt)
case('FONT_LICENSE (unregistered face)', 'FONT_LICENSE', font_unlicensed)


def main():
    rows, failures = [], []
    for name, expect, fn in CASES:
        try:
            findings = [str(f) for f in (fn() or [])]
        except Exception as exc:                                  # noqa: BLE001
            findings = [f'ERROR {type(exc).__name__}: {exc}']
        hit = [f for f in findings if expect in f]
        ok = bool(hit)
        rows.append(dict(case=name, expect=expect, fired=ok,
                         finding=(hit[0] if hit else (findings[0] if findings else ''))))
        if not ok:
            failures.append(name)
        print(('PASS ' if ok else 'FAIL ') + f'{name:38s} -> ' +
              (hit[0] if hit else '(no finding)')[:120])
    out = ROOT / 'QA' / 'hook_gates_proof.json'
    out.write_text(json.dumps({'cases': rows, 'failures': failures}, indent=1,
                              ensure_ascii=False) + '\n')
    print(f"\n{len(rows) - len(failures)}/{len(rows)} gates fired; wrote {out}")
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
