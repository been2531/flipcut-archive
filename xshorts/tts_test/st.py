import supertonic,sys
tts=supertonic.TTS(model="supertonic-3")
L=["에이아이 일등 엔비디아, 그런데 주식 수는 일 년 동안 오히려 줄었어요.","보통 성장주는 주식을 새로 찍어서 기존 주주 몫이 희석되는데, 엔비디아는 번 돈으로 자사주를 사들였어요."]
for v in ["M1","M2","M3","M4","M5","F1","F2"]:
    st=tts.get_voice_style(v)
    for i,t in enumerate(L,1):
        w,_=tts.synthesize(t,voice_style=st,total_steps=20,speed=1.1,lang="ko",silence_duration=0.0); tts.save_audio(w,f"st_{v}_{i}.wav")
