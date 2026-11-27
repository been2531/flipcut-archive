import json, sys, numpy as np
from scipy import signal as sg

path = sys.argv[1]; name = sys.argv[2]
pcm = np.fromfile(path, dtype=np.int16).astype(np.float32)/32768.0
sr = 16000
hop = 160  # 10 ms
nfft = 1024
f, t, Z = sg.stft(pcm, fs=sr, nperseg=nfft, noverlap=nfft-hop, window='hann', boundary=None)
mag = np.abs(Z)
# per-frame RMS from time domain
n = len(pcm)//hop
rms = np.array([np.sqrt(np.mean(pcm[i*hop:(i+1)*hop]**2)+1e-12) for i in range(n)])
db = 20*np.log10(rms+1e-9)
m = min(len(db), mag.shape[1])
db = db[:m]; mag = mag[:, :m]; t = t[:m]
# band energies
def band(lo, hi):
    idx = (f >= lo) & (f < hi)
    return np.sqrt(np.mean(mag[idx]**2, axis=0))
e_low = band(20, 150); e_mid = band(300, 3000); e_high = band(4000, 8000)
# spectral flux for onsets
S = mag / (np.sum(mag, axis=0)+1e-9)
flux = np.sqrt(np.sum(np.diff(S, axis=1)**2, axis=0))
flux = np.concatenate([[0], flux])
# smooth
k = np.ones(3)/3
flux_s = np.convolve(flux, k, mode='same')
peaks, props = sg.find_peaks(flux_s, height=np.percentile(flux_s, 97), distance=8)
# onset times and heights
onsets = [(round(float(t[p]),2), round(float(flux_s[p]),4)) for p in peaks]
# silence = below adaptive threshold
thr = np.percentile(db, 8) + 3
sil = db < max(-45, thr)
# runs of silence
runs=[]; i=0
while i < len(sil):
    if sil[i]:
        j=i
        while j < len(sil) and sil[j]: j+=1
        if (j-i)*0.01 >= 0.12: runs.append((round(i*0.01,2), round((j-i)*0.01,2)))
        i=j
    else: i+=1
# background noise floor (quietest 5%)
floor = float(np.percentile(db, 5))
res = {
 "name": name, "dur_s": round(len(pcm)/sr,2),
 "loudness": {"mean_db": round(float(np.mean(db)),1), "p95_db": round(float(np.percentile(db,95)),1), "p5_db": round(float(np.percentile(db,5)),1), "floor_db": round(floor,1)},
 "silence_runs_ge_012s": runs, "n_silence_runs": len(runs),
 "onset_count": len(onsets), "onsets_per_sec": round(len(onsets)/(len(pcm)/sr),2),
 "onsets": onsets,
 "bands": {"low_20_150": round(float(np.mean(e_low)),4), "mid_300_3k": round(float(np.mean(e_mid)),4), "high_4k_8k": round(float(np.mean(e_high)),4)},
 "low_band_continuity": round(float(np.mean(e_low > np.percentile(e_low, 25))),3),
 "db_per_100ms": [round(float(x),1) for x in db[::10]],
}
json.dump(res, open(f"raw/aud_{name}.json","w"), indent=1)
print(json.dumps({k:v for k,v in res.items() if k not in ("onsets","db_per_100ms")}, ensure_ascii=False)[:2500])
print("top onsets:", sorted(onsets, key=lambda x:-x[1])[:12])
