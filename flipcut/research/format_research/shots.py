#!/usr/bin/env python3
import json, os, subprocess, sys, glob
import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()
os.makedirs('media', exist_ok=True)
os.makedirs('frames', exist_ok=True)
samples = json.load(open('samples.json'))
ids = [(h, x['id']) for h, xs in samples.items() for x in xs]

def dur(p):
    r = subprocess.run([FF, '-i', p], capture_output=True, text=True)
    for line in r.stderr.splitlines():
        if 'Duration:' in line:
            t = line.split('Duration:')[1].split(',')[0].strip()
            h, m, s = t.split(':')
            return int(h)*3600 + int(m)*60 + float(s)
    return None

def cuts(p, thr=0.32):
    r = subprocess.run([FF, '-i', p, '-filter:v', f"select='gt(scene,{thr})',showinfo", '-f', 'null', '-'],
                       capture_output=True, text=True)
    return r.stderr.count('pts_time:')

for h, vid in ids:
    mp4 = f'media/{vid}.mp4'
    if not os.path.exists(mp4) or os.path.getsize(mp4) < 20000:
        subprocess.run([sys.executable, '-m', 'yt_dlp', '-q', '--no-warnings',
                        '-f', 'bv*[height<=480]+ba/b[height<=480]/b',
                        '-o', mp4, f'https://www.youtube.com/watch?v={vid}'], timeout=180)
    if not os.path.exists(mp4):
        print(h, vid, 'DL_FAIL'); continue
    D = dur(mp4)
    ts = [0.05, 0.6, 1.5, 3.0, 6.0, 9.0, max(0.1, (D or 20) - 0.15)]
    outs = []
    for i, t in enumerate(ts):
        o = f'frames/{vid}_{i}.jpg'
        subprocess.run([FF, '-y', '-ss', f'{t:.2f}', '-i', mp4, '-frames:v', '1', '-vf', 'scale=270:-1', o],
                       capture_output=True)
        outs.append(o)
    # contact sheet 4x2, labels drawn via drawtext
    filt = ''.join(f'[{i}:v]drawtext=text=\'{ts[i]:.1f}s\':x=6:y=6:fontsize=18:fontcolor=yellow:box=1:boxcolor=black@0.6[v{i}];' for i in range(len(outs)))
    filt += ''.join(f'[v{i}]' for i in range(len(outs))) + f'xstack=inputs={len(outs)}:layout=0_0|w0_0|w0+w1_0|w0+w1+w2_0|0_h0|w0_h0|w0+w1_h0|w0+w1+w2_h0[out]'
    sheet = f'frames/{h}__{vid}_sheet.jpg'
    cmd = [FF, '-y']
    for o in outs: cmd += ['-i', o]
    cmd += ['-filter_complex', filt, '-map', '[out]', sheet]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print('SHEET_FAIL', vid, r.stderr[-200:])
    print(f'{h}\t{vid}\tD={D:.2f}s\tcuts={cuts(mp4)}\t{sheet}')
