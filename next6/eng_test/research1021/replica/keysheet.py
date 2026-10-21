from PIL import Image,ImageDraw
T=[0,0.5,1.5,3,6,8.5,9.5,11.25,12.5,14,16.5,19,20.5,22.5,24,26,28,30,33,36,38,40,43,46,48.5,50.5,52.5,54.5,56.5,59,61.5,64,66,68.5,70.5,72.5]
cw,ch=240,427
for p in range(3):
    sh=Image.new('RGB',(cw*6,ch*2),'black'); d=ImageDraw.Draw(sh)
    for j,t in enumerate(T[p*12:(p+1)*12]):
        im=Image.open(f'orig_frames/f_{int(t*4)+1:04d}.jpg').resize((cw,ch))
        x,y=(j%6)*cw,(j//6)*ch; sh.paste(im,(x,y)); d.rectangle([x,y,x+50,y+18],fill='black'); d.text((x+3,y+3),f'{t}s',fill='yellow')
    sh.save(f'strips/key_{p}.jpg',quality=88)
