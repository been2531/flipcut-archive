import sys, cv2, numpy as np
sys.path.insert(0, '/workspace/work/ggt_v2/refcam')
import fit3

def dbg(pa, pb, name):
    A = fit3.prep(pa); B = fit3.prep(pb)
    va = A['wgt'].mean(); vb = B['wgt'].mean()
    print(name, 'valid frac', round(va,3), round(vb,3), 'mag mean', round(float(A['mag'].mean()),2), round(float(B['mag'].mean()),2))
    r = fit3.fit_pair(pa, pb)
    print(' fit', r)
    H,W = A['mag'].shape
    cx, cy = W/2, H/2
    s,tx,ty = r['s'], r['tx'], r['ty']
    M = np.array([[s,0,(1-s)*cx+tx],[0,s,(1-s)*cy+ty]], np.float32)
    warp = cv2.warpAffine(A['mag'], M, (W,H))
    rows = []
    for img in (A['mag'], B['mag'], np.abs(warp-B['mag']), warp):
        v = np.clip(img, 0, 3)/3*255
        rows.append(cv2.resize(v.astype(np.uint8), (W//2, H//2)))
    stack = np.hstack(rows)
    cv2.imwrite(f'/workspace/work/ggt_v2/refcam/dbg_{name}.png', stack)
    print(' wrote dbg', name)

dbg('/workspace/work/ggt_v2/ref_stills/t07.00.jpg', '/workspace/work/ggt_v2/ref_stills/t08.00.jpg', '0708')
dbg('/workspace/work/ggt_v2/ref_stills/t08.00.jpg', '/workspace/work/ggt_v2/ref_stills/t09.00.jpg', '0809')
