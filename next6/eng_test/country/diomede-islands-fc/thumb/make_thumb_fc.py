"""diomede-islands v2 thumbnail (t693u direction): hero big (both islands ~45% of the frame, frozen sea, glowing date line,
3.8 km caliper, photoreal SAT/SUN calendars), one big number headline, lower area filled (flags + island names), not text-over-empty-map."""
import sys, os
sys.path.insert(0, "/workspace/next6/eng_test/geo_template"); sys.path.insert(0, "/workspace/next6/eng_test/geo_template/thumbs")
HERE = "/workspace/next6/eng_test/country/diomede-islands-fc/ggt"; os.chdir(HERE); sys.argv = [HERE + "/ep_ggt.py"]
import importlib.util
sp = importlib.util.spec_from_file_location("ep_mod", HERE + "/ep_ggt.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
import gt, fc_geo as G, compose as C, fc_arctic
fc_arctic._fade_bottom = lambda *a, **k: None   # the thumbnail has no caption band
fc_arctic._ice_edge_fade = lambda *a, **k: None
from PIL import Image, ImageDraw, ImageFilter
ep = m.ep; VIEW = G.V(-168.983, 65.790, 11.2)
pick = {"sea_close": 30.0, "sea_ice": 22.5, "date_line": 33.0, "daysplit": 33.0, "gap38": 16.0, "diom_hero": 20.0, "cal_us": 33.5, "cal_ru": 35.6}
pos = {"cal_us": ("scr", 850, 655), "cal_ru": ("scr", 230, 655)}
class Wrap(gt.Actor):
    def __init__(s, a, t): s.a = a; s.t = t; s.layer = a.layer; s.z = a.z; s.t0 = -9; s.t1 = 999
    def draw(s, cv, view, t): s.a.draw(cv, view, s.t)
sel = []
for a in ep.actors:
    tg = getattr(a, "tag", "")
    if tg in pick:
        if tg in pos: a.pos = pos[tg]; a.px = 250.0
        if tg == "date_line": a.label = None
        if tg == "sea_ice": a.label = None
        sel.append(Wrap(a, pick[tg]))
ep.actors = sel; ep.camk.view = lambda t: VIEW; ep.camk.style = lambda t: [("sat", 1.0)] if not hasattr(ep.camk, "_st") else ep.camk._st
surf = ep.base(0.0); ep.screen(surf.getCanvas(), 0.0)
bg = f"{m.EPD}/thumb/bg_fc.png"; Image.fromarray(gt.M.to_np(surf)[..., :3]).save(bg)
im = C.base(bg)
im, y = C.text(im, [("3.8 KM APART", 175, (255, 214, 40)), ("ALMOST 1 DAY", 128, (255, 255, 255))], 250)
# lower area: real flag stickers + names under each island
im = im.convert("RGBA"); d = ImageDraw.Draw(im); f = C.font(64)
for flag, name, x in (("russia_flag.png", "RUSSIA", 250), ("usa_flag.png", "USA", 830)):
    import ggt_cinema_skills as CS, numpy as np
    FLIP = True
    st = CS.logo_card_sticker(flag, 190, 114, pad=8); fl = Image.fromarray(st.toarray() if hasattr(st, "toarray") else gt.M.to_np(st))
    fl = fl.convert("RGBA"); r_, g_, b_, a_ = fl.split(); fl = Image.merge("RGBA", (b_, g_, r_, a_)) if FLIP else fl; im.alpha_composite(fl, (x - fl.width // 2, 1395 - fl.height // 2))
    bb = d.textbbox((0, 0), name, font=f); w = bb[2] - bb[0]
    for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 4), (3, 3), (-3, 3), (3, -3), (-3, -3)): d.text((x - w / 2 + dx, 1475 + dy), name, font=f, fill=(10, 14, 22, 255))
    d.text((x - w / 2, 1475), name, font=f, fill=(255, 255, 255, 255))
im = im.convert("RGB"); im.info["thumb_bboxes"] = []
out = f"{m.EPD}/thumb/thumb_{os.path.basename(m.EPD)}.jpg"
C.save_thumb(im, out, png_path=out[:-4] + ".png"); print(out, os.path.getsize(out))
