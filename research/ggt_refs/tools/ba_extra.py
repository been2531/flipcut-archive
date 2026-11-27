"""BA_motion_metrics.jpg (ref median vs before vs after per metric) + 9 s before/after clip (Alaska 64.5-73.5 s, the 8.7 s still)."""
import json,subprocess
from PIL import Image,ImageDraw,ImageFont
R='/workspace/research/ggt_refs'; C='/workspace/next6/eng_test/country'; FONT='/usr/share/fonts/truetype/sand-box/google/Inter/Inter-VariableFont_opsz,wght.ttf'
RM=json.load(open('/workspace/next6/eng_test/ggt_template/refs_metrics.json')); md=RM['medians']['ggt']; th=RM['thresholds']
EP={'alaska':'alaska-purchase','egypt':'egypt-nile-ribbon','spain':'spain-africa-cities'}
B={k:json.load(open(f'{R}/motion/before_{k}_refgate.json')) for k in EP}; A={k:json.load(open(f'{C}/{v}/ggt/refgate.json')) for k,v in EP.items()}
BS={k:json.load(open(f'{C}/{v}/ggt/beat_sync.json')) for k,v in EP.items()}
M=[('cam moves /10s','cam_moves_per_10s'),('moving share','moving_frac'),('zoom %/s (median)','zoom_pct_s_median'),('pan H/s (median)','pan_h_s_median'),('longest no-camera s','longest_no_camera_s'),('longest no-graphic s','longest_no_graphic_s'),('entrances /10s (video)','entrances_per_10s'),('mark share (approx)','mark_share_approx')]
W=1500; H=90+44*(len(M)+3); S=Image.new('RGB',(W,H),(18,18,22)); d=ImageDraw.Draw(S); f=ImageFont.truetype(FONT,22); fb=ImageFont.truetype(FONT,26)
d.text((16,14),'GlobeFlip motion COPY: GGT median vs ours BEFORE -> AFTER (refmeasure.py, same method)',fill='white',font=fb)
cols=[16,380,560,760,960,1160]; y=60
for x,h in zip(cols,['metric','GGT median','Alaska','Egypt','Spain','gate']): d.text((x,y),h,fill=(255,220,0),font=f)
gate={'moving_frac':f">={th['moving_frac_min']}",'longest_no_camera_s':f"<={th['cam_still_max_s']}",'longest_no_graphic_s':f"<={th['gfx_still_max_s']}",'entrances_per_10s':f">={th['entrance_min_per_10s']}"}
for lab,k in M:
    y+=44; d.text((cols[0],y),lab,fill='white',font=f); d.text((cols[1],y),str(md[k]),fill='white',font=f)
    for i,e in enumerate(('alaska','egypt','spain')): d.text((cols[2+i],y),f"{B[e][k]} -> {A[e][k]}",fill=(160,255,160),font=f)
    d.text((cols[5],y),gate.get(k,'-'),fill=(200,200,200),font=f)
y+=44; d.text((cols[0],y),'BEAT_SYNC word sync share',fill='white',font=f); d.text((cols[1],y),'t900u bar 0.70',fill='white',font=f)
for i,e in enumerate(('alaska','egypt','spain')): d.text((cols[2+i],y),f"{BS[e]['synced']}/{BS[e]['checked']} = {BS[e]['sync_share']}",fill=(160,255,160),font=f)
d.text((cols[5],y),'>=0.70, +-80ms',fill=(200,200,200),font=f)
y+=44; d.text((cols[0],y),'BEAT_SYNC scheduled /10s',fill='white',font=f); d.text((cols[1],y),str(md['entrances_per_10s']),fill='white',font=f)
for i,e in enumerate(('alaska','egypt','spain')): d.text((cols[2+i],y),f"{BS[e]['rate_per_10s']}",fill=(160,255,160),font=f)
y+=44; d.text((cols[0],y),'video blocking',fill='white',font=f)
for i,e in enumerate(('alaska','egypt','spain')): d.text((cols[2+i],y),f"{len(B[e]['blocking'])} -> {len(A[e]['blocking'])}",fill=(255,160,160) if A[e]['blocking'] else (160,255,160),font=f)
S.save(f'{R}/layout/ours/BA_motion_metrics.jpg',quality=90); print('sheet ok')
a=f"{C}/alaska-purchase/alaska-purchase.mp4"; b=f"{R}/motion/ours_alaska_cur.mp4"; out=f"{R}/anim/BA_motion_alaska_64-73.mp4"
def tx(s,y): return f"drawtext=fontfile='{FONT}':text='{s}':x=20:y={y}:fontsize=34:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=8"
lb=f"BEFORE  camera still {B['alaska']['longest_no_camera_s']} s @{B['alaska']['longest_no_camera_at']} s"
la=f"AFTER  still {A['alaska']['longest_no_camera_s']} s  BEAT_SYNC {BS['alaska']['sync_share']}"
fc=(f"[0:v]trim=64.5:73.5,setpts=PTS-STARTPTS,scale=540:960,{tx(lb.replace(':','\\:'),20)}[l];"
    f"[1:v]trim=64.5:73.5,setpts=PTS-STARTPTS,scale=540:960,{tx(la.replace(':','\\:'),20)}[r];[l][r]hstack[v];"
    f"[1:a]atrim=64.5:73.5,asetpts=PTS-STARTPTS[a]")
subprocess.run(['ffmpeg','-v','error','-y','-i',b,'-i',a,'-filter_complex',fc,'-map','[v]','-map','[a]','-c:v','libx264','-crf','20','-preset','medium','-c:a','aac','-b:a','128k',out],check=True); print(out)
