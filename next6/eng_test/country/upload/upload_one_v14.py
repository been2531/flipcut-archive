import os as _rz_os, sys as _rz_sys  # routinizer unified-uploader guard (2026-11-04, 중현 님 pt19u)
if _rz_os.environ.get("RZ_LEGACY_UPLOAD") != "1":
    _rz_sys.exit("REFUSED: GlobeFlip uploads now go through /home/box/routinizer/rz_youtube_upload.py "
                 "(per-episode: python3 <episode>/upload_scheduled.py <episode>/meta.json [--go]). Legacy path: RZ_LEGACY_UPLOAD=1.")
"""upload_one_v14.py <slug> <publishAt_Z> <version> — single-episode scheduled upload (2026-10-28 schedule refill).
private + status.publishAt, EN SRT captions, all meta localizations, playlist PLPieavUuLBEo, containsSyntheticMedia=True,
madeForKids False, category 27, first comment -> pending_comments.json, UPLOAD_QUEUE.json updated, verified via videos.list.
NEVER calls thumbnails.set (frame 0 thumbnail is baked into the MP4; the vertical Studio thumbnail is uploaded in Studio web)."""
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
E, PUB, VER = sys.argv[1], sys.argv[2], sys.argv[3]
PUB_KST = (dt.datetime.fromisoformat(PUB.replace("Z","+00:00")).astimezone(KST)).strftime("%Y-%m-%d %H:%M KST")
assert dt.datetime.fromisoformat(PUB.replace("Z","+00:00")) > dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1), "publishAt must be in the future"
OLD_IDS = {}
PC = "/workspace/next6/pending_comments.json"
SCHEDULE = [(E, PUB, PUB_KST)]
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
                url=f"https://youtube.com/shorts/{V}",
        file=F,
        publishAt=PUB,
        publishAt_kst=PUB_KST,
        title=m["title"],
        uploaded=dt.datetime.now(KST).isoformat(),
        status="uploaded_scheduled",
        doNotUpload=False,
        version=VER,
    )
    json.dump(u, open(out, "w"), ensure_ascii=False, indent=1)
    print("uploaded", E, "->", V, flush=True)

    m["doNotUpload"] = False
    m["doNotUploadReason"] = "scheduled upload: 2026-10-28 schedule refill task (FlipCut Shorts Manager)"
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
                version=VER,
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

print("DONE", E)
