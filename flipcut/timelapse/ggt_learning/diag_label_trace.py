#!/usr/bin/env python3
"""Dump one label's placement trace and say what moved it (P0-C, diagnostic only).

An episode already writes ``<episode>.label_traces.json`` (one row per drawn label per
sampled frame: anchor, offset, chosen seat ``tx/ty``, preferred offset ``px/py``, band clamp,
overlap ``occ``, coastline cover ``edge``, ``why``). Reading that file by hand at 0.2 s
cadence is what the P0-C request asks for and what is hard to do: the interesting frame is
the one where ``tx/ty`` changes, and the reason lives two fields away.

This tool walks the trace and prints

  * every **re-seat** (the chosen seat changed) with the trigger word and the numbers that
    produced it, and
  * every **rest hop** (the drawn offset moved while the seat and the preferred offset stayed
    the same) — the condition ``G-LBL-REST`` measures — together with the gate's own
    violations when ``--qc`` is given.

It never renders and never changes a gate; it only reads records the renderer already wrote.
``why`` is present from the version that added it; on an older trace the trigger column falls
back to what can be seen (``cover`` / ``band`` / ``line`` / ``coast``) and says so.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

TRIGGERS = ("pin", "pref", "band", "cover", "line", "coast", "snap", "dodge",
            "hold", "fade", "hidden", "")


def load_traces(path: Path) -> list[dict]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = raw.get("traces") if isinstance(raw, dict) else raw
    rows = [r for r in (rows or []) if isinstance(r, dict) and "t" in r]
    # A `--dump` file merges chunked runs, so one (t, id) can appear twice; keep the first.
    seen: set[tuple] = set()
    out: list[dict] = []
    for r in rows:
        key = (round(float(r["t"]), 4), str(r.get("id")))
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return sorted(out, key=lambda r: (float(r["t"]), str(r.get("id"))))


def _f(v, default: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def infer_trigger(r: dict) -> str:
    """Trigger word for a row: the recorded ``why``, or what the row's numbers show."""
    why = str(r.get("why") or "")
    if why:
        return why
    d = r.get("why_detail") or {}
    if d.get("pin_fail"):
        return str(d["pin_fail"])
    occ = _f(r.get("occ"))
    if occ > 0.02:
        return "cover"
    clamp = (_f(r.get("cx")), _f(r.get("cy")))
    if max(abs(clamp[0]), abs(clamp[1])) > 0.5:
        return "band"
    if _f(r.get("edge")) > 1e-6:
        return "coast"
    if _f(r.get("lead")) > 0:
        return "dodge"
    return "n/a"


def detail_text(r: dict, why: str) -> str:
    d = r.get("why_detail") or {}
    bits = []
    if "pin_fail" in d:
        bits.append(f"hold lost: {d['pin_fail']}")
    need = d.get("pin_clamp_need")
    if need:
        budget = d.get("clamp_budget")
        bits.append(f"band needed ({_f(need[0]):+.0f},{_f(need[1]):+.0f})px"
                    + (f" > budget {_f(budget):.0f}px" if budget is not None else ""))
    if "pin_occ" in d:
        bits.append(f"held-seat occ {d['pin_occ']:.1%}")
    if "dodge" in d:
        bits.append(f"dodge {d['dodge']:.1f}px")
    hits = d.get("hits") or []
    if hits:
        bits.append("hit " + ", ".join(f"{h.get('kind')} {_f(h.get('frac')):.1%}" for h in hits))
    if "line" in d and _f(d.get("line")) > 1e-6:
        bits.append(f"line {_f(d.get('line')):.1%}")
    if "edge" in d and _f(d.get("edge")) > 1e-6:
        bits.append(f"coast {_f(d.get('edge')):.1%}")
    if not bits:
        if _f(r.get("occ")) > 0:
            bits.append(f"occ {_f(r.get('occ')):.1%}")
        clamp = (_f(r.get("cx")), _f(r.get("cy")))
        if max(abs(clamp[0]), abs(clamp[1])) > 0.5:
            bits.append(f"clamp ({clamp[0]:+.0f},{clamp[1]:+.0f})")
    return " · ".join(bits)


def analyse(rows: list[dict], step_px: float = 1.0) -> dict:
    """Re-seats, rest hops and coverage of the trace, per label."""
    by_label: dict[str, list[dict]] = {}
    for r in rows:
        by_label.setdefault(str(r.get("id")), []).append(r)

    reseats: list[dict] = []
    hops: list[dict] = []
    for rid, rs in by_label.items():
        prev = None
        for r in rs:
            if prev is not None and _f(r["t"]) - _f(prev["t"]) <= 1.0:
                seat = (_f(r.get("tx")), _f(r.get("ty")))
                pseat = (_f(prev.get("tx")), _f(prev.get("ty")))
                if math.hypot(seat[0] - pseat[0], seat[1] - pseat[1]) > 0.5:
                    reseats.append({
                        "id": rid, "t": round(_f(r["t"]), 2), "prev_t": round(_f(prev["t"]), 2),
                        "seat_prev": [round(v, 1) for v in pseat],
                        "seat_cur": [round(v, 1) for v in seat],
                        "pref": [_f(r.get("px")), _f(r.get("py"))],
                        "trigger": infer_trigger(r),
                        "detail": detail_text(r, infer_trigger(r)),
                        "clamp": [_f(r.get("cx")), _f(r.get("cy"))],
                        "occ": _f(r.get("occ")), "edge": _f(r.get("edge")),
                        "moved_px": round(math.hypot(seat[0] - pseat[0], seat[1] - pseat[1]), 2),
                    })
                # G-LBL-REST's own condition: same seat, same preferred offset, still moving.
                elif (abs(_f(r.get("px")) - _f(prev.get("px"))) <= 0.5
                        and abs(_f(r.get("py")) - _f(prev.get("py"))) <= 0.5
                        and not r.get("snap") and not prev.get("snap")):
                    a = (_f(prev.get("ox")) - _f(prev.get("px")), _f(prev.get("oy")) - _f(prev.get("py")))
                    b = (_f(r.get("ox")) - _f(r.get("px")), _f(r.get("oy")) - _f(r.get("py")))
                    moved = math.hypot(b[0] - a[0], b[1] - a[1])
                    if moved > step_px:
                        converging = (abs(_f(r.get("ox")) - seat[0]) > 1.0
                                      or abs(_f(r.get("oy")) - seat[1]) > 1.0)
                        hops.append({
                            "id": rid, "t": round(_f(r["t"]), 2), "prev_t": round(_f(prev["t"]), 2),
                            "moved_px": round(moved, 2),
                            "offset": [_f(r.get("ox")), _f(r.get("oy"))],
                            "seat": [round(v, 1) for v in seat],
                            "still_converging": bool(converging),
                            "trigger": infer_trigger(r),
                            "detail": detail_text(r, infer_trigger(r)),
                        })
            prev = r
    return {"labels": len(by_label),
            "reseats": reseats, "rest_hops": hops,
            "counts": {"reseats": len(reseats), "rest_hops": len(hops)}}


def render(rows: list[dict], label: str, t0: float, t1: float) -> str:
    lines = [f"{'t':>6}  {'why':<6} {'off':>16} {'seat':>14} {'pref':>10} {'clamp':>10} "
             f"{'occ':>6} {'edge':>6} {'a':>4}  detail"]
    for r in rows:
        if str(r.get("id")) != label:
            continue
        t = _f(r["t"])
        if not (t0 <= t <= t1):
            continue
        why = infer_trigger(r)
        off = f"({_f(r.get('ox')):+7.2f},{_f(r.get('oy')):+7.2f})"
        seat = f"({_f(r.get('tx')):+5.1f},{_f(r.get('ty')):+5.1f})"
        pref = f"({_f(r.get('px')):+3.0f},{_f(r.get('py')):+3.0f})"
        clamp = f"({_f(r.get('cx')):+4.0f},{_f(r.get('cy')):+4.0f})"
        flag = "H" if r.get("held") else ("S" if r.get("snap") else "")
        lines.append(f"{t:6.2f}  {why:<6} {off:>16} {seat:>14} {pref:>10} {clamp:>10} "
                     f"{_f(r.get('occ')):6.2f} {_f(r.get('edge')):6.2f} {_f(r.get('alpha')):4.1f}"
                     f"{flag:>1}  {detail_text(r, why)}")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Label placement trace dump (P0-C, read-only)")
    ap.add_argument("--traces", type=Path, required=True, help="<episode>.label_traces.json")
    ap.add_argument("--qc", type=Path, default=None, help="<episode>.label_qc.json (G-LBL-REST rows)")
    ap.add_argument("--label", default="", help="label id, e.g. geo:GATUN (default: summary only)")
    ap.add_argument("--from-s", type=float, default=0.0)
    ap.add_argument("--to-s", type=float, default=1e9)
    ap.add_argument("--step-px", type=float, default=1.0,
                    help="sample-to-sample movement counted as a rest hop (G-LBL-REST uses 1.0)")
    ap.add_argument("--json", type=Path, default=None, help="write the analysis as JSON")
    args = ap.parse_args(argv)

    rows = load_traces(args.traces)
    res = analyse(rows, step_px=args.step_px)
    gate_rows = []
    if args.qc and Path(args.qc).is_file():
        qc = json.loads(Path(args.qc).read_text(encoding="utf-8"))
        gate_rows = list(((qc.get("gates") or {}).get("G-LBL-REST") or {}).get("violations") or [])
    res["gate_G_LBL_REST"] = gate_rows

    print(f"# {Path(args.traces).name}: {len(rows)} rows, {res['labels']} labels, "
          f"{res['counts']['reseats']} re-seats, {res['counts']['rest_hops']} rest hops "
          f"(step>{args.step_px:g}px)")
    if args.label:
        print(f"\n## {args.label}")
        print(render(rows, args.label, args.from_s, args.to_s))
        rel = [s for s in res["reseats"] if s["id"] == args.label]
        hop = [h for h in res["rest_hops"] if h["id"] == args.label]
        if rel:
            print("\n## re-seats")
            for s in rel:
                print(f"  t={s['t']:.2f}s  seat {s['seat_prev']} -> {s['seat_cur']} "
                      f"({s['moved_px']:.1f}px)  trigger={s['trigger']}  {s['detail']}")
        if hop:
            print("\n## rest hops")
            for h in hop:
                print(f"  t={h['t']:.2f}s  moved {h['moved_px']:.2f}px  offset={h['offset']} "
                      f"seat={h['seat']}  converging={h['still_converging']}  {h['detail']}")
    if gate_rows:
        print("\n## G-LBL-REST (gate)")
        for v in gate_rows:
            print(f"  {v.get('id')}  t={v.get('t')}  moved_px={v.get('moved_px')}")

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\njson: {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
