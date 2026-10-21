import sys,soundfile as sf,numpy as np
a,sr=sf.read(sys.argv[1]); h=int(sr*0.01)
e=np.array([np.sqrt((a[i:i+h]**2).mean()) for i in range(0,len(a)-h,h)])
q=e<0.004; out=[];i=0
while i<len(q):
    if q[i]:
        j=i
        while j<len(q) and q[j]: j+=1
        if (j-i)>=18: out.append((round(i*0.01,2),round(j*0.01,2)))
        i=j
    else: i+=1
print(len(out),out)
