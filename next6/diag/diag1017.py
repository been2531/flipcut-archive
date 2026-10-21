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
ch=get(Y+'channels',dict(part='contentDetails,statistics,status',mine='true'))
out=dict(channel=ch['items'][0]['statistics'],chstatus=ch['items'][0].get('status'))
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
        vids[v['id']]=dict(title=v['snippet']['title'],pub=v['snippet']['publishedAt'],dur=v['contentDetails']['duration'],
          region=v['contentDetails'].get('regionRestriction'),rating=v['contentDetails'].get('contentRating'),
          status=v['status'],stats=v['statistics'],cat=v['snippet'].get('categoryId'))
out['vids']=vids
A='https://youtubeanalytics.googleapis.com/v2/reports'
base=dict(ids='channel==MINE',startDate='2026-10-01',endDate='2026-10-17')
out['daily']=get(A,dict(base,metrics='views,engagedViews,averageViewDuration,averageViewPercentage,subscribersGained',dimensions='day',sort='day'))
out['byvideo']=get(A,dict(base,metrics='views,engagedViews,averageViewPercentage,averageViewDuration,likes,shares,comments,subscribersGained',dimensions='video',maxResults=200,sort='-views'))
out['traffic']=get(A,dict(base,metrics='views',dimensions='insightTrafficSourceType'))
out['traffic_day']=get(A,dict(base,metrics='views',dimensions='day,insightTrafficSourceType',sort='day'))
ret={}
for vid,v in vids.items():
    if v['status']['privacyStatus']=='public' and v['pub']>='2026-10-05':
        ret[vid]=get(A,dict(base,metrics='audienceWatchRatio,relativeRetentionPerformance',dimensions='elapsedVideoTimeRatio',filters='video=='+vid))
out['ret']=ret
json.dump(out,open('/workspace/next6/diag/diag1017.json','w'),ensure_ascii=False,indent=1)
print('ok',len(vids))
for nm,sd in (('life','2026-08-01'),('d28','2026-09-20')):
    b=dict(ids='channel==MINE',startDate=sd,endDate='2026-10-17')
    out['subs_video_'+nm]=get(A,dict(b,metrics='subscribersGained,subscribersLost,views',dimensions='video',maxResults=200,sort='-subscribersGained'))
out['subs_day']=get(A,dict(ids='channel==MINE',startDate='2026-08-01',endDate='2026-10-17',metrics='subscribersGained,subscribersLost',dimensions='day',sort='day'))
out['subs_src']=get(A,dict(ids='channel==MINE',startDate='2026-08-01',endDate='2026-10-17',metrics='subscribersGained',dimensions='insightTrafficSourceType'))
json.dump(out,open('/workspace/next6/diag/diag1017.json','w'),ensure_ascii=False,indent=1)
print('ok2')
