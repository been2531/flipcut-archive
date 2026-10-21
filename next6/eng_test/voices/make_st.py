import subprocess, os, sys, asyncio, edge_tts
sys.path.insert(0,'.')
from make import norm, concat, R  # reuse helpers (make.py main guarded below)
ST='/workspace/venv-supertonic/bin/supertonic'
L=["Hey! Kick me! Seriously, kick me!","Why would I kick a wall?","Because I'm not concrete. I'm thin board, built to break."]
def st(text,voice,out,speed=1.05):
    subprocess.run(['flock','/tmp/supertonic.lock',ST,'tts',text,'-o',out,'--voice',voice,'--lang','en','--steps','12','--speed',str(speed)],check=True,capture_output=True)
narr=[("s1_supertonic_M1","M1"),("s2_supertonic_M2","M2"),("s3_supertonic_M3","M3"),("s4_supertonic_M4","M4"),("s5_supertonic_M5","M5"),("s6_supertonic_F1","F1")]
for name,v in narr:
    ps=[]
    for i,t in enumerate(L):
        o=f"{R}/{name}_{i}.wav"; st(t,v,o); ps.append(o)
    concat(ps,f"{R}/{name}.wav",0.35); norm(f"{R}/{name}.wav",f"{name}.mp3")
# character combo: wall = M3 fast, bear = F2
ps=[]
for i,(t,v,s) in enumerate([(L[0],"M3",1.2),(L[1],"F2",1.05),(L[2],"M3",1.2)]):
    o=f"{R}/s7c_{i}.wav"; st(t,v,o,s); ps.append(o)
concat(ps,f"{R}/s7_char.wav",0.3); norm(f"{R}/s7_char.wav","s7_char_supertonic_wallM3_bearF2.mp3")
# full demo
order=["1_andrew","2_guy","3_brian","4_christopher","5_roger","6_aria","7_emma","8_char_wallGuy_bearAna","9_char_wallRoger_bearBrianHigh",
       "s1_supertonic_M1","s2_supertonic_M2","s3_supertonic_M3","s4_supertonic_M4","s5_supertonic_M5","s6_supertonic_F1","s7_char_supertonic_wallM3_bearF2"]
words="one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen".split()
async def labels():
    for i in range(len(order)):
        await edge_tts.Communicate(f"Voice {words[i]}.","en-US-JennyNeural").save(f"{R}/label_{i}.mp3")
asyncio.run(labels())
parts=[]
for i,n in enumerate(order): parts+=[f"{R}/label_{i}.mp3",f"{n}.mp3"]
concat(parts,f"{R}/demo.wav",0.6); norm(f"{R}/demo.wav","0_ALL_VOICES_demo.mp3")
