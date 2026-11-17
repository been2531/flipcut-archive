import json,os,urllib.request,urllib.parse,datetime as dt
tok=json.load(open(os.path.expanduser('~/.config/shorts-labs/youtube_token.json')))
cs=json.load(open(os.path.expanduser('~/.config/shorts-labs/client_secret.json')));cs=cs.get('installed') or cs.get('web')
d=urllib.parse.urlencode(dict(client_id=cs['client_id'],client_secret=cs['client_secret'],refresh_token=tok['refresh_token'],grant_type='refresh_token')).encode()
at=json.load(urllib.request.urlopen('https://oauth2.googleapis.com/token',d))['access_token']
def get(u,p):
    r=urllib.request.Request(u+'?'+urllib.parse.urlencode(p),headers={'Authorization':'Bearer '+at})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {'error':e.code,'msg':e.read().decode()[:300]}
Y='https://www.googleapis.com/youtube/v3/';A='https://youtubeanalytics.googleapis.com/v2/reports'
ch=get(Y+'channels',dict(part='contentDetails,statistics',mine='true'));up=ch['items'][0]['contentDetails']['relatedPlaylists']['uploads']
ids=[];pt=None
while True:
    p=dict(part='contentDetails',playlistId=up,maxResults=50)
    if pt:p['pageToken']=pt
    r=get(Y+'playlistItems',p);ids+=[i['contentDetails']['videoId'] for i in r['items']];pt=r.get('nextPageToken')
    if not pt:break
vids={}
for i in range(0,len(ids),50):
    r=get(Y+'videos',dict(part='snippet,status,statistics',id=','.join(ids[i:i+50])))
    for v in r['items']: vids[v['id']]=dict(title=v['snippet']['title'],pub=v['snippet']['publishedAt'],priv=v['status']['privacyStatus'],publishAt=v['status'].get('publishAt'),stats=v['statistics'])
bv=get(A,dict(ids='channel==MINE',startDate='2026-10-01',endDate='2026-10-21',metrics='views,engagedViews,averageViewPercentage,likes,subscribersGained',dimensions='video',maxResults=200,sort='-views'))
pv={}
for k in vids:
    if vids[k]['priv']=='public' and (vids[k].get('publishAt') or vids[k]['pub'])>='2026-10-14':
        pv[k]=get(A,dict(ids='channel==MINE',startDate='2026-10-14',endDate='2026-10-21',metrics='views,engagedViews',dimensions='day',filters='video=='+k,sort='day'))
daily=get(A,dict(ids='channel==MINE',startDate='2026-10-10',endDate='2026-10-21',metrics='views,subscribersGained,subscribersLost',dimensions='day',sort='day'))
json.dump(dict(channel=ch['items'][0]['statistics'],vids=vids,byvideo=bv,perday=pv,daily=daily),open('st1021.json','w'),ensure_ascii=False,indent=1)
print('ok',ch['items'][0]['statistics'])
