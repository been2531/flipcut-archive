import re
D="영일이삼사오육칠팔구"
def u4(n):
    s="";
    for v,u in ((1000,"천"),(100,"백"),(10,"십"),(1,"")):
        d=n//v%10
        if d: s+=("" if d==1 and u else D[d])+u
    return s
def sino(n):
    if n==0: return "영"
    out=""
    for v,u in ((10**8,"억"),(10**4,"만"),(1,"")):
        q=n//v%10**4 if v<10**8 else n//v
        if q: out+=(u4(q) if not(q==1 and u=="만") else "")+u+" "
        if u=="만" and q==1: out=out[:-2]+"만 "
    return out.strip()
def num(s):
    s=s.replace(",","")
    if "." in s:
        a,b=s.split("."); return sino(int(a))+" 점 "+"".join(D[int(c)] for c in b)
    return sino(int(s))
REP=[("『",""),("』",""),("\"",""),("NVIDIA","엔비디아"),("CUDA","쿠다"),("MONOPOLY","모노폴리"),("CONTENDER","컨텐더"),("COMPETITOR","컴피티터"),
 ("GAAP","갭"),("SPAC","스팩"),("SBC","에스비씨"),("SEC","에스이씨"),("Regna AI","레그나 에이아이"),("Regna","레그나"),("AI","에이아이"),
 ("Would Thiel Buy It?","우드 틸 바이 잇"),("3번째","세 번째"),("10월","시월"),("6월","유월"),("3자","삼자"),("−","마이너스 "),("+","플러스 ")]
def say(t):
    t=re.sub(r"\[\[|\]\]","",t)
    for a,b in REP: t=t.replace(a,b)
    t=re.sub(r"(\d[\d,]*(?:\.\d+)?)\s*%",lambda m:num(m.group(1))+" 퍼센트",t)
    t=re.sub(r"(\d[\d,]*(?:\.\d+)?)",lambda m:num(m.group(1)),t)
    return re.sub(r"\s+"," ",t).strip()
if __name__=="__main__":
    for x in ["미국 기업 매출이 1년 만에 [[149%]] 늘었어요","금액으로는 [[7억 6,400만 달러]]예요","1위 온다스 [[42.88]]","그 분기 매출은 전년보다 [[−13.2%]]","0.04달러에서 [[0.17달러]]로","현금과 단기투자는 [[13억 8,450만 달러]]","2025년 [[44억 7,500만 달러]]예요","1월 공모만 약 [[10억 달러]]","10,000 11 1,542 7,000만","대시보드 옵션 칸 [[3번째]], 39.77점이에요"]: print(say(x))
def say_en(t):
    t=re.sub(r"\[\[|\]\]","",t)
    t=t.replace("−","minus ").replace("–"," to ").replace("%"," percent"); t=re.sub(r"(\d)pp\b",r"\1 points",t); t=re.sub(r"(\d)x\b",r"\1 times",t); t=t.replace("Q2","Q two").replace("CEO","C E O")
    t=re.sub(r"\$(\d[\d,.]*)\s*B\b",r"\1 billion dollars",t); t=re.sub(r"\$(\d[\d,.]*)\s*M\b",r"\1 million dollars",t)
    t=re.sub(r"\$(\d[\d,.]*)",r"\1 dollars",t)
    return re.sub(r"\s+"," ",t).strip()
