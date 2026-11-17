"""svg_art.py — High-Detail Multi-Layer Editorial SVG + Skia Vector Artwork Library (2026-10-26).
Renders rich multi-stop gradient SVG geometry via `skia.SVGDOM` at 2x supersampling + crisp Skia typography,
die-cut white sticker outlines, and soft contact shadows — with ZERO dark rectangular/circular background panels!
"""
import math, numpy as np, skia
from scipy import ndimage as _nd
import props as PR, ggt_kit as K

_CACHE = {}

def _font(fam="Fredoka", wght=700, sz=32):
    f = skia.Font(K._tf(fam, wght), float(sz))
    f.setSubpixel(True)
    return f

def _st(c, a_, wd, bl=0, cap=skia.Paint.kRound_Cap):
    q = PR.P(c, a_, stroke=wd, blur=bl) if bl else PR.P(c, a_, stroke=wd)
    q.setStrokeCap(cap)
    q.setStrokeJoin(skia.Paint.kRound_Join)
    return q

def _cstr(cv, txt, cx, y, fnt, col, al=1.0, outline_col=None, outline_w=0.0, shadow=False):
    tw = fnt.measureText(str(txt))
    x0 = float(cx - tw / 2)
    y0 = float(y)
    if shadow:
        cv.drawString(str(txt), x0 + 2.5, y0 + 3.5, fnt, PR.P((0, 0, 0), 0.65 * al, blur=5))
    if outline_col and outline_w > 0:
        cv.drawString(str(txt), x0, y0, fnt, _st(outline_col, al, outline_w))
    cv.drawString(str(txt), x0, y0, fnt, PR.P(col, al))

def _render_svg_dom(svg_str, w, h):
    b = svg_str.encode("utf-8")
    st = skia.MemoryStream(b)
    dom = skia.SVGDOM.MakeFromStream(st)
    dom.setContainerSize(skia.Size(float(w), float(h)))
    surf = skia.Surface(int(w), int(h))
    with surf as cv:
        cv.clear(0)
        dom.render(cv)
    return surf.makeImageSnapshot()

def _diecut_sticker(img_2x, target_w, target_h, rim_px=7, shadow_blur=7.0):
    """Takes a 2x supersampled RGBA skia.Image, downscales with Lanczos/area quality, and adds a morphological
    white die-cut sticker border + soft drop shadow (with NO background circle/box!)."""
    arr2 = img_2x.toarray(colorType=skia.kRGBA_8888_ColorType)
    from PIL import Image
    pil_im = Image.fromarray(arr2, "RGBA").resize((int(target_w), int(target_h)), Image.LANCZOS)
    arr = np.asarray(pil_im).astype(np.float32)
    H, W = arr.shape[:2]
    alpha = arr[..., 3] / 255.0
    mask = alpha > 0.08
    if not mask.any():
        return skia.Image.fromarray(arr.astype(np.uint8), colorType=skia.kRGBA_8888_ColorType)

    # Dilate mask for crisp white die-cut sticker rim
    y_g, x_g = np.ogrid[-rim_px:rim_px+1, -rim_px:rim_px+1]
    struct = (x_g * x_g + y_g * y_g) <= rim_px * rim_px
    rim_mask = _nd.binary_dilation(mask, structure=struct)
    rim_alpha = _nd.gaussian_filter(rim_mask.astype(np.float32), 0.85)
    rim_alpha = np.clip(rim_alpha * 1.35, 0.0, 1.0)

    # Soft drop shadow shifted down-right
    sh_raw = _nd.shift(rim_mask.astype(np.float32), shift=(5, 3), order=0)
    sh_alpha = _nd.gaussian_filter(sh_raw, shadow_blur) * 0.62

    # Composite: shadow -> white rim -> foreground artwork
    out = np.zeros((H, W, 4), dtype=np.float32)
    # 1. Shadow (black)
    out[..., 3] = sh_alpha
    # 2. White rim over shadow
    a_r = rim_alpha
    a_s = out[..., 3] * (1.0 - a_r)
    a_tot = a_r + a_s
    for c in range(3):
        out[..., c] = (255.0 * a_r) / np.maximum(a_tot, 1e-5)
    out[..., 3] = a_tot
    # 3. Foreground over rim
    a_f = alpha
    a_bg = out[..., 3] * (1.0 - a_f)
    a_final = a_f + a_bg
    for c in range(3):
        out[..., c] = (arr[..., c] * a_f + out[..., c] * a_bg) / np.maximum(a_final, 1e-5)
    out[..., 3] = a_final * 255.0
    return skia.Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8), colorType=skia.kRGBA_8888_ColorType)

def draw_img(cv, im, cx, cy, scale=1.0, rot_deg=0.0, al=1.0):
    if im is None or al <= 0.01 or scale <= 0.01:
        return
    import sys as _sys
    _cs = _sys.modules.get("ggt_cinema_skills")
    if _cs is not None and hasattr(_cs, "_QC_BOXES"):
        _hw, _hh = 0.5 * im.width() * float(scale), 0.5 * im.height() * float(scale)
        _m_cv = cv.getTotalMatrix()
        _inv_sc = 1080.0 / max(1.0, float(cv.getBaseLayerSize().width()))
        _r_loc = skia.Rect.MakeXYWH(float(cx - _hw), float(cy - _hh), float(2.0 * _hw), float(2.0 * _hh))
        _r_scr = _m_cv.mapRect(_r_loc)
        _sx0, _sy0, _sx1, _sy1 = float(_r_scr.left() * _inv_sc), float(_r_scr.top() * _inv_sc), float(_r_scr.right() * _inv_sc), float(_r_scr.bottom() * _inv_sc)
        _cs._QC_BOXES.append(("img", _sx0, _sy0, _sx1, _sy1))
        if getattr(_cs, "_QC_CUR_T", None) is not None:
            _cs._QC_TIMED_BOXES.append((float(_cs._QC_CUR_T), int(getattr(_cs, "_QC_CUR_IDX", -1)), float(al), "img", _sx0, _sy0, _sx1, _sy1))
    cv.save()
    cv.translate(float(cx), float(cy))
    if abs(rot_deg) > 0.01:
        cv.rotate(float(rot_deg))
    cv.scale(float(scale), float(scale))
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(float(max(0.0, min(1.0, al))))
    samp = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
    cv.drawImage(im, float(-im.width() / 2), float(-im.height() / 2), samp, p)
    cv.restore()

def draw_map_callout(cv, tx, ty, lx, ly, txt, col=(255, 214, 40), sz=32, bend=0.24, al=1.0):
    """Organic GeoGlobeTales map callout: bold outlined text floating directly on the map (NO pill box!) +
    a curved white pointer arrow with drop shadow pointing to `(tx, ty)`."""
    if al <= 0.01 or not txt:
        return
    f = _font("Fredoka", 700, sz)
    _cstr(cv, txt, lx, ly, f, col, al=al, outline_col=(14, 18, 26), outline_w=9.0, shadow=True)
    # Curved arrow from label edge toward target (tx, ty)
    dx, dy = tx - lx, ty - ly
    dist = math.hypot(dx, dy)
    if dist < 28:
        return
    ux, uy = dx / dist, dy / dist
    nx, ny = -uy, ux
    sx, sy = lx + ux * 28, ly + uy * 18
    ex, ey = tx - ux * 14, ty - uy * 14
    mx, my = (sx + ex) * 0.5 + nx * dist * bend, (sy + ey) * 0.5 + ny * dist * bend
    pa = skia.Path()
    pa.moveTo(float(sx), float(sy))
    pa.quadTo(float(mx), float(my), float(ex), float(ey))
    cv.drawPath(pa, _st((0, 0, 0), 0.55 * al, 8.5, 4))
    cv.drawPath(pa, _st((255, 255, 255), 0.96 * al, 4.2))
    # Arrowhead at (ex, ey)
    ang = math.atan2(ey - my, ex - mx)
    ah = 14.0
    p_head = skia.Path()
    p_head.moveTo(float(ex), float(ey))
    p_head.lineTo(float(ex - ah * math.cos(ang - 0.48)), float(ey - ah * math.sin(ang - 0.48)))
    p_head.lineTo(float(ex - ah * math.cos(ang + 0.48)), float(ey - ah * math.sin(ang + 0.48)))
    p_head.close()
    cv.drawPath(p_head, PR.P((255, 255, 255), 0.98 * al))


# ==============================================================================
# 1. HOODED UNABOMBER COMPOSITE SKETCH / ILLUSTRATION (Zero background circle!)
# ==============================================================================
def hooded_suspect_svg(arrested=False):
    key = ("hooded_suspect", bool(arrested))
    if key in _CACHE:
        return _CACHE[key]
    W_s, H_s = 560, 560
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="560" height="560" viewBox="0 0 280 280">
      <defs>
        <linearGradient id="hoodGrad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#4e5d73"/>
          <stop offset="55%" stop-color="#2b3545"/>
          <stop offset="100%" stop-color="#171d28"/>
        </linearGradient>
        <linearGradient id="hoodInner" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#0d1118"/>
          <stop offset="100%" stop-color="#1e2634"/>
        </linearGradient>
        <linearGradient id="skinGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#c99e7a"/>
          <stop offset="55%" stop-color="#b58560"/>
          <stop offset="100%" stop-color="#7d563c"/>
        </linearGradient>
        <linearGradient id="lensGrad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#ffe066"/>
          <stop offset="35%" stop-color="#d98218"/>
          <stop offset="70%" stop-color="#24160b"/>
          <stop offset="100%" stop-color="#0f141d"/>
        </linearGradient>
      </defs>
      <!-- Shoulders & Heavy Hoodie Torso with Fabric Folds -->
      <path d="M 28 258 C 30 198, 62 172, 92 164 L 188 164 C 218 172, 250 198, 252 258 Z"
            fill="url(#hoodGrad)" stroke="#121722" stroke-width="4.5" stroke-linejoin="round"/>
      <!-- Hoodie Pocket & Seam Folds -->
      <path d="M 65 205 C 78 228, 82 244, 84 256 M 215 205 C 202 228, 198 244, 196 256 M 140 182 L 140 256"
            fill="none" stroke="#18202c" stroke-width="3.8" stroke-linecap="round"/>
      <path d="M 55 186 C 72 204, 102 214, 140 214 C 178 214, 208 204, 225 186"
            fill="none" stroke="#697b96" stroke-width="2.6" stroke-linecap="round" opacity="0.65"/>
      <!-- Outer Pointed Sweatshirt Hood with Realistic Drape & Folds -->
      <path d="M 64 176 C 50 132, 58 64, 96 34 C 118 18, 134 14, 140 14 C 146 14, 162 18, 184 34 C 222 64, 230 132, 216 176 C 194 192, 168 198, 140 198 C 112 198, 86 192, 64 176 Z"
            fill="url(#hoodGrad)" stroke="#121722" stroke-width="4.5" stroke-linejoin="round"/>
      <!-- Hood Fabric Crease Highlights -->
      <path d="M 78 72 C 68 108, 72 146, 86 172 M 202 72 C 212 108, 208 146, 194 172"
            fill="none" stroke="#7588a3" stroke-width="3.0" stroke-linecap="round" opacity="0.6"/>
      <!-- Deep Hood Shadow Cavity -->
      <path d="M 84 166 C 74 126, 80 68, 110 46 C 124 36, 134 34, 140 34 C 146 34, 156 36, 170 46 C 200 68, 206 126, 196 166 C 178 182, 160 188, 140 188 C 120 188, 102 182, 84 166 Z"
            fill="url(#hoodInner)" stroke="#232c3b" stroke-width="2.5"/>
      <!-- Structured Lower Face, Nose Bridge, Mustache & Chin (1987 FBI Sketch Proportions) -->
      <path d="M 96 98 C 96 142, 110 168, 140 174 C 170 168, 184 142, 184 98 C 184 68, 166 52, 140 52 C 114 52, 96 68, 96 98 Z"
            fill="url(#skinGrad)"/>
      <!-- Heavy Upper-Face Shadow under Hood Brow -->
      <path d="M 96 94 C 96 66, 114 50, 140 50 C 166 50, 184 66, 184 94 C 166 84, 114 84, 96 94 Z"
            fill="#141923" opacity="0.72"/>
      <!-- Nose Bridge & Cheek Lines -->
      <path d="M 140 98 L 136 126 C 136 130, 144 130, 146 126 M 116 132 C 122 140, 126 146, 128 152 M 164 132 C 158 140, 154 146, 152 152"
            fill="none" stroke="#5e3d28" stroke-width="2.6" stroke-linecap="round"/>
      <!-- Subtle Mustache & Stern Mouth Line -->
      <path d="M 122 144 Q 140 137 158 144 Q 152 150 140 148 Q 128 150 122 144 Z" fill="#4a3222"/>
      <path d="M 126 153 Q 140 151 154 153" fill="none" stroke="#3b2518" stroke-width="2.8" stroke-linecap="round"/>
      <!-- Iconic Dual-Bridge Aviator Sunglasses (Teardrop Metal Frames + Reflective Glint) -->
      <!-- Left Aviator Lens -->
      <path d="M 95 92 L 133 92 C 136 92, 137 98, 135 108 C 132 120, 121 126, 110 125 C 98 124, 92 114, 93 100 C 93 95, 94 92, 95 92 Z"
            fill="url(#lensGrad)" stroke="#ffd646" stroke-width="3.4"/>
      <!-- Right Aviator Lens -->
      <path d="M 147 92 L 185 92 C 186 92, 187 95, 187 100 C 188 114, 182 124, 170 125 C 159 126, 148 120, 145 108 C 143 98, 144 92, 147 92 Z"
            fill="url(#lensGrad)" stroke="#ffd646" stroke-width="3.4"/>
      <!-- Double Metal Nose Bridge -->
      <line x1="132" y1="93" x2="148" y2="93" stroke="#ffd646" stroke-width="3.2"/>
      <line x1="134" y1="100" x2="146" y2="100" stroke="#ffd646" stroke-width="2.6"/>
      <!-- Crisp White Diagonal Lens Reflections -->
      <line x1="102" y1="98" x2="116" y2="116" stroke="#ffffff" stroke-width="3.8" stroke-linecap="round" opacity="0.9"/>
      <line x1="112" y1="97" x2="122" y2="110" stroke="#ffffff" stroke-width="2.2" stroke-linecap="round" opacity="0.75"/>
      <line x1="154" y1="98" x2="168" y2="116" stroke="#ffffff" stroke-width="3.8" stroke-linecap="round" opacity="0.9"/>
      <line x1="164" y1="97" x2="174" y2="110" stroke="#ffffff" stroke-width="2.2" stroke-linecap="round" opacity="0.75"/>
      <!-- White Hoodie Drawstrings with Metal Tips -->
      <path d="M 113 178 C 111 202, 110 222, 112 242" fill="none" stroke="#f0f4fa" stroke-width="5.5" stroke-linecap="round"/>
      <path d="M 167 178 C 169 202, 170 222, 168 242" fill="none" stroke="#f0f4fa" stroke-width="5.5" stroke-linecap="round"/>
      <rect x="109" y="238" width="6" height="11" rx="2" fill="#d9a738"/>
      <rect x="165" y="238" width="6" height="11" rx="2" fill="#d9a738"/>
    </svg>"""
    raw = _render_svg_dom(svg, W_s, H_s)
    surf = skia.Surface(W_s, H_s)
    with surf as cv:
        cv.drawImage(raw, 0, 0)
        if arrested:
            # Bold crimson diagonal 'CAPTURED' bars across the figure
            # Bold tilted crimson rubber stamp across captured suspect: ARRESTED
            cv.save()
            cv.translate(280, 360)
            cv.rotate(-14)
            rc_s = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-205, -48, 410, 96), 14, 14)
            cv.drawRRect(rc_s, PR.P((215, 28, 34), 0.94))
            cv.drawRRect(rc_s, _st((255, 255, 255), 0.98, 8.0))
            _cstr(cv, "ARRESTED", 0, 22, _font("Fredoka", 700, 64), (255, 255, 255))
            cv.restore()
    st_im = _diecut_sticker(surf.makeImageSnapshot(), 260, 260, rim_px=8)
    _CACHE[key] = st_im
    return st_im


# ==============================================================================
# 2. DETAILED TOP-DOWN / 3/4 POLICE INTERCEPTOR CRUISER SVG
# ==============================================================================
def police_cruiser_svg(is_red=True):
    key = ("police_cruiser", bool(is_red))
    if key in _CACHE:
        return _CACHE[key]
    l_top = "#ff2430" if is_red else "#1e90ff"
    l_bot = "#1e90ff" if is_red else "#ff2430"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="260" height="160" viewBox="0 0 260 160">
      <defs>
        <linearGradient id="bodyNavy" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#101829"/>
          <stop offset="50%" stop-color="#1e2b45"/>
          <stop offset="100%" stop-color="#121c30"/>
        </linearGradient>
        <linearGradient id="glassGrad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#7fd4ff"/>
          <stop offset="50%" stop-color="#2b6ca3"/>
          <stop offset="100%" stop-color="#143252"/>
        </linearGradient>
      </defs>
      <!-- Wheels / Tires -->
      <rect x="46" y="18" width="38" height="14" rx="5" fill="#111318"/>
      <rect x="174" y="18" width="38" height="14" rx="5" fill="#111318"/>
      <rect x="46" y="128" width="38" height="14" rx="5" fill="#111318"/>
      <rect x="174" y="128" width="38" height="14" rx="5" fill="#111318"/>
      <!-- Main Interceptor Chassis (+X is Front) -->
      <path d="M 26 42 C 26 30, 38 24, 56 24 L 198 24 C 222 24, 238 36, 240 54 L 240 106 C 238 124, 222 136, 198 136 L 56 136 C 38 136, 26 130, 26 118 Z"
            fill="url(#bodyNavy)" stroke="#0b101b" stroke-width="3.5"/>
      <!-- Front Push Bumper / Bullbar -->
      <path d="M 240 46 L 248 46 L 248 114 L 240 114" fill="none" stroke="#2c384e" stroke-width="5" stroke-linejoin="round"/>
      <!-- Classic White Police Doors & Roof Cabin Section -->
      <rect x="82" y="27" width="88" height="106" rx="8" fill="#f3f6fb" stroke="#d0d8e6" stroke-width="2"/>
      <!-- Hood Contour Lines -->
      <line x1="176" y1="42" x2="230" y2="48" stroke="#3a4c6e" stroke-width="2.5" stroke-linecap="round"/>
      <line x1="176" y1="118" x2="230" y2="112" stroke="#3a4c6e" stroke-width="2.5" stroke-linecap="round"/>
      <!-- Front Windshield & Rear Window -->
      <path d="M 152 36 L 182 42 L 182 118 L 152 124 Z" fill="url(#glassGrad)" stroke="#101829" stroke-width="2.5"/>
      <path d="M 62 42 L 86 37 L 86 123 L 62 118 Z" fill="url(#glassGrad)" stroke="#101829" stroke-width="2.5"/>
      <!-- Side Mirrors -->
      <path d="M 166 24 L 172 12 L 180 14 L 176 24 Z" fill="#1e2b45"/>
      <path d="M 166 136 L 172 148 L 180 146 L 176 136 Z" fill="#1e2b45"/>
      <!-- Roof Emergency Lightbar (Red & Blue LED Pods) -->
      <rect x="114" y="34" width="24" height="92" rx="6" fill="#1c222e" stroke="#ffffff" stroke-width="2"/>
      <rect x="117" y="37" width="18" height="42" rx="4" fill="{l_top}"/>
      <rect x="117" y="81" width="18" height="42" rx="4" fill="{l_bot}"/>
      <!-- Bright Headlights -->
      <ellipse cx="236" cy="40" rx="5" ry="9" fill="#fff8c4"/>
      <ellipse cx="236" cy="120" rx="5" ry="9" fill="#fff8c4"/>
      <!-- Red Taillights -->
      <rect x="24" y="34" width="5" height="18" rx="2" fill="#ff2a2a"/>
      <rect x="24" y="108" width="5" height="18" rx="2" fill="#ff2a2a"/>
    </svg>"""
    raw = _render_svg_dom(svg, 260, 160)
    st_im = _diecut_sticker(raw, 112, 70, rim_px=5, shadow_blur=4.5)
    _CACHE[key] = st_im
    return st_im


# ==============================================================================
# 3. WIRED WOODEN PARCEL BOMB SVG (Hand-crafted wood box + twine + dynamite + LED)
# ==============================================================================
def parcel_bomb_svg():
    key = "parcel_bomb"
    if key in _CACHE:
        return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="560" height="380" viewBox="0 0 280 190">
      <defs>
        <linearGradient id="woodTop" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#d89b5a"/>
          <stop offset="50%" stop-color="#b57638"/>
          <stop offset="100%" stop-color="#8a5220"/>
        </linearGradient>
        <linearGradient id="woodSide" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#8c5422"/>
          <stop offset="100%" stop-color="#593210"/>
        </linearGradient>
        <linearGradient id="dynRed" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#ff4d4d"/>
          <stop offset="45%" stop-color="#d92121"/>
          <stop offset="100%" stop-color="#850d0d"/>
        </linearGradient>
      </defs>
      <!-- 3D Isometric Hand-Carved Wooden Parcel Box -->
      <rect x="22" y="28" width="236" height="126" rx="12" fill="url(#woodTop)" stroke="#4f2c0d" stroke-width="4"/>
      <path d="M 26 142 L 254 142 L 246 168 L 34 168 Z" fill="url(#woodSide)" stroke="#4f2c0d" stroke-width="3.5"/>
      <!-- Wood Plank Seams & Grain Lines -->
      <line x1="26" y1="68" x2="254" y2="68" stroke="#6e3e14" stroke-width="2.5"/>
      <line x1="26" y1="112" x2="254" y2="112" stroke="#6e3e14" stroke-width="2.5"/>
      <!-- Crossed Hemp Twine Cord -->
      <line x1="82" y1="26" x2="82" y2="168" stroke="#e6cfa3" stroke-width="6"/>
      <line x1="198" y1="26" x2="198" y2="168" stroke="#e6cfa3" stroke-width="6"/>
      <!-- Three Strapped Red Dynamite Cylinders on Top -->
      <rect x="44" y="42" width="192" height="24" rx="10" fill="url(#dynRed)" stroke="#5c0808" stroke-width="2.2"/>
      <rect x="44" y="74" width="192" height="24" rx="10" fill="url(#dynRed)" stroke="#5c0808" stroke-width="2.2"/>
      <rect x="44" y="106" width="192" height="24" rx="10" fill="url(#dynRed)" stroke="#5c0808" stroke-width="2.2"/>
      <!-- Black Electrical Tape Straps -->
      <rect x="74" y="38" width="16" height="96" rx="3" fill="#181c24"/>
      <rect x="190" y="38" width="16" height="96" rx="3" fill="#181c24"/>
      <!-- Coiled Copper Detonator Wires -->
      <path d="M 196 55 C 225 42, 238 68, 212 86 C 238 96, 226 124, 196 118" fill="none" stroke="#ffcc33" stroke-width="4" stroke-linecap="round"/>
      <path d="M 84 55 C 55 42, 42 68, 68 86 C 42 96, 54 124, 84 118" fill="none" stroke="#4da6ff" stroke-width="3.8" stroke-linecap="round"/>
      <!-- Central Digital Detonator Module -->
      <rect x="92" y="54" width="96" height="64" rx="10" fill="#10151e" stroke="#ffd646" stroke-width="3.5"/>
    </svg>"""
    raw = _render_svg_dom(svg, 560, 380)
    surf = skia.Surface(560, 380)
    with surf as cv:
        cv.drawImage(raw, 0, 0)
        f_tm = _font("Fredoka", 700, 56)
        _cstr(cv, "00:01", 280, 192, f_tm, (255, 52, 52))
    st_im = _diecut_sticker(surf.makeImageSnapshot(), 265, 180, rim_px=7)
    _CACHE[key] = st_im
    return st_im


# ==============================================================================
# 4. POSTAL CANCELLATION STAMP + AIRMAIL ENVELOPE SVG (NO Black Circle!)
# ==============================================================================
def postmark_envelope_svg(city_txt, zip_txt):
    key = ("postmark_env", city_txt, zip_txt)
    if key in _CACHE:
        return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="520" height="360" viewBox="0 0 260 180">
      <defs>
        <linearGradient id="paperEnv" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#fffdf7"/>
          <stop offset="100%" stop-color="#e8dec8"/>
        </linearGradient>
      </defs>
      <!-- Crisp Cream Airmail Parcel Envelope with Red/Blue Chevron Border -->
      <g transform="translate(130,92) rotate(-5) translate(-115,-72)">
        <rect x="0" y="0" width="230" height="144" rx="10" fill="url(#paperEnv)" stroke="#2b3a55" stroke-width="3.5"/>
        <!-- Red & Blue AirmailPar Avion Stripes along edges -->
        <rect x="10" y="6" width="28" height="8" rx="2" fill="#e02828"/>
        <rect x="48" y="6" width="28" height="8" rx="2" fill="#1e4fa3"/>
        <rect x="86" y="6" width="28" height="8" rx="2" fill="#e02828"/>
        <rect x="124" y="6" width="28" height="8" rx="2" fill="#1e4fa3"/>
        <rect x="162" y="6" width="28" height="8" rx="2" fill="#e02828"/>
        <rect x="10" y="130" width="28" height="8" rx="2" fill="#1e4fa3"/>
        <rect x="48" y="130" width="28" height="8" rx="2" fill="#e02828"/>
        <rect x="86" y="130" width="28" height="8" rx="2" fill="#1e4fa3"/>
        <rect x="124" y="130" width="28" height="8" rx="2" fill="#e02828"/>
        <rect x="162" y="130" width="28" height="8" rx="2" fill="#1e4fa3"/>
        <!-- Postage Stamp in Top-Right Corner -->
        <rect x="182" y="22" width="34" height="40" rx="3" fill="#2055a5" stroke="#ffffff" stroke-width="2.5"/>
        <!-- Crimson USPS Double-Ring Cancellation Stamp + Wavy Killer Bars -->
        <circle cx="82" cy="74" r="46" fill="none" stroke="#d91e26" stroke-width="4.5"/>
        <circle cx="82" cy="74" r="38" fill="none" stroke="#d91e26" stroke-width="2.2" stroke-dasharray="6,4"/>
        <path d="M 132 54 Q 152 46 172 54 T 212 54" fill="none" stroke="#d91e26" stroke-width="4.2" stroke-linecap="round"/>
        <path d="M 132 70 Q 152 62 172 70 T 212 70" fill="none" stroke="#d91e26" stroke-width="4.2" stroke-linecap="round"/>
        <path d="M 132 86 Q 152 78 172 86 T 212 86" fill="none" stroke="#d91e26" stroke-width="4.2" stroke-linecap="round"/>
        <path d="M 132 102 Q 152 94 172 102 T 212 102" fill="none" stroke="#d91e26" stroke-width="4.2" stroke-linecap="round"/>
      </g>
    </svg>"""
    raw = _render_svg_dom(svg, 520, 360)
    surf = skia.Surface(520, 360)
    with surf as cv:
        cv.drawImage(raw, 0, 0)
        cv.save()
        cv.translate(260, 184)
        cv.rotate(-5)
        f1 = _font("Fredoka", 700, 26)
        f2 = _font("Fredoka", 700, 30)
        _cstr(cv, "POSTMARK", -66, -18, f1, (217, 30, 38))
        _cstr(cv, city_txt, -66, 12, f2, (20, 30, 48))
        _cstr(cv, zip_txt, -66, 38, f1, (217, 30, 38))
        cv.restore()
    st_im = _diecut_sticker(surf.makeImageSnapshot(), 250, 172, rim_px=7)
    _CACHE[key] = st_im
    return st_im


# ==============================================================================
# 5. 3D ISOMETRIC TIMBER CABIN SVG (NO Dark Circle Background!)
# ==============================================================================
def cabin_isometric_svg():
    key = "cabin_iso"
    if key in _CACHE:
        return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="480" height="440" viewBox="0 0 240 220">
      <defs>
        <linearGradient id="wallLeft" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#c98849"/>
          <stop offset="100%" stop-color="#8f5824"/>
        </linearGradient>
        <linearGradient id="wallRight" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#965e28"/>
          <stop offset="100%" stop-color="#5e3712"/>
        </linearGradient>
        <linearGradient id="roofLeft" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#6e4726"/>
          <stop offset="100%" stop-color="#3d2512"/>
        </linearGradient>
        <linearGradient id="roofRight" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#4f3219"/>
          <stop offset="100%" stop-color="#29180a"/>
        </linearGradient>
      </defs>
      <!-- Isometric Timber Cabin Walls (3m x 4m Steep-Pitched Lincoln Cabin) -->
      <polygon points="38,148 120,188 120,98 38,58" fill="url(#wallLeft)" stroke="#2b1808" stroke-width="3.5" stroke-linejoin="round"/>
      <polygon points="120,188 202,148 202,58 120,98" fill="url(#wallRight)" stroke="#2b1808" stroke-width="3.5" stroke-linejoin="round"/>
      <!-- Gable Front Triangle -->
      <polygon points="120,98 202,58 161,16" fill="url(#wallRight)" stroke="#2b1808" stroke-width="3.5" stroke-linejoin="round"/>
      <!-- Horizontal Timber Log Plank Lines -->
      <line x1="38" y1="80" x2="120" y2="120" stroke="#523012" stroke-width="2.2"/>
      <line x1="38" y1="104" x2="120" y2="144" stroke="#523012" stroke-width="2.2"/>
      <line x1="38" y1="128" x2="120" y2="168" stroke="#523012" stroke-width="2.2"/>
      <line x1="120" y1="120" x2="202" y2="80" stroke="#3b210b" stroke-width="2.2"/>
      <line x1="120" y1="144" x2="202" y2="104" stroke="#3b210b" stroke-width="2.2"/>
      <line x1="120" y1="168" x2="202" y2="128" stroke="#3b210b" stroke-width="2.2"/>
      <!-- Wooden Door & Small Boarded Window -->
      <polygon points="148,174 176,160 176,112 148,126" fill="#361e0b" stroke="#ffd646" stroke-width="2.2"/>
      <polygon points="64,122 92,136 92,106 64,92" fill="#1c2838" stroke="#ffd646" stroke-width="2.5"/>
      <!-- Steep Pitched Shingle Roof + Stove Pipe Chimney -->
      <polygon points="28,62 120,104 161,16 74,-18" fill="url(#roofLeft)" stroke="#ffd646" stroke-width="3.5" stroke-linejoin="round"/>
      <polygon points="120,104 212,62 161,16" fill="url(#roofRight)" stroke="#ffd646" stroke-width="3.5" stroke-linejoin="round"/>
      <rect x="92" y="14" width="12" height="34" rx="3" fill="#4a5260" stroke="#1c2026" stroke-width="2.5"/>
    </svg>"""
    raw = _render_svg_dom(svg, 480, 440)
    st_im = _diecut_sticker(raw, 210, 192, rim_px=7)
    _CACHE[key] = st_im
    return st_im


# ==============================================================================
# 6. NVIDIA 3 CO-FOUNDERS & NAPKIN 3D GPU DIE BLUEPRINT (Zero Dark Circles!)
# ==============================================================================
def founders_booth_svg():
    key = "founders_booth"
    if key in _CACHE:
        return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="520" height="420" viewBox="0 0 260 210">
      <defs>
        <linearGradient id="jktCenter" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#2e3d30"/>
          <stop offset="100%" stop-color="#141c16"/>
        </linearGradient>
        <linearGradient id="suitSide" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#2b456b"/>
          <stop offset="100%" stop-color="#15243b"/>
        </linearGradient>
        <linearGradient id="boothRed" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#d92626"/>
          <stop offset="50%" stop-color="#ff4747"/>
          <stop offset="100%" stop-color="#b81b1b"/>
        </linearGradient>
      </defs>
      <!-- Left Co-Founder (Chris Malachowsky) -->
      <path d="M 18 158 C 20 112, 42 96, 68 96 C 94 96, 114 112, 116 158 Z" fill="url(#suitSide)" stroke="#50e1ff" stroke-width="3.5"/>
      <circle cx="68" cy="64" r="24" fill="#f0d0b8" stroke="#50e1ff" stroke-width="3.2"/>
      <path d="M 46 56 C 48 38, 88 38, 90 56 C 78 48, 58 48, 46 56 Z" fill="#3a281c"/>
      <!-- Right Co-Founder (Curtis Priem) -->
      <path d="M 144 158 C 146 112, 166 96, 192 96 C 218 96, 240 112, 242 158 Z" fill="url(#suitSide)" stroke="#ffd646" stroke-width="3.5"/>
      <circle cx="192" cy="64" r="24" fill="#f0d0b8" stroke="#ffd646" stroke-width="3.2"/>
      <path d="M 170 56 C 172 38, 212 38, 214 56 C 202 48, 182 48, 170 56 Z" fill="#6b4e35"/>
      <!-- Center Co-Founder (Jensen Huang in Signature Collar Jacket + Glasses) -->
      <path d="M 72 166 C 76 108, 102 88, 130 88 C 158 88, 184 108, 188 166 Z" fill="url(#jktCenter)" stroke="#76eb3c" stroke-width="4.2"/>
      <path d="M 112 90 L 130 124 L 148 90" fill="none" stroke="#76eb3c" stroke-width="3.5" stroke-linejoin="round"/>
      <circle cx="130" cy="52" r="27" fill="#f2d3bc" stroke="#76eb3c" stroke-width="3.6"/>
      <path d="M 103 46 C 104 22, 156 22, 157 46 C 144 34, 116 34, 103 46 Z" fill="#1e2229"/>
      <rect x="111" y="46" width="16" height="11" rx="3" fill="none" stroke="#181c24" stroke-width="3.0"/>
      <rect x="133" y="46" width="16" height="11" rx="3" fill="none" stroke="#181c24" stroke-width="3.0"/>
      <line x1="127" y1="51" x2="133" y2="51" stroke="#181c24" stroke-width="2.8"/>
      <!-- Red Dennys Diner Booth Table Bar -->
      <rect x="14" y="154" width="232" height="40" rx="12" fill="url(#boothRed)" stroke="#ffd646" stroke-width="3.8"/>
    </svg>"""
    raw = _render_svg_dom(svg, 520, 420)
    surf = skia.Surface(520, 420)
    with surf as cv:
        cv.drawImage(raw, 0, 0)
        f = _font("Fredoka", 700, 36)
        _cstr(cv, "BOOTH #1 · 1993", 260, 360, f, (255, 255, 255))
    st_im = _diecut_sticker(surf.makeImageSnapshot(), 250, 202, rim_px=7)
    _CACHE[key] = st_im
    return st_im


def gpu_napkin_svg():
    key = "gpu_napkin"
    if key in _CACHE:
        return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="480" height="420" viewBox="0 0 240 210">
      <defs>
        <linearGradient id="napkinPaper" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#ffffff"/>
          <stop offset="100%" stop-color="#e3eefc"/>
        </linearGradient>
        <linearGradient id="dieEmerald" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#8aff47"/>
          <stop offset="55%" stop-color="#3cba16"/>
          <stop offset="100%" stop-color="#145208"/>
        </linearGradient>
      </defs>
      <!-- Tilted Folded Diner Napkin with Blueprint Sketch -->
      <g transform="translate(120,105) rotate(4) translate(-102,-88)">
        <rect x="0" y="0" width="204" height="176" rx="12" fill="url(#napkinPaper)" stroke="#2b579a" stroke-width="3.5"/>
        <line x1="16" y1="36" x2="188" y2="36" stroke="#b3cce6" stroke-width="2" stroke-dasharray="5,5"/>
        <line x1="16" y1="76" x2="188" y2="76" stroke="#b3cce6" stroke-width="2" stroke-dasharray="5,5"/>
        <line x1="16" y1="116" x2="188" y2="116" stroke="#b3cce6" stroke-width="2" stroke-dasharray="5,5"/>
        <!-- Isometric 3D NV1 GPU Die Package with Gold Pins -->
        <polygon points="102,22 172,58 102,94 32,58" fill="url(#dieEmerald)" stroke="#0f3806" stroke-width="3.2"/>
        <polygon points="32,58 102,94 102,116 32,80" fill="#1e6b0e" stroke="#0f3806" stroke-width="3.0"/>
        <polygon points="102,94 172,58 172,80 102,116" fill="#134708" stroke="#0f3806" stroke-width="3.0"/>
        <!-- Inner Silicon Core Grid -->
        <polygon points="102,38 144,58 102,78 60,58" fill="#102418" stroke="#a6ff66" stroke-width="2.5"/>
        <!-- Gold Contact Pins along Lower Edges -->
        <line x1="46" y1="88" x2="36" y2="98" stroke="#f5b82e" stroke-width="4" stroke-linecap="round"/>
        <line x1="64" y1="97" x2="54" y2="107" stroke="#f5b82e" stroke-width="4" stroke-linecap="round"/>
        <line x1="82" y1="106" x2="72" y2="116" stroke="#f5b82e" stroke-width="4" stroke-linecap="round"/>
        <line x1="158" y1="88" x2="168" y2="98" stroke="#f5b82e" stroke-width="4" stroke-linecap="round"/>
        <line x1="140" y1="97" x2="150" y2="107" stroke="#f5b82e" stroke-width="4" stroke-linecap="round"/>
        <line x1="122" y1="106" x2="132" y2="116" stroke="#f5b82e" stroke-width="4" stroke-linecap="round"/>
        <!-- Gold Seed Stamp Banner -->
        <rect x="20" y="124" width="164" height="38" rx="8" fill="#ffd633" stroke="#182232" stroke-width="2.8"/>
      </g>
    </svg>"""
    raw = _render_svg_dom(svg, 480, 420)
    surf = skia.Surface(480, 420)
    with surf as cv:
        cv.drawImage(raw, 0, 0)
        cv.save()
        cv.translate(240, 210)
        cv.rotate(4)
        f = _font("Fredoka", 700, 36)
        _cstr(cv, "$40,000 SEED", 0, 66, f, (16, 22, 32))
        cv.restore()
    st_im = _diecut_sticker(surf.makeImageSnapshot(), 235, 205, rim_px=7)
    _CACHE[key] = st_im
    return st_im


# ==============================================================================
# 7. AI 1956 VINTAGE TYPEWRITER & 3D KAYA-WOOD GO BOARD (Zero Dark Boxes!)
# ==============================================================================
def typewriter_1956_svg(typed_text='"ARTIFICIAL INTELLIGENCE"'):
    key = ("typewriter_1956", typed_text)
    if key in _CACHE:
        return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="680" height="360" viewBox="0 0 340 180">
      <defs>
        <linearGradient id="creamSheet" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#fffdf5"/>
          <stop offset="100%" stop-color="#e8dec5"/>
        </linearGradient>
        <linearGradient id="rollerDark" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#3c485c"/>
          <stop offset="50%" stop-color="#1e2530"/>
          <stop offset="100%" stop-color="#0f131a"/>
        </linearGradient>
      </defs>
      <!-- Typewriter Platen Roller Knobs -->
      <rect x="8" y="108" width="22" height="32" rx="5" fill="#d9a738" stroke="#18202c" stroke-width="3"/>
      <rect x="310" y="108" width="22" height="32" rx="5" fill="#d9a738" stroke="#18202c" stroke-width="3"/>
      <!-- Typewriter Platen Roller Cylinder -->
      <rect x="24" y="102" width="292" height="44" rx="14" fill="url(#rollerDark)" stroke="#121722" stroke-width="3.5"/>
      <!-- Crisp Cream Proposal Paper Sheet Rising from Roller -->
      <path d="M 38 126 L 38 22 C 38 14, 44 10, 52 10 L 288 10 C 296 10, 302 14, 302 22 L 302 126 Z"
            fill="url(#creamSheet)" stroke="#2b3648" stroke-width="3.5"/>
      <!-- Bright Yellow Highlighter Swipe Across Paper -->
      <rect x="48" y="54" width="244" height="44" rx="8" fill="#ffe02e" stroke="#d9a714" stroke-width="2"/>
      <!-- Vintage Metal Typebar Carriage Guide at Bottom -->
      <path d="M 46 132 L 294 132 L 278 166 L 62 166 Z" fill="#253042" stroke="#50e1ff" stroke-width="3"/>
      <circle cx="95" cy="149" r="9" fill="#e8eef7" stroke="#18202c" stroke-width="2.5"/>
      <circle cx="125" cy="149" r="9" fill="#e8eef7" stroke="#18202c" stroke-width="2.5"/>
      <circle cx="155" cy="149" r="9" fill="#e8eef7" stroke="#18202c" stroke-width="2.5"/>
      <circle cx="185" cy="149" r="9" fill="#e8eef7" stroke="#18202c" stroke-width="2.5"/>
      <circle cx="215" cy="149" r="9" fill="#e8eef7" stroke="#18202c" stroke-width="2.5"/>
      <circle cx="245" cy="149" r="9" fill="#e8eef7" stroke="#18202c" stroke-width="2.5"/>
    </svg>"""
    raw = _render_svg_dom(svg, 680, 360)
    surf = skia.Surface(680, 360)
    with surf as cv:
        cv.drawImage(raw, 0, 0)
        f_hd = _font("Fredoka", 700, 26)
        f_ai = _font("Fredoka", 700, 34)
        _cstr(cv, "1956 DARTMOUTH PROPOSAL", 340, 80, f_hd, (45, 58, 82))
        _cstr(cv, typed_text, 340, 166, f_ai, (14, 18, 26))
    st_im = _diecut_sticker(surf.makeImageSnapshot(), 360, 190, rim_px=7)
    _CACHE[key] = st_im
    return st_im


# ==============================================================================
# 8. ULTRA-DETAILED 300MM SILICON WAFER + EUV LASER DIE ETCHING SVG
# ==============================================================================
def wafer_300mm_svg():
    key = "wafer_300mm"
    if key in _CACHE:
        return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="560" height="560" viewBox="0 0 280 280">
      <defs>
        <linearGradient id="waferBase" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#143258"/>
          <stop offset="28%" stop-color="#1ca8d4"/>
          <stop offset="52%" stop-color="#58e878"/>
          <stop offset="76%" stop-color="#ffd84a"/>
          <stop offset="100%" stop-color="#1e56a0"/>
        </linearGradient>
        <linearGradient id="waferSheen" x1="1" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#ffffff" stop-opacity="0.45"/>
          <stop offset="45%" stop-color="#40e0ff" stop-opacity="0.05"/>
          <stop offset="55%" stop-color="#90ff60" stop-opacity="0.35"/>
          <stop offset="100%" stop-color="#0b182e" stop-opacity="0.55"/>
        </linearGradient>
        <clipPath id="waferClip">
          <circle cx="140" cy="140" r="118"/>
        </clipPath>
      </defs>
      <!-- Outer Metallic Bevel Ring -->
      <circle cx="140" cy="140" r="122" fill="url(#waferBase)" stroke="#88f0ff" stroke-width="4"/>
      <g clip-path="url(#waferClip)">
        <circle cx="140" cy="140" r="118" fill="url(#waferBase)"/>
        <circle cx="140" cy="140" r="118" fill="url(#waferSheen)"/>
        <!-- Fine Photolithography Silicon Die Grid (Vertical & Horizontal Scribe Lanes) -->
        <g stroke="#0e223d" stroke-width="2.0" opacity="0.68">
          <line x1="20" y1="44" x2="260" y2="44"/><line x1="20" y1="68" x2="260" y2="68"/>
          <line x1="20" y1="92" x2="260" y2="92"/><line x1="20" y1="116" x2="260" y2="116"/>
          <line x1="20" y1="140" x2="260" y2="140"/><line x1="20" y1="164" x2="260" y2="164"/>
          <line x1="20" y1="188" x2="260" y2="188"/><line x1="20" y1="212" x2="260" y2="212"/>
          <line x1="20" y1="236" x2="260" y2="236"/>
          <line x1="44" y1="20" x2="44" y2="260"/><line x1="68" y1="20" x2="68" y2="260"/>
          <line x1="92" y1="20" x2="92" y2="260"/><line x1="116" y1="20" x2="116" y2="260"/>
          <line x1="140" y1="20" x2="140" y2="260"/><line x1="164" y1="20" x2="164" y2="260"/>
          <line x1="188" y1="20" x2="188" y2="260"/><line x1="212" y1="20" x2="212" y2="260"/>
          <line x1="236" y1="20" x2="236" y2="260"/>
        </g>
        <!-- Highlighted Golden/Emerald Active GPU Dies -->
        <rect x="94" y="94" width="20" height="20" fill="#ffe042" opacity="0.92"/>
        <rect x="118" y="94" width="20" height="20" fill="#78ff44" opacity="0.90"/>
        <rect x="142" y="118" width="20" height="20" fill="#ffe042" opacity="0.95"/>
        <rect x="166" y="118" width="20" height="20" fill="#50f2ff" opacity="0.92"/>
        <rect x="118" y="142" width="20" height="20" fill="#ffe042" opacity="0.92"/>
        <rect x="94" y="166" width="20" height="20" fill="#78ff44" opacity="0.88"/>
        <rect x="166" y="166" width="20" height="20" fill="#ffe042" opacity="0.92"/>
      </g>
      <!-- Wafer Alignment Notch at Bottom -->
      <polygon points="134,262 140,252 146,262" fill="#101826"/>
    </svg>"""
    raw = _render_svg_dom(svg, 560, 560)
    st_im = _diecut_sticker(raw, 280, 280, rim_px=8)
    _CACHE[key] = st_im
    return st_im


# ==============================================================================
# 9. 3D PERSPECTIVE KAYA-WOOD GO BOARD + GLOSSY STONES + MOVE 37 SVG
# ==============================================================================
def go_board_3d_svg():
    key = "go_board_3d"
    if key in _CACHE:
        return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="580" height="460" viewBox="0 0 290 230">
      <defs>
        <linearGradient id="kayaTop" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#f2c472"/>
          <stop offset="55%" stop-color="#dfa44b"/>
          <stop offset="100%" stop-color="#c4852c"/>
        </linearGradient>
        <linearGradient id="kayaSideL" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#b57822"/>
          <stop offset="100%" stop-color="#875412"/>
        </linearGradient>
        <linearGradient id="kayaSideR" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#875412"/>
          <stop offset="100%" stop-color="#593508"/>
        </linearGradient>
      </defs>
      <!-- 3D Thick Traditional Goban Table Block -->
      <polygon points="145,18 272,82 145,152 18,82" fill="url(#kayaTop)" stroke="#5c3608" stroke-width="3.2" stroke-linejoin="round"/>
      <polygon points="18,82 145,152 145,192 18,118" fill="url(#kayaSideL)" stroke="#5c3608" stroke-width="3.2" stroke-linejoin="round"/>
      <polygon points="145,152 272,82 272,118 145,192" fill="url(#kayaSideR)" stroke="#5c3608" stroke-width="3.2" stroke-linejoin="round"/>
      <!-- Perspective Go Grid Lines on Top Surface -->
      <g stroke="#3d2305" stroke-width="1.8" opacity="0.85">
        <line x1="42" y1="70" x2="169" y2="138"/><line x1="62" y1="60" x2="189" y2="128"/>
        <line x1="82" y1="50" x2="209" y2="118"/><line x1="102" y1="40" x2="229" y2="108"/>
        <line x1="122" y1="30" x2="249" y2="98"/>
        <line x1="121" y1="30" x2="38" y2="74"/><line x1="145" y1="42" x2="62" y2="87"/>
        <line x1="169" y1="54" x2="86" y2="100"/><line x1="193" y1="66" x2="110" y2="113"/>
        <line x1="217" y1="78" x2="134" y2="126"/><line x1="241" y1="90" x2="158" y2="139"/>
      </g>
      <!-- 3D Shaded Black & White Clamshell/Slate Go Stones -->
      <!-- White Stones -->
      <ellipse cx="106" cy="76" rx="11" ry="7.5" fill="#f7f9fc" stroke="#9aa8b8" stroke-width="1.5"/>
      <ellipse cx="132" cy="90" rx="11" ry="7.5" fill="#f7f9fc" stroke="#9aa8b8" stroke-width="1.5"/>
      <ellipse cx="148" cy="68" rx="11" ry="7.5" fill="#f7f9fc" stroke="#9aa8b8" stroke-width="1.5"/>
      <ellipse cx="118" cy="108" rx="11" ry="7.5" fill="#f7f9fc" stroke="#9aa8b8" stroke-width="1.5"/>
      <!-- Black Stones -->
      <ellipse cx="122" cy="62" rx="11" ry="7.5" fill="#161b24" stroke="#4f5d73" stroke-width="1.5"/>
      <ellipse cx="92" cy="92" rx="11" ry="7.5" fill="#161b24" stroke="#4f5d73" stroke-width="1.5"/>
      <ellipse cx="156" cy="104" rx="11" ry="7.5" fill="#161b24" stroke="#4f5d73" stroke-width="1.5"/>
      <ellipse cx="192" cy="94" rx="11" ry="7.5" fill="#161b24" stroke="#4f5d73" stroke-width="1.5"/>
      <!-- Iconic MOVE 37 Black Stone with Glowing Cyan/Gold Shockwave Ring -->
      <ellipse cx="174" cy="80" rx="24" ry="15" fill="none" stroke="#18f2b2" stroke-width="4.0"/>
      <ellipse cx="174" cy="80" rx="13" ry="8.5" fill="#12161f" stroke="#ffd646" stroke-width="3.2"/>
      <circle cx="170" cy="77" r="2.8" fill="#ffffff"/>
    </svg>"""
    raw = _render_svg_dom(svg, 580, 460)
    st_im = _diecut_sticker(raw, 290, 230, rim_px=7)
    _CACHE[key] = st_im
    return st_im


# ==============================================================================
# 10. ISOMETRIC LIQUID-COOLED AI SUPERCLUSTER SERVER TOWER SVG
# ==============================================================================
def server_tower_isometric_svg():
    key = "server_tower_iso"
    if key in _CACHE:
        return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="320" height="440" viewBox="0 0 160 220">
      <defs>
        <linearGradient id="rackFront" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#1e2f4d"/>
          <stop offset="100%" stop-color="#0d1626"/>
        </linearGradient>
        <linearGradient id="rackSide" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#142036"/>
          <stop offset="100%" stop-color="#080e1a"/>
        </linearGradient>
        <linearGradient id="rackTop" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#355280"/>
          <stop offset="100%" stop-color="#1b2c47"/>
        </linearGradient>
      </defs>
      <!-- Isometric 3D Liquid-Cooled Server Rack Cabinet -->
      <polygon points="80,14 142,44 80,74 18,44" fill="url(#rackTop)" stroke="#50e1ff" stroke-width="3.2" stroke-linejoin="round"/>
      <polygon points="18,44 80,74 80,202 18,172" fill="url(#rackFront)" stroke="#50e1ff" stroke-width="3.2" stroke-linejoin="round"/>
      <polygon points="80,74 142,44 142,172 80,202" fill="url(#rackSide)" stroke="#2b6ca3" stroke-width="3.2" stroke-linejoin="round"/>
      <!-- Glowing Cyan & Emerald GPU Compute Blades on Front Face -->
      <g stroke-width="5.5" stroke-linecap="round">
        <line x1="28" y1="66" x2="70" y2="86" stroke="#50f2ff"/>
        <line x1="28" y1="86" x2="70" y2="106" stroke="#76f542"/>
        <line x1="28" y1="106" x2="70" y2="126" stroke="#50f2ff"/>
        <line x1="28" y1="126" x2="70" y2="146" stroke="#ffd646"/>
        <line x1="28" y1="146" x2="70" y2="166" stroke="#50f2ff"/>
        <line x1="28" y1="166" x2="70" y2="186" stroke="#76f542"/>
      </g>
      <!-- Vertical Golden/Cyan Liquid Coolant Manifold Pipes on Side Face -->
      <line x1="98" y1="76" x2="98" y2="184" stroke="#50f2ff" stroke-width="4.0" stroke-linecap="round"/>
      <line x1="118" y1="66" x2="118" y2="174" stroke="#ffd646" stroke-width="4.0" stroke-linecap="round"/>
    </svg>"""
    raw = _render_svg_dom(svg, 320, 440)
    st_im = _diecut_sticker(raw, 136, 188, rim_px=6)
    _CACHE[key] = st_im
    return st_im


# ==============================================================================
# 11. NO POWER & NO RUNNING WATER OFF-GRID SLASH BADGES SVG
# ==============================================================================
def offgrid_badges_svg():
    key = "offgrid_badges"
    if key in _CACHE:
        return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="440" height="220" viewBox="0 0 220 110">
      <defs>
        <linearGradient id="boltGold" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#ffe854"/>
          <stop offset="100%" stop-color="#e69512"/>
        </linearGradient>
        <linearGradient id="dropBlue" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#66e0ff"/>
          <stop offset="100%" stop-color="#1478d4"/>
        </linearGradient>
      </defs>
      <!-- Left Badge: No Electricity (Gold Lightning Bolt + Crimson Prohibition Ring & Slash) -->
      <g transform="translate(58,55)">
        <circle cx="0" cy="0" r="40" fill="#161f2e" stroke="#e6282e" stroke-width="8"/>
        <polygon points="6,-28 -18,4 -2,4 -8,28 18,-4 2,-4" fill="url(#boltGold)" stroke="#121824" stroke-width="2"/>
        <line x1="-28" y1="-28" x2="28" y2="28" stroke="#e6282e" stroke-width="9" stroke-linecap="round"/>
      </g>
      <!-- Right Badge: No Running Water (Cyan Water Droplet + Crimson Prohibition Ring & Slash) -->
      <g transform="translate(162,55)">
        <circle cx="0" cy="0" r="40" fill="#161f2e" stroke="#e6282e" stroke-width="8"/>
        <path d="M 0,-28 C 12,-10 22,2 22,14 C 22,26 12,34 0,34 C -12,34 -22,26 -22,14 C -22,2 -12,-10 0,-28 Z"
              fill="url(#dropBlue)" stroke="#121824" stroke-width="2"/>
        <line x1="-28" y1="-28" x2="28" y2="28" stroke="#e6282e" stroke-width="9" stroke-linecap="round"/>
      </g>
    </svg>"""
    raw = _render_svg_dom(svg, 440, 220)
    st_im = _diecut_sticker(raw, 210, 105, rim_px=6)
    _CACHE[key] = st_im
    return st_im


# ==============================================================================
# 12. INSTITUTIONAL CRESTS & OFFICIAL BRAND LOGO MEDALLIONS (`ai-story` v6)
# ==============================================================================
def dartmouth_crest_svg():
    """Dartmouth College 1769 Forest-Green Heraldic Shield with Lone Pine Tree & Gold Trim."""
    key = "dartmouth_crest"
    if key in _CACHE:
        return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="240" height="260" viewBox="0 0 120 130">
      <defs>
        <linearGradient id="dartGreen" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#0b8a52"/>
          <stop offset="100%" stop-color="#004d2c"/>
        </linearGradient>
      </defs>
      <path d="M 60 8 C 84 8, 106 16, 108 26 C 108 72, 90 102, 60 122 C 30 102, 12 72, 12 26 C 14 16, 36 8, 60 8 Z"
            fill="url(#dartGreen)" stroke="#ffd646" stroke-width="5"/>
      <!-- Open Heraldic Book at Top -->
      <rect x="42" y="22" width="36" height="16" rx="2" fill="#fffdf5" stroke="#18222e" stroke-width="2"/>
      <line x1="60" y1="22" x2="60" y2="38" stroke="#18222e" stroke-width="2"/>
      <!-- Iconic Dartmouth Lone Pine Tree -->
      <polygon points="60,42 36,68 48,68 32,88 88,88 72,68 84,68" fill="#ffffff"/>
      <rect x="55" y="88" width="10" height="14" fill="#ffd646"/>
    </svg>"""
    raw = _render_svg_dom(svg, 240, 260)
    surf = skia.Surface(240, 260)
    with surf as cv:
        cv.drawImage(raw, 0, 0)
        _cstr(cv, "1769", 120, 226, _font("Fredoka", 700, 28), (255, 214, 70))
    st_im = _diecut_sticker(surf.makeImageSnapshot(), 132, 142, rim_px=6)
    _CACHE[key] = st_im
    return st_im


def univ_crest_svg(uni="MIT", frozen=False):
    """Distinct University Emblem Shields for MIT (Cardinal/Grey Dome & Bars), Toronto (Royal Blue Shield & Oak/Crown),
    and Stanford (Cardinal Shield & Block 'S' + Redwood Tree)."""
    key = ("univ_crest", uni, bool(frozen))
    if key in _CACHE:
        return _CACHE[key]
    if uni == "MIT":
        bg1, bg2, rim = "#b81d33", "#6b111e", "#d4d8e0"
        inner = """
          <!-- MIT Great Dome Silhouette + Geometric Monogram Bars -->
          <path d="M 34 46 C 34 26, 86 26, 86 46 Z" fill="#e8ecf2"/>
          <rect x="28" y="46" width="64" height="6" fill="#ffd646"/>
          <!-- Iconic MIT Geometric Bars -->
          <rect x="28" y="58" width="9" height="34" fill="#ffffff"/>
          <rect x="41" y="58" width="9" height="22" fill="#ffffff"/>
          <rect x="54" y="58" width="9" height="34" fill="#ffffff"/>
          <rect x="68" y="58" width="9" height="9" fill="#ffd646"/>
          <rect x="68" y="70" width="9" height="22" fill="#ffffff"/>
          <rect x="81" y="58" width="14" height="9" fill="#ffd646"/>
          <rect x="81" y="70" width="9" height="22" fill="#ffffff"/>
        """
    elif uni == "TORONTO":
        bg1, bg2, rim = "#144b9e", "#092552", "#ffd646"
        inner = """
          <!-- U of Toronto Gold Crown + White Oak Tree + Open Books -->
          <polygon points="42,32 50,20 60,29 70,20 78,32" fill="#ffd646"/>
          <circle cx="60" cy="56" r="18" fill="#ffffff"/>
          <circle cx="48" cy="60" r="13" fill="#ffffff"/>
          <circle cx="72" cy="60" r="13" fill="#ffffff"/>
          <rect x="55" y="70" width="10" height="20" fill="#ffd646"/>
          <rect x="34" y="92" width="20" height="11" rx="2" fill="#fffdf5"/>
          <rect x="66" y="92" width="20" height="11" rx="2" fill="#fffdf5"/>
        """
    else:  # STANFORD
        bg1, bg2, rim = "#9e1b1b", "#590d0d", "#ffd646"
        inner = """
          <!-- Stanford Block 'S' + Palo Alto Redwood Pine Tree -->
          <path d="M 78 40 C 74 30, 44 30, 44 45 C 44 60, 78 56, 78 76 C 78 92, 44 92, 40 78"
                fill="none" stroke="#ffffff" stroke-width="12" stroke-linecap="round"/>
          <polygon points="60,26 43,54 52,54 40,76 80,76 68,54 77,54" fill="#189e4b" stroke="#ffffff" stroke-width="2"/>
          <rect x="56" y="76" width="8" height="18" fill="#d99b4e"/>
        """
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="240" height="260" viewBox="0 0 120 130">
      <defs>
        <linearGradient id="uBg" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="{bg1}"/>
          <stop offset="100%" stop-color="{bg2}"/>
        </linearGradient>
      </defs>
      <path d="M 60 8 C 86 8, 108 16, 110 26 C 110 74, 92 104, 60 122 C 28 104, 10 74, 10 26 C 12 16, 34 8, 60 8 Z"
            fill="url(#uBg)" stroke="{rim}" stroke-width="5.5"/>
      {inner}
    </svg>"""
    raw = _render_svg_dom(svg, 240, 260)
    surf = skia.Surface(240, 260)
    with surf as cv:
        cv.drawImage(raw, 0, 0)
        if frozen:
            cv.drawCircle(120, 130, 104, _st((255, 52, 52), 0.96, 14.0))
            cv.drawLine(48, 58, 192, 202, _st((255, 52, 52), 0.96, 14.0))
    st_im = _diecut_sticker(surf.makeImageSnapshot(), 126, 136, rim_px=6)
    _CACHE[key] = st_im
    return st_im


def deepmind_logo_svg():
    """Iconic Google DeepMind Geometric Cyan/Blue/Indigo Spiral-Gem Emblem Medallion."""
    key = "deepmind_logo"
    if key in _CACHE:
        return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="360" height="360" viewBox="0 0 180 180">
      <defs>
        <linearGradient id="dmDisc" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#0d1b36"/>
          <stop offset="100%" stop-color="#060d1c"/>
        </linearGradient>
        <linearGradient id="dmCyan" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#5ce6ff"/>
          <stop offset="100%" stop-color="#1488e8"/>
        </linearGradient>
        <linearGradient id="dmBlue" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#2b82ff"/>
          <stop offset="100%" stop-color="#1240ab"/>
        </linearGradient>
        <linearGradient id="dmGold" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#ffe259"/>
          <stop offset="100%" stop-color="#ffa751"/>
        </linearGradient>
      </defs>
      <circle cx="90" cy="90" r="78" fill="url(#dmDisc)" stroke="#48d8ff" stroke-width="5.5"/>
      <!-- Google DeepMind Multi-Faceted Geometric Gem / Spiral Star -->
      <polygon points="90,22 134,48 90,74 46,48" fill="url(#dmCyan)" stroke="#ffffff" stroke-width="2"/>
      <polygon points="134,48 152,96 106,108 90,74" fill="url(#dmBlue)" stroke="#ffffff" stroke-width="2"/>
      <polygon points="46,48 90,74 74,108 28,96" fill="#1864c9" stroke="#ffffff" stroke-width="2"/>
      <polygon points="90,74 134,126 90,154 46,126" fill="url(#dmCyan)" stroke="#ffffff" stroke-width="2"/>
      <!-- Glowing Central AI Spark Core -->
      <polygon points="90,48 104,78 134,90 104,102 90,132 76,102 46,90 76,78" fill="url(#dmGold)" stroke="#ffffff" stroke-width="2.2"/>
      <circle cx="90" cy="90" r="10" fill="#ffffff"/>
    </svg>"""
    raw = _render_svg_dom(svg, 360, 360)
    st_im = _diecut_sticker(raw, 182, 182, rim_px=7)
    _CACHE[key] = st_im
    return st_im


def brand_app_logo_svg(brand="OPENAI"):
    """Official-Style High-Contrast App Logo Medallions for Beat 5:
    - 'NETFLIX': Glossy dark-slate tile with the iconic 3D red Netflix 'N' ribbon.
    - 'INSTAGRAM': Iconic sunset-gradient camera icon with white lens & viewfinder dot.
    - 'OPENAI': Official emerald-teal (#10A37F) tile with the 6-fold interwoven white OpenAI floral knot!"""
    key = ("brand_app_logo", brand)
    if key in _CACHE:
        return _CACHE[key]
    if brand == "NETFLIX":
        svg = """<svg xmlns="http://www.w3.org/2000/svg" width="220" height="220" viewBox="0 0 110 110">
          <rect x="10" y="10" width="90" height="90" rx="22" fill="#141414" stroke="#ff3842" stroke-width="4"/>
          <!-- Left & Right Vertical Red Pillars -->
          <rect x="28" y="24" width="16" height="62" fill="#b80710"/>
          <rect x="66" y="24" width="16" height="62" fill="#b80710"/>
          <!-- Iconic Diagonal Bright Red 'N' Ribbon with Drop Shadow -->
          <polygon points="28,24 44,24 82,86 66,86" fill="#e50914"/>
        </svg>"""
    elif brand == "INSTAGRAM":
        svg = """<svg xmlns="http://www.w3.org/2000/svg" width="220" height="220" viewBox="0 0 110 110">
          <defs>
            <radialGradient id="igGrad" cx="30%" cy="100%" r="110%">
              <stop offset="0%" stop-color="#ffd854"/>
              <stop offset="28%" stop-color="#ff543e"/>
              <stop offset="58%" stop-color="#dd2a7b"/>
              <stop offset="92%" stop-color="#515bd4"/>
            </radialGradient>
          </defs>
          <rect x="10" y="10" width="90" height="90" rx="22" fill="url(#igGrad)"/>
          <rect x="24" y="24" width="62" height="62" rx="16" fill="none" stroke="#ffffff" stroke-width="6.5"/>
          <circle cx="55" cy="55" r="15" fill="none" stroke="#ffffff" stroke-width="6.5"/>
          <circle cx="73" cy="37" r="4.5" fill="#ffffff"/>
        </svg>"""
    else:  # OPENAI / CHATGPT
        svg = """<svg xmlns="http://www.w3.org/2000/svg" width="220" height="220" viewBox="0 0 110 110">
          <defs>
            <linearGradient id="oaiGrn" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stop-color="#19c393"/>
              <stop offset="100%" stop-color="#0b7a5b"/>
            </linearGradient>
          </defs>
          <rect x="10" y="10" width="90" height="90" rx="22" fill="url(#oaiGrn)" stroke="#8affd8" stroke-width="4"/>
          <!-- 6-Fold Interwoven White OpenAI Floral Knot -->
          <g transform="translate(55,55)" fill="none" stroke="#ffffff" stroke-width="6.2" stroke-linecap="round">
            <path d="M 0,-12 C 14,-26 30,-10 18,8 L -6,22" transform="rotate(0)"/>
            <path d="M 0,-12 C 14,-26 30,-10 18,8 L -6,22" transform="rotate(60)"/>
            <path d="M 0,-12 C 14,-26 30,-10 18,8 L -6,22" transform="rotate(120)"/>
            <path d="M 0,-12 C 14,-26 30,-10 18,8 L -6,22" transform="rotate(180)"/>
            <path d="M 0,-12 C 14,-26 30,-10 18,8 L -6,22" transform="rotate(240)"/>
            <path d="M 0,-12 C 14,-26 30,-10 18,8 L -6,22" transform="rotate(300)"/>
          </g>
        </svg>"""
    raw = _render_svg_dom(svg, 220, 220)
    st_im = _diecut_sticker(raw, 96, 96, rim_px=5)
    _CACHE[key] = st_im
    return st_im


def oracle_logo_svg():
    """Crisp Oracle / Stargate Partner Crimson Emblem Badge for Beat 6 (Abilene, Texas)."""
    key = "oracle_logo"
    if key in _CACHE:
        return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="220" height="220" viewBox="0 0 110 110">
      <rect x="10" y="10" width="90" height="90" rx="22" fill="#c71c22" stroke="#ffd646" stroke-width="4"/>
      <rect x="24" y="37" width="62" height="36" rx="18" fill="none" stroke="#ffffff" stroke-width="8"/>
    </svg>"""
    raw = _render_svg_dom(svg, 220, 220)
    st_im = _diecut_sticker(raw, 96, 96, rim_px=5)
    _CACHE[key] = st_im
    return st_im


def nvidia_logo_svg():
    """Official-Style NVIDIA Neon-Green Eye / Swirl Emblem Badge with White Die-Cut Sticker Border."""
    key = "nvidia_logo"
    if key in _CACHE:
        return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="320" height="320" viewBox="0 0 160 160">
      <defs>
        <linearGradient id="nvGrn" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#88ff2b"/>
          <stop offset="100%" stop-color="#58b800"/>
        </linearGradient>
      </defs>
      <rect x="14" y="14" width="132" height="132" rx="28" fill="#121820" stroke="#76b900" stroke-width="5.5"/>
      <!-- Iconic NVIDIA Green Eye Swirl -->
      <path d="M 28 80 C 48 44, 92 40, 130 68 C 106 104, 62 112, 28 80 Z"
            fill="none" stroke="url(#nvGrn)" stroke-width="11" stroke-linejoin="round"/>
      <path d="M 48 80 C 64 58, 94 58, 112 76 C 94 94, 66 94, 48 80 Z"
            fill="url(#nvGrn)"/>
      <circle cx="80" cy="78" r="11" fill="#121820"/>
      <path d="M 36 102 C 64 122, 104 118, 132 92" fill="none" stroke="#ffffff" stroke-width="6.5" stroke-linecap="round"/>
    </svg>"""
    raw = _render_svg_dom(svg, 320, 320)
    st_im = _diecut_sticker(raw, 168, 168, rim_px=7)
    _CACHE[key] = st_im
    return st_im


def kslv_nuri_svg():
    """High-craft 3D KSLV-II Nuri Launch Vehicle cutout + Korean Taegukgi & KARI badge."""
    key = ("kslv_nuri_v1",)
    if key in _CACHE: return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="280" height="320" viewBox="0 0 280 320">
      <defs>
        <linearGradient id="nrBody" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#e2e8f0"/><stop offset="45%" stop-color="#ffffff"/><stop offset="100%" stop-color="#94a3b8"/>
        </linearGradient>
        <linearGradient id="nrPlume" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#ffffff"/><stop offset="35%" stop-color="#fde047"/><stop offset="75%" stop-color="#f97316"/><stop offset="100%" stop-color="#ef4444" stop-opacity="0"/>
        </linearGradient>
      </defs>
      <g transform="translate(140,155) rotate(-18)">
        <!-- Exhaust plume -->
        <polygon points="-24,78 24,78 44,148 0,165 -44,148" fill="url(#nrPlume)"/>
        <polygon points="-14,78 14,78 22,128 0,142 -22,128" fill="#fef08a"/>
        <!-- Fins & nozzles -->
        <polygon points="-24,48 -42,76 -22,76" fill="#dc2626" stroke="#ffffff" stroke-width="2"/>
        <polygon points="24,48 42,76 22,76" fill="#b91c1c" stroke="#ffffff" stroke-width="2"/>
        <rect x="-20" y="72" width="12" height="10" rx="2" fill="#334155"/>
        <rect x="-6" y="72" width="12" height="10" rx="2" fill="#334155"/>
        <rect x="8" y="72" width="12" height="10" rx="2" fill="#334155"/>
        <!-- Rocket fuselage -->
        <rect x="-24" y="-62" width="48" height="136" rx="4" fill="url(#nrBody)" stroke="#1e293b" stroke-width="3.5"/>
        <!-- Nose cone fairing -->
        <path d="M -24 -62 Q -24 -112 0 -132 Q 24 -112 24 -62 Z" fill="url(#nrBody)" stroke="#1e293b" stroke-width="3.5"/>
        <!-- Stage separation bands -->
        <rect x="-24" y="-22" width="48" height="8" fill="#1e293b"/>
        <rect x="-24" y="28" width="48" height="9" fill="#dc2626"/>
        <!-- Taegukgi disc on fuselage -->
        <circle cx="0" cy="-42" r="10" fill="#ef4444"/>
        <path d="M -10 -42 A 10 10 0 0 0 10 -42 A 5 5 0 0 0 0 -42 A 5 5 0 0 1 -10 -42 Z" fill="#2563eb"/>
        <text x="0" y="12" text-anchor="middle" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="13" fill="#0f172a">NURI</text>
      </g>
    </svg>"""
    _CACHE[key] = _render_svg_dom(svg, 280, 320)
    return _CACHE[key]


def seawall_sluice_svg():
    """High-craft 3D Saemangeum Seawall & Sluice Gate cross-section cutout (`33.9 KM · 36m TALL`)."""
    key = ("seawall_sluice_v1",)
    if key in _CACHE: return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="320" height="230" viewBox="0 0 320 230">
      <rect x="10" y="12" width="300" height="206" rx="22" fill="#0f172a" stroke="#facc15" stroke-width="6"/>
      <!-- Open Yellow Sea (left) vs Reclaimed Land/Lake (right) -->
      <path d="M 18 118 Q 55 104 95 118 L 95 198 L 18 198 Z" fill="#0284c7"/>
      <path d="M 215 135 L 302 135 L 302 198 L 215 198 Z" fill="#16a34a"/>
      <!-- 36m Rockfill Seawall Trapezoid -->
      <polygon points="72,198 118,68 202,68 248,198" fill="#64748b" stroke="#f8fafc" stroke-width="4"/>
      <!-- 4-lane highway on crest -->
      <rect x="116" y="58" width="88" height="14" rx="4" fill="#1e293b" stroke="#facc15" stroke-width="2.5"/>
      <line x1="126" y1="65" x2="194" y2="65" stroke="#facc15" stroke-width="2.5" stroke-dasharray="8,6"/>
      <!-- Sluice gate tower -->
      <rect x="142" y="28" width="36" height="32" rx="4" fill="#e2e8f0" stroke="#1e293b" stroke-width="3"/>
      <rect x="148" y="36" width="24" height="14" fill="#38bdf8"/>
      <!-- Dimension labels -->
      <text x="160" y="138" text-anchor="middle" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="24" fill="#fde047">36m TALL</text>
      <text x="160" y="165" text-anchor="middle" font-family="DejaVu Sans, sans-serif" font-weight="800" font-size="15" fill="#ffffff">290m WIDE BASE</text>
    </svg>"""
    _CACHE[key] = _render_svg_dom(svg, 320, 230)
    return _CACHE[key]


def gcans_cathedral_svg():
    """High-craft 3D Tokyo G-Cans Underground Flood Cathedral cutaway (`59 PILLARS · -50m`)."""
    key = ("gcans_cathedral_v1",)
    if key in _CACHE: return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="320" height="230" viewBox="0 0 320 230">
      <rect x="10" y="12" width="300" height="206" rx="22" fill="#091526" stroke="#38bdf8" stroke-width="6"/>
      <!-- Green pitch roof on top -->
      <rect x="16" y="18" width="288" height="20" rx="8" fill="#16a34a"/>
      <text x="160" y="33" text-anchor="middle" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="13" fill="#ffffff">SURFACE FOOTBALL FIELD</text>
      <!-- Glowing cyan floodwater at bottom of cavern -->
      <rect x="16" y="152" width="288" height="60" rx="12" fill="#0284c7" opacity="0.85"/>
      <path d="M 20 154 Q 90 142 160 154 T 300 154" fill="none" stroke="#7dd3fc" stroke-width="4"/>
      <!-- 5 Towering 500-ton Cathedral Pillars -->
      <g fill="#cbd5e1" stroke="#0f172a" stroke-width="3">
        <rect x="38" y="42" width="26" height="135" rx="3"/>
        <rect x="92" y="42" width="26" height="135" rx="3"/>
        <rect x="147" y="42" width="26" height="135" rx="3"/>
        <rect x="202" y="42" width="26" height="135" rx="3"/>
        <rect x="256" y="42" width="26" height="135" rx="3"/>
      </g>
      <!-- Label badge -->
      <rect x="48" y="92" width="224" height="40" rx="10" fill="#0f172a" opacity="0.92" stroke="#fde047" stroke-width="3"/>
      <text x="160" y="119" text-anchor="middle" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="22" fill="#fde047">59 PILLARS · -50m</text>
    </svg>"""
    _CACHE[key] = _render_svg_dom(svg, 320, 230)
    return _CACHE[key]


def civil_shelter_bunker_svg():
    """High-craft Korean Civil Defense (`대피소 / SHELTER`) emblem + underground bunker card."""
    key = ("civil_shelter_bunker_v1",)
    if key in _CACHE: return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="320" height="230" viewBox="0 0 320 230">
      <rect x="10" y="12" width="300" height="206" rx="22" fill="#0f172a" stroke="#facc15" stroke-width="6"/>
      <!-- Official Civil Defense Yellow/Blue Triangle-in-Circle -->
      <circle cx="88" cy="108" r="54" fill="#facc15" stroke="#ffffff" stroke-width="5"/>
      <polygon points="88,64 46,134 130,134" fill="#1d4ed8"/>
      <text x="88" y="128" text-anchor="middle" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="16" fill="#ffffff">SHELTER</text>
      <!-- Right side stats -->
      <text x="218" y="84" text-anchor="middle" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="30" fill="#fde047">17,000+</text>
      <text x="218" y="114" text-anchor="middle" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="20" fill="#ffffff">BUNKERS</text>
      <rect x="154" y="128" width="128" height="34" rx="10" fill="#dc2626" stroke="#ffffff" stroke-width="2.5"/>
      <text x="218" y="151" text-anchor="middle" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="16" fill="#ffffff">SUBWAY &amp; MALL</text>
    </svg>"""
    _CACHE[key] = _render_svg_dom(svg, 320, 230)
    return _CACHE[key]


def kansai_jet_island_svg():
    """High-craft 3D Widebody Airliner + Sinking Artificial Island gauge (`-13.7m CLAY`)."""
    key = ("kansai_jet_island_v1",)
    if key in _CACHE: return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="320" height="230" viewBox="0 0 320 230">
      <rect x="10" y="12" width="300" height="206" rx="22" fill="#0c192c" stroke="#facc15" stroke-width="6"/>
      <!-- 3D White Widebody Jetliner -->
      <g transform="translate(105,105) rotate(-18)">
        <path d="M -70,0 L 65,0 Q 82,0 88,-6 Q 82,-14 65,-14 L -70,-14 Z" fill="#ffffff" stroke="#0f172a" stroke-width="3"/>
        <polygon points="-10,-6 -35,-58 -12,-58 22,-6" fill="#38bdf8" stroke="#0f172a" stroke-width="2.5"/>
        <polygon points="-10,0 -35,52 -12,52 22,0" fill="#0284c7" stroke="#0f172a" stroke-width="2.5"/>
        <polygon points="-68,-12 -84,-42 -64,-42 -50,-12" fill="#ef4444" stroke="#0f172a" stroke-width="2.5"/>
      </g>
      <!-- Sinking depth gauge on right -->
      <rect x="200" y="34" width="94" height="162" rx="12" fill="#1e293b" stroke="#38bdf8" stroke-width="3"/>
      <text x="247" y="68" text-anchor="middle" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="15" fill="#7dd3fc">SINKING</text>
      <text x="247" y="106" text-anchor="middle" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="24" fill="#fde047">-13.7m</text>
      <path d="M 247 118 L 247 168 M 231 152 L 247 172 L 263 152" fill="none" stroke="#ef4444" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>"""
    _CACHE[key] = _render_svg_dom(svg, 320, 230)
    return _CACHE[key]


def maeslant_truss_svg():
    """High-craft 3D Maeslantkering Twin Curved Steel Truss Gates (`2 × 210m ARMS`)."""
    key = ("maeslant_truss_v1",)
    if key in _CACHE: return _CACHE[key]
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="320" height="230" viewBox="0 0 320 230">
      <rect x="10" y="12" width="300" height="206" rx="22" fill="#0c192c" stroke="#38bdf8" stroke-width="6"/>
      <!-- Canal channel -->
      <rect x="115" y="18" width="90" height="194" fill="#0284c7"/>
      <!-- Left & Right Curved White Tubular Truss Gates closing across canal -->
      <path d="M 32 108 L 146 62 A 130 130 0 0 1 146 154 Z" fill="none" stroke="#ffffff" stroke-width="8" stroke-linejoin="round"/>
      <path d="M 288 108 L 174 62 A 130 130 0 0 0 174 154 Z" fill="none" stroke="#ffffff" stroke-width="8" stroke-linejoin="round"/>
      <!-- 10m Ball Joints -->
      <circle cx="36" cy="108" r="14" fill="#facc15" stroke="#0f172a" stroke-width="3.5"/>
      <circle cx="284" cy="108" r="14" fill="#facc15" stroke="#0f172a" stroke-width="3.5"/>
      <!-- Bottom Pill -->
      <rect x="44" y="162" width="232" height="42" rx="10" fill="#0f172a" opacity="0.94" stroke="#facc15" stroke-width="3"/>
      <text x="160" y="190" text-anchor="middle" font-family="DejaVu Sans, sans-serif" font-weight="900" font-size="22" fill="#fde047">2 × 210m GATES</text>
    </svg>"""
    _CACHE[key] = _render_svg_dom(svg, 320, 230)
    return _CACHE[key]
