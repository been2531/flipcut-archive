import json, base64, numpy as np, cv2
d=json.load(open("../../downloads/ggt_uk_capture.json"))
fr=[]; last=-1
for t,data in d["frames"]:
    if t < last-0.5: break
    fr.append((t,data)); last=t
def load(data):
    b=base64.b64decode(data.split(',',1)[1])
    return cv2.imdecode(np.frombuffer(b,np.uint8), cv2.IMREAD_GRAYSCALE).astype(np.float32)
prev=None; rows=[]
for t,data in fr:
    im=load(data); H,W=im.shape
    band=im[int(H*0.66):int(H*0.80), :]
    map_=im[int(H*0.10):int(H*0.60), :]
    if prev is not None:
        rows.append((round(t,2), round(float(np.abs(band-prev[0]).mean()),2), round(float(np.abs(map_-prev[1]).mean()),2)))
    prev=(band,map_)
print(f"{'t':>6} {'captiondiff':>11} {'mapdiff':>8}")
prevv=0
for t,c,m in rows:
    if t>20: break
    if c > 4.5 or m > 6: print(f"{t:6.2f} {c:11.2f} {m:8.2f}  {'CAP' if c>4.5 else ''}{'MAP' if m>6 else ''}")
