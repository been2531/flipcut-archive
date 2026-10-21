import json,sys
sys.path.insert(0,'.')
from yt_common import api,Y
from collections import Counter
qs=[('what happens to your body animation shorts',None),('how does it work 2d animation explained shorts',None),('why do we animation explained #shorts',None),('지식 애니메이션 쇼츠 왜','ko'),('사물궁이 잡학지식','ko')]
c=Counter();ex={}
for q,l in qs:
    p=dict(part='snippet',q=q,type='video',videoDuration='short',order='viewCount',publishedAfter='2026-04-01T00:00:00Z',maxResults=50)
    if l: p.update(relevanceLanguage=l,regionCode='KR')
    r=api('GET',Y+'search',p)
    if 'error' in r: print(q,r);continue
    for i in r['items']:
        ch=i['snippet']['channelId'];c[ch]+=1;ex.setdefault(ch,i['snippet']['title'])
ids=[k for k,_ in c.most_common(100)]
for i in range(0,len(ids),50):
    r=api('GET',Y+'channels',dict(part='snippet,statistics',id=','.join(ids[i:i+50])))
    for it in r.get('items',[]):
        s=it['statistics'];print(c[it['id']],s.get('subscriberCount'),it['snippet']['publishedAt'][:10],it['snippet'].get('customUrl'),it['snippet']['title'],'|',ex[it['id']][:60])
