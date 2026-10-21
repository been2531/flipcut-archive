import json,urllib.request,urllib.parse,os
c=json.load(open(os.path.expanduser('~/.config/shorts-labs/client_secret.json')));c=c.get('installed') or c.get('web')
t=json.load(open(os.path.expanduser('~/.config/shorts-labs/youtube_token.json')))
d=urllib.parse.urlencode({'client_id':c['client_id'],'client_secret':c['client_secret'],'refresh_token':t['refresh_token'],'grant_type':'refresh_token'}).encode()
tok=json.load(urllib.request.urlopen('https://oauth2.googleapis.com/token',d))['access_token']
def g(p,q):
  r=urllib.request.Request('https://www.googleapis.com/youtube/v3/'+p+'?'+urllib.parse.urlencode(q),headers={'Authorization':'Bearer '+tok});return json.load(urllib.request.urlopen(r))
ids={}
for q in ['보이스피싱','생활 꿀팁','건강 상식','알고보니','사기 문자','잡학','몰랐던 사실','스미싱']:
  for it in g('search',dict(part='snippet',q=q+' #shorts',type='video',videoDuration='short',regionCode='KR',relevanceLanguage='ko',order='viewCount',publishedAfter='2025-10-15T00:00:00Z',maxResults=25))['items']:
    ids[it['id']['videoId']]=q
out=[]
L=list(ids)
for i in range(0,len(L),50):
  for v in g('videos',dict(part='snippet,statistics,contentDetails',id=','.join(L[i:i+50])))['items']:
    out.append(dict(id=v['id'],q=ids[v['id']],title=v['snippet']['title'],ch=v['snippet']['channelTitle'],views=int(v['statistics'].get('viewCount',0)),dur=v['contentDetails']['duration'],lang=v['snippet'].get('defaultAudioLanguage')))
json.dump(out,open('cands.json','w'),ensure_ascii=False)
print(len(out))
