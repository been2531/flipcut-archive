"""set_thumb.py <videoId> <jpg> — YouTube thumbnails.set + verify via videos.list (never prints tokens)"""
import sys,json,urllib.request,urllib.error
sys.path.insert(0,'/workspace/next6')
from yt_common import api,Y,AT
V,F=sys.argv[1],sys.argv[2]
r=urllib.request.Request(f'https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={V}&uploadType=media',data=open(F,'rb').read(),method='POST',
    headers={'Authorization':'Bearer '+AT,'Content-Type':'image/jpeg'})
try: res=json.loads(urllib.request.urlopen(r).read()); print("SET OK", json.dumps({k:v.get('url') for k,v in res['items'][0].items()})[:600])
except urllib.error.HTTPError as x: print("SET ERROR",x.code,x.read().decode()[:600])
it=api('GET',Y+'videos',{'part':'snippet,status','id':V}).get('items',[])
if it: print("VERIFY",json.dumps({k:(v.get('url'),v.get('width'),v.get('height')) for k,v in it[0]['snippet']['thumbnails'].items()}),it[0]['status'].get('privacyStatus'),it[0]['status'].get('publishAt'))
