"""Normalise VO text before TTS WER (lean pipeline C5). Shared by takes_nolock and unit tests."""
import re

_NUM_WORDS = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
    "eight": "8", "nine": "9", "ten": "10", "eleven": "11", "twelve": "12", "thirteen": "13", "fourteen": "14",
    "fifteen": "15", "sixteen": "16", "seventeen": "17", "eighteen": "18", "nineteen": "19", "twenty": "20",
    "thirty": "30", "forty": "40", "fifty": "50", "sixty": "60", "seventy": "70", "eighty": "80", "ninety": "90",
    "hundred": "100", "thousand": "1000", "million": "1000000", "first": "1", "second": "2", "third": "3",
    "fourth": "4", "fifth": "5", "sixth": "6", "seventh": "7", "eighth": "8", "ninth": "9", "tenth": "10",
}


def _words_to_digits(s):
    """Coarse number-word -> digit tokens (enough for WER on map Shorts lines)."""
    out = []
    for w in s.split():
        lw = w.lower()
        if lw in _NUM_WORDS:
            out.append(_NUM_WORDS[lw])
        elif re.fullmatch(r"\d+\.?", lw.rstrip(".")):
            out.append(lw.rstrip("."))
        elif lw == "point":
            out.append(".")
        else:
            out.append(lw)
    return " ".join(out)


def normalise_wer_text(s, respellings=None):
    """Reference and hypothesis strings -> comparable token string for jiwer.wer."""
    if not s:
        return ""
    s = s.lower()
    if respellings:
        for pname, entry in respellings.items():
            if isinstance(entry, dict) and entry.get("tts"):
                s = re.sub(re.escape(pname.lower()), entry["tts"].lower(), s, flags=re.I)
    s = re.sub(r"\bkilometres?\b", "km", s)
    s = re.sub(r"\bnumber\s+one\b", "1", s)
    s = re.sub(r"\b1\.\s*$", "1", s)
    s = re.sub(r"[^a-z0-9.' ]", " ", s.replace("-", " "))
    s = _words_to_digits(s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"(\d)\s*\.\s*(\d)", r"\1.\2", s)
    s = re.sub(r"\bkilometers\b", "km", s)
    s = re.sub(r"\s*\.\s*", ".", s)
    s = re.sub(r"(?<=\d)\.(?=\d)", ".", s)
    return s.strip()
