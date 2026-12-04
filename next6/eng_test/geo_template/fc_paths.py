"""FlipCut install paths (override with FLIPCUT_ROOT / FLIPCUT_VENV_ROOT env)."""
import os

FLIPCUT_ROOT = os.environ.get("FLIPCUT_ROOT", "/workspace/next6")
FLIPCUT_VENV_ROOT = os.environ.get("FLIPCUT_VENV_ROOT", "/workspace")
ENG_TEST = os.path.join(FLIPCUT_ROOT, "eng_test")
GEO_TEMPLATE = os.path.join(ENG_TEST, "geo_template")
MAPS3 = os.path.join(ENG_TEST, "maps3")
REMAKE = os.path.join(ENG_TEST, "remake")
REMAKE_GEO3D = os.path.join(REMAKE, "geo3d")
REMAKE_B1V3 = os.path.join(REMAKE, "b1v3")
COUNTRY = os.path.join(ENG_TEST, "country")
FC_CACHE = os.environ.get("FC_CACHE", os.path.join(FLIPCUT_ROOT, ".fc_cache"))
FLIPCUT_SYNC = os.path.join(FLIPCUT_ROOT, "flipcut_sync.sh")
VENV_MAP = os.path.join(FLIPCUT_VENV_ROOT, "venv-map", "bin", "python")
VENV_KOKORO = os.path.join(FLIPCUT_VENV_ROOT, "venv-kokoro", "bin", "python")
VENV_SUPERTONIC = os.path.join(FLIPCUT_VENV_ROOT, "venv-supertonic", "bin", "supertonic")
