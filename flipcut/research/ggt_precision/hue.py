import json, base64, numpy as np, cv2
d = json.load(open("../../downloads/ggt_uk_capture.json"))
rows=[]
for t, data in d["frames"]:
    b = base64.b64decode(data.split(',',1)[1])
    im = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    h,s,val = hsv[:,:,0].astype(int), hsv[:,:,1].astype(int), hsv[:,:,2].astype(int)
    tot = im.shape[0]*im.shape[1]
    def frac(cond): return round(float((cond).sum()/tot*100),2)
    rows.append((round(t,2),
        frac((h<12)|(h>170) & (s>120)&(val>80)),      # red
        frac((h>20)&(h<35)&(s>120)&(val>120)),        # yellow
        frac((h>95)&(h<115)&(s>110)&(val>80)),        # blue
        frac((h>140)&(h<165)&(s>30)&(s<110)&(val>170)),# pink/magenta pale
        frac((s<40)&(val>215)),                        # white
        frac((h>30)&(h<60)&(s>60)&(val>60)),           # olive land
    ))
json.dump(rows, open("raw/hue_uk.json","w"))
print(f"{'t':>6} {'red':>6} {'yel':>6} {'blue':>6} {'pink':>6} {'white':>6} {'olive':>6}")
for r in rows[:160:2]:
    if r[0] <= 20: print(f"{r[0]:6.2f} {r[1]:6.2f} {r[2]:6.2f} {r[3]:6.2f} {r[4]:6.2f} {r[5]:6.2f} {r[6]:6.2f}")
