import re,subprocess,json,sys
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
def meta(vid):
    h=subprocess.run(["curl","-sL","-A",UA,"-H","Accept-Language: en-US,en;q=0.9",
        f"https://www.youtube.com/watch?v={vid}"],capture_output=True,text=True,timeout=60).stdout
    g=lambda p: (re.search(p,h).group(1) if re.search(p,h) else None)
    return {"id":vid,
      "title":g(r'"title":\{"runs":\[\{"text":"(.*?)"\}\]'),
      "date":g(r'"dateText":\{"simpleText":"([^"]*)"'),
      "views":g(r'"viewCount":\{"simpleText":"([^"]*)"'),
      "likes":g(r'"likeCount":\{"simpleText":"([^"]*)"'),
      "dur":g(r'"duration":"(PT[^"]*)"'),
      "desc_first":(g(r'"attributedDescription":\{"content":"(.{0,400})') or '')[:400]}
if __name__=="__main__":
    out=[]
    for vid in sys.argv[1:]:
        try: m=meta(vid)
        except Exception as e: m={"id":vid,"err":str(e)}
        out.append(m); print(json.dumps(m,ensure_ascii=False))
    json.dump(out,open("meta_batch2.json","w"),ensure_ascii=False,indent=1)
