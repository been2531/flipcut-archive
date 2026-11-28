#!/usr/bin/env python3
"""Telegram summary for the Actions render workflow (reads QC sidecars + upload results, never prints secrets).

env: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, RUN_URL, OUT_DIR, EPISODES (space separated),
     JOB_STATUS (success|failure|cancelled)
"""
from __future__ import annotations

import datetime
import json
import os
import urllib.parse
import urllib.request

import ci_common as C

if not (os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID")):
    print("::warning::Telegram secrets are not set on this repo; no message sent")
    raise SystemExit(0)

out, eps = os.environ["OUT_DIR"], os.environ["EPISODES"].split()
up = C.load(f"{out}/upload_results.json") or {}
lines, ok = [], os.environ.get("JOB_STATUS", "failure") == "success"
for e in eps:
    v = C.verdict(out, e)
    ok = ok and v["status"] != "FAIL"
    dur = (C.load(f"{out}/{e}.narration_meta.json") or {}).get("total_dur_s")
    row = f"{e}: {v['status']} ({dur and round(dur)}s, motion {v['motion']}, audio {v['audio']})"
    if v["fails"]:
        row += " - " + ", ".join(v["fails"])
    u = (up.get("videos") or {}).get(e)
    if u:
        row += f"\n  {u['state']}" + (f": {u['studio']}" if u.get("studio") else "")
    elif v["status"] == "FAIL":
        row += "\n  upload skipped (QC fail)"
    lines.append(row)
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M KST")
head = "✅ FlipCut PR25 re-render done" if ok else "❌ FlipCut PR25 re-render failed"
nxt = ("next: check the private videos in Studio and make them public yourself" if ok and up.get("videos")
       else "next: review the mp4s from the run artifacts" if ok else "next: check the failing items in the run and fix them")
extra = []
if up.get("playlist"):
    extra.append(f"playlist (private): {up['playlist']}")
if up.get("error"):
    extra.append(f"upload problem: {up['error']}")
text = "\n".join([head, "bot: Chief of Staff", "task: FlipCut PR25 re-render", f"time: {now}", *lines, *extra, nxt,
                  "mp4s: downloadable from the run page", os.environ["RUN_URL"]])
data = urllib.parse.urlencode({"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": text,
                               "disable_web_page_preview": "true"}).encode()
r = urllib.request.urlopen(f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendMessage", data, timeout=30)
print("telegram status", r.status)
