"""Before/after motion contact sheets (t899u-t904u). Before = motion/ours_<ep>_cur.mp4, after = country/<slug>/<slug>.mp4.
Rows: every 2.5 s across the before video's longest camera-still window and region-mark moments; captions show refgate metrics."""
import json,subprocess,sys,os
from PIL import Image,ImageDraw,ImageFont
R='/workspace/research/ggt_refs'; C='/workspace/next6/eng_test/country'; FONT='/usr/share/fonts/truetype/sand-box/google/Inter/Inter-VariableFont_opsz,wght.ttf'
EP={'alaska':'alaska-purchase','egypt':'egypt-nile-ribbon','spain':'spain-africa-cities'}
def grab(f,t,w=216):
    out=f'/tmp/ba_{abs(hash((f,t)))}.jpg'; subprocess.run(['ffmpeg','-v','error','-y','-i',f,'-ss',f'{t:.2f}','-frames:v','1','-vf',f'scale={w}:{w*16//9}',out],check=True); return Image.open(out).convert('RGB')
def sheet(ep,times,out):
    b=f'{R}/motion/ours_{ep}_cur.mp4'; a=f'{C}/{EP[ep]}/{EP[ep]}.mp4'
    mb=json.load(open(f'{R}/motion/before_{ep}_refgate.json')); ma=json.load(open(f'{C}/{EP[ep]}/ggt/refgate.json'))
    w=216; h=384; top=70; S=Image.new('RGB',(w*len(times)+110,top+2*h+40),(18,18,22)); d=ImageDraw.Draw(S)
    f=ImageFont.truetype(FONT,20); fs=ImageFont.truetype(FONT,15)
    def m(x): return f"cam {x['cam_moves_per_10s']}/10s  moving {x['moving_frac']}  zoom {x['zoom_pct_s_median']}%/s  still {x['longest_no_camera_s']}s@{x['longest_no_camera_at']}  entr {x['entrances_per_10s']}/10s"
    d.text((10,8),f'{EP[ep]}  BEFORE vs AFTER (t899u motion / region marks / beat sync)',fill='white',font=f)
    RM=json.load(open('/workspace/next6/eng_test/ggt_template/refs_metrics.json')); md=RM['medians']['ggt']; th=RM['thresholds']
    d.text((10,38),f"GGT median: cam {md['cam_moves_per_10s']}/10s  moving {md['moving_frac']}  zoom {md['zoom_pct_s_median']}%/s  still {md['longest_no_camera_s']}s  entr {md['entrances_per_10s']}/10s   gate: still<={th['cam_still_max_s']}s gfx<={th['gfx_still_max_s']}s entr>={th['entrance_min_per_10s']} moving>={th['moving_frac_min']}",fill=(255,220,0),font=fs)
    for r,(lab,fp,mm) in enumerate((('BEFORE',b,mb),('AFTER',a,ma))):
        y=top+r*(h+20); d.text((8,y+h//2-20),lab,fill='white',font=f); d.text((8,y+h+2),m(mm),fill=(200,200,200),font=fs)
        for i,t in enumerate(times):
            S.paste(grab(fp,t),(110+i*w,y)); d.text((114+i*w,y+4),f'{t:.1f}s',fill=(255,255,0),font=fs)
    S.save(out,quality=88); print(out)
if __name__=='__main__':
    os.makedirs(f'{R}/layout/ours',exist_ok=True); only=sys.argv[1:]
    if not only or 'alaska' in only: sheet('alaska',[66.5,68.0,69.5,71.0,72.5,74.0,75.5],f'{R}/layout/ours/BA_motion_alaska.jpg')
    if not only or 'egypt' in only: sheet('egypt',[7.5,8.7,9.9,11.1,12.3,13.5,40.0],f'{R}/layout/ours/BA_motion_egypt.jpg')
    if not only or 'spain' in only: sheet('spain',[3.0,8.0,9.5,11.0,20.0,40.0,60.0],f'{R}/layout/ours/BA_motion_spain.jpg')
