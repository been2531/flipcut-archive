import json,sys,re,statistics
sys.path.insert(0,'.')
from yt_common import api,Y
def dur(s):
    m=re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?',s);h,mi,se=[int(x or 0) for x in m.groups()];return h*3600+mi*60+se
def ch(h):
    k='forHandle' if h.startswith('@') else 'id'
    r=api('GET',Y+'channels',dict(part='snippet,statistics,brandingSettings',**{k:h}))
    return (r.get('items') or [None])[0]
def shorts(cid,n=30):
    pl='UUSH'+cid[2:]
    r=api('GET',Y+'playlistItems',dict(part='contentDetails',playlistId=pl,maxResults=50))
    if 'error' in r: return None,r.get('error')
    ids=[i['contentDetails']['videoId'] for i in r.get('items',[])][:n]
    if not ids: return [],None
    v=api('GET',Y+'videos',dict(part='snippet,statistics,contentDetails,localizations',id=','.join(ids)))
    out=[]
    for it in v.get('items',[]):
        sn=it['snippet'];st=it['statistics']
        out.append(dict(id=it['id'],t=sn['title'],p=sn['publishedAt'],s=dur(it['contentDetails']['duration']),v=int(st.get('viewCount',0)),loc=len(it.get('localizations',{})),al=sn.get('defaultAudioLanguage'),dl=sn.get('defaultLanguage')))
    return out,None
res={}
for h in sys.argv[1:]:
    c=ch(h)
    if not c: print(h,'NOTFOUND');continue
    s=c['statistics'];vs,err=shorts(c['id'])
    d=dict(h=h,id=c['id'],title=c['snippet']['title'],pub=c['snippet']['publishedAt'][:10],country=c['snippet'].get('country'),subs=int(s.get('subscriberCount',0)),views=int(s.get('viewCount',0)),n=int(s.get('videoCount',0)),shorts=vs or [],err=err)
    if vs:
        d['med']=int(statistics.median([x['v'] for x in vs]));d['mdur']=int(statistics.median([x['s'] for x in vs]))
        d['first']=min(x['p'] for x in vs)[:10];d['last']=max(x['p'] for x in vs)[:10]
        d['loc']=statistics.median([x['loc'] for x in vs]);d['al']=sorted({str(x['al']) for x in vs})
    res[h]=d
    print(f"{h:28} {d['title'][:28]:28} subs={d['subs']:>10} n={d['n']:>5} pub={d['pub']} cc={d['country']} shorts={len(vs or [])} med={d.get('med')} dur={d.get('mdur')} span={d.get('first')}..{d.get('last')} loc={d.get('loc')} al={d.get('al')} err={err}")
old=json.load(open('growth/cartoon/data.json')) if __import__('os').path.exists('growth/cartoon/data.json') else {}
old.update(res);json.dump(old,open('growth/cartoon/data.json','w'),ensure_ascii=False)
