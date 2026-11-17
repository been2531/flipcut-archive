import sys,json;sys.path.insert(0,'/workspace/next6')
from yt_common import api,Y
for vid in sys.argv[1:]:
    o=api('GET',Y+'videos',{'part':'status','id':vid})['items'][0]['status']
    st={'privacyStatus':'private','selfDeclaredMadeForKids':False,'embeddable':o.get('embeddable',True),'publicStatsViewable':o.get('publicStatsViewable',True),'license':o.get('license','youtube'),'publishAt':None}
    r=api('PUT',Y+'videos',{'part':'status'},{'id':vid,'status':st})
    print(vid,r.get('status',r))
