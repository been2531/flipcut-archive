"""fc_bgm — ensure episode BGM exists (synthesized loop75-*); fail clearly when missing."""
import os, re, subprocess, sys
_TPL = os.path.dirname(os.path.abspath(__file__))
if _TPL not in sys.path:
    sys.path.insert(0, _TPL)
from fc_paths import FLIPCUT_ROOT
BGM_DIR = os.path.join(FLIPCUT_ROOT, "bgm")
MAKE = os.path.join(BGM_DIR, "make_bgm.py")
PRESET = {"loop75-a.wav": "a", "loop75-b.wav": "b", "loop75-c.wav": "c", "bgm-a.wav": "a", "bgm-b.wav": "b", "bgm-c.wav": "c"}


def preset_for(path):
    base = os.path.basename(path)
    if base in PRESET:
        return PRESET[base]
    m = re.match(r"loop75-([abc])\.wav", base)
    return m.group(1) if m else None


def ensure(path):
    """Return absolute path; synthesize via make_bgm.py if missing."""
    path = os.path.abspath(path)
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return path
    base = os.path.basename(path)
    preset = preset_for(path)
    if not preset:
        raise FileNotFoundError(
            f"[bgm] missing music file {path} and no known synthesis preset — add to bgm/MANIFEST.json or run make_bgm.py"
        )
    if not os.path.exists(MAKE):
        raise FileNotFoundError(f"[bgm] generator missing: {MAKE}")
    out_name = f"bgm-{preset}.wav"
    cwd = BGM_DIR
    subprocess.run([sys.executable, MAKE, preset], check=True, cwd=cwd)
    gen = os.path.join(BGM_DIR, out_name)
    if not os.path.exists(gen):
        raise FileNotFoundError(f"[bgm] make_bgm.py did not produce {gen}")
    target = os.path.join(BGM_DIR, base) if os.path.dirname(path) == BGM_DIR else path
    if target != gen:
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        import shutil
        shutil.copy2(gen, target)
    if not os.path.exists(path):
        raise FileNotFoundError(f"[bgm] expected {path} after synthesis")
    return path


def check_episode_music(music_dict):
    mf = (music_dict or {}).get("file")
    if not mf:
        return False, "[bgm] episode music.file is missing"
    try:
        ensure(mf)
        return True, ""
    except FileNotFoundError as e:
        return False, str(e)
