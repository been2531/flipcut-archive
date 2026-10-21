"""camstats.py cam_*.json ... -> per-video camera stats + velocity/accel plots (smoothness QC). Zoom speed z = d ln(scale)/dt (1/s),
pan speed p = |d centre| / dt in frame widths/s. Segments = runs where z or p is above the 'moving' floor. Ease shape per zoom
segment: rise = time to peak / duration (0.5 = symmetric ease-in-out). Jerk spikes = |d accel| > k * robust spread (flagged)."""
import sys,json,numpy as np,matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
out={}
def smooth(x,k=5):
    if len(x)<k: return x
    return np.convolve(np.pad(x,(k//2,k//2),mode="edge"),np.ones(k)/k,mode="valid")
for f in sys.argv[1:]:
    if not f.endswith('.json'): continue
    d=json.load(open(f)); fps=d["fps"]; F=d["frames"]; n=len(F)
    t=np.array([r["t"] for r in F]); ok=np.array([r.get("ok",0) for r in F],bool)
    mad=np.array([r.get("mad",0) for r in F]); cut=(mad>28)
    z=np.array([r.get("dls",0) for r in F])*fps; p=np.hypot([r.get("dx",0) for r in F],[r.get("dy",0) for r in F])*fps
    bad=(~ok)|cut; z[bad]=np.nan; p[bad]=np.nan
    zi=np.where(np.isnan(z),0,z); pi_=np.where(np.isnan(p),0,p)
    zs=smooth(zi,5); ps=smooth(pi_,5)
    mov=(np.abs(zs)>0.03)|(ps>0.015)
    # longest still
    ls=0;c=0
    for m in mov: c=0 if m else c+1; ls=max(ls,c)
    # zoom segments
    segs=[]; i=0
    while i<n:
        if abs(zs[i])>0.06:
            j=i; sg=np.sign(zs[i])
            while j<n and np.sign(zs[j])==sg and abs(zs[j])>0.03: j+=1
            if (j-i)/fps>=0.3:
                pk=i+int(np.argmax(np.abs(zs[i:j]))); segs.append(dict(t0=round(t[i],2),dur=round((j-i)/fps,2),peak=round(float(abs(zs[pk])),3),rise=round((pk-i)/max(1,j-i),2),
                     dlog=round(float(np.nansum(zi[i:j])/fps),2)))
            i=j
        else: i+=1
    acc=np.gradient(zs)*fps; jerk=np.gradient(acc)*fps
    ja=np.abs(jerk[~np.isnan(jerk)]); thr=float(np.median(ja)+8*np.median(np.abs(ja-np.median(ja)))+1e-6)
    accp=np.gradient(ps)*fps
    spikes=[round(float(t[k]),2) for k in range(2,n-2) if abs(jerk[k])>max(thr,30) and not bad[max(0,k-3):k+3].any()]
    name=f.split('cam_')[-1][:-5]
    st=dict(dur=round(float(t[-1]),1),moving_frac=round(float(mov.mean()),3),longest_still_s=round(ls/fps,2),
            zoom_speed_p50_moving=round(float(np.median(np.abs(zs[np.abs(zs)>0.03]))) if (np.abs(zs)>0.03).any() else 0,3),
            zoom_speed_p95=round(float(np.percentile(np.abs(zs),95)),3),pan_speed_p50_moving=round(float(np.median(ps[ps>0.015])) if (ps>0.015).any() else 0,3),
            pan_speed_p95=round(float(np.percentile(ps,95)),3),zoom_acc_p95=round(float(np.percentile(np.abs(acc),95)),3),
            n_zoom_segments=len(segs),zoom_seg_dur_med=round(float(np.median([s["dur"] for s in segs])),2) if segs else None,
            zoom_seg_rise_med=round(float(np.median([s["rise"] for s in segs])),2) if segs else None,
            zoom_seg_peak_med=round(float(np.median([s["peak"] for s in segs])),3) if segs else None,
            cuts=int(cut.sum()),jerk_thr=round(thr,2),jerk_spikes=spikes[:40],n_jerk_spikes=len(spikes),segments=segs)
    out[name]=st
    fig,ax=plt.subplots(3,1,figsize=(14,7),sharex=True)
    ax[0].plot(t,zs,lw=1); ax[0].set_ylabel("zoom 1/s"); ax[0].axhline(0,c='k',lw=.5)
    ax[1].plot(t,ps,lw=1,c='g'); ax[1].set_ylabel("pan W/s")
    ax[2].plot(t,acc,lw=1,c='r'); ax[2].set_ylabel("zoom acc")
    for s_ in spikes: ax[2].axvline(s_,c='m',lw=.8)
    for k in np.where(cut)[0]: ax[0].axvline(t[k],c='k',ls=':',lw=.8)
    ax[0].set_title(f"{name}: moving {st['moving_frac']:.0%}, longest still {st['longest_still_s']} s, jerk spikes {len(spikes)}"); fig.tight_layout(); fig.savefig(f"camplot_{name}.png",dpi=80); plt.close(fig)
    print(name,{k:v for k,v in st.items() if k not in ("segments","jerk_spikes")})
json.dump(out,open(sys.argv[-1] if sys.argv[-1].endswith('.out') else "camstats.json","w"),indent=1)
