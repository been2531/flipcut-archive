import os as _rz_os, sys as _rz_sys  # routinizer unified-uploader guard (2026-11-04, 중현 님 pt19u)
if _rz_os.environ.get("RZ_LEGACY_UPLOAD") != "1":
    _rz_sys.exit("REFUSED: GlobeFlip uploads now go through /home/box/routinizer/rz_youtube_upload.py "
                 "(per-episode: python3 <episode>/upload_scheduled.py <episode>/meta.json [--go]). Legacy path: RZ_LEGACY_UPLOAD=1.")
"""upload_country.py — user-approved upload (2026-10-22) of the three English country originals to FlipCut, order NL, Korea, Tokyo,
one per day at 18:00 KST, first slot = first 18:00 KST >= (now + 3 h 15 min). Private + publishAt; category 27; not made for kids;
containsSyntheticMedia true; English; captions via captions.insert. Never prints tokens."""
import sys,json,os,urllib.request,urllib.error,datetime as dt,uuid
sys.path.insert(0,'/workspace/next6')
from yt_common import api,Y,AT
import gf_ytupload as _gf
_gf.ensure_channel(task=__file__, token_path=_gf.GLOBEFLIP_TOKEN, client_secret_path=_gf.GLOBEFLIP_CLIENT, expected_channel_id=_gf.GLOBEFLIP_CHANNEL_ID)
sys.path.insert(0, "/home/box/routinizer/repos/flipcut-archive-routinizer/routinizer"); import fc_publish_queue as pq  # GlobeFlip publish gate: private until thumbnail confirmed
C="/workspace/next6/eng_test/country"; KST=dt.timezone(dt.timedelta(hours=9))
EPS=["netherlands-maeslant","korea-shelters","tokyo-gcans"]
QF=f"{C}/UPLOAD_QUEUE.json"; Q=json.load(open(QF)) if os.path.exists(QF) else {"channel":"UCnHLNv3MZ3WuPRThbD5q8gA","items":[]}
def save_q(): json.dump(Q,open(QF,"w"),ensure_ascii=False,indent=1)
ch=api('GET',Y+'channels',{'part':'id','mine':'true'}); assert ch.get('items') and ch['items'][0]['id']=="UCnHLNv3MZ3WuPRThbD5q8gA", "wrong channel"
if "slots" not in Q:
    base=(dt.datetime.now(KST)+dt.timedelta(hours=3,minutes=15)); s0=base.replace(hour=18,minute=0,second=0,microsecond=0)
    if s0<base: s0+=dt.timedelta(days=1)
    Q["slots"]={e:(s0+dt.timedelta(days=i)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") for i,e in enumerate(EPS)}; save_q()
for e in EPS:
    D=f"{C}/{e}"; out=f"{D}/upload.json"; pub=Q["slots"][e]
    u=json.load(open(out)) if os.path.exists(out) else {}
    m=json.load(open(f"{D}/meta.json")); F=m["file"]; assert os.path.exists(F) and len(m["localizations"])==20
    if not u.get("id"):
        m["doNotUpload"]=False; m["doNotUploadReason"]="upload approved by the user 2026-10-22 (NL, Korea, Tokyo only)"; json.dump(m,open(f"{D}/meta.json","w"),ensure_ascii=False,indent=1)
        body={"snippet":{"title":m["title"],"description":m["description"],"tags":m["tags"],"categoryId":"27","defaultLanguage":"en","defaultAudioLanguage":"en"},
              "status":{"privacyStatus":"private","publishAt":pub,"selfDeclaredMadeForKids":False,"containsSyntheticMedia":True,"embeddable":True,"publicStatsViewable":True,"license":"youtube"},
              "localizations":m["localizations"]}
        data=open(F,'rb').read()
        r=urllib.request.Request('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,localizations',data=json.dumps(pq.gate_body(body)).encode(),method='POST',
            headers={'Authorization':'Bearer '+AT,'Content-Type':'application/json; charset=UTF-8','X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(len(data))})
        try: loc=urllib.request.urlopen(r).headers['Location']
        except urllib.error.HTTPError as x: print(e,"INIT ERROR",x.code,x.read().decode()[:300]); break
        v=json.loads(urllib.request.urlopen(urllib.request.Request(loc,data=data,method='PUT',headers={'Content-Type':'video/mp4'}),timeout=1800).read())
        pq.register_safe(v["id"], f"{D}/meta.json", m, uploaded_status=v.get("status", {}).get("privacyStatus"), publishAt=pub, thumb=None)
        u=dict(publish_gate=pq.QUEUE,intended_publishAt=pub,privacyStatus="private",id=v["id"],url=f"https://youtube.com/shorts/{v['id']}",file=F,publishAt=pub,title=m["title"],uploaded=dt.datetime.now(KST).isoformat()); json.dump(u,open(out,"w"),indent=1); print(e,"uploaded",v["id"],flush=True)
    V=u["id"]
    if not u.get("caption"):
        srt=open(f"{C}/upload/{e}.en.srt","rb").read(); bd=uuid.uuid4().hex
        meta=json.dumps({"snippet":{"videoId":V,"language":"en","name":"English","isDraft":False}}).encode()
        payload=(f"--{bd}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n").encode()+meta+(f"\r\n--{bd}\r\nContent-Type: application/x-subrip\r\n\r\n").encode()+srt+f"\r\n--{bd}--\r\n".encode()
        r=urllib.request.Request('https://www.googleapis.com/upload/youtube/v3/captions?uploadType=multipart&part=snippet',data=payload,method='POST',
            headers={'Authorization':'Bearer '+AT,'Content-Type':f'multipart/related; boundary={bd}'})
        try: cr=json.loads(urllib.request.urlopen(r).read()); u["caption"]=cr.get("id","ok"); print(e,"captions ok",flush=True)
        except urllib.error.HTTPError as x: u["caption_error"]=f"{x.code} {x.read().decode()[:200]}"; print(e,"CAPTIONS FAILED",u["caption_error"][:160],flush=True)
    it=api('GET',Y+'videos',{'part':'status,snippet,localizations','id':V}).get('items',[])
    if it:
        st=it[0]['status']; sn=it[0]['snippet']
        u["verify"]=dict(privacy=st.get('privacyStatus'),publishAt=st.get('publishAt'),madeForKids=st.get('madeForKids'),synthetic=st.get('containsSyntheticMedia'),
                         category=sn.get('categoryId'),lang=sn.get('defaultLanguage'),audio=sn.get('defaultAudioLanguage'),localizations=len(it[0].get('localizations',{})))
        if not st.get('publishAt') and not pq.in_queue(V):   # (gated videos have no publishAt on purpose) schedule dropped: try once to set it on the existing private video
            b={'privacyStatus':'private','publishAt':pub,'selfDeclaredMadeForKids':False,'containsSyntheticMedia':True,'embeddable':True,'publicStatsViewable':True,'license':'youtube'}
            rr=api('PUT',Y+'videos',{'part':'status'},{'id':V,'status':b}); u["reschedule"]=rr.get('status',{}).get('publishAt') or str(rr.get('msg',''))[:200]
    print(e,"verify",u.get("verify"),"reschedule" in u and u["reschedule"] or "",flush=True)
    json.dump(u,open(out,"w"),indent=1)
    open(f"{D}/READY_v2","w").write(f"uploaded {V} publishAt {pub}\n")
    Q["items"]=[x for x in Q["items"] if x["ep"]!=e]+[dict(ep=e,id=V,url=u["url"],publishAt=pub,publishAt_kst=dt.datetime.fromisoformat(pub.replace('Z','+00:00')).astimezone(KST).strftime('%Y-%m-%d %H:%M KST'),
                 caption=bool(u.get("caption")),verify=u.get("verify"))]; save_q()
    # first comments NOT queued (pending_comments.json untouched): posting a comment was not part of the approval
print("ALLDONE")
