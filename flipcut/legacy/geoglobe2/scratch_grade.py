import sys; sys.path.insert(0, '/workspace/work/geoglobe2')
import numpy as np, cv2
from PIL import Image

SRC = '/workspace/work/geoglobe2/assets/na_patch.jpg'
im = np.asarray(Image.open(SRC).convert('RGB'), dtype=np.float32) / 255.0
h, w = im.shape[:2]
x0 = int((-125 + 135) / 80 * w); x1 = int((-70 + 135) / 80 * w)
y0 = int((62 - 58) / 37 * h); y1 = int((62 - 30) / 37 * h)
crop = im[y0:y1, x0:x1].copy()


def lum(x):
    return x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722


def shoulder(x, k=0.6):
    return x / (1 + np.maximum(x - 0.55, 0) * k)


def sat(x, s):
    l = lum(x)[..., None]
    return np.clip(l + (x - l) * s, 0, 1)


def water_mask(y):
    return np.clip((y[..., 2] - np.maximum(y[..., 0], y[..., 1]) * 1.08) * 5, 0, 1)


def base(x, exposure=0.9, contrast=1.08, s=0.9):
    y = x * exposure
    y = shoulder(y)
    y = np.clip((y - 0.35) * contrast + 0.35, 0, 1)
    y = sat(y, s)
    return y


def ocean(y, strength, target):
    wm = water_mask(y)
    t = np.array(target, np.float32)
    return y * (1 - strength * wm[..., None]) + t * strength * wm[..., None]


def v1(x):
    y = base(x, 0.9, 1.08, 0.9)
    return ocean(y, 0.6, (0.02, 0.045, 0.075))


def v2(x):
    y = base(x, 0.82, 1.12, 0.82)
    y = ocean(y, 0.85, (0.008, 0.028, 0.055))
    L = lum(y)[..., None]
    y = y + np.array([-0.01, 0.012, 0.03], np.float32) * (1 - L)
    return np.clip(y, 0, 1)


def v3(x):
    y = base(x, 0.7, 1.2, 1.0)
    y = ocean(y, 0.9, (0.01, 0.04, 0.09))
    L = lum(y)[..., None]
    y = y * (0.55 + 0.85 * L)                     # lift contrast around mid
    y = y + np.array([0.0, 0.02, 0.05], np.float32) * (1 - L)
    return np.clip(y, 0, 1)


def v4(x):
    y = base(x, 0.85, 1.15, 0.4)
    y = ocean(y, 0.8, (0.01, 0.035, 0.06))
    L = lum(y)[..., None]
    y = y + np.array([-0.005, 0.015, 0.04], np.float32) * (1 - L)
    return np.clip(y, 0, 1)


outs = []
for f in (v1, v2, v3, v4):
    y = f(crop)
    outs.append(cv2.resize((y * 255).astype(np.uint8)[..., ::-1], (390, 700)))
sheet = np.hstack(outs)
cv2.imwrite('/workspace/work/geoglobe2/out/grade_test2.png', sheet)
print('ok', sheet.shape)
