import subprocess,glob,os,re,json
ids=[l.strip() for l in open('ids.txt') if l.strip()]+['xAiHu447QUg','OOlrZEXV_rk']
for i in ids:
    f=f'{i}.mp4'
    d=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f]))
    n=int(d/1.5)+1; rows=(n+9)//10
    if not os.path.exists(f'sheets/{i}.jpg'):
        subprocess.run(['ffmpeg','-v','error','-y','-i',f,'-vf',f"fps=1/1.5,scale=180:320,drawtext=text='%{{pts\\:hms}}':x=4:y=4:fontsize=14:fontcolor=yellow:box=1:boxcolor=black@0.6,tile=10x{rows}",'-frames:v','1',f'sheets/{i}.jpg'])
    if not os.path.exists(f'hook/{i}.jpg'):
        subprocess.run(['ffmpeg','-v','error','-y','-t','3','-i',f,'-vf',"fps=4,scale=270:480,drawtext=text='%{pts\\:hms}':x=4:y=4:fontsize=16:fontcolor=yellow:box=1:boxcolor=black@0.6,tile=6x2",'-frames:v','1',f'hook/{i}.jpg'])
    # full-res frames every 0.5s for crops
    os.makedirs(f'frames/{i}',exist_ok=True)
    if not os.listdir(f'frames/{i}'):
        subprocess.run(['ffmpeg','-v','error','-i',f,'-vf','fps=2','-q:v','3',f'frames/{i}/%04d.jpg'])
    # transcript
    v=glob.glob(f'{i}.en-orig.vtt') or glob.glob(f'{i}.en.vtt')
    if v:
        out=[];seen=set()
        txt=open(v[0]).read()
        for blk in txt.split('\n\n'):
            m=re.search(r'(\d\d:\d\d:\d\d\.\d+) -->',blk)
            if not m: continue
            lines=[re.sub(r'<[^>]+>','',l).strip() for l in blk.split('\n')[1:] if '-->' not in l]
            for l in lines:
                if l and l not in seen:
                    seen.add(l); out.append(f'[{m.group(1)[3:8]}] {l}')
        open(f'tx/{i}.txt','w').write('\n'.join(out))
    print(i,d)
