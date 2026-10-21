import json,sys
sys.path.insert(0,'.')
from yt_common import api,Y
from collections import Counter
qs=[('animated facts shorts',None),('cartoon explains how it works shorts',None),('what happens if animation shorts',None),('2d animation science facts #shorts',None),('애니메이션 상식 쇼츠','ko'),('만화 과학 상식 쇼츠','ko')]
c=Counter();names={};ex={}
for q,l in qs:
    p=dict(part='snippet',q=q,type='video',videoDuration='short',order='viewCount',publishedAfter='2026-05-01T00:00:00Z',maxResults=50)
    if l: p.update(relevanceLanguage=l,regionCode='KR')
    r=api('GET',Y+'search',p)
    if 'error' in r: print(q,r);continue
    for i in r['items']:
        ch=i['snippet']['channelId'];c[ch]+=1;names[ch]=i['snippet']['channelTitle'];ex.setdefault(ch,i['snippet']['title'])
ids=[k for k,_ in c.most_common(100)]
for i in range(0,len(ids),50):
    r=api('GET',Y+'channels',dict(part='snippet,statistics',id=','.join(ids[i:i+50])))
    for it in sorted(r.get('items',[]),key=lambda x:-int(x['statistics'].get('subscriberCount',0))):
        s=it['statistics'];print(c[it['id']],s.get('subscriberCount'),it['snippet']['publishedAt'][:10],it['snippet'].get('customUrl'),it['snippet']['title'],'|',ex[it['id']][:60],it['id'])
