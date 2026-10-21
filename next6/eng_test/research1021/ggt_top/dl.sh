cd /workspace/next6/eng_test/research1021/ggt_top
for id in $(cat top.txt); do
 ( mkdir -p $id && cd $id && [ -f ref.mp4 ] || yt-dlp -q --remote-components ejs:github --extractor-args "youtube:player_client=web_safari,ios,mweb" -f "bv*+ba/b" -o "ref.%(ext)s" --write-auto-subs --sub-langs en --sub-format json3 --no-warnings "https://www.youtube.com/shorts/$id" ; echo done $id ) &
done; wait; echo ALLDONE
