#!/usr/bin/env python3
"""upload_scheduled.py <meta.json> [--go]  — private upload with publishAt (or immediate public/unlisted when meta has no publishAt) (English channel defaults). Dry-run unless --go.
Refuses while meta.doNotUpload is true. Never calls thumbnails.set (set the thumbnail in YouTube Studio by hand).
First comment is queued in /workspace/next6/pending_comments.json (posted after the video is public)."""
import json, sys
m = json.load(open(sys.argv[1]))
body = {"snippet": {"title": m["title"], "description": m["description"], "tags": m["tags"], "categoryId": m.get("categoryId", "27"),
                    "defaultLanguage": m.get("defaultLanguage", "en"), "defaultAudioLanguage": m.get("defaultAudioLanguage", "en")},
        "status": {"privacyStatus": m.get("privacyStatus", "private") if not m.get("publishAt") else "private", "selfDeclaredMadeForKids": False, "embeddable": True,
                   "publicStatsViewable": True, "license": "youtube", "containsSyntheticMedia": bool(m.get("containsSyntheticMedia", True))}}
if m.get("publishAt"): body["status"]["publishAt"] = m["publishAt"]
else: assert m.get("privacyStatus") in ("public", "unlisted", "private"), "privacyStatus required when no publishAt"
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
pc = "/workspace/next6/pending_comments.json"; q = json.load(open(pc))
q.append({"videoId": v["id"], "title": m["title"], "status": v["status"]["privacyStatus"], "publishAt": m.get("publishAt"), "comment": m["firstComment"]})
json.dump(q, open(pc, "w"), ensure_ascii=False, indent=1)
json.dump({"id": v["id"], "file": m["file"], "publishAt": m.get("publishAt"), "privacyStatus": v["status"]["privacyStatus"], "title": m["title"]}, open(sys.argv[1].replace("meta.json", "upload.json"), "w"), indent=1)
print("queued first comment; now set the thumbnail by hand in Studio:", m.get("thumbnail_file"))
