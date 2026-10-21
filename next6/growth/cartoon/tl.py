import json,sys
sys.path.insert(0,'.')
from yt_common import api,Y
d=json.load(open('growth/cartoon/data.json'))
out={}
for h in sys.argv[1:]:
    cid=d[h]['id'];pl='UU'+cid[2:];ids=[];tok=None
    for _ in range(12):
        p=dict(part='contentDetails',playlistId=pl,maxResults=50)
        if tok:p['pageToken']=tok
        r=api('GET',Y+'playlistItems',p)
        ids+= [(i['contentDetails']['videoId'],i['contentDetails'].get('videoPublishedAt','')) for i in r.get('items',[])]
        tok=r.get('nextPageToken')
        if not tok:break
    ids.sort(key=lambda x:x[1])
    # stats for oldest 50 and find first 1M
    first1m=None
    for i in range(0,min(len(ids),300),50):
        v=api('GET',Y+'videos',dict(part='statistics',id=','.join(x[0] for x in ids[i:i+50])))
        vm={it['id']:int(it['statistics'].get('viewCount',0)) for it in v.get('items',[])}
        for vid,p in ids[i:i+50]:
            if vm.get(vid,0)>=1_000_000: first1m=(p[:10],vid,vm[vid]);break
        if first1m:break
    out[h]=dict(first=ids[0][1][:10] if ids else None,total=len(ids),truncated=bool(tok),first1m=first1m)
    print(h,out[h])
json.dump(out,open('growth/cartoon/timeline.json','w'))
