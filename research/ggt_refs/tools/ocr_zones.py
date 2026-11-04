"""t885u: OCR every 0.5 s ref frame (layout/frames/<ref>/f_*.jpg, 540x960) -> non-subtitle text boxes -> per-frame text count,
vertical zones occupied (3 bands of the content area 10-82 % H), vertical spread, distance to the subtitle; writes ocr/<ref>.json + summary."""
import glob,json,os,sys,statistics as st
from rapidocr_onnxruntime import RapidOCR
from PIL import Image
o=RapidOCR(); R='/workspace/research/ggt_refs/layout'
SUB={'ref3':0.67,'ref2':0.70}
out={}
FD=sys.argv[1] if len(sys.argv)>1 else 'frames'; SUMN=sys.argv[2] if len(sys.argv)>2 else 'summary'
if FD!='frames': SUB.update({k:0.729 for k in ('alaska-purchase','egypt-nile-ribbon','spain-africa-cities')})
for d in sorted(glob.glob(R+'/'+FD+'/*')):
    ref=os.path.basename(d); sc=SUB.get(ref,SUB.get(ref.split('_')[0],0.705)); fr=[]
    for f in sorted(glob.glob(d+'/f_*.jpg')):
        im=Image.open(f); W,H=im.size; res,_=o(f)
        boxes=[]
        for b,txt,conf in (res or []):
            conf=float(conf)
            if conf<0.6 or len(txt.strip())<2: continue
            xs=[p[0] for p in b]; ys=[p[1] for p in b]; y=(min(ys)+max(ys))/2/H; h=(max(ys)-min(ys))/H
            if abs(y-sc)<0.045: continue                    # subtitle band
            if y<0.10 or y>0.86: continue                   # watermark / UI
            boxes.append(dict(t=txt,x=(min(xs)+max(xs))/2/W,y=y,h=h,w=(max(xs)-min(xs))/W))
        zs=sorted({min(2,int((b['y']-0.10)/(0.72/3))) for b in boxes})
        fr.append(dict(f=os.path.basename(f),n=len(boxes),zones=len(zs),spread=(max(b['y'] for b in boxes)-min(b['y'] for b in boxes)) if boxes else 0,
                       gap_sub=min([abs(b['y']-sc)-b['h']/2 for b in boxes],default=None),boxes=boxes))
    json.dump(fr,open(f'{R}/ocr/{ref}.json','w'),indent=0)
    wt=[x for x in fr if x['n']]
    out[ref]=dict(frames=len(fr),with_text=len(wt),mean_texts=round(st.mean([x['n'] for x in wt]),2) if wt else 0,
                  zones_dist={k:sum(1 for x in wt if x['zones']==k) for k in (1,2,3)},
                  pct_3zones=round(100*sum(1 for x in wt if x['zones']>=3)/max(1,len(wt)),1),
                  median_spread_pctH=round(100*st.median([x['spread'] for x in wt]),1) if wt else 0,
                  min_gap_sub_pctH=round(100*min([x['gap_sub'] for x in wt if x['gap_sub'] is not None],default=0),1),
                  p10_gap_sub_pctH=round(100*sorted([x['gap_sub'] for x in wt if x['gap_sub'] is not None])[max(0,len(wt)//10)],1) if wt else 0)
    print(ref,out[ref],flush=True)
json.dump(out,open(f'{R}/ocr/{SUMN}.json','w'),indent=1)
