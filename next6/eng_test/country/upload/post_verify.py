"""post_verify.py <ep> [upload.json name] — after an upload: set containsSyntheticMedia via videos.update(status) (keeps private + publishAt),
re-check playlist membership + settings via videos.list, write upload json verify + UPLOAD_QUEUE item. Never prints tokens."""
import sys,json,time
sys.path.insert(0,'/workspace/next6')
from yt_common import api,Y
sys.path.insert(0, "/home/box/routinizer/repos/flipcut-archive-routinizer/routinizer"); import fc_publish_queue as pq  # GlobeFlip publish gate: private until thumbnail confirmed
C="/workspace/next6/eng_test/country"; E=sys.argv[1]; UJ=sys.argv[2] if len(sys.argv)>2 else "upload.json"; D=f"{C}/{E}"
u=json.load(open(f"{D}/{UJ}")); V=u["id"]; PUB=u["publishAt"]; PL=u["playlistId"]
st2={"privacyStatus":"private","publishAt":PUB,"selfDeclaredMadeForKids":False,"containsSyntheticMedia":True,"embeddable":True,"publicStatsViewable":True,"license":"youtube"}
r=api('PUT',Y+'videos',{'part':'status'},{"id":V,"status":pq.post_upload_status(st2,V)}); syn=r.get('status',{}).get('containsSyntheticMedia')
for k in range(6):
    pi=api('GET',Y+'playlistItems',{'part':'snippet','playlistId':PL,'videoId':V}).get('items',[])
    if pi: break
    time.sleep(10)
it=api('GET',Y+'videos',{'part':'status,snippet,localizations','id':V})['items'][0]; st=it['status']; sn=it['snippet']
v=u.setdefault("verify",{}); v.update(privacy=st.get('privacyStatus'),publishAt=st.get('publishAt'),synthetic=syn,synthetic_note="from the videos.update(status) response (videos.list omits it)",
     selfDeclaredMadeForKids=st.get('selfDeclaredMadeForKids'),category=sn.get('categoryId'),lang=sn.get('defaultLanguage'),audio=sn.get('defaultAudioLanguage'),
     localizations=len(it.get('localizations',{})),thumb_maxres=bool(sn.get('thumbnails',{}).get('maxres')),in_playlist=bool(pi),title_live=sn.get('title'))
json.dump(u,open(f"{D}/{UJ}","w"),ensure_ascii=False,indent=1)
QF=f"{C}/UPLOAD_QUEUE.json"; Q=json.load(open(QF))
for x in Q["items"]:
    if x.get("id")==V: x["verify"]=v
json.dump(Q,open(QF,"w"),ensure_ascii=False,indent=1)
print("VERIFY",json.dumps({k:v[k] for k in ("privacy","publishAt","synthetic","selfDeclaredMadeForKids","category","lang","audio","localizations","thumb_maxres","in_playlist","title_live")},ensure_ascii=False))
