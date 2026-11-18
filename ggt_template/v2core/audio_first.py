"""AUDIO_FIRST module (v2 step 2).

Supertonic M1 beat takes -> assembled voice -> Whisper forced alignment ->
master_timeline.json where every beat/clause/word carries a measured time.

Nothing here is character-weighted: the times come from an ASR pass over the
assembled voice, mapped back onto the known word sequence with a monotone DP
alignment, then pinned inside the exact sample window each take was pasted in.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
ROOT = Path(__file__).resolve().parent
FFMPEG = str(ROOT / "bin" / "ffmpeg")


def norm(w: str) -> str:
    return re.sub(r"[^a-z0-9]", "", w.lower())


def tokens(text: str) -> list[str]:
    return [t for t in re.split(r"\s+", text.strip()) if t]


def dp_align(known: list[str], heard: list[str]):
    """Monotone alignment of known word sequence to ASR words.

    Returns list (len(known)) of heard index or None.
    """
    n, m = len(known), len(heard)
    NEG = -10 ** 9
    score = np.full((n + 1, m + 1), NEG, dtype=np.int32)
    back = np.zeros((n + 1, m + 1), dtype=np.int8)
    score[0, 0] = 0
    for i in range(n + 1):
        for j in range(m + 1):
            s = score[i, j]
            if s == NEG:
                continue
            if i < n and j < m:
                hit = 3 if known[i] == heard[j] else -2
                if s + hit > score[i + 1, j + 1]:
                    score[i + 1, j + 1] = s + hit
                    back[i + 1, j + 1] = 1
            if i < n and s - 1 > score[i + 1, j]:
                score[i + 1, j] = s - 1
                back[i + 1, j] = 2
            if j < m and s - 1 > score[i, j + 1]:
                score[i, j + 1] = s - 1
                back[i, j + 1] = 3
    out = [None] * n
    i, j = n, m
    while i > 0 or j > 0:
        b = back[i, j]
        if b == 1:
            out[i - 1] = j - 1
            i -= 1
            j -= 1
        elif b == 2:
            i -= 1
        else:
            j -= 1
    return out


WHISPER_PY_CANDIDATES = ("/workspace/venv-whisper/bin/python", "/workspace/venv-asr/bin/python")


def whisper_model_name() -> str:
    """GGT_WHISPER_MODEL, else base.en; falls back to a cached small.en so an
    offline box doesn't stall on a download."""
    env = os.environ.get("GGT_WHISPER_MODEL")
    if env:
        return env
    hub = Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface")) / "hub"
    if (hub / "models--Systran--faster-whisper-base.en").is_dir():
        return "base.en"
    if (hub / "models--Systran--faster-whisper-small.en").is_dir():
        return "small.en"
    return "base.en"


def _whisper_subprocess(x16: np.ndarray, model: str):
    """Run faster-whisper in another venv when this python lacks it (the box
    keeps it in venv-whisper, without soundfile). Audio goes over as .npy."""
    import tempfile
    py = os.environ.get("GGT_WHISPER_PY") or next(
        (c for c in WHISPER_PY_CANDIDATES if Path(c).is_file()), None)
    if not py:
        raise SystemExit("audio_first: faster_whisper not importable; set GGT_WHISPER_PY")
    code = (
        "import sys,json,numpy as np\n"
        "from faster_whisper import WhisperModel\n"
        "x=np.load(sys.argv[1]);m=WhisperModel(sys.argv[2],device='cpu',compute_type='int8',cpu_threads=2)\n"
        "segs,info=m.transcribe(x,language='en',word_timestamps=True,vad_filter=False,beam_size=1,condition_on_previous_text=False)\n"
        "w=[[x.word,float(x.start),float(x.end)] for s in segs for x in (s.words or [])]\n"
        "print(json.dumps({'words':w,'duration':float(info.duration)}))\n")
    with tempfile.TemporaryDirectory() as td:
        npy = Path(td) / "x16.npy"
        np.save(npy, x16)
        r = subprocess.run([py, "-c", code, str(npy), model], check=True,
                           capture_output=True, text=True)
    doc = json.loads(r.stdout.strip().splitlines()[-1])
    words = []
    for t, a, b in doc["words"]:
        t = t.strip()
        if t:
            words.append({"w": t, "norm": norm(t), "a": a, "b": b})
    return words, doc["duration"]


def whisper_words(wav: Path):
    x, sr = sf.read(str(wav))
    if x.ndim > 1:
        x = x.mean(1)
    n = int(round(len(x) * 16000 / sr))
    x16 = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
    model = whisper_model_name()
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return _whisper_subprocess(x16, model)
    m = WhisperModel(model, device="cpu", compute_type="int8", cpu_threads=2)
    segs, info = m.transcribe(x16, language="en", word_timestamps=True,
                              vad_filter=False, beam_size=1,
                              condition_on_previous_text=False)
    words = []
    for s in segs:
        for w in (s.words or []):
            t = w.word.strip()
            if t:
                words.append({"w": t, "norm": norm(t), "a": float(w.start), "b": float(w.end)})
    return words, float(info.duration)


_ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen "
         "fourteen fifteen sixteen seventeen eighteen nineteen").split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def _num_words(n: int) -> list[str]:
    """230 -> ['two', 'hundred', 'and', 'thirty']; 23 -> ['twentythree'] (the
    norm of a hyphenated `twenty-three`)."""
    if n < 20:
        return [_ONES[n]]
    if n < 100:
        return [_TENS[n // 10] + (_ONES[n % 10] if n % 10 else "")]
    if n < 1000:
        out = [_ONES[n // 100], "hundred"]
        return out + (["and"] + _num_words(n % 100) if n % 100 else [])
    if n < 10000:
        out = _num_words(n // 1000) + ["thousand"]
        return out + (_num_words(n % 1000) if n % 1000 else [])
    return [str(n)]


def expand_heard_numbers(heard, known_norms):
    """Whisper writes `230`; a story says `two hundred and thirty`. A digit token
    the script never wrote is spelled out (timing split evenly) so the aligner can
    match it, instead of the whole clause falling back to interpolation (Inchon:
    `September 15.` stretched to 5.8 s because `230` matched nothing)."""
    out = []
    for h in heard:
        nm = h["norm"]
        if nm.isdigit() and nm not in known_norms and len(nm) <= 4:
            ws = _num_words(int(nm))
            step = (h["b"] - h["a"]) / len(ws)
            for i, w in enumerate(ws):
                out.append({"w": w, "norm": w, "a": h["a"] + i * step,
                            "b": h["a"] + (i + 1) * step})
        else:
            out.append(h)
    return out


def _split_long(clauses, cmax):
    """Split a clause that runs past the story's own `clause_max_s`.

    greenland's "Iceland took independence in 1944, out of the same crown." is
    10 words and 3.52 s of speech — 0.02 s over the 3.5 s CLAUSE_MAX gate, with
    the story asking for 3.4 s in `audio_first.clause_max_s` all along. The
    split is at the comma nearest the middle (else the word nearest the middle),
    and both halves keep the words they own, so captions, alignment and the WPM
    count are unaffected.
    """
    out = []
    for c in clauses:
        dur = c["t1"] - c["t0"]
        words = c.get("words") or []
        if dur <= cmax + 1e-6 or len(words) < 4:
            out.append(c)
            continue
        n = len(words)
        mid = 0.5 * (c["t0"] + c["t1"])
        cap_toks = str(c.get("cap") or c.get("say") or "").split()
        weak = {"in", "on", "of", "at", "to", "and", "or", "with", "from", "for",
                "the", "a", "an", "that", "but", "as", "by"}
        best, bestcost = None, 1e9
        for k in range(2, n - 1):
            cost = abs(words[k]["a"] - mid)
            if len(cap_toks) == n:
                if str(cap_toks[k - 1]).endswith(","):
                    cost -= 0.40                  # a comma is where the writer broke it
                if str(cap_toks[k]).strip(",.").lower() in weak:
                    cost += 0.35                  # never start a caption on `in 985`
            if cost < bestcost:
                best, bestcost = k, cost
        if best is None:
            out.append(c)
            continue
        ws, rest = words[:best], words[best:]
        frac = best / float(n)

        def half(text):
            tk = str(text or "").split()
            if len(tk) < 2:
                return text, text
            k2 = max(1, min(len(tk) - 1, int(round(len(tk) * frac))))
            return " ".join(tk[:k2]), " ".join(tk[k2:])

        s1, s2 = half(c.get("say"))
        c1, c2 = half(c.get("cap") or c.get("say"))
        out.append(dict(c, say=s1, cap=c1, t1=round(ws[-1]["b"], 3), words=ws))
        out.append(dict(c, i=c.get("i", 0), say=s2, cap=c2,
                        t0=round(rest[0]["a"], 3), words=rest))
    return out


def main(story_path: str, takes_dir: str, out_dir: str, gap: float = 0.45,
         first: float = 0.10, tail: float = 0.40, target_total: float | None = 83.3):
    story = json.loads(Path(story_path).read_text())
    takes = json.loads((Path(takes_dir) / "takes.json").read_text())["takes"]
    beats = story["beats"]
    assert len(takes) == len(beats), (len(takes), len(beats))
    durs = [float(t["dur"]) for t in takes]

    if target_total:
        natural = first + sum(durs) + gap * (len(durs) - 1) + tail
        gap = max(0.15, min(0.80, gap + (target_total - natural) / max(1, len(durs) - 1)))

    starts, t = [], first
    for d in durs:
        starts.append(t)
        t += d + gap
    total = t - gap + tail

    # --- assemble voice -----------------------------------------------------
    out = np.zeros(int(round(total * SR)), dtype=np.float32)
    placed = []
    for i, (tk, a, d) in enumerate(zip(takes, starts, durs)):
        w, sr = sf.read(tk["wav"])
        if sr != SR:
            raise SystemExit(f"{tk['wav']}: {sr} Hz, expected {SR}")
        if w.ndim > 1:
            w = w.mean(1)
        s = int(round(a * SR))
        out[s:s + len(w)] += w[: max(0, len(out) - s)]
        placed.append({"i": i, "a": a, "b": a + d, "wav": tk["wav"], "text": tk["text"]})
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    out_path = Path(out_dir) / "voice.wav"
    sf.write(str(out_path), out, SR)

    # --- forced alignment ---------------------------------------------------
    heard, dur = whisper_words(out_path)
    known = []
    for bi, b in enumerate(beats):
        toks = tokens(b["say"].replace(" — ", ", "))
        for k, tok in enumerate(toks):
            known.append({"w": tok, "norm": norm(tok), "beat": bi, "k": k})
    kn = {k["norm"] for k in known}
    heard = expand_heard_numbers(heard, kn)
    align = dp_align([k["norm"] for k in known], [h["norm"] for h in heard])
    hit = sum(1 for a in align if a is not None)
    if hit < 0.9 * len(known):
        # long-form decoding sometimes drops whole stretches (the same Inchon
        # master gave 17, 141, 172 and 144 words on four runs). Each take is a
        # clean short utterance, so transcribe takes one by one, offset them by
        # their placement, and keep whichever alignment matched more words.
        heard2 = []
        for pl in placed:
            ws, _d = whisper_words(Path(pl["wav"]))
            heard2 += [dict(w, a=w["a"] + pl["a"], b=w["b"] + pl["a"]) for w in ws]
        heard2 = expand_heard_numbers(heard2, kn)
        align2 = dp_align([k["norm"] for k in known], [h["norm"] for h in heard2])
        hit2 = sum(1 for a in align2 if a is not None)
        if hit2 > hit:
            heard, align, hit = heard2, align2, hit2
    # fill unmatched words by interpolation inside their beat window
    for bi, b in enumerate(beats):
        idxs = [i for i, k in enumerate(known) if k["beat"] == bi]
        for pos, i in enumerate(idxs):
            h = align[i]
            if h is not None:
                known[i]["a"], known[i]["b"] = heard[h]["a"], heard[h]["b"]
        # monotone repair + fill
        prev_b = placed[bi]["a"]
        for i in idxs:
            if "a" in known[i]:
                known[i]["a"] = max(known[i]["a"], prev_b)
                known[i]["b"] = max(known[i]["b"], known[i]["a"] + 0.05)
                prev_b = known[i]["a"]
        for pos, i in enumerate(idxs):
            if "a" in known[i]:
                continue
            nxt = next((j for j in idxs[pos + 1:] if "a" in known[j]), None)
            prv = next((j for j in reversed(idxs[:pos]) if "a" in known[j]), None)
            lo = known[prv]["b"] if prv is not None else placed[bi]["a"]
            hi = known[nxt]["a"] if nxt is not None else placed[bi]["b"]
            share = (hi - lo) / max(1, (idxs.index(nxt) - idxs.index(prv)) if (nxt and prv) else 1)
            known[i]["a"] = lo + share * 0.15
            known[i]["b"] = min(hi, known[i]["a"] + share * 0.8)

    # clamp each word into its take window, then rescale the beat's words to
    # exactly span the pasted take (the take boundaries are sample-exact).
    for bi, b in enumerate(beats):
        idxs = [i for i, k in enumerate(known) if k["beat"] == bi]
        a0, b0 = placed[bi]["a"], placed[bi]["b"]
        for i in idxs:
            known[i]["a"] = min(max(known[i]["a"], a0), b0)
            known[i]["b"] = min(max(known[i]["b"], known[i]["a"] + 0.03), b0)
        ws = [known[i] for i in idxs]
        if not ws:
            continue
        span = ws[-1]["b"] - ws[0]["a"]
        if span <= 0:
            continue
        f = (b0 - a0) / span
        for w in ws:
            w["a"] = a0 + (w["a"] - ws[0]["a"]) * f
            w["b"] = a0 + (w["b"] - ws[0]["a"]) * f

    # --- clauses ------------------------------------------------------------
    beats_out = []
    for bi, (b, pl) in enumerate(zip(beats, placed)):
        idxs = [i for i, k in enumerate(known) if k["beat"] == bi]
        wtoks = [known[i] for i in idxs]
        clause_words = [tokens(c["say"]) for c in b["clauses"]]
        # map clause tokens onto the beat's word list, consecutively
        out_clauses, cur = [], 0
        ok = sum(len(cw) for cw in clause_words) == len(wtoks)
        for ci, (c, cw) in enumerate(zip(b["clauses"], clause_words)):
            if ok:
                seg = wtoks[cur:cur + len(cw)]
            else:
                n = len(wtoks)
                lo = int(round(cur * n / max(1, sum(len(x) for x in clause_words))))
                hi = int(round((cur + len(cw)) * n / max(1, sum(len(x) for x in clause_words))))
                seg = wtoks[max(0, lo):max(1, hi)]
            cur += len(cw)
            a = seg[0]["a"] if seg else pl["a"]
            z = seg[-1]["b"] if seg else pl["b"]
            out_clauses.append({"i": ci, "say": c["say"], "cap": c.get("cap") or c["say"],
                                "t0": round(a, 3), "t1": round(z, 3),
                                "words": [{"w": w["w"], "a": round(w["a"], 3), "b": round(w["b"], 3)} for w in seg]})
        cmax = float((story.get("audio_first") or {}).get("clause_max_s") or 3.45)
        if cmax:
            out_clauses = _split_long(out_clauses, cmax)
        beats_out.append({"id": b["id"], "role": b.get("role"), "say": b["say"],
                          "t0": round(pl["a"], 3), "t1": round(pl["b"], 3),
                          "clauses": out_clauses,
                          "words": [{"w": w["w"], "a": round(w["a"], 3), "b": round(w["b"], 3)} for w in wtoks]})

    tl = {
        "total": round(total, 3),
        "voice": str(out_path),
        "speed": takes[0].get("speed"),
        "gap_s": round(gap, 3),
        "first_word_s": round(beats_out[0]["t0"], 3),
        "speech_s": round(sum(durs), 3),
        "words": len(known),
        "wpm": round(len(known) / max(1e-6, total) * 60, 1),
        "spoken_wpm": round(len(known) / max(1e-6, sum(durs)) * 60, 1),
        "alignment": {"known": len(known), "heard": len(heard), "matched": hit,
                      "rate": round(hit / max(1, len(known)), 3)},
        "beats": beats_out,
    }
    (Path(out_dir) / "master_timeline.json").write_text(json.dumps(tl, indent=1, ensure_ascii=False))
    print(json.dumps({k: tl[k] for k in ("total", "speech_s", "words", "wpm", "spoken_wpm", "gap_s", "alignment")}, ensure_ascii=False))
    return tl


if __name__ == "__main__":
    # story, takes_dir, out_dir[, target_total[, gap]] — the target length is the
    # episode's, not the UK episode's (83.3 s was baked in as the default).
    a = sys.argv[1:]
    main(a[0] if len(a) > 0 else str(ROOT / "story_v2.json"),
         a[1] if len(a) > 1 else str(ROOT / "audio" / "beat113"),
         a[2] if len(a) > 2 else str(ROOT / "out"),
         gap=float(a[4]) if len(a) > 4 else 0.45,
         target_total=float(a[3]) if len(a) > 3 else 83.3)
