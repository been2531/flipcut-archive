import json,os,urllib.request,urllib.parse,re
tok=json.load(open(os.path.expanduser('~/.config/shorts-labs/youtube_token.json')))
cs=json.load(open(os.path.expanduser('~/.config/shorts-labs/client_secret.json')));cs=cs.get('installed') or cs.get('web')
d=urllib.parse.urlencode(dict(client_id=cs['client_id'],client_secret=cs['client_secret'],refresh_token=tok['refresh_token'],grant_type='refresh_token')).encode()
at=json.load(urllib.request.urlopen('https://oauth2.googleapis.com/token',d))['access_token']
def get(u,p):
    r=urllib.request.Request(u+'?'+urllib.parse.urlencode(p),headers={'Authorization':'Bearer '+at})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {'error':e.code,'msg':e.read().decode()[:300]}
ch=get('https://www.googleapis.com/youtube/v3/channels',dict(part='contentDetails,statistics',mine='true'))
print('CH',ch['items'][0]['statistics'])
up=ch['items'][0]['contentDetails']['relatedPlaylists']['uploads']
ids=[];pt=None
while True:
    p=dict(part='contentDetails',playlistId=up,maxResults=50)
    if pt:p['pageToken']=pt
    r=get('https://www.googleapis.com/youtube/v3/playlistItems',p);ids+=[i['contentDetails']['videoId'] for i in r['items']];pt=r.get('nextPageToken')
    if not pt:break
vids={}
for i in range(0,len(ids),50):
    r=get('https://www.googleapis.com/youtube/v3/videos',dict(part='snippet,contentDetails,statistics,status',id=','.join(ids[i:i+50])))
    for v in r['items']: vids[v['id']]=dict(title=v['snippet']['title'],pub=v['snippet']['publishedAt'],dur=v['contentDetails']['duration'],status=v['status']['privacyStatus'],pubAt=v['status'].get('publishAt'),stats=v['statistics'])
A='https://youtubeanalytics.googleapis.com/v2/reports'
wk=dict(ids='channel==MINE',startDate='2026-10-22',endDate='2026-10-28')
life=dict(ids='channel==MINE',startDate='2026-10-01',endDate='2026-10-28')
met='views,likes,comments,averageViewDuration,averageViewPercentage,subscribersGained'
w=get(A,dict(wk,metrics=met,dimensions='video',maxResults=200,sort='-views'))
l=get(A,dict(life,metrics=met,dimensions='video',maxResults=200,sort='-views'))
cw=get(A,dict(wk,metrics='views,averageViewPercentage',dimensions='country',sort='-views',maxResults=10))
cl=get(A,dict(life,metrics='views',dimensions='country',sort='-views',maxResults=10))
tot=get(A,dict(wk,metrics=met))
totp=get(A,dict(ids='channel==MINE',startDate='2026-10-15',endDate='2026-10-21',metrics=met))
pv={}
for vid,v in vids.items():
    if v['status']=='public' and v['pub']>='2026-10-20':
        pv[vid]=get(A,dict(life,metrics='views',dimensions='country',filters='video=='+vid,sort='-views',maxResults=3))
json.dump(dict(vids=vids,w=w,l=l,cw=cw,cl=cl,tot=tot,totp=totp,pv=pv),open('/workspace/next6/weekly_stats_1029.json','w'),ensure_ascii=False)
print('TOT',tot.get('rows'),'PREV',totp.get('rows'))
print('CW',cw.get('rows'),cw.get('error'));print('CL',cl.get('rows'))
L={r[0]:r for r in l.get('rows',[])};W={r[0]:r for r in w.get('rows',[])}
for vid,v in sorted(vids.items(),key=lambda x:x[1]['pub']):
    if v['pub']<'2026-10-14' and vid not in W: continue
    print(v['pub'][:16],v['status'],v['dur'],vid,v['title'][:45],'| stats',v['stats'].get('viewCount'),v['stats'].get('likeCount'),v['stats'].get('commentCount'),'| life',L.get(vid,[None])[1:],'| wk',W.get(vid,[None])[1:],'| ctry',[r[:2] for r in pv.get(vid,{}).get('rows',[])])
