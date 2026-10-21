import json,subprocess,os,re,numpy as np,soundfile as sf
from lines_def import L
E='ep/tts'; os.makedirs(E,exist_ok=True)
OW=json.load(open('orig_words_all.json'))
def gen(txt,sp,out):
    subprocess.run(['/workspace/venv-supertonic/bin/supertonic','tts',txt,'-o',out,'--voice','M1','--lang','en','--steps','16','--speed',f'{sp:.3f}'],capture_output=True,check=True)
    a,sr=sf.read(out); a=a if a.ndim==1 else a.mean(1)
    e=np.abs(a)>0.01; i0=np.argmax(e); i1=len(a)-np.argmax(e[::-1]); return a[max(0,i0-int(0.01*sr)):i1+int(0.03*sr)],sr
lines={}; words={}
for k,txt,a0,a1,ch in L:
    tgt=a1-a0; sp=1.05
    for it in range(3):
        a,sr=gen(txt,sp,f'{E}/{k}_raw.wav'); d=len(a)/sr
        if abs(d-tgt)<0.06: break
        sp=float(np.clip(sp*d/tgt,0.7,2.0))
    sf.write(f'{E}/{k}_tmp.wav',a,sr); tempo=d/tgt
    f=[]; t=tempo
    while t>2: f.append('atempo=2'); t/=2
    while t<0.5: f.append('atempo=0.5'); t*=2
    f.append(f'atempo={t:.5f}')
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'{E}/{k}_tmp.wav','-af',','.join(f)+',aresample=48000','-ac','1',f'{E}/{k}_c.wav'],check=True)
    b,_=sf.read(f'{E}/{k}_c.wav')
    # words: original word timings inside this line (relative), spread to all spoken words
    sw=txt.split(); ow=[w for w in OW if a0-0.15<=w[0]<a1]
    rel=[]
    for i,w in enumerate(sw):
        # proportional fallback, snapped to nearest original word with same lowercase text
        u=i/len(sw); ts=u*tgt
        cand=[o for o in ow if re.sub(r'\W','',o[2].lower())==re.sub(r'\W','',w.lower())]
        if cand: ts=min(cand,key=lambda o:abs((o[0]-a0)-ts))[0]-a0
        rel.append(max(0.0,ts))
    for i in range(1,len(rel)): rel[i]=max(rel[i],rel[i-1]+0.05)
    words[k]=[[round(r,3),round((rel[i+1] if i+1<len(rel) else tgt),3),w] for i,(r,w) in enumerate(zip(rel,sw))]
    lines[k]=txt
    print(k,'speed',round(sp,3),'raw',round(d,2),'tgt',round(tgt,2),'out',round(len(b)/48000,2),flush=True)
json.dump(lines,open('ep/lines.json','w'),indent=1); json.dump(words,open(f'{E}/words.json','w'))
gaps={L[i][0]:round(L[i+1][2]-L[i][3],3) for i in range(len(L)-1)}
json.dump(dict(head=L[0][2],gaps=gaps,tail=round(73.2-L[-1][3],3)),open('ep/timing.json','w'),indent=1)
