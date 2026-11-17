# usage: probe.py file.htm key1 key2 ... -> prints normalized <tr> texts containing each key
import sys
from playwright.sync_api import sync_playwright
JS=r"""k=>[...document.querySelectorAll('tr')].map(t=>t.innerText.replace(/\u00a0/g,' ').replace(/\s+/g,' ').trim()).filter(s=>s.includes(k)).slice(0,3)"""
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page();pg.goto('file://'+sys.argv[1])
    for k in sys.argv[2:]: print(k,'=>',pg.evaluate(JS,k))
