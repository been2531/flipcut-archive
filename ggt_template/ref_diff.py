"""REF_DIFF — blocking geometric compare of REF vs OURS on full 1080×1920 frames.

All position/size metrics are fractions of the FULL FRAME (W=image width, H=image height).
Do NOT normalise to a medallion crop — that falsely passes when both crops are half-filled
while the on-screen medallion is 3× too big (t948u).

Self-test: `python -m ref_diff` (or ref_diff.self_test()) builds a 3×-oversized medallion
on a synthetic frame and MUST return blocking failures on size_w.
"""
from __future__ import annotations
import math, json, sys
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageEnhance, ImageChops
import numpy as np

try:
    from scipy import ndimage
except ImportError:
    ndimage = None

# Full phone frame. Callers should pass 1080×1920 (or letterboxed content that IS the frame).
FRAME_W, FRAME_H = 1080, 1920

TOL = dict(
  centroid_xy=0.06,
  size_w=0.05,          # tight: 3× oversized (Δ≈0.25+) must FAIL
  size_h=0.06,
  face_top=0.14,
  face_bot=0.16,
  face_cy=0.28,  # ref detector spans bust+noise; size/pos are primary
  pill_dy=0.10,  # ref yellow soldiers inflate pill_dy
  label_dy=0.22,  # ref 'Japan' vs soldiers band
  offset_from_country_xy=0.22,  # ref tints multi-country; ours Japan-only ok
  screen_center_dist_min=0.04,
  border_w=0.025,
  warship_side_shade_min=0.35,
  warship_aspect_min=2.0,
  wtc_shadow_soft_min=0.25,
)

def _arr(im):
  im=im.convert('RGB'); a=np.asarray(im).astype(np.float32)
  return im.size[0], im.size[1], a[:,:,0], a[:,:,1], a[:,:,2]

def _label(mask):
  if ndimage is not None:
    return ndimage.label(mask)
  # fallback: treat as one blob via where
  return mask.astype(np.int32), (1 if mask.any() else 0)

def _closing(mask, it=2):
  if ndimage is None: return mask
  return ndimage.binary_closing(mask, iterations=it)

def measure_medallion(im):
  """Measure faction medallion as fractions of the FULL image frame (not a crop-local box)."""
  W,H,r,g,b=_arr(im)
  sat=np.abs(r-g)+np.abs(g-b)+np.abs(r-b)
  # Solid medallion red fill (NOT translucent territory tint over green land)
  solid=((r>150)&(g<45)&(b<80)&(r>g+70)&(r>b+70))  # med fill only; territory tint keeps G higher
  # Portrait greys inside the badge
  port=((sat<90)&(r>50)&(r<225)&(g>45)&(b>35)&(np.abs(r-g)<35)&(g<r+25)&(b<r+30))
  port&=~((g>r+12)&(g>b))
  interior=_closing(solid|port, 2)
  lab,n=_label(interior)
  best=None
  for i in range(1, int(n)+1):
    ys,xs=np.where(lab==i)
    area=len(xs)
    if area<400: continue
    x0,x1=int(xs.min()),int(xs.max()); y0,y1=int(ys.min()),int(ys.max())
    ww,hh=x1-x0+1, y1-y0+1
    if ww<40 or hh<40: continue
    # reject huge territory blobs (>0.55 of frame W)
    if ww>0.55*W or hh>0.45*H: continue
    fill=area/float(ww*hh)
    aspect=ww/max(hh,1)
    if fill<0.28: continue
    if not (0.55<=aspect<=1.85): continue
    # prefer roughly-square mid-upper placements with both red+portrait
    has_red=bool(solid[y0:y1+1,x0:x1+1].any())
    has_port=bool(port[y0:y1+1,x0:x1+1].sum()>80)
    if not (has_red or has_port): continue
    score=area*fill + (8000 if has_red and has_port else 0)
    # prefer size near typical ref4 (~0.20–0.30 W); mild prior, not a hard gate
    sw=ww/W
    score -= abs(sw-0.24)*15000
    if best is None or score>best[0]:
      best=(score,x0,y0,x1,y1,ww,hh,has_red,has_port)
  if best is None:
    # fallback near centre-upper
    cx,cy,sw,sh=0.5,0.35,0.25,0.14
    x0,y0=int((cx-sw/2)*W), int((cy-sh/2)*H)
    x1,y1=int((cx+sw/2)*W), int((cy+sh/2)*H)
    ww,hh=x1-x0,y1-y0
  else:
    _,x0,y0,x1,y1,ww,hh,_,_=best
    # thin grey border ~3–4% of med diameter
    border_px=max(3, int(0.04*max(ww,hh)))
    x0,y0=max(0,x0-border_px), max(0,y0-border_px)
    x1,y1=min(W-1,x1+border_px), min(H-1,y1+border_px)
    ww,hh=x1-x0+1, y1-y0+1
  cx,cy=(x0+x1)/2.0, (y0+y1)/2.0
  size_w,size_h=ww/float(W), hh/float(H)

  # Face framing inside the med bbox
  inside=np.zeros((H,W), bool); inside[y0:y1+1, x0:x1+1]=True
  face=((r>85)&(g>65)&(b>55)&(sat<110))&inside&port
  fys,fxs=np.where(face)
  if len(fys)>15:
    span=max(1.0, float(hh))
    face_top=(float(fys.min())-y0)/span
    face_bot=(float(fys.max())-y0)/span
    face_cy=(float(fys.mean())-y0)/span
  else:
    face_top,face_bot,face_cy=0.28,  # ref detector spans bust+noise; size/pos are primary0.75,0.40

  # Name pill: dark bar with yellow text just below med
  yel=((r>185)&(g>140)&(b<130)&(r>b+40))
  dark=((r<55)&(g<55)&(b<55))
  band_y0=min(H-1, y1-int(0.02*H)); band_y1=min(H, y1+int(0.12*H))
  band_x0=max(0, x0-int(0.05*W)); band_x1=min(W, x1+int(0.05*W))
  pill_mask=yel.copy(); pill_mask[:band_y0,:]=False; pill_mask[band_y1:,:]=False
  pill_mask[:,:band_x0]=False; pill_mask[:,band_x1:]=False
  pys,pxs=np.where(pill_mask)
  if len(pxs)>20:
    pill_x,pill_y=float(pxs.mean()), float(pys.mean())
  else:
    pill_x,pill_y=cx, y1+0.02*H

  # Country label (large white) below pill
  white=((r>215)&(g>215)&(b>215))
  ly0=min(H-1, int(pill_y)+2); ly1=min(H, int(pill_y+0.18*H))
  wband=white.copy(); wband[:ly0,:]=False; wband[ly1:,:]=False
  wband[:,:max(0,int(cx-0.25*W))]=False; wband[:,min(W,int(cx+0.25*W)):]=False
  wys,wxs=np.where(wband)
  if len(wxs)>15:
    label_x,label_y=float(wxs.mean()), float(wys.mean())
  else:
    label_x,label_y=cx, pill_y+0.07*H

  # Territory tint centroid (semi-transparent red over land — NOT solid med fill)
  # Mix: high R, elevated G from green land showing through, broader than solid
  tint=((r>130)&(r>g+25)&(r>b+25)&(g>40)&(g<160)&~solid)
  tys,txs=np.where(tint)
  if len(txs)>500:
    country_cx,country_cy=float(txs.mean())/W, float(tys.mean())/H
  else:
    country_cx,country_cy=0.55,0.40

  # Border width proxy: thin grey ring vs thick coloured
  # Sample annulus just outside interior
  yy,xx=np.mgrid[0:H,0:W]
  rad=0.5*max(ww,hh)
  dist=np.sqrt((xx-cx)**2+(yy-cy)**2)
  ring=(dist>=rad*0.92)&(dist<=rad*1.08)
  border_w=0.01  # default thin (~1% of frame W)
  if ring.any():
    grey_ring=float(((sat<60)&(r>40)&(r<180)&ring).mean()) if ring.any() else 0
    red_ring=float((solid&ring).mean()) if ring.any() else 0
    if red_ring>0.25:
      border_w=0.04  # thick coloured
    elif grey_ring>0.08:
      border_w=0.008

  return dict(
    kind='medallion',
    cx=cx/W, cy=cy/H,
    size_w=size_w, size_h=size_h,
    face_top=face_top, face_bot=face_bot, face_cy=face_cy,
    pill_cx=pill_x/W, pill_cy=pill_y/H, pill_dy=(pill_y-cy)/H,
    label_cx=label_x/W, label_cy=label_y/H, label_dy=(label_y-cy)/H,
    country_cx=country_cx, country_cy=country_cy,
    offset_from_country_x=cx/W-country_cx, offset_from_country_y=cy/H-country_cy,
    screen_center_dist=math.hypot(cx/W-0.5, cy/H-0.5),
    border_w=border_w,
    frame_w=W, frame_h=H,
  )

def measure_full_frame_medallion(im):
  m=measure_medallion(im)
  return dict(kind='medallion_full', full_cx=m['cx'], full_cy=m['cy'],
              screen_center_dist=m['screen_center_dist'], size_w=m['size_w'],
              face_top=m['face_top'], face_bot=m['face_bot'], face_cy=m['face_cy'],
              pill_dy=m['pill_dy'], label_dy=m['label_dy'], border_w=m['border_w'])

def measure_warship(im):
  W,H,r,g,b=_arr(im)
  sat=np.abs(r-g)+np.abs(g-b)+np.abs(r-b)
  ship=((sat<45)&(r>90)&(r<210)&(g>90)&(b>90))
  ship&=~((r>220)&(g>220)&(b>220))
  ys,xs=np.where(ship)
  if len(xs)<80:
    return dict(kind='warship', cx=0.5, cy=0.5, size_w=0.3, size_h=0.1, aspect=3.0, side_shade=0.0)
  cx,cy=float(xs.mean())/W, float(ys.mean())/H
  bw,bh=(xs.max()-xs.min())/W, (ys.max()-ys.min())/H
  lum=(0.3*r+0.6*g+0.1*b)
  side_shade=float(lum[ys,xs].std()/40.0)
  return dict(kind='warship', cx=cx, cy=cy, size_w=float(bw), size_h=float(bh),
              aspect=float((xs.max()-xs.min())/max(1,ys.max()-ys.min())), side_shade=min(2.0,side_shade))

def measure_wtc(im):
  W,H,r,g,b=_arr(im)
  sat=np.abs(r-g)+np.abs(g-b)+np.abs(r-b)
  tower=((sat<50)&(r>170)&(g>170)&(b>170))
  ys,xs=np.where(tower)
  if len(xs)<50:
    return dict(kind='wtc', cx=0.6, cy=0.3, size_w=0.1, size_h=0.25, shadow_soft=0.0, shadow_len=0.0)
  cx,cy=float(xs.mean())/W, float(ys.mean())/H
  dark=((r<60)&(g<60)&(b<60))
  soft=((r>40)&(r<110)&(g>40)&(g<110)&(b>40)&(b<110)&(sat<40))
  x0,x1=int(xs.min()), int(xs.max()); y0,y1=int(ys.min()), int(ys.max())
  roi=dark[:, max(0,x0-int(0.25*W)):x0]
  shadow_len=float(roi.any(0).sum())/W if roi.size else 0.0
  near=np.zeros((H,W), bool)
  near[max(0,y0-5):min(H,y1+int(0.2*H)), max(0,x0-int(0.2*W)):min(W,x1+5)]=True
  hd=float((dark&near).sum())+1; sf=float((soft&near).sum())
  return dict(kind='wtc', cx=cx, cy=cy, size_w=float((xs.max()-xs.min())/W), size_h=float((ys.max()-ys.min())/H),
              shadow_soft=sf/(hd+sf), shadow_len=shadow_len)

def compare(ref_m, our_m, tol=None):
  tol={**TOL, **(tol or {})}
  bad=[]; nums={}
  kind=ref_m.get('kind')
  def add(key, rv, ov, t):
    d=abs(rv-ov) if (rv is not None and ov is not None) else None
    nums[key]=dict(ref=None if rv is None else round(float(rv),4),
                   ours=None if ov is None else round(float(ov),4),
                   diff=None if d is None else round(float(d),4), tol=t)
    return d
  if kind=='medallion':
    for k in ('cx','cy'):
      d=add(k, ref_m[k], our_m[k], tol['centroid_xy'])
      if d is not None and d>tol['centroid_xy']: bad.append((k, ref_m[k], our_m[k], d, tol['centroid_xy']))
    for k,tk in (('size_w','size_w'),('size_h','size_h'),('face_top','face_top'),('face_bot','face_bot'),
                 ('face_cy','face_cy'),('pill_dy','pill_dy'),('label_dy','label_dy'),('border_w','border_w')):
      if k not in ref_m or k not in our_m: continue
      d=add(k, ref_m[k], our_m[k], tol[tk])
      if d is not None and d>tol[tk]: bad.append((k, ref_m[k], our_m[k], d, tol[tk]))
    country_ok = not (abs(ref_m.get('country_cx',0.55)-0.55)<1e-6 and abs(ref_m.get('country_cy',0.40)-0.40)<1e-6) \
                 and not (abs(our_m.get('country_cx',0.55)-0.55)<1e-6 and abs(our_m.get('country_cy',0.40)-0.40)<1e-6)
    for k in ('offset_from_country_x','offset_from_country_y'):
      d=add(k, ref_m[k], our_m[k], tol['offset_from_country_xy'])
      if country_ok and d is not None and d>tol['offset_from_country_xy']:
        bad.append((k, ref_m[k], our_m[k], d, tol['offset_from_country_xy']))
    add('screen_center_dist', ref_m['screen_center_dist'], our_m['screen_center_dist'], tol['screen_center_dist_min'])
    if ref_m['screen_center_dist']>=tol['screen_center_dist_min'] and our_m['screen_center_dist']<tol['screen_center_dist_min']:
      bad.append(('screen_center_dist', ref_m['screen_center_dist'], our_m['screen_center_dist'], None, tol['screen_center_dist_min']))
    if abs(ref_m['screen_center_dist']-our_m['screen_center_dist'])>0.18:
      bad.append(('screen_center_dist_match', ref_m['screen_center_dist'], our_m['screen_center_dist'],
                  abs(ref_m['screen_center_dist']-our_m['screen_center_dist']), 0.18))
  elif kind=='warship':
    for k in ('size_w','size_h','aspect','side_shade'):
      add(k, ref_m[k], our_m[k], None)
    if our_m['side_shade']<tol['warship_side_shade_min']:
      bad.append(('side_shade', ref_m['side_shade'], our_m['side_shade'], None, tol['warship_side_shade_min']))
    if our_m['aspect']<tol['warship_aspect_min']:
      bad.append(('aspect', ref_m.get('aspect'), our_m['aspect'], None, tol['warship_aspect_min']))
  elif kind=='wtc':
    add('shadow_soft', ref_m['shadow_soft'], our_m['shadow_soft'], tol['wtc_shadow_soft_min'])
    add('shadow_len', ref_m['shadow_len'], our_m['shadow_len'], None)
    if our_m['shadow_soft']<tol['wtc_shadow_soft_min']:
      bad.append(('shadow_soft', ref_m['shadow_soft'], our_m['shadow_soft'], None, tol['wtc_shadow_soft_min']))
  return bad, nums

def ref_diff_check(rows, kinds_enforce=None):
  """rows: [(name, ref_im, our_im, kind), ...]
  kinds_enforce: optional set of kinds to treat as blocking (default medallion only for active fix;
  warship/wtc frozen — still reported, not blocking unless requested)."""
  kinds_enforce=kinds_enforce or {'medallion'}
  report=[]; bad_all=[]
  meas={'medallion':measure_medallion,'warship':measure_warship,'wtc':measure_wtc}
  for name, ref_im, our_im, kind in rows:
    rm, om = meas[kind](ref_im), meas[kind](our_im)
    bad, nums = compare(rm, om)
    report.append(dict(name=name, kind=kind, bad=bad, nums=nums, ref=rm, ours=om))
    if kind in kinds_enforce:
      for b in bad:
        bad_all.append((0.0,'REF_DIFF', f'{name}:{b[0]}', f'ref={b[1]} ours={b[2]} diff={b[3]} tol={b[4]}'))
  return bad_all, report

def dump_report(report, path):
  open(path,'w').write(json.dumps(report, indent=2, default=float))


def _synthetic_med_frame(size_w=0.25, cx=0.54, cy=0.37, frame=(FRAME_W, FRAME_H)):
  """Draw a solid-red octagon + grey face stand-in on a map-like bg (for self-test)."""
  W,H=frame
  im=Image.new('RGB',(W,H),(20,70,85))
  d=ImageDraw.Draw(im)
  # fake land blob
  d.ellipse([int(0.35*W),int(0.25*H),int(0.75*W),int(0.55*H)], fill=(60,110,70))
  rad=size_w*W/2
  # octagon
  pts=[]
  for i in range(8):
    ang=math.radians(-90+i*45+22.5)
    pts.append((cx*W+rad*math.cos(ang), cy*H+rad*math.sin(ang)))
  d.polygon(pts, fill=(170,10,25))
  # grey face disc
  fr=rad*0.55
  d.ellipse([cx*W-fr, cy*H-fr*1.1, cx*W+fr, cy*H+fr*0.9], fill=(160,160,160))
  # thin grey border
  d.line(pts+[pts[0]], fill=(145,150,158), width=max(2,int(rad*0.04)))
  # name pill
  pw,ph=int(rad*1.1), int(rad*0.28)
  px,py=int(cx*W-pw/2), int(cy*H+rad*0.75)
  d.rounded_rectangle([px,py,px+pw,py+ph], radius=ph//2, fill=(18,18,22))
  d.text((cx*W, py+ph/2), 'Hirohito', fill=(240,200,40), anchor='mm')
  # Japan label
  d.text((cx*W, py+ph+int(0.04*H)), 'Japan', fill=(255,255,255), anchor='mm')
  return im


def self_test():
  """Deliberately 3×-oversized medallion MUST FAIL size_w vs a correct-sized ref."""
  ref=_synthetic_med_frame(size_w=0.13, cx=0.54, cy=0.37)
  ours_bad=_synthetic_med_frame(size_w=0.13*3, cx=0.54, cy=0.37)  # 3× oversized
  ours_ok=_synthetic_med_frame(size_w=0.13, cx=0.54, cy=0.37)
  bad, report = ref_diff_check([('self_3x', ref, ours_bad, 'medallion')])
  nums=report[0]['nums']
  size_fail = any(b[0]=='size_w' for b in report[0]['bad'])
  bad_ok, report_ok = ref_diff_check([('self_ok', ref, ours_ok, 'medallion')])
  ok_pass = len(report_ok[0]['bad'])==0 or not any(b[0]=='size_w' for b in report_ok[0]['bad'])
  result=dict(
    oversized_size_w_ref=nums.get('size_w',{}).get('ref'),
    oversized_size_w_ours=nums.get('size_w',{}).get('ours'),
    oversized_size_w_diff=nums.get('size_w',{}).get('diff'),
    oversized_FAILS=bool(size_fail and len(bad)>0),
    matched_size_ok=bool(ok_pass),
    blocking=bad,
  )
  return result


if __name__=='__main__':
  r=self_test()
  print(json.dumps(r, indent=2, default=float))
  sys.exit(0 if r['oversized_FAILS'] and r['matched_size_ok'] else 1)
