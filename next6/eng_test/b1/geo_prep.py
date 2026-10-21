import shapefile, re, json, pickle, numpy as np
def load(p):
    r=shapefile.Reader(p,encoding="utf-8"); f=[x[0] for x in r.fields[1:]]
    out=[]
    for sr in r.iterShapeRecords():
        d=dict(zip(f,sr.record)); pts=np.array(sr.shape.points); parts=list(sr.shape.parts)+[len(pts)]
        rings=[pts[parts[i]:parts[i+1]] for i in range(len(parts)-1)]
        out.append(dict(iso=d.get("ADM0_A3") or d.get("adm0_a3"),name=d.get("ADMIN") or d.get("admin"),rings=rings))
    return out
w50=load("data/ne50/ne_50m_admin_0_countries.shp")
w10=[c for c in load("data/ne10_kor/ne_10m_admin_0_countries.shp") if c["iso"] in ("KOR","PRK","JPN","CHN","RUS","TWN")]
# --- ECA 2002 (US Dept of Commerce, "Electric Current Abroad") parse: country → list of residential voltages
txt=open("data/eca.txt").read().splitlines()
cur=None; volt={}
for ln in txt:
    m=re.match(r"^\s{0,8}([A-Z][A-Za-z ,.'()&-]+?)[0-9, ]*\s+(a\.c\.|d\.c\.)\s",ln)
    v=re.findall(r"\b(\d{2,3})/(\d{3})\b",ln)
    if m and "continued" not in ln:
        name=m.group(1).strip().rstrip(",")
        if len(ln)-len(ln.lstrip())<=5 or name not in volt: cur=name
    hdr=re.match(r"^\s{0,6}([A-Z][A-Za-z ,.'()&-]+?)[0-9, ]*$",ln)
    if hdr and not v and len(hdr.group(1))>3 and not hdr.group(1).startswith(("Type","Country","The ","A ","Voltage","Electric","Current","Number")): cur=hdr.group(1).strip().rstrip(",")
    if cur and v and ("a.c." in ln or ln.strip()[:1].isdigit()):
        volt.setdefault(cur,[]).extend(int(a) for a,b in v)
json.dump(volt,open("data/eca_volt.json","w"),indent=0)
print(len(volt)); print({k:volt[k] for k in list(volt)[:12]})
pickle.dump(dict(w50=w50,w10=w10),open("data/geo.pkl","wb"))
names=sorted(c["name"] for c in w50); json.dump(names,open("data/ne_names.json","w"))
