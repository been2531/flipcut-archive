#!/bin/bash
# side-by-side: ours v2 | ours v3 | reference  (internal QC only; ~15 s, 1080x660)
R=/workspace/research/ggt_refs; C=/workspace/next6/eng_test/country; F="/usr/share/fonts/truetype/sand-box/google/Archivo Black/ArchivoBlack-Regular.ttf"
mk(){ s=$1; t0=$2; ref=$3; r0=$4; rn=$5
 ffmpeg -v error -y -ss $t0 -t 15 -i $R/ours_${s}_v2.mp4 -ss $t0 -t 15 -i $C/$s/$s.mp4 -ss $r0 -t 15 -i $ref \
 -filter_complex "[0:v]fps=30,scale=360:640,setsar=1,drawtext=fontfile='$F':text='v2':x=10:y=8:fontsize=26:fontcolor=white:borderw=3[a];\
[1:v]fps=30,scale=360:640,setsar=1,drawtext=fontfile='$F':text='v3':x=10:y=8:fontsize=26:fontcolor=yellow:borderw=3[b];\
[2:v]fps=30,scale=360:640:force_original_aspect_ratio=decrease,pad=360:640:(ow-iw)/2:(oh-ih)/2,setsar=1,drawtext=fontfile='$F':text='$rn':x=10:y=8:fontsize=22:fontcolor=white:borderw=3[c];\
[a][b][c]hstack=3[v]" -map "[v]" -map 1:a -c:v libx264 -crf 22 -preset medium -c:a aac -b:a 128k -t 15 $R/anim/compare_${s}.mp4
 echo "$s $?"; }
mk alaska-purchase 36 $R/anim/ref3_h264.mp4 40 'ref3 Coggnize'
mk egypt-nile-ribbon 38 $R/ref_mB1U5W8nwTg.mp4 5 'ref GGT'
mk spain-africa-cities 39.5 $R/ref2_sBbMTPhw91U.mp4 2 'ref2 Coggnize'
