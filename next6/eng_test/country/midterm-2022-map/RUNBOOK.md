# RUNBOOK — US midterm map Shorts (GlobeFlip)

Folder: `/workspace/next6/eng_test/country/midterm-2022-map/` (standalone lean 2D renderer; does NOT use flipcut_sync.sh, hormuz or kourou).
Python: `render_map.py` runs on `/workspace/venv-map/bin/python` (skia). TTS: `/workspace/venv-kokoro/bin/python /workspace/next6/eng_test/tools/takes_nolock.py`.

## A. Today's episode (2022 map, real data) — DONE, waiting for 중현 님 OK
- Video `midterm-2022-map.mp4` (42.57 s, 1080x1920), sheet `midterm-2022-map_contact12.jpg`, thumbnail `thumb/thumb_midterm-2022-map.jpg`
- Metadata `meta.json` (doNotUpload: true). Sources `SOURCES.md`. Data `data/results_2022.csv` (built by `data/build_2022_csv.py` from Clerk PDFs in `data/primary/`).
- Upload after OK:
  1. `sed -i 's/"doNotUpload": true/"doNotUpload": false/' meta.json`
  2. `python3 upload_scheduled.py meta.json` (dry run: check body) → `python3 upload_scheduled.py meta.json --go`
     private + publishAt 2026-11-04T01:00:00Z (10:00 KST), category 27 Education, not made for kids, altered/synthetic = yes, en.
  3. Thumbnail: YouTube Studio → /video/<id>/edit → upload `thumb/thumb_midterm-2022-map.jpg` → Save. **Never call thumbnails.set.**
  4. First comment is queued in `/workspace/next6/pending_comments.json` (posted + pinned after it goes public).

## B. Tomorrow — 2026 results (same tools)
### 1) Where to get results (two independent sources, both must agree)
- **Calls**: AP race calls (shown on apnews.com election pages and on AP-licensed news sites). AP is the industry standard for calls; use only races AP marks as called.
- **Cross-check**: the state's official election site (Secretary of State / State Board of Elections results page) for each Senate race; for the House national tally, a second call desk (e.g. NBC/CNN/NYT decision desks) — totals must match AP's called count.
- Not acceptable: forecasts, exit polls, prediction markets, social posts, "projected leads".
- Certified numbers come weeks later (state canvass → Clerk of the House statistics); the Short says "called" / "still uncalled", never "certified".

### 2) Fill the CSV (only called races)
- `data/results_2026.csv` already lists all 35 Senate seats (33 Class II + OH-S, FL-S) with `prev_party` from senate.gov (13 D, 22 R).
  For each called race set `party` (D/R/I), `called=yes`, `winner`, `source` (e.g. "AP; Ohio SoS").
- House: set `seats` on rows `US-H-R` / `US-H-D` to AP's called totals, `called=yes`.
- Second source: copy to `data/results_2026_check.csv` with the cross-check source's values; compare:
  `python3 -c "import csv;a={r['race']:r for r in csv.DictReader(open('data/results_2026.csv'))};b={r['race']:r for r in csv.DictReader(open('data/results_2026_check.csv'))};print([k for k in a if (a[k]['party'],a[k]['called'],a[k]['seats'])!=(b[k]['party'],b[k]['called'],b[k]['seats'])])"`  → must print `[]`.
- Put the agreed totals into `config_2026.json → expect` (HOUSE_R, HOUSE_D, SENATE_D, SENATE_R, N_FLIPS). fill_results refuses to run on mismatch.

### 3) Generate script + TTS + preflight + ONE render
```
cd /workspace/next6/eng_test/country/midterm-2022-map
python3 fill_results.py config_2026.json            # -> ../midterm-2026-results/{lines,episode,slots}.json (picks honest variants)
E=/workspace/next6/eng_test/country/midterm-2026-results
/workspace/venv-kokoro/bin/python /workspace/next6/eng_test/tools/takes_nolock.py $E $E/lines.json   # WER must be 0 for every line
EP_DIR=$E /workspace/venv-map/bin/python render_map.py --preflight      # must print "ok": true; look at $E/build/preflight_12up.jpg
EP_DIR=$E /workspace/venv-map/bin/python render_map.py --render --sheet --thumb   # ONE final render
```
**Known TODO before the 2026 render** (renderer scenes are written for the 2022 story):
- `house_now` scene hard-codes Republicans/HOUSE_R → switch to `SL["HOUSE_LEAD"]` / `HOUSE_LEAD_N`, and show "uncalled" grey seats when HOUSE_CTRL is empty.
- `hook` scene shows HOUSE_R as the big number → for 2026 show "2026" + the coloured map instead.
- `flip` scene zooms to the first flip only → for 2+ flips outline all flips without zoom.
- `next` scene → "FOLLOW FOR THE FINAL MAP" outro (no 2026 seat numbers needed).
- `episode.json` in `$E` needs `"slug": "midterm-2026-results"` (set by config) — the mp4 lands in `$E`.
Estimated work: ~30 min + TTS 3–5 min + render 1.5 min.

### 4) 2026 upload metadata (template — fill numbers from slots.json only)
- Title: `<one hook with the deciding number> 🗳️` (e.g. "The Map That Decided Congress in 2026 🗳️")
- Description: hook question line; 2–3 fact sentences with the called numbers (say "called by AP as of <time> ET" if anything is uncalled); 
  `Sources: Associated Press, <State> Secretary of State offices, U.S. Census Bureau. Narration: AI voice. Map: U.S. Census Bureau cartographic boundaries.`; 
  `#shorts #midterms #election2026 #maps #uspolitics`. No URLs.
- category 27, not made for kids, containsSyntheticMedia true, private → publishAt agreed with 중현 님.
- First comment: one neutral question, e.g. "Which state's result surprised you most? 👇"

## Rules recap
No fabricated numbers (every slot from CSV or config.facts with a source) · no party logos / candidate photos / faces ·
box-free bold text (stroke + shadow) · preflight then ONE render · never thumbnails.set · upload only after 중현 님 confirms.
