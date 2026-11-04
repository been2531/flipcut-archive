import sys
from PIL import Image
fs=sys.argv[2:]; ims=[Image.open(f).resize((540,960)) for f in fs]; o=Image.new('RGB',(540*len(ims),960)); [o.paste(im,(i*540,0)) for i,im in enumerate(ims)]; o.save(sys.argv[1],quality=88)
