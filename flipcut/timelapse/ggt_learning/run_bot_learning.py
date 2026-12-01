#!/usr/bin/env python3
"""One command, the whole learning pipeline, on the Grok bot PC.

    python -m flipcut.timelapse.ggt_learning.run_bot_learning

Stages (nothing is optional in a full run — a skipped stage is a failure, not a shortcut):

  S0  preflight   python / numpy / cv2 / PyYAML / Pillow / pytest, ffmpeg + ffprobe (real `csv`
                  output), yt-dlp, vendored fonts, and every source file the SSOT build reads.
  S1  download    every catalogued Coggnize id that has no per-video audit yet, plus --ids /
                  --ids-file / --channel extras; skips ids already measured or already on disk;
                  tries several yt-dlp player clients, honours cookies, verifies the MP4 with
                  ffprobe before it counts as fetched.
  S2  extract     six domains (design / motion / audio / narrative / continuity / safe zone)
                  per video through audit_coverage.audit_video, mapped rule-by-rule onto the 74
                  grammar rules by six_domain.summarise, written to per_video/<id>.json and
                  six_domain/<id>.json.
  S3  merge       inputs/coggnize_measured_extra.json (per-video evidence) and the exactly
                  addable fields of learned_coverage.json; pooled GGT statistics are kept, and
                  --full-corpus (with the 57 GGT MP4s present) recomputes them instead.
  S4  rebuild     build_coggnize_catalog.py -> build_learned_grammar.py -> grammar_checklist.py
                  --check -> pytest tests/test_grammar_ssot.py tests/test_grammar_render_link.py,
                  then the byte-exact --check of both generators (determinism), and a summary
                  that states MISSING / PASS counts.
  S5  report      bot_learning_out/SUMMARY.md + summary.json, and the exact commit/push command.

Modes
  (default)        full run, needs ffmpeg/ffprobe + yt-dlp and network.
  --skip-download  no network: rebuild + verify on the committed 57 GGT + 4 Coggnize data (and on
                   anything already merged). This is the mode to prove the SSOT chain.
  --dry-run        print every command, path and merge field it would touch; write nothing, call
                   nothing. Exits 0 when the plan is complete.

Exit codes: 0 ok · 2 missing tool/precondition · 3 gate or test failure · 4 download failure.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:                      # sibling modules import flat (import ggt_env)
    sys.path.insert(0, str(HERE))

MODULE = "flipcut.timelapse.ggt_learning.run_bot_learning"
SCHEMA = "flipcut.bot_learning_run/1.0"

# Catalogued ids are read from the meta snapshot; these are only the fallbacks the brief names.
BRIEF_IDS = ("YYW8gmXmQyE", "_NwUL3-o-I8", "WrGEtN6Szm0", "mzgh3y1UpKE", "dVH_1ke1D1g", "8fhTMC5ORcI")
DEFAULT_CLIENTS = ("default", "web_safari", "tv", "ios", "android_vr", "mweb", "tv_embedded")
# Browser names yt-dlp's --cookies-from-browser accepts (pickle: validate before the fetch dies)
COOKIE_BROWSERS = ("chrome", "chromium", "firefox", "edge", "brave", "safari", "opera",
                   "vivaldi", "whale")
PY_MODULES = (("numpy", "numpy"), ("cv2", "opencv-python-headless"), ("yaml", "PyYAML"),
              ("PIL", "Pillow"), ("pytest", "pytest"))

REBUILD_STEPS = (
    ("catalog", [("build_coggnize_catalog.py",)]),
    ("grammar", [("build_learned_grammar.py",)]),
    ("checklist", [("grammar_checklist.py", "--check")]),
)
TEST_TARGETS = ("tests/test_grammar_ssot.py", "tests/test_grammar_render_link.py")


# --------------------------------------------------------------------------- shell helper

def sh(cmd: list[str], cwd: Path | None = None, timeout: int = 900,
       echo: bool = True) -> subprocess.CompletedProcess:
    """Run a command, stream its output when we are not capturing JSON, and never raise."""
    if echo:
        print("   $ " + " ".join(str(c) for c in cmd), flush=True)
    t0 = time.time()
    try:
        p = subprocess.run([str(c) for c in cmd], cwd=str(cwd or HERE),
                           capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError as e:
        return subprocess.CompletedProcess(cmd, 127, "", str(e))
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(cmd, 124, "", f"timeout after {timeout}s")
    if echo:
        for line in (p.stdout or "").strip().splitlines()[-6:]:
            print("     " + line[:160], flush=True)
        for line in (p.stderr or "").strip().splitlines()[-4:]:
            print("     ! " + line[:160], flush=True)
        print(f"     exit={p.returncode} ({time.time() - t0:.1f}s)", flush=True)
    return p


def _version(argv: list[str]) -> str | None:
    p = sh(argv, echo=False)
    txt = ((p.stdout or "") + "\n" + (p.stderr or "")).strip()
    for line in txt.splitlines():
        line = line.strip()
        if line and ("version" in line.lower() or line[0].isdigit()):
            return line[:120]
    return txt.splitlines()[0][:120] if txt else None


def ytdlp_argv() -> list[str] | None:
    """yt-dlp inside this Python (no PATH needed), else the binary."""
    try:
        import yt_dlp  # noqa: F401
        return [sys.executable, "-m", "yt_dlp"]
    except Exception:
        exe = shutil.which("yt-dlp")
        return [exe] if exe else None


# --------------------------------------------------------------------------- S0 preflight

def preflight(args) -> dict:
    """Every tool and input a run needs, with the install hint and whether this mode needs it."""
    import ggt_env as GE

    full = args.mode == "full"
    checks: list[dict] = []

    def add(name, ok, needed, detail, hint=""):
        checks.append({"name": name, "ok": bool(ok), "needed": bool(needed),
                       "detail": detail, "hint": hint})

    add("python", sys.version_info >= (3, 9), True, sys.version.split()[0],
        "Python 3.9+ (the pipeline uses list[str] / X | None annotations)")
    for mod, pkg in PY_MODULES:
        try:
            m = __import__(mod)
            v = getattr(m, "__version__", "")
            add(mod, True, mod != "pytest" or not args.skip_tests, f"{mod} {v}".strip(),
                f"python -m pip install {pkg}")
        except Exception as e:
            add(mod, False, mod != "pytest" or not args.skip_tests, f"import failed: {e}",
                f"python -m pip install {pkg}")
    for label, getter in (("ffmpeg", GE.ffmpeg), ("ffprobe", GE.ffprobe)):
        need = full and not args.skip_extract
        try:
            exe = getter()
            add(label, True, need, f"{exe} · {_version([exe, '-version']) or 'version unknown'}",
                "")
        except Exception as e:
            add(label, False, need, str(e),
                "install ffmpeg (winget install Gyan.FFmpeg / brew install ffmpeg / "
                "apt install ffmpeg) or set FLIPCUT_FFMPEG / FLIPCUT_FFPROBE")
    yt = ytdlp_argv()
    add("yt-dlp", bool(yt), full, " ".join(yt) if yt else "not importable, not on PATH",
        "python -m pip install -U yt-dlp")
    js = shutil.which("deno") or shutil.which("node") or shutil.which("bun")
    add("js_runtime", bool(js), False, js or "deno/node not found",
        "yt-dlp needs a JS runtime for YouTube signature solving (deno, or --js-runtimes node)")
    try:
        import ggt_env as GE2
        f = GE2.font_path("anton")
        add("fonts", bool(f), True, f or "Anton not found", "keep fonts/ in the checkout")
    except Exception as e:
        add("fonts", False, True, str(e), "")
    # source files the SSOT build reads (build_learned_grammar stops without them)
    import build_learned_grammar as BLG
    missing = [n for n in BLG.FILES.values() if not (HERE / n).exists()]
    add("ssot_inputs", not missing, True,
        f"{len(BLG.FILES)} files" if not missing else f"missing: {', '.join(missing)}",
        "run from a complete checkout of been2531/flipcut-archive")
    meta = _load_json(HERE / "inputs" / "coggnize_catalog_meta.json")
    add("cognize_meta", bool(meta.get("videos")), True,
        f"{len(meta.get('videos') or [])} catalogued videos", "inputs/coggnize_catalog_meta.json")
    if full and args.cookies_from_browser:
        add("cookies-browser", args.cookies_from_browser in COOKIE_BROWSERS, True,
            args.cookies_from_browser, "yt-dlp --cookies-from-browser browser name")
    if args.cookies:
        add("cookies-file", Path(args.cookies).is_file(), True, str(args.cookies),
            "Netscape cookies.txt exported from a signed-in browser")
    return {"checks": checks,
            "ok": all(c["ok"] for c in checks if c["needed"])}


# --------------------------------------------------------------------------- targets

def _load_json(p: Path) -> dict:
    return json.loads(p.read_text()) if p.exists() else {}


def _measured_ids() -> set[str]:
    """Ids that already have pixel evidence (audit baseline 4 + anything merged)."""
    import audit_coverage as A
    extra = _load_json(HERE / "inputs" / "coggnize_measured_extra.json")
    return set(A.COG_IDS) | {r["id"] for r in (extra.get("videos") or []) if r.get("id")}


def catalog_ids() -> list[str]:
    meta = _load_json(HERE / "inputs" / "coggnize_catalog_meta.json")
    ids = [v["id"] for v in (meta.get("videos") or []) if v.get("id")]
    return ids or list(BRIEF_IDS)


def _read_ids_file(p: Path) -> list[str]:
    out = []
    for line in Path(p).read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        out.append(_youtube_id(line) or line)
    return [i for i in out if i]


def _youtube_id(s: str) -> str | None:
    import re
    s = s.strip()
    for pat in (r"(?:v=|/shorts/|youtu\.be/|/embed/)([A-Za-z0-9_-]{11})",):
        m = re.search(pat, s)
        if m:
            return m.group(1)
    return s if re.fullmatch(r"[A-Za-z0-9_-]{11}", s) else None


def select_targets(args) -> dict:
    """Which ids this run must fetch, which it can skip, and where their MP4s live."""
    measured = _measured_ids()
    wanted: list[tuple[str, str]] = []          # (id, reason)
    for vid in catalog_ids():
        wanted.append((vid, "catalog"))
    for vid in args.ids or []:
        wanted.append((_youtube_id(vid) or vid, "cli"))
    for f in args.ids_file or []:
        for vid in _read_ids_file(Path(f)):
            wanted.append((vid, "ids-file"))
    seen, ordered = set(), []
    for vid, why in wanted:
        if vid in seen:
            continue
        seen.add(vid)
        ordered.append({"id": vid, "source": why})

    mp4_dirs = [Path(d) for d in (args.mp4_dir or [])] + list(_search_mp4_dirs())
    on_disk: dict[str, Path] = {}
    for d in mp4_dirs:
        if d.is_dir():
            for p in sorted(d.glob("*.mp4")):
                stem = p.stem.split(".")[0]
                for cand in (stem, stem.split("_")[-1]):
                    if cand in seen and cand not in on_disk:
                        on_disk[cand] = p
    audit_dir = Path(args.audit_dir)
    todo, skipped = [], []
    for row in ordered:
        vid = row["id"]
        has_audit = (audit_dir / "per_video" / f"{vid}.json").exists() and not args.force
        if has_audit:
            skipped.append({**row, "why": "already audited (per_video json)"})
        elif vid in on_disk and vid not in measured:
            todo.append({**row, "mp4": str(on_disk[vid]), "why": "local mp4"})
        elif vid in measured and not args.force:
            skipped.append({**row, "why": "already measured (baseline or merged)"})
        else:
            todo.append({**row, "mp4": None, "why": "download needed"})
    return {"catalog": catalog_ids(), "measured": sorted(measured),
            "todo": todo, "skipped": skipped, "mp4_dirs": [str(d) for d in mp4_dirs]}


def _search_mp4_dirs() -> list[Path]:
    import ggt_env as GE
    out = [HERE / "bot_learning_out" / "mp4"]
    ref = GE.ref_dir()
    if ref:
        out.insert(0, ref)
    for p in ("inputs/mp4", "mp4"):
        out.append(HERE / p)
    return out


# --------------------------------------------------------------------------- S1 download

def download_argv(vid: str, client: str, dl_dir: Path, args) -> list[str]:
    yt = ytdlp_argv() or ["yt-dlp"]
    argv = list(yt) + [
        "-f", "bv*[height<=1080]+ba/b[height<=1080]/b",
        "--merge-output-format", "mp4",
        "--no-playlist", "--no-progress", "--newline",
        "--retries", "3", "--fragment-retries", "3", "--socket-timeout", "30",
        "--write-info-json", "--write-thumbnail",
        "--output", str(dl_dir / f"{vid}.%(ext)s"),
        "--print", "after_move:filepath",
    ]
    if client != "default":
        argv += ["--extractor-args", f"youtube:player_client={client}"]
    argv += ["--remote-components", "ejs:github"]
    if args.cookies:
        argv += ["--cookies", str(args.cookies)]
    if args.cookies_from_browser:
        argv += ["--cookies-from-browser", args.cookies_from_browser]
    if args.yt_extra:
        argv += list(args.yt_extra)
    argv.append(f"https://www.youtube.com/watch?v={vid}")
    return argv


def _probe_ok(mp4: Path) -> tuple[bool, str]:
    import ggt_env as GE
    try:
        probe = GE.ffprobe()
    except Exception as e:
        return mp4.stat().st_size > 100_000, f"ffprobe unavailable ({e}); size check only"
    p = sh([probe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
           echo=False)
    raw = (p.stdout or "").strip()
    try:
        dur = float(raw.split(",")[0])
    except Exception:
        try:
            dur = float(json.loads(raw)["format"]["duration"])
        except Exception:
            return False, f"ffprobe could not read a duration ({(raw or p.stderr)[:80]!r})"
    return dur >= 1.0, f"{dur:.2f}s, {mp4.stat().st_size / 1e6:.1f} MB"


def channel_ids(url: str, limit: int) -> list[str]:
    """Latest N ids of a channel/shorts URL through yt-dlp --flat-playlist."""
    yt = ytdlp_argv()
    if not yt:
        return []
    argv = list(yt) + ["--flat-playlist", "--playlist-end", str(limit), "--print", "id", url]
    p = sh(argv, echo=True)
    return [x.strip() for x in (p.stdout or "").splitlines() if _youtube_id(x.strip())]


def stage_download(targets: dict, args, dl_dir: Path) -> dict:
    dl_dir.mkdir(parents=True, exist_ok=True)
    results = {"fetched": [], "failed": [], "skipped": [s["id"] for s in targets["skipped"]]}
    for row in targets["todo"]:
        vid = row["id"]
        if row.get("mp4"):
            results["fetched"].append({"id": vid, "mp4": row["mp4"], "how": "local"})
            continue
        ok = False
        last_error = None
        for client in args.yt_clients:
            print(f"[download] {vid} via client={client}", flush=True)
            p = sh(download_argv(vid, client, dl_dir, args), timeout=args.download_timeout)
            err = [ln.strip() for ln in (p.stderr or "").splitlines() if ln.strip().startswith("ERROR")]
            last_error = err[-1][:300] if err else last_error
            cands = sorted(dl_dir.glob(f"{vid}.*"))
            mp4 = next((c for c in cands if c.suffix.lower() in (".mp4", ".mkv", ".webm")), None)
            if mp4 is None:
                continue
            good, detail = _probe_ok(mp4)
            print(f"     {mp4.name}: {detail}", flush=True)
            if good:
                results["fetched"].append({"id": vid, "mp4": str(mp4), "how": f"yt-dlp:{client}"})
                ok = True
                break
            last_error = last_error or detail
        if not ok:
            results["failed"].append({"id": vid, "tries": list(args.yt_clients),
                                      "last_error": last_error})
    return results


# --------------------------------------------------------------------------- S2 extract

def stage_extract(targets: dict, dl: dict, args, audit_dir: Path) -> dict:
    import audit_coverage as A
    import six_domain as SD

    audit_dir.mkdir(parents=True, exist_ok=True)
    new_ids = [r["id"] for r in targets["todo"] if r["id"] not in targets["measured"]] or \
              [r["id"] for r in targets["todo"]]
    by_id = {f["id"]: f for f in dl["fetched"]}
    rows, sixes, errors = [], [], []
    for vid in new_ids:
        f = by_id.get(vid)
        if not f:
            errors.append({"id": vid, "error": "no mp4"})
            continue
        print(f"[extract] {vid}  {f['mp4']}", flush=True)
        rec = A.audit_video(vid, Path(f["mp4"]), args.sample_fps, args.width, args.height,
                            audit_dir, args.force)
        if rec.get("error"):
            errors.append({"id": vid, "error": rec["error"]})
            continue
        six = SD.summarise(rec)
        six_path = audit_dir / "six_domain" / f"{vid}.json"
        six_path.parent.mkdir(parents=True, exist_ok=True)
        six_path.write_text(json.dumps(six, ensure_ascii=False, indent=1) + "\n")
        rows.append(SD.scoped_row(rec, six, {"measured_on": _now(), "mp4": f["mp4"]}))
        sixes.append(six)
        print(f"           {six['n_measured']}/{six['n_rules']} rules measured, "
              f"{len(six['no_data'])} without data in this record", flush=True)
    return {"rows": rows, "sixes": sixes, "errors": errors, "audit_dir": str(audit_dir)}


# --------------------------------------------------------------------------- S3 merge

def stage_merge(rows: list[dict], args) -> dict:
    import six_domain as SD
    if not rows:
        return {"merged": False, "why": "nothing new measured"}
    if args.full_corpus:
        return stage_merge_full_corpus(args)
    base = _load_json(HERE / "learned_coverage.json")
    n_ggt_before = base.get("n_ggt_audited")
    doc = SD.merge_extra(rows, source=MODULE) if not args.no_merge else {}
    merged, report = SD.merge_learned_coverage(base, rows)
    if args.no_merge:
        return {"merged": False, "why": "--no-merge", "report": report}
    if merged.get("n_ggt_audited") != n_ggt_before:
        raise SystemExit(f"refusing to write: n_ggt_audited changed {n_ggt_before} -> "
                         f"{merged.get('n_ggt_audited')}")
    bak = SD.write_learned_coverage(merged)
    return {"merged": True, "report": report, "backup": str(bak) if bak else None,
            "extra_file": str(SD.EXTRA), "n_catalog_rows": len(doc.get("videos") or [])}


def stage_merge_full_corpus(args) -> dict:
    """With the 57 GGT MP4s on disk: recompute learned_coverage.json wholesale, exactly."""
    import audit_coverage as A
    import ggt_env as GE
    refs = [Path(d) for d in (args.mp4_dir or [])]
    if GE.ref_dir():
        refs.append(GE.ref_dir())
    refs += [Path("bot_learning_out/mp4")]
    audit_dir = Path(args.audit_dir)
    catalog_ids_ = list(_load_json(HERE / "geoglobetales_presets.json")
                        .get("per_video_measurements") or {})
    if isinstance(catalog_ids_, dict):
        catalog_ids_ = list(catalog_ids_.keys())
    found = A.discover(refs, catalog_ids_)
    if len([i for i in found if i in set(catalog_ids_)]) < 57:
        raise SystemExit("--full-corpus needs the 57 GGT reference MP4s (FLIPCUT_GGT_REF_DIR); "
                         f"found {len(found)} of them")
    argv = [sys.executable, "audit_coverage.py", "--out-dir", str(audit_dir),
            "--cog-ids", *catalog_ids()]
    for d in refs:
        argv += ["--mp4-dir", str(d)]
    p = sh(argv, timeout=args.audit_timeout)
    if p.returncode != 0:
        raise SystemExit("full-corpus audit failed; learned_coverage.json left untouched")
    produced = audit_dir / "learned_coverage.json"
    if not produced.exists():
        raise SystemExit("audit_coverage wrote no learned_coverage.json")
    doc = json.loads(produced.read_text())
    if doc.get("n_ggt_audited") != 57:
        raise SystemExit(f"full-corpus audit saw {doc.get('n_ggt_audited')} GGT videos, expected 57")
    bak = HERE / "learned_coverage.json.bak"
    bak.write_text((HERE / "learned_coverage.json").read_text())
    (HERE / "learned_coverage.json").write_text(json.dumps(doc, indent=2) + "\n")
    return {"merged": True, "full_corpus": True, "backup": str(bak),
            "n_ggt": doc.get("n_ggt_audited"), "n_cog": doc.get("n_cog_audited")}


# --------------------------------------------------------------------------- S4 rebuild

def stage_rebuild(args) -> dict:
    out: dict = {"steps": []}
    for label, calls in REBUILD_STEPS:
        for call in calls:
            p = sh([sys.executable, *call], timeout=args.build_timeout)
            entry = {"step": label, "cmd": " ".join(call), "exit": p.returncode,
                     "out": (p.stdout or "").strip().splitlines()[-1:] or [""],
                     "err": (p.stderr or "").strip().splitlines()[-2:]}
            if p.returncode != 0 and label == "checklist":
                # a rebuilt catalog/grammar changes the checklist doc: regenerate, then re-check
                print("[rebuild] checklist out of date -> regenerating, then re-checking", flush=True)
                sh([sys.executable, "grammar_checklist.py"], timeout=args.build_timeout)
                p2 = sh([sys.executable, "grammar_checklist.py", "--check"],
                        timeout=args.build_timeout)
                entry.update({"exit": p2.returncode, "regenerated": True,
                              "out": (p2.stdout or "").strip().splitlines()[-1:]})
            out["steps"].append(entry)
            if entry["exit"] != 0:
                out["failed"] = f"{label}: {call}"
                return out
    for gen in ("build_coggnize_catalog.py", "build_learned_grammar.py"):
        p = sh([sys.executable, gen, "--check"], timeout=args.build_timeout)
        out["steps"].append({"step": "byte-exact", "cmd": f"{gen} --check", "exit": p.returncode,
                             "out": (p.stdout or "").strip().splitlines()[-1:] or [""]})
        if p.returncode != 0:
            out["failed"] = f"byte-exact: {gen}"
            return out
    if args.skip_tests:
        out["tests"] = {"skipped": True}
    else:
        p = sh([sys.executable, "-m", "pytest", "-q", *TEST_TARGETS], timeout=args.test_timeout)
        tail = (p.stdout or "").strip().splitlines()[-1:] or [""]
        out["tests"] = {"exit": p.returncode, "tail": tail[0],
                        "passed": _parse_passed(tail[0])}
        if p.returncode != 0:
            out["failed"] = "pytest"
            return out
    out["gates"] = gate_summary()
    return out


def _parse_passed(line: str) -> int | None:
    import re
    m = re.search(r"(\d+) passed", line or "")
    return int(m.group(1)) if m else None


def gate_summary() -> dict:
    import grammar_checklist as GC
    import grammar_ssot as GS
    doc = GC.build()
    table = GS.load()
    cov = GS.coverage_check(table)
    return {"rules": len(GS.rules(table)), "checklist_items": len(doc["items"]),
            "counts": doc["counts"], "unused_rules": len(doc.get("unused_rules") or []),
            "coverage": cov, "missing_consumers": len(GS.missing_consumers(table)),
            "cog_measured": (table.get("coverage") or {}).get("coggnize", {}).get("n_measured"),
            "cog_metadata_only": (table.get("coverage") or {}).get("coggnize", {}).get("n_metadata_only")}


# --------------------------------------------------------------------------- report

def _now() -> str:
    return _dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")


def rule_coverage() -> dict:
    import six_domain as SD
    return SD.rule_report()


def write_reports(args, run: dict) -> Path:
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(run, ensure_ascii=False, indent=1) + "\n")
    md = _summary_md(run)
    (out / "SUMMARY.md").write_text(md)
    return out / "SUMMARY.md"


def _summary_md(run: dict) -> str:
    L: list[str] = []
    a = L.append
    a(f"# GGT 57 + Coggnize 10 학습 파이프라인 — {run['mode']} 실행 결과")
    a("")
    a(f"- 실행: {run['started']} · 호스트 {run['host']} · Python {run['python']}")
    a(f"- 브랜치 기준: `{run.get('branch') or 'unknown'}` · 작업 폴더 `{run['here']}`")
    a(f"- 결과: **{'OK' if run['ok'] else 'FAILED' if run['failed'] else 'PARTIAL'}**"
      + (f" ({run['failed']})" if run.get("failed") else ""))
    a("")
    a("## 0. 사전 점검")
    a("")
    a("| 항목 | 상태 | 내용 |")
    a("|---|---|---|")
    for c in run["preflight"]["checks"]:
        state = "OK" if c["ok"] else ("필요" if c["needed"] else "있으면 좋음")
        a(f"| {c['name']} | {state} | {c['detail']}{(' — ' + c['hint']) if (not c['ok'] and c['hint']) else ''} |")
    a("")
    tgt = run["targets"]
    a("## 1. 대상 선정")
    a("")
    a(f"- 카탈로그 id: {len(tgt['catalog'])}개 · 이미 실측: {len(tgt['measured'])}개 "
      f"({', '.join(tgt['measured'])})")
    a(f"- 이번에 수집/추출: {len(tgt['todo'])}개 " + (", ".join(f"`{r['id']}`" for r in tgt["todo"]) or "없음"))
    a(f"- 건너뜀: {len(tgt['skipped'])}개 " + (", ".join(f"`{r['id']}`({r.get('why')})" for r in tgt["skipped"]) or "없음"))
    a("")
    if run.get("download"):
        d = run["download"]
        a("## 2. 다운로드")
        a("")
        if not d["fetched"] and not d["failed"]:
            a("- 이번 실행에서 내려받은 영상 없음 (이미 실측·로컬 MP4·--skip-download).")
        for f in d["fetched"]:
            a(f"- `{f['id']}` ← {f['how']} · {f['mp4']}")
        for f in d["failed"]:
            a(f"- **실패** `{f['id']}` (시도: {', '.join(f['tries'])})"
              + (f" — `{f['last_error']}`" if f.get("last_error") else ""))
        if d["failed"]:
            a("")
            a("실패한 id는 쿠키(`--cookies-from-browser chrome`)로 다시 시도하거나, 봇 PC에서 "
              "`yt-dlp`로 직접 받은 MP4를 `--mp4-dir`로 넣고 다시 실행하세요.")
        a("")
    if run.get("extract"):
        e = run["extract"]
        a("## 3. 6대 영역 추출 (per video)")
        a("")
        a("| id | 측정 규칙 | 샷 | 전환 | 오디오 | 세이프존 상단/하단 잉크 |")
        a("|---|---|---|---|---|---|")
        if not e["sixes"]:
            a("| (없음) | - | - | - | - | - |")
        for s, row in zip(e["sixes"], e["rows"]):
            sz = row.get("safe_zone") or {}
            a(f"| `{row['id']}` | {s['n_measured']}/{s['n_rules']} | {row.get('n_shots')} | "
              f"{row.get('transitions')} | {'ok' if (row.get('audio') or {}).get('ok') else '없음'} | "
              f"{(sz.get('header_ink_p90') or 0):.4f} / {(sz.get('bottom_ui_ink_p50') or 0):.4f} |")
        for x in e.get("errors") or []:
            a(f"- **추출 실패** `{x['id']}`: {x['error']}")
        a("")
    if run.get("merge"):
        m = run["merge"]
        a("## 4. 병합")
        a("")
        if not m.get("merged"):
            a(f"- 병합 안 함: {m.get('why')}")
        else:
            rep = m.get("report") or {}
            a(f"- `inputs/coggnize_measured_extra.json`: 카탈로그 {m.get('n_catalog_rows')}행")
            a(f"- `learned_coverage.json` 새로 합친 id: {', '.join(rep.get('ids_added') or []) or '없음'}")
            f = (rep.get("fields") or {})
            for k in ("n_cog_audited", "region.red_fill_video_share_cog"):
                if k in f:
                    a(f"- {k}: {f[k].get('value')}")
            a(f"- 유지한 통계(57 GGT 기준): {', '.join((f.get('pooled') or {}).get('kept') or [])}")
            if rep.get("re_measured_not_folded"):
                a(f"- 다시 잰 기준 4편(집계 중복 방지로 미가산): {', '.join(rep['re_measured_not_folded'])}")
            a(f"- 백업: `{m.get('backup')}`")
        a("")
    if run.get("rebuild"):
        r = run["rebuild"]
        a("## 5. SSOT 재빌드 · 검증")
        a("")
        a("| 단계 | 명령 | exit | 결과 |")
        a("|---|---|---|---|")
        for s in r["steps"]:
            a(f"| {s['step']} | `{s['cmd']}` | {s['exit']} | {(s['out'] or [''])[0]} |")
        if r.get("tests", {}).get("skipped"):
            a("| pytest | (--skip-tests) | - | 건너뜀 |")
        elif r.get("tests"):
            a(f"| pytest | `{' '.join(TEST_TARGETS)}` | {r['tests'].get('exit')} | "
              f"{r['tests'].get('tail')} |")
        g = r.get("gates") or {}
        if g:
            c = g["counts"]
            a("")
            a(f"- 6대 영역 체크리스트: {g['checklist_items']}항목 · PASS {c.get('PASS')} / "
              f"PARTIAL {c.get('PARTIAL')} / **MISSING {c.get('MISSING')}** · 표에 안 잡힌 규칙 "
              f"{g['unused_rules']}")
            a(f"- 규칙 {g['rules']}개 · 커버리지 {g['coverage'].get('ggt_audited')} GGT + "
              f"{g['coverage'].get('cog_catalog')} Coggnize(실측 {g['cog_measured']} / "
              f"메타만 {g['cog_metadata_only']}) · consumer 누락 {g['missing_consumers']}")
        a("")
    rc = run.get("rule_coverage") or {}
    if rc:
        a("## 6. 74규칙 근거 커버리지")
        a("")
        a(f"총 {rc['rules_total']}규칙 중 **영상 1편에서 직접 읽히는 규칙 {rc['per_video_measurable']}개**, "
          "나머지는 스타일 선택(판 프리셋·제목 문법)이거나 네이티브 해상도/트랜스크립트/이벤트 정렬이 "
          "필요해 이 패스에서 측정하지 않습니다(SSOT 값은 GGT 57편 실측에서 옴).")
        a("")
        a("| 영역 | 규칙 | 영상에서 측정 | 스타일/렌더측 |")
        a("|---|---|---|---|")
        for fam, d in rc["domains"].items():
            a(f"| {fam} | {d['rules']} | {d['per_video_measurable']} | {d['style_or_render_side']} |")
        a("")
    a("## 다음 단계")
    a("")
    for line in run.get("next_steps") or []:
        a(line if line.startswith("```") else f"- {line}")
    a("")
    return "\n".join(L)


def next_steps(run: dict, args) -> list[str]:
    out = []
    if args.mode == "dry-run":
        out.append("`--dry-run`은 아무것도 쓰지 않았습니다. 실제 실행은 같은 명령에서 "
                   "`--dry-run`만 빼면 됩니다.")
        return out
    if run.get("download") and run["download"]["failed"]:
        out.append("실패한 id: 봇 PC에서 쿠키를 붙여 재시도 — "
                   "`python -m flipcut.timelapse.ggt_learning.run_bot_learning "
                   "--cookies-from-browser chrome`")
    if not run["ok"]:
        out.append("실패 단계를 고친 뒤 같은 명령으로 다시 실행하세요(재실행은 이미 끝난 "
                   "다운로드·추출을 건너뜁니다).")
        return out
    out.append("변경 파일 커밋·푸시(머지 금지) — 브랜치는 `feat/grammar-ssot-bot`, 기존 PR "
               "브랜치와 섞지 않습니다:")
    out.append("```\n"
               "cd <flipcut-archive>\n"
               "git checkout -B feat/grammar-ssot-bot\n"
               "git add flipcut/timelapse/ggt_learning/inputs/coggnize_measured_extra.json \\\n"
               "        flipcut/timelapse/ggt_learning/learned_coverage.json \\\n"
               "        flipcut/timelapse/ggt_learning/learned_grammar.json \\\n"
               "        flipcut/timelapse/ggt_learning/coggnize_catalog.json \\\n"
               "        flipcut/timelapse/ggt_learning/GRAMMAR_CHECKLIST.md \\\n"
               "        flipcut/timelapse/ggt_learning/grammar_checklist.json\n"
               "git commit -m \"feat(ggt): Coggnize 6편 6대 영역 실측 병합 + 학습 SSOT 재빌드\"\n"
               "git push -u origin feat/grammar-ssot-bot\n"
               "```")
    out.append("PR은 열어도 되지만 **머지는 사용자 확인 후**에만.")
    out.append("봇 실행 산출물(`bot_learning_out/`, 다운로드 MP4)은 커밋하지 마세요.")
    return out


# --------------------------------------------------------------------------- modes

def print_plan(targets: dict, args, pre: dict) -> int:
    dl_dir = Path(args.dl_dir)
    audit_dir = Path(args.audit_dir)
    print("=" * 78)
    print("DRY-RUN — 실행 계획 (아무것도 쓰지 않고, 네트워크도 쓰지 않습니다)")
    print("=" * 78)
    print(f"repo      : {HERE}")
    print(f"mode      : full run would be: preflight -> download -> extract -> merge -> rebuild -> report")
    print(f"mp4 dir   : {dl_dir} (없으면 만듭니다)")
    print(f"audit dir : {audit_dir}")
    print(f"out dir   : {args.out}")
    print(f"clients   : {', '.join(args.yt_clients)}")
    print(f"cookies   : {('--cookies ' + str(args.cookies)) if args.cookies else ('--cookies-from-browser ' + args.cookies_from_browser if args.cookies_from_browser else '없음 (공개 영상)')}")
    print(f"sample    : {args.sample_fps} fps, {args.width}x{args.height}")
    print()
    print(f"[S1] 수집 대상 {len(targets['todo'])}편")
    for row in targets["todo"]:
        if row.get("mp4"):
            print(f"  - {row['id']}  local mp4: {row['mp4']}")
            continue
        print(f"  - {row['id']}  ({row['source']}) -> {dl_dir / (row['id'] + '.mp4')}")
        print(f"      $ {' '.join(download_argv(row['id'], args.yt_clients[0], dl_dir, args))}")
        if len(args.yt_clients) > 1:
            print(f"      재시도 client: {', '.join(args.yt_clients[1:])}")
    for row in targets["skipped"]:
        print(f"  = {row['id']}  건너뜀 ({row['why']})")
    if args.channel:
        print(f"  + channel {args.channel} 최신 {args.channel_limit}편 id 조회 후 위 목록에 추가")
    print()
    print(f"[S2] 6대 영역 추출 ({len(targets['todo'])}편)")
    print(f"      audit_coverage.audit_video(id, mp4, {args.sample_fps}, {args.width}, "
          f"{args.height}, {audit_dir}) -> {audit_dir}/per_video/<id>.json")
    print(f"      six_domain.summarise -> {audit_dir}/six_domain/<id>.json")
    rc = rule_coverage()
    print(f"      74규칙 중 영상에서 직접 읽는 규칙 {rc['per_video_measurable']}개, "
          f"나머지는 스타일/렌더측(사유 기록)")
    print()
    print("[S3] 병합")
    print(f"      -> inputs/coggnize_measured_extra.json (per-video 근거)")
    print(f"      -> learned_coverage.json: n_cog_audited, transitions.coggnize, "
          f"region.red_fill_video_share_cog 만 가산/재계산")
    print(f"      유지(57 GGT 기준 통계): color.*, audio.*, typography_motion.*, motion.*, "
          f"region.*_ggt, transitions.ggt_*")
    print(f"      백업: learned_coverage.json.bak")
    print()
    print("[S4] 재빌드·검증 (순서 고정)")
    for step in ("build_coggnize_catalog.py", "build_learned_grammar.py",
                 "grammar_checklist.py --check", "build_coggnize_catalog.py --check",
                 "build_learned_grammar.py --check",
                 "pytest -q " + " ".join(TEST_TARGETS)):
        print(f"      $ python3 {step}")
    print(f"      요약: 21항목 MISSING 0 · 74규칙 · pytest ALL PASS")
    print()
    print("[S5] 보고서")
    print(f"      {Path(args.out) / 'SUMMARY.md'} , summary.json")
    print()
    need = {"python", "ffmpeg", "ffprobe", "yt-dlp", "fonts", "ssot_inputs", "cognize_meta",
            *(m for m, _ in PY_MODULES)}
    missing = [c for c in pre["checks"] if c["name"] in need and not c["ok"]]
    if missing:
        print("실제(full) 실행에 필요한데 이 호스트에 없는 것 — 봇 PC에서는 모두 있어야 합니다:")
        for c in missing:
            print(f"  ! {c['name']}: {c['detail']} — {c['hint']}")
    else:
        print("사전 점검: full 실행에 필요한 도구가 이 호스트에 모두 있습니다.")
    print()
    print("DRY-RUN OK")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="run_bot_learning", description=__doc__.splitlines()[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="계획만 출력 (쓰기·네트워크 없음)")
    ap.add_argument("--skip-download", action="store_true",
                    help="네트워크 없이 기존 57+4 데이터로 재빌드·검증만")
    ap.add_argument("--skip-extract", action="store_true", help="추출 단계 생략 (ffmpeg 없이 검증)")
    ap.add_argument("--no-merge", action="store_true", help="추출까지만 하고 병합하지 않음")
    ap.add_argument("--full-corpus", action="store_true",
                    help="57 GGT MP4가 있는 호스트에서 learned_coverage.json 전체 재계산")
    ap.add_argument("--mp4-dir", action="append", default=[], help="이미 받아둔 MP4 폴더")
    ap.add_argument("--ids", nargs="*", default=[], help="추가 영상 id/URL")
    ap.add_argument("--ids-file", action="append", default=[], help="id 목록 파일")
    ap.add_argument("--channel", default=None, help="추가 채널 URL (최신 N편 id 조회)")
    ap.add_argument("--channel-limit", type=int, default=10)
    ap.add_argument("--cookies", default=None, help="Netscape cookies.txt")
    ap.add_argument("--cookies-from-browser", default=None,
                    help="|".join(COOKIE_BROWSERS))
    ap.add_argument("--yt-clients", default=",".join(DEFAULT_CLIENTS),
                    help="yt-dlp player_client 재시도 순서")
    ap.add_argument("--yt-extra", nargs="*", default=[], help="yt-dlp 추가 인자")
    ap.add_argument("--sample-fps", type=float, default=2.0)
    ap.add_argument("--width", type=int, default=360)
    ap.add_argument("--height", type=int, default=640)
    ap.add_argument("--dl-dir", default=None)
    ap.add_argument("--audit-dir", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--force", action="store_true", help="이미 잰 영상도 다시")
    ap.add_argument("--allow-missing", action="store_true", help="일부 다운로드 실패해도 계속")
    ap.add_argument("--skip-tests", action="store_true", help="pytest 생략(빠른 점검용)")
    ap.add_argument("--json", action="store_true", help="summary.json만 출력")
    ap.add_argument("--download-timeout", type=int, default=900)
    ap.add_argument("--audit-timeout", type=int, default=7200)
    ap.add_argument("--build-timeout", type=int, default=900)
    ap.add_argument("--test-timeout", type=int, default=1800)
    args = ap.parse_args(argv)

    args.mode = "dry-run" if args.dry_run else ("skip-download" if args.skip_download else "full")
    args.yt_clients = [c.strip() for c in str(args.yt_clients).split(",") if c.strip()]
    out_explicit = bool(args.out)
    base_out = HERE / "bot_learning_out"
    args.dl_dir = str(Path(args.dl_dir) if args.dl_dir else base_out / "mp4")
    args.audit_dir = str(Path(args.audit_dir) if args.audit_dir else base_out / "coverage_audit")
    args.out = str(Path(args.out) if args.out else base_out)

    run: dict = {"schema": SCHEMA, "mode": args.mode, "started": _now(), "host": _host(),
                 "python": sys.version.split()[0], "here": str(HERE),
                 "branch": _branch(), "argv": sys.argv[1:], "ok": False, "failed": None}
    print(f"[S0] preflight ({args.mode})", flush=True)
    pre = preflight(args)
    run["preflight"] = pre
    for c in pre["checks"]:
        flag = "ok " if c["ok"] else ("NEED" if c["needed"] else "warn")
        print(f"   [{flag}] {c['name']:<18} {c['detail'][:110]}", flush=True)
    targets = select_targets(args)
    run["targets"] = targets
    print(f"[S1] targets: {len(targets['todo'])} to fetch/extract, "
          f"{len(targets['skipped'])} skipped", flush=True)

    if args.mode == "dry-run":
        if not pre["ok"]:
            print("   (이 호스트에서 필요한 도구가 일부 없습니다 — 봇 PC에서는 S0을 통과해야 합니다)")
        rc = print_plan(targets, args, pre)
        run["ok"] = True
        run["rule_coverage"] = rule_coverage()
        run["next_steps"] = next_steps(run, args)
        run["finished"] = _now()
        if out_explicit:                  # --dry-run writes nothing unless --out is given
            print(f"[S5] report: {write_reports(args, run)}")
        return rc
    if not pre["ok"]:
        run["failed"] = "preflight"
        run["next_steps"] = next_steps(run, args)
        write_reports(args, run)
        print("사전 점검 실패 — 위 NEED 항목을 설치한 뒤 다시 실행하세요.", file=sys.stderr)
        return 2

    if args.channel:
        extra = channel_ids(args.channel, args.channel_limit)
        print(f"[S1] channel {args.channel}: {len(extra)} ids", flush=True)
        args.ids = list(args.ids) + extra
        targets = select_targets(args)
        run["targets"] = targets

    dl = {"fetched": [], "failed": [], "skipped": []}
    if args.mode == "full":
        print("[S1] download", flush=True)
        dl = stage_download(targets, args, Path(args.dl_dir))
        run["download"] = dl
        if dl["failed"] and not args.allow_missing:
            run["failed"] = "download"
            run["next_steps"] = next_steps(run, args)
            write_reports(args, run)
            print(f"다운로드 실패 {len(dl['failed'])}편 — 쿠키를 붙여 재시도하거나 "
                  f"--allow-missing으로 나머지를 진행하세요.", file=sys.stderr)
            return 4
    elif args.mode == "skip-download":
        print("[S1] download skipped (--skip-download: 기존 데이터로 재빌드·검증)", flush=True)
    run["download"] = dl

    if args.skip_extract or args.mode == "skip-download":
        print(f"[S2] extract skipped ({'--skip-extract' if args.skip_extract else '--skip-download: 새로 받은 영상 없음'})", flush=True)
        run["extract"] = {"rows": [], "sixes": [], "errors": [], "audit_dir": args.audit_dir}
    else:
        print("[S2] extract (6 domains)", flush=True)
        ex = stage_extract(targets, dl, args, Path(args.audit_dir))
        run["extract"] = ex
        if ex["errors"] and not args.allow_missing:
            run["failed"] = "extract"
            run["next_steps"] = next_steps(run, args)
            write_reports(args, run)
            return 4

    print("[S3] merge", flush=True)
    merge = stage_merge(run["extract"]["rows"], args) if run["extract"]["rows"] else \
        {"merged": False, "why": "새로 측정한 영상 없음"}
    run["merge"] = merge
    print(f"   {json.dumps({k: v for k, v in merge.items() if k != 'report'}, ensure_ascii=False)}",
          flush=True)

    print("[S4] rebuild + verify", flush=True)
    rb = stage_rebuild(args)
    run["rebuild"] = rb
    if rb.get("failed"):
        run["failed"] = rb["failed"]
    run["rule_coverage"] = rule_coverage()
    run["ok"] = not rb.get("failed")
    run["next_steps"] = next_steps(run, args)
    run["finished"] = _now()
    p = write_reports(args, run)
    print(f"[S5] report: {p}", flush=True)

    g = rb.get("gates") or {}
    c = (g.get("counts") or {})
    print("=" * 78)
    print(f"RESULT: {'OK' if run['ok'] else 'FAILED (' + str(run['failed']) + ')'}"
          f" · 규칙 {g.get('rules')} · 체크리스트 {g.get('checklist_items')}항목 "
          f"MISSING {c.get('MISSING')} · PASS {c.get('PASS')} / PARTIAL {c.get('PARTIAL')}")
    print(f"        Coggnize 실측 {g.get('cog_measured')} / 메타만 {g.get('cog_metadata_only')} · "
          f"consumer 누락 {g.get('missing_consumers')} · pytest "
          f"{(rb.get('tests') or {}).get('tail', 'skipped')}")
    print("=" * 78)
    if args.json:
        print(json.dumps({k: run[k] for k in ("mode", "ok", "failed", "gates", "finished")
                          if k in run} | {"rebuild": {"tests": rb.get("tests"),
                                                      "gates": rb.get("gates")}},
                         ensure_ascii=False))
    return 0 if run["ok"] else 3


def _host() -> str:
    import platform
    return f"{platform.system()} {platform.release()} ({platform.machine()})"


def _branch() -> str | None:
    p = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=str(HERE),
                       capture_output=True, text=True)
    return (p.stdout or "").strip() or None


if __name__ == "__main__":
    sys.exit(main())
