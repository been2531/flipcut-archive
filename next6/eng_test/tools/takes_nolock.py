# venv-kokoro: python takes_nolock.py <ep_dir> lines.json  → tts/<k>.wav, <k>_c.wav, words.json, takes.json
import concurrent.futures
import hashlib
import json
import os
import re
import subprocess
import sys
import threading

import jiwer
import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel

sys.path.insert(0, os.path.join(os.environ.get("FLIPCUT_ROOT", "/workspace/next6"), "eng_test", "geo_template"))
from fc_lines import load_lines
from fc_paths import GEO_TEMPLATE, VENV_SUPERTONIC
from fc_tts_norm import normalise_wer_text

D = sys.argv[1]
_, lines = load_lines(sys.argv[2])
os.makedirs(f"{D}/tts", exist_ok=True)
PR_PATH = os.path.join(GEO_TEMPLATE, "pronunciations.json")
PR = json.load(open(PR_PATH)) if os.path.exists(PR_PATH) else {}
MAX_TAKES = int(os.environ.get("FC_TTS_MAX_TAKES", "2"))
WER_OK = float(os.environ.get("FC_TTS_WER_MAX", "0.15"))
MODEL = os.environ.get("FC_WHISPER_MODEL", "small.en")
WORKERS = int(os.environ.get("FC_TTS_WORKERS", "2"))


def _read_speed():
    if os.environ.get("FC_TTS_SPEED"):
        return float(os.environ["FC_TTS_SPEED"])
    for p in (os.path.join(D, "episode.json"), os.path.join(os.path.dirname(D), "ggt", "episode.json")):
        if os.path.exists(p):
            try:
                J = json.load(open(p))
                if J.get("tts_speed") is not None:
                    return float(J["tts_speed"])
                if J.get("episode", {}).get("tts_speed") is not None:
                    return float(J["episode"]["tts_speed"])
            except Exception:
                pass
    return 1.10


TTS_SPEED = _read_speed()
_whisper = None
_io_lock = threading.Lock()


def _model():
    global _whisper
    if _whisper is None:
        _whisper = WhisperModel(MODEL, device="cpu", compute_type="int8")
    return _whisper


def load16(p):
    return np.frombuffer(
        subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True).stdout,
        np.float32,
    )


def text(a, pad=8000):
    segs, _ = _model().transcribe(np.pad(a, (pad, pad)), language="en", condition_on_previous_text=False, beam_size=5)
    return " ".join(s.text for s in segs).strip()


def words(a, n):
    best = None
    for pad in (8000, 16000, 4000):
        segs, _ = _model().transcribe(np.pad(a, (pad, pad)), word_timestamps=True, language="en", condition_on_previous_text=False, beam_size=5)
        w = [[round(x.start - pad / 16000, 3), round(x.end - pad / 16000, 3), x.word.strip()] for s in segs for x in s.words]
        if len(w) == n:
            return w
        if best is None or abs(len(w) - n) < abs(len(best) - n):
            best = w
    return best


def _line_hash(txt, resp_used, speed):
    return hashlib.md5((txt + "|" + str(resp_used) + f"|sp{speed:.3f}").encode()).hexdigest()[:10]


def _legacy_line_hash(txt, resp_used):
    return hashlib.md5((txt + "|" + str(resp_used)).encode()).hexdigest()[:10]


def synth_one(k, txt):
    tts_txt = txt
    resp_used = None
    for pname, pentry in PR.items():
        if not isinstance(pentry, dict) or not pentry.get("tts"):
            continue
        if pname.lower() in txt.lower() and pentry["tts"] != pname:
            tts_txt = re.sub(re.escape(pname), pentry["tts"], tts_txt, flags=re.I)
            resp_used = pentry["tts"]
    h = _line_hash(txt, resp_used, TTS_SPEED)
    legacy_h = _legacy_line_hash(txt, resp_used)
    with _io_lock:
        info = json.load(open(f"{D}/tts/takes.json")) if os.path.exists(f"{D}/tts/takes.json") else {}
    prev = info.get(k, {})
    prev_h = prev.get("hash")
    prev_sp = float(prev.get("speed", TTS_SPEED))
    if os.path.exists(f"{D}/tts/{k}_c.wav") and prev_h in (h, legacy_h) and abs(prev_sp - TTS_SPEED) < 1e-3:
        if prev_h != h:
            prev = dict(prev, hash=h, speed=TTS_SPEED)
            info[k] = prev
            with _io_lock:
                json.dump(info, open(f"{D}/tts/takes.json", "w"), indent=1)
        return k, None
    ref = normalise_wer_text(txt, PR)
    best = None

    def _attempt_take(take, speed):
        raw_w = f"{D}/tts/{k}_raw{take}.wav"
        subprocess.run(
            [VENV_SUPERTONIC, "tts", tts_txt, "-o", raw_w, "--voice", "M1", "--lang", "en", "--steps", "12", f"--speed", str(speed)],
            check=True,
            capture_output=True,
        )
        x, sr = sf.read(raw_w)
        x = x if x.ndim == 1 else x.mean(1)
        idx = np.where(np.abs(x) > 0.02 * np.abs(x).max())[0]
        if len(idx):
            x = x[max(0, idx[0] - int(0.01 * sr)): min(len(x), idx[-1] + int(0.08 * sr))].copy()
        n = int(0.004 * sr)
        x[:n] *= np.linspace(0, 1, n)
        n = int(0.03 * sr)
        x[-n:] *= np.linspace(1, 0, n)
        tpath = f"{D}/tts/{k}_t{take}.wav"
        sf.write(tpath, x, sr)
        heard = text(load16(tpath))
        wer = jiwer.wer(ref, normalise_wer_text(heard, PR)) if heard else 1.0
        print(k, "take", take, "WER %.2f" % wer, "speed", speed, "|", heard, flush=True)
        return wer, tpath, heard, take

    for take in range(MAX_TAKES):
        wer, tpath, heard, take_i = _attempt_take(take, TTS_SPEED)
        if best is None or wer < best[0]:
            best = (wer, tpath, heard, take_i)
        if wer <= WER_OK:
            break
    wer, tpath, heard, take = best
    used_speed = TTS_SPEED
    if wer > WER_OK and abs(TTS_SPEED - 1.0) > 1e-3:
        wer1, tpath1, heard1, take1 = _attempt_take(MAX_TAKES, 1.0)
        if wer1 < wer:
            wer, tpath, heard, take = wer1, tpath1, heard1, take1
            used_speed = 1.0
    h = _line_hash(txt, resp_used, used_speed)
    warn_high_wer = wer > WER_OK
    if warn_high_wer:
        print(f"WARN {k} best WER {wer:.2f} > {WER_OK} after {MAX_TAKES} takes (keeping best take)", flush=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tpath, "-ar", "48000", "-ac", "1", f"{D}/tts/{k}.wav"], check=True)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", f"{D}/tts/{k}.wav", "-af", "highpass=f=70,acompressor=threshold=-24dB:ratio=3:attack=4:release=90:knee=4:makeup=1", "-ar", "48000", f"{D}/tts/{k}_c.wav"],
        check=True,
    )
    ww = json.load(open(f"{D}/tts/words.json")) if os.path.exists(f"{D}/tts/words.json") else {}
    ww[k] = words(load16(f"{D}/tts/{k}.wav"), len(txt.split()))
    entry = dict(hash=h, wer=wer, heard=heard, take=take, speed=used_speed)
    if warn_high_wer:
        entry["wer_warn"] = True
    if resp_used:
        entry["respelling"] = resp_used
    with _io_lock:
        info = json.load(open(f"{D}/tts/takes.json")) if os.path.exists(f"{D}/tts/takes.json") else {}
        info[k] = entry
        json.dump(info, open(f"{D}/tts/takes.json", "w"), indent=1)
        json.dump(ww, open(f"{D}/tts/words.json", "w"), indent=1)
    return k, entry


with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ex:
    list(ex.map(lambda kv: synth_one(kv[0], kv[1]), lines.items()))

for f in os.listdir(f"{D}/tts"):
    if "_raw" in f or re.search(r"_t\d+\.wav", f):
        try:
            os.remove(f"{D}/tts/{f}")
        except Exception:
            pass
info = json.load(open(f"{D}/tts/takes.json"))
print("WER:", {k: round(v["wer"], 2) for k, v in info.items() if k in lines})
