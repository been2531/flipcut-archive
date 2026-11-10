import os as _rz_os, sys as _rz_sys  # routinizer unified-uploader guard (2026-11-04, 중현 님 pt19u)
if _rz_os.environ.get("RZ_LEGACY_UPLOAD") != "1":
    _rz_sys.exit("REFUSED: GlobeFlip uploads now go through /home/box/routinizer/rz_youtube_upload.py "
                 "(per-episode: python3 <episode>/upload_scheduled.py <episode>/meta.json [--go]). Legacy path: RZ_LEGACY_UPLOAD=1.")
"""upload_naro2.py — user-approved REPLACEMENT upload (2026-10-22 15:24 KST; t2 fix) of naro-space-center: private + publishAt 2026-10-26T09:00:00Z,
category 27, not for kids, containsSyntheticMedia true, 24 localizations, EN captions, custom thumbnail, public English playlist
'Why Is It Built There? 🌍' (created if missing; 'How Countries Survive Disasters' does not fit a space-launch topic),
first comment -> pending_comments.json. Never prints tokens."""
import sys,json,os,urllib.request,urllib.error,datetime as dt,uuid
sys.path.insert(0,'/workspace/next6')
from yt_common import api,Y,AT
import gf_ytupload as _gf
_gf.ensure_channel(task=__file__, token_path=_gf.GLOBEFLIP_TOKEN, client_secret_path=_gf.GLOBEFLIP_CLIENT, expected_channel_id=_gf.GLOBEFLIP_CHANNEL_ID)
sys.path.insert(0, "/home/box/routinizer/repos/flipcut-archive-routinizer/routinizer"); import fc_publish_queue as pq  # GlobeFlip publish gate: private until thumbnail confirmed
C="/workspace/next6/eng_test/country"; E="naro-space-center"; D=f"{C}/{E}"; KST=dt.timezone(dt.timedelta(hours=9)); PUB="2026-10-26T09:00:00Z"
out=f"{D}/upload_t2.json"; u=json.load(open(out)) if os.path.exists(out) else {}; m=json.load(open(f"{D}/meta.json")); F=f"{D}/{E}.mp4"; TH=f"{D}/thumb/thumb_{E}.jpg"
assert os.path.exists(F) and os.path.exists(TH) and len(m["localizations"])>=24
ch=api('GET',Y+'channels',{'part':'id','mine':'true'}); assert ch.get('items') and ch['items'][0]['id']=="UCnHLNv3MZ3WuPRThbD5q8gA","wrong channel"
# playlist: resolve full id by title
pls=[]; pt=None
while True:
    p={'part':'snippet,contentDetails','mine':'true','maxResults':50}
    if pt: p['pageToken']=pt
    r=api('GET',Y+'playlists',p); pls+=r.get('items',[]); pt=r.get('nextPageToken')
    if not pt: break
print("playlists:",[(x['id'],x['snippet']['title']) for x in pls])
OLD="nfjBQCdLacQ"; cand=[x for x in pls if x['id']=="PLPieavUuLBEo"]
if False:
    r=api('POST',Y+'playlists',{'part':'snippet,status'},{'snippet':{'title':PLT,'description':"Why is it built exactly there? Short map stories about where countries put their biggest projects - spaceports, seawalls, tunnels and more - and the geography behind the choice.",'defaultLanguage':'en'},'status':{'privacyStatus':'public'}})
    assert r.get('id'),("playlist create failed",str(r.get('msg',''))[:200]); cand=[r]; print("playlist created",r['id'][:13])
assert len(cand)==1,"playlist not uniquely found"; PL=cand[0]['id']
if not u.get("id"):
    body={"snippet":{"title":m["title"],"description":m["description"],"tags":m["tags"],"categoryId":"27","defaultLanguage":"en","defaultAudioLanguage":"en"},
          "status":{"privacyStatus":"private","publishAt":PUB,"selfDeclaredMadeForKids":False,"containsSyntheticMedia":True,"embeddable":True,"publicStatsViewable":True,"license":"youtube"},
          "localizations":m["localizations"]}
    data=open(F,'rb').read()
    r=urllib.request.Request('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,localizations',data=json.dumps(pq.gate_body(body)).encode(),method='POST',
        headers={'Authorization':'Bearer '+AT,'Content-Type':'application/json; charset=UTF-8','X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(len(data))})
    try: loc=urllib.request.urlopen(r).headers['Location']
    except urllib.error.HTTPError as x: print("INIT ERROR",x.code,x.read().decode()[:300]); sys.exit(1)
    v=json.loads(urllib.request.urlopen(urllib.request.Request(loc,data=data,method='PUT',headers={'Content-Type':'video/mp4'}),timeout=1800).read())
    pq.register_safe(v["id"], f"{D}/meta.json", m, uploaded_status=v.get("status", {}).get("privacyStatus"), publishAt=PUB, thumb=TH)
    u.update(publish_gate=pq.QUEUE, intended_publishAt=PUB, privacyStatus="private")
    u.update(id=v["id"],url=f"https://youtube.com/shorts/{v['id']}",file=F,publishAt=PUB,title=m["title"],uploaded=dt.datetime.now(KST).isoformat(),status="uploaded_scheduled",doNotUpload=False)
    json.dump(u,open(out,"w"),ensure_ascii=False,indent=1); print("uploaded",v["id"],flush=True)
V=u["id"]
m["doNotUpload"]=False; m["doNotUploadReason"]="replacement upload approved by the user 2026-10-22 15:24 KST"; m["playlistId"]=PL; json.dump(m,open(f"{D}/meta.json","w"),ensure_ascii=False,indent=1)
if not u.get("caption"):
    srt=open(f"{C}/upload/{E}.en.srt","rb").read(); bd=uuid.uuid4().hex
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
    items=[]; pt=None
    while True:
        p={'part':'snippet','playlistId':PL,'maxResults':50}
        if pt: p['pageToken']=pt
        r=api('GET',Y+'playlistItems',p); items+=r.get('items',[]); pt=r.get('nextPageToken')
        if not pt: break
    ex=[i for i in items if i['snippet']['resourceId'].get('videoId')==V]
    if ex: u["playlistItem"]=ex[0]['id']
    else:
        r=api('POST',Y+'playlistItems',{'part':'snippet'},{'snippet':{'playlistId':PL,'resourceId':{'kind':'youtube#video','videoId':V}}})
        u["playlistItem"]=r.get('id') or ("ERROR "+str(r.get('msg',''))[:200]); print("playlist add:",u["playlistItem"][:80],flush=True)
u["playlistId"]=PL
json.dump(u,open(out,"w"),ensure_ascii=False,indent=1)
# first comment -> pending_comments.json (posted by the 18:23 routine once public)
PC="/workspace/next6/pending_comments.json"; pc=json.load(open(PC))
if not any(x.get("videoId")==V for x in pc) or any(x.get("videoId")==OLD for x in pc):
    pc=[x for x in pc if x.get("videoId")!=OLD]; pc.append(dict(videoId=V,title=m["title"],status="private",publishAt=PUB,comment=m["firstComment"])); json.dump(pc,open(PC,"w"),ensure_ascii=False,indent=1); print("pending comment added")
# verify
it=api('GET',Y+'videos',{'part':'status,snippet,localizations','id':V}).get('items',[])
st=it[0]['status']; sn=it[0]['snippet']
u["verify"]=dict(loc_keys=sorted(it[0].get('localizations',{})),title_live=sn.get('title'),privacy=st.get('privacyStatus'),publishAt=st.get('publishAt'),madeForKids=st.get('madeForKids'),selfDeclaredMadeForKids=st.get('selfDeclaredMadeForKids'),synthetic=st.get('containsSyntheticMedia'),
                 category=sn.get('categoryId'),lang=sn.get('defaultLanguage'),audio=sn.get('defaultAudioLanguage'),localizations=len(it[0].get('localizations',{})),
                 thumbnails={k:(v.get('url'),v.get('width'),v.get('height')) for k,v in sn.get('thumbnails',{}).items()})
pi=api('GET',Y+'playlistItems',{'part':'snippet','playlistId':PL,'videoId':V}).get('items',[]); u["verify"]["in_playlist"]=bool(pi)
json.dump(u,open(out,"w"),ensure_ascii=False,indent=1); print("VERIFY",json.dumps(u["verify"],ensure_ascii=False))
st2={"privacyStatus":"private","publishAt":PUB,"selfDeclaredMadeForKids":False,"containsSyntheticMedia":True,"embeddable":True,"publicStatsViewable":True,"license":"youtube"}
r=api('PUT',Y+'videos',{'part':'status'},{"id": V, "status": pq.post_upload_status(st2, V)}); u["verify"]["synthetic"]=r.get('status',{}).get('containsSyntheticMedia'); u["verify"]["synthetic_note"]="videos.list omits the field; value from the videos.update(status) response"
it=api('GET',Y+'videos',{'part':'status','id':V})['items'][0]['status']; u["verify"]["privacy"]=it.get('privacyStatus'); u["verify"]["publishAt"]=it.get('publishAt')
json.dump(u,open(out,"w"),ensure_ascii=False,indent=1); print("VERIFY2",json.dumps({k:u["verify"][k] for k in ("privacy","publishAt","synthetic","localizations","category","lang","audio","in_playlist")}))
# old video: private, unscheduled (no publishAt), NOT deleted; out of the playlist
old={}
r=api('PUT',Y+'videos',{'part':'status'},{"id":OLD,"status":{"privacyStatus":"private","selfDeclaredMadeForKids":False,"containsSyntheticMedia":True,"embeddable":True,"publicStatsViewable":True,"license":"youtube"}})
old["update"]="ok" if r.get('status') else str(r.get('msg',''))[:200]
oi=api('GET',Y+'playlistItems',{'part':'snippet','playlistId':PL,'videoId':OLD}).get('items',[])
for x in oi:
    rr=api('DELETE',Y+'playlistItems',{'id':x['id']}); old.setdefault("playlist_removed",[]).append("ok" if not rr.get('error') else str(rr)[:120])
os_=api('GET',Y+'videos',{'part':'status','id':OLD})['items'][0]['status']
old.update(privacy=os_.get('privacyStatus'),publishAt=os_.get('publishAt'),in_playlist=bool(api('GET',Y+'playlistItems',{'part':'snippet','playlistId':PL,'videoId':OLD}).get('items',[])),
           in_pending=any(x.get("videoId")==OLD for x in json.load(open(PC))))
u["old_video"]=dict(id=OLD,**old); json.dump(u,open(out,"w"),ensure_ascii=False,indent=1); print("OLD",json.dumps(u["old_video"]))
QF=f"{C}/UPLOAD_QUEUE.json"; Q=json.load(open(QF))
Q.setdefault("replaced",[]).append(dict(ep=E,old_id=OLD,new_id=V,when=dt.datetime.now(KST).isoformat(),old_state="private, unscheduled, kept (not deleted)"))
Q["items"]=[x for x in Q["items"] if x["ep"]!=E]+[dict(ep=E,id=V,version="t2",url=u["url"],publishAt=PUB,publishAt_kst="2026-10-26 18:00 KST",caption=bool(u.get("caption")),playlist=PL,verify=u["verify"])]
Q.setdefault("slots",{})[E]=PUB; Q.get("proposed",{}).pop(E,None); json.dump(Q,open(QF,"w"),ensure_ascii=False,indent=1)
open(f"{D}/READY_v2","w").write(f"uploaded {V} publishAt {PUB} (replaces {OLD})\n"); print("ALLDONE")
