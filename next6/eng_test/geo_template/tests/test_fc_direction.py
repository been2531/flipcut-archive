import os
import sys

import pytest

TPL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, TPL)


def test_dot_density_load_csv():
    import fc_dot_density_io as DD
    pts = DD.load_points("dot_sample.csv")
    assert len(pts) == 3
    assert pts[0]["value"] == 120.0


def test_registry_lists_direction_actors():
    reg = open(os.path.join(TPL, "fc_spec.py")).read()
    for name in ("CrossSectionFX", "BeforeAfterFX", "SameScaleCompareFX", "DotDensityFX", "ElectionMapFX", "CartoonCountryFaceFX"):
        assert name in reg


def test_cartoon_expressions():
    src = open(os.path.join(TPL, "fc_cartoon_faces.py")).read()
    assert "shocked" in src and "EXPRESSIONS" in src


@pytest.mark.skipif(not os.environ.get("FC_PROXY_RENDER"), reason="set FC_PROXY_RENDER=1 to run skia proxy smoke")
def test_proxy_script_runs():
    import subprocess
    r = subprocess.run([sys.executable, os.path.join(TPL, "tools", "render_module_proxies.py")], capture_output=True, text=True, cwd=TPL)
    assert r.returncode == 0, r.stderr
