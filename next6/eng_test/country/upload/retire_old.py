"""retire_old.py <ep> <old_id> <new_id> <why> — after a verified replacement upload: old video -> plain private (no publishAt), NOT
deleted, kept in playlist; pending first comment of the old id dropped (new id already queued by upload_one_v14 with the same text);
UPLOAD_QUEUE.json 'replaced' log.  Never thumbnails.set, never delete."""
import sys, json, datetime as dt
sys.path.insert(0, '/workspace/next6')
from yt_common import api, Y
sys.path.insert(0, "/home/box/routinizer/repos/flipcut-archive-routinizer/routinizer"); import fc_publish_queue as pq  # GlobeFlip publish gate: private until thumbnail confirmed
E, OLD, NEW, WHY = sys.argv[1:5]
KST = dt.timezone(dt.timedelta(hours=9)); C = "/workspace/next6/eng_test/country"; PC = "/workspace/next6/pending_comments.json"
nv = api('GET', Y+'videos', {'part': 'status', 'id': NEW})['items'][0]['status']
assert (nv['privacyStatus'] == 'private' and nv.get('publishAt')) or pq.in_queue(NEW), f"new video not scheduled and not in the publish gate queue: {nv}"
r = api('PUT', Y+'videos', {'part': 'status'}, {"id": OLD, "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True,
        "embeddable": True, "publicStatsViewable": True, "license": "youtube", "publishAt": None}})
import time; time.sleep(2)
os_ = api('GET', Y+'videos', {'part': 'status', 'id': OLD})['items'][0]['status']
old = dict(privacy=os_.get('privacyStatus'), publishAt=os_.get('publishAt'))
print("OLD", OLD, json.dumps(old))
assert old["privacy"] == "private" and not old["publishAt"]
pc = json.load(open(PC)); oc = [x for x in pc if x.get('videoId') == OLD]; nc = [x for x in pc if x.get('videoId') == NEW]
assert nc, "new pending comment missing"
if oc: nc[0]["comment"] = oc[0]["comment"]
pc = [x for x in pc if x.get('videoId') != OLD]; json.dump(pc, open(PC, "w"), ensure_ascii=False, indent=1)
print("pending comment moved", OLD, "->", NEW, "same text:", bool(oc))
QF = f"{C}/UPLOAD_QUEUE.json"; Q = json.load(open(QF))
Q.setdefault("replaced", []).append(dict(ep=E, old_id=OLD, new_id=NEW, when=dt.datetime.now(KST).isoformat(), why=WHY,
        old_state="private, unscheduled (no publishAt), kept (not deleted), still in playlist"))
json.dump(Q, open(QF, "w"), ensure_ascii=False, indent=1)
print("NEW", NEW, json.dumps(dict(privacy=nv['privacyStatus'], publishAt=nv['publishAt'])))
