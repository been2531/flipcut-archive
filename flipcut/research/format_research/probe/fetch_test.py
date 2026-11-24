import urllib.request, re, json, gzip, io
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
def get(url):
    req=urllib.request.Request(url, headers={"User-Agent":UA,"Accept-Language":"en-US,en;q=0.9","Cookie":"CONSENT=YES+1"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data=r.read()
        if r.headers.get('Content-Encoding')=='gzip': data=gzip.decompress(data)
        return r.status, data.decode('utf-8','replace')
st, html = get("https://www.youtube.com/watch?v=iX8MCEOJUgA")
print(st, len(html))
m=re.search(r'ytInitialData\s*=\s*(\{.*?\});</script>', html, re.S)
print('initdata found', bool(m))
if m:
    d=json.loads(m.group(1))
    s=json.dumps(d)
    print('pinned in initial?', 'pinnedCommentBadge' in s)
    print('comment continuation?', 'comment-item-section' in s)
    open('probe/initdata_ce.json','w').write(json.dumps(d))
m2=re.search(r'"INNERTUBE_API_KEY":"([^"]+)"', html)
print('apikey', bool(m2))
