"""fc_constants — frame size + helpers without importing gt/mapr3 (safe for unit tests)."""
W, H = 1080, 1920


def clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x
