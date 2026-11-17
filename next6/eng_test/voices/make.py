import asyncio, edge_tts, subprocess, json, os
R='raw'
NARR="Hey! Kick me! Seriously, kick me! ... Why would I kick a wall? ... Because I'm not concrete. I'm thin board, built to break."
# narrator samples: one voice reads A1 opening (all lines) - lets user judge the voice
narr=[("1_andrew","en-US-AndrewMultilingualNeural","+0%","+0Hz"),
      ("2_guy","en-US-GuyNeural","+5%","+0Hz"),
      ("3_brian","en-US-BrianMultilingualNeural","+0%","+0Hz"),
      ("4_christopher","en-US-ChristopherNeural","+0%","+0Hz"),
      ("5_roger","en-US-RogerNeural","+0%","+0Hz"),
      ("6_aria","en-US-AriaNeural","+0%","+0Hz"),
      ("7_emma","en-US-EmmaMultilingualNeural","+0%","+0Hz")]
# character combos: (name, [(voice,rate,pitch,text),...])
chars=[("8_char_wallGuy_bearAna",[("en-US-GuyNeural","+12%","+6Hz","Hey! Kick me! Seriously, kick me!"),
                                  ("en-US-AnaNeural","+0%","+0Hz","Why would I kick a wall?!"),
                                  ("en-US-GuyNeural","+12%","+6Hz","Because I'm not concrete. I'm thin board, built to break.")]),
       ("9_char_wallRoger_bearBrianHigh",[("en-US-RogerNeural","+15%","+10Hz","Hey! Kick me! Seriously, kick me!"),
                                  ("en-US-BrianNeural","+5%","+25Hz","Why would I kick a wall?!"),
                                  ("en-US-RogerNeural","+15%","+10Hz","Because I'm not concrete. I'm thin board, built to break.")])]
async def tts(text,v,rate,pitch,out):
    await edge_tts.Communicate(text,v,rate=rate,pitch=pitch).save(out)
def sh(*a): return subprocess.run(a,capture_output=True,text=True,check=True)
def norm(inp,out):
    r=subprocess.run(["ffmpeg","-hide_banner","-i",inp,"-af","loudnorm=I=-17:TP=-2.0:LRA=11:print_format=json","-f","null","-"],capture_output=True,text=True).stderr
    m=json.loads(r[r.rfind("{"):r.rfind("}")+1])
    af=f"loudnorm=I=-17:TP=-2.0:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    sh("ffmpeg","-y","-hide_banner","-i",inp,"-af",af+",aresample=48000","-ar","48000","-ac","1","-b:a","192k",out)
def concat(parts,out,gap=0.35):
    sil=f"{R}/sil.wav"; sh("ffmpeg","-y","-f","lavfi","-i",f"anullsrc=r=48000:cl=mono","-t",str(gap),sil)
    lst=f"{R}/{os.path.basename(out)}.txt"
    with open(lst,"w") as f:
        for i,p in enumerate(parts):
            w=f"{R}/{os.path.basename(out)}_{i}.wav"; sh("ffmpeg","-y","-i",p,"-ar","48000","-ac","1",w)
            f.write(f"file '{os.path.abspath(w)}'\nfile '{os.path.abspath(sil)}'\n")
    sh("ffmpeg","-y","-f","concat","-safe","0","-i",lst,"-ar","48000","-ac","1",out)
async def main():
    labels=[]
    for name,v,r,p in narr:
        await tts(NARR,v,r,p,f"{R}/{name}.mp3"); norm(f"{R}/{name}.mp3",f"{name}.mp3")
    for name,lines in chars:
        ps=[]
        for i,(v,r,p,t) in enumerate(lines):
            o=f"{R}/{name}_{i}.mp3"; await tts(t,v,r,p,o); ps.append(o)
        concat(ps,f"{R}/{name}.wav",0.3); norm(f"{R}/{name}.wav",f"{name}.mp3")
    words=["one","two","three","four","five","six","seven","eight","nine"]
    allnames=[n[0] for n in narr]+[c[0] for c in chars]
    parts=[]
    for i,n in enumerate(allnames):
        lab=f"{R}/label_{i}.mp3"; await tts(f"Voice {words[i]}.","en-US-JennyNeural","+0%","+0Hz",lab)
        parts+= [lab, f"{n}.mp3"]
    concat(parts,f"{R}/demo.wav",0.6); norm(f"{R}/demo.wav","0_ALL_VOICES_demo.mp3")
if __name__=="__main__": asyncio.run(main())
