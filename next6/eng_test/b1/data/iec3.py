import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",headless=True)
        pg=await b.new_page(user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36")
        await pg.goto("https://www.iec.ch/world-plugs",wait_until="networkidle",timeout=90000); await pg.wait_for_timeout(4000)
        t=await pg.inner_text("main") if await pg.query_selector("main") else await pg.inner_text("body")
        print(t[:2500])
        links=await pg.eval_on_selector_all("a","els=>els.map(e=>e.href).filter(h=>h.includes('plug')||h.includes('location')||h.includes('voltage'))")
        print(sorted(set(links))[:40])
        sel=await pg.eval_on_selector_all("select","els=>els.map(e=>e.name+':'+Array.from(e.options).slice(0,8).map(o=>o.value+'='+o.text).join(','))")
        print(sel)
        await b.close()
asyncio.run(main())
