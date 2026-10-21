"""Real-ESRGAN x4plus (RRDBNet) CPU inference, tiled. usage: esrgan.py out_dir img1 img2 ...  -> out_dir/<name>_x4.png"""
import sys,os,torch,torch.nn as nn,torch.nn.functional as F,numpy as np
from PIL import Image
torch.set_num_threads(8)
class RDB(nn.Module):
    def __init__(s,nf=64,gc=32):
        super().__init__(); s.conv1=nn.Conv2d(nf,gc,3,1,1); s.conv2=nn.Conv2d(nf+gc,gc,3,1,1); s.conv3=nn.Conv2d(nf+2*gc,gc,3,1,1)
        s.conv4=nn.Conv2d(nf+3*gc,gc,3,1,1); s.conv5=nn.Conv2d(nf+4*gc,nf,3,1,1); s.l=nn.LeakyReLU(0.2,True)
    def forward(s,x):
        x1=s.l(s.conv1(x)); x2=s.l(s.conv2(torch.cat((x,x1),1))); x3=s.l(s.conv3(torch.cat((x,x1,x2),1)))
        x4=s.l(s.conv4(torch.cat((x,x1,x2,x3),1))); x5=s.conv5(torch.cat((x,x1,x2,x3,x4),1)); return x5*0.2+x
class RRDB(nn.Module):
    def __init__(s,nf): super().__init__(); s.rdb1=RDB(nf); s.rdb2=RDB(nf); s.rdb3=RDB(nf)
    def forward(s,x): return s.rdb3(s.rdb2(s.rdb1(x)))*0.2+x
class RRDBNet(nn.Module):
    def __init__(s,nf=64,nb=23):
        super().__init__(); s.conv_first=nn.Conv2d(3,nf,3,1,1); s.body=nn.Sequential(*[RRDB(nf) for _ in range(nb)]); s.conv_body=nn.Conv2d(nf,nf,3,1,1)
        s.conv_up1=nn.Conv2d(nf,nf,3,1,1); s.conv_up2=nn.Conv2d(nf,nf,3,1,1); s.conv_hr=nn.Conv2d(nf,nf,3,1,1); s.conv_last=nn.Conv2d(nf,3,3,1,1); s.l=nn.LeakyReLU(0.2,True)
    def forward(s,x):
        f=s.conv_first(x); f=f+s.conv_body(s.body(f))
        f=s.l(s.conv_up1(F.interpolate(f,scale_factor=2,mode="nearest"))); f=s.l(s.conv_up2(F.interpolate(f,scale_factor=2,mode="nearest")))
        return s.conv_last(s.l(s.conv_hr(f)))
m=RRDBNet(); sd=torch.load("/workspace/models/RealESRGAN_x4plus.pth",map_location="cpu"); sd=sd.get("params_ema",sd.get("params",sd)); m.load_state_dict(sd,strict=True); m.eval()
out=sys.argv[1]; T=192; P=16
for f in sys.argv[2:]:
    nm=os.path.splitext(os.path.basename(f))[0]; dst=f"{out}/{nm}_x4.png"
    if os.path.exists(dst): continue
    x=torch.from_numpy(np.asarray(Image.open(f).convert("RGB")).astype(np.float32)/255).permute(2,0,1)[None]
    _,_,h,w=x.shape; y=torch.zeros(1,3,h*4,w*4)
    with torch.no_grad():
        for i in range(0,h,T):
            for j in range(0,w,T):
                i0,j0=max(i-P,0),max(j-P,0); i1,j1=min(i+T+P,h),min(j+T+P,w)
                o=m(x[:,:,i0:i1,j0:j1])
                y[:,:,i*4:min(i+T,h)*4,j*4:min(j+T,w)*4]=o[:,:,(i-i0)*4:(i-i0+min(T,h-i))*4,(j-j0)*4:(j-j0+min(T,w-j))*4]
            print(nm,i,"/",h,flush=True)
    Image.fromarray((y[0].clamp(0,1).permute(1,2,0).numpy()*255+0.5).astype(np.uint8)).save(dst); print("wrote",dst,flush=True)
