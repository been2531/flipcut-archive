import os as _rz_os, sys as _rz_sys  # routinizer unified-uploader guard (2026-11-04, 중현 님 pt19u)
if _rz_os.environ.get("RZ_LEGACY_UPLOAD") != "1":
    _rz_sys.exit("REFUSED: GlobeFlip uploads now go through /home/box/routinizer/rz_youtube_upload.py "
                 "(per-episode: python3 <episode>/upload_scheduled.py <episode>/meta.json [--go]). Legacy path: RZ_LEGACY_UPLOAD=1.")
import sys,json,os,urllib.request;sys.path.insert(0,'/workspace/next6')
from yt_common import api,Y,AT
import gf_ytupload as _gf
_gf.ensure_channel(task=__file__, token_path=_gf.GLOBEFLIP_TOKEN, client_secret_path=_gf.GLOBEFLIP_CLIENT, expected_channel_id=_gf.GLOBEFLIP_CHANNEL_ID)
sys.path.insert(0, "/home/box/routinizer/repos/flipcut-archive-routinizer/routinizer"); import fc_publish_queue as pq  # GlobeFlip publish gate: private until thumbnail confirmed
J=[("a1","/workspace/next6/eng_test/a1/a1_v3.mp4","2026-10-23T09:00:00Z"),("b1","/workspace/next6/eng_test/b1/b1_v1.mp4","2026-10-24T09:00:00Z")]
for name,F,pub in J:
    D=f"/workspace/next6/eng_test/{name}"; out=f"{D}/upload.json"
    if os.path.exists(out): print(name,"already uploaded",json.load(open(out))["id"]); continue
    m=json.load(open(f"{D}/meta.json")); assert len(m["localizations"])==20
    # doNotUpload guard lifted for this approved upload only (meta flag kept as a record)
    body={"snippet":{"title":m["title"],"description":m["description"],"tags":m["tags"],"categoryId":"27","defaultLanguage":"en","defaultAudioLanguage":"en"},
          "status":{"privacyStatus":"private","publishAt":pub,"selfDeclaredMadeForKids":False,"containsSyntheticMedia":False,"embeddable":True,"publicStatsViewable":True,"license":"youtube"},
          "localizations":m["localizations"]}
    data=open(F,'rb').read()
    r=urllib.request.Request('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,localizations',data=json.dumps(pq.gate_body(body)).encode(),method='POST',
        headers={'Authorization':'Bearer '+AT,'Content-Type':'application/json; charset=UTF-8','X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(len(data))})
    try: loc=urllib.request.urlopen(r).headers['Location']
    except urllib.error.HTTPError as e: print(name,"init error",e.code,e.read().decode()[:400]); continue
    v=json.loads(urllib.request.urlopen(urllib.request.Request(loc,data=data,method='PUT',headers={'Content-Type':'video/mp4'})).read())
    pq.register_safe(v["id"], f"{D}/meta.json", m, uploaded_status=v.get("status", {}).get("privacyStatus"), publishAt=pub, thumb=None)
    json.dump({"id":v["id"],"file":F,"publishAt":pub,"intended_publishAt":pub,"privacyStatus":"private","publish_gate":pq.QUEUE},open(out,"w")); print(name,"uploaded",v["id"])
