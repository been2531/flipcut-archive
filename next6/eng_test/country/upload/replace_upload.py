import os as _rz_os, sys as _rz_sys  # routinizer unified-uploader guard (2026-11-04, 중현 님 pt19u)
if _rz_os.environ.get("RZ_LEGACY_UPLOAD") != "1":
    _rz_sys.exit("REFUSED: GlobeFlip uploads now go through /home/box/routinizer/rz_youtube_upload.py "
                 "(per-episode: python3 <episode>/upload_scheduled.py <episode>/meta.json [--go]). Legacy path: RZ_LEGACY_UPLOAD=1.")
"""replace_upload.py <ep> <old_id> <new mp4> <out json> <version> — user-approved REPLACEMENT (2026-10-22, opening redo per lesson q):
new private video with the SAME live settings as the old one (title/description/tags/category/languages/localizations from videos.list; 24+ enforced),
same publishAt, synthetic true, not for kids, EN captions (upload/<ep>.en.srt), thumbnail thumb/thumb_<ep>.jpg, same playlist at the old position,
pending first comment swapped to the new id; after verification the old video is made private + unscheduled + removed from the playlist (NOT deleted).
Never prints tokens."""
import sys,json,os,urllib.request,urllib.error,datetime as dt,uuid,time
sys.path.insert(0,'/workspace/next6')
from yt_common import api,Y,AT
import gf_ytupload as _gf
_gf.ensure_channel(task=__file__, token_path=_gf.GLOBEFLIP_TOKEN, client_secret_path=_gf.GLOBEFLIP_CLIENT, expected_channel_id=_gf.GLOBEFLIP_CHANNEL_ID)
sys.path.insert(0, "/home/box/routinizer/repos/flipcut-archive-routinizer/routinizer"); import fc_publish_queue as pq  # GlobeFlip publish gate: private until thumbnail confirmed
C="/workspace/next6/eng_test/country"; E,OLD,F,OUTN,VER=sys.argv[1:6]; D=f"{C}/{E}"; KST=dt.timezone(dt.timedelta(hours=9))
out=f"{D}/{OUTN}"; u=json.load(open(out)) if os.path.exists(out) else {}; TH=f"{D}/thumb/thumb_{E}.jpg"; SRT=f"{C}/upload/{E}.en.srt"; PC="/workspace/next6/pending_comments.json"
assert os.path.exists(F) and os.path.exists(TH) and os.path.exists(SRT)
ch=api('GET',Y+'channels',{'part':'id','mine':'true'}); assert ch.get('items') and ch['items'][0]['id']=="UCnHLNv3MZ3WuPRThbD5q8gA","token/channel check failed - stop"
o=api('GET',Y+'videos',{'part':'snippet,status,localizations','id':OLD})['items'][0]; osn=o['snippet']; ost=o['status']
PUB=u.get("publishAt") or ost.get('publishAt'); assert PUB,"old video has no publishAt"
LOC=dict(o.get('localizations',{})); LOC.pop('en',None)
for k,src in (("de-DE","de"),("es-US","es"),("fr-FR","fr"),("pt-BR","pt")):
    if k not in LOC and src in LOC: LOC[k]=dict(LOC[src])
assert len(LOC)>=24,("localizations",len(LOC))
# playlist of the old video (from its upload json) + position
PL=None
for jn in ("upload_t2.json","upload.json"):
    p=f"{D}/{jn}"
    if os.path.exists(p):
        j=json.load(open(p))
        if j.get("id")==OLD: PL=j.get("playlistId")
assert PL,"old playlist unknown"
oi=api('GET',Y+'playlistItems',{'part':'snippet','playlistId':PL,'videoId':OLD}).get('items',[]); POS=oi[0]['snippet'].get('position') if oi else None
if not u.get("id"):
    body={"snippet":{"title":osn["title"],"description":osn["description"],"tags":osn.get("tags",[]),"categoryId":osn.get("categoryId","27"),"defaultLanguage":"en","defaultAudioLanguage":"en"},
          "status":{"privacyStatus":"private","publishAt":PUB,"selfDeclaredMadeForKids":False,"containsSyntheticMedia":True,"embeddable":True,"publicStatsViewable":True,"license":"youtube"},
          "localizations":LOC}
    data=open(F,'rb').read()
    r=urllib.request.Request('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,localizations',data=json.dumps(pq.gate_body(body)).encode(),method='POST',
        headers={'Authorization':'Bearer '+AT,'Content-Type':'application/json; charset=UTF-8','X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(len(data))})
    try: loc=urllib.request.urlopen(r).headers['Location']
    except urllib.error.HTTPError as x: print("INIT ERROR",x.code,x.read().decode()[:300]); sys.exit(1)
    v=json.loads(urllib.request.urlopen(urllib.request.Request(loc,data=data,method='PUT',headers={'Content-Type':'video/mp4'}),timeout=1800).read())
    pq.register_safe(v["id"], f"{D}/meta.json", None, uploaded_status=v.get("status", {}).get("privacyStatus"), publishAt=PUB, thumb=TH)
    u.update(publish_gate=pq.QUEUE, intended_publishAt=PUB, privacyStatus="private")
    u.update(id=v["id"],url=f"https://youtube.com/shorts/{v['id']}",file=F,publishAt=PUB,title=osn["title"],version=VER,replaces=OLD,playlistId=PL,uploaded=dt.datetime.now(KST).isoformat(),status="uploaded_scheduled")
    json.dump(u,open(out,"w"),ensure_ascii=False,indent=1); print("uploaded",v["id"],flush=True)
V=u["id"]
if not u.get("caption"):
    srt=open(SRT,"rb").read(); bd=uuid.uuid4().hex
    meta=json.dumps({"snippet":{"videoId":V,"language":"en","name":"English","isDraft":False}}).encode()
    payload=(f"--{bd}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n").encode()+meta+(f"\r\n--{bd}\r\nContent-Type: application/x-subrip\r\n\r\n").encode()+srt+f"\r\n--{bd}--\r\n".encode()
    r=urllib.request.Request('https://www.googleapis.com/upload/youtube/v3/captions?uploadType=multipart&part=snippet',data=payload,method='POST',headers={'Authorization':'Bearer '+AT,'Content-Type':f'multipart/related; boundary={bd}'})
    try: cr=json.loads(urllib.request.urlopen(r).read()); u["caption"]=cr.get("id","ok"); print("captions ok",flush=True)
    except urllib.error.HTTPError as x: u["caption_error"]=f"{x.code} {x.read().decode()[:200]}"; print("CAPTIONS FAILED",u["caption_error"][:160],flush=True)
if False:  # publish gate: NEVER thumbnails.set; Shorts Studio uploads the thumb in Studio (/video/<id>/edit)
    r=urllib.request.Request(f'https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={V}&uploadType=media',data=open(TH,'rb').read(),method='POST',headers={'Authorization':'Bearer '+AT,'Content-Type':'image/jpeg'})
    try: urllib.request.urlopen(r).read(); u["thumbnail"]=dict(file=TH,set=dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M KST")+" via thumbnails.set"); print("thumb set",flush=True)
    except urllib.error.HTTPError as x: u["thumbnail"]=dict(file=TH,error=f"{x.code} {x.read().decode()[:200]}"); print("THUMB FAILED",u["thumbnail"]["error"][:160])
if not u.get("playlistItem"):
    sn={'playlistId':PL,'resourceId':{'kind':'youtube#video','videoId':V}}
    if POS is not None: sn['position']=POS
    r=api('POST',Y+'playlistItems',{'part':'snippet'},{'snippet':sn}); u["playlistItem"]=r.get('id') or ("ERROR "+str(r.get('msg',''))[:200]); print("playlist add:",u["playlistItem"][:60],flush=True)
json.dump(u,open(out,"w"),ensure_ascii=False,indent=1)
r=api('PUT',Y+'videos',{'part':'status'},{"id":V,"status":pq.post_upload_status({"privacyStatus":"private","publishAt":PUB,"selfDeclaredMadeForKids":False,"containsSyntheticMedia":True,"embeddable":True,"publicStatsViewable":True,"license":"youtube"},V)})
syn=r.get('status',{}).get('containsSyntheticMedia')
for k in range(6):
    pi=api('GET',Y+'playlistItems',{'part':'snippet','playlistId':PL,'videoId':V}).get('items',[])
    if pi: break
    time.sleep(10)
it=api('GET',Y+'videos',{'part':'status,snippet,localizations','id':V})['items'][0]; st=it['status']; sn=it['snippet']
u["verify"]=dict(privacy=st.get('privacyStatus'),publishAt=st.get('publishAt'),synthetic=syn,synthetic_note="from the videos.update(status) response (videos.list omits it)",selfDeclaredMadeForKids=st.get('selfDeclaredMadeForKids'),
     category=sn.get('categoryId'),lang=sn.get('defaultLanguage'),audio=sn.get('defaultAudioLanguage'),localizations=len(it.get('localizations',{})),thumb_maxres=bool(sn.get('thumbnails',{}).get('maxres')),
     in_playlist=bool(pi),position=(pi[0]['snippet'].get('position') if pi else None),title_live=sn.get('title'),caption=bool(u.get("caption")))
json.dump(u,open(out,"w"),ensure_ascii=False,indent=1); print("VERIFY",json.dumps(u["verify"],ensure_ascii=False),flush=True)
ok=u["verify"]["privacy"]=="private" and (u["verify"]["publishAt"]==PUB or (pq.in_queue(V) and not u["verify"]["publishAt"])) and u["verify"]["in_playlist"] and syn is True and u["verify"]["localizations"]>=24 and u["verify"]["caption"]
if not ok: print("NEW VIDEO NOT FULLY VERIFIED - old video left untouched"); sys.exit(2)
pc=json.load(open(PC)); cm=None
for x in pc:
    if x.get("videoId")==OLD: cm=x.get("comment")
pc=[x for x in pc if x.get("videoId")!=OLD]
if not any(x.get("videoId")==V for x in pc):
    m=json.load(open(f"{D}/meta.json")); pc.append(dict(videoId=V,title=osn["title"],status="private",publishAt=PUB,comment=cm or m["firstComment"]))
json.dump(pc,open(PC,"w"),ensure_ascii=False,indent=1); print("pending comment swapped")
old={}
r=api('PUT',Y+'videos',{'part':'status'},{"id":OLD,"status":{"privacyStatus":"private","selfDeclaredMadeForKids":False,"containsSyntheticMedia":True,"embeddable":True,"publicStatsViewable":True,"license":"youtube"}})
old["update"]="ok" if r.get('status') else str(r.get('msg',''))[:200]
for x in api('GET',Y+'playlistItems',{'part':'snippet','playlistId':PL,'videoId':OLD}).get('items',[]):
    rr=api('DELETE',Y+'playlistItems',{'id':x['id']}); old.setdefault("playlist_removed",[]).append("ok" if not (isinstance(rr,dict) and rr.get('error')) else str(rr)[:120])
os_=api('GET',Y+'videos',{'part':'status','id':OLD})['items'][0]['status']
old.update(privacy=os_.get('privacyStatus'),publishAt=os_.get('publishAt'),in_playlist=bool(api('GET',Y+'playlistItems',{'part':'snippet','playlistId':PL,'videoId':OLD}).get('items',[])),
           in_pending=any(x.get("videoId")==OLD for x in json.load(open(PC))),deleted=False)
u["old_video"]=dict(id=OLD,**old); json.dump(u,open(out,"w"),ensure_ascii=False,indent=1); print("OLD",json.dumps(u["old_video"]))
QF=f"{C}/UPLOAD_QUEUE.json"; Q=json.load(open(QF))
Q.setdefault("replaced",[]).append(dict(ep=E,old_id=OLD,new_id=V,when=dt.datetime.now(KST).isoformat(),why="opening redo (lesson q, user-approved)",old_state="private, unscheduled, out of playlist, kept (not deleted)"))
pk=(dt.datetime.fromisoformat(PUB.replace("Z","+00:00")).astimezone(KST)).strftime("%Y-%m-%d %H:%M KST")
Q["items"]=[x for x in Q["items"] if x["ep"]!=E]+[dict(ep=E,id=V,version=VER,url=u["url"],publishAt=PUB,publishAt_kst=pk,caption=bool(u.get("caption")),playlist=PL,verify=u["verify"])]
Q.setdefault("slots",{})[E]=PUB; json.dump(Q,open(QF,"w"),ensure_ascii=False,indent=1)
open(f"{D}/READY_v2","w").write(f"uploaded {V} publishAt {PUB} (replaces {OLD}, {VER})\n"); print("ALLDONE")
