import { accessToken } from "/workspace/wt-upload/packages/upload/src/auth.ts";
import { readFileSync, writeFileSync } from "node:fs";
const t = await accessToken(); const B="https://www.googleapis.com/youtube/v3";
const H={Authorization:`Bearer ${t}`,"Content-Type":"application/json"};
const g=async(u:string)=>{const r=await fetch(B+u,{headers:H});const j=await r.json();if(!r.ok)throw new Error(u+" "+JSON.stringify(j.error?.message));return j;};
const p=async(u:string,b:any)=>{const r=await fetch(B+u,{method:"POST",headers:H,body:JSON.stringify(b)});const j=await r.json();if(!r.ok)throw new Error(u+" "+JSON.stringify(j.error?.message));return j;};
const ch=(await g("/channels?part=snippet&mine=true")).items[0]; console.log("CHANNEL",ch.id);
const F="/workspace/next6/pending_comments.json";
const pend:any[]=JSON.parse(readFileSync(F,"utf8"));
const vs=(await g(`/videos?part=status,snippet&id=${pend.map(x=>x.videoId).join(",")}`)).items;
const byId=new Map(vs.map((v:any)=>[v.id,v]));
const left:any[]=[];
for(const e of pend){ const v:any=byId.get(e.videoId);
  if(!v){console.log("MISSING",e.videoId);left.push(e);continue;}
  e.status=v.status.privacyStatus; if(v.status.publishAt) e.publishAt=v.status.publishAt;
  if(e.status!=="public"){console.log("STILL",e.status,e.videoId,v.status.publishAt||"",v.snippet.title);left.push(e);continue;}
  try{ const ct=await g(`/commentThreads?part=snippet&videoId=${e.videoId}&maxResults=100`);
    const mine=ct.items.find((c:any)=>c.snippet.topLevelComment.snippet.authorChannelId?.value===ch.id);
    if(mine){console.log("SKIP existing",e.videoId,mine.id,v.snippet.title);continue;}
    const r=await p("/commentThreads?part=snippet",{snippet:{videoId:e.videoId,topLevelComment:{snippet:{textOriginal:e.comment}}}});
    console.log("POSTED",e.videoId,r.id,v.snippet.title);
  }catch(err){console.log("FAIL comment",e.videoId,String(err));left.push(e);}
}
writeFileSync(F,JSON.stringify(left,null,1));console.log("PENDING",left.length);
