#!/usr/bin/env python3
"""반창곰 demo v2 ("저지르곰" format A) — writes public/host/ep/bear-demo-v2/timeline.json.
All 'at' values below are SECONDS from the cue start (converted to frames). Band-aids rise only on the mishap beat (cue 4)."""
import json, sys
FPS=30; f=lambda s: round(s*FPS)
EP="host/ep/bear-demo-v2"
subs=json.load(open("/workspace/wt-pair1/video/projects/bear-demo-v2/bear-demo-v2-tall.subs.json"))
STRIP=f"{EP}/strip.png"; HEATER=f"{EP}/heater.png"; BURNT=f"{EP}/burnt.png"
LOOP=dict(pose="P08", hostX=0.30, floorY=0.86, hostH=0.30)  # cue 0 first frame == cue 9 (loop)
# chained strips next to the heater (cue 0/1): heater(bg) -> strip A -> strip B
A0=dict(src=STRIP, x=0.70, y=0.72, w=0.30, rot=-4, brightness=1.7)
B0=dict(src=STRIP, x=0.56, y=0.84, w=0.30, rot=6, brightness=1.7)
CORDS0=[dict(d="M 850 650 C 870 720, 760 690, 690 692"), dict(d="M 905 822 C 990 900, 650 900, 548 846")]
cues=[
 # 0 hook: sleeping next to the chained strips (no text on frame 0), "반창곰, 잠깐!" -> jumps up shocked
 dict(bg="B04", cam="hold", **LOOP,
      props=[A0, dict(B0, glow=dict(at=0, gx=0.33, gy=0.2, strength=1.0))], cords=CORDS0,
      beats=[dict(at=0.9, pose="P02", hostX=0.27, hostH=0.50)],
      bubble=dict(text="괜찮곰~", at=0.4, until=0.85, side="r"),
      emotes=[dict(kind="zzz", at=0.35, until=0.85), dict(kind="smoke", at=0, x=0.52, y=0.69, s=1.0),
              dict(kind="bang", at=0.92), dict(kind="lines", at=0.92)],
      fx=[dict(kind="punch", at=0.9, amt=0.12), dict(kind="shake", at=0.9, amt=14), dict(kind="freeze", at=1.0, dur=0.25)]),
 # 1 "멀티탭에 멀티탭, 히터까지?" — zoom to the chain
 dict(bg="B04", cam="hold", pose="P02", hostX=0.25, floorY=0.86, hostH=0.42,
      props=[A0, dict(B0, glow=dict(at=0, gx=0.33, gy=0.2, strength=1.3))], cords=CORDS0, alarm=0.3,
      emotes=[dict(kind="sweat", at=0.25), dict(kind="smoke", at=0, x=0.52, y=0.69, s=1.2)],
      fx=[dict(kind="punch", at=0.1, amt=0.14, ox=0.62, oy=0.66)]),
 # 2 "용량 넘으면 과열돼" — close-up, glow grows, strip rattles
 dict(bg="B04", cam="in", pose="P06", hostX=0.16, floorY=0.86, hostH=0.40,
      props=[dict(src=STRIP, x=0.76, y=0.58, w=0.44, rot=-4, brightness=1.7),
             dict(src=STRIP, x=0.56, y=0.80, w=0.62, rot=5, brightness=1.7, glow=dict(at=0, gx=0.33, gy=0.2, strength=1.7), shake=dict(at=1.0, dur=1.0))],
      alarm=0.45,
      emotes=[dict(kind="smoke", at=0, x=0.43, y=0.48, s=1.6), dict(kind="sweat", at=0.2), dict(kind="bang", at=1.1)]),
 # 3 "5년간 사고 387건" — count-up card
 dict(bg="B04", cam="out", pose="P11", hostX=0.24, floorY=0.86, hostH=0.48,
      props=[dict(src=STRIP, x=0.74, y=0.84, w=0.34, rot=6, brightness=1.7, glow=dict(at=0, gx=0.33, gy=0.2, strength=1.1))],
      card=dict(at=0.1, to=387, suffix="건", label="멀티탭·콘센트 사고 (2020~2024)", x=0.6, y=0.33),
      emotes=[dict(kind="smoke", at=0, x=0.69, y=0.71, s=1.0)]),
 # 4 MISHAP: puff -> knocked back teary -> band-aid +1 slap; "거의 절반" card 48.3%
 dict(bg="B04", cam="hold", pose="P01", hostX=0.36, floorY=0.86, hostH=0.50, bandaids=1, bandaidAt=f(0.62),
      props=[dict(src=STRIP, x=0.70, y=0.84, w=0.34, rot=6, brightness=1.7, glow=dict(at=0, gx=0.33, gy=0.2, strength=1.4), out=f(0.3)),
             dict(src=BURNT, x=0.72, y=0.86, w=0.30, at=f(0.32))],
      beats=[dict(at=0.34, pose="P10", hostX=0.30)],
      emotes=[dict(kind="puff", at=0.27, x=0.66, y=0.74, s=1.1), dict(kind="sweat", at=0.6), dict(kind="smoke", at=0.6, x=0.72, y=0.74, s=1.0)],
      fx=[dict(kind="flash", at=0.27, dur=0.14), dict(kind="shake", at=0.27, amt=24, dur=0.4), dict(kind="punch", at=0.6, amt=0.08)],
      card=dict(at=1.0, to=48.3, decimals=1, suffix="%", label="다친 사람 중 화상", x=0.66, y=0.32, size=120)),
 # 5 "괜찮곰? 이건 안 괜찮아" — smug bubble -> facepalm
 dict(bg="B04", cam="panl", pose="P01", hostX=0.46, floorY=0.86, hostH=0.56,
      props=[dict(src=BURNT, x=0.82, y=0.86, w=0.26)],
      bubble=dict(text="괜찮곰~", at=0.05, until=0.85, side="r"),
      beats=[dict(at=1.0, pose="P09")],
      emotes=[dict(kind="sweat", at=1.15)],
      fx=[dict(kind="punch", at=1.0, amt=0.1), dict(kind="shake", at=1.0, amt=8, dur=0.2)]),
 # 6 rule 1 "멀티탭에 멀티탭 연결 금지" — arms-crossed X, the second strip gets yanked away
 dict(bg="B04", cam="out", pose="P05", hostX=0.70, floorY=0.86, hostH=0.52,
      props=[dict(src=STRIP, x=0.32, y=0.70, w=0.34, rot=-4, brightness=1.7),
             dict(src=STRIP, x=0.26, y=0.84, w=0.34, rot=6, brightness=1.7, fall=dict(at=f(0.75), dir=-1))],
      cords=[dict(d="M 470 680 C 520 780, 300 790, 210 810", until=f(0.75))],
      emotes=[dict(kind="check", at=1.15, x=0.30, y=0.42, s=0.9)],
      fx=[dict(kind="shake", at=0.75, amt=8, dur=0.2)]),
 # 7 rule 2 "히터는 벽 콘센트에 혼자" — point at the wall socket, heater alone on it
 dict(bg="B06", cam="in", pose="P04", hostX=0.36, floorY=0.86, hostH=0.48,
      props=[dict(src="@outlet", x=0.73, y=0.50, w=0.11, at=f(0.15)),
             dict(src=HEATER, x=0.84, y=0.86, w=0.24, at=f(0.25))],
      cords=[dict(d="M 788 540 C 800 640, 860 660, 880 740", at=f(0.3))],
      emotes=[dict(kind="spark", at=0.5, x=0.78, y=0.37, s=0.8), dict(kind="check", at=0.9, x=0.88, y=0.52, s=0.8)]),
 # 8 rule 3 "자리 비우면 전원 꺼" — thumbs-up, heater off (click), then flops down asleep (= loop pose)
 dict(bg="B04", cam="hold", pose="P03", hostX=0.52, floorY=0.86, hostH=0.52,
      props=[dict(src=HEATER, x=0.785, y=0.556, w=0.18, glow=dict(at=0, until=f(0.55), gx=0.5, gy=0.45, strength=1.2))],
      beats=[dict(at=1.15, **LOOP)],
      emotes=[dict(kind="check", at=0.6, x=0.79, y=0.27, s=0.8), dict(kind="zzz", at=1.45)]),
 # 9 silent CTA, same framing as frame 0 (renderer loopEnd cross-fades into frame 0)
 dict(bg="B04", cam="hold", **LOOP, emotes=[dict(kind="zzz", at=0)]),
]
FIELDS_AT={"bubble":["at","until"]}
def conv(c):
    c=dict(c)
    for k in ("beats","emotes","fx"):
        if k in c: c[k]=[dict(x, at=f(x["at"]), **({"until":f(x["until"])} if "until" in x else {}), **({"dur":f(x["dur"])} if "dur" in x else {})) for x in c[k]]
    if "bubble" in c: b=dict(c["bubble"]); b["at"]=f(b["at"]); b["until"]=f(b["until"]) if "until" in b else None; c["bubble"]={k:v for k,v in b.items() if v is not None}
    if "card" in c: c["card"]=dict(c["card"], at=f(c["card"]["at"]))
    for p in c.get("props",[]):
        if "glow" in p: p["glow"]=dict(p["glow"], at=f(p["glow"]["at"]) if isinstance(p["glow"]["at"],float) else p["glow"]["at"])
        if "shake" in p: p["shake"]=dict(at=f(p["shake"]["at"]), dur=f(p["shake"]["dur"]))
    return c
assert len(cues)==len(subs)
out=[]; b=0
for s,c in zip(subs,cues):
    c=conv(c); b=c.get("bandaids",b)
    if b: c["bandaids"]=b
    c["start"]=0 if not out else round(s["start"]*FPS); c["end"]=round(s["end"]*FPS); out.append(c)
tl={"fps":FPS,"width":1080,"height":1200,"durationInFrames":round(subs[-1]["end"]*FPS),"envelope":f"{EP}/envelope.json","label":None,"seed":5,"mouth":False,"cues":out}
dst="/workspace/wt-pair1/packages/kinetic/public/"+EP+"/timeline.json"
json.dump(tl,open(dst,"w"),ensure_ascii=False,indent=1)
pats=[]; prev=0
for c in out:
    n=c.get("bandaids",0)
    for k in range(prev,n): pats.append((c["start"]+c.get("bandaidAt",8)+(k-prev)*5)/FPS)
    prev=n
print("wrote",dst,"| poses",[c["pose"] for c in out],"| bandaids",[c.get("bandaids",0) for c in out],"| pats",pats)
