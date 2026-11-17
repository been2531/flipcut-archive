import json,sys
sys.path.insert(0,'.')
from yt_common import api,Y
for h in ['@zackdfilms','@dailydoseofinternet','@sciencecookie','@1분과학','@flipcut0','@kurzgesagt','@MinuteEarth','@AsapSCIENCE','@HowRidiculous','@그것을알려주마']:
    r=api('GET',Y+'channels',dict(part='snippet,statistics',forHandle=h))
    for it in r.get('items',[]):
        s=it['statistics'];print(h,it['id'],it['snippet']['publishedAt'][:10],s.get('subscriberCount'),s.get('viewCount'),s.get('videoCount'))
    if not r.get('items'): print(h,'none')
