"""Headless one-shot pipeline: preflight → narrate → mix → QC → render → sheet.

Bots write `story_v2.json`. This module does the rest with no model in the loop,
no upload, and no `thumbnails.set`.

    python3 ggt.py produce darien_gap
    python3 ggt.py produce darien_gap --end 90 --chunks 2 --no-notify
    scripts/produce.sh darien_gap          # cron / Routinizer wrapper

Outputs land in a deterministic folder:

    /workspace/review/<ep>/<ep>_final.mp4
    /workspace/review/<ep>/<ep>_sheet.jpg
    /workspace/review/<ep>/produce_status.json
    /workspace/review/<ep>/produce.log
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import episode

HERE = Path(__file__).resolve().parent          # v2core/
GGT = HERE.parent                               # ggt_template/
KST = ZoneInfo("Asia/Seoul")
FPS = 30
NOTIFY = Path("/home/box/routinizer/notify_telegram.py")
REVIEW_ROOT = Path("/workspace/review")
MIN_FREE_GB = float(os.environ.get("GGT_PRODUCE_MIN_FREE_GB") or 8)
WHISPER_DEFAULT = "small.en"
VENVS = {
    "supertonic": Path(os.environ.get("GGT_SUPERTONIC_PY") or "/workspace/venv-supertonic/bin/python"),
    "whisper": Path(os.environ.get("GGT_WHISPER_PY") or "/workspace/venv-whisper/bin/python"),
}
KO_TITLE = {
    "darien_gap": "다리엔 갭",
    "hormuz_bypass": "호르무즈 우회로",
    "inchon_1950": "인천상륙작전",
    "uk": "영국",
    "bridge_demo": "브리지 데모",
}
# Gates that compose many frames: they belong in post-render QC, not preflight.
PRE_GATES = (
    "WPM_BAND", "CLAUSE_MAX", "EVENT_GAP", "HOLD_ALIVE", "CAM_BURST",
    "ZOOM_BAND", "CAM_FLOW", "FILL_CONTEXT", "CAPTION_BOX", "SILENCE_ZERO",
    "PAUSE_BAND", "PLATE_TURN", "SFX_LAYER", "MIX_HEADROOM", "NUMBER_CONTEXT",
    "PROP_QUALITY", "PROP_REASON", "INFRA_BUILD", "VO_MATCH",
)
# A short PNG at 1080x1920 is typically 0.8–2.5 MB; keep a floor plus headroom.
BYTES_PER_FRAME = 2_000_000


class ProduceError(Exception):
    """A named pipeline failure with a short, user-facing reason."""

    def __init__(self, stage: str, reason: str, *, notify_fail: bool = True):
        super().__init__(reason)
        self.stage = stage
        self.reason = reason
        self.notify_fail = notify_fail


def now_kst() -> datetime:
    return datetime.now(KST)


def iso(ts: datetime | None = None) -> str:
    return (ts or now_kst()).isoformat(timespec="seconds")


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha_json(obj) -> str:
    return sha_bytes(json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str).encode())


def engine_code_hash() -> str:
    h = hashlib.sha256()
    for folder in (HERE, GGT):
        for name in ("assets_bridge.py", "premium_props.py"):
            p = folder / name
            if p.is_file():
                h.update(p.name.encode())
                h.update(p.read_bytes())
    for p in sorted(HERE.glob("*.py")):
        if p.name == "produce.py":
            continue
        h.update(p.name.encode())
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


def review_dir(ep: Path) -> Path:
    d = REVIEW_ROOT / ep.name
    d.mkdir(parents=True, exist_ok=True)
    return d


def display_name(ep: Path, story: dict | None = None) -> str:
    if ep.name in KO_TITLE:
        return KO_TITLE[ep.name]
    title = (story or {}).get("title") or ep.name
    return str(title).split("·")[0].strip() or ep.name


def load_story(ep: Path) -> dict:
    p = ep / "story_v2.json"
    if not p.is_file():
        raise ProduceError("preflight", f"story_v2.json이 없습니다: {ep}")
    return json.loads(p.read_text())


def stamp_path(ep: Path) -> Path:
    return episode.out_dir() / "produce_stamp.json"


def load_stamp(ep: Path) -> dict:
    p = stamp_path(ep)
    if not p.is_file():
        return {}
    try:
        return json.loads(p.read_text())
    except Exception:                                               # noqa: BLE001
        return {}


def save_stamp(ep: Path, doc: dict) -> None:
    p = stamp_path(ep)
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=1))


def free_gb(path: Path) -> float:
    usage = shutil.disk_usage(path)
    return usage.free / (1024 ** 3)


# --------------------------------------------------------------------------- preflight


def _cam_keys(beat: dict):
    cam = beat.get("cam") or {}
    keys = []
    if cam.get("moves"):
        for m in cam["moves"]:
            if isinstance(m, (list, tuple)) and len(m) >= 4:
                keys.append((float(m[1]), float(m[2]), float(m[3])))
    elif all(k in cam for k in ("lon", "lat", "hd")):
        keys.append((float(cam["lon"]), float(cam["lat"]), float(cam["hd"])))
    return keys


def _plate_files(name: str) -> tuple[Path, Path]:
    import plate
    return plate.BM / f"{name}.jpg", plate.BM / f"{name}_land.png"


def _resolve_prop(icon: str) -> Path | None:
    if not icon:
        return None
    try:
        import premium_props
        p = premium_props.path(icon)
        if p is not None and Path(p).is_file():
            return Path(p)
    except Exception:                                               # noqa: BLE001
        pass
    import assets_bridge as B
    name = icon.strip()
    if name.startswith("model:"):
        return B.model_path(name[6:])
    if name.startswith("extrude:"):
        return B._find(f"icons/extrude/{name[8:]}.png")
    if name.startswith("flag:"):
        cand = GGT / "assets" / "flags3d" / f"{name[5:].upper()}.png"
        return cand if cand.is_file() else None
    return B.model_path(name) or B.icon_path(name)


def _resolve_flag(flag: str) -> Path | None:
    if not flag:
        return None
    p = _resolve_prop(f"flag:{flag}")
    if p:
        return p
    import assets_bridge as B
    for rel in (
        f"flags3d/{flag.upper()}.png",
        f"flags3d/{flag}.png",
        f"flags/{flag}.png",
        f"flags/{flag.lower()}.png",
        f"emblems/{flag}.png",
    ):
        q = B._find(rel) if hasattr(B, "_find") else (GGT / "assets" / rel)
        if q and Path(q).is_file():
            return Path(q)
        q = GGT / "assets" / rel
        if q.is_file():
            return q
    return None


def running_render_pids(ep_name: str, extra_dir: Path | None = None) -> list[int]:
    """PIDs of other ggt/render processes already working this episode."""
    me = os.getpid()
    hits = []
    needle = ep_name.encode()
    for proc in Path("/proc").iterdir():
        if not proc.name.isdigit():
            continue
        pid = int(proc.name)
        if pid == me:
            continue
        try:
            cmd = (proc / "cmdline").read_bytes().replace(b"\x00", b" ")
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            continue
        if not cmd:
            continue
        if needle not in cmd and not (
            extra_dir and str(extra_dir).encode() in cmd
        ):
            continue
        if b"ggt.py" in cmd or b"render_frames" in cmd or b"run_render" in cmd:
            # Ignore our own produce wrapper / grep-like helpers
            if b" produce " in cmd + b" " and b" render " not in cmd + b" ":
                continue
            hits.append(pid)
    return sorted(set(hits))


def preflight(ep: Path, story: dict, *, frames_needed: int | None = None) -> dict:
    checks = []

    def ok(name, passed, detail=""):
        checks.append({"check": name, "ok": bool(passed), "detail": detail})
        return bool(passed)

    import schema
    rep = schema.validate(story)
    ok("story_valid", rep["ok"],
       "0 errors" if rep["ok"] else "; ".join(
           f"{e.get('code')}: {e.get('msg')}" for e in (rep.get("errors") or [])[:6]))
    if not rep["ok"]:
        raise ProduceError("preflight", "스토리 검사가 실패했습니다: " +
                           "; ".join(f"{e.get('code')} {e.get('msg')}" for e in rep["errors"][:4]))

    for label, path in VENVS.items():
        if not ok(f"venv_{label}", path.is_file(), str(path)):
            raise ProduceError("preflight", f"{label} 실행 파일이 없습니다")

    ff = episode.ffmpeg()
    if not ok("ffmpeg", bool(ff) and (Path(ff).is_file() or shutil.which(ff)), str(ff)):
        raise ProduceError("preflight", "ffmpeg를 찾지 못했습니다")

    os.environ.setdefault("GGT_WHISPER_MODEL", WHISPER_DEFAULT)
    ok("whisper_model", os.environ.get("GGT_WHISPER_MODEL") == WHISPER_DEFAULT,
       os.environ.get("GGT_WHISPER_MODEL"))

    # Same-episode render already in flight: stop before we write anything else.
    busy = running_render_pids(ep.name, ep)
    if not ok("not_busy", not busy, f"pids={busy}"):
        raise ProduceError("preflight",
                           "이 편은 이미 렌더가 진행 중이라 여기서 손대지 않습니다")

    free = free_gb(REVIEW_ROOT if REVIEW_ROOT.exists() else Path("/workspace"))
    need = MIN_FREE_GB
    if frames_needed:
        need = max(need, (frames_needed * BYTES_PER_FRAME) / (1024 ** 3) + 2)
    if not ok("disk", free >= need, f"{free:.1f} GB free, need >= {need:.1f} GB"):
        raise ProduceError("preflight", f"디스크 공간이 부족합니다 (남은 {free:.1f} GB)")

    # A plate *name* in story.basemap.plates may be an older alias; what
    # matters is that every authored camera is served by a real file (the
    # world plate is the fallback). Missing listed names are recorded, not
    # a hard fail, when every camera still has coverage.
    import plate
    from gv2 import Cam
    listed = list((story.get("basemap") or {}).get("plates") or [])
    try:
        world = plate.world()
    except Exception as e:                                          # noqa: BLE001
        raise ProduceError("preflight", f"베이스맵 목록을 읽지 못했습니다: {e}") from e
    if not world:
        raise ProduceError("preflight", "세계 지도 판(world)이 없습니다")
    listed_missing = [n for n in listed if not all(p.is_file() for p in _plate_files(n))]
    wjpg, wland = _plate_files(world["name"])
    if not wjpg.is_file() or not wland.is_file():
        raise ProduceError("preflight", f"세계 지도 판 파일이 없습니다: {world['name']}")
    seen, unserved = [world["name"]], []
    for beat in story.get("beats") or []:
        for lon, lat, hd in _cam_keys(beat):
            try:
                picked = plate.source(Cam(lon, lat, hd))
            except Exception as e:                                  # noqa: BLE001
                unserved.append(f"{lon:.2f},{lat:.2f}: {e}")
                continue
            name = (picked or {}).get("name")
            if not name:
                unserved.append(f"{lon:.2f},{lat:.2f}: no plate")
                continue
            jpg, land = _plate_files(name)
            if not jpg.is_file() or not land.is_file():
                unserved.append(name)
            elif name not in seen:
                seen.append(name)
    detail = f"served={seen}"
    if listed_missing:
        detail += f", listed_missing={listed_missing}"
    if not ok("plates", not unserved, detail):
        raise ProduceError("preflight",
                           "카메라가 쓸 지도 판이 없습니다: " + ", ".join(unserved[:8]))

    missing_props, missing_src, missing_flags = [], [], []
    import assets_bridge as B
    for beat in story.get("beats") or []:
        for ov in beat.get("overlays") or []:
            kind = ov.get("kind")
            if kind == "prop" and ov.get("icon") and not _resolve_prop(ov["icon"]):
                missing_props.append(ov["icon"])
            if kind == "crowd" and ov.get("icon") and not _resolve_prop(ov["icon"]):
                missing_props.append(ov["icon"])
            if kind in ("inset", "archive") and ov.get("src") and not B.resolve_image(ov["src"]):
                missing_src.append(ov["src"])
            if kind == "flag_card" and ov.get("flag") and not _resolve_flag(ov["flag"]):
                missing_flags.append(ov["flag"])
    # unique, stable
    missing_props = sorted(set(missing_props))
    missing_src = sorted(set(missing_src))
    missing_flags = sorted(set(missing_flags))
    if not ok("props", not missing_props, f"missing={missing_props[:8]}"):
        raise ProduceError("preflight",
                           "필요한 모형이 없습니다: " + ", ".join(missing_props[:8]))
    if not ok("photos", not missing_src, f"missing={missing_src[:6]}"):
        raise ProduceError("preflight",
                           "필요한 사진이 없습니다: " + ", ".join(missing_src[:6]))
    if not ok("flags", not missing_flags, f"missing={missing_flags[:6]}"):
        raise ProduceError("preflight",
                           "필요한 국기가 없습니다: " + ", ".join(missing_flags[:6]))

    return {"ok": all(c["ok"] for c in checks), "checks": checks, "plates": seen,
            "listed_missing_plates": listed_missing}


# --------------------------------------------------------------------------- skip / hash


def narrate_fingerprint(ep: Path, story: dict) -> str:
    af = story.get("audio_first") or {}
    texts = [b.get("tts") or b.get("say") for b in story.get("beats") or []]
    return sha_json({
        "story": sha_file(ep / "story_v2.json"),
        "texts": texts,
        "speed": float(af.get("speed") or 1.13),
        "voice": af.get("voice") or "M1",
        "whisper": os.environ.get("GGT_WHISPER_MODEL") or WHISPER_DEFAULT,
        "total_hint": story.get("total_hint"),
        "format": story.get("format"),
        "ref_stats": story.get("ref_stats"),
    })


def mix_fingerprint(ep: Path) -> str:
    out = ep / "out"
    return sha_json({
        "timeline": sha_file(out / "master_timeline.json"),
        "voice": sha_file(out / "voice.wav"),
        "story": sha_file(ep / "story_v2.json"),
        "sfx": sha_file(HERE / "sfx.py"),
        "render_v2": sha_file(HERE / "render_v2.py"),
    })


def narrate_outputs_ok(ep: Path, story: dict) -> bool:
    out = ep / "out"
    tl_p = out / "master_timeline.json"
    voice = out / "voice.wav"
    if not tl_p.is_file() or not voice.is_file() or voice.stat().st_size < 1000:
        return False
    try:
        tl = json.loads(tl_p.read_text())
        if float(tl.get("total") or 0) <= 0:
            return False
        v = Path(tl.get("voice") or voice)
        if not v.is_file():
            return False
    except Exception:                                               # noqa: BLE001
        return False
    takes = ep / "audio" / "m1" / "takes.json"
    if not takes.is_file():
        return False
    try:
        import narrate_v2
        texts = [b.get("tts") or b["say"] for b in story["beats"]]
        speed = float((story.get("audio_first") or {}).get("speed") or 1.13)
        if narrate_v2._stale(ep / "audio" / "m1", texts, speed):
            return False
    except Exception:                                               # noqa: BLE001
        return False
    return True


def mix_outputs_ok(ep: Path) -> bool:
    wav = ep / "out" / "mix_83s.wav"
    rep = ep / "out" / "mix_report.json"
    return wav.is_file() and wav.stat().st_size > 1000 and rep.is_file()


def total_frames(ep: Path, end: int | None) -> int:
    tl = json.loads((ep / "out" / "master_timeline.json").read_text())
    n = int(round(float(tl["total"]) * FPS))
    if end is not None:
        return max(0, min(int(end), n))
    return n


def missing_frames(seg: Path, start: int, end: int) -> list[int]:
    miss = []
    for i in range(start, end):
        p = seg / f"f_{i:05d}.png"
        if not p.is_file() or p.stat().st_size < 800:
            miss.append(i)
    return miss


# --------------------------------------------------------------------------- stages


def run_narrate(ep: Path, story: dict, *, force: bool, stamp: dict, log) -> dict:
    fp = narrate_fingerprint(ep, story)
    if not force and stamp.get("narrate") == fp and narrate_outputs_ok(ep, story):
        log("narrate: skip (inputs unchanged)")
        return {"ok": True, "skipped": True, "hash": fp}
    log("narrate: running (GGT_WHISPER_MODEL="
        f"{os.environ.get('GGT_WHISPER_MODEL', WHISPER_DEFAULT)})")
    import narrate_v2
    os.environ.setdefault("GGT_WHISPER_MODEL", WHISPER_DEFAULT)
    try:
        rep = narrate_v2.main(ep, force=force)
    except Exception as e:                                          # noqa: BLE001
        raise ProduceError("narrate", f"내레이션 단계에서 실패했습니다: {e}") from e
    if not narrate_outputs_ok(ep, story):
        raise ProduceError("narrate", "내레이션이 끝났지만 타임라인 또는 음성 파일이 없습니다")
    stamp["narrate"] = fp
    log(f"narrate: total={rep.get('total')}s alignment={rep.get('alignment')}")
    return {"ok": True, "skipped": False, "hash": fp, "report": {
        k: rep.get(k) for k in ("target_total", "speed", "total", "alignment")
    }}


def run_mix(ep: Path, *, force: bool, stamp: dict, log) -> dict:
    fp = mix_fingerprint(ep)
    if not force and stamp.get("mix") == fp and mix_outputs_ok(ep):
        log("mix: skip (inputs unchanged)")
        return {"ok": True, "skipped": True, "hash": fp}
    log("mix: running")
    import render_v2
    tl = json.loads((ep / "out" / "master_timeline.json").read_text())
    try:
        render_v2.make_mix(tl, episode.out_dir() / "mix_83s.wav")
    except Exception as e:                                          # noqa: BLE001
        raise ProduceError("mix", f"믹스 단계에서 실패했습니다: {e}") from e
    if not mix_outputs_ok(ep):
        raise ProduceError("mix", "믹스 파일이 만들어지지 않았습니다")
    stamp["mix"] = fp
    return {"ok": True, "skipped": False, "hash": fp}


def _gate_map(story, tl, cam, cam_r):
    import qc_v2
    import render_v2
    out = episode.out_dir()
    gates = {
        "WPM_BAND": lambda: qc_v2.gate_wpm(tl, story),
        "CLAUSE_MAX": lambda: qc_v2.gate_clause(tl),
        "EVENT_GAP": lambda: qc_v2.gate_event_gap(story, tl),
        "HOLD_ALIVE": lambda: qc_v2.gate_hold(cam, tl),
        "CAM_BURST": lambda: qc_v2.gate_cam_burst(cam, tl, story),
        "ZOOM_BAND": lambda: qc_v2.gate_zoom(cam, tl),
        "CAM_FLOW": lambda: qc_v2.gate_cam_flow(cam, tl),
        "FILL_CONTEXT": lambda: qc_v2.gate_fill_context(story, tl),
        "CAPTION_BOX": lambda: qc_v2.gate_caption(tl),
        "SILENCE_ZERO": lambda: qc_v2.gate_silence(tl),
        "PAUSE_BAND": lambda: qc_v2.gate_pause(tl),
        "PLATE_TURN": lambda: qc_v2.gate_plate(story, tl),
        "SFX_LAYER": lambda: qc_v2.gate_sfx(out / "mix_report.json"),
        "MIX_HEADROOM": lambda: qc_v2.gate_mix(out / "mix_report.json"),
        "NUMBER_CONTEXT": lambda: qc_v2.gate_number_context(story),
    }
    try:
        import premium_props
        gates["PROP_QUALITY"] = lambda: premium_props.gate_prop_quality(story)
    except Exception:                                               # noqa: BLE001
        pass
    try:
        import qc_stage
        gates.update(qc_stage.pre_gates(story, tl))
    except Exception:                                               # noqa: BLE001
        pass
    # names kept for completeness; post-render uses qc_v2.main()
    _ = cam_r, render_v2
    return gates


def run_pre_qc(log) -> dict:
    import gv2
    import render_v2
    story, tl = render_v2.load()
    cam = gv2.build_camera(story, tl)
    cam_r = render_v2.build_camera(story, tl)
    gates_fn = _gate_map(story, tl, cam, cam_r)
    rows = []
    for name in PRE_GATES:
        fn = gates_fn.get(name)
        if fn is None:
            continue
        try:
            row = fn()
        except Exception as e:                                      # noqa: BLE001
            row = {"gate": name, "ok": False, "error": str(e)[:200]}
        rows.append(row)
        log(("PASS " if row.get("ok") else "FAIL ") + row.get("gate", name))
    failed = [r["gate"] for r in rows if not r.get("ok")]
    doc = {"ok": not failed, "passed": sum(1 for r in rows if r.get("ok")),
           "total": len(rows), "failed": failed, "gates": rows}
    (episode.out_dir() / "qc_pre.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=1, default=str))
    if failed:
        raise ProduceError("qc_pre",
                           "렌더 전 검사에서 문제가 나왔습니다: " + ", ".join(failed[:8]))
    return doc


def run_post_qc(log, *, partial: bool = False) -> dict:
    if partial:
        log("qc_post: skipped (partial frame range; full QC needs a full render)")
        return {"ok": True, "skipped": True, "partial": True, "passed": None,
                "total": None, "failed": []}
    import qc_v2
    qc_v2.main()
    p = episode.out_dir() / "qc_v2.json"
    doc = json.loads(p.read_text()) if p.is_file() else {"passed": 0, "total": 0, "gates": []}
    failed = [g.get("gate") for g in doc.get("gates") or [] if not g.get("ok")]
    doc["failed"] = failed
    doc["ok"] = doc.get("passed") == doc.get("total") and not failed
    log(f"qc_post: {doc.get('passed')}/{doc.get('total')}  failed={failed}")
    return doc


def _wipe_frames_if_stale(ep: Path, start: int, end: int, stamp: dict, force: bool, log) -> str:
    """Return a render fingerprint; drop frames if the story or engine moved."""
    import render_v2
    story, tl = render_v2.load()
    # Range is not part of the hash: a short test's frames must stay valid
    # for a later full run. produce.py itself is excluded so pipeline-script
    # edits do not invalidate a finished render.
    fp = sha_json({
        "compiled_story": sha_json(story),
        "timeline": sha_file(ep / "out" / "master_timeline.json"),
        "engine": engine_code_hash(),
    })
    seg = episode.seg_dir()
    if force or stamp.get("render") != fp:
        # only drop frames in the requested window so a short test cannot
        # clobber a longer render of the same episode (and vice versa: a
        # full run with a new hash still clears 0..end-1).
        dropped = 0
        for i in range(start, end):
            p = seg / f"f_{i:05d}.png"
            if p.is_file():
                p.unlink()
                dropped += 1
        for p in episode.out_dir().glob("counts_*.json"):
            try:
                a, b = [int(v) for v in p.stem.split("_")[1:3]]
            except Exception:                                       # noqa: BLE001
                continue
            if a < end and b > start:
                p.unlink()
        log(f"render: stale or --force, dropped {dropped} frames in {start}..{end}")
        stamp.pop("render", None)
    return fp


def run_render(ep: Path, *, start: int, end: int, chunks: int, nice: int,
               stamp: dict, force: bool, log) -> dict:
    if end <= start:
        return {"ok": True, "skipped": True, "frames": 0, "reason": "empty range"}
    fp = _wipe_frames_if_stale(ep, start, end, stamp, force, log)
    seg = episode.seg_dir()
    miss = missing_frames(seg, start, end)
    if not miss:
        log(f"render: skip, {end - start} frames already present")
        stamp["render"] = fp
        return {"ok": True, "skipped": True, "frames": end - start, "missing": 0,
                "hash": fp, "chunks": 0}
    n_chunks = max(1, min(int(chunks), len(miss), end - start))
    step = (end - start + n_chunks - 1) // n_chunks
    log(f"render: {len(miss)} missing of {end - start}, {n_chunks} chunks, nice {nice}")
    logdir = review_dir(ep) / "produce_chunks"
    logdir.mkdir(parents=True, exist_ok=True)
    procs = []
    py = sys.executable
    ggt = GGT / "ggt.py"
    for i in range(n_chunks):
        a = start + i * step
        b = min(end, start + (i + 1) * step)
        if a >= b:
            continue
        if not missing_frames(seg, a, b):
            log(f"  chunk {i}: {a}-{b} already complete")
            continue
        lp = logdir / f"r{i}_{a}_{b}.log"
        lf = lp.open("w")
        cmd = ["nice", "-n", str(nice), py, str(ggt), "render", ep.name,
               "--start", str(a), "--end", str(b), "--resume"]
        log(f"  chunk {i}: " + " ".join(cmd))
        procs.append((i, a, b, lf, subprocess.Popen(
            cmd, cwd=str(GGT), stdout=lf, stderr=subprocess.STDOUT,
            env={**os.environ, "GGT_WHISPER_MODEL": os.environ.get(
                "GGT_WHISPER_MODEL", WHISPER_DEFAULT)},
        )))
        if i == 0 and n_chunks > 1:
            time.sleep(3)
    rc_fail = []
    for i, a, b, lf, proc in procs:
        rc = proc.wait()
        lf.close()
        if rc != 0:
            rc_fail.append({"chunk": i, "start": a, "end": b, "rc": rc})
            log(f"  chunk {i} failed rc={rc}")
    still = missing_frames(seg, start, end)
    if rc_fail or still:
        raise ProduceError(
            "render",
            f"렌더가 끝나지 않았습니다 (실패한 구간 {len(rc_fail)}, 빠진 프레임 {len(still)})",
        )
    stamp["render"] = fp
    return {"ok": True, "skipped": False, "frames": end - start, "missing": 0,
            "chunks": len(procs), "hash": fp}


def run_merge(ep: Path, end: int, dest: Path, log, *, partial: bool = False) -> dict:
    dest.parent.mkdir(parents=True, exist_ok=True)
    import render_frames
    try:
        out = render_frames.merge(dest=dest, n=end, partial=partial)
    except Exception as e:                                          # noqa: BLE001
        raise ProduceError("merge", f"영상을 붙이는 단계에서 실패했습니다: {e}") from e
    if not dest.is_file() or dest.stat().st_size < 1000:
        raise ProduceError("merge", "최종 영상 파일이 만들어지지 않았습니다")
    log(f"merge: {dest} ({dest.stat().st_size} bytes) engine={out}")
    return {"ok": True, "mp4": str(dest), "bytes": dest.stat().st_size}


def contact_sheet(ep: Path, end: int, dest: Path, log, tiles: int = 24) -> dict:
    from PIL import Image
    seg = episode.seg_dir()
    if end <= 0:
        return {"ok": False, "reason": "no frames"}
    step = max(1, end // tiles)
    idxs = list(range(0, end, step))[:tiles]
    if idxs[-1] != end - 1:
        idxs.append(end - 1)
    imgs = []
    for i in idxs:
        p = seg / f"f_{i:05d}.png"
        if p.is_file():
            imgs.append((i, Image.open(p).convert("RGB")))
    if not imgs:
        raise ProduceError("sheet", "콘택트 시트에 쓸 프레임이 없습니다")
    cols = 6 if len(imgs) >= 6 else max(1, len(imgs))
    tw, th = 180, 320
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * th), (16, 18, 22))
    for n, (i, im) in enumerate(imgs):
        r, c = divmod(n, cols)
        sheet.paste(im.resize((tw, th)), (c * tw, r * th))
    dest.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dest, quality=90)
    log(f"sheet: {dest} tiles={len(imgs)}")
    # optional REF|OURS sheet — never fatal (needs ref_stills)
    ref = None
    try:
        stills = list(episode.stills_dir().glob("t*"))
        if stills:
            import make_sheet
            make_sheet.main()
            built = episode.out_root() / f"{ep.name}_v2_vs_ref_sheet.png"
            if built.is_file():
                ref = review_dir(ep) / f"{ep.name}_vs_ref.png"
                shutil.copy2(built, ref)
    except Exception as e:                                          # noqa: BLE001
        log(f"sheet: ref comparison skipped ({e})")
    return {"ok": True, "sheet": str(dest), "tiles": len(imgs),
            "vs_ref": str(ref) if ref else None}


def maybe_fix(ep: Path, qc: dict, *, start: int, end: int, chunks: int,
              nice: int, stamp: dict, dest: Path, sheet: Path, log) -> dict:
    """One automatic retry where the engine can actually do something."""
    failed = list(qc.get("failed") or [])
    if not failed:
        return {"attempted": False, "ok": True}
    mix_fail = any(g in failed for g in ("MIX_HEADROOM", "SFX_LAYER"))
    layer_fail = "LAYER_MIN" in failed
    miss = missing_frames(episode.seg_dir(), start, end)
    actions = []
    if mix_fail:
        log("fix: remaking the mix once")
        stamp.pop("mix", None)
        actions.append("mix")
        run_mix(ep, force=True, stamp=stamp, log=log)
        run_merge(ep, end, dest, log, partial=False)
    if miss or layer_fail:
        # missing or incomplete frames only — a LAYER_MIN fail on a complete
        # render is a story/engine issue, not something a second paint fixes
        # unless counts were stale.
        meta = episode.out_dir() / "layer_counts_meta.json"
        stale = False
        try:
            import render_v2
            story, _tl = render_v2.load()
            stale = json.loads(meta.read_text()).get("story_hash") != render_v2.story_hash(story)
        except Exception:                                           # noqa: BLE001
            stale = bool(miss)
        if miss or stale:
            log("fix: re-rendering missing or stale frames once")
            actions.append("render")
            if stale:
                stamp.pop("render", None)
            run_render(ep, start=start, end=end, chunks=chunks, nice=nice,
                       stamp=stamp, force=stale, log=log)
            run_merge(ep, end, dest, log, partial=False)
            try:
                contact_sheet(ep, end, sheet, log)
            except ProduceError:
                pass
        else:
            log("fix: LAYER_MIN failed on a complete fresh render; not re-painting")
    if not actions:
        return {"attempted": False, "ok": False, "failed": failed,
                "reason": "no automatic fix for " + ", ".join(failed[:8])}
    qc2 = run_post_qc(log)
    return {"attempted": True, "actions": actions, "ok": qc2.get("ok"),
            "qc": {"passed": qc2.get("passed"), "total": qc2.get("total"),
                   "failed": qc2.get("failed")}}


# --------------------------------------------------------------------------- notify + status


def notify(status: str, title: str, result: str, todo: str) -> None:
    if not NOTIFY.is_file():
        return
    cmd = [sys.executable, str(NOTIFY),
           "--status", status, "--title", title, "--bot", "GlobeFlip",
           "--task", "영상 만들기", "--result", result, "--todo", todo,
           "--immediate"]
    subprocess.run(cmd, check=False)


def notify_failure(ep: Path, story: dict, stage: str) -> None:
    name = display_name(ep, story)
    notify("❌", f"{name} 작업이 멈췄어요",
           f"{name} 편을 만드는 중에 문제가 생겨서 멈추었어요.",
           "제가 원인 확인하고 다시 돌릴게요.")
    _ = stage


def notify_success(ep: Path, story: dict, *, qc_ok: bool) -> None:
    name = display_name(ep, story)
    if qc_ok:
        notify("🙋", f"{name} 영상 검수 부탁드려요",
               f"{name} 편 영상이 준비됐어요. 올려달라는 뜻이 아니라, 한 번 봐주시면 좋겠어요.",
               "보시고 괜찮으면 말씀해 주세요.")
    else:
        notify("❌", f"{name} 검사에서 문제가 나왔어요",
               f"{name} 편 영상은 만들었지만 자동 검사에서 걸리는 부분이 있어요. 올려서는 안 돼요.",
               "제가 확인한 뒤 다시 말씀드릴게요.")


def write_status(ep: Path, doc: dict) -> Path:
    dest = review_dir(ep) / "produce_status.json"
    dest.write_text(json.dumps(doc, ensure_ascii=False, indent=1, default=str))
    try:
        shutil.copy2(dest, episode.out_dir() / "produce_status.json")
    except Exception:                                               # noqa: BLE001
        pass
    return dest


class _Tee:
    def __init__(self, path: Path, stream):
        self.path = path
        self.stream = stream
        path.parent.mkdir(parents=True, exist_ok=True)
        self.fp = path.open("a", encoding="utf-8")

    def write(self, data):
        self.stream.write(data)
        self.fp.write(data)
        self.fp.flush()
        return len(data)

    def flush(self):
        self.stream.flush()
        self.fp.flush()

    def close(self):
        try:
            self.fp.close()
        except Exception:                                           # noqa: BLE001
            pass


def run(ep: Path, args) -> int:
    os.environ.setdefault("GGT_WHISPER_MODEL", WHISPER_DEFAULT)
    started = now_kst()
    rd = review_dir(ep)
    log_path = rd / "produce.log"
    status = {
        "episode": ep.name,
        "started_at": iso(started),
        "ok": False,
        "stage": "start",
        "stages": {},
        "mp4": None,
        "sheet": None,
        "error": None,
        "kst": "Asia/Seoul",
    }
    story = {}
    no_notify = bool(getattr(args, "no_notify", False))
    tee_out = _Tee(log_path, sys.stdout)
    tee_err = _Tee(log_path, sys.stderr)
    old_out, old_err = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = tee_out, tee_err

    def log(msg: str):
        print(f"[{iso()}] {msg}", flush=True)

    try:
        log(f"produce {ep.name} start")
        story = load_story(ep)
        chunks = int(getattr(args, "chunks", 6) or 6)
        nice = int(getattr(args, "nice", 19) or 19)
        start = int(getattr(args, "start", 0) or 0)
        end_opt = getattr(args, "end", None)
        force = bool(getattr(args, "force", False))
        dest = rd / f"{ep.name}_final.mp4"
        sheet = rd / f"{ep.name}_sheet.jpg"
        status["mp4"] = str(dest)
        status["sheet"] = str(sheet)

        status["stage"] = "preflight"
        pf = preflight(ep, story, frames_needed=None)
        status["stages"]["preflight"] = pf
        log("preflight ok: " + ", ".join(
            c["check"] for c in pf["checks"] if c["ok"]))
        if getattr(args, "preflight", False):
            status["ok"] = True
            status["stage"] = "preflight_only"
            status["finished_at"] = iso()
            write_status(ep, status)
            log("preflight-only done")
            return 0

        stamp = {} if force else load_stamp(ep)

        status["stage"] = "narrate"
        nar = run_narrate(ep, story, force=force, stamp=stamp, log=log)
        status["stages"]["narrate"] = nar
        save_stamp(ep, stamp)

        status["stage"] = "mix"
        mx = run_mix(ep, force=force, stamp=stamp, log=log)
        status["stages"]["mix"] = mx
        save_stamp(ep, stamp)

        end = total_frames(ep, None if end_opt is None else int(end_opt))
        if start < 0:
            start = 0
        if start > end:
            raise ProduceError("render", "시작 프레임이 끝 프레임보다 뒤에 있습니다")
        # A short --end is a pipeline trial: do not overwrite the full-episode
        # layer-count file and do not run gates that assume every frame exists.
        full_end = total_frames(ep, None)
        partial = end < full_end or start > 0
        status["frames"] = {"start": start, "end": end, "full_end": full_end, "partial": partial}

        # refine disk check now that we know the frame count
        need_frames = max(0, end - start)
        free = free_gb(Path("/workspace"))
        if free < max(MIN_FREE_GB, need_frames * BYTES_PER_FRAME / (1024 ** 3) + 2):
            raise ProduceError("preflight", f"디스크 공간이 부족합니다 (남은 {free:.1f} GB)")

        status["stage"] = "qc_pre"
        pre_qc = run_pre_qc(log)
        status["stages"]["qc_pre"] = {
            "ok": pre_qc["ok"], "passed": pre_qc["passed"],
            "total": pre_qc["total"], "failed": pre_qc["failed"],
        }

        status["stage"] = "render"
        rnd = run_render(ep, start=start, end=end, chunks=chunks, nice=nice,
                         stamp=stamp, force=force, log=log)
        status["stages"]["render"] = rnd
        save_stamp(ep, stamp)

        status["stage"] = "merge"
        merged = run_merge(ep, end, dest, log, partial=partial)
        status["stages"]["merge"] = merged

        status["stage"] = "sheet"
        if (rnd.get("skipped") and not force and sheet.is_file()
                and sheet.stat().st_size > 1000):
            log(f"sheet: skip, {sheet} already present")
            sh = {"ok": True, "skipped": True, "sheet": str(sheet)}
        else:
            sh = contact_sheet(ep, end, sheet, log)
        status["stages"]["sheet"] = sh

        status["stage"] = "qc_post"
        post = run_post_qc(log, partial=partial)
        status["stages"]["qc_post"] = {
            "ok": post.get("ok"), "passed": post.get("passed"),
            "total": post.get("total"), "failed": post.get("failed"),
        }

        status["stage"] = "fix"
        fix = maybe_fix(ep, post, start=start, end=end, chunks=chunks, nice=nice,
                        stamp=stamp, dest=dest, sheet=sheet, log=log)
        status["stages"]["fix"] = {k: v for k, v in fix.items() if k != "qc"}
        if fix.get("attempted") and fix.get("qc"):
            status["stages"]["qc_post_after_fix"] = fix["qc"]
            post_ok = bool(fix.get("ok"))
        else:
            post_ok = bool(post.get("ok"))

        save_stamp(ep, stamp)
        qc_ok = post_ok
        status["ok"] = bool(dest.is_file()) and qc_ok
        status["stage"] = "done" if status["ok"] else "qc_failed"
        status["finished_at"] = iso()
        write_status(ep, status)
        log(f"produce finished ok={status['ok']} mp4={dest}")
        if not no_notify:
            if qc_ok:
                notify_success(ep, story, qc_ok=True)
            else:
                notify_success(ep, story, qc_ok=False)
        return 0 if qc_ok else 1
    except ProduceError as e:
        status["ok"] = False
        status["stage"] = e.stage
        status["error"] = {"stage": e.stage, "reason": e.reason}
        status["finished_at"] = iso()
        write_status(ep, status)
        log(f"FAIL [{e.stage}] {e.reason}")
        if not no_notify and e.notify_fail:
            notify_failure(ep, story, e.stage)
        return 1
    except Exception as e:                                          # noqa: BLE001
        status["ok"] = False
        status["error"] = {"stage": status.get("stage"), "reason": str(e),
                           "trace": traceback.format_exc()[-2000:]}
        status["finished_at"] = iso()
        write_status(ep, status)
        log("FAIL unexpected: " + str(e))
        traceback.print_exc()
        if not no_notify:
            notify_failure(ep, story, status.get("stage") or "unknown")
        return 1
    finally:
        sys.stdout, sys.stderr = old_out, old_err
        tee_out.close()
        tee_err.close()
