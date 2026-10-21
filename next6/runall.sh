set -e
cd /workspace/wt-pair1
for s in app-112 refund-sms parcel-sms mat-fold egg-shell flu-insure; do
  echo "=== $s"
  SUPERTONIC_PY=/workspace/venv-supertonic/bin/python bash video/projects/$s/generate-source.sh
  npm run -s render -- video/projects/$s/$s.clip.json --date=2026-10-14
done
echo ALLDONE
