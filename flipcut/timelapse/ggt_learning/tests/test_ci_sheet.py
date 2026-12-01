#!/usr/bin/env python3
"""ci_sheet.py must always leave a sheet and exit 0 - even when the render left nothing.

The CI failure this covers: the publish job runs on its own runner, the render job failed
first, so ``ci_out`` did not exist at all and ``sheet.save('ci_out/ci_sheet.jpg')`` raised
``FileNotFoundError`` inside Pillow. The step's own contract (module docstring) is "always
writes a sheet and exits 0".
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

PKG = Path(__file__).resolve().parents[1]


def _run(out_dir: Path, episodes: str = "red_sea") -> subprocess.CompletedProcess:
    env = dict(os.environ, OUT_DIR=str(out_dir), EPISODES=episodes)
    env.pop("PYTHONPATH", None)
    return subprocess.run([sys.executable, str(PKG / "ci_sheet.py")], cwd=PKG, env=env,
                          capture_output=True, text=True, timeout=180)


def test_missing_output_dir_is_created_and_the_sheet_written(tmp_path):
    """No ci_out at all (the failed-render case): create it, write a FAIL sheet, exit 0."""
    out = tmp_path / "ci_out"          # does not exist, and neither does its parent tree
    assert not out.exists()
    r = _run(out)
    assert r.returncode == 0, r.stderr
    assert out.is_dir(), "the sheet's directory must be created before saving"
    path = out / "ci_sheet.jpg"
    assert path.is_file() and path.stat().st_size > 0
    with Image.open(path) as im:
        assert im.width > 240 and im.height > 480
    assert "sheet" in (r.stdout + r.stderr)


def test_deep_missing_parents_are_created(tmp_path):
    out = tmp_path / "a" / "b" / "ci_out"
    r = _run(out)
    assert r.returncode == 0, r.stderr
    assert (out / "ci_sheet.jpg").is_file()


def test_render_failure_with_sidecars_missing_still_writes_a_sheet(tmp_path):
    """A half-finished render (dir exists, no mp4 / no QC json) shows FAIL + 'no frame'."""
    out = tmp_path / "ci_out"
    out.mkdir()
    r = _run(out, "red_sea hormuz_strait")
    assert r.returncode == 0, r.stderr
    path = out / "ci_sheet.jpg"
    assert path.is_file() and path.stat().st_size > 0
    with Image.open(path) as im:
        assert im.width >= 2 * 270            # one column per episode
        assert im.height >= 96 + 3 * 480


def test_a_write_error_falls_back_instead_of_crashing(tmp_path, monkeypatch):
    """If the sheet cannot be saved where CI expects it, an error sheet is still produced."""
    import ci_sheet as CS

    out = tmp_path / "ci_out"
    out.mkdir()
    calls = {"n": 0}
    real_save = Image.Image.save

    def flaky_save(self, fp, *a, **k):
        calls["n"] += 1
        if calls["n"] == 1:
            raise OSError("Read-only file system")
        return real_save(self, fp, *a, **k)

    monkeypatch.setattr(Image.Image, "save", flaky_save)
    monkeypatch.setenv("OUT_DIR", str(out))
    monkeypatch.setenv("EPISODES", "red_sea")
    assert CS.main() == 0
    assert calls["n"] >= 1


def test_unexpected_error_writes_an_error_sheet(tmp_path, monkeypatch):
    """Any exception inside main() ends in an error sheet on the red header, exit 0."""
    import ci_sheet as CS

    def boom(*a, **k):
        raise RuntimeError("render sidecars unreadable")

    monkeypatch.setattr(CS, "C", type("C", (), {"verdict": staticmethod(boom)}))
    out = tmp_path / "ci_out"
    monkeypatch.setenv("OUT_DIR", str(out))
    monkeypatch.setenv("EPISODES", "red_sea")
    assert CS.main() == 0
    path = out / "ci_sheet.jpg"
    assert path.is_file() and path.stat().st_size > 0


def test_an_uncreatable_output_dir_still_exits_zero(tmp_path, monkeypatch):
    """The last hole: the directory itself cannot be created (read-only / bad path).

    The step's contract is "always writes a sheet and exits 0"; when nothing can be written it
    must at least exit 0 with the reason on stderr, never a traceback that fails the job.
    """
    import ci_sheet as CS

    bad = tmp_path / "a_file"
    bad.write_text("not a directory")
    monkeypatch.setenv("OUT_DIR", str(bad / "ci_out"))   # parent is a file -> makedirs fails
    monkeypatch.setenv("EPISODES", "red_sea")
    assert CS.main() == 0
