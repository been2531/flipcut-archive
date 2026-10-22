"""sharp_seam.py new.mp4 old.mp4 -> qc/sharp_seam.json: per-second sharpness (Laplacian RMS on luma at 1080x1920, map area y 8-66%),
and the loop seam (mean abs diff first vs last frame, and last-2 vs last-1 for scale)."""
import sys,subprocess,json,numpy as np
def frames(p,fps=1):
    raw=subprocess.run(['ffmpeg','-v','error','-i',p,'-vf',f'fps={fps}','-f','rawvideo','-pix_fmt','gray','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(-1,1920,1080).astype(np.float32)
def lap(g):
    g=g[150:1270]; l=4*g[1:-1,1:-1]-g[:-2,1:-1]-g[2:,1:-1]-g[1:-1,:-2]-g[1:-1,2:]; return float(np.sqrt((l**2).mean()))
def allf(p):
    raw=subprocess.run(['ffmpeg','-v','error','-i',p,'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(-1,1920,1080,3).astype(np.float32)
out={}
for k,p in (("new",sys.argv[1]),("clean2",sys.argv[2])):
    s=[round(lap(f),2) for f in frames(p)]; out[k]=dict(per_sec=s,median=round(float(np.median(s)),2),min=min(s))
def fr_at(p,idx):
    raw=subprocess.run(['ffmpeg','-v','error','-i',p,'-vf',f"select='eq(n\\,{idx})'",'-vsync','0','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(1920,1080,3).astype(np.float32)
n=int(subprocess.run(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=nb_read_frames','-of','csv=p=0',sys.argv[1]],capture_output=True,text=True).stdout.strip())
f0,fl,fl1=fr_at(sys.argv[1],0),fr_at(sys.argv[1],n-1),fr_at(sys.argv[1],n-2); f1=fr_at(sys.argv[1],1)
out["seam"]=dict(first_vs_last=round(float(np.abs(f0-fl).mean()),2),last2_vs_last=round(float(np.abs(fl1-fl).mean()),2),first_vs_second=round(float(np.abs(f0-f1).mean()),2),nframes=n)
json.dump(out,open("qc/sharp_seam.json","w"),indent=0); print(json.dumps({k:(v if k=="seam" else {"median":v["median"],"min":v["min"]}) for k,v in out.items()}))
