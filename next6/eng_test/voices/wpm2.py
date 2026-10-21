import numpy as np, soundfile as sf, json
pre={"s7_char_supertonic_wallM3_bearF2":"s7c","k7_char_wallPuck_bearHeart":"k7","k8_char_wallFenrir_bearBella":"k8"}
rows=json.load(open("analysis.json"))
for r in rows:
    p=pre.get(r['f'],r['f']); tot=0
    for i in range(3):
        x,sr=sf.read(f"raw/{p}_{i}.wav"); x=x if x.ndim==1 else x.mean(1)
        idx=np.where(np.abs(x)>0.02*np.abs(x).max())[0]; tot+=(idx[-1]-idx[0])/sr
    r['wpm_line']=round(22/tot*60); r['speech_s']=round(tot,2)
    print(r['f'],r['wpm_line'],r['wpm'],r['speech_s'])
json.dump(rows,open("analysis.json","w"),indent=1,ensure_ascii=False)
