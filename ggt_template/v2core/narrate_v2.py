"""NARRATE (v2 step 1.5): story_v2.json -> Supertonic M1 takes -> master_timeline.json.

Before this module the voice and `out/master_timeline.json` only existed on the
box that made them (both are gitignored build outputs), so a fresh clone could
`validate` but not `mix`/`qc`/`render`. This rebuilds them headless, no model
API in the loop:

1. one Supertonic take per beat (`synth_worker.py`, run in the Supertonic venv,
   one model load) -> <ep>/audio/m1/c_XXX.wav + takes.json
2. if the summed speech can't fit the target length inside audio_first's gap
   band, re-synthesise once at a speed scaled to fit (bounded 0.9-1.5)
3. `audio_first.main()` -> voice.wav + Whisper-aligned master_timeline.json,
   target length = ref_stats.duration, else total_hint, else format ("60s").

Interpreters (override with env vars):
  GGT_SUPERTONIC_PY  python with `supertonic` + soundfile  (default /workspace/venv-supertonic)
  GGT_WHISPER_PY     python with `faster_whisper`, used only when the running
                     python lacks it (see audio_first.whisper_words)
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SUPERTONIC_CANDIDATES = ("/workspace/venv-supertonic/bin/python",)


def supertonic_py() -> str:
    env = os.environ.get("GGT_SUPERTONIC_PY")
    if env:
        return env
    for c in SUPERTONIC_CANDIDATES:
        if Path(c).is_file():
            return c
    raise SystemExit("narrate: no Supertonic python found; set GGT_SUPERTONIC_PY "
                     "(a venv with `pip install supertonic soundfile numpy`)")


def target_total(story: dict) -> float | None:
    rs = story.get("ref_stats") or {}
    if rs.get("duration"):
        return float(rs["duration"])
    if story.get("total_hint"):
        return float(story["total_hint"])
    m = re.match(r"^\s*(\d+(?:\.\d+)?)\s*s\s*$", str(story.get("format") or ""))
    return float(m.group(1)) if m else None


def synth(texts, outdir: Path, speed: float, voice: str, force: bool) -> dict:
    job = {"texts": texts, "speed": speed, "voice": voice,
           "outdir": str(outdir), "force": force}
    outdir.mkdir(parents=True, exist_ok=True)
    jp = outdir / "job.json"
    jp.write_text(json.dumps(job, ensure_ascii=False, indent=1))
    subprocess.run([supertonic_py(), str(ROOT / "synth_worker.py"), str(jp)], check=True)
    return json.loads((outdir / "takes.json").read_text())


MIN_SPEED = 0.70          # slowest pace the voice engine allows (Supertonic: 0.7-2.0)


def chat_s(x: float) -> str:
    return f"{float(x):.2f}".rstrip("0").rstrip(".")


def main(ep: Path, speed: float | None = None, voice: str = "M1", force: bool = False,
         gap: float = 0.45, first: float = 0.10, tail: float = 0.40,
         min_speed: float | None = None) -> dict:
    import audio_first
    story_p = ep / "story_v2.json"
    story = json.loads(story_p.read_text())
    af = story.get("audio_first") or {}
    # `tts` (optional, per beat) is a pronunciation respelling with the same
    # words as `say` (`Seoul` -> `Soul`); captions and alignment keep `say`.
    texts = [b.get("tts") or b["say"] for b in story["beats"]]
    if speed is None:
        speed = float(af.get("speed") or 1.13)
    if min_speed is None:
        min_speed = float(os.environ.get("GGT_NARRATE_MIN_SPEED") or MIN_SPEED)
    voice = af.get("voice") or voice
    first = float(af.get("first_word_s") or first)
    tgt = target_total(story)
    takes_dir = ep / "audio" / "m1"

    doc = synth(texts, takes_dir, speed, voice, force or _stale(takes_dir, texts, speed))
    n = len(texts)
    warn = None
    if tgt:
        speech = sum(t["dur"] for t in doc["takes"])
        lo = first + speech + 0.15 * (n - 1) + tail      # tightest the gap band allows
        hi = first + speech + 0.80 * (n - 1) + tail      # loosest
        if lo > tgt * 1.02 or hi < tgt * 0.98:
            fit = tgt - first - tail - gap * (n - 1)
            # 0.9 was the old floor and it silently gave up below it; 0.70 is
            # about as slow as the voice still reads, and the shortfall past
            # that is reported instead of hidden
            new = max(min_speed, min(1.5, speed * speech / max(1.0, fit)))
            print(json.dumps({"narrate": "refit speed", "speech_s": round(speech, 2),
                              "target": tgt, "speed": speed, "new_speed": round(new, 3)}))
            speed = round(new, 3)
            doc = synth(texts, takes_dir, speed, voice, True)
            speech = sum(t["dur"] for t in doc["takes"])
            # Still short at the floor? Say so instead of ending quietly 40 % early
            # (the dingo cut shipped 35.6 s of a 62.12 s target): the refit used to
            # clamp at 0.9 and return the short timeline without a word.
            reach = first + speech + 0.80 * (n - 1) + tail
            if abs(speed - min_speed) < 1e-6 and reach < tgt * 0.97:
                warn = (f"narration cannot fill the target: {chat_s(reach)} s at the "
                        f"slowest allowed speed {min_speed}x, target {chat_s(tgt)} s "
                        f"({100.0 * (reach / tgt - 1.0):+.1f} %)")
                print("narrate: WARNING " + warn, file=sys.stderr)

    tl = audio_first.main(str(story_p), str(takes_dir), str(ep / "out"),
                          gap=gap, first=first, tail=tail, target_total=tgt)
    rep = {"target_total": tgt, "speed": speed, "total": tl["total"],
           "alignment": tl["alignment"]}
    if tgt and tl["total"] < tgt * 0.97 and not warn:
        warn = (f"timeline is {chat_s(tl['total'])} s of a {chat_s(tgt)} s target "
                f"({100.0 * (tl['total'] / tgt - 1.0):+.1f} %)")
    if warn:
        rep["short_of_target_s"] = round(tgt - tl["total"], 2) if tgt else None
        rep["warning"] = warn
        try:
            (ep / "out" / "narration_report.json").write_text(json.dumps(rep, indent=1))
        except Exception:                                         # noqa: BLE001
            pass
    return rep


def _stale(takes_dir: Path, texts, speed: float) -> bool:
    """synth_worker reuses any existing c_XXX.wav; force when text or speed moved."""
    p = takes_dir / "takes.json"
    if not p.is_file():
        return any(takes_dir.glob("c_*.wav"))
    try:
        d = json.loads(p.read_text())
        return (abs(float(d.get("speed")) - speed) > 1e-6
                or [t["text"] for t in d["takes"]] != list(texts))
    except Exception:                                             # noqa: BLE001
        return True


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    print(json.dumps(main(Path(sys.argv[1]).resolve()), ensure_ascii=False))
