#!/usr/bin/env python3
"""Telegram summary for the Actions render workflow (reads QC sidecars + upload results, never prints secrets).

env: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, RUN_URL, OUT_DIR, EPISODES (space separated),
     JOB_STATUS (success|failure|cancelled|skipped), RUN_EVENT, UPLOAD_ENABLED (true|false)
Sends ONE message per run: the result text as the caption of the comparison sheet photo (OUT_DIR/ci_sheet.jpg)
when it fits Telegram's 1024-char caption limit, otherwise the full text followed by the photo.
"""
from __future__ import annotations

import datetime
import json
import os
import urllib.parse
import urllib.request
import uuid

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
    elif os.environ.get("UPLOAD_ENABLED") != "true":
        row += "\n  not uploaded (" + ("pull_request run" if os.environ.get("RUN_EVENT") == "pull_request" else "upload off") + ")"
    lines.append(row)
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M KST")
head = "✅ FlipCut PR25 re-render done" if ok else "❌ FlipCut PR25 re-render failed"
pub = (up.get("publish_at") or {}).get("kst")
nxt = (f"next: it publishes itself at {pub}" if ok and pub
       else "next: check the private videos in Studio and make them public yourself" if ok and up.get("videos")
       else "next: review the mp4s from the run artifacts" if ok else "next: check the failing items in the run and fix them")
extra = []
if up.get("playlist"):
    extra.append(f"playlist (private): {up['playlist']}")
if up.get("error"):
    extra.append(f"upload problem: {up['error']}")
text = "\n".join([head, "bot: Chief of Staff", "task: FlipCut PR25 re-render", f"time: {now}", *lines, *extra, nxt,
                  "mp4s: downloadable from the run page", os.environ["RUN_URL"]])
api = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}"
chat = os.environ["TELEGRAM_CHAT_ID"]
sheet = f"{out}/ci_sheet.jpg"


def post(method, fields, files=None):
    if files:
        b = "----flipcut" + uuid.uuid4().hex
        body = b""
        for k, v in fields.items():
            body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        for k, (name, blob) in files.items():
            body += (f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{name}"\r\n'
                     f'Content-Type: image/jpeg\r\n\r\n').encode() + blob + b"\r\n"
        body += f"--{b}--\r\n".encode()
        req = urllib.request.Request(f"{api}/{method}", body, {"Content-Type": f"multipart/form-data; boundary={b}"})
    else:
        req = urllib.request.Request(f"{api}/{method}", urllib.parse.urlencode(fields).encode())
    return urllib.request.urlopen(req, timeout=60).status


if os.path.isfile(sheet):
    blob = open(sheet, "rb").read()
    if len(text) <= 1024:
        print("telegram sendPhoto", post("sendPhoto", {"chat_id": chat, "caption": text}, {"photo": ("sheet.jpg", blob)}))
    else:
        print("telegram sendMessage", post("sendMessage", {"chat_id": chat, "text": text, "disable_web_page_preview": "true"}))
        print("telegram sendPhoto", post("sendPhoto", {"chat_id": chat}, {"photo": ("sheet.jpg", blob)}))
else:
    print("telegram sendMessage", post("sendMessage", {"chat_id": chat, "text": text, "disable_web_page_preview": "true"}))
