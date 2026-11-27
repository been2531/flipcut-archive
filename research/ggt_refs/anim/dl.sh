#!/bin/bash
# download one Short with client fallback; $1=id $2=prefix
id=$1; pre=$2
for c in default tv ios mweb web_safari android tv_embedded; do
  ea=(); [ "$c" != default ] && ea=(--extractor-args "youtube:player_client=$c")
  timeout 150 yt-dlp -q --no-warnings "${ea[@]}" -f "bv*[height<=1920][ext=mp4]+ba[ext=m4a]/b[ext=mp4]/b" --merge-output-format mp4 --write-info-json --write-auto-subs --sub-langs "en.*,en" --sub-format json3 -o "${pre}_${id}.%(ext)s" "https://www.youtube.com/shorts/$id" 2>&1 | tail -2
  [ -s "${pre}_${id}.mp4" ] && { echo "OK $id client=$c"; exit 0; }
  echo "fail $id client=$c"; sleep 25
done
exit 1
