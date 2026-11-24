import json,sys,time
sys.path.insert(0,'probe')
import ytc
com=json.load(open('probe/comments.json'))
changed=[]
for ch,rows in com.items():
    for r in rows:
        try:
            r2=ytc.get_comments(r['video_id'])
        except Exception as e:
            print('ERR',r['video_id'],e); continue
        pin2=[c for c in r2.get('comments',[]) if c.get('pinned')]
        pin1=[c for c in r.get('comments',[]) if c.get('pinned')]
        if len(pin1)!=len(pin2) or r.get('n_threads')!=r2.get('n_threads'):
            changed.append((ch,r['video_id'],r.get('n_threads'),r2.get('n_threads'),len(pin1),len(pin2)))
        r['comments']=r2.get('comments',[])
        r['n_threads']=r2.get('n_threads')
        r['comment_section']=r2.get('comment_section')
        time.sleep(0.25)
json.dump(com, open('probe/comments.json','w'), ensure_ascii=False, indent=1)
print('changed:', *changed, sep='\n  ')
