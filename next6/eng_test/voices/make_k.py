import soundfile as sf, subprocess, sys
sys.path.insert(0,'.')
from make import norm, concat, R
from kokoro_onnx import Kokoro
k=Kokoro('/home/box/.cache/kokoro/kokoro-v1.0.onnx','/home/box/.cache/kokoro/voices-v1.0.bin')
print(sorted(k.get_voices()))
L=["Hey! Kick me! Seriously, kick me!","Why would I kick a wall?","Because I'm not concrete. I'm thin board, built to break."]
def say(t,v,out,speed=1.0):
    lang='en-gb' if v[0]=='b' else 'en-us'
    a,sr=k.create(t,voice=v,speed=speed,lang=lang); sf.write(out,a,sr)
narr=[("k1_am_michael","am_michael"),("k2_am_adam","am_adam"),("k3_am_fenrir","am_fenrir"),("k4_am_puck","am_puck"),("k5_bm_george","bm_george"),("k6_bm_lewis","bm_lewis")]
for n,v in narr:
    ps=[]
    for i,t in enumerate(L): o=f"{R}/{n}_{i}.wav"; say(t,v,o); ps.append(o)
    concat(ps,f"{R}/{n}.wav",0.35); norm(f"{R}/{n}.wav",f"{n}.mp3")
ps=[]
for i,(t,v,s) in enumerate([(L[0],"am_puck",1.15),(L[1],"af_heart",1.0),(L[2],"am_puck",1.15)]):
    o=f"{R}/k7_{i}.wav"; say(t,v,o,s); ps.append(o)
concat(ps,f"{R}/k7.wav",0.3); norm(f"{R}/k7.wav","k7_char_wallPuck_bearHeart.mp3")
ps=[]
for i,(t,v,s) in enumerate([(L[0],"am_fenrir",1.15),(L[1],"af_bella",1.05),(L[2],"am_fenrir",1.15)]):
    o=f"{R}/k8_{i}.wav"; say(t,v,o,s); ps.append(o)
concat(ps,f"{R}/k8.wav",0.3); norm(f"{R}/k8.wav","k8_char_wallFenrir_bearBella.mp3")
# kokoro-only demo with kokoro labels
parts=[]
names=[n for n,_ in narr]+["k7_char_wallPuck_bearHeart","k8_char_wallFenrir_bearBella"]
words="one two three four five six seven eight".split()
for i,n in enumerate(names):
    lab=f"{R}/klabel_{i}.wav"; say(f"Kokoro voice {words[i]}.","af_heart",lab); parts+=[lab,f"{n}.mp3"]
concat(parts,f"{R}/kdemo.wav",0.6); norm(f"{R}/kdemo.wav","k0_KOKORO_demo.mp3")
