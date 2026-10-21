import sys,subprocess,os,re,glob,csv,io
vid,tag=sys.argv[1],sys.argv[2]; od=f"/tmp/hs_{tag}"; os.makedirs(od,exist_ok=True)
for f in glob.glob(od+"/*.png"): os.remove(f)
subprocess.run(["ffmpeg","-v","error","-i",vid,"-vf","fps=2,scale=720:1280",f"{od}/%04d.png"],check=True)
hits=[]
for f in sorted(glob.glob(od+"/*.png")):
    t=(int(os.path.basename(f)[:4])-1)/2
    out=subprocess.run(["tesseract",f,"-","-l","kor+eng","--psm","11","tsv"],capture_output=True,text=True).stdout
    for r in csv.DictReader(io.StringIO(out),delimiter="\t",quoting=csv.QUOTE_NONE):
        w=r.get("text") or ""
        if len(re.findall(r"[\uac00-\ud7a3]",w))>=2 and float(r["conf"])>=60: hits.append((t,w,r["conf"],r["left"],r["top"]))
print(tag,len(hits)); [print(" ",h) for h in hits]
