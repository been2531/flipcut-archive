import json, re, sys, gzip, urllib.request
sys.path.insert(0,'probe')
import ytc

def shorts_tab(handle):
    html=ytc._open("https://www.youtube.com/%s/shorts"%handle)
    m=re.search(r'ytInitialData\s*=\s*(\{.*?\});</script>', html, re.S)
    d=json.loads(m.group(1))
    items=[]
    def walk(o):
        if isinstance(o,dict):
            if 'reelItemRenderer' in o or 'shortsLockupViewModel' in o:
                r=o.get('reelItemRenderer') or o.get('shortsLockupViewModel')
                items.append(r)
            for v in o.values(): walk(v)
        elif isinstance(o,list):
            for v in o: walk(v)
    walk(d)
    out=[]
    for r in items:
        vid=r.get('videoId')
        if not vid:
            try: vid=r['onTap']['innertubeCommand']['reelWatchEndpoint']['videoId']
            except Exception: vid=None
        title=None
        try: title=r['headline']['simpleText']
        except Exception:
            try: title="".join(x.get('text','') for x in r['overlayMetadata']['primaryText']['content'].split()) if False else r['overlayMetadata']['primaryText']['content']
            except Exception: title=None
        th=[]
        try: th=[t['url'] for t in r['thumbnail']['thumbnails']]
        except Exception:
            try: th=[t['url'] for t in r['thumbnail']['sources']]
            except Exception: pass
        views=None
        try: views=r['viewCountText']['simpleText']
        except Exception:
            try: views=r['overlayMetadata']['secondaryText']['content']
            except Exception: pass
        if vid: out.append({'video_id':vid,'title':title,'views':views,'thumbs':th})
    return out

if __name__=='__main__':
    for h in sys.argv[1:]:
        try:
            items=shorts_tab(h)
            print('==',h,len(items))
            for it in items[:4]:
                print('  ',it['video_id'],(it['title'] or '')[:50],'|', (it['thumbs'][0] if it['thumbs'] else None))
        except Exception as e:
            print('==',h,'ERR',repr(e))
