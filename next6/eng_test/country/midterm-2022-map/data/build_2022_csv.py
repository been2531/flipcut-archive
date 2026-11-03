"""Builds results_2022.csv from the Clerk of the House 'Statistics of the Congressional Election' PDFs (primary).
prev_party = party holding the seat going into Nov 2022, from the 2016 Class III winners, updated by the 2020 specials
(AZ: Kelly D; GA: Warnock D via Jan 5 2021 runoff - Clerk 2020 footnote) and OK special (Inhofe R, Clerk 2020).
LA 2016 winner was decided in the Dec 10 2016 runoff (Kennedy R, Clerk 2016 footnote) - party R either way.
GA 2022 winner from the Dec 6 2022 runoff (Clerk 2022 footnote): Warnock D 1,820,633 vs Walker R 1,721,244."""
import csv, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_sen import parse
H = os.path.dirname(os.path.abspath(__file__)); P = f"{H}/primary"
for y in ("2016", "2022"):
    if not os.path.exists(f"/tmp/s{y}.txt"): subprocess.run(["pdftotext", "-layout", f"{P}/s{y}.pdf", f"/tmp/s{y}.txt"], check=True)
AB = dict(ALABAMA="AL", ALASKA="AK", ARIZONA="AZ", ARKANSAS="AR", CALIFORNIA="CA", COLORADO="CO", CONNECTICUT="CT", FLORIDA="FL", GEORGIA="GA", HAWAII="HI", IDAHO="ID", ILLINOIS="IL", INDIANA="IN", IOWA="IA", KANSAS="KS", KENTUCKY="KY", LOUISIANA="LA", MARYLAND="MD", MISSOURI="MO", NEVADA="NV", OHIO="OH", OKLAHOMA="OK", OREGON="OR", PENNSYLVANIA="PA", UTAH="UT", VERMONT="VT", WASHINGTON="WA", WISCONSIN="WI")
AB.update({"NEW HAMPSHIRE": "NH", "NEW YORK": "NY", "NORTH CAROLINA": "NC", "NORTH DAKOTA": "ND", "SOUTH CAROLINA": "SC", "SOUTH DAKOTA": "SD"})
PARTY = lambda s: "D" if s.startswith("Democrat") or s.endswith("Democrat") else ("R" if "Republican" in s else "I")
prev = {AB[r["state"]]: PARTY(r["winner"][1]) for r in parse("/tmp/s2016.txt")}
prev.update(AZ="D", GA="D")          # 2020 specials (Clerk 2020)
rows = []
seen = set()
for r in parse("/tmp/s2022.txt"):
    st = AB[r["state"]]; special = r["hdr"].startswith("(For unexpired")
    if st == "CA" and special: continue           # CA special = remainder of the SAME seat (Padilla both) -> one seat
    w = r["winner"]
    if st == "GA": w = ["Raphael G. Warnock", "Democrat", 1820633]   # Dec 6 runoff (Clerk 2022 footnote)
    race = st + ("-S" if special else "")
    pp = "R" if (st == "OK" and special) else prev[st]
    rows.append(dict(race=race, state=st, chamber="senate", party=PARTY(w[1]), seats=1, called="yes", prev_party=pp,
                     winner=w[0], source="Clerk of the House, Statistics of the Congressional Election of Nov 8, 2022"))
rows.append(dict(race="US-H-R", state="US", chamber="house", party="R", seats=222, called="yes", prev_party="", winner="", source="Clerk 2022 stats, party table 118th Congress"))
rows.append(dict(race="US-H-D", state="US", chamber="house", party="D", seats=213, called="yes", prev_party="", winner="", source="Clerk 2022 stats, party table 118th Congress"))
with open(f"{H}/results_2022.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
sen = [r for r in rows if r["chamber"] == "senate"]
print(len(sen), "senate seats;", "flips:", [r["race"] for r in sen if r["party"] != r["prev_party"]],
      "won D", sum(r["party"] == "D" for r in sen), "R", sum(r["party"] == "R" for r in sen), "prev D", sum(r["prev_party"] == "D" for r in sen))
