"""FlipCut self-made BGM (numpy synthesis, no samples). 3 presets, loopable (whole bars, tails wrapped)."""
import numpy as np, sys, wave
SR=48000
def env(n,a=0.003,d=0.3):
    t=np.arange(n)/SR; e=np.exp(-t/d); k=int(a*SR); e[:k]*=np.linspace(0,1,k); return e
def marimba(f,dur=0.5):
    n=int(dur*SR); t=np.arange(n)/SR
    return (np.sin(2*np.pi*f*t)*env(n,0.002,0.22)+0.35*np.sin(2*np.pi*f*4*t)*env(n,0.001,0.05)+0.04*np.sin(2*np.pi*f*10*t)*env(n,0.001,0.012))
def pizz(f,dur=0.4):
    n=int(dur*SR); p=int(SR/f); buf=np.random.uniform(-1,1,p)*0.8; out=np.zeros(n)
    for i in range(n):
        out[i]=buf[i%p]; buf[i%p]=0.5*(buf[i%p]+buf[(i+1)%p])*0.996
    return out*env(n,0.002,0.18)
def pluck(f,dur=0.35): # soft sine pluck w/ slight detune
    n=int(dur*SR); t=np.arange(n)/SR
    return (np.sin(2*np.pi*f*t)+0.5*np.sin(2*np.pi*f*2.003*t)*np.exp(-t/0.05))*env(n,0.004,0.12)
def bass(f,dur=0.4):
    n=int(dur*SR); t=np.arange(n)/SR
    return (np.sin(2*np.pi*f*t)+0.25*np.sin(2*np.pi*2*f*t))*env(n,0.006,0.25)
def kick(dur=0.25):
    n=int(dur*SR); t=np.arange(n)/SR; f=50+90*np.exp(-t/0.03)
    return np.sin(2*np.pi*np.cumsum(f)/SR)*env(n,0.001,0.09)
def shaker(dur=0.06):
    n=int(dur*SR); x=np.random.randn(n); x=np.diff(np.concatenate([[0],x]))  # high-passed noise
    return x*env(n,0.004,0.018)*0.3
def snap(dur=0.12):
    n=int(dur*SR); x=np.random.randn(n); x=np.diff(np.concatenate([[0],x]))
    return x*env(n,0.001,0.03)*0.6
N=lambda m: 440*2**((m-69)/12)
def render(preset):
    bpm={"a":112,"b":104,"c":108}[preset]; beat=60/bpm; bars=int(round(26/(4*beat))); L=int(bars*4*beat*SR)
    out=np.zeros(L+SR*2)
    def put(sig,tb,g=1.0):
        i=int(tb*beat*SR); out[i:i+len(sig)]+=sig*g
    if preset=="a":   # bouncy major: C F G C, marimba arps + pizz bass + shaker
        prog=[(60,64,67),(65,69,72),(67,71,74),(60,64,67)]
        for b in range(bars):
            ch=prog[b%4]; base=b*4
            for k,s in enumerate([0,0.5,1,1.5,2,2.5,3,3.5]):
                m=ch[[0,1,2,1,2,0,1,2][k]]+12; put(marimba(N(m)),base+s,0.32 if k%2==0 else 0.22)
            put(pizz(N(ch[0]-24),0.5),base,0.55); put(pizz(N(ch[0]-24+7),0.5),base+2,0.45)
            for s in np.arange(0,4,0.5): put(shaker(),base+s+0.25,0.25)
            if b>=2: put(kick(),base,0.35); put(kick(),base+2,0.3)
    if preset=="b":   # quirky dorian groove: Dm7 G7, staccato plucks w/ syncopation, walking-ish bass, snaps on 2&4
        prog=[(62,65,69,72),(67,71,74,77)]
        for b in range(bars):
            ch=prog[(b//2)%2]; base=b*4
            for s,idx in [(0,0),(0.75,2),(1.5,1),(2,3),(2.75,2),(3.5,1)]: put(pluck(N(ch[idx]+12)),base+s,0.28)
            for s,o in [(0,0),(1,7),(1.5,10),(2,12),(3,7),(3.5,5)]: put(bass(N(ch[0]-24+o),0.3),base+s,0.42)
            put(snap(),base+1,0.4); put(snap(),base+3,0.4)
            for s in np.arange(0,4,0.5): put(shaker(),base+s+0.25,0.18)
            if b%2==1: put(marimba(N(ch[3]+12),0.6),base+3.75,0.2)
    if preset=="c":   # playful with tension: Am, chromatic pizz motif, low pulse, tick
        motif=[(0,69),(0.5,68),(1,69),(1.5,72),(2,71),(2.5,70),(3,71),(3.5,64)]
        roots=[45,45,44,43]
        for b in range(bars):
            base=b*4; tr=[0,0,1,-2][b%4]
            for s,m in motif: put(pizz(N(m+tr),0.35),base+s,0.3)
            for s in [0,1,2,3]: put(bass(N(roots[b%4]),0.35),base+s,0.4)
            for s in np.arange(0,4,0.5): put(shaker(0.04),base+s,0.2)
            if b%2==1: put(marimba(N(81+tr),0.5),base+3.5,0.18)
            if b>=2: put(kick(),base,0.3)
    # wrap tail into start for seamless loop, simple room via short delays
    tail=out[L:]; out=out[:L]; out[:len(tail)]+=tail
    rev=np.zeros_like(out)
    for d,g in [(0.031,0.25),(0.047,0.2),(0.071,0.15),(0.113,0.1)]:
        rev+=np.roll(out,int(d*SR))*g
    out=out+rev
    out=np.tanh(out/np.max(np.abs(out))*1.1)*0.8  # gentle soft-clip, peak < 0.8
    st=np.stack([out,np.roll(out,int(0.006*SR))*0.97],1)
    for fname in (f"bgm-{preset}.wav", f"loop75-{preset}.wav"):
        with wave.open(fname, "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
    print(preset, bpm, "bpm", bars, "bars", round(L / SR, 2), "s -> bgm-%s.wav loop75-%s.wav" % (preset, preset))
for p in sys.argv[1:] or "abc": render(p)
