import { accessToken } from "/workspace/wt-upload/packages/upload/src/auth.ts";
import { writeFileSync } from "node:fs";
const t = await accessToken(); const B="https://www.googleapis.com/youtube/v3";
const H={Authorization:`Bearer ${t}`,"Content-Type":"application/json"};
const ti=await (await fetch(`https://oauth2.googleapis.com/tokeninfo?access_token=${t}`)).json();
if(!String(ti.scope).includes("force-ssl")){console.log("NO force-ssl:",ti.scope);process.exit(1);}
const g=async(u:string)=>{const r=await fetch(B+u,{headers:H});const j=await r.json();if(!r.ok)throw new Error(u+" "+JSON.stringify(j.error?.message));return j;};
const p=async(u:string,b:any)=>{const r=await fetch(B+u,{method:"POST",headers:H,body:JSON.stringify(b)});const j=await r.json();if(!r.ok)throw new Error(u+" "+JSON.stringify(j.error?.message));return j;};
const ch=(await g("/channels?part=snippet&mine=true")).items[0]; console.log("CHANNEL",ch.id,ch.snippet.customUrl);
const PL=[
["전화·문자 사기","기관 사칭 전화와 수상한 문자를 가려내는 법이에요.",["04srkh7fxog","DQJXysJkZuQ","cV_RtylT710","H1fNLjBOe1U"]],
["생활 안전·건강","음식, 약, 생활용품, 감염병을 공식 기준으로 짚어 줘요.",["4qQFinM8L_o","8oWhJl8s43g","fimH0TG_Q78","nuUKaoZxPBM","m2RVTn92Uh8"]],
["과학·우주","유명한 우주와 과학 장면 속 반전이에요.",["xg_YSN0LNU0","UojrfBWbetY","MkVSJPJlN3E","VdDQj0m9XAw","28KLM9olU0o","mDWHtTRZIXk","U02LZBZpDZc","tR_QRTRf-SQ","_ZdJGkU2iK4","VrpZLRHpxHY"]],
["역사·이슈","역사 속 실험과 명장면, 요즘 이슈의 숨은 사실이에요.",["7aXhs8FmapY","zYmB20ukV8A","HUY3943Idek","y0MWq9OsqkI","1GAhSoLwS0U","qjUkoVm2GXI","2skBD371Stg","GCclhv5wO6E","GYlRO7V4B8M","-7eKjUElbNc","q6yCPT23Ydw","bqCYMVm_-QU","9zwGPpF0jYQ"]]] as const;
const ex=(await g("/playlists?part=snippet&mine=true&maxResults=50")).items;
for(const [title,desc,vids] of PL){
  let pl=ex.find((x:any)=>x.snippet.title===title);
  if(!pl){pl=await p("/playlists?part=snippet,status",{snippet:{title,description:desc,defaultLanguage:"ko"},status:{privacyStatus:"public"}});console.log("CREATED",pl.id);} else console.log("EXISTS",pl.id);
  await new Promise(r=>setTimeout(r,15000));const have=new Set(((await g(`/playlistItems?part=contentDetails&maxResults=50&playlistId=${pl.id}`).catch(()=>({items:[]})))).items.map((i:any)=>i.contentDetails.videoId));
  let n=have.size;
  for(const v of vids){ if(have.has(v))continue; try{await p("/playlistItems?part=snippet",{snippet:{playlistId:pl.id,resourceId:{kind:"youtube#video",videoId:v}}});n++;}catch(e){console.log("FAIL add",v,String(e));} }
  console.log("PL",title,"| https://www.youtube.com/playlist?list="+pl.id,"|",n,"/",vids.length);
}
const C:Record<string,string>=JSON.parse(process.env.COMMENTS!);
const pend:any[]=[];
const vs=(await g(`/videos?part=status,snippet&id=${Object.keys(C).join(",")}`)).items;
for(const v of vs){ const txt=C[v.id];
  if(v.status.privacyStatus!=="public"){pend.push({videoId:v.id,title:v.snippet.title,status:v.status.privacyStatus,comment:txt});continue;}
  try{ const ct=await g(`/commentThreads?part=snippet&videoId=${v.id}&maxResults=100`);
    const mine=ct.items.find((c:any)=>c.snippet.topLevelComment.snippet.authorChannelId?.value===ch.id);
    if(mine){console.log("SKIP existing",v.id,mine.id);continue;}
    const r=await p("/commentThreads?part=snippet",{snippet:{videoId:v.id,topLevelComment:{snippet:{textOriginal:txt}}}});
    console.log("POSTED",v.id,r.id);
  }catch(e){console.log("FAIL comment",v.id,String(e));}
}
writeFileSync("/workspace/next6/pending_comments.json",JSON.stringify(pend,null,1));console.log("PENDING",pend.length);
