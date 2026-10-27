import os, sys, json, subprocess, math, wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

VID_DIR = "/workspace/next6/eng_test/ggt_channel_study/videos"
OUT_DIR = "/workspace/next6/eng_test/ggt_channel_study"

try:
    F_TITLE = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
    F_SUB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 19)
    F_TAG = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
    F_SM = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
except:
    F_TITLE = F_SUB = F_TAG = F_SM = ImageFont.load_default()

def grab_frame_at(vid_id, t_sec, w=360, h=640):
    path = os.path.join(VID_DIR, f"{vid_id}.mp4")
    cmd = [
        "ffmpeg", "-v", "error", "-ss", f"{t_sec:.2f}", "-i", path,
        "-frames:v", "1", "-vf", f"scale={w}:{h}",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
    ]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    raw = p.stdout.read()
    p.wait()
    if len(raw) < w * h * 3:
        return Image.new("RGB", (w, h), (20, 20, 25))
    arr = np.frombuffer(raw[:w * h * 3], dtype=np.uint8).reshape((h, w, 3))
    return Image.fromarray(arr)

def analyze_audio_sfx_and_voice(vid_id):
    path = os.path.join(VID_DIR, f"{vid_id}.mp4")
    wav_path = f"/tmp/{vid_id}_16k.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", wav_path], check=False)
    if not os.path.exists(wav_path):
        return {}
    with wave.open(wav_path, "rb") as wf:
        sr = wf.getframerate()
        n = wf.getnframes()
        data = np.frombuffer(wf.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    os.remove(wav_path)
    # Compute 20ms (0.02s) window RMS and high-frequency spectral flux (>3.5kHz for pops/clicks/pen, 150-800Hz for whooshes)
    hop = int(sr * 0.02)
    n_win = len(data) // hop
    rms = np.zeros(n_win)
    hf_energy = np.zeros(n_win)
    lf_energy = np.zeros(n_win)
    freqs = np.fft.rfftfreq(hop, 1.0 / sr)
    hf_mask = freqs >= 3500
    lf_mask = (freqs >= 120) & (freqs <= 750)
    for i in range(n_win):
        seg = data[i * hop : (i + 1) * hop]
        rms[i] = np.sqrt(np.mean(seg ** 2) + 1e-12)
        spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
        hf_energy[i] = np.mean(spec[hf_mask]) if np.any(hf_mask) else 0.0
        lf_energy[i] = np.mean(spec[lf_mask]) if np.any(lf_mask) else 0.0

    # Detect sharp HF transient spikes (pop/click/pen SFX)
    hf_diff = np.maximum(0, np.diff(hf_energy, prepend=hf_energy[0]))
    thresh_hf = np.percentile(hf_diff, 95)
    pop_times = []
    last_t = -1.0
    for i, val in enumerate(hf_diff):
        t = i * 0.02
        if val > thresh_hf and t - last_t >= 0.35:
            pop_times.append(round(t, 2))
            last_t = t

    # Estimate voice active ratio and pauses (>=180ms below 25th percentile RMS)
    quiet_thresh = max(0.015, np.percentile(rms, 22))
    is_quiet = rms < quiet_thresh
    pauses = []
    cur = 0
    for i, q in enumerate(is_quiet):
        if q:
            cur += 1
        else:
            if cur >= 9: # >= 180ms
                pauses.append((round((i - cur) * 0.02, 2), round(cur * 0.02, 2)))
            cur = 0
    dur = len(data) / sr
    return {
        "vid_id": vid_id,
        "dur_s": round(dur, 2),
        "rms_mean_db": round(20 * math.log10(float(np.mean(rms)) + 1e-9), 1),
        "rms_p95_db": round(20 * math.log10(float(np.percentile(rms, 95)) + 1e-9), 1),
        "quiet_pauses_ge_180ms": len(pauses),
        "total_quiet_s": round(sum(p[1] for p in pauses), 2),
        "median_quiet_ms": round(float(np.median([p[1] * 1000 for p in pauses])), 0) if pauses else 0,
        "sfx_transient_count": len(pop_times),
        "sfx_rate_per_10s": round(len(pop_times) / (dur / 10.0), 1),
        "sample_sfx_timestamps": pop_times[:20],
        "sample_pauses": pauses[:15],
    }

audio_results = {}
for vid in ["PPe8yNfztYc", "oGrW_SVy-UI", "iaeYlPNeZio", "xGmyqt_Ild0", "Mi543mIs5Ks", "T2muEW1Jn3M", "iZS0b9U9UPs", "_t8ujQL3xnY"]:
    audio_results[vid] = analyze_audio_sfx_and_voice(vid)
    print("Audio analyzed:", vid, audio_results[vid]["sfx_rate_per_10s"], "SFX/10s | quiet pauses:", audio_results[vid]["quiet_pauses_ge_180ms"])

with open(os.path.join(OUT_DIR, "audio_sfx_forensics.json"), "w") as f:
    json.dump(audio_results, f, indent=2)

# ==============================================================================
# SHEET 1: ggt_10video_flow_and_timing_sheet.jpg
# Shows 10 @GeoGlobeTales Shorts across 6 sequential choreography stages:
# Col 1: t=0.0-1.5s Regional Hook (Polygon / Country Highlight)
# Col 2: Camera Flight / Dive Transition
# Col 3: Landing +0.0s (Crisp 0%-Haze Satellite / Map Arrival)
# Col 4: Landing +0.3s (Border Trace + Curved Arrow + Location Label)
# Col 5: Landing +0.7s (Single Clean Cutout / Icon / Data Pop)
# Col 6: Hold +2.5s (Explanation Finishes Before Next Departure)
# ==============================================================================
rows_spec = [
    ("oGrW_SVy-UI", "1. Gibraltar (6.4M)", [
        (0.5, "Hook: Spain Orange Fill"),
        (3.5, "Flight Dive to South Tip"),
        (6.0, "Land: Red Gibraltar Border"),
        (8.5, "Crisp 3D Rock Satellite (0% Haze)"),
        (14.5, "+Arrow + Flag + 'Spain' Callout"),
        (17.0, "Hold Until Sentence Ends -> Cut")
    ]),
    ("PPe8yNfztYc", "2. French Meat Names (9.2M)", [
        (0.5, "Hook: US Map + Cow Cutout"),
        (4.5, "Sequential List: Cow -> Beef"),
        (10.5, "Flight Across Atlantic -> 1066"),
        (13.5, "Land: UK Red vs Normandy Blue"),
        (19.5, "+Curved Arrow + William Cutout"),
        (48.0, "3-Col Clean Table (White/Yel/Red)")
    ]),
    ("iaeYlPNeZio", "3. New Orleans Flood (589K)", [
        (0.5, "Hook: US Gulf Arrow + Pin"),
        (10.5, "Land: Yellow Ring Highlight"),
        (12.5, "+Curved Yellow Arrow Draws"),
        (14.0, "+Pin & 'New Orleans' Label Hold"),
        (21.0, "Progressive Blue River Trace"),
        (33.5, "Marching Dashed Trade Arrows")
    ]),
    ("xGmyqt_Ild0", "4. Caspian Sea / Lake (1.3M)", [
        (1.0, "Hook: Caspian Sea -> Red 'Lake'"),
        (6.5, "Zoom Out: Eurasia Scale Text"),
        (9.5, "Land + White Distance Line"),
        (11.5, "+5 Bordering Nations Color Fill"),
        (19.5, "Cross-Section + Burj Khalifa Cutout"),
        (26.5, "3 Staggered White-Rim Badges")
    ]),
    ("Mi543mIs5Ks", "5. France/NL Border (1.4M)", [
        (1.5, "Hook: NL Red + France Blue Fill"),
        (4.5, "+White Border Line Draws"),
        (8.5, "3.0s Transatlantic Flight Arc"),
        (12.0, "Land: Crisp Saint Martin Island"),
        (14.0, "+Split Fill + White Border + Labels"),
        (28.5, "Clean Shield Flags in Ocean Space")
    ]),
    ("T2muEW1Jn3M", "6. Broadway Manhattan (3.9M)", [
        (0.5, "Hook: Manhattan White Border"),
        (3.5, "Shift to Cyan Grid Highlight"),
        (6.5, "Progressive Red Broadway Trace"),
        (10.0, "+Yellow Target Ring + '?' Badges"),
        (13.0, "Dissolve to Parchment + Dashed Path"),
        (19.5, "+Sequential Teepee & Sack Cutouts")
    ]),
    ("iZS0b9U9UPs", "7. Australia Dingo Fence (642K)", [
        (1.0, "Hook: Australia Orange Rim"),
        (5.0, "Magnifying Glass Loupe Transition"),
        (8.0, "Land: White Arrow + 'Fence' Label"),
        (14.0, "Progressive 5,614 km Blue Trace"),
        (18.0, "Split-Screen Scale Comparison"),
        (28.0, "Blueprint Grid + Dingo Cutout")
    ]),
    ("_t8ujQL3xnY", "8. Brazil Borders (546K)", [
        (1.0, "Hook: Vivid Green Brazil Polygon"),
        (9.5, "3D Globe Pull-Back w/ Clouds"),
        (18.0, "Parchment Map + Sailing Ship"),
        (38.0, "Quill Hand Draws Treaty Line"),
        (44.0, "+SPAIN / PORTUGAL White Pills"),
        (66.5, "Westward Territory Fill Expansion")
    ]),
    ("15-CJpriMYg", "9. Escape From Alcatraz", [
        (1.0, "Hook: Red Pulse Ring on West Coast"),
        (12.0, "Land: Crisp 3D Alcatraz (0% Haze)"),
        (16.0, "Medallion #1 Pops (White Rim)"),
        (18.0, "Medallion #2 Pops Sequentially"),
        (26.0, "Yellow Curved Arrows + Blueprint"),
        (44.0, "Dashed Escape Route + Moving Discs")
    ]),
    ("b4LUewGSPJQ", "10. Bermuda Wealth (6.8M)", [
        (2.0, "Hook: Yellow Ring + Red Label"),
        (10.0, "Land: Dashed 872 KM Measure Line"),
        (15.0, "2 Clean White Icons in Ocean"),
        (55.0, "Tilted White-Bordered Polaroids"),
        (77.5, "Neon Green Tactical Ring + Label"),
        (85.0, "3D Isometric Towers + Green Beams")
    ]),
]

cw, ch = 250, 444
cols = 6
header_h = 110
row_label_w = 260
W_tot = row_label_w + cols * (cw + 12) + 24
H_tot = header_h + len(rows_spec) * (ch + 16) + 24

canvas1 = Image.new("RGB", (W_tot, H_tot), (12, 14, 20))
dr1 = ImageDraw.Draw(canvas1)
dr1.text((24, 20), "@GeoGlobeTales 10-Video Sequential Flow, Camera & Timing Teardown (0.0s -> Hold)", fill=(255, 255, 255), font=F_TITLE)
dr1.text((24, 58), "Measured rules: (1) Regional Polygon Hook @0.0s | (2) 0.8-1.5s Smooth S-Curve Flight | (3) 0%-Haze Crisp Landing | (4) Post-Land +0.2s Arrow+Label | (5) +0.5s 1-2 Clean Cutouts | (6) Hold Until Narration Ends", fill=(160, 215, 255), font=F_SUB)

col_titles = [
    "Stage 1: Regional Hook (0-2s)",
    "Stage 2: Flight / Scale Shift",
    "Stage 3: Crisp Landing (t_land)",
    "Stage 4: Arrow + Name (+0.25s)",
    "Stage 5: Clean Cutout/Icon (+0.6s)",
    "Stage 6: Hold Until Sentence Ends"
]
for c_idx, ct in enumerate(col_titles):
    x0 = row_label_w + c_idx * (cw + 12)
    dr1.text((x0 + 6, 84), ct, fill=(255, 220, 90), font=F_TAG)

for r_idx, (vid_id, r_title, frames_list) in enumerate(rows_spec):
    y0 = header_h + r_idx * (ch + 16)
    dr1.rectangle([12, y0, row_label_w - 10, y0 + ch], fill=(22, 26, 36), outline=(55, 65, 85), width=2)
    dr1.text((22, y0 + 24), r_title, fill=(255, 255, 255), font=F_SUB)
    dr1.text((22, y0 + 58), f"ID: {vid_id}", fill=(140, 180, 220), font=F_TAG)
    for s_i, (_, desc) in enumerate(frames_list):
        dr1.text((22, y0 + 100 + s_i * 52), f"• S{s_i+1}: {desc[:24]}", fill=(200, 210, 225), font=F_SM)

    for c_idx, (t_sec, desc) in enumerate(frames_list):
        x0 = row_label_w + c_idx * (cw + 12)
        im = grab_frame_at(vid_id, t_sec, w=cw, h=ch)
        canvas1.paste(im, (x0, y0))
        dr1.rectangle([x0, y0, x0 + cw, y0 + 30], fill=(0, 0, 0))
        dr1.text((x0 + 8, y0 + 6), f"t={t_sec:.1f}s | {desc[:23]}", fill=(255, 235, 80), font=F_SM)
        dr1.rectangle([x0, y0, x0 + cw, y0 + ch], outline=(70, 80, 100), width=1)

sheet1_path = os.path.join(OUT_DIR, "ggt_10video_flow_and_timing_sheet.jpg")
canvas1.save(sheet1_path, quality=90)
print("Saved Sheet 1:", sheet1_path)

# ==============================================================================
# SHEET 2: ggt_icon_and_cutout_bible.jpg
# High-res close-up crops of 24 real @GeoGlobeTales icons, cutouts, medallions,
# logos, flags, curved arrows, and border traces across 4 categories (6 per row).
# ==============================================================================
# Crop helper: grab 540x960 frame and crop region (rx0, ry0, rx1, ry1) in normalized [0..1] coords
def grab_crop(vid_id, t_sec, box_norm, out_w=340, out_h=340):
    im = grab_frame_at(vid_id, t_sec, w=540, h=960)
    x0 = int(box_norm[0] * 540)
    y0 = int(box_norm[1] * 960)
    x1 = int(box_norm[2] * 540)
    y1 = int(box_norm[3] * 960)
    crop = im.crop((x0, y0, x1, y1)).resize((out_w, out_h), Image.Resampling.LANCZOS)
    return crop

bible_items = [
    # Row 1: Real Historical Portraits, Circular Medallions & Tilted Polaroids
    ("oGrW_SVy-UI", 32.0, (0.08, 0.18, 0.92, 0.75), "1. Museum Cutout + White Sticker Rim", "oGrW_SVy-UI @32.0s | 3px white border + drop shadow"),
    ("PPe8yNfztYc", 19.5, (0.15, 0.18, 0.95, 0.72), "2. Historical Painting Subject Cutout", "PPe8yNfztYc @19.5s | Clean mask + soft dark outer glow"),
    ("15-CJpriMYg", 18.0, (0.08, 0.22, 0.92, 0.68), "3. Dual Circular Photo Medallions", "15-CJpriMYg @18.0s | 4px white ring + staggered 0.4s pop"),
    ("b4LUewGSPJQ", 55.0, (0.10, 0.20, 0.90, 0.72), "4. Tilted White-Frame Polaroid Stack", "b4LUewGSPJQ @55.0s | -6 deg / +5 deg tilt + deep shadow"),
    ("D_vFH6eKcsw", 42.5, (0.12, 0.18, 0.88, 0.72), "5. Archival B&W Polaroid on Map", "D_vFH6eKcsw @42.5s | Tactile white frame over desaturated map"),
    ("6-MSOANUAWQ", 47.5, (0.10, 0.22, 0.90, 0.70), "6. Twin Portrait Badges Over Map", "6-MSOANUAWQ @47.5s | Circular portrait discs in negative space"),

    # Row 2: Corporate Logos, Country Flags & White-Disc Symbol Badges
    ("NCkQ9WDCftM", 2.0,  (0.15, 0.22, 0.85, 0.68), "7. Corporate Logo Over Cyan State Fill", "NCkQ9WDCftM @2.0s | Google logo + 3px white state border"),
    ("bLk2dEvKzTs", 35.0, (0.08, 0.18, 0.92, 0.72), "8. Brand Logo Badges + Cyan Arrows", "bLk2dEvKzTs @35.0s | Delta/FedEx/United clean circular badges"),
    ("oGrW_SVy-UI", 14.5, (0.10, 0.18, 0.90, 0.72), "9. 3D Flag + Curved White Arrow", "oGrW_SVy-UI @14.5s | Rounded flag w/ white border + tapered arrow"),
    ("Mi543mIs5Ks", 28.5, (0.08, 0.20, 0.92, 0.72), "10. Clustered Shield Flag Badges", "Mi543mIs5Ks @28.5s | 3D glossy shield flags in ocean space"),
    ("xGmyqt_Ild0", 26.5, (0.12, 0.22, 0.88, 0.70), "11. Staggered White-Rim Resource Discs", "xGmyqt_Ild0 @26.5s | 3 circular badges popping at 0.5s intervals"),
    ("NCkQ9WDCftM", 14.0, (0.08, 0.18, 0.92, 0.72), "12. Central Subject + Radiating Badges", "NCkQ9WDCftM @14.0s | White-bordered circle + thin white links"),

    # Row 3: 3D Isometric Props, Cutout Objects & Blueprint Comparisons
    ("b4LUewGSPJQ", 85.0, (0.08, 0.18, 0.92, 0.74), "13. 3D Isometric Towers + Neon Beams", "b4LUewGSPJQ @85.0s | Extruded 3D buildings + glowing green links"),
    ("xGmyqt_Ild0", 19.5, (0.08, 0.15, 0.92, 0.75), "14. Scale Cutout Comparison Diagram", "xGmyqt_Ild0 @19.5s | Burj Khalifa white silhouette + depth bar"),
    ("iZS0b9U9UPs", 28.0, (0.08, 0.18, 0.92, 0.74), "15. Blueprint Grid + Subject Cutout", "iZS0b9U9UPs @28.0s | Dark blue technical grid + dingo cutout"),
    ("oGrW_SVy-UI", 58.0, (0.10, 0.20, 0.90, 0.72), "16. 3D Sailing Ships on Clean Sea", "oGrW_SVy-UI @58.0s | Stylized 3D ship props in negative ocean space"),
    ("PPe8yNfztYc", 48.0, (0.06, 0.14, 0.94, 0.74), "17. Color-Coded Visual Formula Table", "PPe8yNfztYc @48.0s | Animal icon + White/Yellow/Red word columns"),
    ("iZS0b9U9UPs", 5.0,  (0.08, 0.18, 0.92, 0.74), "18. Optical Magnifying Glass Loupe", "iZS0b9U9UPs @5.0s | Physical loupe revealing crisp white-rim badges"),

    # Row 4: Progressive Borders, Curved Arrows, Marching Routes & Labels
    ("oGrW_SVy-UI", 1.5,  (0.08, 0.20, 0.92, 0.72), "19. Territory Fill + Glowing White Rim", "oGrW_SVy-UI @1.5s | 45% orange fill + 4px white border + tilted name"),
    ("iaeYlPNeZio", 13.5, (0.10, 0.20, 0.90, 0.72), "20. Curved Yellow Arrow + Pin Label", "iaeYlPNeZio @13.5s | Progressive curved arrow -> pin -> bold name"),
    ("T2muEW1Jn3M", 10.0, (0.10, 0.18, 0.90, 0.72), "21. Neon Route Trace + Target Ring", "T2muEW1Jn3M @10.0s | Glowing red path + yellow ring + '?' badges"),
    ("D_vFH6eKcsw", 22.5, (0.10, 0.20, 0.90, 0.72), "22. Building Footprint Neon Trace", "D_vFH6eKcsw @22.5s | Crisp yellow perimeter around exact building"),
    ("iZS0b9U9UPs", 14.0, (0.08, 0.20, 0.92, 0.72), "23. Glowing Route + Live Distance Pill", "iZS0b9U9UPs @14.0s | Neon blue line + yellow '5,614 km' callout"),
    ("15-CJpriMYg", 28.0, (0.08, 0.18, 0.92, 0.74), "24. Curved Yellow Arrows + Red Stamp", "15-CJpriMYg @28.0s | Thin curved pointers + textured 'IMPOSSIBLE' slam"),
]

bw, bh = 340, 340
b_cols = 6
b_rows = 4
b_head = 110
b_label_h = 64
W_b = b_cols * (bw + 16) + 24
H_b = b_head + b_rows * (bh + b_label_h + 18) + 24

canvas2 = Image.new("RGB", (W_b, H_b), (12, 14, 20))
dr2 = ImageDraw.Draw(canvas2)
dr2.text((24, 20), "@GeoGlobeTales Visual Craft Bible: 24 Cropped Examples of Cutouts, Logos, Badges, Arrows & Borders", fill=(255, 255, 255), font=F_TITLE)
dr2.text((24, 58), "Row 1: Portrait Cutouts, Medallions & Polaroids | Row 2: Logos, Flags & Badges | Row 3: 3D Props & Diagrams | Row 4: Progressive Borders & Curved Arrows", fill=(160, 215, 255), font=F_SUB)

for idx, (vid_id, t_sec, box_n, title_txt, sub_txt) in enumerate(bible_items):
    r = idx // b_cols
    c = idx % b_cols
    x0 = 18 + c * (bw + 16)
    y0 = b_head + r * (bh + b_label_h + 18)
    crop = grab_crop(vid_id, t_sec, box_n, out_w=bw, out_h=bh)
    canvas2.paste(crop, (x0, y0))
    dr2.rectangle([x0, y0 + bh, x0 + bw, y0 + bh + b_label_h], fill=(24, 28, 38))
    dr2.text((x0 + 8, y0 + bh + 8), title_txt[:34], fill=(255, 230, 90), font=F_TAG)
    dr2.text((x0 + 8, y0 + bh + 32), sub_txt[:42], fill=(205, 215, 230), font=F_SM)
    dr2.rectangle([x0, y0, x0 + bw, y0 + bh + b_label_h], outline=(75, 88, 110), width=2)

sheet2_path = os.path.join(OUT_DIR, "ggt_icon_and_cutout_bible.jpg")
canvas2.save(sheet2_path, quality=92)
print("Saved Sheet 2:", sheet2_path)
