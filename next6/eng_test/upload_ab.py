import sys,json,os,urllib.request;sys.path.insert(0,'/workspace/next6')
from yt_common import api,Y,AT
J=[("a1","/workspace/next6/eng_test/a1/a1_v3.mp4","2026-10-23T09:00:00Z"),("b1","/workspace/next6/eng_test/b1/b1_v1.mp4","2026-10-24T09:00:00Z")]
for name,F,pub in J:
    D=f"/workspace/next6/eng_test/{name}"; out=f"{D}/upload.json"
    if os.path.exists(out): print(name,"already uploaded",json.load(open(out))["id"]); continue
    m=json.load(open(f"{D}/meta.json")); assert len(m["localizations"])==20
    # doNotUpload guard lifted for this approved upload only (meta flag kept as a record)
    body={"snippet":{"title":m["title"],"description":m["description"],"tags":m["tags"],"categoryId":"27","defaultLanguage":"en","defaultAudioLanguage":"en"},
          "status":{"privacyStatus":"private","publishAt":pub,"selfDeclaredMadeForKids":False,"containsSyntheticMedia":False,"embeddable":True,"publicStatsViewable":True,"license":"youtube"},
          "localizations":m["localizations"]}
    data=open(F,'rb').read()
    r=urllib.request.Request('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status,localizations',data=json.dumps(body).encode(),method='POST',
        headers={'Authorization':'Bearer '+AT,'Content-Type':'application/json; charset=UTF-8','X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(len(data))})
    try: loc=urllib.request.urlopen(r).headers['Location']
    except urllib.error.HTTPError as e: print(name,"init error",e.code,e.read().decode()[:400]); continue
    v=json.loads(urllib.request.urlopen(urllib.request.Request(loc,data=data,method='PUT',headers={'Content-Type':'video/mp4'})).read())
    json.dump({"id":v["id"],"file":F,"publishAt":pub},open(out,"w")); print(name,"uploaded",v["id"])
