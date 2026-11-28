#!/usr/bin/env python3
"""Telegram summary for the PR25 re-render workflow (reads QC sidecars, never prints secrets).

env: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, RUN_URL, OUT_DIR, EPISODES (space separated),
     JOB_STATUS (success|failure|cancelled)
"""
from __future__ import annotations

import datetime
import json
import os
import urllib.parse
import urllib.request

if not (os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID")):
    print("::warning::Telegram secrets are not set on this repo; no message sent")
    raise SystemExit(0)

out, eps = os.environ["OUT_DIR"], os.environ["EPISODES"].split()
job_ok = os.environ.get("JOB_STATUS", "failure") == "success"


def load(p):
    try:
        return json.load(open(p))
    except Exception:
        return None


lines, ok = [], job_ok
for e in eps:
    m, a = load(f"{out}/{e}_qc_motion_strip.json"), load(f"{out}/{e}_qc_audio_pace.json")
    b, l = load(f"{out}/{e}.bot_qc.json"), load(f"{out}/{e}.label_qc.json")
    if not (m and a and b and l):
        lines.append(f"{e}: FAIL (render or QC did not finish)")
        ok = False
        continue
    fails = [f'{c["metric"]}={c["value"]}' for c in m["checks"] if c["status"] == "FAIL"]
    fails += [f'{c["metric"]}={c["value"]}' for c in a["checks"] if c["status"] == "FAIL"][:3]
    if b.get("fail"):
        fails.append("bot_qc fail")
    if l.get("pass") is False:
        fails.append("label_qc fail")
    st = "FAIL" if fails else ("WARN" if "WARN" in (m["status"], a["status"]) else "PASS")
    ok = ok and st != "FAIL"
    sp = a["metrics"].get("speech_active_s")
    lines.append(f"{e}: {st} (motion {m['status']}, audio {a['status']}, speech {sp}s)"
                 + (f" - {', '.join(fails)}" if fails else ""))
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M KST")
head = "✅ FlipCut PR25 re-render done" if ok else "❌ FlipCut PR25 re-render failed"
nxt = "next: review both videos in the run artifacts, then decide on upload" if ok else "next: check the failing items in the run and fix them"
text = "\n".join([head, "bot: Chief of Staff", "task: FlipCut PR25 re-render", f"time: {now}", *lines, nxt,
                 os.environ["RUN_URL"]])
data = urllib.parse.urlencode({"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": text,
                               "disable_web_page_preview": "true"}).encode()
r = urllib.request.urlopen(f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendMessage", data, timeout=30)
print("telegram status", r.status)
