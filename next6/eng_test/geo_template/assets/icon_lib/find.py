#!/usr/bin/env python3
"""Search the FlipCut icon library (catalog.json).
CLI:   python3 find.py siren                 # best matches by name/tag
       python3 find.py wave --cat water --source fluent -n 5
       python3 find.py --picks                # the FlipCut picks list
       python3 find.py --cats                 # categories + counts
Python: import sys; sys.path.insert(0, ICON_LIB); import find
        find.find("money bag")  -> [entry,...]   find.path("money_bag") -> absolute png path
Name forms accepted by path(): "money_bag", "fluent/money_bag", "3dicons/clock_color"."""
import os,json,sys,re,argparse
D=os.path.dirname(os.path.abspath(__file__))
_C=None
def catalog():
    global _C
    if _C is None: _C=json.load(open(os.path.join(D,'catalog.json')))
    return _C
def icons(): return catalog()['icons']
def _toks(q): return [t for t in re.split(r'[^a-z0-9]+',q.lower()) if t]
def find(q='',cat=None,source=None,n=20,prefer='fluent'):
    qt=_toks(q); qn='_'.join(qt); out=[]
    for e in icons():
        if cat and e['category']!=cat: continue
        if source and e['source']!=source: continue
        if not qt: out.append((0,e)); continue
        s=0
        if e['name']==qn: s+=100
        elif qn and qn in e['name']: s+=30
        tags=set(e['tags']); nt=set(e['name'].split('_'))
        for t in qt:
            if t in nt: s+=12
            elif t in tags: s+=6
            elif any(x.startswith(t) for x in tags): s+=2
        if s and e['source']==prefer: s+=1
        if s and not qt[0] in e['name'] : s-=0
        if s: s-=len(e['name'])*0.01         # shorter = more canonical
        if s>0: out.append((s,e))
    out.sort(key=lambda x:-x[0]); return [e for _,e in out[:n]]
def get(name):
    src=None
    if '/' in name: src,name=name.split('/',1)
    c=[e for e in icons() if e['name']==name and (src is None or e['source']==src)]
    if not c: raise KeyError(f'icon {name!r} not in icon_lib (try: python3 find.py {name})')
    c.sort(key=lambda e: e['source']!='fluent'); return c[0]
def path(name): return os.path.join(D,get(name)['path'])
def picks(): return json.load(open(os.path.join(D,'picks.json')))
if __name__=='__main__':
    a=argparse.ArgumentParser(); a.add_argument('q',nargs='*'); a.add_argument('--cat'); a.add_argument('--source'); a.add_argument('-n',type=int,default=15)
    a.add_argument('--picks',action='store_true'); a.add_argument('--cats',action='store_true'); o=a.parse_args()
    if o.cats:
        import collections; c=collections.Counter((e['category']) for e in icons())
        for k,v in sorted(c.items()): print(f'{k:12s} {v}')
        sys.exit()
    if o.picks:
        for p in picks(): print(f"{p['label']:14s} {p['ref']:40s} {path(p['ref'])}")
        sys.exit()
    for e in find(' '.join(o.q),o.cat,o.source,o.n):
        print(f"{e['source']+'/'+e['name']:45s} {e['category']:10s} {e['size'][0]}x{e['size'][1]:<5d} {e['path']}")
