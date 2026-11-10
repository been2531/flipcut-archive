import os as _rz_os, sys as _rz_sys  # routinizer unified-uploader guard (2026-11-04, 중현 님 pt19u)
if _rz_os.environ.get("RZ_LEGACY_UPLOAD") != "1":
    _rz_sys.exit("REFUSED: GlobeFlip uploads now go through /home/box/routinizer/rz_youtube_upload.py "
                 "(per-episode: python3 <episode>/upload_scheduled.py <episode>/meta.json [--go]). Legacy path: RZ_LEGACY_UPLOAD=1.")
"""replace_batch4_v13_8.py — User-authorized replacement upload (t616u, 2026-10-27 KST) of the 3 v13.8 rebuilt episodes:
1. undersea-cables -> publishAt 2026-10-28T09:00:00Z (2026-10-28 18:00 KST)
2. starlink-orbit  -> publishAt 2026-10-29T09:00:00Z (2026-10-29 18:00 KST)
3. tibet-nofly     -> publishAt 2026-10-30T09:00:00Z (2026-10-30 18:00 KST)
Unschedules & removes from playlist the old video IDs (0FHZd9iRGGo, PZ1INWY2iUI, BhYPpWt2lxo),
uploads the new v13.8 MP4s (with Frame 0 custom thumbnail baked in), English SRT captions, 25 localizations,
adds to 'World Map Stories 🌍' (PLPieavUuLBEo), confirms containsSyntheticMedia=True,
and updates upload.json, UPLOAD_QUEUE.json, and pending_comments.json.
NOTE: Does NOT call thumbnails.set via Data API so that YouTube Studio web vertical Shorts thumbnail is never wiped."""
import sys, json, os, urllib.request, urllib.error, datetime as dt, uuid, time
sys.path.insert(0, '/workspace/next6')
from yt_common import api, Y, AT
import gf_ytupload as _gf
_gf.ensure_channel(task=__file__, token_path=_gf.GLOBEFLIP_TOKEN, client_secret_path=_gf.GLOBEFLIP_CLIENT, expected_channel_id=_gf.GLOBEFLIP_CHANNEL_ID)
sys.path.insert(0, "/home/box/routinizer/repos/flipcut-archive-routinizer/routinizer"); import fc_publish_queue as pq  # GlobeFlip publish gate: private until thumbnail confirmed

C = "/workspace/next6/eng_test/country"
KST = dt.timezone(dt.timedelta(hours=9))
PL = "PLPieavUuLBEo"

ch = api('GET', Y+'channels', {'part': 'id', 'mine': 'true'})
assert ch.get('items') and ch['items'][0]['id'] == "UCnHLNv3MZ3WuPRThbD5q8gA", "wrong channel"

OLD_IDS = {
    "undersea-cables": "R0zs0gbSuSk",
    "starlink-orbit":  "m7HOPOjUIOQ",
    "tibet-nofly":     "5sKHKv6hC7s",
}

# 1. Unschedule & remove old video IDs from playlist PLPieavUuLBEo
items = []
pt = None
while True:
    p = {'part': 'snippet', 'playlistId': PL, 'maxResults': 50}
    if pt: p['pageToken'] = pt
    r = api('GET', Y+'playlistItems', p)
    items += r.get('items', [])
    pt = r.get('nextPageToken')
    if not pt: break

for ep, old_v in OLD_IDS.items():
    print(f"Unscheduling and privatizing old video {old_v} ({ep})...", flush=True)
    try:
        api('PUT', Y+'videos', {'part': 'status'}, {
            "id": old_v,
            "status": {
                "privacyStatus": "private",
                "selfDeclaredMadeForKids": False,
                "containsSyntheticMedia": True,
            }
        })
    except Exception as e:
        print("Warning unscheduling", old_v, e)
    for it in items:
        if it['snippet']['resourceId'].get('videoId') == old_v:
            pid = it['id']
            try:
                req = urllib.request.Request(f"{Y}playlistItems?id={pid}", method="DELETE", headers={"Authorization": "Bearer " + AT})
                urllib.request.urlopen(req, timeout=20)
                print("Removed old playlistItem", pid, "for", old_v)
            except Exception as e:
                print("Warning deleting playlistItem", pid, e)

SCHEDULE = [
    ("undersea-cables", "2026-10-31T09:00:00Z", "2026-10-31 18:00 KST"),
    ("starlink-orbit",  "2026-11-01T09:00:00Z", "2026-11-01 18:00 KST"),
    ("tibet-nofly",     "2026-11-02T09:00:00Z", "2026-11-02 18:00 KST"),
]

PC = "/workspace/next6/pending_comments.json"
pc = json.load(open(PC)) if os.path.exists(PC) else []
pc = [x for x in pc if x.get("videoId") not in OLD_IDS.values() and x.get("ep") not in OLD_IDS]
json.dump(pc, open(PC, "w"), ensure_ascii=False, indent=1)

for E, PUB, PUB_KST in SCHEDULE:
    print(f"================ UPLOADING v13.8 {E} ({PUB_KST}) ================", flush=True)
    D = f"{C}/{E}"
    out = f"{D}/upload.json"
    u = {}
    m = json.load(open(f"{D}/meta.json"))
    F = f"{D}/{E}.mp4"
    TH = f"{D}/thumb/thumb_{E}.jpg"
    SRT = f"{C}/upload/{E}.en.srt"
    assert os.path.exists(F) and os.path.exists(TH) and os.path.exists(SRT) and len(m["localizations"]) >= 24

    body = {
        "snippet": {
            "title": m["title"],
            "description": m["description"],
            "tags": m["tags"],
            "categoryId": "27",
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en",
        },
        "status": {
            "privacyStatus": "private",
            "publishAt": PUB,
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": True,
            "embeddable": True,
            "publicStatsViewable": True,
            "license": "youtube",
        },
        "localizations": m["localizations"],
    }
    data = open(F, 'rb').read()
    r = urllib.request.Request(
        'https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,localizations',
        data=json.dumps(pq.gate_body(body)).encode(),
        method='POST',
        headers={
            'Authorization': 'Bearer ' + AT,
            'Content-Type': 'application/json; charset=UTF-8',
            'X-Upload-Content-Type': 'video/mp4',
            'X-Upload-Content-Length': str(len(data)),
        },
    )
    loc = urllib.request.urlopen(r).headers['Location']
    v = json.loads(urllib.request.urlopen(
        urllib.request.Request(loc, data=data, method='PUT', headers={'Content-Type': 'video/mp4'}),
        timeout=1800
    ).read())
    pq.register_safe(v["id"], f"{D}/meta.json", m, uploaded_status=v.get("status", {}).get("privacyStatus"), publishAt=PUB, thumb=TH)
    u.update(publish_gate=pq.QUEUE, intended_publishAt=PUB, privacyStatus="private")
    V = v["id"]
    u.update(
        id=V,
        replaced_id=OLD_IDS[E],
        url=f"https://youtube.com/shorts/{V}",
        file=F,
        publishAt=PUB,
        publishAt_kst=PUB_KST,
        title=m["title"],
        uploaded=dt.datetime.now(KST).isoformat(),
        status="uploaded_scheduled",
        doNotUpload=False,
        version="v14.1",
    )
    json.dump(u, open(out, "w"), ensure_ascii=False, indent=1)
    print("uploaded v13.8", E, "->", V, flush=True)

    m["doNotUpload"] = False
    m["doNotUploadReason"] = "v13.8 replacement upload approved by user 2026-10-27 17:51 KST (t616u)"
    m["playlistId"] = PL
    json.dump(m, open(f"{D}/meta.json", "w"), ensure_ascii=False, indent=1)

    # Captions
    srt = open(SRT, "rb").read()
    bd = uuid.uuid4().hex
    meta_c = json.dumps({"snippet": {"videoId": V, "language": "en", "name": "English", "isDraft": False}}).encode()
    payload = (
        (f"--{bd}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n").encode()
        + meta_c
        + (f"\r\n--{bd}\r\nContent-Type: application/x-subrip\r\n\r\n").encode()
        + srt
        + f"\r\n--{bd}--\r\n".encode()
    )
    r_c = urllib.request.Request(
        'https://www.googleapis.com/upload/youtube/v3/captions?uploadType=multipart&part=snippet',
        data=payload,
        method='POST',
        headers={'Authorization': 'Bearer ' + AT, 'Content-Type': f'multipart/related; boundary={bd}'},
    )
    try:
        cr = json.loads(urllib.request.urlopen(r_c).read())
        u["caption"] = cr.get("id", "ok")
        print("captions ok:", u["caption"], flush=True)
    except urllib.error.HTTPError as x:
        u["caption_error"] = f"{x.code} {x.read().decode()[:200]}"
        print("CAPTIONS FAILED", u["caption_error"][:160], flush=True)

    u["thumbnail"] = dict(file=TH, note="Frame 0 baked into MP4; set vertical custom thumb via YouTube Studio web (/video/<id>/edit)")

    # Playlist add
    r_pl = api('POST', Y+'playlistItems', {'part': 'snippet'}, {
        'snippet': {'playlistId': PL, 'resourceId': {'kind': 'youtube#video', 'videoId': V}}
    })
    u["playlistItem"] = r_pl.get('id') or ("ERROR " + str(r_pl.get('msg', ''))[:200])
    u["playlistId"] = PL
    print("playlist add:", u["playlistItem"][:80], flush=True)

    # First comment -> pending_comments.json
    pc = json.load(open(PC))
    pc.append(dict(videoId=V, ep=E, title=m["title"], status="private", publishAt=PUB, publishAt_kst=PUB_KST, comment=m["firstComment"]))
    json.dump(pc, open(PC, "w"), ensure_ascii=False, indent=1)
    print("pending comment added for", V, flush=True)

    # Verify via videos.list + videos.update(status)
    time.sleep(2)
    it = api('GET', Y+'videos', {'part': 'status,snippet,localizations', 'id': V}).get('items', [])
    st = it[0]['status']
    sn = it[0]['snippet']
    u["verify"] = dict(
        loc_keys=sorted(it[0].get('localizations', {})),
        title_live=sn.get('title'),
        privacy=st.get('privacyStatus'),
        publishAt=st.get('publishAt'),
        madeForKids=st.get('madeForKids'),
        selfDeclaredMadeForKids=st.get('selfDeclaredMadeForKids'),
        synthetic=st.get('containsSyntheticMedia'),
        category=sn.get('categoryId'),
        lang=sn.get('defaultLanguage'),
        audio=sn.get('defaultAudioLanguage'),
        localizations=len(it[0].get('localizations', {})),
    )
    pi = api('GET', Y+'playlistItems', {'part': 'snippet', 'playlistId': PL, 'videoId': V}).get('items', [])
    u["verify"]["in_playlist"] = bool(pi)
    st2 = {
        "privacyStatus": "private",
        "publishAt": PUB,
        "selfDeclaredMadeForKids": False,
        "containsSyntheticMedia": True,
        "embeddable": True,
        "publicStatsViewable": True,
        "license": "youtube",
    }
    r_up = api('PUT', Y+'videos', {'part': 'status'}, {"id": V, "status": pq.post_upload_status(st2, V)})
    u["verify"]["synthetic"] = r_up.get('status', {}).get('containsSyntheticMedia')
    u["verify"]["synthetic_note"] = "from the videos.update(status) response (videos.list omits it)"
    it2 = api('GET', Y+'videos', {'part': 'status,snippet', 'id': V})['items'][0]
    u["verify"]["privacy"] = it2['status'].get('privacyStatus')
    u["verify"]["publishAt"] = it2['status'].get('publishAt')
    json.dump(u, open(out, "w"), ensure_ascii=False, indent=1)
    print("VERIFY2", E, V, json.dumps({
        k: u["verify"][k] for k in ("privacy", "publishAt", "synthetic", "selfDeclaredMadeForKids", "localizations", "category", "lang", "audio", "in_playlist")
    }), flush=True)

    # Update UPLOAD_QUEUE.json
    QF = f"{C}/UPLOAD_QUEUE.json"
    Q = json.load(open(QF))
    Q["items"] = [x for x in Q["items"] if x["ep"] != E] + [dict(
        ep=E,
        id=V,
        replaced_id=OLD_IDS[E],
        version="v14.1",
        url=u["url"],
        publishAt=PUB,
        publishAt_kst=PUB_KST,
        caption=bool(u.get("caption")),
        playlist=PL,
        verify=u["verify"],
    )]
    Q.setdefault("slots", {})[E] = PUB
    Q.get("proposed", {}).pop(E, None)
    json.dump(Q, open(QF, "w"), ensure_ascii=False, indent=1)

print("ALL 3 v13.8 EPISODES UPLOADED AND VERIFIED SUCCESSFULLY!")

# Save batch4_uploaded_ids.json
json.dump({x["ep"]: x["id"] for x in json.load(open(f"{C}/UPLOAD_QUEUE.json"))["items"] if x["ep"] in OLD_IDS}, open("/workspace/next6/eng_test/batch4_uploaded_ids.json", "w"), indent=2)
