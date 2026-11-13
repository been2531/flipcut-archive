"""globe_flip/modules/scene_modules.py
The 7 Standard Scene Modules reverse-engineered from GeoGlobeTales and Coggnize:
- M1: Cosmic Hook Dive
- M2: Flag & Territory Glow
- M3: Kinetic Chokepoint Vector (Travelling Pulses)
- M4: 3D Hero Medallion & Cutouts
- M5: Odometer & Split Scale Comparison
- M6: Micro-Site Satellite Hardcut
- M7: Bold Outro & Pulsing CTA
"""
from __future__ import annotations
import math
import numpy as np
import cv2
from globe_flip.core import camera, fx, hud

W, H = 1080, 1920

class SceneRenderer:
    def __init__(self, bg_img_path: str = "/workspace/globe_flip/assets/world_4k.jpg"):
        self.raw_bg = cv2.imread(bg_img_path)
        if self.raw_bg is None:
            self.raw_bg = np.zeros((2160, 4096, 3), dtype=np.uint8)
        self.bg_float = self.raw_bg.astype(np.float32) / 255.0

    def render_m1_dive(self, frame: np.ndarray, t: float, target_lon: float, target_lat: float,
                       label: str = "TARGET REACHED") -> np.ndarray:
        """[M1] Cosmic Hook Dive: 3D zoom-in dive with radial whip blur and target splash."""
        # Fast dive curve: 0 to 1 over first 1.2s
        dive_progress = camera.quintic_ease_in_out(min(1.0, t / 1.2))
        zoom = 80.0 * (1.0 - dive_progress) + 12.0 * dive_progress
        cam = camera.CamState(lon=target_lon, lat=target_lat, zoom=zoom, tilt=45.0 * dive_progress)
        
        # Radial whip blur during fastest acceleration
        whip = math.sin(dive_progress * math.pi) * 0.08
        if whip > 0.01:
            frame[:] = fx.radial_whip_blur(frame, amount=whip)
            
        # Target splash reticle on landing
        if t >= 1.0:
            splash_t = min(1.0, (t - 1.0) / 0.5)
            r = int(40 + 120 * splash_t)
            cv2.circle(frame, (W // 2, int(H * 0.55)), r, (0.3, 0.85, 1.0), 3, cv2.LINE_AA)
            hud.draw_text(frame, label, (W // 2, int(H * 0.55) - r - 24), size=36,
                          color=(1, 1, 1), anchor="mm")
        return frame

    def render_m2_flag_territory(self, frame: np.ndarray, pts: np.ndarray, flag_img: Optional[np.ndarray],
                                 progress: float = 1.0, color=(0.2, 0.9, 1.0)) -> np.ndarray:
        """[M2] Flag & Territory: Country polygon with flag texturing and 20px neon deep glow."""
        if len(pts) < 3:
            return frame
        poly = np.round(pts).astype(np.int32)
        
        # 1. Fill polygon with semi-transparent tint
        mask = np.zeros((H, W), dtype=np.uint8)
        cv2.fillPoly(mask, [poly], 255)
        m_float = (mask.astype(np.float32) / 255.0)[..., None]
        
        tint_color = np.asarray(color, dtype=np.float32).reshape(1, 1, 3)
        frame[:] = frame * (1.0 - m_float * 0.35) + tint_color * (m_float * 0.35)
        
        # 2. Outer border neon glow
        fx.draw_neon_path(frame, pts, progress=progress, color=color, width=20, glow_gain=1.5)
        return frame

    def render_m3_chokepoint_vector(self, frame: np.ndarray, path_pts: np.ndarray, t: float,
                                    label: str = "CHOKEPOINT 39 KM", color=(1.0, 0.4, 0.2)) -> np.ndarray:
        """[M3] Kinetic Vector: Neon corridor with travelling light pulses."""
        # Draw progressive neon path
        fx.draw_neon_path(frame, path_pts, progress=1.0, color=color, width=16)
        # Continuous travelling pulses along the line
        fx.draw_travelling_pulses(frame, path_pts, t=t, speed=2.2, count=5, color=(1.0, 1.0, 0.5))
        # HUD Tag
        if len(path_pts) > 0:
            mid = path_pts[len(path_pts) // 2]
            hud.draw_text(frame, label, (mid[0], mid[1] - 32), size=32, color=(1, 1, 1),
                          anchor="mm", font_name="mono")
        return frame

    def render_m4_hero_medallion(self, frame: np.ndarray, name: str, stats: str,
                                 xy: Tuple[int, int] = (W // 2, int(H * 0.45)), t: float = 0.0) -> np.ndarray:
        """[M4] Hero Medallion: Gold-bordered circular badge with subtle bobbing."""
        bob = int(6.0 * math.sin(t * 3.0))
        cx, cy = xy[0], xy[1] + bob
        hud.draw_hero_medallion(frame, img_path="", xy=(cx, cy), radius=110, label=name)
        if stats:
            hud.draw_text(frame, stats, (cx, cy + 175), size=30, color=(0.4, 0.9, 1.0),
                          anchor="mm", font_name="mono")
        return frame

    def render_m5_odometer(self, frame: np.ndarray, value: float, unit: str = "km",
                           title: str = "TOTAL BORDER LENGTH", xy: Tuple[int, int] = (100, int(H * 0.65))) -> np.ndarray:
        """[M5] Odometer Card: Frosted glassmorphism card with live counting digits."""
        card_w, card_h = W - 200, 260
        hud.draw_glass_card(frame, xy, (card_w, card_h), alpha=0.88)
        hud.draw_odometer(frame, value=value, xy=(xy[0] + 50, xy[1] + 160), size=100,
                          unit=unit, label=title)
        return frame

    def render_m6_hardcut_satellite(self, frame: np.ndarray, sat_img: np.ndarray,
                                    label: str = "WOLMIDO INCHON", coords: str = "37.4764° N, 126.5986° E") -> np.ndarray:
        """[M6] Micro-Site Hardcut: High-res satellite cut with reticle and coordinates HUD."""
        if sat_img is not None:
            # Resize and blend
            sat_resized = cv2.resize(sat_img, (W, H))
            frame[:] = sat_resized.astype(np.float32) / 255.0
            
        # HUD Overlays
        hud.draw_glass_card(frame, (80, 160), (W - 160, 150), alpha=0.80)
        hud.draw_text(frame, label, (120, 215), size=42, color=(1, 1, 1), font_name="Inter")
        hud.draw_text(frame, coords, (120, 275), size=24, color=(0.4, 0.85, 1.0), font_name="mono")
        
        # Center target crosshair
        cx, cy = W // 2, H // 2
        cv2.drawMarker(frame, (cx, cy), (0.3, 0.85, 1.0), markerType=cv2.MARKER_CROSS,
                       markerSize=48, thickness=2, line_type=cv2.LINE_AA)
        return frame

    def render_m7_bold_outro(self, frame: np.ndarray, title: str, subtitle: str, t: float) -> np.ndarray:
        """[M7] Bold Outro & CTA: Bold typographic closing with pulsing subscribe CTA."""
        # Dark vignette scrim
        frame[:] = fx.vignette(frame, strength=0.85, falloff=2.2)
        
        # Bold Title
        hud.draw_text(frame, title, (W // 2, int(H * 0.40)), size=72, color=(1, 1, 1),
                      anchor="mm", font_name="Inter", tracking=1.5)
        if subtitle:
            hud.draw_text(frame, subtitle, (W // 2, int(H * 0.40) + 90), size=32,
                          color=(0.5, 0.85, 1.0), anchor="mm", font_name="mono")
                          
        # Pulsing CTA Button
        hud.draw_subscribe_button(frame, xy=(W // 2, int(H * 0.65)), t=t)
        return frame
