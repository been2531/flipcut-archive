import sys,json,urllib.request;sys.path.insert(0,'/workspace/next6')
from yt_common import api,Y,AT
OLD='3hBMcR2I70k'; F='/workspace/next6/host/test/bear_ep_v3_2.mp4'
m=json.load(open('/workspace/next6/host/test/bear_ep_v3/upload_meta.json'))
o=api('GET',Y+'videos',{'part':'snippet,status','id':OLD})['items'][0]
snip={'title':m['title'],'description':m['description'],'tags':m['tags'],'categoryId':m['categoryId']}
for k in ('defaultLanguage','defaultAudioLanguage'):
  if k in o['snippet']: snip[k]=o['snippet'][k]
body={'snippet':snip,'status':{'privacyStatus':'private','publishAt':m['publishAt'],'selfDeclaredMadeForKids':False,'containsSyntheticMedia':False,'embeddable':True,'publicStatsViewable':True,'license':o['status'].get('license','youtube')}}
data=open(F,'rb').read()
r=urllib.request.Request('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status',data=json.dumps(body).encode(),method='POST',headers={'Authorization':'Bearer '+AT,'Content-Type':'application/json; charset=UTF-8','X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(len(data))})
loc=urllib.request.urlopen(r).headers['Location']
v=json.loads(urllib.request.urlopen(urllib.request.Request(loc,data=data,method='PUT',headers={'Content-Type':'video/mp4'})).read())
NEW=v['id'];print('NEW',NEW,json.dumps(v['status']))
json.dump({'old':OLD,'new':NEW},open('/workspace/next6/host/test/bear_ep_v3_2/swap.json','w'))
