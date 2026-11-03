"""stills.py mp4 -> list time ranges where the frame is 'static' (qc.py metric: 6 fps, 45x80 luma mean abs diff < 0.8)"""
import sys,subprocess,numpy as np
f=sys.argv[1]; W,H,FPS=45,80,6
tmp=f"/workspace/lean_main/next6/eng_test/geo_template/_scratch/st_{abs(hash(f))%9999}.mp4"
subprocess.run(["ffmpeg","-v","error","-y","-i",f,"-vf","scale=360:640","-c:v","libx264","-b:v","450k","-an",tmp],check=True)
raw=subprocess.run(['ffmpeg','-v','error','-i',tmp,'-vf',f'fps={FPS},scale={W}:{H},format=gray','-f','rawvideo','-'],capture_output=True).stdout
a=np.frombuffer(raw,np.uint8).reshape(-1,H,W).astype(float); d=np.abs(np.diff(a,axis=0)).mean(axis=(1,2))
print("still frac",round(float((d<0.8).mean()),3))
print(" ".join(f"{(i+1)/FPS:.1f}({v:.2f})" for i,v in enumerate(d) if v<0.8))
