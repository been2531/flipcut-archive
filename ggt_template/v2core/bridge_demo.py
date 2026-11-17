"""Generate the bridge demo episode: every v1 asset the v2 compositor can now draw.

    python3 -m v2core.bridge_demo            # writes episodes/v2/bridge_demo/
    GGT_EP=.../bridge_demo python3 v2core/render_v2.py still 1.0

No TTS: the timeline is laid out from the beat text at a fixed 2 s per beat, so
the demo has no mix and is only ever rendered as stills — it exists to hold the
integration's devices in one place (hex photo inset, archive card, 3D prop,
blast, blueprint/sepia/dark plates, route gap mark, measure arrow).
"""
from __future__ import annotations

import json
from pathlib import Path

import episode

BEATS = [
    dict(id="b01_inset", say="A real photograph, inside the map.",
         cap="a real photograph",
         plate={"state": "blueprint"},
         cam=dict(lon=-66.0, lat=44.6, hd=9.0),
         overlays=[
             dict(kind="wordmark", text="REAL PLACE", size_h=0.20, col=[248, 240, 222],
                  pos=[0.5, 0.14]),
             dict(kind="inset", src="graphics/fundy_minas_nasa.jpg", size=0.62,
                  aspect=112, pos=[0.5, 0.47],
                  note="v1 HexInset grammar over a NASA photograph"),
         ]),
    dict(id="b02_props", say="And the archive's 3D props stand on the plate.",
         cap="3D props, with shadow",
         plate={"state": "sepia"},
         cam=dict(lon=-79.6, lat=8.9, hd=5.0),
         overlays=[
             dict(kind="prop", icon="model:car_sedan", h=0.115, pos=[0.34, 0.46]),
             dict(kind="prop", icon="extrude:tank", h=0.13, pos=[0.62, 0.44]),
             dict(kind="prop", icon="model:boat_sail", h=0.10, pos=[0.50, 0.62]),
             dict(kind="chip", text="3D props · yaw + cast shadow", pos=[0.5, 0.80]),
         ]),
    dict(id="b03_archive", say="An archive portrait, a blast and a badge.",
         cap="archive card",
         plate={"state": "dark"},
         cam=dict(lon=-77.9, lat=8.5, hd=3.2),
         overlays=[
             dict(kind="archive", src="portraits/cut/macarthur_nara_6233761_cut.png",
                  size=0.46, aspect=128, tilt=-4.5, pos=[0.5, 0.40],
                  note="v1 ArchivePhotoCard grammar"),
             dict(kind="blast", look="explosion", size=0.30, pos=[0.5, 0.66]),
             dict(kind="hex_badge", size_w=0.20, col=[236, 231, 214], pos=[0.80, 0.16]),
         ]),
    dict(id="b04_marker", say="The route ends at the coast and the mark is whole.",
         cap="the mark is whole",
         plate={"state": "sat"},
         cam=dict(lon=-79.0, lat=8.0, hd=4.2),
         overlays=[
             dict(kind="route", pts=[[-83.0, 11.0], [-81.0, 9.4], [-79.4, 8.6],
                                     [-78.0, 8.0]],
                  w=0.0075, dash=[0.022, 0.014],
                  gap=dict(lonlat=[-77.55, 8.35], size=0.085)),
             dict(kind="measure", pts=[[-80.6, 7.6], [-77.2, 7.6]], text="160 km",
                  w=0.0032),
             dict(kind="label", text="Panama", pos=[0.34, 0.30]),
         ]),
]


def build(out_dir: Path | None = None) -> Path:
    ep = Path(out_dir) if out_dir else (episode.EPISODES / "bridge_demo")
    (ep / "out").mkdir(parents=True, exist_ok=True)
    story = dict(id="bridge_demo", title="Bridge demo · v1 assets inside the v2 engine",
                 format="8s", total_hint=8.0, cam_range=(3.0, 12.0),
                 subjects=["Panama"], projection={"xs": 1.0},
                 grade={"land": [96, 108, 74], "sea": [38, 96, 108]},
                 beats=[])
    tl = dict(total=0.0, beats=[], alignment={"method": "synthetic"},
              wpm=0, spoken_wpm=0, first_word_s=0.05)
    t = 0.05
    for i, b in enumerate(BEATS):
        dur = 2.0
        tb = dict(id=b["id"], role=b["id"][:3], say=b["say"], t0=t, t1=t + dur,
                  clauses=[dict(i=0, say=b["say"], cap=b["cap"], t0=t, t1=t + dur,
                                words=[dict(w=w, a=t, b=t + dur)
                                       for w in b["say"].split()])],
                  words=[])
        tl["beats"].append(tb)
        ovl = []
        for ov in b["overlays"]:
            ov = dict(ov)
            ov.setdefault("a", 0.10)
            ov.setdefault("b", dur - 0.10)
            ovl.append(ov)
        story["beats"].append(dict(id=b["id"], role=tb["role"], say=b["say"],
                                   t_hint=[t, t + dur],
                                   clauses=[dict(say=b["say"], cap=b["cap"])],
                                   cam=dict(b["cam"], transition="glide"),
                                   plate=b["plate"], overlays=ovl))
        t += dur
    tl["total"] = round(t, 3)
    (ep / "story_v2.json").write_text(json.dumps(story, ensure_ascii=False, indent=1))
    (ep / "out" / "master_timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1))
    return ep


if __name__ == "__main__":
    print(build())
