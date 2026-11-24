import re,subprocess,json,sys,os
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
def meta(vid):
    p=subprocess.run(["curl","-sL","-A",UA,"-H","Accept-Language: en-US,en;q=0.9",
        f"https://www.youtube.com/watch?v={vid}"],capture_output=True,text=True,timeout=60)
    h=p.stdout
    out={"id":vid}
    for k,pat in [("date",r'"dateText":\{"simpleText":"([^"]*)"'),("views",r'"viewCount":"(\d+)"'),
                  ("length",r'"lengthSeconds":"(\d+)"'),("likes",r'"likeCount":"(\d+)"')]:
        m=re.search(pat,h); out[k]=m.group(1) if m else None
    m=re.search(r'"title":\{"runs":\[\{"text":"(.*?)"\}\]',h); out["title"]=m.group(1) if m else None
    m=re.search(r'"publishDate":"([^"]*)"',h); out["publishDate"]=m.group(1) if m else None
    m=re.search(r'"uploadDate":"([^"]*)"',h); out["uploadDate"]=m.group(1) if m else None
    return out
if __name__=="__main__":
    res=[]
    for vid in sys.argv[1:]:
        try: res.append(meta(vid))
        except Exception as e: res.append({"id":vid,"error":str(e)})
        print(json.dumps(res[-1],ensure_ascii=False))
    json.dump(res,open("meta_batch.json","w"),ensure_ascii=False,indent=1)
