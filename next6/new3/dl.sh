#!/bin/bash
# usage: dl.sh ep code hf_id
d=/workspace/next6/new3/img/$1; mkdir -p $d
curl -s -o $d/$2.png https://d8j0ntlcm91z4.cloudfront.net/user_3KYCKdTqjwuzjrNWoghdqya8UkO/$3.png
python3 -c "
from PIL import Image
i=Image.open('$d/$2.png');print(i.size);i.thumbnail((420,750));i.save('/tmp/$2_s.png')"
