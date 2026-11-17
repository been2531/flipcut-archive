import sys,time
from PIL import Image
from rembg import remove, new_session
src=sys.argv[1]
im=Image.open(src).convert("RGB"); im.thumbnail((1440,2560))
for m in ["isnet-general-use","u2net","birefnet-general-lite"]:
    t=time.time()
    try:
        s=new_session(m)
        out=remove(im,session=s,alpha_matting=False,post_process_mask=True)
        out.save(f"cut_{m}.png")
        # preview on magenta + checker
        bg=Image.new("RGBA",out.size,(255,0,255,255)); bg.alpha_composite(out); bg.convert("RGB").resize((360,640)).save(f"prev_{m}.jpg")
        print(m,"ok",round(time.time()-t,1),"s")
    except Exception as e: print(m,"fail",e)
