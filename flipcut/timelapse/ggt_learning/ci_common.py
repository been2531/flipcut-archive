"""Shared by the Actions workflow steps: one QC verdict per episode from the render's own sidecars."""
from __future__ import annotations

import json


def load(p):
    try:
        return json.load(open(p))
    except Exception:
        return None


def verdict(out: str, ep: str) -> dict:
    """status PASS | WARN | FAIL (FAIL when anything is missing or any gate fails), plus the failing metrics."""
    m, a = load(f"{out}/{ep}_qc_motion_strip.json"), load(f"{out}/{ep}_qc_audio_pace.json")
    b, l = load(f"{out}/{ep}.bot_qc.json"), load(f"{out}/{ep}.label_qc.json")
    if not (m and a and b and l):
        return {"status": "FAIL", "fails": ["render or QC did not finish"], "speech_s": None, "motion": None, "audio": None}
    fails = [f'{c["metric"]}={c["value"]}' for c in m["checks"] if c["status"] == "FAIL"]
    fails += [f'{c["metric"]}={c["value"]}' for c in a["checks"] if c["status"] == "FAIL"][:3]
    if b.get("fail"):
        fails.append("bot_qc " + "/".join(b["fail"][:3]))
    if l.get("pass") is False:
        fails.append("label_qc fail")
    st = "FAIL" if fails else ("WARN" if "WARN" in (m["status"], a["status"]) else "PASS")
    return {"status": st, "fails": fails, "speech_s": a["metrics"].get("speech_active_s"),
            "motion": m["status"], "audio": a["status"]}
