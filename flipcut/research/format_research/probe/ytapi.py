import urllib.request, re, json, gzip, time, random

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

def find_key(obj, keys=("comment-item-section",)):
    """DFS: return itemSectionRenderer dict whose sectionIdentifier matches"""
    stack=[obj]
    while stack:
        cur=stack.pop()
        if isinstance(cur, dict):
            if cur.get("sectionIdentifier") in keys:
                return cur
            stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)
    return None

def comments_cont_token(d):
    sec=find_key(d)
    if not sec: return None
    try:
        return sec["contents"][0]["continuationItemRenderer"]["continuationEndpoint"]["continuationCommand"]["token"]
    except Exception:
        return None

def next_api(token, key, ver, visitor, hl="en", gl="US"):
    body={"context":{"client":{"clientName":"WEB","clientVersion":ver,"hl":hl,"gl":gl,
          **({"visitorData":visitor} if visitor else {})}},"continuation":token}
    data=json.dumps(body).encode()
    txt=_open("https://www.youtube.com/youtubei/v1/next?key=%s&prettyPrint=false"%key, data=data,
              headers={"Content-Type":"application/json","X-Youtube-Client-Name":"1","X-Youtube-Client-Version":ver,
                       "Origin":"https://www.youtube.com","Referer":"https://www.youtube.com/"})
    return json.loads(txt)

def iter_comment_threads(obj):
    stack=[obj]
    out=[]
    while stack:
        cur=stack.pop()
        if isinstance(cur, dict):
            for k,v in cur.items():
                if k=="commentThreadRenderer": out.append(v)
                else: stack.append(v)
        elif isinstance(cur,list): stack.extend(cur)
    return out

def get_comments(vid, want=40):
    html,d,key,ver,visitor=watch_page(vid)
    title=None; views=None; length=None
    if d:
        try:
            title=d["contents"]["twoColumnWatchNextResults"]["results"]["results"]["contents"][0]["videoPrimaryInfoRenderer"]["title"]["runs"][0]["text"]
        except Exception:
            m=re.search(r'<title>(.*?)</title>', html, re.S); title=(m.group(1) if m else None)
    tok=comments_cont_token(d) if d else None
    res={"video_id":vid,"title":title,"has_comment_section":tok is not None}
    if not tok:
        return res
    resp=next_api(tok,key,ver,visitor)
    threads=iter_comment_threads(resp)
    # continuation tokens
    conts=[]
    def walk(o):
        if isinstance(o,dict):
            for k,v in o.items():
                if k=="continuationCommand" and isinstance(v,dict) and v.get("token"): conts.append(v["token"])
                walk(v)
        elif isinstance(o,list):
            for v in o: walk(v)
    walk(resp)
    comments=[]
    for t in threads:
        cr=t.get("comment",{}).get("commentRenderer")
        if not cr: continue
        text="".join(r.get("text","") for r in cr.get("contentText",{}).get("runs",[]))
        comments.append({
            "author": cr.get("authorText",{}).get("simpleText"),
            "author_id": (cr.get("authorEndpoint",{}).get("browseEndpoint",{}) or {}).get("browseId"),
            "pinned": "pinnedCommentBadge" in cr,
            "likes": cr.get("voteCount",{}).get("simpleText"),
            "text": text,
            "published": cr.get("publishedTimeText",{}).get("runs",[{}])[0].get("text") if cr.get("publishedTimeText") else None,
        })
    # sort pinned first
    comments.sort(key=lambda c: (not c["pinned"],))
    res["comments"]=comments
    res["next_token"]=conts[0] if conts else None
    res["raw_next"]=resp if not comments else None
    return res

if __name__=="__main__":
    import sys
    r=get_comments(sys.argv[1])
    r.pop("raw_next",None)
    print(json.dumps(r, ensure_ascii=False, indent=1)[:3000])
