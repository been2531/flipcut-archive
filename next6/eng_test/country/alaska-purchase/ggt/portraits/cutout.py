import cv2, numpy as np, json
from PIL import Image, ImageOps, ImageEnhance
from scipy.ndimage import binary_fill_holes
def cutout(src,box,head,sh,out,body_mode='sil'):
    im=ImageOps.grayscale(Image.open(src).convert('RGB').crop(box)).convert('RGB'); a=np.array(im); h,w=a.shape[:2]
    S=np.zeros((h,w),np.uint8); cx,cy,rx,ry=head
    cv2.ellipse(S,(int(cx*w),int(cy*h)),(int(rx*w),int(ry*h)),0,0,360,255,-1)
    ty,tw,bw,sx=sh; cv2.fillPoly(S,[np.array([(int((sx-tw)*w),int(ty*h)),(int((sx+tw)*w),int(ty*h)),(int((sx+bw)*w),h),(int((sx-bw)*w),h)])],255)
    S=cv2.GaussianBlur(S,(0,0),w*0.02); S=(S>127).astype(np.uint8)*255
    m=np.where(S>0,cv2.GC_PR_FGD,cv2.GC_BGD).astype(np.uint8)
    cv2.ellipse(m,(int(cx*w),int(cy*h)),(int(rx*w*0.55),int(ry*h*0.55)),0,0,360,cv2.GC_FGD,-1)
    bg=np.zeros((1,65)); fg=np.zeros((1,65)); cv2.grabCut(a,m,None,bg,fg,5,cv2.GC_INIT_WITH_MASK)
    al=((m==1)|(m==3)); n,lab,st,_=cv2.connectedComponentsWithStats(al.astype(np.uint8))
    if n>1: al=lab==(1+np.argmax(st[1:,4]))
    # shoulders region trust silhouette (bodies vs dark bg are unreliable); head region trust grabcut
    body=np.zeros_like(S); body[int(ty*h)+int(0.04*h):,:]=1
    if body_mode=='sil': al=np.where(body>0,S>0,al)
    else: al=al&(S>0)
    al=binary_fill_holes(al).astype(np.uint8)*255
    al=cv2.morphologyEx(al,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9)))
    al=cv2.morphologyEx(al,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(21,21)))
    al=cv2.GaussianBlur(al,(0,0),1.2)
    g=ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(1.05)).enhance(1.3).convert('RGBA'); g.putalpha(Image.fromarray(al)); g=g.crop(g.getbbox()); g.save(out); return g
P={'seward':((430,380,960,1050),(.56,.33,.34,.30),(.63,.30,.50,.55),'gc'),
   'alexander2':((60,90,1150,950),(.45,.33,.21,.32),(.64,.30,.50,.48),'sil'),
   'stoeckl':((300,300,1080,1050),(.46,.31,.24,.31),(.61,.30,.50,.48),'gc')}
if __name__=='__main__':
    for n,(b,hd,sh,bm) in P.items(): cutout(n+'_src.jpg',b,hd,sh,n+'_cut.png',bm)
    json.dump({n:dict(crop=b,head=hd,shoulders=sh,method='grabCut head + hand silhouette body, greyscale') for n,(b,hd,sh,bm) in P.items()},open('cut_params.json','w'),indent=1)
