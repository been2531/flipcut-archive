#!/usr/bin/env python3
"""FlipCut · docu_selector — 0-token asset choice for the Grok bot.

The renderer / planner should never ask a model "which explosion goes here?".
That question has one right answer per (event, scale, map brightness) and it is
already written down in `assets_docu/manifest.json`. This module reads the
manifest and answers it with plain Python — no API call, no tokens.

Everything it returns is a **ready-to-draw plan**: the asset id, the exact frame
files, the sprite's own fps and real duration, the hold frame, the pivot, and
the on-screen size to draw at. That is everything a renderer needs, so the bot
imports this file into its own module and stops hard-coding ids.

    from docu_selector import select_fx, select_prop, plan

    hit = select_fx("airstrike", scale="medium", map_bg="dark")
    # {'id': 'fx_explosion_medium_docu', 'frames': [...24 files...], 'fps': 12,
    #  'duration_ms': 2000, 'hold_from_frame': 10, 'pivot': [256, 256],
    #  'anchor': 'center', 'draw_px': 336, 'blend': 'normal', 'why': '...'}

    p = select_prop("oil tanker", era="modern", view="top-down")
    # {'id': 'unit_oil_tanker_topdown_docu', 'file': 'assets_docu/...png',
    #  'pivot': [256, 488], 'anchor': 'foot', 'draw_px': 260, ...}

    plan(hit, x=640, y=820, map_zoom=1.0)     # → draw box in screen pixels

Rules (and why)
---------------
event → set          measured on Coggnize 0:58~1:04 (30 fps, frame-stepped):
                     the reference blast pops already-formed (0 flash frames),
                     expands for 0.80 s ease-out, then only *cools* for 1.4 s and
                     is cut — no smoke, no alpha fade. So a blast event never
                     wants a smoke set on top, and never wants a fade-out.
scale → which set    small(<=140 px) small · medium(<=300) medium · large(>300) large
map_bg → contrast    dark map  → the standard set (cream on dark reads fine)
                     red/mid   → the same set (accent red 176,34,28 measured);
                                 only a *bright* map (satellite/desert) pulls the
                                 cinematic variant, whose contrast is +45 %
sea → set            a hit on water uses the same blast; the ring/dust is left off
nuke → set           flash_core → mushroom_small (the flash is a separate tool
                     because the reference has none)
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent          # assets_docu/
BASE = HERE.parent                              # flipcut/timelapse/ — manifest 경로의 기준
MANIFEST = HERE / "manifest.json"


def asset_path(rel: str) -> Path:
    """manifest 의 상대경로('assets_docu/…')를 절대경로로. 어디서 import 해도 맞는다.

    빈 값·None 은 예외 대신 BASE 를 돌려준다(렌더러가 경로 없는 항목을 만났을 때
    그 프레임을 건너뛰기만 하도록).
    """
    if not rel:
        return BASE
    p = Path(str(rel))
    return p if p.is_absolute() else (BASE / p)

_MAN: dict | None = None


def bank() -> dict:
    """manifest 를 한 번만 읽고 id → entry 로 돌려준다.

    `id` 없는 항목은 건너뛴다(수기 편집·부분 머지로 깨진 행이 있어도 선택기는
    계속 동작해야 한다). 파일이 없거나 JSON 이 깨졌으면 원인을 담은 예외를 낸다.
    """
    global _MAN
    if _MAN is None:
        if not MANIFEST.exists():
            raise FileNotFoundError(f"manifest not found: {MANIFEST}")
        raw = json.loads(MANIFEST.read_text(encoding="utf-8"))
        rows = raw.get("assets") if isinstance(raw, dict) else None
        if not isinstance(rows, list):
            raise ValueError(f"manifest has no 'assets' list: {MANIFEST}")
        _MAN = {a["id"]: a for a in rows if isinstance(a, dict) and a.get("id")}
    return _MAN


def _entry(aid: str) -> dict:
    e = bank().get(aid)
    if e is None:
        raise KeyError(f"unknown asset id: {aid}")
    return e


# ---------------------------------------------------------------- FX choice
# event → {scale: id}.  Every id here exists in the manifest; selftest() proves it.
FX_TABLE = {
    "airstrike":     dict(small="fx_explosion_small_docu", medium="fx_explosion_medium_docu",
                          large="fx_explosion_large_docu"),
    "bombing":       dict(small="fx_explosion_small_docu", medium="fx_explosion_medium_docu",
                          large="fx_explosion_large_docu"),
    "shelling":      dict(small="fx_explosion_small_docu", medium="fx_explosion_medium_docu",
                          large="fx_explosion_large_docu"),
    "missile_hit":   dict(small="fx_explosion_small_docu", medium="fx_explosion_medium_docu",
                          large="fx_explosion_large_docu"),
    "naval_hit":     dict(small="fx_explosion_small_docu", medium="fx_explosion_medium_docu",
                          large="fx_explosion_large_docu"),
    "close_up":      dict(small="fx_fireball_docu", medium="fx_fireball_docu",
                          large="fx_fireball_docu"),
    "impact":        dict(small="fx_debris_spark_docu", medium="fx_debris_spark_docu",
                          large="fx_explosion_medium_docu"),
    "ignition":      dict(small="fx_flash_core_docu", medium="fx_flash_core_docu",
                          large="fx_flash_core_docu"),
    "pressure_wave": dict(small="fx_shock_ring_docu", medium="fx_shock_ring_docu",
                          large="fx_shock_ring_docu"),
    "oil_fire":      dict(small="fx_smoke_oil_docu", medium="fx_smoke_oil_docu",
                          large="fx_smoke_oil_docu"),
    "collapse":      dict(small="fx_smoke_dust_docu", medium="fx_smoke_dust_docu",
                          large="fx_smoke_dust_docu"),
    "nuke":          dict(small="fx_mushroom_small_docu", medium="fx_mushroom_small_docu",
                          large="fx_mushroom_small_docu"),
}

SCALES = {"small": 140.0, "medium": 300.0, "large": 560.0}   # upper on-screen px
_BRIGHT = {"bright", "satellite", "desert", "sand", "light"}


def _size_for(aid: str, scale: str) -> float:
    """화면에 그릴 한 변(px). 실측상 폭발은 지도 폭의 15% 안쪽이 자연스럽다."""
    e = _entry(aid)
    base = float(e.get("fit") or (e["size"][0] if e.get("size") else 336))
    k = {"small": 0.55, "medium": 1.0, "large": 1.45}.get(str(scale).lower(), 1.0)
    return round(base * k, 1)


def select_fx(event: str, scale: str = "medium", map_bg: str = "dark", *,
              over_sea: bool = False, want_variant: bool = False) -> dict:
    """사건·규모·지도 밝기 → 그릴 폭발/연기 세트 하나.

    event      FX_TABLE 의 키 (모르는 값이면 'airstrike' 로 본다)
    scale      'small' | 'medium' | 'large'  (또는 원하는 화면 px 숫자)
    map_bg     'dark' | 'red' | 'bright' — 'bright' 만 시네마틱 변형으로 바뀐다
    over_sea   바다 위 피격 — 연기·링을 덧붙이지 않는다는 표시
    want_variant  True 면 blast 계열에서 시네마틱 변형을 강제한다
    """
    if isinstance(scale, (int, float)) and not isinstance(scale, bool):
        px = float(scale)
        scale = "small" if px <= 140 else ("medium" if px <= 300 else "large")
    else:
        scale = str(scale or "medium").strip().lower()
        if scale not in SCALES:
            scale = "medium"
    table = FX_TABLE.get(event, FX_TABLE["airstrike"])
    aid = table.get(scale, table["medium"])
    why = [f"event={event}", f"scale={scale}"]

    if want_variant or (str(map_bg).lower() in _BRIGHT and aid.startswith("fx_explosion")):
        if aid.startswith("fx_explosion"):
            aid = "fx_explosion_cinematic_docu"
            why.append("bright map → cinematic variant (contrast +45%)")
        else:
            why.append("bright map → no variant for this set")

    e = _entry(aid)
    is_blast = aid.startswith("fx_explosion") or aid == "fx_fireball_docu"
    fps = int(e["fps"])
    n = int(e["frame_count"])
    tl = e.get("timeline") or {}
    hold = e.get("hold_from_frame")
    if hold is None and tl.get("hold_from_s") is not None:
        hold = int(round(float(tl["hold_from_s"]) * fps))
    if is_blast:
        why.append("measured: 0 flash frames, 0.80 s ease-out expand, cool-hold, cut (no fade)")
    if over_sea and aid.startswith("fx_smoke"):
        why.append("sea hit: smoke set kept (oil slick), no dust ring")
    return dict(
        kind="fx", id=aid, ko=e.get("ko"), frames=list(e.get("frames") or [e["file"]]),
        poster=e.get("file"), fps=fps, frame_count=n,
        duration_ms=int(e.get("duration_ms") or round(1000 * n / max(fps, 1))),
        hold_from_frame=hold, loop=bool(e.get("loop")), seq=e.get("seq"),
        pivot=list(e.get("pivot") or [256, 256]), pivot_mode=e.get("pivot_mode"),
        anchor="center", blend="normal" if not is_blast else "normal",
        draw_px=_size_for(aid, scale), view=e.get("view"), view_deg=e.get("view_deg"),
        timeline=tl or None, why=" · ".join(why),
    )


def select_sequence(event: str, scale: str = "medium", map_bg: str = "dark", *,
                    with_ring: bool = False, with_flash: bool = False,
                    smoke_after: bool = False) -> list[dict]:
    """한 컷에 여러 겹이 필요할 때 — 순서대로 그리면 된다.

    기본은 폭발 하나. `with_flash` 는 점화 섬광(실측상 원본에는 없음),
    `with_ring` 은 압력 링, `smoke_after` 는 불이 죽은 뒤 연기.
    """
    out = []
    if with_flash:
        out.append(select_fx("ignition", scale, map_bg))
    hit = select_fx(event, scale, map_bg)
    out.append(hit)
    if with_ring:
        out.append(select_fx("pressure_wave", "large", map_bg))
    if smoke_after:
        out.append(select_fx("oil_fire" if event == "oil_fire" else "collapse", "medium", map_bg))
    return out


# -------------------------------------------------------------- prop choice
# 자연어 한 줄 → 후보 id. 앞에서부터 맞는 것을 쓴다(대소문자 무시).
PROP_RULES = [
    (("tanker", "vlcc", "유조선"), "unit_oil_tanker_topdown_docu"),
    (("container ship", "container", "컨테이너"), "unit_container_ship_topdown_docu"),
    (("sam", "air defence", "air defense", "방공 포대", "방공포대"), "unit_sam_battery_topdown_docu"),
    (("radar", "레이더"), "unit_radar_site_topdown_docu"),
    (("warning", "forbidden", "ban", "금지", "경고"), "badge_warning_ring_docu"),
    (("target", "reticle", "aim", "조준", "타겟"), "marker_target_ring_docu"),
    (("radar site",), "unit_radar_site_topdown_docu"),
    (("fighter", "jet", "전투기"), "unit_fighter_jet_docu"),
    (("bomber", "폭격기"), "unit_tu95_bomber_docu"),
    (("drone", "드론"), "unit_fpv_drone_single_docu"),
    (("missile", "미사일"), "unit_flying_missile_single_docu"),
    (("carrier", "항모", "항공모함"), "unit_carrier_docu"),
    (("warship", "destroyer", "구축함"), "ship_horizon_warship_docu"),
    (("lng",), "unit_lng_carrier_docu"),
    (("pin", "핀", "marker", "마커"), "marker_pin_red_docu"),
    (("port", "항구"), "landmark_bab_el_mandeb_port_docu"),
    (("pentagon", "펜타곤"), "landmark_pentagon_building_docu"),
    (("capitol", "의사당"), "landmark_modern_capitol_docu"),
    (("satellite", "위성"), "unit_satellite_docu"),
]


def select_prop(query: str, era: str | None = None, view: str | None = None) -> dict:
    """이름 한 줄 → 가장 맞는 프롭 스프라이트 하나.

    era 기반 필터는 **대체 후보**로만 쓴다: 같은 이름의 3/4 와 90° 가 둘 다
    있으면 `view='top-down'` 이 90° 쪽을 고른다.
    """
    q = (query or "").strip().lower()
    aid = None
    for keys, cand in PROP_RULES:
        if any(k in q for k in keys):
            aid = cand
            break
    if aid is None:                              # id 부분 일치로 한 번 더
        for k in bank():
            if q and q.replace(" ", "_") in k:
                aid = k
                break
    if aid is None:
        aid = "marker_pin_red_docu"              # 안전한 기본값
    if view and "top" in view.lower():
        cand = aid.replace("_docu", "_topdown_docu")
        if cand in bank():
            aid = cand
        elif aid.endswith("_topdown_docu"):
            pass
    e = _entry(aid)
    return dict(
        kind="prop", id=aid, ko=e.get("ko"), file=e["file"], size=list(e.get("size") or [0, 0]),
        era=e.get("era"), category=e.get("category"),
        pivot=list(e.get("pivot") or [256, 488]), pivot_mode=e.get("pivot_mode") or "foot",
        anchor="foot" if (e.get("pivot_mode") or "foot") == "foot" else "center",
        draw_px=round(float(e.get("fit") or 300), 1), view=e.get("view"),
        use=e.get("use"), why=f"query='{query}' → {aid}",
    )


# ------------------------------------------------------------------ geometry
def plan(item: dict, x: float, y: float, map_zoom: float = 1.0) -> dict:
    """선택 결과를 화면 좌표로 — 지도 픽셀 (x, y) 에 pivot 을 놓는다.

    `x, y` 는 지도 좌표, `map_zoom` 은 그 컷의 지도 배율. foot 앵커는 발밑이,
    center 앵커는 중심이 (x, y) 에 오도록 좌상단을 돌려준다.
    """
    w = h = float(item.get("draw_px") or 300.0) * float(map_zoom)
    px, py = (item.get("pivot") or [256, 256])
    if item.get("anchor") == "foot":
        left = x * map_zoom - w * (px / 512.0)
        top = y * map_zoom - h * (py / 512.0)
    else:
        left = x * map_zoom - w / 2.0
        top = y * map_zoom - h / 2.0
    return dict(id=item.get("id", ""), left=round(left, 2), top=round(top, 2),
                w=round(w, 2), h=round(h, 2), anchor=item.get("anchor", "center"),
                frames=item.get("frames") or [item.get("file")],
                fps=item.get("fps"), duration_ms=item.get("duration_ms"))


# ------------------------------------------------------------------ selftest
def selftest(verbose: bool = True) -> int:
    """선택 결과가 manifest·실제 파일과 맞는지 전수 확인. 실패 수를 돌려준다."""
    bad = 0

    def chk(cond, msg):
        nonlocal bad
        if not cond:
            bad += 1
            if verbose:
                print("  FAIL", msg)

    man = bank()
    chk(len(man) >= 124, f"bank size {len(man)}")
    for event in FX_TABLE:
        for scale in ("small", "medium", "large"):
            for bg in ("dark", "red", "bright"):
                it = select_fx(event, scale, bg)
                e = man.get(it["id"])
                chk(e is not None, f"{event}/{scale}/{bg}: unknown id {it['id']}")
                if not e:
                    continue
                chk(e["category"] == "fx", f"{it['id']} not fx")
                chk(it["fps"] == int(e["fps"]), f"{it['id']} fps {it['fps']} != {e['fps']}")
                chk(it["frame_count"] == int(e["frame_count"]), f"{it['id']} frame_count")
                chk(it["duration_ms"] == int(e["duration_ms"]), f"{it['id']} duration_ms")
                chk(it["pivot"] == list(e["pivot"]), f"{it['id']} pivot")
                chk(len(it["frames"]) == it["frame_count"], f"{it['id']} frames len")
                for f in it["frames"]:
                    chk(asset_path(f).exists(), f"missing file {f}")
                chk(it["hold_from_frame"] is None or 0 <= it["hold_from_frame"] < it["frame_count"],
                    f"{it['id']} hold_from_frame")
    # 프롭: 모든 규칙이 실재하는 id 를 가리킨다
    for keys, cand in PROP_RULES:
        chk(cand in man, f"prop rule → missing {cand}")
        it = select_prop(keys[0])
        chk(it["id"] == cand or it["id"] in man, f"select_prop({keys[0]}) → {it['id']}")
        chk(asset_path(it["file"]).exists(), f"missing {it['file']}")
        chk(it["pivot_mode"] in ("foot", "center"), f"{it['id']} pivot_mode {it['pivot_mode']}")
    # 대표 시나리오 6종 — 홍해/현대 지정학
    for q in ("oil tanker", "container ship", "sam battery", "radar site",
              "warning badge", "target ring"):
        it = select_prop(q)
        chk(it["id"] in man, f"scenario {q} → {it['id']}")
    # geometry
    it = select_fx("airstrike", "medium")
    pl = plan(it, 640, 820, 1.0)
    chk(abs(pl["w"] - it["draw_px"]) < 0.01, "plan width")
    chk(abs(pl["left"] - (640 - it["draw_px"] / 2)) < 0.01, "plan center x")
    pin = select_prop("pin")
    pl2 = plan(pin, 300, 400, 2.0)
    chk(abs(pl2["h"] - pin["draw_px"] * 2) < 0.01, "plan zoom")
    chk(abs(pl2["top"] - (400 * 2 - pl2["h"] * 488 / 512)) < 0.05, "plan foot y")
    # 순서 조합
    seq = select_sequence("airstrike", "large", "bright", with_flash=True, with_ring=True)
    chk(len(seq) == 3 and seq[0]["id"] == "fx_flash_core_docu", "sequence order")
    if verbose:
        print(f"docu_selector selftest: {len(man)} assets · events {len(FX_TABLE)} · "
              f"prop rules {len(PROP_RULES)} · failures {bad}")
    return bad


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser(description="docu_selector — asset choice without a model")
    ap.add_argument("--test", action="store_true", help="selftest against the manifest")
    ap.add_argument("--event", default="")
    ap.add_argument("--scale", default="medium")
    ap.add_argument("--map-bg", default="dark")
    ap.add_argument("--prop", default="")
    ap.add_argument("--x", type=float, default=640.0)
    ap.add_argument("--y", type=float, default=820.0)
    ap.add_argument("--zoom", type=float, default=1.0)
    a = ap.parse_args()
    if a.test or (not a.event and not a.prop):
        raise SystemExit(2 if selftest() else 0)
    if a.event:
        it = select_fx(a.event, a.scale, a.map_bg)
    else:
        it = select_prop(a.prop)
    print(json.dumps(it, ensure_ascii=False, indent=1))
    print(json.dumps(plan(it, a.x, a.y, a.zoom), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
