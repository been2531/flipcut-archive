cd /workspace/next6/eng_test/country/netherlands-maeslant/ggt; V=netherlands-maeslant.mp4; M=/workspace/next6/eng_test/research1021/motion2
echo "## motion"; python3 motion_qc.py $V qc/motion.json 2>&1 | tail -4
echo "## seam"; python3 sharp_seam.py $V ../netherlands-maeslant_v2_backup.mp4 2>&1 | tail -4
echo "## loud"; ffmpeg -nostats -i $V -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I|LRA|Peak):"
echo "## streak"; /workspace/venv-cv/bin/python /workspace/next6/eng_test/geo_template/streak_qc.py $V /workspace/next6/eng_test/research1021/ggt/ulmKClgP85g.mp4 2 qc/streak.json 2>&1 | tail -1
echo "## cam"; /workspace/venv-cv/bin/python $M/camprof.py $V $M/cam_ours_nl_t1.json >/dev/null 2>&1; cd $M && python3 camstats.py cam_ours_nl_t1.json 2>&1 | tail -1
cd /workspace/next6/eng_test/country/netherlands-maeslant/ggt; mkdir -p qc/sheets; for k in 0 1 2 3; do ffmpeg -v error -y -ss $((k*16)) -t 16 -i $V -vf "fps=2,scale=180:320,tile=8x4" -frames:v 1 qc/sheets/half_$k.jpg; done
ffmpeg -v error -y -i $V -vf scale=720:1280 -c:v libx264 -b:v 3000k -preset slow -c:a aac -b:a 128k qc/netherlands-maeslant_preview720.mp4
echo QCDONE
