import sys,json,urllib.request;sys.path.insert(0,'/workspace/next6')
from yt_common import api,Y,AT
OLD,F,PUB=sys.argv[1:4]
o=api('GET',Y+'videos',{'part':'snippet,status','id':OLD})['items'][0];s=o['snippet']
snip={k:s[k] for k in ('title','description','tags','categoryId','defaultLanguage','defaultAudioLanguage') if k in s}
body={'snippet':snip,'status':{'privacyStatus':'private','publishAt':PUB,'selfDeclaredMadeForKids':False,'embeddable':True,'publicStatsViewable':True,'license':o['status'].get('license','youtube')}}
data=open(F,'rb').read()
r=urllib.request.Request('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status',data=json.dumps(body).encode(),method='POST',headers={'Authorization':'Bearer '+AT,'Content-Type':'application/json; charset=UTF-8','X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(len(data))})
loc=urllib.request.urlopen(r).headers['Location']
v=json.loads(urllib.request.urlopen(urllib.request.Request(loc,data=data,method='PUT',headers={'Content-Type':'video/mp4'})).read())
NEW=v['id'];print('NEW',NEW,v['status'])
# playlist
pls=api('GET',Y+'playlists',{'part':'snippet','mine':'true','maxResults':50})['items']
for p in pls:
  its=api('GET',Y+'playlistItems',{'part':'snippet','playlistId':p['id'],'maxResults':50})['items']
  for it in its:
    if it['snippet']['resourceId']['videoId']==OLD:
      pos=it['snippet']['position']
      print('playlist',p['snippet']['title'],pos,api('POST',Y+'playlistItems',{'part':'snippet'},{'snippet':{'playlistId':p['id'],'position':pos,'resourceId':{'kind':'youtube#video','videoId':NEW}}}).get('id'))
json.dump({'old':OLD,'new':NEW},open('/tmp/swap.json','w'))
