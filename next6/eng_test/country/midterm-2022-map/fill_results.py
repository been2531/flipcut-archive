#!/usr/bin/env python3
"""fill_results.py — CSV of called races -> slots.json, lines.json (spoken TTS text), episode.json (captions, scenes, state colours).
usage: python3 fill_results.py [config.json] [--csv other.csv] [--example]
CSV columns: race,state,chamber,party,seats,called,prev_party[,winner,source]
  senate: one row per seat (race id unique, e.g. OH-S for a special); party D/R/I; prev_party = party holding the seat before the election.
  house : national tallies as rows with state=US, chamber=house, party D|R|I, seats=N (from AP/Clerk), called=yes.
Only called=yes rows count. No numbers are invented: every slot is computed from the CSV or from config.facts (each with a source)."""
import csv, json, os, re, sys

H = os.path.dirname(os.path.abspath(__file__))
STATE_NAME = dict(AL="Alabama", AK="Alaska", AZ="Arizona", AR="Arkansas", CA="California", CO="Colorado", CT="Connecticut", DE="Delaware",
    FL="Florida", GA="Georgia", HI="Hawaii", ID="Idaho", IL="Illinois", IN="Indiana", IA="Iowa", KS="Kansas", KY="Kentucky", LA="Louisiana",
    ME="Maine", MD="Maryland", MA="Massachusetts", MI="Michigan", MN="Minnesota", MS="Mississippi", MO="Missouri", MT="Montana", NE="Nebraska",
    NV="Nevada", NH="New Hampshire", NJ="New Jersey", NM="New Mexico", NY="New York", NC="North Carolina", ND="North Dakota", OH="Ohio",
    OK="Oklahoma", OR="Oregon", PA="Pennsylvania", RI="Rhode Island", SC="South Carolina", SD="South Dakota", TN="Tennessee", TX="Texas",
    UT="Utah", VT="Vermont", VA="Virginia", WA="Washington", WV="West Virginia", WI="Wisconsin", WY="Wyoming")
PARTY_WORD = dict(D="Democrat", R="Republican", I="Independent")
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def words(n):
    n = int(n)
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else "")
    if n < 1000: return ONES[n // 100] + " hundred" + (" " + words(n % 100) if n % 100 else "")
    raise ValueError(n)


def load(path):
    rows = []
    for r in csv.DictReader(open(path, newline="")):
        r = {k: (v or "").strip() for k, v in r.items()}
        r["called"] = r.get("called", "").lower() in ("1", "yes", "y", "true", "called")
        r["party"] = r.get("party", "").upper()[:1]
        r["prev_party"] = r.get("prev_party", "").upper()[:1]
        r["seats"] = int(r.get("seats") or 0)
        r["state"] = r["state"].upper()
        rows.append(r)
    return rows


def compute(cfg, rows):
    S = {}
    house = [r for r in rows if r["chamber"] == "house" and r["called"]]
    for p in "DRI": S[f"HOUSE_{p}"] = sum(r["seats"] for r in house if r["party"] == p)
    S["HOUSE_CALLED"] = S["HOUSE_D"] + S["HOUSE_R"] + S["HOUSE_I"]
    S["HOUSE_UNCALLED"] = cfg["house_total"] - S["HOUSE_CALLED"]
    S["HOUSE_MAJ"] = cfg["house_majority"]
    lead = "R" if S["HOUSE_R"] >= S["HOUSE_D"] else "D"
    S["HOUSE_LEAD"] = lead
    S["HOUSE_CTRL"] = lead if S[f"HOUSE_{lead}"] >= S["HOUSE_MAJ"] else ""
    S["HOUSE_MARGIN"] = S[f"HOUSE_{lead}"] - S["HOUSE_MAJ"]
    S["HOUSE_TOTAL"] = cfg["house_total"]
    S["HOUSE_LEAD_N"] = S[f"HOUSE_{lead}"]; S["HOUSE_TRAIL_N"] = S["HOUSE_D" if lead == "R" else "HOUSE_R"]
    S["HOUSE_LEAD_NAME"] = PARTY_WORD[lead] + "s"
    S["HOUSE_NEED"] = max(0, S["HOUSE_MAJ"] - S[f"HOUSE_{lead}"])
    sen_all = [r for r in rows if r["chamber"] == "senate"]
    sen = [r for r in sen_all if r["called"]]
    S["SENATE_UP"] = len(sen_all)
    S["SENATE_CALLED"] = len(sen)
    S["SENATE_UNCALLED"] = len(sen_all) - len(sen)
    before = cfg["senate_before"]; cauc = cfg.get("independents_caucus_with", "D")
    up_prev = {p: sum(1 for r in sen_all if r["prev_party"] == p) for p in "DRI"}
    hold = {p: before.get(p, 0) - up_prev[p] for p in "DRI"}
    won = {p: sum(1 for r in sen if r["party"] == p) for p in "DRI"}
    S["SENATE_D"] = hold["D"] + won["D"] + (hold["I"] + won["I"] if cauc == "D" else 0)
    S["SENATE_R"] = hold["R"] + won["R"] + (hold["I"] + won["I"] if cauc == "R" else 0)
    flips = [r for r in sen if r["prev_party"] and r["party"] != r["prev_party"]]
    S["N_FLIPS"] = len(flips)
    S["FLIPS"] = [r["race"] for r in flips]
    S["FLIP_STATES"] = sorted({r["state"] for r in flips})
    S["FLIP_NAMES"] = " and ".join(STATE_NAME[s] for s in S["FLIP_STATES"])
    if len(flips) == 1:
        S["FLIP_FROM"] = PARTY_WORD[flips[0]["prev_party"]]; S["FLIP_TO"] = PARTY_WORD[flips[0]["party"]]
    for k, v in cfg.get("facts", {}).items(): S[k] = v["value"]
    S["STATE_FILL"] = {}
    for r in sen:
        S["STATE_FILL"].setdefault(r["state"], r["party"])
    S["STATE_PREV"] = {r["state"]: r["prev_party"] for r in sen_all if r["prev_party"]}
    return S


SLOT = re.compile(r"\{([A-Z0-9_]+)\}")
PAIR = re.compile(r"\[\[([^|\]]+)\|([^\]]+)\]\]")


def expand(text, S):
    def rep(m):
        v = S[m.group(1)]
        if isinstance(v, int): return f"[[{v}|{words(v)}]]"
        return str(v)
    t = SLOT.sub(rep, text)
    spoken = PAIR.sub(lambda m: m.group(2), t)
    spoken = re.sub(r"(^|[.?!]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), spoken)
    # display tokens with the number of spoken words each covers
    toks = []
    pos = 0
    for m in PAIR.finditer(t):
        for w in t[pos:m.start()].split(): toks.append([w, 1])
        tail = ""
        nxt = t[m.end():]
        mm = re.match(r"[.,!?;:]+", nxt)
        if mm: tail = mm.group(0); pos = m.end() + len(tail)
        else: pos = m.end()
        toks.append([m.group(1) + tail, len(m.group(2).split())])
    for w in t[pos:].split(): toks.append([w, 1])
    toks = [x for x in toks if x[0].strip(".,") or x[0]]
    assert sum(n for _, n in toks) == len(spoken.split()), (toks, spoken)
    return spoken, toks


def main(argv):
    cfgp = next((a for a in argv if a.endswith(".json")), f"{H}/config.json")
    cfg = json.load(open(cfgp))
    csvp = argv[argv.index("--csv") + 1] if "--csv" in argv else os.path.join(H, cfg["results_csv"])
    example = cfg.get("example", False) or "--example" in argv
    rows = load(csvp)
    S = compute(cfg, rows)
    bad = {k: (S.get(k), v) for k, v in cfg.get("expect", {}).items() if not k.startswith("_") and S.get(k) != v}
    if bad and not example:
        print("FAIL expect mismatch (data vs primary-source cross-check):", bad); sys.exit(2)
    T = json.load(open(os.path.join(H, cfg["template"])))
    O = os.path.normpath(os.path.join(H, cfg.get("out_dir", "."))); os.makedirs(O, exist_ok=True)
    lines, caps, scenes = {}, {}, {}
    for L in T["lines"]:
        if L.get("when") and not eval(L["when"], {}, dict(S)): continue
        spoken, toks = expand(L["text"], S)
        lines[L["k"]] = spoken; caps[L["k"]] = toks; scenes[L["k"]] = L["scene"]
    json.dump(lines, open(f"{O}/lines.json", "w"), indent=1)
    json.dump(S, open(f"{O}/slots.json", "w"), indent=1)
    ep = dict(slug=cfg["slug"], year=cfg["year"], example=example, tts_speed=cfg.get("tts_speed", 1.0), length=cfg.get("length"),
              captions=caps, scenes=scenes, slots=S, house_total=cfg["house_total"])
    json.dump(ep, open(f"{O}/episode.json", "w"), indent=1)
    print("wrote", O)
    nw = sum(len(v.split()) for v in lines.values())
    print(f"OK {len(lines)} lines, {nw} words; House R {S['HOUSE_R']} D {S['HOUSE_D']} (uncalled {S['HOUSE_UNCALLED']}); "
          f"Senate D {S['SENATE_D']} R {S['SENATE_R']} (up {S['SENATE_UP']}, uncalled {S['SENATE_UNCALLED']}); flips {S['FLIPS']}")
    for k, v in lines.items(): print(f"  {k}: {v}")


if __name__ == "__main__":
    main(sys.argv[1:])
