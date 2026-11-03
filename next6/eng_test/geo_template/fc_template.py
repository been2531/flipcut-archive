"""Expand scene templates (countdown / whatif) with YAML data slots."""
import json
import os
import re

TPL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")


def _load_yaml(path):
    try:
        import yaml
        return yaml.safe_load(open(path))
    except ImportError:
        # minimal fallback: key: value lines only
        out = {}
        for line in open(path):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if ":" in line:
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip().strip('"')
        return out


def expand(template_name, data_path, slug):
    tp = os.path.join(TPL_DIR, f"{template_name}.json")
    if not os.path.exists(tp):
        raise FileNotFoundError(tp)
    base = json.load(open(tp))
    data = _load_yaml(data_path) if data_path else {}
    slug = slug or data.get("slug", "episode")
    ep = dict(base)
    ep["slug"] = slug
    ep.setdefault("style", "lean2d")
    items = data.get("items") or data.get("steps") or []
    actors = list(ep.get("actors", []))
    caps = list(ep.get("caps", []))
    if template_name == "countdown":
        n = int(data.get("count", len(items) or 5))
        for i, it in enumerate(items[:n], 1):
            km = it.get("km", "?")
            fact = it.get("fact", "")
            a, b = it.get("a", "USA"), it.get("b", "RUS")
            actors.append(dict(type="BigNum", t0=f"=w:L{i:02d}:0", t1="=TOT", args=[str(km), ("scr", 0.5, 0.35)], kw=dict(size=160)))
            actors.append(dict(type="Route", t0=f"=a:L{i:02d}", t1="=TOT", args=[f"@{it.get('route', 'pair')}"], kw=dict(dash=True, col=(255, 255, 255))))
            if fact:
                caps.append(dict(start=f"=w:L{i:02d}:2", end=f"=b:L{i:02d}", text=fact))
        ep["actors"] = actors
        ep["caps"] = caps
    elif template_name == "whatif":
        target = data.get("target", "UKR")
        for i, st in enumerate(items, 1):
            caps.append(dict(start=f"=w:L{i:02d}:0", end=f"=b:L{i:02d}", text=st.get("caption", st.get("fact", ""))))
        ep["actors"] = actors
        ep["caps"] = caps
        ep.setdefault("focus", {})["target"] = target
    lines = data.get("lines") or {}
    if not lines:
        for i in range(1, max(3, len(items) + 1)):
            lines[f"L{i:02d}"] = data.get(f"L{i:02d}", f"Line {i} placeholder.")
    layers = ep.get("layers", [])
    plate = data.get("plate")
    if plate and not any(l[0] == plate for l in layers):
        layers.insert(0, [plate, 0, 0, 0.06])
    ep["layers"] = layers
    return ep, lines
