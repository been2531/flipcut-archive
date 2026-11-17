import re,sys
e,k,dur=sys.argv[1],sys.argv[2],sys.argv[3]
s=open('/workspace/xshorts/READY.md').read()
m=re.search(rf"(### {k} [^\n]*)\n(.*?)(?=\n### |\Z)",s,re.S); body=m.group(2)
nb=re.sub(r"- Path KO: (.*)\n- Path EN: (.*)\n",lambda x:f"- **FILE (post this): /workspace/xshorts/out/v5/ep{e}_bi.mp4 ({dur}s)** — English narration + EN/KO dual subtitles\n- Superseded (kept, do not post): KO {x.group(1)}; EN {x.group(2)}\n",body,count=1)
assert nb!=body
s=s.replace(body,nb); open('/workspace/xshorts/READY.md','w').write(s)
