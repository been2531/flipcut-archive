import json,sys
sys.path.insert(0,'.')
from yt_common import api,Y
qs=['생활 꿀팁 쇼츠','이거 진짜일까 shorts','생활 상식 shorts','과학 궁금증 쇼츠','알고 보니 사실 shorts','안전 상식 쇼츠','하면 안되는 이유 shorts','몰랐던 사실 쇼츠']
out={}
for q in qs:
    r=api('GET',Y+'search',dict(part='snippet',q=q,type='video',videoDuration='short',regionCode='KR',relevanceLanguage='ko',order='viewCount',publishedAfter='2026-06-01T00:00:00Z',maxResults=50))
    out[q]=[(i['id']['videoId'],i['snippet']['channelId'],i['snippet']['channelTitle'],i['snippet']['title'],i['snippet']['publishedAt']) for i in r.get('items',[])]
    if 'error' in r: print(q,r)
json.dump(out,open('growth/search.json','w'),ensure_ascii=False)
from collections import Counter
c=Counter(); names={}
for q,v in out.items():
    for vid,ch,cn,t,p in v: c[ch]+=1; names[ch]=cn
ids=[ch for ch,_ in c.most_common(100)]
stats={}
for i in range(0,len(ids),50):
    r=api('GET',Y+'channels',dict(part='snippet,statistics',id=','.join(ids[i:i+50])))
    for it in r.get('items',[]): stats[it['id']]=dict(t=it['snippet']['title'],h=it['snippet'].get('customUrl'),pub=it['snippet']['publishedAt'][:10],subs=int(it['statistics'].get('subscriberCount',0)),views=int(it['statistics'].get('viewCount',0)),n=int(it['statistics'].get('videoCount',0)),c=c[it['id']])
json.dump(stats,open('growth/chstats.json','w'),ensure_ascii=False)
for k,s in sorted(stats.items(),key=lambda x:-x[1]['subs']):
    print(s['c'],s['subs'],s['views'],s['n'],s['pub'],s['h'],s['t'],k)
