import { accessToken } from "/workspace/wt-upload/packages/upload/src/auth.ts";
import { writeFileSync } from "node:fs";
const out = process.argv[2];
const t = await accessToken(); const B="https://www.googleapis.com/youtube/v3";
const H={Authorization:`Bearer ${t}`};
const g=async(u:string)=>{const r=await fetch(B+u,{headers:H});const j=await r.json();if(!r.ok)throw new Error(u+" "+JSON.stringify(j.error?.message));return j;};
const ch=(await g("/channels?part=snippet,contentDetails&mine=true")).items[0];
console.log("CHANNEL",ch.id,ch.snippet.customUrl);
const up=ch.contentDetails.relatedPlaylists.uploads;
let ids:string[]=[]; let pt="";
do{ const j=await g(`/playlistItems?part=contentDetails&maxResults=50&playlistId=${up}${pt?`&pageToken=${pt}`:""}`); ids.push(...j.items.map((i:any)=>i.contentDetails.videoId)); pt=j.nextPageToken||""; }while(pt);
const rows:any[]=[];
for(let i=0;i<ids.length;i+=50){ const j=await g(`/videos?part=snippet,status,statistics&id=${ids.slice(i,i+50).join(",")}`);
  for(const v of j.items) rows.push({id:v.id,title:v.snippet.title,privacyStatus:v.status.privacyStatus,publishAt:v.status.publishAt??null,viewCount:Number(v.statistics?.viewCount??0),publishedAt:v.snippet.publishedAt,status:v.status}); }
writeFileSync(out,JSON.stringify({channel:ch.id,takenAt:new Date().toISOString(),count:rows.length,videos:rows},null,1));
const c:Record<string,number>={}; for(const r of rows)c[r.privacyStatus]=(c[r.privacyStatus]||0)+1;
console.log("TOTAL",rows.length,JSON.stringify(c));
for(const r of rows.filter(r=>r.privacyStatus==="public")) console.log("PUBLIC",r.id,r.viewCount,r.title);
