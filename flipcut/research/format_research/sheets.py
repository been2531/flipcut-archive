#!/usr/bin/env python3
import subprocess, os, json
import imageio_ffmpeg
FF = imageio_ffmpeg.get_ffmpeg_exe()
os.makedirs('prev', exist_ok=True)

VIDS = {
 'ggt_61M': 'mtXDt-TJht4',
 'ggt_recent': 'X4xOSvcREyI',
 'nwyt_14M': 'N6K1aJWYXmE',
 'tiis_3M': 'V15wrmD5VFs',
 'jsag_680k': 'fXFIIDS32tE',
 'databall': 'EiMmQBRdvvw',
 'zack_67M': '0BZ1C83I2R4',
 'branch_764k': 'VUPxowV0fsk',
 'rittman_3M': 'ml9tpzQ5BWs',
}

for name, vid in VIDS.items():
    paths = []
    for k in ('maxresdefault', 'hq1', 'hq2', 'hq3'):
        p = f'prev/{vid}_{k}.jpg'
        if not os.path.exists(p) or os.path.getsize(p) < 3000:
            subprocess.run(['curl', '-s', '-o', p, f'https://i.ytimg.com/vi/{vid}/{k}.jpg'])
        paths.append(p)
    # scale each to 270 wide, stack 2x2
    args = [FF, '-y']
    for p in paths: args += ['-i', p]
    fc = ''.join(f'[{i}:v]scale=270:-1,pad=270:480:(ow-iw)/2:(oh-ih)/2:color=black[v{i}];' for i in range(4))
    fc += '[v0][v1][v2][v3]xstack=inputs=4:layout=0_0|w0_0|0_h0|w0_h0[out]'
    out = f'prev/{name}_{vid}.jpg'
    r = subprocess.run(args + ['-filter_complex', fc, '-map', '[out]', out], capture_output=True, text=True)
    print(name, vid, 'ok' if r.returncode == 0 else r.stderr[-150:], out)
