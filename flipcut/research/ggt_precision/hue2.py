import json, base64, numpy as np, cv2
d = json.load(open("../../downloads/ggt_uk_capture.json"))
fr = d["frames"]
keep=[]; last=-1
for t,data in fr:
    if t < last - 0.5: break
    keep.append((t,data)); last=t
print("kept frames:", len(keep), "last t", keep[-1][0])
rows=[]
for t, data in keep:
    b = base64.b64decode(data.split(',',1)[1])
    im = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    h,s,val = hsv[:,:,0].astype(int), hsv[:,:,1].astype(int), hsv[:,:,2].astype(int)
    tot = im.shape[0]*im.shape[1]
    f = lambda c: round(float(c.sum()/tot*100),2)
    rows.append([round(t,2), f(((h<12)|(h>170))&(s>120)&(val>80)), f((h>20)&(h<35)&(s>120)&(val>120)),
                 f((h>95)&(h<115)&(s>110)&(val>80)), f((h>140)&(h<168)&(s>25)&(s<115)&(val>165)), f((s<45)&(val>215))])
json.dump(rows, open("raw/hue_uk.json","w"))
print(f"{'t':>6} {'red':>6} {'yellow':>6} {'blue':>6} {'pink':>6} {'white':>6}")
for r in rows:
    if r[0] <= 16.2: print(f"{r[0]:6.2f} {r[1]:6.2f} {r[2]:6.2f} {r[3]:6.2f} {r[4]:6.2f} {r[5]:6.2f}")
