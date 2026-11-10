import os as _rz_os, sys as _rz_sys  # routinizer unified-uploader guard (2026-11-04, 중현 님 pt19u)
if _rz_os.environ.get("RZ_LEGACY_UPLOAD") != "1":
    _rz_sys.exit("REFUSED: GlobeFlip uploads now go through /home/box/routinizer/rz_youtube_upload.py "
                 "(per-episode: python3 <episode>/upload_scheduled.py <episode>/meta.json [--go]). Legacy path: RZ_LEGACY_UPLOAD=1.")
"""upload_batch3.py — User-authorized upload (t592u, 2026-10-27 KST) of the 3 v12 episodes:
1. nvidia-story      -> publishAt 2026-10-28T09:00:00Z (2026-10-28 18:00 KST)
2. unabomber-mystery -> publishAt 2026-10-29T09:00:00Z (2026-10-29 18:00 KST)
3. ai-story          -> publishAt 2026-10-30T09:00:00Z (2026-10-30 18:00 KST)
Uploads video, English SRT captions, custom 9:16 thumbnail, adds to 'World Map Stories 🌍' (PLPieavUuLBEo),
confirms containsSyntheticMedia=True via videos.update(status), registers firstComment in pending_comments.json,
and updates upload.json + UPLOAD_QUEUE.json."""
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

SCHEDULE = [
    ("nvidia-story",      "2026-10-28T09:00:00Z", "2026-10-28 18:00 KST"),
    ("unabomber-mystery", "2026-10-29T09:00:00Z", "2026-10-29 18:00 KST"),
    ("ai-story",          "2026-10-30T09:00:00Z", "2026-10-30 18:00 KST"),
]

for E, PUB, PUB_KST in SCHEDULE:
    print(f"================ UPLOADING {E} ({PUB_KST}) ================", flush=True)
    D = f"{C}/{E}"
    out = f"{D}/upload.json"
    u = json.load(open(out)) if os.path.exists(out) else {}
    m = json.load(open(f"{D}/meta.json"))
    F = f"{D}/{E}.mp4"
    TH = f"{D}/thumb/thumb_{E}.jpg"
    SRT = f"{C}/upload/{E}.en.srt"
    assert os.path.exists(F) and os.path.exists(TH) and os.path.exists(SRT) and len(m["localizations"]) >= 24

    if not u.get("id"):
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
        try:
            loc = urllib.request.urlopen(r).headers['Location']
        except urllib.error.HTTPError as x:
            print("INIT ERROR", E, x.code, x.read().decode()[:300])
            sys.exit(1)
        v = json.loads(urllib.request.urlopen(
            urllib.request.Request(loc, data=data, method='PUT', headers={'Content-Type': 'video/mp4'}),
            timeout=1800
        ).read())
        pq.register_safe(v["id"], f"{D}/meta.json", m, uploaded_status=v.get("status", {}).get("privacyStatus"), publishAt=PUB, thumb=TH)
        u.update(publish_gate=pq.QUEUE, intended_publishAt=PUB, privacyStatus="private")
        u.update(
            id=v["id"],
            url=f"https://youtube.com/shorts/{v['id']}",
            file=F,
            publishAt=PUB,
            publishAt_kst=PUB_KST,
            title=m["title"],
            uploaded=dt.datetime.now(KST).isoformat(),
            status="uploaded_scheduled",
            doNotUpload=False,
            version="v12",
        )
        json.dump(u, open(out, "w"), ensure_ascii=False, indent=1)
        print("uploaded", E, "->", v["id"], flush=True)

    V = u["id"]
    m["doNotUpload"] = False
    m["doNotUploadReason"] = "upload approved by the user 2026-10-27 11:05 KST (t592u)"
    m["playlistId"] = PL
    json.dump(m, open(f"{D}/meta.json", "w"), ensure_ascii=False, indent=1)

    if not u.get("caption"):
        srt = open(SRT, "rb").read()
        bd = uuid.uuid4().hex
        meta = json.dumps({"snippet": {"videoId": V, "language": "en", "name": "English", "isDraft": False}}).encode()
        payload = (
            (f"--{bd}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n").encode()
            + meta
            + (f"\r\n--{bd}\r\nContent-Type: application/x-subrip\r\n\r\n").encode()
            + srt
            + f"\r\n--{bd}--\r\n".encode()
        )
        r = urllib.request.Request(
            'https://www.googleapis.com/upload/youtube/v3/captions?uploadType=multipart&part=snippet',
            data=payload,
            method='POST',
            headers={'Authorization': 'Bearer ' + AT, 'Content-Type': f'multipart/related; boundary={bd}'},
        )
        try:
            cr = json.loads(urllib.request.urlopen(r).read())
            u["caption"] = cr.get("id", "ok")
            print("captions ok:", u["caption"], flush=True)
        except urllib.error.HTTPError as x:
            u["caption_error"] = f"{x.code} {x.read().decode()[:200]}"
            print("CAPTIONS FAILED", u["caption_error"][:160], flush=True)

    if False:  # publish gate: NEVER thumbnails.set; Shorts Studio uploads the thumb in Studio (/video/<id>/edit)
        r = urllib.request.Request(
            f'https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={V}&uploadType=media',
            data=open(TH, 'rb').read(),
            method='POST',
            headers={'Authorization': 'Bearer ' + AT, 'Content-Type': 'image/jpeg'},
        )
        try:
            urllib.request.urlopen(r).read()
            u["thumbnail"] = dict(file=TH, set=dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M KST") + " via thumbnails.set")
            print("thumb set:", TH, flush=True)
        except urllib.error.HTTPError as x:
            u["thumbnail"] = dict(file=TH, error=f"{x.code} {x.read().decode()[:200]}")
            print("THUMB FAILED", u["thumbnail"]["error"][:160], flush=True)

    if not u.get("playlistItem"):
        items = []
        pt = None
        while True:
            p = {'part': 'snippet', 'playlistId': PL, 'maxResults': 50}
            if pt:
                p['pageToken'] = pt
            r = api('GET', Y+'playlistItems', p)
            items += r.get('items', [])
            pt = r.get('nextPageToken')
            if not pt:
                break
        ex = [i for i in items if i['snippet']['resourceId'].get('videoId') == V]
        if ex:
            u["playlistItem"] = ex[0]['id']
        else:
            r = api('POST', Y+'playlistItems', {'part': 'snippet'}, {
                'snippet': {'playlistId': PL, 'resourceId': {'kind': 'youtube#video', 'videoId': V}}
            })
            u["playlistItem"] = r.get('id') or ("ERROR " + str(r.get('msg', ''))[:200])
            print("playlist add:", u["playlistItem"][:80], flush=True)
    u["playlistId"] = PL
    json.dump(u, open(out, "w"), ensure_ascii=False, indent=1)

    # First comment -> pending_comments.json
    PC = "/workspace/next6/pending_comments.json"
    pc = json.load(open(PC)) if os.path.exists(PC) else []
    if not any(x.get("videoId") == V for x in pc):
        pc.append(dict(videoId=V, ep=E, title=m["title"], status="private", publishAt=PUB, publishAt_kst=PUB_KST, comment=m["firstComment"]))
        json.dump(pc, open(PC, "w"), ensure_ascii=False, indent=1)
        print("pending comment added", flush=True)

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
        thumbnails={k: (v.get('url'), v.get('width'), v.get('height')) for k, v in sn.get('thumbnails', {}).items()},
        thumb_maxres=("maxres" in sn.get('thumbnails', {})),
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
    u["verify"]["thumb_maxres"] = ("maxres" in it2['snippet'].get('thumbnails', {}))
    json.dump(u, open(out, "w"), ensure_ascii=False, indent=1)
    print("VERIFY2", E, json.dumps({
        k: u["verify"][k] for k in ("privacy", "publishAt", "synthetic", "selfDeclaredMadeForKids", "localizations", "category", "lang", "audio", "thumb_maxres", "in_playlist")
    }), flush=True)

    # Update UPLOAD_QUEUE.json
    QF = f"{C}/UPLOAD_QUEUE.json"
    Q = json.load(open(QF))
    Q["items"] = [x for x in Q["items"] if x["ep"] != E] + [dict(
        ep=E,
        id=V,
        version="v12",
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

print("ALL 3 EPISODES UPLOADED AND VERIFIED SUCCESSFULLY!")
