"""US Dept. of Commerce 'Electric Current Abroad' (2002, govinfo) → residential voltages per country"""
import re,json
txt=open("data/eca.txt").read().splitlines()
start=[i for i,l in enumerate(txt) if l.strip().startswith("Afghanistan") and "a.c." in l][0]
cur=None; volt={}
skip=("Type","Country","The ","A ","Voltage","Electric","Current","Number","or city","current","clocks","Frequency")
for ln in txt[start:]:
    if not ln.strip(): continue
    ind=len(ln)-len(ln.lstrip())
    m=re.match(r"^([A-Z][A-Za-z ,.'()&-]+?)[0-9, ]*(?:\s+a\.c\.|\s+d\.c\.|\s{2,}|$)",ln.strip())
    v=[int(a) for a,b in re.findall(r"\b(\d{2,3})/(\d{3})\b",ln)]+[int(x) for x in re.findall(r"\s(\d{3})\s{3,}\d",ln)]
    if ind>=2 and m and not ln.strip().startswith(skip) and "continued" not in ln and not re.match(r"^\d\.",ln.strip()):
        cur=m.group(1).strip().rstrip(",")
    if cur and v: volt.setdefault(cur,[]).extend(v)
volt={k.replace(" a.c.",""):v for k,v in volt.items() if len(k)>2}
json.dump(volt,open("data/eca_volt.json","w"),indent=0); print(len(volt))
