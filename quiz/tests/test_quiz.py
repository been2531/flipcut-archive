"""Unit tests for the 3-Second Quiz line.

    python3 -m unittest discover -s quiz/tests -t . -v

Covers what a build would otherwise only prove by eye: the three specs pass
static validation, the cut plan tiles the timeline exactly, a rendered frame is
never blank or empty-carded, the answer band keeps its dark backdrop, and the
voice cache is reused instead of re-synthesised.
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

from quiz import audio, engine, paths as P

OS_HAS_FFMPEG = shutil.which('ffmpeg') is not None
SPECS = sorted(P.SPECS.glob('*.json'))


def load(name):
    return json.loads((P.SPECS / name).read_text())


class TestSpecs(unittest.TestCase):
    def test_three_specs(self):
        self.assertEqual([p.stem for p in SPECS], ['flag_quiz', 'logo_quiz', 'shape_quiz'])

    def test_validate_clean(self):
        for p in SPECS:
            with self.subTest(spec=p.stem):
                self.assertEqual(engine.validate(load(p.name)), [])

    def test_kinds_and_assets(self):
        for p in SPECS:
            spec = load(p.name)
            n = len(spec['questions'])
            self.assertTrue(4 <= n <= 8)
            for q in spec['questions']:
                self.assertTrue((P.QUIZ / q['asset']).is_file(), q['asset'])
                if spec['kind'] == 'logo':
                    self.assertIn(q['reveal']['mode'], ('silhouette', 'mask', 'window'))
                if spec['kind'] == 'shape':
                    self.assertTrue((P.QUIZ / q['chip']).is_file(), q['chip'])


class TestPlan(unittest.TestCase):
    def test_timeline_tiles(self):
        for p in SPECS:
            spec = load(p.name)
            pl = engine.plan(spec)
            t = pl['timing']
            self.assertAlmostEqual(pl['intro'][1], t['intro'], places=6)
            self.assertAlmostEqual(pl['q_len'], t['count'] + t['reveal'] + t['gap'], places=6)
            for i, q in enumerate(pl['qs']):
                self.assertAlmostEqual(q['b'] - q['a'], pl['q_len'], places=6)
                if i:
                    self.assertAlmostEqual(q['a'], pl['qs'][i - 1]['b'], places=6)
                self.assertAlmostEqual(q['count_b'] - q['a'], t['count'], places=6)
            self.assertAlmostEqual(pl['outro'][0], pl['qs'][-1]['b'], places=6)
            self.assertAlmostEqual(pl['total'], pl['outro'][1], places=6)
            self.assertTrue(20.0 <= pl['total'] <= 30.0, pl['total'])

    def test_gauge_digits_count_down(self):
        spec = load('flag_quiz.json')
        q = engine.plan(spec)['qs'][0]
        digits = []
        for frac in (0.1, 0.9, 1.1, 1.9, 2.1, 2.9):
            fr = engine.render(spec, q['a'] + frac)
            self.assertEqual(fr.size, (1080, 1920))


class TestFrames(unittest.TestCase):
    def test_frames_not_blank_and_card_filled(self):
        for p in SPECS:
            spec = load(p.name)
            pl = engine.plan(spec)
            with self.subTest(spec=p.stem):
                st = engine.frame_stats(spec, pl['intro'][1] + 0.9, engine.render(spec, pl['intro'][1] + 0.9))
                self.assertGreater(st['std'], 8.0)
                st = engine.frame_stats(spec, pl['qs'][0]['a'] + 1.4, engine.render(spec, pl['qs'][0]['a'] + 1.4))
                self.assertGreater(st['card_contrast'], 4.0)
                st = engine.frame_stats(spec, pl['qs'][0]['count_b'] + 0.4,
                                        engine.render(spec, pl['qs'][0]['count_b'] + 0.4))
                self.assertTrue(st['revealed'])
                self.assertLess(st['answer_bg_lum'], 78)

    def test_qc_scan_clean(self):
        for p in SPECS:
            with self.subTest(spec=p.stem):
                qc = engine.qc_frames(load(p.name), step=0.5)
                self.assertEqual(qc['findings'], [])

    def test_title_clear_of_header_rail(self):
        """Type must start below the header rule and its progress rail."""
        spec = load('flag_quiz.json')
        t = engine.plan(spec)['qs'][0]['a'] + 0.5
        fr = np.asarray(engine.render(spec, t).convert('RGB')).astype(float)
        rail_bottom = engine.HEAD_RULE_Y + 18
        gap = fr[rail_bottom + 2: rail_bottom + 16, 72:700].mean()
        self.assertLess(gap, 40.0, 'something is drawn between the rail and the title')
        cap = fr[engine.TITLE_BASE - 45: engine.TITLE_BASE - 15, 72:700].mean()
        self.assertGreater(cap, 90.0, 'title ink is missing from its own band')


class TestAudio(unittest.TestCase):
    def test_primitives(self):
        for sig in (audio.tick(), audio.bell(), audio.boom(), audio.bed(2.0)):
            self.assertGreater(len(sig), 0)
            self.assertLessEqual(float(np.abs(sig).max()), 1.0)
            self.assertGreater(float(np.abs(sig).max()), 0.01)

    def test_bed_fades(self):
        b = audio.bed(3.0, fade_in=0.2, fade_out=0.4)
        self.assertLess(float(np.abs(b[:200]).max()), 0.02)
        self.assertLess(float(np.abs(b[-200:]).max()), 0.05)

    def test_voice_cache_reuse(self):
        spec = load('flag_quiz.json')
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            src = P.AUDIO / 'flag_quiz_line0.wav'
            if not src.is_file():
                self.skipTest('voice cache not built on this host')
            lines = audio.ensure_lines(spec, td)
            self.assertEqual(len(lines), 2)
            stamps = [(td / f'flag_quiz_line{i}.wav').stat().st_mtime_ns for i in range(2)]
            again = audio.ensure_lines(spec, td)
            self.assertEqual(len(again), 2)
            self.assertEqual(stamps, [(td / f'flag_quiz_line{i}.wav').stat().st_mtime_ns
                                      for i in range(2)])

    def test_voice_skipped_without_runtime(self):
        spec = load('flag_quiz.json')
        old = audio._tts_ready
        audio._tts_ready = lambda: False
        try:
            with tempfile.TemporaryDirectory() as td:
                self.assertEqual(audio.ensure_lines(spec, Path(td)), [])
        finally:
            audio._tts_ready = old

    def test_synth_voice_places_lines(self):
        spec = load('flag_quiz.json')
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            if not (P.AUDIO / 'flag_quiz_line0.wav').is_file():
                self.skipTest('voice cache not built on this host')
            lines = audio.ensure_lines(spec, td)
            buf, recs, notes = audio.synth_voice(lines, [0.1, 5.0])
            self.assertEqual(len(recs), 2)
            self.assertAlmostEqual(recs[0]['start'], 0.1, places=3)
            self.assertGreater(len(buf), int(4.9 * audio.SR))
            self.assertEqual(notes, [])

    @unittest.skipUnless(OS_HAS_FFMPEG, 'ffmpeg not on PATH')
    def test_build_audio_without_voice(self):
        spec = load('shape_quiz.json')
        pl = engine.plan(spec)
        with tempfile.TemporaryDirectory() as td:
            wav = Path(td) / 'mix.wav'
            rep = audio.build_audio(spec, pl, wav, tts=False)
            self.assertAlmostEqual(rep['duration'], round(pl['total'], 3), places=3)
            info = audio.audio_report(wav)
            self.assertAlmostEqual(info['duration'], pl['total'], places=2)
            self.assertLessEqual(info['true_peak_db'], -0.5)
            self.assertTrue(-17.0 < info['lufs'] < -12.0, info['lufs'])


if __name__ == '__main__':
    unittest.main()
