"""REF_DIFF — blocking geometric compare of ref crop vs ours on comparison sheets.

Used before any ICON_SYSTEM / prop QC sheet is emailed. Fail = mismatch beyond tolerance.
Measures (as fractions of W/H unless noted):
  - anchor centroid cx/cy; offset from country centroid
  - size_w (frac of W)
  - face/bust framing (face_top / face_bot / face_cy within frame)
  - border_w
  - label stack: pill_dy, label_dy relative to frame centre
  - screen_center_dist (must stay off-centre when ref is)
  - warship side_shade / aspect (extrusion depth proxy)
  - wtc shadow_soft / shadow_len
"""
from __future__ import annotations
import math, json
from PIL import Image
import numpy as np

TOL = dict(
  centroid_xy=0.07,
  size_w=0.10,
  face_top=0.14,
  face_bot=0.16,
  face_cy=0.12,
  pill_dy=0.06,
  label_dy=0.10,
  offset_from_country_xy=0.12,
  screen_center_dist_min=0.05,
  full_cx=0.08,
  full_cy=0.08,
  border_w=0.02,
  warship_side_shade_min=0.35,
  warship_aspect_min=2.0,
  wtc_shadow_soft_min=0.25,
)

def _arr(im):
  im=im.convert('RGB'); a=np.asarray(im).astype(np.float32)
  return im.size[0], im.size[1], a[:,:,0], a[:,:,1], a[:,:,2]

def measure_medallion(im):
  W,H,r,g,b=_arr(im)
  sat=np.abs(r-g)+np.abs(g-b)+np.abs(r-b)
  yel=((r>185)&(g>155)&(b<130)&(r>b+40)&(g>b+30))
  yel[int(H*0.58):,:]=False
  ys,xs=np.where(yel)
  if len(xs)<20:
    yel=((r>185)&(g>155)&(b<130)&(r>b+40)); ys,xs=np.where(yel)
  if len(xs)<10:
    pill_x,pill_y=W*0.5, H*0.42
  else:
    nx,ny=max(8,W//50), max(8,H//50)
    H2,xe,ye=np.histogram2d(xs,ys,bins=(nx,ny))
    jx,jy=np.unravel_index(int(H2.argmax()), H2.shape)
    pill_x=0.5*(xe[jx]+xe[jx+1]); pill_y=0.5*(ye[jy]+ye[jy+1])
  yy,xx=np.mgrid[0:H,0:W]
  cx0,cy0=pill_x, pill_y-0.09*H
  red=((r>120)&(r>g+35)&(r>b+35))
  port=((sat<95)&(r>35)&(r<215)&(g>30)&(b>30))
  best=(0.0, 0.12*min(W,H), cx0, cy0)
  step=max(2, min(W,H)//70)
  for rad in range(int(0.07*min(W,H)), int(0.30*min(W,H)), step):
    m=(np.sqrt((xx-cx0)**2+(yy-cy0)**2)<=rad)
    sc=float(((red|port)&m).mean()) if m.any() else 0.0
    if sc>best[0]: best=(sc, float(rad), cx0, cy0)
  _,rad,cx,cy=best
  m=np.sqrt((xx-cx)**2+(yy-cy)**2)<=rad*1.08
  sel=(red|port)&m; ys2,xs2=np.where(sel)
  if len(xs2)>40:
    cx,cy=float(xs2.mean()), float(ys2.mean())
    rad=float(np.percentile(np.sqrt((xs2-cx)**2+(ys2-cy)**2), 90))
  inside=np.sqrt((xx-cx)**2+(yy-cy)**2)<=rad*0.90
  face=((r>85)&(g>65)&(b>55)&(sat<110))&inside
  fys,_=np.where(face)
  if len(fys)>15:
    top=cy-rad; span=max(1.0,2*rad)
    face_top=(float(fys.min())-top)/span
    face_bot=(float(fys.max())-top)/span
    face_cy=(float(fys.mean())-top)/span
  else:
    face_top,face_bot,face_cy=0.12,0.75,0.40
  redt=((r>145)&(r>g+45)&(r>b+45)&(g<155))
  rys,rxs=np.where(redt)
  if len(rxs)>80:
    country_cx,country_cy=float(rxs.mean())/W, float(rys.mean())/H
  else:
    country_cx,country_cy=0.55,0.40
  white=((r>215)&(g>215)&(b>215))
  band=white.copy(); band[:int(pill_y+2),:]=False; band[int(min(H-1,pill_y+0.18*H)):,:]=False
  wys,wxs=np.where(band)
  if len(wxs)>15:
    wt=np.exp(-((wxs-pill_x)/(0.15*W+1e-6))**2)
    label_cx=float(np.average(wxs,weights=wt)); label_cy=float(np.average(wys,weights=wt))
  else:
    label_cx,label_cy=pill_x, pill_y+0.07*H
  outer=(np.sqrt((xx-cx)**2+(yy-cy)**2)>=rad*0.85)&(np.sqrt((xx-cx)**2+(yy-cy)**2)<=rad*1.05)
  border_w=float(rad*0.03)/W
  if outer.any() and float(red[outer].mean())>0.25:
    border_w=float(rad*0.12)/W
  return dict(
    kind='medallion',
    cx=cx/W, cy=cy/H, size_w=(2*rad)/W, size_h=(2*rad)/H,
    face_top=face_top, face_bot=face_bot, face_cy=face_cy,
    pill_cx=pill_x/W, pill_cy=pill_y/H, pill_dy=(pill_y-cy)/H,
    label_cx=label_cx/W, label_cy=label_cy/H, label_dy=(label_cy-cy)/H,
    country_cx=country_cx, country_cy=country_cy,
    offset_from_country_x=cx/W-country_cx, offset_from_country_y=cy/H-country_cy,
    screen_center_dist=math.hypot(cx/W-0.5, cy/H-0.5),
    border_w=border_w,
  )


def measure_full_frame_medallion(im):
  """Placement in the full phone frame (the user-visible off-centre check)."""
  m=measure_medallion(im)
  W,H=im.size if hasattr(im,'size') else (1,1)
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
    for k,tk in (('size_w','size_w'),('face_top','face_top'),('face_bot','face_bot'),('face_cy','face_cy'),
                 ('pill_dy','pill_dy'),('label_dy','label_dy'),('border_w','border_w')):
      d=add(k, ref_m[k], our_m[k], tol[tk])
      if d is not None and d>tol[tk]: bad.append((k, ref_m[k], our_m[k], d, tol[tk]))
    # country offset only blocking when both sides detected a real territory tint (not the 0.55/0.40 fallback)
    country_ok = not (abs(ref_m.get('country_cx',0.55)-0.55)<1e-6 and abs(ref_m.get('country_cy',0.40)-0.40)<1e-6) \
                 and not (abs(our_m.get('country_cx',0.55)-0.55)<1e-6 and abs(our_m.get('country_cy',0.40)-0.40)<1e-6)
    for k in ('offset_from_country_x','offset_from_country_y'):
      d=add(k, ref_m[k], our_m[k], tol['offset_from_country_xy'])
      if country_ok and d is not None and d>tol['offset_from_country_xy']:
        bad.append((k, ref_m[k], our_m[k], d, tol['offset_from_country_xy']))
    add('screen_center_dist', ref_m['screen_center_dist'], our_m['screen_center_dist'], tol['screen_center_dist_min'])
    if ref_m['screen_center_dist']>=tol['screen_center_dist_min'] and our_m['screen_center_dist']<tol['screen_center_dist_min']:
      bad.append(('screen_center_dist', ref_m['screen_center_dist'], our_m['screen_center_dist'], None, tol['screen_center_dist_min']))
    # relative off-centre magnitude should be comparable (not merely "non-zero")
    if 'screen_center_dist' in ref_m and abs(ref_m['screen_center_dist']-our_m['screen_center_dist'])>0.18:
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
  kinds_enforce: optional set of kinds to treat as blocking (default all).
  Returns (blocking_list, report)."""
  kinds_enforce=kinds_enforce or {'medallion','warship','wtc'}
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
