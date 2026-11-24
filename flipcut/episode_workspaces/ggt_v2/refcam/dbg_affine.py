import sys, cv2, numpy as np
sys.path.insert(0, '/workspace/work/ggt_v2/refcam')
import fit3
from scipy.optimize import minimize

def corr_cost(A, B):
    H, W = A['mag'].shape
    gB, wB = B['mag'], B['wgt']
    def cost(p):
        M = np.array(p, np.float32).reshape(2, 3)
        gA = cv2.warpAffine(A['mag'], M, (W, H), flags=cv2.INTER_LINEAR)
        wA = cv2.warpAffine(A['wgt'], M, (W, H), flags=cv2.INTER_NEAREST)
        w = wA * wB
        sw = w.sum()
        if sw < 0.05*W*H: return 1.0
        mA = (gA*w).sum()/sw; mB = (gB*w).sum()/sw
        da = gA-mA; db = gB-mB
        va = (da*da*w).sum(); vb = (db*db*w).sum()
        if va < 1e-6 or vb < 1e-6: return 1.0
        return float(1.0 - (da*db*w).sum()/np.sqrt(va*vb))
    return cost

pa, pb = '/workspace/work/ggt_v2/ref_stills/t08.00.jpg', '/workspace/work/ggt_v2/ref_stills/t09.00.jpg'
A = fit3.prep(pa); B = fit3.prep(pb)
cost = corr_cost(A, B)
H, W = A['mag'].shape
cx, cy = W/2, H/2

def sim_to_affine(s, tx, ty):
    return [s, 0, (1-s)*cx+tx, 0, s, (1-s)*cy+ty]

# similarity with many starts
best = None
for s in (0.98, 0.995, 1.0, 1.005, 1.02):
    for tx in (-30, -10, 0, 10, 30):
        for ty in (-30, -10, 0, 10, 30):
            p0 = sim_to_affine(s, tx, ty)
            r = minimize(cost, np.array(p0, float), method='Powell',
                         options=dict(xtol=1e-4, ftol=1e-8, maxiter=6000))
            if best is None or r.fun < best.fun: best = r
print('SIM best', round(best.fun,4), np.round(best.x,3), 'n_eval', best.nfev)

# affine refine from best
def affine_to_p(p):
    return np.array(p, float)
M0 = np.array(best.x, float).reshape(2,3)
pa0 = M0.ravel()
bestA = None
for p0 in (pa0,):
    r = minimize(cost, p0, method='Powell', options=dict(xtol=1e-5, ftol=1e-9, maxiter=20000))
    bestA = r
print('AFFINE best', round(bestA.fun,4), np.round(bestA.x.reshape(2,3),4), 'n_eval', bestA.nfev)

# ECC affine for comparison
ga = (A['mag']*255).astype(np.uint8); gb=(B['mag']*255).astype(np.uint8)
W0 = np.eye(2,3,dtype=np.float32)
try:
    cc, Wm = cv2.findTransformECC(gb, ga, W0, cv2.MOTION_AFFINE,
        (cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT, 500, 1e-7), None, 5)
    print('ECC cc', round(cc,4), np.round(Wm,4))
except Exception as e:
    print('ECC fail', e)
