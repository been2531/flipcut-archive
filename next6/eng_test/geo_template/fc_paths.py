"""FlipCut install paths (override with FLIPCUT_ROOT env, default /workspace/next6)."""
import os

FLIPCUT_ROOT = os.environ.get("FLIPCUT_ROOT", "/workspace/next6")
ENG_TEST = os.path.join(FLIPCUT_ROOT, "eng_test")
GEO_TEMPLATE = os.path.join(ENG_TEST, "geo_template")
MAPS3 = os.path.join(ENG_TEST, "maps3")
REMAKE = os.path.join(ENG_TEST, "remake")
COUNTRY = os.path.join(ENG_TEST, "country")
VENV_MAP = os.path.join(FLIPCUT_ROOT, "venv-map", "bin", "python")
VENV_KOKORO = os.path.join(FLIPCUT_ROOT, "venv-kokoro", "bin", "python")
VENV_SUPERTONIC = os.path.join(FLIPCUT_ROOT, "venv-supertonic", "bin", "supertonic")
