import asyncio,glob
from shazamio import Shazam
async def m():
  s=Shazam()
  for d in sorted(glob.glob('sep/htdemucs/*')):
    try:
      r=await s.recognize(d+'/no_vocals.wav'); t=r.get('track')
      print(d.split('/')[-1], (t['title']+' — '+t['subtitle']) if t else 'no match',flush=True)
    except Exception as e: print(d.split('/')[-1],'err',str(e)[:80])
asyncio.run(m())
