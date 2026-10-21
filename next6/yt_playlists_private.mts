import { accessToken } from "/workspace/wt-upload/packages/upload/src/auth.ts";
import { writeFileSync } from "node:fs";
const mode=process.argv[2]; // snap|apply
const t=await accessToken(); const B="https://www.googleapis.com/youtube/v3";
const H={Authorization:`Bearer ${t}`,"Content-Type":"application/json"};
const list=async()=>{let out:any[]=[],pt="";do{const r=await fetch(B+`/playlists?part=snippet,status,contentDetails&mine=true&maxResults=50${pt?`&pageToken=${pt}`:""}`,{headers:H});const j=await r.json();if(!r.ok)throw new Error(j.error?.message);out.push(...j.items);pt=j.nextPageToken||"";}while(pt);return out;};
const pls=await list();
const rows=pls.map(p=>({id:p.id,title:p.snippet.title,description:p.snippet.description,defaultLanguage:p.snippet.defaultLanguage??null,privacyStatus:p.status.privacyStatus,itemCount:p.contentDetails.itemCount}));
for(const r of rows)console.log("PL",r.id,r.privacyStatus,r.itemCount,r.title);
if(mode==="snap"){writeFileSync(process.argv[3],JSON.stringify({takenAt:new Date().toISOString(),playlists:rows},null,1));process.exit(0);}
let ok=0,fail=0;
for(const p of pls.filter(p=>p.status.privacyStatus==="public")){
  const sn:any={title:p.snippet.title,description:p.snippet.description};
  if(p.snippet.defaultLanguage)sn.defaultLanguage=p.snippet.defaultLanguage;
  const r=await fetch(B+"/playlists?part=snippet,status",{method:"PUT",headers:H,body:JSON.stringify({id:p.id,snippet:sn,status:{privacyStatus:"private"}})});
  const j=await r.json(); if(r.ok){ok++;console.log("OK",p.id,j.status.privacyStatus);}else{fail++;console.log("FAIL",p.id,j.error?.message);}
}
console.log("DONE ok",ok,"fail",fail);
