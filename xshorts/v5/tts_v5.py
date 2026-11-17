import sys,json,subprocess; sys.path.insert(0,"/workspace/xshorts"); import say as SAY, supertonic
subs=json.load(open("/workspace/xshorts/work/ep02/subs.json"))
tts=supertonic.TTS(model="supertonic-3"); st=tts.get_voice_style("M1")
for i,s in enumerate(subs[:11]):
    w,_=tts.synthesize(SAY.say(s["text"]),voice_style=st,total_steps=10,speed=1.0,lang="ko",silence_duration=0.0)
    raw=f"/workspace/xshorts/v5/ep02/a/raw{i:02d}.wav"; tts.save_audio(w,raw)
    subprocess.run(["ffmpeg","-v","error","-y","-i",raw,"-ar","48000","-ac","1","-af","silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse",f"/workspace/xshorts/v5/ep02/a/v{i:02d}.wav"],check=True)
    print(i,SAY.say(s["text"]))
