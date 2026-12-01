"""Select modules for a beat from learned usage rules (preferred) or selector.yaml.

Learned fire/skip rules say WHEN a module is used (transcript line, beat type,
first-vs-repeat mention). Hard constraints (proper name, mesh, license, hero
wake scale) still gate modules that need an asset or scale the episode cannot
invent. YAML `always` / `rules` remain the fallback when no learned file exists, and still supply modules the learner never scored.
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml
import ident_zoom_model as IZM

HERE = Path(__file__).resolve().parent
USAGE_RULES = HERE / "learned_usage_rules.json"


def load(path: Path | None = None) -> dict:
    return yaml.safe_load((path or HERE / "selector.yaml").read_text())


def load_usage_rules(path: Path | None = None) -> dict:
    p = path or USAGE_RULES
    if not p.exists():
        return {}
    return json.loads(p.read_text())


def predict_module(rules: dict, module: str, context: dict | None) -> bool:
    """True if learned fire/skip rules say this module should run in `context`."""
    context = context or {}
    rec = (rules.get("modules") or {}).get(module)
    if not rec:
        return module in (rules.get("always") or [])
    if rec.get("always"):
        return True
    apply = rec.get("apply") or (rec.get("tokens") or {}).get("apply")
    if module == "ident_zoom" and rec.get("model"):
        if context.get("focus_assets") or context.get("focus"):
            return True
        feat = IZM.features_from_row(context, None)
        return IZM.predict_ident_zoom(rec.get("model"), feat)
    if apply == "episode_asset_intro_or_focus_with_learned_timing":
        return bool(context.get("first_mentions") or context.get("focus_assets")
                    or context.get("focus"))
    if apply == "episode_intro_or_focus_or_learned_model":
        if context.get("focus_assets") or context.get("focus") or context.get("first_mentions"):
            return True
        model = rec.get("model")
        if model:
            return IZM.predict_ident_zoom(model, IZM.features_from_row(context, None))
        return False
    first = bool(context.get("first_mentions"))
    repeat = bool(context.get("repeat_mentions")) and not first
    any_obj = first or bool(context.get("repeat_mentions"))
    beat = context.get("beat_type") or "unknown"
    for s in rec.get("skip") or []:
        w = s.get("when")
        if w == "first_mention" and first:
            return False
        if w == "repeat_mention" and repeat:
            return False
        if w == "any_object_mention" and any_obj:
            return False
        if w == "no_object_mention" and not any_obj:
            return False
        if w == "beat_type" and beat == s.get("beat_type"):
            return False
    fired = False
    has_fire = bool(rec.get("fire"))
    for f in rec.get("fire") or []:
        w = f.get("when")
        if w == "first_mention" and first:
            fired = True
        elif w == "repeat_mention" and repeat:
            fired = True
        elif w == "any_object_mention" and any_obj:
            fired = True
        elif w == "no_object_mention" and not any_obj:
            fired = True
        elif w == "beat_type" and beat == f.get("beat_type"):
            fired = True
    if has_fire:
        return fired
    return False


def _apply_hard_constraints(mods: list[str], flags: dict) -> list[str]:
    flags = flags or {}
    out = []
    for m in mods:
        if (m == "ident_tag" and not flags.get("has_proper_name")
                and not flags.get("ident_tag_type_names")):
            continue
        if m == "landmark_3d" and not flags.get("has_mesh"):
            continue
        if m == "medallion" and not flags.get("licensed"):
            continue
        if m == "speed_proportional_wakes" and not flags.get("ship_hero_scale"):
            continue
        out.append(m)
    return out


def explicit_skip(rules: dict, module: str, context: dict | None) -> bool:
    """True when a learned `skip` rule matches this context (the only learned veto)."""
    context = context or {}
    rec = (rules.get("modules") or {}).get(module)
    if not rec:
        return False
    first = bool(context.get("first_mentions"))
    repeat = bool(context.get("repeat_mentions")) and not first
    any_obj = first or bool(context.get("repeat_mentions"))
    beat = context.get("beat_type") or "unknown"
    for s in rec.get("skip") or []:
        w = s.get("when")
        if w == "first_mention" and first:
            return True
        if w == "repeat_mention" and repeat:
            return True
        if w == "any_object_mention" and any_obj:
            return True
        if w == "no_object_mention" and not any_obj:
            return True
        if w == "beat_type" and beat == s.get("beat_type"):
            return True
    return False


def select(table: dict, tags: list[str] | tuple[str, ...] | None,
           flags: dict | None = None, context: dict | None = None,
           usage_rules: dict | None = None) -> list[str]:
    tags = list(tags or [])
    flags = flags or {}
    context = dict(context or {})
    # surface beat tags as a beat_type if the caller did not set one
    if "beat_type" not in context:
        for t in tags:
            if t not in ("modern_geo", "modern_geo_route", "moving_asset", "ident_asset",
                         "explosion", "missile", "drone", "aircraft"):
                context["beat_type"] = t
                break
    rules = usage_rules if usage_rules is not None else load_usage_rules()
    yaml_mods = _yaml_modules(table, tags, flags)
    if rules.get("modules"):
        seen: set[str] = set()
        out: list[str] = []
        for m in rules.get("always") or []:
            if m not in seen:
                out.append(m)
                seen.add(m)
        for m in rules["modules"]:
            if m in seen:
                continue
            if predict_module(rules, m, context):
                out.append(m)
                seen.add(m)
        # The YAML table also applies on top of the learned file. Before this, a learned
        # record stopped the YAML rule for the same module entirely, so selector.yaml's
        # modern_geo -> [region_outline_glow, region_soft_wash] could never fire (the learned
        # records for both modules existed, with empty fire lists). A learned `skip` is the
        # only veto that still wins.
        for m in yaml_mods:
            if m in seen or explicit_skip(rules, m, context):
                continue
            out.append(m)
            seen.add(m)
        out = _apply_spec_intent(table, out, context, rules)
        return _apply_hard_constraints(out, flags)

    # YAML fallback (no learned file yet)
    return _apply_hard_constraints(yaml_mods, flags)


def _apply_spec_intent(table: dict, mods: list[str], context: dict, rules: dict) -> list[str]:
    """Modules the episode spec itself asks for.

    `op: wash` is the spec naming the territory this beat owns; the request requires those
    beats to show it even where GGT's average usage rate is low (10-39%). The module pair
    comes from selector.yaml `intent`, not from this function.
    """
    if not context.get("region_requested"):
        return mods
    out = list(mods)
    for m in ((table or {}).get("intent") or {}).get("region_wash") or []:
        if m not in out and not explicit_skip(rules, m, context):
            out.append(m)
    return out


def _yaml_modules(table: dict, tags: list[str], flags: dict) -> list[str]:
    out = list((table or {}).get("always") or [])
    seen = set(out)
    for rule in (table or {}).get("rules") or []:
        when = rule.get("when") or {}
        tag = when.get("tag")
        if tag and tag not in tags:
            continue
        ok = True
        for k, v in when.items():
            if k == "tag":
                continue
            if flags.get(k, False) != v:
                ok = False
                break
        if not ok:
            continue
        for m in rule.get("modules") or []:
            if m not in seen:
                out.append(m)
                seen.add(m)
    return out


def has(mods: list[str], name: str) -> bool:
    return name in mods
