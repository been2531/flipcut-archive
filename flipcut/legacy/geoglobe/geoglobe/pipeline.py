"""CLI: build the narration/mix, render frames, encode the MP4."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from typing import Dict, List

import numpy as np

from . import audio as audio_mod
from .scene import Scene


def load_cfg(path: str) -> Dict:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def build_audio(cfg: Dict, base: str, out_dir: str) -> Dict:
    nar = cfg["narration"]
    mp3 = os.path.join(out_dir, "voice.mp3")
    dur, words = audio_mod.synthesize(nar["text"], mp3, voice=nar.get("voice", "ko-KR-InJoonNeural"),
                                      rate=nar.get("rate", "+12%"), pitch=nar.get("pitch", "+0Hz"))
    wav = audio_mod.to_wav(mp3, os.path.join(out_dir, "voice.wav"))
    speech = audio_mod.load_wav(wav)

    duration = float(cfg["duration"])
    beats = {"arrival": float(cfg["beats"]["arrival"]),
             "draw": float(cfg["beats"]["draw"]),
             "outro": float(cfg["beats"].get("outro", duration - 3.0))}
    bed = audio_mod.build_bed(duration, beats)
    mix_path = audio_mod.mix(speech, bed, duration, os.path.join(out_dir, "mix.wav"),
                             speech_gain=nar.get("speech_gain", 0.95),
                             bed_gain=nar.get("bed_gain", 1.0))

    # subtitle cues: split the word stream by the word count of each TTS sentence
    cues: List[Dict] = []
    idx = 0
    for sent in nar["lines"]:
        n = max(1, len(sent["tts"].split()))
        chunk = words[idx:idx + n]
        idx += n
        if chunk:
            cues.append({"text": sent["subtitle"], "start": chunk[0]["start"] - 0.10,
                         "end": chunk[-1]["end"] + 0.30})
    return {"duration": duration, "voice_duration": dur, "cues": cues, "mix": mix_path,
            "words": words}


def encode_video(cfg: Dict, scene: Scene, mix_path: str | None, out_path: str,
                 start: float = 0.0, end: float | None = None, verbose: bool = True) -> float:
    W, H = cfg["size"]
    fps = cfg["fps"]
    end = scene.dur if end is None else end
    cmd = [audio_mod.ffmpeg_exe(), "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "pipe:0"]
    if mix_path:
        cmd += ["-i", mix_path]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-profile:v", "high", "-level", "4.1", "-g", str(fps * 2)]
    if mix_path:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-movflags", "+faststart", out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE)
    t0 = time.time()
    n0 = int(round(start * fps))
    n1 = int(round(end * fps))
    try:
        for i in range(n0, n1):
            t = i / fps
            frame, _ = scene.render(t)
            proc.stdin.write(frame.tobytes())
            if verbose and (i - n0) % 30 == 0:
                done = i - n0 + 1
                el = time.time() - t0
                eta = el / done * (n1 - n0 - done)
                print(f"  frame {i}/{n1}  t={t:5.2f}s  {el/done:.2f}s/frame  eta {eta/60:.1f}min",
                      flush=True)
        proc.stdin.close()
    finally:
        proc.wait()
    if proc.returncode != 0:
        err = proc.stderr.read().decode()[-3000:]
        raise RuntimeError("ffmpeg failed:\n" + err)
    return time.time() - t0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="targets/chile_argentina.json")
    ap.add_argument("--base", default=".")
    ap.add_argument("--out", default="out/geoglobe_sample.mp4")
    ap.add_argument("--stills", default="", help="comma separated timestamps for PNG previews")
    ap.add_argument("--stills-dir", default="out/stills")
    ap.add_argument("--skip-audio", action="store_true")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--frames", default="", help="a:b frame range for segmented rendering")
    ap.add_argument("--video-only", action="store_true")
    args = ap.parse_args(argv)

    cfg = load_cfg(args.config)
    os.makedirs("out", exist_ok=True)
    t_start = time.time()

    print("[1/4] audio", flush=True)
    if args.skip_audio and os.path.exists("out/mix.wav"):
        with open("out/cues.json", "r", encoding="utf-8") as fh:
            meta = json.load(fh)
        art = {"mix": "out/mix.wav", "cues": meta["cues"], "voice_duration": meta["voice_duration"]}
        cfg["cues"] = art["cues"]
    else:
        art = build_audio(cfg, args.base, "out")
        cfg["cues"] = art["cues"]
        with open("out/cues.json", "w", encoding="utf-8") as fh:
            json.dump({"duration": art["duration"], "voice_duration": art["voice_duration"],
                       "duration_check": art["voice_duration"], "cues": art["cues"],
                       "words": art["words"]}, fh, ensure_ascii=False, indent=2)
        print(f"  voice {art['voice_duration']:.2f}s, {len(art['cues'])} cues", flush=True)

    print("[2/4] scene setup", flush=True)
    scene = Scene(cfg, base_dir=args.base)
    scene.cues = cfg.get("cues", [])
    print(f"  border length {scene.border_len:.0f} km, {len(scene.border_path)} pts", flush=True)

    if args.stills:
        from PIL import Image
        os.makedirs(args.stills_dir, exist_ok=True)
        for ts in args.stills.split(","):
            t = float(ts)
            t0 = time.time()
            frame, _ = scene.render(t)
            Image.fromarray(frame).save(os.path.join(args.stills_dir, f"t{t:05.2f}.png"))
            print(f"  still t={t:5.2f}s  {time.time()-t0:.2f}s", flush=True)
        return

    print("[3/4] render + encode", flush=True)
    if args.frames:
        f0, f1 = [int(x) for x in args.frames.split(":")]
        frames = (f0, f1)
    else:
        frames = (int(args.start * cfg["fps"]), int((args.end or scene.dur) * cfg["fps"]))
    secs = encode_video(cfg, scene, None if args.video_only else art["mix"], args.out,
                        frames[0] / cfg["fps"], frames[1] / cfg["fps"])
    print(f"[4/4] done in {secs/60:.2f} min -> {args.out}", flush=True)
    print(f"total {(time.time()-t_start)/60:.2f} min", flush=True)


if __name__ == "__main__":
    main()
