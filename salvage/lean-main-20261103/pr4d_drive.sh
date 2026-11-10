#!/bin/bash
cd /workspace/lean_main/next6/eng_test
export FLIPCUT_ROOT=/workspace/lean_main/next6 FC_CACHE=/tmp/fc FC_RENDER_PROFILE=1
FC=geo_template/flipcut.py
T0=$(date +%s.%N); echo "start $(date +%T)"
run(){ echo "=== flipcut build $* $(date +%T)"; nice -n 19 python3 $FC build almost-touch-countdown-lean "$@"; echo "=== rc=$? $(date +%T)"; }
run
# continue past gates without re-running render twice
for st in factcheck render; do
  last=$(python3 -c "import json;j=json.load(open('country/almost-touch-countdown-lean/ggt/qc/flipcut_stages.json'));print(list(j.get('_last_build',{}).get('stages',{}))[-1] if j.get('_last_build') else '')" 2>/dev/null)
  echo "last stage: $last"
done
T1=$(date +%s.%N); echo "end $(date +%T) wall=$(echo "$T1-$T0"|bc)"
