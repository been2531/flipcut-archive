import json, base64, sys, numpy as np, cv2, io
from PIL import Image
name = sys.argv[1]
d = json.load(open(f"../../downloads/ggt_{name}_capture.json"))
frames = d["frames"]
imgs = []
for t, data in frames:
    b = base64.b64decode(data.split(',',1)[1])
    im = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_GRAYSCALE)
    imgs.append((t, im))
print(f"{name}: {len(imgs)} frames {imgs[0][1].shape}")
orb = cv2.ORB_create(1500)
prev = None
rows = []
for t, im in imgs:
    kp, des = orb.detectAndCompute(im, None)
    if prev is not None and des is not None and prev[2] is not None and len(kp) > 20:
        bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        m = bf.match(prev[2], des)
        if len(m) >= 12:
            src = np.float32([prev[1][x.queryIdx].pt for x in m]).reshape(-1,1,2)
            dst = np.float32([kp[x.trainIdx].pt for x in m]).reshape(-1,1,2)
            M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=2.5)
            if M is not None:
                s = float(np.sqrt(M[0,0]**2 + M[0,1]**2))
                rot = float(np.degrees(np.arctan2(M[1,0], M[0,0])))
                dx, dy = float(M[0,2]), float(M[1,2])
                n = int(inl.sum())
                rows.append((round(t,2), round(t-prev[0],3), round(s,4), round(rot,2), round(dx,1), round(dy,1), n))
    prev = (t, kp, des)
json.dump(rows, open(f"raw/motion_{name}.json","w"))
print("pairs", len(rows))
for r in rows[:40]: print(r)
