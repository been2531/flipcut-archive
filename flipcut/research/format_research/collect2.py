#!/usr/bin/env python3
"""Collect YouTube channel + shorts-tab metadata with yt-dlp (no API key). Round 2: expression styles."""
import json, subprocess, sys, os

HANDLES = sys.argv[1:]
os.makedirs('raw2', exist_ok=True)

def fetch(url, out, end=60):
    if os.path.exists(out) and os.path.getsize(out) > 500:
        return 'cached'
    cmd = [sys.executable, '-m', 'yt_dlp', '--flat-playlist', '--dump-single-json',
           '--no-warnings', '--playlist-end', str(end),
           '--extractor-args', 'youtube:player_client=web', url]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=200)
    except subprocess.TimeoutExpired:
        return 'timeout'
    if r.returncode != 0:
        return 'err:' + (r.stderr or '')[-120:].replace('\n', ' ')
    open(out, 'w').write(r.stdout)
    return 'ok'

for h in HANDLES:
    handle = h.lstrip('@')
    url = f'https://www.youtube.com/@{handle}/shorts'
    out = f'raw2/{handle}_shorts.json'
    st = fetch(url, out)
    n = ''
    if st in ('ok', 'cached'):
        d = json.load(open(out))
        e = [x for x in d.get('entries') or [] if x.get('id')]
        n = f"n={len(e)} subs={d.get('channel_follower_count')} ch={d.get('channel')}"
    print(handle, st, n, flush=True)
