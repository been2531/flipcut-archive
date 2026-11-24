"""Test similarity registration between consecutive reference thumbnails."""
import json, glob, os, sys
import cv2, numpy as np

CAP = "/workspace/work/ggt_v2/ref_cap"
files = sorted(glob.glob(CAP + "/t*.jpg"))
ts = [float(os.path.basename(f)[1:-4]) for f in files]


def load(i, scale=3):
    im = cv2.imread(files[i], cv2.IMREAD_COLOR)
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    if scale != 1:
        g = cv2.resize(g, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    return im, g


def overlay_mask(im):
    """True where pixel is NOT overlay (valid map)."""
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    s = hsv[..., 1].astype(np.int32); v = hsv[..., 2].astype(np.int32)
    sat = s > 150                      # vivid fills
    bright = v > 225                   # white text / cream
    dark = v < 25
    m = ~(sat | bright | dark)
    m = (m.astype(np.uint8) * 255)
    m = cv2.erode(m, np.ones((5, 5), np.uint8))
    return m


def sift_pair(i, j, ratio=0.75):
    imi, gi = load(i); imj, gj = load(j)
    mi = overlay_mask(imi); mj = overlay_mask(imj)
    # same mask size as scaled gray
    k = gi.shape[1] // imi.shape[1]
    mi = cv2.resize(mi, (gi.shape[1], gi.shape[0]), interpolation=cv2.INTER_NEAREST)
    mj = cv2.resize(mj, (gj.shape[1], gj.shape[0]), interpolation=cv2.INTER_NEAREST)
    sift = cv2.SIFT_create(nfeatures=3000, contrastThreshold=0.01, edgeThreshold=12)
    ki, di = sift.detectAndCompute(gi, mi)
    kj, dj = sift.detectAndCompute(gj, mj)
    if di is None or dj is None or len(ki) < 10 or len(kj) < 10:
        return None
    bf = cv2.BFMatcher()
    mm = bf.knnMatch(di, dj, k=2)
    good = [m for m, n in (x for x in mm if len(x) == 2) if m.distance < ratio * n.distance]
    if len(good) < 12:
        return dict(ok=False, n_pts=len(good), n_k=(len(ki), len(kj)))
    pi = np.float32([ki[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
    pj = np.float32([kj[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
    M, inl = cv2.estimateAffinePartial2D(pi, pj, method=cv2.RANSAC,
                                         ransacReprojThreshold=2.0,
                                         maxIters=5000, confidence=0.995)
    if M is None:
        return dict(ok=False, n_pts=len(good))
    inl = inl.ravel().astype(bool)
    a, b = M[0, 0], M[0, 1]
    s = float(np.hypot(a, b))
    rot = float(np.degrees(np.arctan2(b, a)))
    tx, ty = float(M[0, 2]), float(M[1, 2])
    # residual
    pr = cv2.transform(pi, M).reshape(-1, 2)
    res = np.linalg.norm(pr - pj.reshape(-1, 2), axis=1)[inl]
    return dict(ok=True, n_pts=len(good), inliers=int(inl.sum()),
                s=s, rot=rot, tx=tx / k, ty=ty / k,
                med_res=float(np.median(res)) if res.size else None,
                n_k=(len(ki), len(kj)))


if __name__ == "__main__":
    n = len(files)
    for i in range(0, n - 1):
        if ts[i + 1] - ts[i] > 0.6 and i > 40:
            continue
        r = sift_pair(i, i + 1)
        if r is None:
            print(f"{ts[i]:6.2f}->{ts[i+1]:6.2f} FAIL-none")
            continue
        if not r["ok"]:
            print(f"{ts[i]:6.2f}->{ts[i+1]:6.2f} no-fit pts={r['n_pts']}")
            continue
        print(f"{ts[i]:6.2f}->{ts[i+1]:6.2f} s={r['s']:.4f} rot={r['rot']:+.2f} "
              f"t=({r['tx']:+.2f},{r['ty']:+.2f}) inl={r['inliers']}/{r['n_pts']} "
              f"res={r['med_res']:.2f} k={r['n_k']}")
