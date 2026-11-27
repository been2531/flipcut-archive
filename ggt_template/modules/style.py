"""Render style: 'copy' (1:1 ref treatment) then 'ours' (GlobeFlip house)."""
from __future__ import annotations
import os

def current():
    return (os.environ.get('GGT_STYLE') or 'ours').strip().lower()

def is_copy():
    return current() == 'copy'
