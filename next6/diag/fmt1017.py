import json,os,urllib.request,urllib.parse
tok=json.load(open(os.path.expanduser('~/.config/shorts-labs/youtube_token.json')))
cs=json.load(open(os.path.expanduser('~/.config/shorts-labs/client_secret.json')));cs=cs.get('installed') or cs.get('web')
d=urllib.parse.urlencode(dict(client_id=cs['client_id'],client_secret=cs['client_secret'],refresh_token=tok['refresh_token'],grant_type='refresh_token')).encode()
at=json.load(urllib.request.urlopen('https://oauth2.googleapis.com/token',d))['access_token']
def get(u,p):
    r=urllib.request.Request(u+'?'+urllib.parse.urlencode(p),headers={'Authorization':'Bearer '+at})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {'error':e.code,'msg':e.read().decode()[:300]}
Y='https://www.googleapis.com/youtube/v3/'
ch=get(Y+'channels',dict(part='contentDetails,statistics',mine='true'))
up=ch['items'][0]['contentDetails']['relatedPlaylists']['uploads']
ids=[];pt=None
while True:
    p=dict(part='contentDetails',playlistId=up,maxResults=50)
    if pt:p['pageToken']=pt
    r=get(Y+'playlistItems',p);ids+=[i['contentDetails']['videoId'] for i in r['items']];pt=r.get('nextPageToken')
    if not pt:break
vids={}
for i in range(0,len(ids),50):
    r=get(Y+'videos',dict(part='snippet,contentDetails,statistics,status',id=','.join(ids[i:i+50])))
    for v in r['items']:
        vids[v['id']]=dict(title=v['snippet']['title'],pub=v['snippet']['publishedAt'],dur=v['contentDetails']['duration'],priv=v['status']['privacyStatus'],publishAt=v['status'].get('publishAt'),stats=v['statistics'],thumb=v['snippet']['thumbnails'].get('maxres',v['snippet']['thumbnails'].get('high'))['url'])
out=dict(channel=ch['items'][0]['statistics'],vids=vids)
A='https://youtubeanalytics.googleapis.com/v2/reports'
base=dict(ids='channel==MINE',startDate='2026-09-01',endDate='2026-10-17')
out['byvideo']=get(A,dict(base,metrics='views,engagedViews,averageViewPercentage,averageViewDuration,likes,shares,comments,subscribersGained',dimensions='video',maxResults=200,sort='-views'))
out['daily']=get(A,dict(base,metrics='views',dimensions='day',sort='day'))
pv={};ret={}
for vid,v in vids.items():
    if v['priv']!='public':continue
    pv[vid]=get(A,dict(base,metrics='views,engagedViews,likes,subscribersGained',dimensions='day',filters='video=='+vid,sort='day'))
    ret[vid]=get(A,dict(base,metrics='audienceWatchRatio,relativeRetentionPerformance',dimensions='elapsedVideoTimeRatio',filters='video=='+vid))
out['perday']=pv;out['ret']=ret
json.dump(out,open('fmt1017.json','w'),ensure_ascii=False,indent=1)
print('ok',len(vids),sum(1 for v in vids.values() if v['priv']=='public'))
print(out['daily'].get('rows',out['daily'])[-6:])
