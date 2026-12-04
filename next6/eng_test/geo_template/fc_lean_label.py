"""Box-free map labels for lean2d (bold sans + dark stroke + soft shadow, no pill/plate)."""
_STROKE_FRAC = 0.10  # 8–12% of cap height
_SHADOW = (2.5, 3.5, 5, 0.65)


def stroke_width(font_size):
    return max(2.0, float(font_size) * _STROKE_FRAC)


def _baseline_y(cy, font_size):
    return float(cy) + float(font_size) * 0.34


def text_bounds_cx_cy(font, txt, cx, cy):
    """Axis-aligned bounds for keep-out / fc_layout (text + stroke + shadow)."""
    tw = float(font.measureText(str(txt)))
    sz = float(font.getSize())
    sw = stroke_width(sz)
    pad = sw + 10.0
    base = _baseline_y(cy, sz)
    try:
        cap = float(font.getMetrics().fCapHeight or sz * 0.72)
    except Exception:
        cap = sz * 0.72
    return (float(cx) - tw / 2 - pad, base - cap - pad, float(cx) + tw / 2 + pad, base + sz * 0.22 + pad)


def text_bounds_country_label(a, x, y):
    """CountryLabel keep-out including per-letter jitter envelope."""
    tw = getattr(a, "tw", 0.0)
    cap = getattr(a, "cap", 48.0)
    sw = stroke_width(getattr(a, "fs", cap))
    pad = sw + 12.0 + abs(getattr(a, "float_px", 0) or 0)
    return (x - tw / 2 - pad, y - cap * 0.35 - pad, x + tw / 2 + pad, y + cap * 1.2 + pad)


def draw_stroked_centered(cv, txt, cx, cy, fnt, text_col, al=1.0, outline_col=(8, 10, 16)):
    """Centered label at (cx, cy) — same vertical convention as draw_pill_label."""
    import ggt_cinema_skills as CS
    import ggt_sprites as GS

    clean = CS.clean_ascii_label(txt)
    if not clean or al <= 0.01:
        return
    sz = float(fnt.getSize())
    ow = stroke_width(sz)
    y = _baseline_y(cy, sz)
    GS._cstr(cv, clean, float(cx), y, fnt, tuple(text_col), al=al, shadow=False, outline_col=outline_col, outline_w=ow)


def draw_stroked_baseline(cv, txt, x, y, fnt, text_col, al=1.0, outline_col=(8, 10, 16)):
    import ggt_sprites as GS

    sz = float(fnt.getSize())
    ow = stroke_width(sz)
    GS._lstr(cv, str(txt), float(x), float(y), fnt, tuple(text_col), al=al, shadow=False, outline_col=outline_col, outline_w=ow)
