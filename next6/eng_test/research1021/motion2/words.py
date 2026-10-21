import sys,json,subprocess,numpy as np
from faster_whisper import WhisperModel
m=WhisperModel("medium.en",device="cpu",compute_type="int8",cpu_threads=4)
R='/workspace/next6/eng_test/research1021/ggt_top'
for v in sys.argv[1:]:
    p=f'{R}/{v}/ref.mp4' if not v.startswith('ref_') else f'/workspace/next6/eng_test/research1021/{v}/ref.mp4'
    a=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",p,"-f","f32le","-ac","1","-ar","16000","-"],capture_output=True).stdout,np.float32)
    segs,_=m.transcribe(a,word_timestamps=True,language="en",beam_size=5,condition_on_previous_text=False)
    W=[[round(x.start,3),round(x.end,3),x.word.strip()] for s in segs for x in s.words]
    json.dump(W,open(f'words_{v}.json','w')); print(v,len(W),flush=True)
