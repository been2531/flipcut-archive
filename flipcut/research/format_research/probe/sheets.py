import json, os
from PIL import Image, ImageDraw, ImageOps
man=json.load(open("probe/thumbs_manifest.json"))
os.makedirs("probe/sheets", exist_ok=True)
H=260
cols=["frame0","oar1","oar2"]
for ch, rows in man.items():
    tiles=[]
    for r in rows:
        row=[]
        for c in cols:
            p=r["files"].get(c)
            if p and os.path.exists(p):
                im=Image.open(p).convert("RGB")
                im=im.resize((int(im.width*H/im.height),H))
            else:
                im=Image.new("RGB",(int(H*9/16),H),"gray")
            row.append(im)
        tiles.append((r["video_id"],row))
    w=sum(t.width for t in tiles[0][1])+8*(len(cols)+1)
    sheet=Image.new("RGB",(w, (H+26)*len(tiles)+10),"white")
    d=ImageDraw.Draw(sheet)
    for i,(vid,row) in enumerate(tiles):
        x=8; y=i*(H+26)+22
        for name,im in zip(cols,row):
            sheet.paste(im,(x,y)); d.text((x, y-16), f"{vid} {name}", fill="black"); x+=im.width+8
    sheet.save(f"probe/sheets/{ch}.png")
    print(ch, sheet.size)
