import os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

VID_DIR = "/workspace/next6/eng_test/ggt_channel_study/videos_batch2"
OUT_DIR = "/workspace/next6/eng_test/ggt_channel_study"

try:
    F_TITLE = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
    F_SUB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    F_TAG = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
    F_SM = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
except:
    F_TITLE = F_SUB = F_TAG = F_SM = ImageFont.load_default()

def grab_crop(vid_id, t_sec, box_norm=(0.04, 0.12, 0.96, 0.78), out_w=340, out_h=340):
    path = os.path.join(VID_DIR, f"{vid_id}.mp4")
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
        return Image.new("RGB", (out_w, out_h), (25, 28, 36))
    arr = np.frombuffer(raw[:w * h * 3], dtype=np.uint8).reshape((h, w, 3))
    im = Image.fromarray(arr)
    x0, y0 = int(box_norm[0] * w), int(box_norm[1] * h)
    x1, y1 = int(box_norm[2] * w), int(box_norm[3] * h)
    return im.crop((x0, y0, x1, y1)).resize((out_w, out_h), Image.Resampling.LANCZOS)

def render_grid_sheet(title, subtitle, items, out_path, cols=6, cw=340, ch=340):
    rows = (len(items) + cols - 1) // cols
    head_h = 108
    lbl_h = 62
    W = cols * (cw + 16) + 24
    H = head_h + rows * (ch + lbl_h + 16) + 24
    canvas = Image.new("RGB", (W, H), (12, 14, 20))
    dr = ImageDraw.Draw(canvas)
    dr.text((24, 18), title, fill=(255, 255, 255), font=F_TITLE)
    dr.text((24, 56), subtitle, fill=(160, 215, 255), font=F_SUB)
    for idx, (vid_id, t_sec, box_n, t_str, s_str) in enumerate(items):
        r = idx // cols
        c = idx % cols
        x0 = 18 + c * (cw + 16)
        y0 = head_h + r * (ch + lbl_h + 16)
        crop = grab_crop(vid_id, t_sec, box_n, out_w=cw, out_h=ch)
        canvas.paste(crop, (x0, y0))
        dr.rectangle([x0, y0 + ch, x0 + cw, y0 + ch + lbl_h], fill=(22, 26, 36))
        dr.text((x0 + 8, y0 + ch + 7), t_str[:35], fill=(255, 230, 85), font=F_TAG)
        dr.text((x0 + 8, y0 + ch + 31), f"{vid_id} @{t_sec:.1f}s | {s_str[:30]}", fill=(200, 212, 228), font=F_SM)
        dr.rectangle([x0, y0, x0 + cw, y0 + ch + lbl_h], outline=(70, 84, 108), width=2)
    canvas.save(out_path, quality=90)
    print("Saved:", out_path)

# ==============================================================================
# SHEET A: ggt_batch2_multistate_and_routes_bible.jpg (24 panels, 6x4)
# ==============================================================================
multistate_items = [
    # Row 1: US Multi-State Grids, Rail Networks & Sequential State Fills
    ("nZrFFhHGH-w", 14.0, (0.04, 0.16, 0.96, 0.74), "1. US Grid: Pink H-Lines vs Blue V-Lines", "Orthogonal color-coded highway grid"),
    ("nZrFFhHGH-w", 26.0, (0.04, 0.16, 0.96, 0.74), "2. Shield Badges Along Active Route", "I-5 / I-90 shields pop sequentially"),
    ("9Xvc6tkRSVc", 3.0,  (0.04, 0.16, 0.96, 0.74), "3. Full US Rail Network + Big Stat", "Yellow network + '102,220 mi' glow"),
    ("9Xvc6tkRSVc", 22.0, (0.04, 0.16, 0.96, 0.74), "4. Active Blue Route + State Fill", "State lights orange as blue line enters"),
    ("9Xvc6tkRSVc", 42.0, (0.04, 0.16, 0.96, 0.74), "5. 3 Stacked Glass Pills on Left", "43 stops / 65 hours / 2,728 mi pills"),
    ("mlZ-kqdqCC4", 9.5,  (0.04, 0.16, 0.96, 0.74), "6. Coast-to-Coast Dashed Arc + '?'", "Oregon to Maine linked by dashed arc"),

    # Row 2: Multi-State Territorial Expansion, Splits & Corridors
    ("yNKTjkGzEZA", 2.5,  (0.04, 0.16, 0.96, 0.74), "7. 13 Colonies Cyan Rim vs Full US", "'x11' scale multiplier on map"),
    ("yNKTjkGzEZA", 34.0, (0.04, 0.16, 0.96, 0.74), "8. Multi-Territory Color Blocks", "Blue USA + Green Louisiana + Orange"),
    ("mFkqE5kq3I8", 30.0, (0.04, 0.16, 0.96, 0.74), "9. Union Blue vs Confederacy Red", "Clean binary split + labeled boxes"),
    ("mFkqE5kq3I8", 39.0, (0.04, 0.16, 0.96, 0.74), "10. Multi-Point Pin Cluster Heatmap", "Green vs red pins across Virginia"),
    ("9bu4pyTeNxM", 4.0,  (0.04, 0.16, 0.96, 0.74), "11. Detached State Polygon Compare", "Panhandle polygon floated to compare"),
    ("Z46agqI5HHY", 38.0, (0.04, 0.16, 0.96, 0.74), "12. Erie Canal Red Corridor Strip", "Red strip inside blue NY + 80% stat"),

    # Row 3: Continental & Global Multi-Stop Routes
    ("MYles8JV_1Q", 26.5, (0.04, 0.16, 0.96, 0.74), "13. Red Route + Yellow Waypoint + Day", "London->Paris->Suez + '7 DAYS' box"),
    ("MYles8JV_1Q", 46.0, (0.04, 0.16, 0.96, 0.74), "14. Trans-Pacific Ship & Train Legs", "Red line + vehicle icon + day counter"),
    ("r4BuA9MNq3E", 16.0, (0.04, 0.16, 0.96, 0.74), "15. Pan-Am Highway + Waving Flags", "Cyan route + countries light w/ flags"),
    ("r4BuA9MNq3E", 58.0, (0.04, 0.16, 0.96, 0.74), "16. Full Americas Route + 30,000 km", "Zoom-out payoff with rolling counter"),
    ("FmWxPKSGdms", 9.0,  (0.04, 0.16, 0.96, 0.74), "17. Long-Haul Red Dashed Arc + Logo", "Singapore-NY arc + airline logo"),
    ("pBQ8QfqjrD8", 30.0, (0.04, 0.16, 0.96, 0.74), "18. Dual Red/Blue Flowing Migration", "North/South paths w/ glowing arrows"),

    # Row 4: Megaregions, Enclaves & Complex Borders
    ("PrwelKiqJs0", 3.5,  (0.04, 0.16, 0.96, 0.74), "19. Blue Banana Curved Megaregion", "Neon blue corridor across 6 nations"),
    ("PrwelKiqJs0", 49.0, (0.04, 0.16, 0.96, 0.74), "20. Multi-City Red Pins + Euro Discs", "London-Brussels-Milan pin network"),
    ("c1q6jnTsxn8", 16.0, (0.04, 0.16, 0.96, 0.74), "21. Enclave Yellow Glow + Pop Pill", "Angle Inlet yellow fill + '54' people"),
    ("YkAgTs3qydA", 13.0, (0.04, 0.16, 0.96, 0.74), "22. 3D White Grid + Red Enclave Bits", "22 Belgian enclaves in white 3D grid"),
    ("YkAgTs3qydA", 39.5, (0.04, 0.16, 0.96, 0.74), "23. Street-Level Border + 2 Flags", "Glowing blue dashed line splits house"),
    ("RFJhzBwVFSs", 35.0, (0.04, 0.16, 0.96, 0.74), "24. Pacific Island-Hopping Blue Rings", "Sequential cyan rings + dashed path"),
]

render_grid_sheet(
    "@GeoGlobeTales Multi-Point Networks, Multi-State Fills & Route Choreography Bible (24 Examples)",
    "How @GeoGlobeTales connects 3 to 50 states/cities cleanly: orthogonal color-coding, camera head-tracking, sequential state light-ups & glass pills",
    multistate_items,
    os.path.join(OUT_DIR, "ggt_batch2_multistate_and_routes_bible.jpg"),
    cols=6
)

# ==============================================================================
# SHEET B: ggt_batch2_mystery_and_infra_bible.jpg (24 panels, 6x4)
# ==============================================================================
mystery_infra_items = [
    # Row 1: Bombs, Explosions, Targets & Munitions
    ("6dKcLN5i0O0", 2.5,  (0.04, 0.16, 0.96, 0.74), "1. Giant Red '2056' Nuclear Counter", "Massive red number over global map"),
    ("6dKcLN5i0O0", 28.0, (0.04, 0.16, 0.96, 0.74), "2. Concentric Shockwave Rings", "Expanding cyan/white test rings"),
    ("6dKcLN5i0O0", 35.0, (0.04, 0.16, 0.96, 0.74), "3. Archival Blast Photo Callout Box", "B&W blast photo linked by white line"),
    ("9rPFqhphbRM", 33.5, (0.04, 0.16, 0.96, 0.74), "4. Red Sniper Target Reticle in Sea", "Target locks onto Beaufort's Dyke"),
    ("9rPFqhphbRM", 48.0, (0.04, 0.16, 0.96, 0.74), "5. Deep-Sea Trench + Bomb Cutouts", "Dark trench + 900 ft + Naval mines"),
    ("3G9Ce2UK1fg", 27.0, (0.04, 0.16, 0.96, 0.74), "6. Red Target Reticle + Skull Discs", "Strategic lock + 25,000 deaths"),

    # Row 2: Forbidden Zones, Radar Blind Spots & Chokepoints
    ("zM5dsxZucKM", 3.0,  (0.04, 0.16, 0.96, 0.74), "7. Forbidden Red Dashed Hatch Zone", "Red hatched polygon + pulsing border"),
    ("zM5dsxZucKM", 18.0, (0.04, 0.16, 0.96, 0.74), "8. Row of 4 Red 'No' Prohibition Icons", "No phone / Wi-Fi / roads / power"),
    ("B1P_PvkVbg8", 41.0, (0.04, 0.16, 0.96, 0.74), "9. Exclusion Zone Radar Sweep Ring", "Red radius circle around Sentinel Is."),
    ("g0ZWZ34i8PE", 3.0,  (0.04, 0.16, 0.96, 0.74), "10. Feathered Red Radar Blackout", "Glowing red ocean blind spot"),
    ("g0ZWZ34i8PE", 9.0,  (0.04, 0.16, 0.96, 0.74), "11. Concentric Blue Radar Range Rings", "370 km coastal radar domes"),
    ("50Hvy-PZMaM", 10.5, (0.04, 0.16, 0.96, 0.74), "12. Red Cross-Hatch Danger Strait", "Bab el-Mandeb chokepoint hatch"),

    # Row 3: Military Strategy, Bio-Barriers & Covert Defense
    ("xTbZNJCLHQw", 8.0,  (0.04, 0.16, 0.96, 0.74), "13. Green Neutral Island in Red War", "Green Switzerland surrounded by red"),
    ("xTbZNJCLHQw", 20.0, (0.04, 0.16, 0.96, 0.74), "14. Alpine Bunker/Fortress Icon Grid", "Distributed defense icons across Alps"),
    ("xTbZNJCLHQw", 33.0, (0.04, 0.16, 0.96, 0.74), "15. Glowing Green Redoubt Network", "Connected green nodes + dashed links"),
    ("CWcQ-W7hUZY", 9.0,  (0.04, 0.16, 0.96, 0.74), "16. Glowing Blue Bio-Barrier Wall", "14.4M flies Darien barrier corridor"),
    ("CWcQ-W7hUZY", 22.5, (0.04, 0.16, 0.96, 0.74), "17. Blueprint Grid + Circular Loupe", "Cow cutout + circular magnification"),
    ("RFJhzBwVFSs", 41.0, (0.04, 0.16, 0.96, 0.74), "18. Tactical Profile Cards on Map", "Flag + portrait card over theater"),

    # Row 4: Megaproject Infrastructure & Scale Metaphors
    ("JwRDszzj7EU", 61.0, (0.04, 0.16, 0.96, 0.74), "19. Canyon Bridge vs Eiffel Cutout", "625m bridge profile + Eiffel scale"),
    ("JwRDszzj7EU", 29.0, (0.04, 0.16, 0.96, 0.74), "20. '90 of 100' Ranked Bridge Table", "Clean ranking list on right margin"),
    ("dIsxL4iI_1A", 25.5, (0.04, 0.16, 0.96, 0.74), "21. Glowing Bridge Line + 38.4 km", "White bridge trace + green distance"),
    ("dIsxL4iI_1A", 35.5, (0.04, 0.16, 0.96, 0.74), "22. 9,500 Concrete Pilings Counter", "Grid of pillar discs + rolling stat"),
    ("aPVyZlpE_Y0", 11.0, (0.04, 0.16, 0.96, 0.74), "23. '184 Earths' Mini-Globe Grid", "Repeating globe icons for energy scale"),
    ("DjhZuN0woDY", 14.0, (0.04, 0.16, 0.96, 0.74), "24. Detached Greenland vs Africa", "Floating yellow cutout true-size test"),
]

render_grid_sheet(
    "@GeoGlobeTales Mystery, Bombs, Chokepoints, Infrastructure & Scale Metaphors Bible (24 Examples)",
    "How @GeoGlobeTales visualizes explosions, radar domes, forbidden zones, bunker networks, bridges & true-size comparisons cleanly",
    mystery_infra_items,
    os.path.join(OUT_DIR, "ggt_batch2_mystery_and_infra_bible.jpg"),
    cols=6
)

# ==============================================================================
# SHEET C: ggt_batch2_48_icons_cutouts_bible.jpg (48 panels, 8x6)
# ==============================================================================
icons48 = [
    ("nZrFFhHGH-w", 20.0, (0.15, 0.22, 0.85, 0.68), "1. Interstate Shield", "3D glossy I-5/I-95 badge"),
    ("nZrFFhHGH-w", 52.5, (0.10, 0.20, 0.90, 0.72), "2. 3-Digit Spur Diagram", "Curved arrows + shields"),
    ("FmWxPKSGdms", 7.0,  (0.15, 0.22, 0.85, 0.68), "3. Airline Hub Logo", "Singapore Airlines on map"),
    ("FmWxPKSGdms", 56.0, (0.15, 0.22, 0.85, 0.68), "4. Red 'No Bridge' Slash", "Bridge icon + red slash"),
    ("r4BuA9MNq3E", 12.0, (0.12, 0.20, 0.88, 0.70), "5. Waving Flag Country Fill", "3D cloth-shaded US/MX flag"),
    ("r4BuA9MNq3E", 32.0, (0.15, 0.22, 0.85, 0.68), "6. No-Car / No-Bike Discs", "Red prohibition badges"),
    ("dIsxL4iI_1A", 47.5, (0.12, 0.20, 0.88, 0.70), "7. Spinning Hurricane Vortex", "Photorealistic storm overlay"),
    ("dIsxL4iI_1A", 51.5, (0.18, 0.22, 0.82, 0.68), "8. Official Guinness Badge", "Guinness World Records logo"),

    ("JwRDszzj7EU", 5.0,  (0.18, 0.22, 0.82, 0.68), "9. 3D Gold Medal + Ribbon", "Dropped on red China polygon"),
    ("JwRDszzj7EU", 44.0, (0.18, 0.22, 0.82, 0.68), "10. Blue Pulse Target Pin", "Concentric cyan locator"),
    ("g0ZWZ34i8PE", 15.0, (0.12, 0.20, 0.88, 0.70), "11. Radar Wave Bounce Dots", "Yellow-to-red wave dots"),
    ("g0ZWZ34i8PE", 43.0, (0.15, 0.20, 0.85, 0.70), "12. 2D Satellite Cutouts", "Clean orbital satellite icons"),
    ("3G9Ce2UK1fg", 7.5,  (0.15, 0.20, 0.85, 0.70), "13. Glowing Red Skull Disc", "25,000 deaths badge"),
    ("3G9Ce2UK1fg", 34.0, (0.15, 0.20, 0.85, 0.70), "14. Red Stop-Hand Badge", "Blockade/control symbol"),
    ("3G9Ce2UK1fg", 52.0, (0.12, 0.18, 0.88, 0.72), "15. 1977 NYT Newspaper", "Archival treaty front page"),
    ("aPVyZlpE_Y0", 4.5,  (0.12, 0.20, 0.88, 0.70), "16. 3D Solar Panel Array", "Isometric solar tiles on Sahara"),

    ("aPVyZlpE_Y0", 34.0, (0.18, 0.20, 0.82, 0.70), "17. 3D Glowing Battery", "Green charging core on map"),
    ("9Xvc6tkRSVc", 16.0, (0.12, 0.20, 0.88, 0.70), "18. Red Waypoint Pin + Tree", "Clean pin + green trees"),
    ("9rPFqhphbRM", 2.0,  (0.12, 0.20, 0.88, 0.70), "19. Twin Question Marks", "White '?' over UK & Ireland"),
    ("9rPFqhphbRM", 18.0, (0.12, 0.20, 0.88, 0.70), "20. Neon Bridge Arcs", "Green & cyan catenary arcs"),
    ("6dKcLN5i0O0", 12.0, (0.12, 0.20, 0.88, 0.70), "21. Nuclear Trefoil Badges", "White/red radiation markers"),
    ("6dKcLN5i0O0", 49.0, (0.08, 0.18, 0.92, 0.72), "22. Red/Green Stat Bars", "Atmospheric vs Underground"),
    ("zM5dsxZucKM", 23.0, (0.15, 0.20, 0.85, 0.70), "23. Red Reticle + '?'", "Mystery locked island marker"),
    ("zM5dsxZucKM", 40.0, (0.12, 0.20, 0.88, 0.70), "24. 3D Gold Bars + Dollars", "$10,000 purchase cutout"),

    ("CWcQ-W7hUZY", 16.5, (0.12, 0.18, 0.88, 0.72), "25. White-Rim Fly Cutout", "Screwworm fly on blue grid"),
    ("CWcQ-W7hUZY", 27.0, (0.12, 0.20, 0.88, 0.70), "26. Red Cow-Head Pins", "Livestock outbreak markers"),
    ("B1P_PvkVbg8", 23.5, (0.12, 0.20, 0.88, 0.70), "27. Island vs NYC Scale", "Red island over grey NYC"),
    ("B1P_PvkVbg8", 52.0, (0.15, 0.20, 0.85, 0.70), "28. '5-140?' People Stat", "Human icon + tilted count"),
    ("50Hvy-PZMaM", 14.5, (0.12, 0.20, 0.88, 0.70), "29. Top-Down Tanker Cutouts", "Ships w/ wakes + flags"),
    ("50Hvy-PZMaM", 28.5, (0.10, 0.20, 0.90, 0.72), "30. '+2 WEEKS' Cape Detour", "Red route around Africa"),
    ("50Hvy-PZMaM", 31.5, (0.12, 0.20, 0.88, 0.70), "31. Coins + Gas Pump Icons", "Inflation impact symbols"),
    ("xTbZNJCLHQw", 50.0, (0.12, 0.18, 0.88, 0.72), "32. Napoleon Cutout on Map", "Museum portrait w/ shadow"),

    ("xTbZNJCLHQw", 80.5, (0.15, 0.20, 0.85, 0.70), "33. 3D 'Neutral Gold' Ingot", "Gold bar on green Swiss map"),
    ("RFJhzBwVFSs", 27.0, (0.12, 0.20, 0.88, 0.70), "34. Stylized Battle Flashes", "Yellow/orange combat bursts"),
    ("9bu4pyTeNxM", 27.5, (0.15, 0.20, 0.85, 0.70), "35. Minimalist Balance Scale", "White vector justice scale"),
    ("9bu4pyTeNxM", 40.0, (0.10, 0.18, 0.90, 0.72), "36. Homestead Act Parchment", "Aged document + sketch"),
    ("Yd9W0Cwuuqo", 48.0, (0.12, 0.20, 0.88, 0.70), "37. Capitol Dome Disc Badge", "White circle + blue dome"),
    ("yNKTjkGzEZA", 25.0, (0.12, 0.18, 0.88, 0.72), "38. Treaty Scroll + 3D Flag", "Document cutout + flagpole"),
    ("PrwelKiqJs0", 19.0, (0.15, 0.20, 0.85, 0.70), "39. Circular Expert Portrait", "Portrait medallion over FR"),
    ("PrwelKiqJs0", 47.0, (0.12, 0.20, 0.88, 0.70), "40. Euro (€) & Gear Discs", "White economic hub badges"),

    ("mlZ-kqdqCC4", 14.0, (0.18, 0.22, 0.82, 0.68), "41. 3D Flipping Gold Coin", "Portland penny toss prop"),
    ("mlZ-kqdqCC4", 62.0, (0.12, 0.20, 0.88, 0.70), "42. Dual Founder Cutouts", "White-glow portraits on map"),
    ("MYles8JV_1Q", 15.0, (0.10, 0.18, 0.90, 0.72), "43. Etching Character Cutout", "White-stroked vintage art"),
    ("6yqQ2N7Yy1Q", 38.0, (0.15, 0.20, 0.85, 0.70), "44. Red Hazard Pulse Skull", "Ocean danger perimeter"),
    ("5cTE8SLstEc", 5.0,  (0.12, 0.18, 0.88, 0.72), "45. Dropped Polaroid Prints", "Tilted photo frames on map"),
    ("Z46agqI5HHY", 18.0, (0.10, 0.20, 0.90, 0.72), "46. 3D Extruded Pop Stacks", "Isometric bars + % arrows"),
    ("pFwruouNxis", 19.5, (0.12, 0.20, 0.88, 0.70), "47. Red 'DEBT' Rubber Stamp", "Textured stamp + crowned UK"),
    ("pBQ8QfqjrD8", 8.5,  (0.12, 0.18, 0.88, 0.72), "48. Arctic Tern + Trophy", "Real bird cutout + gold cup"),
]

render_grid_sheet(
    "@GeoGlobeTales Batch-2 Visual Craft Bible: 48 Cropped Icons, Cutouts, Shields, Stamps & 3D Props",
    "Extracted across 32 additional @GeoGlobeTales Shorts (Tech, Megaprojects, Mystery, Conflict, Borders & Global Routes)",
    icons48,
    os.path.join(OUT_DIR, "ggt_batch2_48_icons_cutouts_bible.jpg"),
    cols=8, cw=260, ch=260
)
