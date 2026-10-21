import json,os,urllib.request,urllib.parse,glob
tok=json.load(open(os.path.expanduser('~/.config/shorts-labs/youtube_token.json')))
cs=json.load(open(os.path.expanduser('~/.config/shorts-labs/client_secret.json')))
cs=cs.get('installed') or cs.get('web')
d=urllib.parse.urlencode(dict(client_id=cs['client_id'],client_secret=cs['client_secret'],refresh_token=tok['refresh_token'],grant_type='refresh_token')).encode()
at=json.load(urllib.request.urlopen('https://oauth2.googleapis.com/token',d))['access_token']
def get(u,p):
    r=urllib.request.Request(u+'?'+urllib.parse.urlencode(p),headers={'Authorization':'Bearer '+at})
    try: return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e: return {'error':e.code,'msg':e.read().decode()[:300]}
ch=get('https://www.googleapis.com/youtube/v3/channels',dict(part='contentDetails',mine='true'))
up=ch['items'][0]['contentDetails']['relatedPlaylists']['uploads']
ids=[];pt=None
while True:
    p=dict(part='contentDetails',playlistId=up,maxResults=50)
    if pt:p['pageToken']=pt
    r=get('https://www.googleapis.com/youtube/v3/playlistItems',p);ids+= [i['contentDetails']['videoId'] for i in r['items']];pt=r.get('nextPageToken')
    if not pt:break
vids={}
for i in range(0,len(ids),50):
    r=get('https://www.googleapis.com/youtube/v3/videos',dict(part='snippet,contentDetails,statistics,status',id=','.join(ids[i:i+50])))
    for v in r['items']: vids[v['id']]=dict(title=v['snippet']['title'],pub=v['snippet']['publishedAt'],dur=v['contentDetails']['duration'],status=v['status']['privacyStatus'],pubAt=v['status'].get('publishAt'),views=v['statistics'].get('viewCount'))
A='https://youtubeanalytics.googleapis.com/v2/reports'
base=dict(ids='channel==MINE',startDate='2026-09-01',endDate='2026-10-15')
m=get(A,dict(base,metrics='views,engagedViews,averageViewPercentage,averageViewDuration,subscribersGained,likes,shares,comments',dimensions='video',maxResults=200,sort='-views'))
ret={}
for vid,v in vids.items():
    if v['status']!='public':continue
    r=get(A,dict(base,metrics='audienceWatchRatio,relativeRetentionPerformance',dimensions='elapsedVideoTimeRatio',filters='video=='+vid))
    ret[vid]=r
tr=get(A,dict(base,metrics='views',dimensions='insightTrafficSourceType'))
sh=get(A,dict(base,metrics='views',dimensions='video,creatorContentType',maxResults=200))
json.dump(dict(vids=vids,metrics=m,ret=ret,traffic=tr),open('/workspace/next6/analytics.json','w'),ensure_ascii=False)
print(json.dumps(m)[:1500]);print(json.dumps(tr)[:600]); print(json.dumps(list(ret.values())[0])[:500])
