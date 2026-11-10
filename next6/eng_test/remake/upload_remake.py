import os as _rz_os, sys as _rz_sys  # routinizer unified-uploader guard (2026-11-04, 중현 님 pt19u)
if _rz_os.environ.get("RZ_LEGACY_UPLOAD") != "1":
    _rz_sys.exit("REFUSED: GlobeFlip uploads now go through /home/box/routinizer/rz_youtube_upload.py "
                 "(per-episode: python3 <episode>/upload_scheduled.py <episode>/meta.json [--go]). Legacy path: RZ_LEGACY_UPLOAD=1.")
"""usage: python3 upload_remake.py <ep_dir> <old_video_id>   (meta.json in ep_dir; never prints tokens)
1) upload new PRIVATE with the old video's publishAt  2) verify  3) clear old publishAt (stays private)
4) playlists: add new where old is, remove old item  5) pending_comments.json: old entry -> new id + English comment"""
import sys,json,os,urllib.request,time;sys.path.insert(0,'/workspace/next6')
from yt_common import api,Y,AT
import gf_ytupload as _gf
_gf.ensure_channel(task=__file__, token_path=_gf.GLOBEFLIP_TOKEN, client_secret_path=_gf.GLOBEFLIP_CLIENT, expected_channel_id=_gf.GLOBEFLIP_CHANNEL_ID)
sys.path.insert(0, "/home/box/routinizer/repos/flipcut-archive-routinizer/routinizer"); import fc_publish_queue as pq  # GlobeFlip publish gate: private until thumbnail confirmed
D,OLD=sys.argv[1],sys.argv[2]; m=json.load(open(f"{D}/meta.json")); res=json.load(open(f"{D}/result.json")); F=res["file"]
NOOLD=(OLD=="-")  # brand-new episode: no old video to replace
o=None if NOOLD else api('GET',Y+'videos',{'part':'snippet,status','id':OLD})['items'][0]
pub=(None if NOOLD else o['status'].get('publishAt')) or (sys.argv[3] if len(sys.argv)>3 else None)
log=json.load(open(f"{D}/upload.json")) if os.path.exists(f"{D}/upload.json") else {"old":OLD}
if not log.get("new"):
    assert pub, "old video has no publishAt"
    assert len(m["localizations"])==20
    body={"snippet":{"title":m["title"],"description":m["description"],"tags":m["tags"],"categoryId":"27","defaultLanguage":"en","defaultAudioLanguage":"en"},
          "status":{"privacyStatus":"private","publishAt":pub,"selfDeclaredMadeForKids":False,"containsSyntheticMedia":m["containsSyntheticMedia"],"embeddable":True,"publicStatsViewable":True,"license":"youtube"},
          "localizations":m["localizations"]}
    data=open(F,'rb').read()
    r=urllib.request.Request('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,localizations',data=json.dumps(pq.gate_body(body)).encode(),method='POST',
        headers={'Authorization':'Bearer '+AT,'Content-Type':'application/json; charset=UTF-8','X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(len(data))})
    loc=urllib.request.urlopen(r).headers['Location']
    v=json.loads(urllib.request.urlopen(urllib.request.Request(loc,data=data,method='PUT',headers={'Content-Type':'video/mp4'})).read())
    pq.register_safe(v["id"], f"{D}/meta.json", m, uploaded_status=v.get("status", {}).get("privacyStatus"), publishAt=pub, thumb=None)
    log.update(new=v["id"],publishAt=pub,intended_publishAt=pub,privacyStatus="private",publish_gate=pq.QUEUE,title=m["title"]); json.dump(log,open(f"{D}/upload.json","w"),indent=1); print("uploaded",v["id"])
NEW=log["new"]; pub=log.get("publishAt",pub)
x=api('GET',Y+'videos',{'part':'snippet,status,localizations','id':NEW})['items'][0]; s,st=x['snippet'],x['status']
ver=dict(privacy=st['privacyStatus'],publishAt=st.get('publishAt'),category=s['categoryId'],lang=s.get('defaultLanguage'),audio=s.get('defaultAudioLanguage'),
         kids=st.get('selfDeclaredMadeForKids'),localizations=len(x.get('localizations',{})),upload=st.get('uploadStatus'))
print("verify",ver); ok=ver["privacy"]=="private" and (ver["publishAt"]==pub or (pq.in_queue(NEW) and not ver["publishAt"])) and ver["category"]=="27" and ver["lang"]=="en" and ver["audio"]=="en" and ver["localizations"]>=20
log["verify"]=ver; json.dump(log,open(f"{D}/upload.json","w"),indent=1)
if not ok: print("VERIFY FAILED — old video left scheduled"); sys.exit(1)
if NOOLD:
    p='/workspace/next6/pending_comments.json'; d=json.load(open(p))
    if not any(e["videoId"]==NEW for e in d): d.append(dict(videoId=NEW,title=m["title"],status="private",publishAt=pub,comment=m["firstComment"]))
    json.dump(d,open(p,'w'),ensure_ascii=False,indent=1); print("pending_comments added"); log["done"]=True; json.dump(log,open(f"{D}/upload.json","w"),indent=1); sys.exit(0)
# clear old schedule
if o['status'].get('publishAt'):
    os_=o['status']; stb={'privacyStatus':'private','selfDeclaredMadeForKids':False,'embeddable':os_.get('embeddable',True),'publicStatsViewable':os_.get('publicStatsViewable',True),'license':os_.get('license','youtube'),'publishAt':None}
    if 'containsSyntheticMedia' in os_: stb['containsSyntheticMedia']=os_['containsSyntheticMedia']
    r=api('PUT',Y+'videos',{'part':'status'},{'id':OLD,'status':stb}); print("old unscheduled",r.get('status',r))
oo=api('GET',Y+'videos',{'part':'status','id':OLD})['items'][0]['status']; print("old now",oo['privacyStatus'],oo.get('publishAt')); log["old_after"]=dict(privacy=oo['privacyStatus'],publishAt=oo.get('publishAt'))
# playlists
pls=api('GET',Y+'playlists',{'part':'snippet','mine':'true','maxResults':50}).get('items',[]); moved=[]
for pl in pls:
    items=[]; tok=None; print("scan",pl["snippet"]["title"],flush=True); seen=set()
    while True:
        q={'part':'snippet','playlistId':pl['id'],'maxResults':50}
        if tok: q['pageToken']=tok
        r=api('GET',Y+'playlistItems',q); items+=r.get('items',[]); tok=r.get('nextPageToken')
        if not tok or tok in seen: break
        seen.add(tok)
    old_items=[i for i in items if i['snippet']['resourceId'].get('videoId')==OLD]
    if old_items:
        if not any(i['snippet']['resourceId'].get('videoId')==NEW for i in items):
            api('POST',Y+'playlistItems',{'part':'snippet'},{'snippet':{'playlistId':pl['id'],'resourceId':{'kind':'youtube#video','videoId':NEW},'position':old_items[0]['snippet'].get('position',0)}})
        for i in old_items: api('DELETE',Y+'playlistItems',{'id':i['id']})
        moved.append(pl['snippet']['title'])
print("playlists",moved); log["playlists"]=moved
# pending comments
p='/workspace/next6/pending_comments.json'; d=json.load(open(p)); hit=False
for e in d:
    if e["videoId"]==OLD: e.update(videoId=NEW,title=m["title"],status="private",publishAt=pub,comment=m["firstComment"],replaces=OLD); hit=True
if not hit and not any(e["videoId"]==NEW for e in d): d.append(dict(videoId=NEW,title=m["title"],status="private",publishAt=pub,comment=m["firstComment"],replaces=OLD))
json.dump(d,open(p,'w'),ensure_ascii=False,indent=1); print("pending_comments updated", hit)
log["done"]=True; json.dump(log,open(f"{D}/upload.json","w"),indent=1)
