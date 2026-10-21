import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",headless=True)
        pg=await b.new_page(user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36")
        urls=[]
        pg.on("response", lambda r: urls.append((r.status,r.url)))
        for u in ["https://www.iec.ch/world-plugs/japan","https://www.iec.ch/world-plugs/united-states"]:
            r=await pg.goto(u,wait_until="networkidle",timeout=90000); await pg.wait_for_timeout(4000)
            t=await pg.inner_text("body"); i=t.find("Voltage"); print(u,r.status,t[max(0,i-300):i+400].replace("\n"," | ") if i>=0 else t[:600].replace("\n"," | "))
        print([x for x in urls if 'json' in x[1] or 'api' in x[1]][:10])
        await b.close()
asyncio.run(main())
