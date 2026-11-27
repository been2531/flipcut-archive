#!/bin/bash
cd /workspace/next6/eng_test
for s in alaska-purchase egypt-nile-ribbon spain-africa-cities; do
  echo "=== $s $(date +%T)"; python3 /workspace/next6/eng_test/ggt_template/ggt_build.py build $s; echo "EXIT $s $?"
done
