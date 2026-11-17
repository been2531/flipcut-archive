import sys,subprocess; sys.path.insert(0,"/workspace/xshorts"); import say as S, supertonic
tts=supertonic.TTS(model="supertonic-3"); st=tts.get_voice_style("M1")
for i,t in [(9,"주식 수, 꼭 같이 보세요"),(10,"10년 뒤에도 [[CUDA]]가 지켜 줄까요?")]:
    w,_=tts.synthesize(S.say(t),voice_style=st,total_steps=10,speed=1.0,lang="ko",silence_duration=0.0); r=f"ep02/a/raw{i:02d}.wav"; tts.save_audio(w,r)
    subprocess.run(["ffmpeg","-v","error","-y","-i",r,"-ar","48000","-ac","1","-af","silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse",f"ep02/a/v{i:02d}.wav"],check=True); print(S.say(t))
