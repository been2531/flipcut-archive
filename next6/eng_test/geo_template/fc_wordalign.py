"""fc_wordalign — word-level caption timing from TTS audio (faster-whisper, CPU-friendly).

WhisperX is not used here: it pulls PyTorch alignment models and is heavy on CPU-only cloud agents.
faster-whisper (already in the TTS venv) gives stable word timestamps for English narration at ~real-time on CPU.

Usage:
  align_episode(ep_dir) -> writes tts/words.json (+ optional tts/words_asr.json backup)
  merge_or_fallback(ep_dir, lines) -> words dict; falls back to proportional timing if ASR fails."""
import json
import os
import re
import subprocess

import numpy as np

WHISPER_MODEL = os.environ.get("FC_WHISPER_MODEL", "medium.en")


def _load16(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"],
        capture_output=True,
    ).stdout
    return np.frombuffer(raw, np.float32)


def _model():
    from faster_whisper import WhisperModel

    return WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")


def transcribe_words(audio_f32, n_words_expected=None):
    m = _model()
    best = None
    for pad in (8000, 16000, 4000):
        segs, _ = m.transcribe(
            np.pad(audio_f32, (pad, pad)),
            word_timestamps=True,
            language="en",
            condition_on_previous_text=False,
            beam_size=5,
        )
        w = [
            [round(x.start - pad / 16000, 3), round(x.end - pad / 16000, 3), x.word.strip()]
            for s in segs
            for x in (s.words or [])
        ]
        if n_words_expected and len(w) == n_words_expected:
            return w
        if best is None or (n_words_expected and abs(len(w) - n_words_expected) < abs(len(best) - n_words_expected)):
            best = w
    return best or []


def proportional(line_text, dur):
    toks = line_text.split()
    if not toks:
        return []
    step = dur / len(toks)
    return [[round(i * step, 3), round((i + 1) * step, 3), w] for i, w in enumerate(toks)]


def align_line(wav_path, line_text):
    audio = _load16(wav_path)
    n = len(line_text.split())
    words = transcribe_words(audio, n_words_expected=n)
    if len(words) < max(1, n // 2):
        dur = len(audio) / 16000.0
        return proportional(line_text, dur), "proportional"
    return words, "whisper"


def align_episode(ep_dir, lines=None):
    ep_dir = ep_dir.rstrip("/")
    if lines is None:
        import fc_lines as _FL
        _, lines = _FL.load_lines(f"{ep_dir}/lines.json")
    out = {}
    meta = {}
    for k, txt in lines.items():
        wav = f"{ep_dir}/tts/{k}_c.wav"
        if not os.path.exists(wav):
            raise FileNotFoundError(f"missing TTS {wav}")
        words, mode = align_line(wav, txt if isinstance(txt, str) else txt.get("text", ""))
        out[k] = words
        meta[k] = mode
    bak = f"{ep_dir}/tts/words_asr.json"
    if os.path.exists(f"{ep_dir}/tts/words.json"):
        json.dump(json.load(open(f"{ep_dir}/tts/words.json")), open(bak, "w"), indent=0)
    json.dump(out, open(f"{ep_dir}/tts/words.json", "w"), indent=0)
    json.dump(meta, open(f"{ep_dir}/tts/words_align.json", "w"), indent=1)
    return out, meta


def merge_or_fallback(ep_dir):
    """Load words.json; if missing or empty, build proportional from lines + wav duration."""
    ep_dir = ep_dir.rstrip("/")
    import fc_lines as _FL
    _, lines = _FL.load_lines(f"{ep_dir}/lines.json")
    wp = f"{ep_dir}/tts/words.json"
    if os.path.exists(wp):
        w = json.load(open(wp))
        if all(w.get(k) for k in lines):
            return w
    import wave

    out = {}
    for k, txt in lines.items():
        wav = f"{ep_dir}/tts/{k}_c.wav"
        with wave.open(wav, "r") as w:
            dur = w.getnframes() / float(w.getframerate())
        out[k] = proportional(txt if isinstance(txt, str) else txt.get("text", ""), dur)
    return out
