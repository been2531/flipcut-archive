import urllib.request, re, json, gzip, time

UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

def _open(url, data=None, headers=None):
    h={"User-Agent":UA,"Accept-Language":"en-US,en;q=0.9","Cookie":"CONSENT=YES+1; PREF=hl=en&gl=US"}
    if headers: h.update(headers)
    req=urllib.request.Request(url, data=data, headers=h)
    with urllib.request.urlopen(req, timeout=40) as r:
        raw=r.read()
        if r.headers.get('Content-Encoding')=='gzip': raw=gzip.decompress(raw)
        return raw.decode('utf-8','replace')

def watch_page(vid):
    html=_open("https://www.youtube.com/watch?v="+vid)
    m=re.search(r'ytInitialData\s*=\s*(\{.*?\});</script>', html, re.S)
    d=json.loads(m.group(1)) if m else None
    key=re.search(r'"INNERTUBE_API_KEY":"([^"]+)"', html)
    ver=re.search(r'"INNERTUBE_CLIENT_VERSION":"([^"]+)"', html)
    visitor=re.search(r'"VISITOR_DATA":"([^"]+)"', html)
    return html, d, (key.group(1) if key else None), (ver.group(1) if ver else '2.20240101.00.00'), (visitor.group(1) if visitor else None)

def find_section(obj, ident="comment-item-section"):
    stack=[obj]
    while stack:
        cur=stack.pop()
        if isinstance(cur, dict):
            if cur.get("sectionIdentifier")==ident: return cur
            stack.extend(cur.values())
        elif isinstance(cur, list): stack.extend(cur)
    return None

def comments_token(d):
    sec=find_section(d)
    if not sec: return None
    try: return sec["contents"][0]["continuationItemRenderer"]["continuationEndpoint"]["continuationCommand"]["token"]
    except Exception: return None

def next_api(token, key, ver, visitor):
    body={"context":{"client":{"clientName":"WEB","clientVersion":ver,"hl":"en","gl":"US", **({"visitorData":visitor} if visitor else {})}},"continuation":token}
    txt=_open("https://www.youtube.com/youtubei/v1/next?key=%s&prettyPrint=false"%key, data=json.dumps(body).encode(),
              headers={"Content-Type":"application/json","X-Youtube-Client-Name":"1","X-Youtube-Client-Version":ver,
                       "Origin":"https://www.youtube.com","Referer":"https://www.youtube.com/"})
    return json.loads(txt)

def _walk_collect(obj, key):
    out=[]; stack=[obj]
    while stack:
        cur=stack.pop()
        if isinstance(cur, dict):
            for k,v in cur.items():
                if k==key: out.append(v)
                else: stack.append(v)
        elif isinstance(cur,list): stack.extend(cur)
    return out

def get_comments(vid):
    html,d,key,ver,visitor=watch_page(vid)
    res={"video_id":vid,"url":"https://www.youtube.com/shorts/"+vid}
    # title / views / uploader / duration hints from initial data
    try:
        vp=d["contents"]["twoColumnWatchNextResults"]["results"]["results"]["contents"][0]["videoPrimaryInfoRenderer"]
        res["title"]="".join(r.get("text","") for r in vp["title"]["runs"])
        res["views"]="".join(r.get("text","") for r in vp["viewCount"]["videoViewCountRenderer"]["viewCount"]["simpleText"].split()) if False else vp.get("viewCount",{}).get("videoViewCountRenderer",{}).get("viewCount",{}).get("simpleText")
    except Exception:
        m=re.search(r'<title>(.*?)</title>', html, re.S); res["title"]=(m.group(1) if m else None)
    m=re.search(r'"dateText":\{"simpleText":"([^"]+)"', html)
    res["date"]=m.group(1) if m else None
    tok=comments_token(d) if d else None
    res["comment_section"]=bool(tok)
    if not tok:
        res["comments"]=[]; res["note"]="no comment continuation in initial data"
        return res
    resp=next_api(tok,key,ver,visitor)
    muts=resp.get("frameworkUpdates",{}).get("entityBatchUpdate",{}).get("mutations",[])
    ents={m.get("entityKey"):m.get("payload",{}) for m in muts}
    threads=_walk_collect(resp, "commentThreadRenderer")
    comments=[]
    for t in threads:
        vm=t.get("commentViewModel",{}).get("commentViewModel",{}) or t.get("commentViewModel",{})
        keys=[vm.get("commentKey"), vm.get("toolbarStateKey")]
        cep=None
        for k in keys:
            if k and k in ents and "commentEntityPayload" in ents[k]:
                cep=ents[k]["commentEntityPayload"]; break
        if not cep:
            # fallback old renderer
            cr=t.get("comment",{}).get("commentRenderer")
            if cr:
                comments.append({"author":cr.get("authorText",{}).get("simpleText"),
                                 "pinned":"pinnedCommentBadge" in cr,
                                 "text":"".join(r.get("text","") for r in cr.get("contentText",{}).get("runs",[]))})
            continue
        props=cep.get("properties",{}); auth=cep.get("author",{}); tb=cep.get("toolbar",{})
        comments.append({
            "author": auth.get("displayName"),
            "is_creator": auth.get("isCreator"),
            "pinned": vm.get("pinnedText") is not None,
            "pinned_text": vm.get("pinnedText"),
            "likes": tb.get("likeCountNotliked") or tb.get("likeCountLiked"),
            "replies": tb.get("replyCount"),
            "published": props.get("publishedTime"),
            "text": props.get("content",{}).get("content"),
        })
    cmts_header=_walk_collect(resp,"commentsHeaderRenderer")
    res["comment_count"]=None
    for h in cmts_header:
        ct=h.get("countText")
        if ct: res["comment_count"]="".join(r.get("text","") for r in ct.get("runs",[]))
    res["n_threads"]=len(threads)
    res["comments"]=comments
    return res

if __name__=="__main__":
    import sys
    r=get_comments(sys.argv[1])
    print(json.dumps(r, ensure_ascii=False, indent=1)[:4000])
