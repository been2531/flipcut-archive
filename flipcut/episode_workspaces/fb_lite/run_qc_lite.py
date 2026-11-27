#!/usr/bin/env python3
"""Run qc_v2 gates incrementally, saving each result (a 64 s episode's full
gate list does not fit one shell call). Re-running resumes where it stopped.

    GGT_EPISODE=france_brazil_border_lite python3 run_qc_lite.py all
    python3 run_qc_lite.py CUTOUT_BOARD CUTOUT_LABEL CAPTION_LOCK
"""
import json
import os
import sys
import time
import traceback
from pathlib import Path

GGT = Path("/workspace/flipcut-archive/ggt_template")
sys.path.insert(0, str(GGT / "v2core"))
sys.path.insert(0, str(GGT))
os.environ.setdefault("GGT_EPISODE", "france_brazil_border_lite")

import episode          # noqa: E402
import gv2              # noqa: E402
import qc_v2            # noqa: E402
import render_v2        # noqa: E402

OUT = episode.out_dir()
RES = OUT / "qc_lite.json"


def gate_list(story, tl, cam):
    import premium_props
    gates = [
        ("WPM_BAND", lambda: qc_v2.gate_wpm(tl, story)),
        ("CLAUSE_PACE", lambda: qc_v2.gate_clause(tl)),
        ("EVENT_GAP", lambda: qc_v2.gate_event_gap(story, tl)),
        ("LAYERS", lambda: qc_v2.gate_layers(OUT / "layer_counts_15s.json", story=story, tl=tl,
                                            cam_obj=cam)),
        ("HOLD", lambda: qc_v2.gate_hold(cam, tl)),
        ("CAM_BURST", lambda: qc_v2.gate_cam_burst(cam, tl, story)),
        ("CAM_FLOW", lambda: qc_v2.gate_cam_flow(cam, tl)),
        ("ZOOM", lambda: qc_v2.gate_zoom(cam, tl)),
        ("CAPTION", lambda: qc_v2.gate_caption(tl)),
        ("SILENCE", lambda: qc_v2.gate_silence(tl)),
        ("PAUSE", lambda: qc_v2.gate_pause(tl)),
        ("PLATE", lambda: qc_v2.gate_plate(story, tl)),
        ("FILL_CONTEXT", lambda: qc_v2.gate_fill_context(story, tl)),
        ("PLATE_PAD", lambda: qc_v2.gate_plate_pad(story, tl, cam)),
        ("SAFE_MARGIN", lambda: qc_v2.gate_safe_margin(story, tl, cam)),
        ("CAPTION_LOCK", lambda: qc_v2.gate_caption_lock(story, tl, cam)),
        ("CAPTION_HOLD", lambda: qc_v2.gate_caption_hold(story, tl, cam)),
        ("LABEL_TYPE", lambda: qc_v2.gate_label_type(story, tl, cam)),
        ("MEASURE_BASIS", lambda: qc_v2.gate_measure_basis(story)),
        ("FILL_EASE", lambda: qc_v2.gate_fill_ease(story)),
        ("FIRST_FRAME", lambda: qc_v2.gate_first_frame(story, tl, cam)),
        ("CUTOUT_BOARD", lambda: qc_v2.gate_cutout_board(story, tl, cam)),
        ("CUTOUT_LABEL", lambda: qc_v2.gate_cutout_label(story, tl, cam, step=0.5)),
        ("MIX", lambda: qc_v2.gate_mix(OUT / "mix_report.json")),
        ("SFX", lambda: qc_v2.gate_sfx(OUT / "mix_report.json")),
        ("TEXT_LOCK", lambda: qc_v2.gate_text_lock(story, tl, cam)),
        ("LABEL_COLLIDE", lambda: qc_v2.gate_label_collide(story, tl, cam)),
        ("TEXT_ON_LAND", lambda: qc_v2.gate_text_on_land(story, tl, cam)),
        ("DUPLICATE_LABEL", lambda: qc_v2.gate_duplicate_label(story, tl, cam)),
        ("EARLY_OVERLAY", lambda: qc_v2.gate_early_overlay(story, tl, cam)),
        ("SUBJECT_IN_FRAME", lambda: qc_v2.gate_subject_in_frame(story, tl, cam)),
        ("FILL_FLICKER", lambda: qc_v2.gate_fill_flicker(story, tl, cam)),
        ("CHIP_STACK", lambda: qc_v2.gate_chip_stack(story, tl, cam)),
        ("MEASURE_STROKE", lambda: qc_v2.gate_measure_stroke(story, tl, cam)),
        ("MEASURE_EDGE", lambda: qc_v2.gate_measure_edge(story, tl, cam)),
        ("PLATE_RES", lambda: qc_v2.gate_plate_res(story, tl, cam)),
        ("SEA_CLEAR", lambda: qc_v2.gate_sea_clear(story, tl)),
        ("FRAMING", lambda: qc_v2.gate_framing(story, tl, cam)),
        ("PROP_DENSITY", lambda: premium_props.gate_prop_density(story, tl, cam)),
    ]
    return gates


def main():
    want = sys.argv[1:] or ["all"]
    story, tl = episode.load()
    cam = gv2.build_camera(story, tl)
    gates = gate_list(story, tl, cam)
    done = json.loads(RES.read_text()) if RES.is_file() else {}
    todo = [(n, f) for n, f in gates
            if ("all" in want or n in want) and n not in done]
    print("todo", len(todo), "of", len(gates))
    for name, fn in todo:
        t0 = time.time()
        try:
            r = fn()
        except Exception as e:                                   # noqa: BLE001
            r = {"gate": name, "ok": False, "error": str(e)[:300],
                 "tb": traceback.format_exc().splitlines()[-3:]}
        r["seconds"] = round(time.time() - t0, 1)
        done[name] = r
        RES.write_text(json.dumps(done, indent=1, ensure_ascii=False))
        print(("PASS " if r.get("ok") else "FAIL ") + name, r["seconds"], "s",
              {k: v for k, v in r.items() if k not in ("gate", "ok", "seconds")}, flush=True)
    ok = sum(1 for r in done.values() if r.get("ok"))
    print(f"\n{ok}/{len(done)} stored gates pass")


if __name__ == "__main__":
    main()
