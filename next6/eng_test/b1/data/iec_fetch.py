import asyncio, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path="/usr/bin/google-chrome",headless=True)
        pg=await b.new_page(user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36")
        r=await pg.goto("https://www.iec.ch/world-plugs",wait_until="networkidle",timeout=90000)
        print(r.status)
        await pg.wait_for_timeout(3000)
        open("iec_world.html","w").write(await pg.content())
        await b.close()
asyncio.run(main())
