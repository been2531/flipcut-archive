"""wpac7_base.py: wpac7.jpg base (sea colour) = asia6 (z6) over world4 (z4), resampled onto the wpac7 Web-Mercator grid with a
feathered seam; land is replaced at preclean by wpac7_bmng.jpg (land_src='bmng'). Keeps the ocean colour identical to kor9/asia6/world4."""
import json,numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
J=json.load(open("wpac7.json")); w,h=J["w"],J["h"]
X=np.linspace(J["x0"],J["x1"],w,endpoint=False)+(J["x1"]-J["x0"])/w/2; Y=J["ytop"]-(np.arange(h)+0.5)*(J["ytop"]-J["ybot"])/h
def res(name):
    j=json.load(open(name+".json")); im=Image.open(name+".jpg").convert("RGB")
    sx=(J["x1"]-J["x0"])/(j["x1"]-j["x0"])*im.width/w; ox=(J["x0"]-j["x0"])/(j["x1"]-j["x0"])*im.width
    sy=(J["ytop"]-J["ybot"])/(j["ytop"]-j["ybot"])*im.height/h; oy=(j["ytop"]-J["ytop"])/(j["ytop"]-j["ybot"])*im.height
    return np.asarray(im.transform((w,h),Image.AFFINE,(sx,0,ox,0,sy,oy),resample=Image.BICUBIC)).astype(np.float32),j
a,ja=res("asia6"); b,_=res("world4")
dy=np.clip((Y-ja["ybot"])/0.02,0,1)[:,None]; dx=np.clip((ja["x1"]-X)/0.02,0,1)[None,:]*np.clip((X-ja["x0"])/0.02,0,1)[None,:]
f=(dy*dx)[...,None]
out=a*f+b*(1-f)
Image.fromarray(np.clip(out,0,255).astype(np.uint8)).save("wpac7.jpg",quality=93); print("ok",out.shape)
# smooth the open ocean (world4/asia6 bathymetry tint is z4-z6: upsampled it shows blotches) -> soft depth gradient
import cv2
bm=np.asarray(Image.open("wpac7_bmng.jpg").convert("RGB")).astype(np.float32)
land=(bm.mean(2)>22).astype(np.uint8); land=cv2.dilate(land,np.ones((9,9),np.uint8))
sea=(1-land).astype(np.float32)
num=cv2.GaussianBlur(out*sea[...,None],(0,0),28); den=cv2.GaussianBlur(sea,(0,0),28)[...,None]
sm=num/np.maximum(den,1e-3)

far=cv2.erode((1-land),np.ones((25,25),np.uint8)).astype(np.float32); far=cv2.GaussianBlur(far,(0,0),10)[...,None]
out2=out*(1-far)+sm*far
Image.fromarray(np.clip(out2,0,255).astype(np.uint8)).save("wpac7.jpg",quality=93); print("smoothed sea")
