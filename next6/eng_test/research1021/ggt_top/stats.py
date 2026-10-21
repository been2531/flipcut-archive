import json,subprocess,glob,os,re
out={}
ids=open('top.txt').read().split()
for id in ids:
    v=f'{id}/ref.mp4'
    dur=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',v]).decode())
    sc=subprocess.run(['ffmpeg','-i',v,'-vf',"select='gt(scene,0.30)',showinfo",'-an','-f','null','-'],capture_output=True,text=True).stderr
    cuts=[round(float(m),2) for m in re.findall(r'pts_time:([\d.]+)',sc)]
    ld=subprocess.run(['ffmpeg','-i',v,'-af','ebur128','-vn','-f','null','-'],capture_output=True,text=True).stderr
    I=re.findall(r'I:\s+(-?[\d.]+) LUFS',ld)
    words=[]
    sub=glob.glob(f'{id}/*.json3')
    if sub:
        j=json.load(open(sub[0]))
        for ev in j.get('events',[]):
            t0=ev.get('tStartMs',0)
            for s in ev.get('segs',[]) or []:
                w=s.get('utf8','').strip()
                if w: words.append((round((t0+s.get('tOffsetMs',0))/1000,2),w))
    out[id]=dict(dur=round(dur,1),cuts=cuts,n_cuts=len(cuts),cuts_per_s=round(len(cuts)/dur,2),lufs=I[-1] if I else None,
      n_words=len(words),wps=round(len(words)/dur,2) if words else None,
      first_words=' '.join(w for t,w in words if t<3.5),last_words=' '.join(w for t,w in words if t>dur-6))
    print(id,out[id]['dur'],out[id]['n_cuts'],out[id]['lufs'],out[id]['wps'],'|',out[id]['first_words'],'||',out[id]['last_words'],flush=True)
json.dump(out,open('stats.json','w'),indent=1)
