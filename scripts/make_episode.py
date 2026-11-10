#!/usr/bin/env python3
"""Thin wrapper: python scripts/make_episode.py <episode_dir> [--review]"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ggt_template.make_episode import main
if __name__ == '__main__':
    sys.exit(main())
