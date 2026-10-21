from playwright.sync_api import sync_playwright
import json
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1300,"height":1000},device_scale_factor=4)
    pg.goto("file:///workspace/xshorts/v4/sec/q2.htm")
    res=pg.evaluate("""()=>{
      const out=[];
      const tds=[...document.querySelectorAll('table')];
      for(const t of tds){const s=t.innerText; if(s.includes('Balances as of Apr 26, 2026')&&s.includes('Shares repurchased')&&!s.includes('Jan 25, 2026')) out.push('cur');}
      return out;}""")
    print(res)
    tables=pg.query_selector_all("table")
    found={}
    for t in tables:
        s=" ".join(t.inner_text().replace("\xa0"," ").split())
        if "Balances as of Apr 26, 2026" in s and "Jan 25, 2026" not in s: found["cur"]=t
        if "Balances as of Apr 27, 2025" in s and "Jan 26, 2025" not in s: found["prev"]=t
    meta={}
    for k,t in found.items():
        t.scroll_into_view_if_needed(); t.screenshot(path=f"tbl4_{k}.png")
        bb=t.bounding_box()
        cells=pg.evaluate("""(t)=>{const r=[];for(const td of t.querySelectorAll('td')){const x=td.innerText.replace(/\u00a0/g,' ').replace(/\s+/g,' ').trim(); if(['24,221','24,147','24,388','24,347','(94','( 94','94'].includes(x)||x.startsWith('Balances as of')||x.startsWith('Shares repurchased')){const b=td.getBoundingClientRect();r.push([x,b.x,b.y,b.width,b.height]);}}return r;}""",t)
        meta[k]=dict(bb=bb,cells=cells)
    json.dump(meta,open("tbl4_meta.json","w"),indent=1); print(list(found))
    b.close()
