import sys,json
sys.argv=['x']
exec(open('/workspace/ref_cmp/rhythm2.py').read().split('out={}')[0])      # defines analyze()
exec(open('/workspace/ref_cmp/feel.py').read().split('out={}')[0])          # defines run()
O='/workspace/ggt_learning_test_output/'
V=[('v8c (11-26 02:25)',O+'full_redsea_bab_el_mandeb_v8c.mp4'),('pr22 (11-27 09:39)',O+'upload_pr22/red_sea.mp4'),('pr_fix (11-27 13:53)',O+'upload_pr_fix/red_sea.mp4'),
 ('pr25 (11-28 14:29)',O+'upload_pr25/red_sea.mp4'),('pr25c final (11-28 18:54)',O+'upload_pr25c/final/red_sea.mp4'),('CI 46160559143 (37311e2)',"/workspace/ci_run46160559143/red_sea.mp4"),
 ('dispatch 46214952304 (8853a62)','/workspace/ci_run46214952304/red_sea.mp4'),('#26 PR run 46229268084 (1ed0c07)','/workspace/ci_run46229268084/red_sea.mp4')]
out={}
for n,p in V:
    r=analyze(p); f=run(n,p); out[n]={**r,**f}
    json.dump(out,open('/workspace/ref_cmp/version_metrics.json','w'),indent=1); print(n,'ok',flush=True)
print('done',flush=True)
