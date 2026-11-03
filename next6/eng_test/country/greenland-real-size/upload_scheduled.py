#!/usr/bin/env python3
"""upload_scheduled.py <meta.json> [--go]  — ALWAYS uploads PRIVATE (no publishAt). The intended publishAt / privacyStatus from meta.json
is registered in /home/box/routinizer/flipcut/publish_queue.json; flipcut_publish_gate.py applies it only after the custom thumbnail
(set in Studio) is confirmed live, else raises a thumb_needed alert. (English channel defaults). Dry-run unless --go.
Refuses while meta.doNotUpload is true. Never calls thumbnails.set (set the thumbnail in YouTube Studio by hand).
First comment is queued in /workspace/next6/pending_comments.json (posted after the video is public)."""
import json, sys
m = json.load(open(sys.argv[1]))
body = {"snippet": {"title": m["title"], "description": m["description"], "tags": m["tags"], "categoryId": m.get("categoryId", "27"),
                    "defaultLanguage": m.get("defaultLanguage", "en"), "defaultAudioLanguage": m.get("defaultAudioLanguage", "en")},
        "status": {"privacyStatus": m.get("privacyStatus", "private") if not m.get("publishAt") else "private", "selfDeclaredMadeForKids": False, "embeddable": True,
                   "publicStatsViewable": True, "license": "youtube", "containsSyntheticMedia": bool(m.get("containsSyntheticMedia", True))}}
if not m.get("publishAt"): assert m.get("privacyStatus") in ("public", "unlisted", "private"), "privacyStatus required when no publishAt"
sys.path.insert(0, "/home/box/routinizer/repos/flipcut-archive-routinizer/routinizer")
import fc_publish_queue as pq  # publish gate: private upload now, public/publishAt only after the thumbnail is confirmed
body["status"] = pq.private_status(body["status"])
assert "http" not in m["description"].lower(), "no URLs in description"
assert 4 <= m["description"].count("#") <= 5, "4-5 hashtags"
if "--go" not in sys.argv:
    print(json.dumps(body, ensure_ascii=False, indent=1)); print("DRY RUN (add --go to upload)"); sys.exit(0)
if m.get("doNotUpload"): sys.exit("REFUSED: doNotUpload set — " + m.get("doNotUploadReason", ""))
import urllib.request
sys.path.insert(0, "/workspace/next6")
from yt_common import AT
data = open(m["file"], "rb").read()
r = urllib.request.Request("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", data=json.dumps(body).encode(), method="POST",
                           headers={"Authorization": "Bearer " + AT, "Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(data))})
loc = urllib.request.urlopen(r).headers["Location"]
v = json.loads(urllib.request.urlopen(urllib.request.Request(loc, data=data, method="PUT", headers={"Content-Type": "video/mp4"})).read())
print("NEW", v["id"], v["status"])
pq.register_safe(v["id"], sys.argv[1], m, uploaded_status=v["status"].get("privacyStatus"))
print("registered in publish gate queue:", pq.QUEUE, "(intended:", m.get("publishAt") or m.get("privacyStatus"), ")")
pc = "/workspace/next6/pending_comments.json"; q = json.load(open(pc))
q.append({"videoId": v["id"], "title": m["title"], "status": v["status"]["privacyStatus"], "publishAt": m.get("publishAt"), "comment": m["firstComment"]})
json.dump(q, open(pc, "w"), ensure_ascii=False, indent=1)
json.dump({"id": v["id"], "file": m["file"], "publishAt": None, "privacyStatus": v["status"]["privacyStatus"], "title": m["title"],
           "intended_publishAt": m.get("publishAt"), "intended_privacy": m.get("privacyStatus"), "publish_gate": pq.QUEUE}, open(sys.argv[1].replace("meta.json", "upload.json"), "w"), indent=1)
print("queued first comment; now set the thumbnail by hand in Studio (video stays private until the gate confirms it):", m.get("thumbnail_file"))
