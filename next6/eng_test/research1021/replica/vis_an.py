import subprocess,numpy as np,json
W,H=90,160
raw=subprocess.run(['ffmpeg','-v','error','-i','orig.mp4','-vf',f'scale={W}:{H}','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
V=np.frombuffer(raw,np.uint8).reshape(-1,H,W,3).astype(np.float32)
d=np.abs(np.diff(V,axis=0)).mean((1,2,3)); np.save('vis_diff.npy',d)
ev=[];
for i in range(1,len(d)-1):
    loc=np.median(d[max(0,i-8):i+8])
    if d[i]>max(2.0,2.2*loc) and d[i]>=d[i-1] and d[i]>=d[i+1]: ev.append((round((i+1)/30,2),round(float(d[i]),1)))
held=float((d<0.4).mean())
print('frames',len(V),'held',round(held,3),'events',len(ev)); print(ev)
json.dump({'events':ev,'held':held,'mean_by_s':[round(float(d[int(s*30):int(s*30)+30].mean()),2) for s in range(int(len(d)/30)+1)]},open('vis_an.json','w'))
