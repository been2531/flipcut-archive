"""globe_flip/core/hud.py
HUD & Graphic elements: Odometer numbers, frosted glassmorphism cards,
hero portrait medallions, and pulsing subscribe CTA buttons.
"""
from __future__ import annotations
import math
import os
from typing import Tuple, Optional
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_DIR = "/workspace/globe_flip/assets"
_FONTS = {}

def get_font(name: str = "Inter", size: int = 36, weight: int = 700) -> ImageFont.FreeTypeFont:
    key = (name, size, weight)
    if key not in _FONTS:
        fn = "JetBrainsMono.ttf" if "mono" in name.lower() else "Inter.ttf"
        path = os.path.join(FONT_DIR, fn)
        _FONTS[key] = ImageFont.truetype(path, size)
    return _FONTS[key]

def draw_text(frame: np.ndarray, text: str, xy: Tuple[float, float], size: int = 36,
              color=(1.0, 1.0, 1.0), anchor: str = "lm", font_name: str = "Inter",
              tracking: float = 0.0, glow_color: Optional[Tuple[float, float, float]] = None):
    """Draws crisp text onto a float32 [0..1] BGR image."""
    h, w = frame.shape[:2]
    pil_img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(pil_img)
    f = get_font(font_name, size)
    
    # Text measurement
    bbox = f.getbbox(text)
    tw = bbox[2] - bbox[0] + tracking * max(0, len(text) - 1)
    th = bbox[3] - bbox[1]
    
    x, y = xy
    if anchor == "mm":
        x -= tw * 0.5
        y -= th * 0.5
    elif anchor == "rm":
        x -= tw
        y -= th * 0.5
    elif anchor == "lm":
        y -= th * 0.5
        
    c_int = tuple(int(c * 255) for c in color)
    draw.text((x, y), text, fill=(*c_int, 255), font=f)
    
    # Overlay onto frame
    arr = np.array(pil_img, dtype=np.float32) / 255.0
    alpha = arr[..., 3:4]
    rgb = arr[..., :3] # RGBA -> BGR/RGB
    frame[:] = frame * (1.0 - alpha) + rgb * alpha
    return tw, th

def draw_odometer(frame: np.ndarray, value: float, xy: Tuple[float, float], size: int = 96,
                  color=(1.0, 1.0, 1.0), unit: str = "km", label: str = "DISTANCE"):
    """Draws a high-impact animated numeric odometer counter."""
    val_str = f"{int(round(value)):,}"
    # Draw label above
    draw_text(frame, label, (xy[0], xy[1] - size * 0.65), size=int(size * 0.28),
              color=(0.4, 0.85, 1.0), font_name="mono")
    # Draw number
    tw, th = draw_text(frame, val_str, xy, size=size, color=color, font_name="mono")
    # Draw unit
    if unit:
        draw_text(frame, unit, (xy[0] + tw + 18, xy[1] + size * 0.1), size=int(size * 0.42),
                  color=(0.7, 0.9, 1.0), font_name="Inter")

def draw_glass_card(frame: np.ndarray, xy: Tuple[int, int], size: Tuple[int, int],
                    radius: int = 24, alpha: float = 0.85, border_color=(0.4, 0.8, 1.0)):
    """Draws a frosted glassmorphism HUD card with subtle rim glow."""
    x, y = xy
    w, h = size
    h_f, w_f = frame.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(w_f, x + w), min(h_f, y + h)
    if x1 <= x0 or y1 <= y0:
        return
        
    # Card background mask
    mask = np.zeros((y1 - y0, x1 - x0), dtype=np.uint8)
    cv2.rectangle(mask, (0, 0), (x1 - x0, y1 - y0), 255, -1)
    
    # Dark frosted glass tint
    region = frame[y0:y1, x0:x1]
    dark_tint = np.array([0.02, 0.05, 0.09], dtype=np.float32)
    m = (mask.astype(np.float32) / 255.0)[..., None] * alpha
    frame[y0:y1, x0:x1] = region * (1.0 - m) + dark_tint * m
    
    # Neon cyan rim
    cv2.rectangle(frame, (x0, y0), (x1, y1), border_color, 2, cv2.LINE_AA)

def draw_hero_medallion(frame: np.ndarray, img_path: str, xy: Tuple[int, int], radius: int = 90,
                        label: str = "", ring_color=(0.95, 0.8, 0.3)):
    """Draws a circular gold/neon framed portrait medal with drop shadow."""
    x, y = xy
    h_f, w_f = frame.shape[:2]
    # Gold rim
    cv2.circle(frame, (x, y), radius, ring_color, 4, cv2.LINE_AA)
    cv2.circle(frame, (x, y), radius + 6, ring_color, 1, cv2.LINE_AA)
    if label:
        draw_text(frame, label, (x, y + radius + 28), size=28, color=(1, 1, 1), anchor="mm")

def draw_subscribe_button(frame: np.ndarray, xy: Tuple[int, int], t: float, alpha: float = 1.0):
    """Draws a modern pulsing 'SUBSCRIBE' pill button."""
    if alpha <= 0.01:
        return
    x, y = xy
    w, h = 420, 92
    x0, y0 = int(x - w / 2), int(y - h / 2)
    pulse = 0.5 + 0.5 * math.sin(t * 3.5)
    
    # Outer glow
    cv2.ellipse(frame, (x, y), (w // 2 + int(6 + 4 * pulse), h // 2 + int(6 + 4 * pulse)),
                0, 0, 360, (0.4, 0.85, 1.0), 2, cv2.LINE_AA)
    # White pill
    cv2.rectangle(frame, (x0, y0), (x0 + w, y0 + h), (0.95, 0.98, 1.0), -1)
    # Text
    draw_text(frame, "SUBSCRIBE", (x - 25, y), size=34, color=(0.04, 0.08, 0.14), anchor="mm")
    # Arrow
    ax = x + 120 + int(4 * math.sin(t * 4.0))
    cv2.line(frame, (ax, y), (ax + 24, y), (0.04, 0.08, 0.14), 4, cv2.LINE_AA)
