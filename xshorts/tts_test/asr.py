from faster_whisper import WhisperModel; import glob,json,subprocess,numpy as np
m=WhisperModel("medium",compute_type="int8",cpu_threads=8); R={}
for f in sorted(glob.glob("*.wav")):
    a=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",f,"-f","s16le","-ac","1","-ar","16000","-"],capture_output=True).stdout,np.int16).astype(np.float32)/32768
    s,_=m.transcribe(np.pad(a,(8000,16000)),language="ko",beam_size=5,condition_on_previous_text=False,temperature=0); R[f]="".join(x.text for x in s).strip()
json.dump(R,open("asr.json","w"),ensure_ascii=False,indent=1)
