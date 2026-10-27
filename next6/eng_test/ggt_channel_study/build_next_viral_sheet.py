import os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

VID_B1 = "/workspace/next6/eng_test/ggt_channel_study/videos"
VID_B2 = "/workspace/next6/eng_test/ggt_channel_study/videos_batch2"
OUT_PATH = "/workspace/next6/eng_test/ggt_channel_study/next_viral_concepts_sheet.jpg"

try:
    F_H1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
    F_H2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 19)
    F_TRACK = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
    F_TITLE = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 17)
    F_THUMB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    F_BODY = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    F_BOLD = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 13)
except:
    F_H1 = F_H2 = F_TRACK = F_TITLE = F_THUMB = F_BODY = F_BOLD = ImageFont.load_default()

def grab_crop_any(vid_id, t_sec, box_norm=(0.05, 0.16, 0.95, 0.74), out_w=556, out_h=270):
    p1 = os.path.join(VID_B2, f"{vid_id}.mp4")
    p2 = os.path.join(VID_B1, f"{vid_id}.mp4")
    path = p1 if os.path.exists(p1) else p2
    w, h = 540, 960
    cmd = [
        "ffmpeg", "-v", "error", "-ss", f"{t_sec:.2f}", "-i", path,
        "-frames:v", "1", "-vf", f"scale={w}:{h}",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
    ]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    raw = p.stdout.read()
    p.wait()
    if len(raw) < w * h * 3:
        return Image.new("RGB", (out_w, out_h), (24, 28, 38))
    arr = np.frombuffer(raw[:w * h * 3], dtype=np.uint8).reshape((h, w, 3))
    im = Image.fromarray(arr)
    x0, y0 = int(box_norm[0] * w), int(box_norm[1] * h)
    x1, y1 = int(box_norm[2] * w), int(box_norm[3] * h)
    return im.crop((x0, y0, x1, y1)).resize((out_w, out_h), Image.Resampling.LANCZOS)

concepts = [
    # ROW 1: TRACK A (Geographic Trap & Chokepoints) + TRACK B (Tech Empire Bottlenecks)
    {
        "track": "TRACK A1 · GEOGRAPHIC TRAP (NARO-HO SUCCESSOR)",
        "track_col": (255, 95, 85),
        "title": "1. Why Planes NEVER Fly Over Tibet",
        "thumb": "NO PLANES / HERE",
        "ref_vid": "yCNSI_EUDow", "ref_t": 4.0, "box": (0.04, 0.18, 0.96, 0.68),
        "bench": "Ref: yCNSI_EUDow (33M views) + Naro-ho (10.2K Day-1)",
        "dilemma": "Dilemma: Tibetan Plateau (14,800 ft) > cabin depressurization limit (10,000 ft) + single engine drift-down trap.",
        "visuals": [
            "• Beat 1: Red hatched no-fly polygon over Tibet w/ live flight radar swarm curving around it",
            "• Beat 3: Side-profile 3D plane at 33,000 ft -> O2 mask drop -> 14,800 ft mountain collision bar",
            "• Debate Hook: 'Why can't planes just carry extra oxygen bottles?' (Drives 1,000+ comments)"
        ]
    },
    {
        "track": "TRACK A2 · CHOKEPOINT TRAP (NARO-HO SUCCESSOR)",
        "track_col": (255, 95, 85),
        "title": "2. Why 99% of Global Internet Squeezes Through One Strait",
        "thumb": "ONE ANCHOR / NO INTERNET",
        "ref_vid": "50Hvy-PZMaM", "ref_t": 10.5, "box": (0.04, 0.18, 0.96, 0.68),
        "bench": "Ref: 50Hvy-PZMaM (4.6M) + 9rPFqhphbRM (11M views)",
        "dilemma": "Dilemma: 17 subsea fiber cables carrying Europe-Asia traffic funnel through a 29 km Red Sea / Luzon seabed corridor.",
        "visuals": [
            "• Beat 1: Glowing cyan undersea cable web -> red sniper target locks onto Bab el-Mandeb / Luzon",
            "• Beat 4: 2D ocean trench cutaway (200m depth) + dragging ship anchor cutout snapping 4 cables",
            "• Logos/Cutouts: Google, Meta, AWS subsea cable badges + real cable cross-section photo"
        ]
    },
    {
        "track": "TRACK A3 · IMPOSSIBLE BRIDGE / MUNITIONS TRAP",
        "track_col": (255, 95, 85),
        "title": "3. Why No Bridge Exists Between Europe & Africa (14 km)",
        "thumb": "14 KM GAP / NO BRIDGE",
        "ref_vid": "yMplWGXdA3Q", "ref_t": 12.0, "box": (0.04, 0.18, 0.96, 0.68),
        "bench": "Ref: yMplWGXdA3Q (28M views) + 9rPFqhphbRM (11M views)",
        "dilemma": "Dilemma: Strait of Gibraltar is only 14 km wide, but 900 m deep (3x Eiffel Tower) w/ violent two-way currents.",
        "visuals": [
            "• Beat 1: Spain (Orange) vs Morocco (Green) + 14 km white measure arrow + red 'NO BRIDGE' slash",
            "• Beat 3: 2D underwater canyon cross-section (900 m) vs Eiffel Tower (330 m) & Burj Khalifa (828 m) cutouts",
            "• Debate Hook: 'Why not build a floating tunnel like Norway?' (High comment velocity)"
        ]
    },
    {
        "track": "TRACK B1 · TECH MONOPOLY BOTTLENECK (NVIDIA SUCCESSOR)",
        "track_col": (70, 210, 255),
        "title": "4. How One Small Dutch Town Controls Every AI Chip on Earth",
        "thumb": "1 TOWN / ALL CHIPS",
        "ref_vid": "bLk2dEvKzTs", "ref_t": 35.0, "box": (0.04, 0.18, 0.96, 0.68),
        "bench": "Ref: NCkQ9WDCftM (1.3M) + Cleo Abram ASML (8.4M)",
        "dilemma": "Dilemma: TSMC & Apple cannot make a single 2nm chip without 1 machine built in Veldhoven (NL) + mirrors from Oberkochen (DE).",
        "visuals": [
            "• Beat 1: Netherlands orange polygon -> Veldhoven campus gold perimeter trace + official ASML logo",
            "• Beat 3: Route arc Oberkochen (Zeiss mirrors) -> Veldhoven -> 3 Boeing 747 cargo jets -> Hsinchu (TSMC)",
            "• Logos/Cutouts: ASML, Carl Zeiss, TSMC, Apple, NVIDIA official logos + real EUV machine photo cutout"
        ]
    },

    # ROW 2: TRACK B (Tech Bottlenecks) + TRACK C (True-Crime & Vanished Mysteries on Map)
    {
        "track": "TRACK B2 · TECH INFRASTRUCTURE SECRET (AI SUCCESSOR)",
        "track_col": (70, 210, 255),
        "title": "5. How 31 Satellites at 20,200 km Know Your Exact Inch",
        "thumb": "31 SATELLITES / 1 INCH",
        "ref_vid": "zsh8aoGtOr0", "ref_t": 54.0, "box": (0.04, 0.18, 0.96, 0.68),
        "bench": "Ref: zsh8aoGtOr0 (1.2M) + OOlrZEXV_rk (15M views)",
        "dilemma": "Dilemma: A 0.000001-second clock error puts your phone 300 meters off on the map unless Einstein's relativity is corrected live.",
        "visuals": [
            "• Beat 1: Manhattan street zoom -> 3 intersecting translucent spheres (blue/green/magenta) locking onto 1 red dot",
            "• Beat 4: Circular hardware loupe cutout of rubidium atomic clock + '0.001 sec = 300 km error' red radius",
            "• Logos/Cutouts: US Space Force / GPS emblem, rubidium atomic clock cutout, smartphone HUD"
        ]
    },
    {
        "track": "TRACK B3 · GEOPOLITICAL TECH SHIELD",
        "track_col": (70, 210, 255),
        "title": "6. Why 92% of Advanced Chips Sit on One Fault Line",
        "thumb": "1 ISLAND / $10 TRILLION",
        "ref_vid": "iZS0b9U9UPs", "ref_t": 18.0, "box": (0.04, 0.18, 0.96, 0.68),
        "bench": "Ref: b4LUewGSPJQ (6.8M) + Taiwan Silicon Shield (5.2M)",
        "dilemma": "Dilemma: Taiwan's west-coast corridor (Hsinchu -> Taichung -> Tainan) produces 92% of <3nm chips right on the Pacific Ring of Fire.",
        "visuals": [
            "• Beat 1: Taiwan cyan polygon -> red tectonic fault line vs glowing west-coast fab corridor (Hsinchu-Tainan)",
            "• Beat 3: Split-screen comparison: Global GDP blackout (-$10T) vs Silicon Shield deterrence radar dome",
            "• Logos/Cutouts: TSMC, NVIDIA, Apple, AMD official badges + Morris Chang circular portrait medallion"
        ]
    },
    {
        "track": "TRACK C1 · TRUE-CRIME ESCAPE MAP (UNABOMBER SUCCESSOR)",
        "track_col": (255, 195, 55),
        "title": "7. How 3 Men Escaped Alcatraz With Raincoats & Spoons",
        "thumb": "3 MEN / VANISHED",
        "ref_vid": "15-CJpriMYg", "ref_t": 44.0, "box": (0.04, 0.18, 0.96, 0.68),
        "bench": "Ref: 15-CJpriMYg (Alcatraz Escape) + b4LUewGSPJQ (6.8M)",
        "dilemma": "Dilemma: Surrounded by 50°F water & 6-knot Golden Gate tidal currents, yet a 2014 Dutch hydrodynamic map proved one 11:30 PM window.",
        "visuals": [
            "• Beat 1: SF Bay satellite dive -> Alcatraz red perimeter + 3 circular inmate photo medallions (Morris & Anglin brothers)",
            "• Beat 3: Blueprint cell cutaway + yellow curved arrows -> glowing green dashed raft route to Angel Island",
            "• Cutouts/Evidence: FBI badge, 1962 SF Chronicle front page, papier-mache dummy head Polaroid, red 'IMPOSSIBLE' stamp"
        ]
    },
    {
        "track": "TRACK C2 · AVIATION HEIST MAP MYSTERY",
        "track_col": (255, 195, 55),
        "title": "8. The Only Unsolved Skyjacking in US History (D.B. Cooper)",
        "thumb": "JUMPED OUT / NEVER FOUND",
        "ref_vid": "g0ZWZ34i8PE", "ref_t": 9.0, "box": (0.04, 0.18, 0.96, 0.68),
        "bench": "Ref: fern-tv DB Cooper (9.1M) + g0ZWZ34i8PE (2.4M)",
        "dilemma": "Dilemma: Cooper jumped from a Boeing 727 at 10,000 ft in a rainstorm over Washington, yet $5,800 of his bills washed up 9 miles away in Tena Bar.",
        "visuals": [
            "• Beat 1: Portland -> Seattle red flight vector + USAF radar track -> red hatched drop-zone polygon near Mount St. Helens",
            "• Beat 4: Tena Bar (Columbia River) yellow target pin +upstream vs downstream watershed flow arrows",
            "• Cutouts/Evidence: Official FBI D.B. Cooper sketch medallion, Northwest Orient logo, 1980 rotting $20 bill bundle Polaroid"
        ]
    },

    # ROW 3: TRACK C (Vanished Mysteries) + TRACK D (Forbidden & Extreme Survival Sites)
    {
        "track": "TRACK C3 · OCEAN RADAR MYSTERY",
        "track_col": (255, 195, 55),
        "title": "9. How Flight MH370 Vanished Into a Radar Blind Spot",
        "thumb": "1 PLANE / 7TH ARC",
        "ref_vid": "uZiBwwJvEzs", "ref_t": 12.5, "box": (0.04, 0.18, 0.96, 0.68),
        "bench": "Ref: uZiBwwJvEzs (Bermuda 3.8M) + g0ZWZ34i8PE (2.4M)",
        "dilemma": "Dilemma: After transponder shutoff at IGARI waypoint, a single hourly satellite 'ping' drew 7 mathematical circles across the Indian Ocean.",
        "visuals": [
            "• Beat 1: Kuala Lumpur -> Beijing planned cyan dashed path vs sudden sharp red U-turn across Malaysia military radar",
            "• Beat 3: Inmarsat-3F1 geostationary satellite cutout -> 7 concentric time-of-flight rings -> glowing red 7th Arc",
            "• Cutouts/Evidence: Malaysia Airlines logo, Inmarsat satellite cutout, Reunión Island flaperon debris Polaroid"
        ]
    },
    {
        "track": "TRACK D1 · FORBIDDEN DOOMSDAY VAULT (G-CANS SUCCESSOR)",
        "track_col": (110, 235, 145),
        "title": "10. The Arctic Island Where Dying Is Illegal (Svalbard Vault)",
        "thumb": "ILLEGAL / TO DIE HERE",
        "ref_vid": "D_vFH6eKcsw", "ref_t": 22.5, "box": (0.04, 0.18, 0.96, 0.68),
        "bench": "Ref: zM5dsxZucKM (16M) + OhnBNR2kE00 (8.4M views)",
        "dilemma": "Dilemma: Permafrost in Longyearbyen preserves 1918 flu corpses forever (making burial illegal) — the exact reason humanity hid 1.3M crop seeds here.",
        "visuals": [
            "• Beat 1: Norway -> North Pole 1,300 km map corridor -> Svalbard cyan glow + 'No Tombstone' red prohibition badge",
            "• Beat 3: 2D mountain permafrost cross-section (-18°C) + glowing neon entrance portal of Global Seed Vault",
            "• Cutouts/Evidence: Svalbard Seed Vault wedge facade cutout, 1.3M seed box counter, polar bear > human stat"
        ]
    },
    {
        "track": "TRACK D2 · SPACECRAFT GRAVEYARD (NARO-HO SUCCESSOR)",
        "track_col": (110, 235, 145),
        "title": "11. Where NASA Crashes Dying Space Stations (Point Nemo)",
        "thumb": "2,688 KM / FROM HUMANS",
        "ref_vid": "6yqQ2N7Yy1Q", "ref_t": 38.0, "box": (0.04, 0.18, 0.96, 0.68),
        "bench": "Ref: j8v96JZc6G8 (10M views) + 6yqQ2N7Yy1Q (22M views)",
        "dilemma": "Dilemma: Point Nemo is 2,688 km from Ducie, Motu Nui & Maher Island — so remote the closest humans are astronauts 400 km straight up.",
        "visuals": [
            "• Beat 1: South Pacific 3D globe -> red pulsing target + 3 equal 2,688 km white dashed radii to nearest tiny islands",
            "• Beat 3: Vertical scale comparison: 400 km up to ISS vs 2,688 km horizontally to land + 300 sunken spacecraft icons",
            "• Logos/Cutouts: NASA, Roscosmos (Mir), ESA badges + International Space Station (2031 deorbit) 3D cutout"
        ]
    },
    {
        "track": "TRACK D3 · TIME-TRAVEL BORDER (3.8 KM)",
        "track_col": (110, 235, 145),
        "title": "12. Where the USA and Russia Are Only 3.8 km Apart",
        "thumb": "3.8 KM / 21 HOURS APART",
        "ref_vid": "kBR3Wi-fmns", "ref_t": 12.0, "box": (0.04, 0.18, 0.96, 0.68),
        "bench": "Ref: kBR3Wi-fmns (36M views) + SIaTAcRvZnE (14M views)",
        "dilemma": "Dilemma: In the Bering Strait, Little Diomede (USA) and Big Diomede (Russia) sit 3.8 km apart with the International Date Line slicing between them.",
        "visuals": [
            "• Beat 1: Bering Strait zoom-in -> Big Diomede (Red/Russia) vs Little Diomede (Blue/USA) + 3.8 km measure arrow",
            "• Beat 3: Glowing vertical yellow International Date Line ('TOMORROW' +21h vs 'YESTERDAY') + winter ice bridge walk",
            "• Cutouts/Badges: US & Russian 3D shield flags, ice-bridge walker silhouette, clock +21h counter"
        ]
    },
]

W, H = 2400, 1920
canvas = Image.new("RGB", (W, H), (11, 14, 21))
dr = ImageDraw.Draw(canvas)

# Header
dr.rectangle([0, 0, W, 118], fill=(18, 23, 35))
dr.text((28, 18), "NEXT 12 VIRAL EPISODE BLUEPRINTS — DATA-DRIVEN CONTENT & VISUAL RECIPE BIBLE", fill=(255, 255, 255), font=F_H1)
dr.text((28, 62), "Synthesized from @flipcut0 Breakout ('Naro Space Center' 5MFuUmnYgIQ: 10,181 views / 410 likes Day-1) + 161 @GeoGlobeTales Shorts (Top Hits: 14M–61M views)", fill=(135, 205, 255), font=F_H2)
dr.text((28, 89), "4 High-Conviction Tracks: [Track A] Geographic Traps & Chokepoints | [Track B] Tech & Supply-Chain Bottlenecks | [Track C] True-Crime & Vanished Map Mysteries | [Track D] Forbidden & Extreme Sites", fill=(255, 225, 100), font=F_BODY)

cols, rows = 4, 3
cw, ch = 568, 566
x_pad, y_pad = 24, 22
y_start = 134

for idx, item in enumerate(concepts):
    r = idx // cols
    c = idx % cols
    x0 = x_pad + c * (cw + x_pad)
    y0 = y_start + r * (ch + y_pad)

    # Card background
    dr.rectangle([x0, y0, x0 + cw, y0 + ch], fill=(20, 25, 36), outline=(65, 80, 108), width=2)

    # Track banner
    tcol = item["track_col"]
    dr.rectangle([x0, y0, x0 + cw, y0 + 34], fill=(30, 38, 54))
    dr.rectangle([x0, y0, x0 + 8, y0 + 34], fill=tcol)
    dr.text((x0 + 16, y0 + 8), item["track"], fill=tcol, font=F_TRACK)

    # Benchmark image crop
    im_crop = grab_crop_any(item["ref_vid"], item["ref_t"], item["box"], out_w=cw - 12, out_h=256)
    canvas.paste(im_crop, (x0 + 6, y0 + 40))

    # Thumbnail 2-line hook badge on top-left of image
    parts_th = item["thumb"].split(" / ")
    dr.rectangle([x0 + 14, y0 + 48, x0 + 250, y0 + 114], fill=(0, 0, 0))
    dr.rectangle([x0 + 14, y0 + 48, x0 + 250, y0 + 114], outline=(255, 225, 60), width=2)
    dr.text((x0 + 22, y0 + 53), parts_th[0], fill=(255, 255, 255), font=F_THUMB)
    if len(parts_th) > 1:
        dr.text((x0 + 22, y0 + 81), parts_th[1], fill=(255, 220, 45), font=F_THUMB)

    # Benchmark view pill on bottom-right of image
    dr.rectangle([x0 + 12, y0 + 264, x0 + cw - 12, y0 + 292], fill=(10, 14, 22))
    dr.text((x0 + 18, y0 + 270), item["bench"], fill=(130, 235, 175), font=F_BOLD)

    # Title & Dilemma
    dr.text((x0 + 14, y0 + 304), item["title"], fill=(255, 255, 255), font=F_TITLE)

    # Wrap dilemma into 2 lines
    dil = item["dilemma"]
    dr.text((x0 + 14, y0 + 332), dil[:68], fill=(255, 215, 110), font=F_BOLD)
    if len(dil) > 68:
        dr.text((x0 + 14, y0 + 350), dil[68:136], fill=(255, 215, 110), font=F_BOLD)

    # Divider
    dr.line([x0 + 14, y0 + 374, x0 + cw - 14, y0 + 374], fill=(55, 68, 92), width=1)

    # 3 Visual recipe bullets (2 lines each if needed)
    vy = y0 + 382
    for b_txt in item["visuals"]:
        if len(b_txt) <= 72:
            dr.text((x0 + 14, vy), b_txt, fill=(210, 220, 235), font=F_BODY)
            vy += 24
        else:
            # split at space near 68
            sp = b_txt.rfind(" ", 0, 70)
            if sp == -1: sp = 70
            dr.text((x0 + 14, vy), b_txt[:sp], fill=(210, 220, 235), font=F_BODY)
            dr.text((x0 + 26, vy + 18), b_txt[sp+1:142], fill=(185, 200, 220), font=F_BODY)
            vy += 42

canvas.save(OUT_PATH, quality=92)
print("Saved visual concept sheet:", OUT_PATH)
