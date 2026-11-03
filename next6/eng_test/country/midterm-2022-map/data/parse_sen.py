import re,json,sys
STATES=["ALABAMA","ALASKA","ARIZONA","ARKANSAS","CALIFORNIA","COLORADO","CONNECTICUT","DELAWARE","FLORIDA","GEORGIA","HAWAII","IDAHO","ILLINOIS","INDIANA","IOWA","KANSAS","KENTUCKY","LOUISIANA","MAINE","MARYLAND","MASSACHUSETTS","MICHIGAN","MINNESOTA","MISSISSIPPI","MISSOURI","MONTANA","NEBRASKA","NEVADA","NEW HAMPSHIRE","NEW JERSEY","NEW MEXICO","NEW YORK","NORTH CAROLINA","NORTH DAKOTA","OHIO","OKLAHOMA","OREGON","PENNSYLVANIA","RHODE ISLAND","SOUTH CAROLINA","SOUTH DAKOTA","TENNESSEE","TEXAS","UTAH","VERMONT","VIRGINIA","WASHINGTON","WEST VIRGINIA","WISCONSIN","WYOMING"]
def parse(fn):
    L=open(fn).read().split("\n");state=None;mode=None;races=[]
    for l in L:
        s=l.strip(); base=s.replace("—Continued","").strip()
        if base in STATES: state=base; continue
        if s.startswith("FOR UNITED STATES SENATOR"):
            if "Continued" in s and races and races[-1]["state"]==state: mode="sen"; continue
            races.append(dict(state=state,hdr="",c=[])); mode="sen"; continue
        if s.startswith("FOR UNITED STATES REPRESENTATIVE") or s.startswith("Recapitulation") or s.startswith("FOR PRESIDENTIAL"): mode=None; continue
        if mode=="sen":
            if s.startswith("(For "):
                if races[-1]["c"]: races.append(dict(state=state,hdr=s,c=[]))
                else: races[-1]["hdr"]=s
                continue
            mm=re.match(r"(.+?),\s*(.+?)\s*\.{3,}[\s.]*([\d,]+)\s*$",s)
            if mm: races[-1]["c"].append([mm.group(1),mm.group(2),int(mm.group(3).replace(",",""))])
            elif re.match(r"(.+?),\s*(.+?)\s*\.{3,}[\s.]*\d?\s*$",s):
                mm=re.match(r"(.+?),\s*(.+?)\s*\.{3,}",s); races[-1]["c"].append([mm.group(1),mm.group(2),None])
            elif re.fullmatch(r"[\d,]+",s) and races[-1]["c"] and races[-1]["c"][-1][2] is None:
                races[-1]["c"][-1][2]=int(s.replace(",",""))
    out=[]
    for r in races:
        c=sorted([x for x in r["c"] if x[2]],key=lambda x:-x[2])
        if c: out.append(dict(state=r["state"],hdr=r["hdr"],winner=c[0],second=c[1] if len(c)>1 else None))
    return out
if __name__=="__main__":
    for r in parse(sys.argv[1]): print(r["state"],"|",r["hdr"][:40],"|",r["winner"][:2],"|",(r["second"] or [None,None])[:2])
