#!/usr/bin/env python3
"""ggt.py — one entry point for the whole factory (v1 archive + v2 engine).

The Grok bot only has to write a `story_v2.json`. Everything after that runs
here, with no model in the loop and no tokens spent:

    python3 ggt.py episodes                      # what exists
    python3 ggt.py validate darien_gap           # schema contract (exit 1 = fix the story)
    python3 ggt.py qc darien_gap                 # 19 measured gates
    python3 ggt.py still darien_gap 2.0 out.png  # one frame
    python3 ggt.py stills darien_gap 0.2,2.0,9.9 --out /workspace/downloads/x.png
    python3 ggt.py narrate darien_gap            # Supertonic M1 takes -> aligned master_timeline
    python3 ggt.py mix darien_gap                # voice + event SFX -> -14 LUFS
    python3 ggt.py frames darien_gap --start 0 --end 90   # PNG frames only
    python3 ggt.py render darien_gap --start 0 --end 90   # frames + mp4
    python3 ggt.py sheet darien_gap              # REF|OURS sheet
    python3 ggt.py strip darien_gap              # 0.25 s tile strip
    python3 ggt.py assets                        # asset bridge inventory
    python3 ggt.py bridge-check                  # every bridge path exercised once
    python3 ggt.py demo                          # build/refresh episodes/v2/bridge_demo
    python3 ggt.py union-sheet                   # downloads/unified_v1_v2_check_sheet.png
    python3 ggt.py v1-qa                         # archive run_demos() (v1 gates)
    python3 ggt.py produce darien_gap            # preflight → narrate → mix → qc → render → sheet
    python3 ggt.py frame-solve <ep> --ref v.mp4 --at 6   # fit a Mercator camera to one ref frame
    scripts/produce.sh darien_gap                # same, for cron / Routinizer

`<episode>` is a folder name under `episodes/v2/`; `--story PATH` points at any
story file outside that tree (it must have `out/master_timeline.json` beside it).
`produce` is the one-shot headless path (deterministic mp4 under
`/workspace/review/<ep>/`, Telegram 검수 ping, no upload). A short
`--end` is the way to trial a range; a full episode still needs an explicit
produce run (or `render --end` + `--join`).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent          # ggt_template/
sys.path.insert(0, str(HERE / "v2core"))
sys.path.insert(0, str(HERE))

import episode                                    # noqa: E402  (also fixes PATH for ffmpeg)


def _set_ep(name: str | None, story: str | None):
    if story:
        os.environ["GGT_EP"] = str(Path(story).resolve().parent)
    elif name:
        os.environ["GGT_EP"] = str(episode.EPISODES / name)
    import importlib
    importlib.reload(episode)                     # ROOT/EPISODES are module constants
    return episode.ep_dir()


def _episodes():
    if not episode.EPISODES.is_dir():
        return []
    return sorted(p.name for p in episode.EPISODES.iterdir() if (p / "story_v2.json").is_file())


def cmd_episodes(_a):
    for name in _episodes():
        st = json.loads((episode.EPISODES / name / "story_v2.json").read_text())
        tl = episode.EPISODES / name / "out" / "master_timeline.json"
        dur = json.loads(tl.read_text())["total"] if tl.is_file() else None
        print(f"{name:16s} beats={len(st.get('beats') or []):3d} "
              f"total={dur if dur is None else round(dur, 2)}s  {st.get('title', '')[:60]}")
    return 0


def cmd_validate(a):
    import schema
    ep = _set_ep(a.episode, a.story)
    rep = schema.validate_file(ep / "story_v2.json")
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    return 0 if rep["ok"] else 1


def cmd_qc(a):
    _set_ep(a.episode, a.story)
    import qc_v2
    qc_v2.main()
    doc = json.loads((episode.out_dir() / "qc_v2.json").read_text())
    return 0 if doc["passed"] == doc["total"] else 1


def cmd_still(a):
    ep = _set_ep(a.episode, a.story)
    import render_v2
    story, tl = render_v2.load()
    cam = render_v2.build_camera(story, tl)
    fr, layers = render_v2.frame(story, tl, cam, a.t)
    p = Path(a.out) if a.out else (episode.out_dir() / f"still_{a.t:05.2f}.png")
    fr.convert("RGB").save(p)
    print(json.dumps({"still": str(p), "t": a.t, "layers": layers}, ensure_ascii=False))
    return 0


def cmd_narrate(a):
    ep = _set_ep(a.episode, a.story)
    import narrate_v2
    rep = narrate_v2.main(ep, speed=a.speed, force=a.force)
    print(json.dumps(rep, ensure_ascii=False))
    return 0


def cmd_mix(a):
    _set_ep(a.episode, a.story)
    import render_v2
    _story, tl = render_v2.load()
    out = episode.out_dir() / "mix_83s.wav"
    render_v2.make_mix(tl, out)
    return 0


def cmd_frames(a):
    _set_ep(a.episode, a.story)
    import render_frames
    render_frames.main(a.start, a.end)
    return 0


def cmd_render(a):
    _set_ep(a.episode, a.story)
    import render_frames
    render_frames.main(a.start, a.end, resume=getattr(a, "resume", False))
    if a.join:
        render_frames.merge(dest=getattr(a, "out", None))
    return 0


def cmd_produce(a):
    os.environ.setdefault("GGT_WHISPER_MODEL", "small.en")
    if not a.episode and not a.story:
        print("produce: pass an episode name (or --story PATH)", file=sys.stderr)
        return 2
    ep = _set_ep(a.episode, a.story)
    import produce
    return produce.run(ep, a)


def cmd_sheet(a):
    _set_ep(a.episode, a.story)
    import make_sheet
    make_sheet.main() if callable(getattr(make_sheet, "main", None)) else None
    return 0


def cmd_strip(a):
    _set_ep(a.episode, a.story)
    import make_strip
    make_strip.main() if callable(getattr(make_strip, "main", None)) else None
    return 0


def cmd_assets(_a):
    import assets_bridge
    print(json.dumps(assets_bridge.inventory(), ensure_ascii=False, indent=1))
    return 0


def cmd_bridge_check(_a):
    import assets_bridge
    rep = assets_bridge.selfcheck()
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    return 0 if not rep["errors"] else 1


def cmd_demo(_a):
    import bridge_demo
    print(bridge_demo.build())
    return 0


def cmd_union_sheet(a):
    import make_union_sheet
    p = make_union_sheet.build(Path(a.out) if a.out else None)
    print(p)
    return 0


def cmd_frame_solve(a):
    import json as _json
    ep = _set_ep(a.episode, a.story)
    import frame_solve
    story_path = ep / "story_v2.json"
    story = _json.loads(story_path.read_text())
    ref = frame_solve.grab(a.ref, a.at)
    proj = a.proj or "mercator"
    objective = a.objective or "auto"
    bounds = None
    if a.bounds:
        # lon0,lon1,lat0,lat1,hd0,hd1,xs0,xs1
        nums = [float(x) for x in a.bounds.split(",")]
        bounds = [(nums[0], nums[1], 8), (nums[2], nums[3], 8),
                  (nums[4], nums[5], 6), (nums[6], nums[7], 4)]
    solved = frame_solve.solve(ref, proj=proj, objective=objective, bounds=bounds)
    beat = a.beat or frame_solve.beat_for_ref(story, a.at)
    print(_json.dumps({"beat": beat, **solved}, indent=1))
    if beat and proj == "mercator":
        frame_solve.write_camera(story, beat, solved)
        story_path.write_text(_json.dumps(story, ensure_ascii=False, indent=1))
        print(f"wrote {beat} -> {story_path}")
    return 0


def cmd_v1_qa(a):
    os.chdir(HERE)
    from modules.qc import run_demos
    res = run_demos(a.only.split(",") if a.only else None)
    print(json.dumps(res, ensure_ascii=False, indent=1) if isinstance(res, (dict, list)) else res)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ggt.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def ep_parser(name, helptext, with_story=True):
        p = sub.add_parser(name, help=helptext)
        p.add_argument("episode", nargs="?", help="folder name under episodes/v2/")
        if with_story:
            p.add_argument("--story", help="path to a story_v2.json outside episodes/v2")
        return p

    sub.add_parser("episodes", help="list v2 episodes").set_defaults(func=cmd_episodes)
    ep_parser("validate", "schema-check a story (exit 1 on errors)").set_defaults(func=cmd_validate)
    ep_parser("qc", "run every measured QC gate").set_defaults(func=cmd_qc)
    p = ep_parser("still", "render one still")
    p.add_argument("t", type=float)
    p.add_argument("out", nargs="?")
    p.set_defaults(func=cmd_still)
    p = ep_parser("narrate", "TTS takes (Supertonic M1) + Whisper alignment -> out/master_timeline.json")
    p.add_argument("--speed", type=float, help="override audio_first.speed (default 1.13, auto-refit to the target length)")
    p.add_argument("--force", action="store_true", help="re-synthesise every take")
    p.set_defaults(func=cmd_narrate)
    ep_parser("mix", "rebuild voice + SFX mix at -14 LUFS").set_defaults(func=cmd_mix)
    for name, helptext, fn in (("frames", "render PNG frames only", cmd_frames),
                               ("render", "render PNG frames (+ optional mp4 join)", cmd_render)):
        p = ep_parser(name, helptext)
        p.add_argument("--start", type=int, default=0)
        p.add_argument("--end", type=int, default=90)
        p.add_argument("--resume", action="store_true",
                       help="keep existing frames and paint only the missing ones")
        if name == "render":
            p.add_argument("--join", action="store_true", help="encode the mp4 after the frames")
            p.add_argument("--out", help="mp4 path when used with --join (default: downloads/)")
        p.set_defaults(func=fn)
    ep_parser("sheet", "REF|OURS comparison sheet").set_defaults(func=cmd_sheet)
    ep_parser("strip", "0.25 s flow strip").set_defaults(func=cmd_strip)
    sub.add_parser("assets", help="asset bridge inventory").set_defaults(func=cmd_assets)
    sub.add_parser("bridge-check", help="exercise every bridge path").set_defaults(func=cmd_bridge_check)
    sub.add_parser("demo", help="build the bridge demo episode").set_defaults(func=cmd_demo)
    p = sub.add_parser("union-sheet", help="v1+v2 unified check sheet")
    p.add_argument("--out")
    p.set_defaults(func=cmd_union_sheet)
    p = sub.add_parser("frame-solve", help="fit lon/lat/zoom so the basemap matches one reference frame")
    p.add_argument("episode", nargs="?", help="folder name under episodes/v2/")
    p.add_argument("--story", help="path to a story_v2.json outside episodes/v2")
    p.add_argument("--ref", required=True, help="reference mp4")
    p.add_argument("--at", required=True, type=float, help="timestamp in the reference, seconds")
    p.add_argument("--proj", default="mercator", choices=("mercator", "globe"))
    p.add_argument("--objective", default="auto", choices=("auto", "mask", "edge"))
    p.add_argument("--beat", help="beat id to write; default is the framing pair at --at")
    p.add_argument("--bounds", help="lon0,lon1,lat0,lat1,hd0,hd1,xs0,xs1")
    p.set_defaults(func=cmd_frame_solve)
    p = sub.add_parser("v1-qa", help="archive run_demos()")
    p.add_argument("--only", help="comma-separated module names")
    p.set_defaults(func=cmd_v1_qa)
    p = ep_parser("produce", "preflight → narrate → mix → qc → chunked render → sheet (no upload)")
    p.add_argument("--chunks", type=int, default=int(os.environ.get("GGT_PRODUCE_CHUNKS") or 6),
                   help="parallel render chunks (default 6)")
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--end", type=int, help="last frame (exclusive). default: full timeline")
    p.add_argument("--nice", type=int, default=19, help="nice value for render workers")
    p.add_argument("--force", action="store_true", help="ignore freshness hashes and redo every stage")
    p.add_argument("--no-notify", action="store_true", help="do not send Telegram when finished")
    p.add_argument("--preflight", action="store_true", help="run checks only, then exit")
    p.set_defaults(func=cmd_produce)

    a = ap.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
