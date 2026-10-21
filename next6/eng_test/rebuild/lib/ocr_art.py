import sys,subprocess,csv,io,re
for f in sys.argv[1:]:
    out=subprocess.run(["tesseract",f,"-","-l","eng+kor","--psm","11","tsv"],capture_output=True,text=True).stdout
    hits=[]
    for r in csv.DictReader(io.StringIO(out),delimiter="\t",quoting=csv.QUOTE_NONE):
        w=(r.get("text") or "").strip()
        if len(re.findall(r"[A-Za-z0-9\uac00-\ud7a3]",w))>=2 and float(r["conf"])>=55: hits.append((w,int(float(r["conf"])),r["left"],r["top"]))
    print(f, hits)
