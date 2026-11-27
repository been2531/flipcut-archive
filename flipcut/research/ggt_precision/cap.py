import glob, os, numpy as np
from PIL import Image
fs = sorted(glob.glob('frames/uk720/*.jpg'), key=lambda p: float(p.split('/t')[1][:-4]))
print(f"{'t':>6} {'capY0%':>6} {'capY1%':>6} {'h%':>5} {'px_h':>5} {'x0%':>5} {'x1%':>5} {'capW%':>5}  mid-band")
for f in fs:
    t = float(f.split('/t')[1][:-4])
    a = np.array(Image.open(f).convert('L'))
    H, W = a.shape
    band = a[int(H*0.60):int(H*0.86), int(W*0.10):int(W*0.90)]
    white = (band > 225)
    rowc = white.sum(axis=1)
    th = max(8, int(0.02*W))
    rows = np.where(rowc > th)[0]
    if len(rows):
        # group contiguous
        groups=[]; s=rows[0]; p=rows[0]
        for r in rows[1:]:
            if r-p <= 3: p=r
            else: groups.append((s,p)); s=r; p=r
        groups.append((s,p))
        g = max(groups, key=lambda g: g[1]-g[0])
        y0 = int(H*0.60)+g[0]; y1 = int(H*0.60)+g[1]
        cols = np.where(white[g[0]:g[1]+1].sum(axis=0) > 0)[0]
        x0 = int(W*0.10)+cols.min(); x1 = int(W*0.10)+cols.max()
        print(f"{t:6.1f} {y0/H*100:6.1f} {y1/H*100:6.1f} {(y1-y0+1)/H*100:5.1f} {y1-y0+1:5d} {x0/W*100:5.1f} {x1/W*100:5.1f} {(x1-x0+1)/W*100:5.1f}")
    else:
        print(f"{t:6.1f}    -      -     -     -     -     -     -")
