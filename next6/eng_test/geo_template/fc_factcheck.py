"""fc_factcheck - mandatory fact-check gate (lesson t689u "내용이 틀리면 안돼. 신뢰성을 잃게 되기 때문에").
<ep>/ggt/FACTCHECK.json = {slug, checked_kst, lines_sha, claims:[{id, where, claim, verdict, detail, sources:[url..], fix?}]}
verdict: verified | approx (true at the stated rounding) | fixed (label/meta corrected) -> PASS
         outdated (was true, false now) | false | unverified -> FAIL for --release
Also FAILs when: a claim has no http(s) source; lines.json changed after the check (lines_sha); a number in the VO / on-screen
text / thumb / meta title is not mentioned in any claim (coverage)."""
import os, re, json, hashlib
OK = {"verified", "approx", "fixed"}
_NW = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
       "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100,
       "thousand": 1000, "million": 10**6, "fifth": 5, "half": 2, "third": 3, "quarter": 4}
def lines_sha(lines): return hashlib.sha1(json.dumps(lines, sort_keys=True).encode()).hexdigest()[:12]
def _texts(HERE, EPD):
    out = []
    L = json.load(open(f"{HERE}/lines.json")); out += [(f"VO {k}", v) for k, v in L.items()]
    try:
        S = json.load(open(f"{HERE}/episode.json"))
        def walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k == "text" and isinstance(v, str): out.append(("label", v))
                    else: walk(v)
            elif isinstance(o, list): [walk(x) for x in o]
        walk(S.get("actors", []))
        for a in S.get("actors", []):
            if a.get("type") == "GM.BigNum": out.append(("bignum", a["args"][0]))
            if a.get("type") == "GM.CountryLabel": out.append(("label", a["args"][0]))
        out += [("thumb", t) for t in (S.get("thumb") or {}).get("text", []) + (S.get("thumb") or {}).get("text_small", [])]
    except FileNotFoundError: pass
    try: M = json.load(open(f"{EPD}/meta.json")); out.append(("meta title", M.get("title", "")))
    except FileNotFoundError: pass
    return L, out
_TEENS = {"thirteen": 13, "fourteen": 14, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "zero": 0}
def _phrase_val(ws):
    """spoken number phrase -> value: 'sixteen hundred seventy' 1670, 'hundred and two' 102, 'thirty nine' 39, 'seven thousand' 7000."""
    tot = cur = 0
    TENS = ("ten", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")
    if len(ws) >= 2 and ws[0] in TENS + tuple(_TEENS) and ws[1] in TENS + tuple(_TEENS) + ("oh",):   # spoken year: 'twenty twenty-six' 2026, 'nineteen eighty' 1980
        return _phrase_val(ws[:1]) * 100 + _phrase_val(ws[1:])
    for w in ws:
        v = _TEENS.get(w, _NW.get(w))
        if w in ("hundred",): cur = max(cur, 1) * 100
        elif w in ("thousand", "million"): tot += max(cur, 1) * v; cur = 0
        else: cur += v
    return tot + cur
def _nums(s):
    ns = set(re.findall(r"\d+(?:\.\d+)?", re.sub(r"(\d),(\d)", r"\1\2", s.lower())))
    toks = re.findall(r"[a-z]+|[.;:!?]", re.sub(r"(\d),(\d)", r"\1\2", s.lower()).replace("-", " ").replace(",", " . ")); run = []
    ones = {"one", "two", "three", "four", "five", "six", "seven", "eight", "nine"}
    for w in toks + ["."]:
        if w in ones and run and (run[-1] in ones or run[-1] in _TEENS): toks_break = True
        else: toks_break = False
        if not toks_break and (w in _NW or w in _TEENS or (w == "and" and run and run[-1] in ("hundred", "thousand"))): run.append(w); continue
        while run and run[-1] == "and": run.pop()
        if run:
            if run[-1] in ("fifth", "half", "third", "quarter"): ns.add(str(_NW[run[-1]])); run = run[:-1]
            if run: ns.add(str(_phrase_val([r for r in run if r != "and"])))
        run = [w] if (w in _NW or w in _TEENS) else []
    return ns
def check(HERE, EPD, release=True):
    p = f"{HERE}/FACTCHECK.json"
    if not os.path.exists(p): return False, [f"[factcheck] {p} missing - extract every claim/number from VO, labels, thumb, meta and verify against primary sources (lesson t689u)"], {}
    J = json.load(open(p)); C = J.get("claims", []); fails = []
    L, texts = _texts(HERE, EPD)
    if J.get("lines_sha") and J["lines_sha"] != lines_sha(L): fails.append(f"[factcheck] lines.json changed after the fact-check (sha {J['lines_sha']} != {lines_sha(L)}) - re-check")
    if not J.get("lines_sha"): fails.append("[factcheck] FACTCHECK.json has no lines_sha")
    for c in C:
        if c.get("verdict") not in OK: fails.append(f"[factcheck] {c.get('id')}: verdict '{c.get('verdict')}' ({c.get('where','')}) - {c.get('fix','fix the wording')}")
        if not any(str(u).startswith("http") for u in c.get("sources", [])): fails.append(f"[factcheck] {c.get('id')}: no source URL")
    blob = " ".join(json.dumps(c) for c in C).lower().replace(",", ""); have = _nums(blob)
    unc = sorted({f"{w}:{n}" for w, t in texts for n in _nums(t) if n not in have})
    if unc: fails.append(f"[factcheck] numbers on screen/VO not covered by any claim: {unc[:10]}")
    rep = dict(claims=len(C), by_verdict={v: sum(1 for c in C if c.get("verdict") == v) for v in sorted({c.get('verdict') for c in C})}, uncovered=unc)
    return (not fails), fails, rep
if __name__ == "__main__":
    import sys; ok, f, r = check(sys.argv[1], os.path.dirname(sys.argv[1])); print(ok, r); print("\n".join(f))
