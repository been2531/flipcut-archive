import { accessToken } from "/workspace/wt-upload/packages/upload/src/auth.ts";
import { readFileSync, writeFileSync } from "node:fs";
const snap=JSON.parse(readFileSync("/workspace/next6/privacy_snapshot_20261021.json","utf8"));
const t = await accessToken(); const B="https://www.googleapis.com/youtube/v3";
const H={Authorization:`Bearer ${t}`,"Content-Type":"application/json"};
const res:any[]=[];
for(const v of snap.videos.filter((x:any)=>x.privacyStatus==="public")){
  const s=v.status; const st:any={privacyStatus:"private"};
  for(const k of ["embeddable","license","publicStatsViewable","selfDeclaredMadeForKids","containsSyntheticMedia"]) if(s[k]!==undefined) st[k]=s[k];
  const r=await fetch(B+"/videos?part=status",{method:"PUT",headers:H,body:JSON.stringify({id:v.id,status:st})});
  const j=await r.json();
  if(r.ok){console.log("OK",v.id,j.status.privacyStatus);res.push({id:v.id,ok:true});}
  else{console.log("FAIL",v.id,r.status,j.error?.message);res.push({id:v.id,ok:false,err:j.error?.message});
    if(String(j.error?.message).toLowerCase().includes("quota"))break;}
}
writeFileSync("/workspace/next6/privacy_switch_result_20261021.json",JSON.stringify(res,null,1));
console.log("DONE ok",res.filter(r=>r.ok).length,"fail",res.filter(r=>!r.ok).length);
