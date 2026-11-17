import sys,subprocess,supertonic
voice,text,out=sys.argv[1:4]
tts=supertonic.TTS(model="supertonic-3");st=tts.get_voice_style(voice)
w,_=tts.synthesize(text,voice_style=st,total_steps=10,speed=1.0,lang="ko",silence_duration=0.0)
tts.save_audio(w,out+'.raw.wav')
subprocess.run(["ffmpeg","-v","error","-y","-i",out+'.raw.wav',"-ar","48000","-ac","1","-af","silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,apad=pad_dur=0.080",out],check=True)
print(out,float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",out],capture_output=True,text=True).stdout))
