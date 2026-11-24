import json, re, sys, time
sys.path.insert(0,'probe')
import ytc
com=json.load(open('probe/comments.json'))
def walk_find(o,key):
    out=[]
    stack=[o]
    while stack:
        c=stack.pop()
        if isinstance(c,dict):
            for k,v in c.items():
                if k==key: out.append(v)
                else: stack.append(v)
        elif isinstance(c,list): stack.extend(c)
    return out
for ch,rows in com.items():
    for r in rows:
        try:
            html,d,key,ver,vis=ytc.watch_page(r['video_id'])
            r['html_status']=200
            # comment count from engagement panel entry point
            hdrs=walk_find(d,'commentsEntryPointHeaderRenderer')
            cnt=None; disabled=None
            for h in hdrs:
                cc=h.get('commentCount')
                if cc: cnt=cc.get('simpleText') or "".join(x.get('text','') for x in cc.get('runs',[]))
                if 'commentsDisabled' in json.dumps(h): disabled=True
            r['comment_count']=cnt
            r['comments_disabled_flag']=bool(disabled)
            s=json.dumps(d)
            r['has_comments_panel']='comment-item-section' in s
            r['likes_text']=None
            try:
                vp=d["contents"]["twoColumnWatchNextResults"]["results"]["results"]["contents"][0]["videoPrimaryInfoRenderer"]
                r['views']=vp['viewCount']['videoViewCountRenderer']['viewCount']['simpleText']
                r['title']="".join(x.get('text','') for x in vp['title']['runs'])
            except Exception: pass
            m=re.search(r'"publishDate":\{"simpleText":"([^"]+)"', html) or re.search(r'"dateText":\{"simpleText":"([^"]+)"', html)
            r['date']=m.group(1) if m else r.get('date')
            print(f"{ch:26s} {r['video_id']} cnt={cnt} panel={r['has_comments_panel']} title={(r.get('title') or '')[:45]}")
        except Exception as e:
            r['status_error']=repr(e)
            print(ch, r['video_id'], 'ERR', e)
        time.sleep(0.25)
json.dump(com, open('probe/comments.json','w'), ensure_ascii=False, indent=1)
