#!/bin/bash
# usage: dl.sh hf_id sceneN
cd /workspace/xshorts/v5_bg/ep09
curl -s -o $2.png https://d8j0ntlcm91z4.cloudfront.net/user_3KYCKdTqjwuzjrNWoghdqya8UkO/$1.png
python3 -c "
from PIL import Image,ImageStat as S
im=Image.open('$2.png');print(im.size,S.Stat(im.convert('L')).mean)
im.resize((360,640)).save('/tmp/$2.jpg')"
