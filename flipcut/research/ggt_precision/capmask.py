import json, base64, numpy as np, cv2
d=json.load(open("../../downloads/ggt_uk_capture.json"))
fr=[]; last=-1
for t,data in d["frames"]:
    if t < last-0.5: break
    fr.append((t,data)); last=t
def load(data):
    b=base64.b64decode(data.split(',',1)[1])
    im=cv2.imdecode(np.frombuffer(b,np.uint8), cv2.IMREAD_GRAYSCALE).astype(np.int16)
    return (im>195).astype(np.uint8)
prev=None; rows=[]
for t,data in fr:
    m=load(data)
    if prev is not None:
        band=m[int(m.shape[0]*0.66):int(m.shape[0]*0.80)]
        pb=prev[int(m.shape[0]*0.66):int(m.shape[0]*0.80)]
        xor=int(np.logical_xor(band,pb).sum())
        rows.append((round(t,2), xor, int(band.sum())))
    prev=m
print("median xor", np.median([r[1] for r in rows]))
for t,x,tot in rows[:200]:
    if t<=16.5: print(f"t={t:5.2f} xor={x:5d} brightpx={tot:5d}")
