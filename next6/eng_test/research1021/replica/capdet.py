import subprocess,numpy as np,json
W,H=360,640
raw=subprocess.run(['ffmpeg','-v','error','-i','orig.mp4','-vf','crop=360:50:0:430','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout
V=np.frombuffer(raw,np.uint8).reshape(-1,50,360,3).astype(int)
m=(V.min(-1)>200)&((V.max(-1)-V.min(-1))<40)
ev=[];on=[]
for i in range(1,len(m)):
    a,b=m[i-1],m[i]; u=(a|b).sum(); x=(a^b).sum()
    if u>30 and x/u>0.5: ev.append(round(i/30,3))
cnt=m.sum((1,2)); 
# collapse events closer than 0.1s
out=[]
for e in ev:
    if not out or e-out[-1]>0.12: out.append(e)
print(len(out)); print(out)
json.dump(dict(changes=out,count=cnt.tolist()),open('capdet.json','w'))
