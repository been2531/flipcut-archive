# Render SEC evidence crops. usage: evid.py spec.json  (list of {out,html,mode,rows|phrase,hi,width})
import json,sys,numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
NORM="(s)=>s.replace(/\\u00a0/g,' ').replace(/\\s+/g,' ').trim()"
def compress(im,thr=245,keep=20):
    a=np.asarray(im.convert("RGB")).astype(int); bg=np.median(a,axis=1,keepdims=True); white=(np.abs(a-bg).max(2)<18).all(0); cols=[];run=0
    for x,w in enumerate(white):
        run=run+1 if w else 0
        if not(w and run>keep): cols.append(x)
    return Image.fromarray(np.asarray(im)[:,cols])
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1300,"height":1200},device_scale_factor=3)
    for sp in json.load(open(sys.argv[1])):
        pg.set_viewport_size({"width":sp.get("vw",1300),"height":1200}); pg.goto("file://"+sp["html"])
        if sp["mode"]=="rows":
            hs=pg.evaluate("""([rows,hi])=>{const N=%s;const out=[];
              for(const t of document.querySelectorAll('table')){const tx=N(t.innerText); if(!rows.every(r=>tx.includes(r)))continue;
                for(const tr of t.querySelectorAll('tr')){const s=N(tr.innerText); const i=rows.findIndex(r=>s.startsWith(r)); if(i<0||t.querySelector(`tr[data-ev="${i}"]`))continue;
                  if(hi.some(h=>s.startsWith(h))) {tr.style.background='rgb(255,188,152)';tr.querySelectorAll('td').forEach(td=>td.style.background='rgb(255,188,152)');}
                  tr.setAttribute('data-ev',i); out.push(i);} break;}
              return out;}"""%NORM,[sp["rows"],sp.get("hi",[])])
            if sp.get("keep"):
                pg.evaluate("([k,NL])=>{for(const tr of document.querySelectorAll('tr[data-ev]')){const tds=[...tr.querySelectorAll('td')];tds.forEach((td,i)=>{const x=td.innerText.replace(/\\s+/g,'').trim(); if((i>0||NL)&&!k.includes(x)) td.style.visibility='hidden';});}}",[sp["keep"],sp.get("nolabel",False)])
            clipx=None
            if sp.get("clip"):
                clipx=pg.evaluate("([c])=>{for(const td of document.querySelectorAll('tr[data-ev] td')){if(td.innerText.replace(/\\s+/g,'').trim()===c){const r=td.getBoundingClientRect(),q=td.closest('tr').getBoundingClientRect();return r.right-q.left+8;}}return null;}",[sp["clip"]])
            print("clip",clipx); ims=[]
            for i in range(len(sp["rows"])):
                el=pg.query_selector(f'tr[data-ev="{i}"]')
                if el is None: raise SystemExit(f"row not found: {sp['rows'][i]} in {sp['out']}")
                el.screenshot(path="/tmp/_r.png"); im_=Image.open("/tmp/_r.png").convert("RGB")
                if clipx: im_=im_.crop((0,0,int(clipx*3),im_.height))
                ims.append(im_)
            w=max(i.width for i in ims); st=Image.new("RGB",(w,sum(i.height for i in ims)),"white"); y=0
            for i in ims: st.paste(i,(0,y)); y+=i.height
            compress(st).save(sp["out"])
        else:
            ok=pg.evaluate("""([ph,w])=>{const N=%s;let best=null;
              for(const e of document.querySelectorAll('p,div,td,li,span')){const s=N(e.innerText||''); if(s.includes(ph)&&(!best||s.length<N(best.innerText).length)) best=e;}
              if(!best)return false; best.style.width=w+'px'; best.style.display='block'; best.style.background='white'; best.style.padding='14px';
              const h=best.innerHTML; const esc=ph.replace(/[.*+?^${}()|[\\]\\\\]/g,'\\\\$&').replace(/ /g,'(?:\\\\s|&nbsp;|<[^>]+>)+');
              best.innerHTML=h.replace(new RegExp(esc),m=>'<span style="background:rgba(255,106,26,0.5)">'+m+'</span>'); best.setAttribute('data-ev','p'); return true;}"""%NORM,[sp["phrase"],sp.get("width",520)])
            if not ok: raise SystemExit(f"phrase not found: {sp['phrase']}")
            pg.query_selector('[data-ev="p"]').screenshot(path=sp["out"])
        print("ok",sp["out"])
    b.close()
