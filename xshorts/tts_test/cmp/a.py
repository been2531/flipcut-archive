import sys; sys.path.insert(0,"/workspace/xshorts"); import say as S, supertonic
L=["AI 1등인데 주식 수는 줄었어요","1년 동안 0.8% 줄었어요","번 돈으로 주식을 사들였어요"]
tts=supertonic.TTS(model="supertonic-3"); st=tts.get_voice_style("M1")
for i,t in enumerate(L):
    w,_=tts.synthesize(S.say(t),voice_style=st,total_steps=10,speed=1.0,lang="ko",silence_duration=0.0); tts.save_audio(w,f"cmp/a{i}.wav"); print(S.say(t))
