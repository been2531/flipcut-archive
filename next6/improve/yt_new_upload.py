"""New private scheduled upload. usage: yt_new_upload.py <meta.json> ; meta: file,title,description,tags,publishAt,playlist(title),comment"""
import sys,json,urllib.request;sys.path.insert(0,'/workspace/next6')
from yt_common import api,Y,AT
m=json.load(open(sys.argv[1]))
if m.get('doNotUpload'): sys.exit('REFUSED: doNotUpload set in '+sys.argv[1]+' — '+m.get('doNotUploadReason',''))
body={'snippet':{'title':m['title'],'description':m['description'],'tags':m['tags'],'categoryId':'27','defaultLanguage':'ko','defaultAudioLanguage':'ko'},
      'status':{'privacyStatus':'private','publishAt':m['publishAt'],'selfDeclaredMadeForKids':False,'embeddable':True,'publicStatsViewable':True,'license':'youtube'}}
if m.get('containsSyntheticMedia') is not None: body['status']['containsSyntheticMedia']=bool(m['containsSyntheticMedia'])
data=open(m['file'],'rb').read()
r=urllib.request.Request('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status',data=json.dumps(body).encode(),method='POST',headers={'Authorization':'Bearer '+AT,'Content-Type':'application/json; charset=UTF-8','X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(len(data))})
loc=urllib.request.urlopen(r).headers['Location']
v=json.loads(urllib.request.urlopen(urllib.request.Request(loc,data=data,method='PUT',headers={'Content-Type':'video/mp4'})).read())
NEW=v['id'];print('NEW',NEW,v['status'])
pl=[p for p in api('GET',Y+'playlists',{'part':'snippet','mine':'true','maxResults':50})['items'] if p['snippet']['title']==m['playlist']][0]
print('playlist',pl['snippet']['title'],api('POST',Y+'playlistItems',{'part':'snippet'},{'snippet':{'playlistId':pl['id'],'resourceId':{'kind':'youtube#video','videoId':NEW}}}).get('id'))
pc='/workspace/next6/pending_comments.json';q=json.load(open(pc))
q.append({'videoId':NEW,'title':m['title'],'status':'private','publishAt':m['publishAt'],'comment':m['comment']});json.dump(q,open(pc,'w'),ensure_ascii=False,indent=1)
print('queued comment')
