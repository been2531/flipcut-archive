import subprocess,numpy as np,json,sys
O='/workspace/ggt_learning_test_output/'
V={'v8c':O+'full_redsea_bab_el_mandeb_v8c.mp4','pr22':O+'upload_pr22/red_sea.mp4','prfix':O+'upload_pr_fix/red_sea.mp4','pr25':O+'upload_pr25/red_sea.mp4','pr25b':O+'upload_pr25b/red_sea.mp4','pr25c':O+'upload_pr25c/final/red_sea.mp4','ci':'/workspace/ci_run46160559143/red_sea.mp4'}
W,H=135,240
def fr(p):
    pr=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-i',p,'-vf',f'fps=1,scale={W}:{H}','-f','rawvideo','-pix_fmt','gray','-'],stdout=subprocess.PIPE)
    out=[];n=W*H
    while True:
        b=pr.stdout.read(n)
        if len(b)<n:break
        out.append(np.frombuffer(b,np.uint8).astype(np.float32))
    return out
F={k:fr(p) for k,p in V.items()}
res={}
for a,b in [('pr22','prfix'),('prfix','pr25'),('pr25','pr25b'),('pr25b','pr25c'),('pr25c','ci'),('prfix','ci')]:
    n=min(len(F[a]),len(F[b])); d=[float(np.mean(np.abs(F[a][i]-F[b][i]))) for i in range(n)]
    res[f'{a}->{b}']=d
    print(a,b,'median',round(float(np.median(d)),2),'p90',round(float(np.percentile(d,90)),2),'t>8:',[i for i,x in enumerate(d) if x>8][:30])
json.dump(res,open('scene_diff.json','w'))
