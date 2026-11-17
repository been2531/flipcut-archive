import json,sys,re,statistics as st
sys.path.insert(0,'.')
from yt_common import api,Y
chs=sys.argv[1].split(',')
res={}
for ch in chs:
    up='UU'+ch[2:]
    r=api('GET',Y+'playlistItems',dict(part='contentDetails',playlistId=up,maxResults=30))
    ids=[i['contentDetails']['videoId'] for i in r.get('items',[])]
    if not ids: print(ch,r); continue
    v=api('GET',Y+'videos',dict(part='snippet,statistics,contentDetails',id=','.join(ids)))
    rows=[]
    for it in v.get('items',[]):
        d=it['contentDetails']['duration']; m=re.findall(r'(\d+)([HMS])',d); sec=sum(int(n)*{'H':3600,'M':60,'S':1}[u] for n,u in m)
        rows.append(dict(id=it['id'],t=it['snippet']['title'],p=it['snippet']['publishedAt'][:10],s=sec,v=int(it['statistics'].get('viewCount',0)),l=int(it['statistics'].get('likeCount',0)),c=int(it['statistics'].get('commentCount',0))))
    res[ch]=rows
    vs=[x['v'] for x in rows]
    print('\n##',ch,'median',st.median(vs) if vs else 0,'n',len(rows))
    for x in rows[:12]: print(x['p'],x['s'],'s',x['v'],x['l'],x['c'],x['t'][:70])
json.dump(res,open('growth/recent_%d.json'%abs(hash(sys.argv[1])%1000),'w'),ensure_ascii=False)
