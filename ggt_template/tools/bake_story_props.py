#!/usr/bin/env python3
"""Low-poly props in the same light as assets/props3d/tank_mbt.png.

Upper-left key light, soft contact shadow, flat shaded volumes, transparent
ground. Not a photo. CC0-style originals drawn for the v2 stories (dingo,
sheep, kangaroo, galleon) because the Kenney tank set has no animals and no
period ship.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[1] / "assets" / "props3d"
# light from the upper left, same family as the tank bake
LIT = (236, 228, 210)
MID = (196, 176, 148)
SHADE = (132, 108, 82)
DARK = (72, 54, 40)


def _base(w=520, h=420):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _shadow(im, box):
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    d.ellipse(box, fill=(0, 0, 0, 90))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))


def _poly(d, pts, fill, outline=None):
    d.polygon(pts, fill=fill + (255,), outline=(outline or fill) + (255,))


def dingo(path):
    im, d = _base()
    _shadow(im, (70, 300, 430, 360))
    # tail
    _poly(d, [(150, 210), (70, 120), (110, 100), (190, 190)], MID)
    _poly(d, [(70, 120), (48, 70), (90, 78), (110, 100)], LIT)
    # hind leg, body, foreleg
    _poly(d, [(168, 250), (150, 330), (196, 334), (210, 250)], SHADE)
    _poly(d, [(300, 250), (286, 332), (332, 328), (338, 248)], DARK)
    _poly(d, [(150, 230), (168, 170), (360, 150), (390, 210), (340, 270), (180, 280)], MID)
    _poly(d, [(180, 175), (360, 150), (370, 190), (200, 220)], LIT)
    # head
    _poly(d, [(340, 150), (430, 120), (470, 168), (430, 210), (360, 200)], MID)
    _poly(d, [(360, 140), (430, 118), (448, 150), (370, 168)], LIT)
    # ears
    _poly(d, [(380, 130), (392, 62), (430, 118)], SHADE)
    _poly(d, [(400, 128), (430, 58), (452, 120)], DARK)
    # snout, nose, eye
    _poly(d, [(430, 160), (488, 168), (470, 198), (424, 190)], LIT)
    d.ellipse((470, 164, 492, 184), fill=(28, 22, 18, 255))
    d.ellipse((400, 148, 418, 166), fill=(24, 18, 14, 255))
    d.ellipse((404, 151, 410, 157), fill=(255, 255, 255, 230))
    im.save(path)


def sheep(path):
    im, d = _base(480, 400)
    _shadow(im, (60, 280, 420, 340))
    wool = (244, 242, 236)
    wool_l = (255, 254, 250)
    wool_d = (210, 206, 196)
    for cx, cy, r in ((160, 200, 70), (230, 175, 78), (300, 195, 72), (200, 230, 60), (270, 225, 58)):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=wool + (255,))
    d.ellipse((150, 150, 250, 230), fill=wool_l + (255,))
    d.ellipse((250, 180, 340, 250), fill=wool_d + (255,))
    # legs
    for x in (150, 190, 280, 320):
        d.rounded_rectangle((x, 250, x + 16, 330), radius=6, fill=(32, 28, 26, 255))
    # head
    d.ellipse((330, 150, 430, 250), fill=(36, 32, 30, 255))
    d.ellipse((400, 175, 455, 215), fill=(48, 42, 38, 255))
    d.ellipse((418, 178, 432, 192), fill=(230, 230, 220, 255))
    d.polygon([(360, 150), (372, 100), (400, 150)], fill=(36, 32, 30, 255))
    d.polygon([(390, 148), (420, 96), (430, 155)], fill=(28, 24, 22, 255))
    im.save(path)


def kangaroo(path):
    im, d = _base(480, 520)
    _shadow(im, (40, 430, 400, 490))
    body = (176, 112, 68)
    light = (214, 156, 96)
    dark = (112, 68, 38)
    # tail along the ground
    _poly(d, [(150, 400), (40, 450), (70, 470), (180, 420)], dark)
    _poly(d, [(150, 390), (80, 430), (120, 448), (190, 410)], body)
    # haunch and foot
    _poly(d, [(150, 280), (120, 400), (210, 430), (240, 300)], dark)
    _poly(d, [(180, 410), (160, 450), (280, 455), (270, 400)], (90, 54, 30))
    # torso
    _poly(d, [(190, 160), (250, 120), (310, 180), (300, 340), (200, 360), (160, 250)], body)
    _poly(d, [(210, 140), (270, 125), (300, 190), (230, 200)], light)
    # pouch
    d.arc((210, 230, 290, 330), 20, 200, fill=(90, 50, 28, 255), width=6)
    # arms
    _poly(d, [(250, 200), (300, 210), (280, 280), (230, 260)], dark)
    # head
    _poly(d, [(240, 90), (300, 70), (340, 130), (300, 180), (230, 160)], body)
    _poly(d, [(260, 80), (320, 68), (330, 110), (270, 120)], light)
    d.polygon([(280, 80), (300, 20), (330, 78)], fill=dark + (255,))
    d.polygon([(310, 78), (350, 16), (360, 90)], fill=(90, 52, 28, 255))
    d.ellipse((300, 100, 322, 122), fill=(24, 16, 10, 255))
    d.ellipse((306, 104, 314, 112), fill=(255, 255, 255, 230))
    d.polygon([(330, 120), (380, 140), (340, 155)], fill=dark + (255,))
    im.save(path)


def galleon(path):
    im, d = _base(640, 480)
    _shadow(im, (80, 360, 560, 430))
    hull_d = (92, 58, 36)
    hull = (140, 88, 52)
    hull_l = (186, 128, 78)
    # hull
    _poly(d, [(80, 250), (120, 330), (500, 340), (560, 260), (480, 220), (140, 214)], hull)
    _poly(d, [(140, 214), (480, 220), (500, 250), (120, 250)], hull_l)
    _poly(d, [(120, 300), (500, 310), (480, 340), (130, 330)], hull_d)
    # stern castle
    _poly(d, [(80, 180), (150, 170), (160, 250), (70, 250)], hull)
    _poly(d, [(90, 175), (150, 168), (148, 200), (88, 206)], hull_l)
    d.rectangle((96, 196, 112, 214), fill=(186, 214, 220, 255))
    d.rectangle((120, 194, 136, 212), fill=(186, 214, 220, 255))
    # bow
    _poly(d, [(480, 220), (600, 200), (560, 260), (500, 250)], hull_l)
    # masts
    for x in (200, 320, 440):
        d.rectangle((x, 40, x + 8, 230), fill=(70, 48, 30, 255))
    # sails, lit on the left edge
    for box, litbox in (
        ((150, 60, 250, 170), (150, 60, 175, 170)),
        ((270, 48, 390, 175), (270, 48, 300, 175)),
        ((390, 80, 500, 185), (390, 80, 418, 185)),
    ):
        d.polygon([(box[0], box[1] + 20), ((box[0] + box[2]) // 2, box[1]),
                   (box[2], box[1] + 16), (box[2] - 8, box[3]), (box[0] + 8, box[3])],
                  fill=(236, 228, 210, 255))
        d.polygon([(litbox[0], litbox[1] + 20), (litbox[2], litbox[1] + 8),
                   (litbox[2], litbox[3]), (litbox[0] + 6, litbox[3])],
                  fill=(255, 250, 236, 255))
    # flag
    d.polygon([(204, 40), (250, 52), (204, 66)], fill=(176, 48, 36, 255))
    im.save(path)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    dingo(OUT / "dingo.png")
    sheep(OUT / "sheep.png")
    kangaroo(OUT / "kangaroo.png")
    galleon(OUT / "galleon.png")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
