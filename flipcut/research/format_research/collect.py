#!/usr/bin/env python3
"""Collect YouTube channel + shorts-tab metadata with yt-dlp (no API key)."""
import json, subprocess, sys, os, time

HANDLES = sys.argv[1:]
os.makedirs('raw', exist_ok=True)

def fetch(url, out):
    if os.path.exists(out) and os.path.getsize(out) > 1000:
        return 'cached'
    cmd = [sys.executable, '-m', 'yt_dlp', '--flat-playlist', '--dump-single-json',
           '--no-warnings', '--extractor-args', 'youtube:player_client=web', url]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
    except subprocess.TimeoutExpired:
        return 'timeout'
    if r.returncode != 0:
        return 'err:' + (r.stderr or '')[-200:].replace('\n', ' ')
    open(out, 'w').write(r.stdout)
    return 'ok'

for h in HANDLES:
    handle = h.lstrip('@')
    for tab in ('shorts', 'videos'):
        url = f'https://www.youtube.com/@{handle}/{tab}'
        out = f'raw/{handle}_{tab}.json'
        st = fetch(url, out)
        print(handle, tab, st, flush=True)
