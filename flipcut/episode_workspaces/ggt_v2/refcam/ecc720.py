"""ECC-based similarity registration on 720p reference stills (overlay-masked, inpainted)."""
import glob, os, sys
import cv2, numpy as np

STILLS = "/workspace/work/ggt_v2/ref_stills"


def prep(path, work=480):
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    h, w = im.shape[:2]
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    s, v = hsv[..., 1].astype(int), hsv[..., 2].astype(int)
    ov = ((s > 140) | (v > 230) | (v < 30)).astype(np.uint8)
    ov = cv2.dilate(ov, np.ones((9, 9), np.uint8))
    g = cv2.inpaint(g, ov * 255, 5, cv2.INPAINT_TELEA)
    g = cv2.resize(g, (int(w * work / h), work), interpolation=cv2.INTER_AREA)
    g = cv2.GaussianBlur(g, (0, 0), 1.6).astype(np.float32) / 255.0
    return g


def ecc(a, b, warp_mode=cv2.MOTION_AFFINE, iters=400, eps=1e-7):
    W = np.eye(2, 3, dtype=np.float32)
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, iters, eps)
    try:
        cc, W = cv2.findTransformECC(b, a, W, warp_mode, crit, None, 5)
    except cv2.error as e:
        return None
    M = W.copy()
    return M, cc


def dec(M):
    a, b = M[0, 0], M[0, 1]
    c, d = M[1, 0], M[1, 1]
    sx = np.hypot(a, c); sy = np.hypot(b, d)
    rot = np.degrees(np.arctan2(c, a))
    shear = np.degrees(np.arctan2(-b, d)) if False else (b + c) / 2
    return sx, sy, rot, shear, M[0, 2], M[1, 2]


if __name__ == "__main__":
    fs = sorted(glob.glob(STILLS + "/*.jpg"))
    ts = [float(os.path.basename(f)[1:-4]) for f in fs]
    for i in range(len(fs) - 1):
        if ts[i + 1] - ts[i] > 3.2:
            continue
        ga, gb = prep(fs[i]), prep(fs[i + 1])
        r = ecc(ga, gb)
        if r is None:
            print(f"{ts[i]:6.2f}->{ts[i+1]:6.2f} FAIL"); continue
        M, cc = r
        sx, sy, rot, sh, tx, ty = dec(M)
        print(f"{ts[i]:6.2f}->{ts[i+1]:6.2f} cc={cc:.4f} s=({sx:.4f},{sy:.4f}) "
              f"rot={rot:+.2f} sh={sh:+.4f} t=({tx:+.2f},{ty:+.2f})")
