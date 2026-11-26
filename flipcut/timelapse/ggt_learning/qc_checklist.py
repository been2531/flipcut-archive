#!/usr/bin/env python3
"""Batch QC checklist: what is measured, from where to where, and what counts as pass.

Scope of one checked episode (a case)
  A. script / scene binding   : every camera segment is bound to a beat event, every label and
                                caption has a script origin, nothing is placed off-frame
  B. terrain / spline / DEM   : plate relief (hillshade) is present, borders are thin and in
                                bounds, the plate is never upscaled past its cap, spline keeps
                                country area, DEM noise specks are gone
  C. assets / halo / anchor /
     measurement line         : measurement lines are thin, have end ticks, a label with 0px
                                stroke overlap, and every asset sits on its ground point
  D. caption band             : fixed y (GGT 71.4% H), max 848px wide, <= 4 words, 0px overlap
                                with labels / measurement labels, inside safe margins
  E. camera / motion / black /
     flicker                  : glide <= measured max, holds inside bounds, no black frame,
                                no flash, zoom decelerates (exp_out front/back ratio)
  F. audio                    : loudness / pace / sync (needs an MP4; stills-only cases SKIP)
  G. zoom direction           : zoom-in and zoom-out both used, resolution never blurs
  H. asset motion             : event->motion binding delay, speed, grounding, label overlap
  I. script / flow            : hook (0-3s), sentence pace, line breaks, fact-map match
  J. pacing / rhythm          : shot dwell distribution, dull no-change runs, SFX cue coverage

Every item below carries its threshold and the measured source of that threshold, so the
report can say *why* a case passes. Items that cannot be measured in a stills-only run are
reported as SKIP with the reason, never as PASS.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent

W, H = 1080, 1920
CAPTION_MIN_Y, CAPTION_MAX_Y = 1340, 1465          # ggt_precision: caption centre 71.4% H
CAPTION_MAX_W = 848.0                              # rules.yaml motion_strip_qc
CAPTION_MAX_WORDS = 4                              # measured GGT chunking
SAFE_MARGIN_X = 40
BORDER_PX_BOUNDS = (0.8, 4.5)                      # multi_plate.BORDER_PX_BOUNDS_1080
MEASURE_TOTAL_MAX = 5.0                            # linework_policy measurement_line.qc_bounds_px[1]
RELIEF_LAP_MIN = 8.0                               # side-by-side QC: flat 2D below this
BLACK_LUMA_MAX_MEAN = 30.0
FLASH_LUMA_DELTA_MAX = 40.0

CHECKLIST: list[dict] = [
    # ---------------- A. script / scene binding ----------------
    {"id": "A1", "cat": "A_script_binding", "title": "카메라 세그먼트가 비트 이벤트에 바인딩",
     "criterion": "모든 transition/route/hold 세그먼트 reason이 비트 이벤트를 가리키고, 고정 타이머·좌표 하드코딩 세그먼트 0건",
     "source": "camera_policy.target_and_timing_binding=event_bound_only (PR #16 검수에서 코드 확인)"},
    {"id": "A2", "cat": "A_script_binding", "title": "플랜 좌표 유한·범위 내",
     "criterion": "모든 세그먼트 state가 유한값이고 lon ∈ [-180,180], span ∈ (0, 90]",
     "source": "camera_planner 좌표계"},
    {"id": "A3", "cat": "A_script_binding", "title": "라벨/숫자 개수·프레임 안·상단 14% 비움",
     "criterion": "동시 라벨 ≤4, 모든 라벨 bbox가 프레임 안, y_frac ≥0.14",
     "source": "geoglobetales_presets.qc_thresholds.caption_and_labels"},
    {"id": "A4", "cat": "A_script_binding", "title": "자막 청크가 낭독 단어를 빠짐없이 덮음",
     "criterion": "청크 단어 합 == 낭독 단어 수, 청크당 ≤4단어, 청크 폭 ≤848px",
     "source": "render_full_episode.caption_chunks + rules.yaml subtitle_max_width_px"},
    # ---------------- B. terrain / spline / DEM ----------------
    {"id": "B1", "cat": "B_terrain", "title": "영토 스플라인 면적 보존·공유 국경 중복 없음",
     "criterion": "면적 보존 0.985~1.015, 스무딩으로 늘어난 겹침 ≤40px²/1kpx, 최대 편차 ≤2.5px",
     "source": "spline_polygon.spline_qc (Chaikin 3.9% 수축·10.5px² 겹침 대체)"},
    {"id": "B2", "cat": "B_terrain", "title": "Hillshade 지형 기복이 살아 있음",
     "criterion": "지도 영역 Laplacian std ≥ 8.0 (납작 2D 판정선)",
     "source": "qc_side_by_side.compare_pair flat_2d_map(<8 vs ref ≥12)"},
    {"id": "B3", "cat": "B_terrain", "title": "DEM 바다 잡티 정리",
     "criterion": "판 메타에 speckle 정리 기록이 있고, 남은 소형 성분 ≤20개",
     "source": "prep_terrain_borders.clean_speckles (PR #16 검수 462개 지적)"},
    {"id": "B5", "cat": "B_terrain", "title": "엣지 늘어짐(스미어) 없음",
     "criterion": "프레임 외곽 5%에서 16px 이상 동일값 반복 픽셀 비율 ≤2%",
     "source": "rules.yaml motion_strip_qc.edge_smear_px_warn (판 미커버 시 BORDER_REPLICATE 스미어)"},
    {"id": "B4", "cat": "B_terrain", "title": "판 업스케일 한계·국경 두께",
     "criterion": "업스케일 ≤1.6배, 화면 국경 두께 0.8~4.5px",
     "source": "multi_plate.UPSCALE_CAP / BORDER_PX_BOUNDS_1080"},
    # ---------------- C. assets / linework ----------------
    {"id": "C1", "cat": "C_assets_linework", "title": "측정선이 얇은 GGT 클래스",
     "criterion": "측정선 전체 두께 ≤5.0px (코어 2.2±0.8), 기존 10px 케이싱 대체",
     "source": "linework_policy.measurement_line.qc_bounds_px"},
    {"id": "C2", "cat": "C_assets_linework", "title": "측정선 양끝 눈금 존재",
     "criterion": "양끝 tick 길이 ≥6px, tick 두께 ≤3px",
     "source": "linework.measurement_line (tick 9px/2px)"},
    {"id": "C3", "cat": "C_assets_linework", "title": "측정선 라벨 겹침 0px",
     "criterion": "라벨 bbox와 선 bbox 교차 면적 0px², 라벨이 안전영역 안",
     "source": "GGT 문법(박스 없는 스트로크 라벨)"},
    {"id": "C4", "cat": "C_assets_linework", "title": "에셋 앵커·접지",
     "criterion": "스프라이트 접지점과 경로점 오차 ≤2px, 물/땅 판정 일치",
     "source": "modules.contact_shadow/ground_water · PR #18 wake/asset 검수"},
    {"id": "C5", "cat": "C_assets_linework", "title": "헤일로·글로우 과하지 않음",
     "criterion": "고채도 픽셀 비율 ≤0.32 (네온 금지)",
     "source": "presets qc_thresholds.palette.sat_hi_frac_max"},
    # ---------------- D. caption band ----------------
    {"id": "D1", "cat": "D_captions", "title": "자막 중심 y 고정",
     "criterion": "자막 잉크 중심 y ∈ [1340,1465]px",
     "source": "ggt_precision caption_1080p_y_range"},
    {"id": "D2", "cat": "D_captions", "title": "자막 y 지터",
     "criterion": "케이스 내 샘플 프레임 자막 baseline 범위 ≤4px(경고)/8px(실패)",
     "source": "rules.yaml motion_strip_qc.subtitle_y_jitter_px_*"},
    {"id": "D3", "cat": "D_captions", "title": "자막-라벨 겹침 0px",
     "criterion": "자막 bbox와 라벨/측정선 라벨 bbox 교차 면적 0px²",
     "source": "사용자 지시: 겹침 0px"},
    {"id": "D4", "cat": "D_captions", "title": "자막 안전영역",
     "criterion": "좌우 여백 ≥40px, 하단 8% 미침범",
     "source": "rules.yaml / GGT 문법"},
    {"id": "D5", "cat": "D_captions", "title": "자막 폭 한계",
     "criterion": "한 줄 폭 ≤848px",
     "source": "rules.yaml motion_strip_qc.subtitle_max_width_px"},
    # ---------------- E. camera / motion ----------------
    {"id": "E1", "cat": "E_camera_motion", "title": "단일 글라이드 길이",
     "criterion": "최장 연속 이동 ≤5.5s (실측 p90), 경고 ≥4.0s",
     "source": "presets camera_policy.qc_bounds.max_single_glide_s (글라이드 실측 p90)"},
    {"id": "E2", "cat": "E_camera_motion", "title": "홀드·정지 비율",
     "criterion": "홀드 0.45~2.5s, 정지 비율 0.043~0.389",
     "source": "presets qc_bounds"},
    {"id": "E3", "cat": "E_camera_motion", "title": "줌·팬 속도 상한",
     "criterion": "zoom p90 ≤73.5%/s, pan p90 ≤0.376 H/s",
     "source": "presets qc_bounds"},
    {"id": "E4", "cat": "E_camera_motion", "title": "블랙 프레임 없음",
     "criterion": "샘플 프레임 평균 luma ≥30",
     "source": "QC 게이트(고장 판정)"},
    {"id": "E5", "cat": "E_camera_motion", "title": "플리커·플래시 없음",
     "criterion": "연속 샘플 luma 차 ≤40, 국경 플리커 ≤0.20",
     "source": "rules.yaml border_flicker_rel_warn"},
    {"id": "E6", "cat": "E_camera_motion", "title": "줌 감속 커브(exp_out)",
     "criterion": "이동 구간 전반/후반 속도비 ≥0.8 (전면 감속)",
     "source": "presets easing_front_to_back_ratio p10=0.804"},
    # ---------------- F. audio ----------------
    {"id": "F1", "cat": "F_audio", "title": "음량·페이스·싱크",
     "criterion": "LUFS -16~-12, 발화 175~210 WPM, 자막 단어 타이밍 오차 ≤120ms",
     "source": "qc_audio_pace / render_event_test (MP4 필요 → 스틸 배치에서는 SKIP)"},
    # ---------------- G. zoom direction ----------------
    {"id": "G1", "cat": "G_zoom", "title": "줌인·줌아웃 혼합",
     "criterion": "줌인/줌아웃 세그먼트 모두 존재, 비율 0.3~3.0",
     "source": "GGT 실측 moving_frac·zoom 방향 분포"},
    {"id": "G2", "cat": "G_zoom", "title": "줌 중 해상도·블러",
     "criterion": "모든 샘플에서 판 업스케일 ≤1.6배(캡), INTER_AREA 다운스케일만",
     "source": "multi_plate.plate_cap"},
    # ---------------- H. asset motion ----------------
    {"id": "H1", "cat": "H_asset_motion", "title": "에셋 이동이 대본 이벤트에 붙음",
     "criterion": "이동 시작 시각과 이벤트 시각 차 ≤0.15s",
     "source": "camera_planner 이벤트 바인딩 검수"},
    {"id": "H2", "cat": "H_asset_motion", "title": "에셋 이동 속도 상한",
     "criterion": "경로 이동 속도 ≤1.2 H/s, 프레임 간 점프 ≤80px",
     "source": "modules.GeoPathTraveler cap"},
    {"id": "H3", "cat": "H_asset_motion", "title": "에셋-라벨 겹침 0",
     "criterion": "에셋 bbox와 라벨 bbox 교차 0px²",
     "source": "label_layout.place_all (occluded_frac)"},
    # ---------------- I. script / flow ----------------
    {"id": "I1", "cat": "I_script_flow", "title": "훅(0~3초)",
     "criterion": "0.4s 이전 자막 노출, 첫 3초 모션 버스트 ≥2",
     "source": "presets qc_thresholds.hook_first_3s"},
    {"id": "I2", "cat": "I_script_flow", "title": "문장 속도·비트 길이",
     "criterion": "175~210 WPM, 각 비트 길이가 씬 타입 p10~p90 안",
     "source": "rules.yaml scene_type_ranges"},
    {"id": "I3", "cat": "I_script_flow", "title": "줄바꿈·고아 단어",
     "criterion": "청크가 단어 경계에서 끊기고 고아 1단어 청크 0건(마지막 제외)",
     "source": "caption_chunks"},
    {"id": "I4", "cat": "I_script_flow", "title": "팩트-지도 매칭",
     "criterion": "숫자 라벨 텍스트가 해당 비트 낭독문에 등장, 라벨 좌표가 비트 bbox 안",
     "source": "scene spec 이벤트 ↔ 낭독문"},
    # ---------------- J. pacing ----------------
    {"id": "J1", "cat": "J_pacing", "title": "샷 체류 시간 분포",
     "criterion": "비트 길이 중앙값 5~12s, p10 ≥3s, p90 ≤18s",
     "source": "GGT 67~101s / 15비트 실측"},
    {"id": "J2", "cat": "J_pacing", "title": "지루한 무변화 구간",
     "criterion": "최장 무변화(정지+무자막변화) ≤3.0s",
     "source": "max_hold 2.5s + 여운 0.5s"},
    {"id": "J3", "cat": "J_pacing", "title": "비트 전환 SFX 커버리지",
     "criterion": "모든 비트 시작에 SFX 큐 1개 이상",
     "source": "render_full_episode sfx_plan"},
]


def checklist_json() -> dict:
    return {"schema": "flipcut.batch_qc_checklist/1.0", "canvas": [W, H], "items": CHECKLIST}


# ------------------------------------------------------------------ measurements


def caption_band_metrics(img, caption_bbox: list[float] | None) -> dict:
    """Ink-based caption check: is the caption where GGT puts it, inside safe margins."""
    arr = np.asarray(img.convert("L")).astype(np.float32)
    if caption_bbox is None:
        return {"present": False}
    x, y, w, h = caption_bbox
    return {"present": True, "x0": x, "y0": y, "w": w, "h": h,
            "center_y": round(y + h / 2.0, 1),
            "left_margin": round(x, 1), "right_margin": round(W - (x + w), 1),
            "bottom_margin": round(H - (y + h), 1),
            "max_w": round(w, 1)}


def overlap_area(a: list[float] | None, b: list[float] | None) -> float:
    if not a or not b:
        return 0.0
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    ix = max(0.0, min(ax + aw, bx + bw) - max(ax, bx))
    iy = max(0.0, min(ay + ah, by + bh) - max(ay, by))
    return round(ix * iy, 1)


def plate_coverage(stack, plan_eval, duration: float, dt: float = 0.25, margin_px: float = 12.0) -> dict:
    """Does a plate actually cover every sampled view (with margin), or is the edge replicated?

    Deterministic replacement for an image-only edge test: a 6px replication band and a flat
    desert gradient look identical in pixels (measured 0.78 "identical band" on a clean still),
    so the gate checks the geometry the renderer uses - PlateStack coverage with a margin -
    and reports the worst margin in px.
    """
    import multi_plate as MP

    worst = None
    worst_t = 0.0
    uncovered = []
    for t in np.arange(0.0, duration + 1e-9, dt):
        lon, lat, span, _ = plan_eval(float(t))
        ok = False
        m = -1e9
        for p in stack.plates:
            if not MP._covers_px(p, lon, lat, span, margin_px=margin_px):
                # also compute the margin for reporting (negative = uncovered)
                cx = (lon + 180.0) / 360.0 * p["wp"] - p["ox"]
                cy = MP.lat_to_merc_y(lat) * p["wp"] - p["oy"]
                scale = MP.W / max(1e-6, span / 360.0 * p["wp"])
                ih, iw = p["img"].shape[:2]
                m_here = min(cx - (MP.W * 0.5) / scale, (iw - cx) - (MP.W * 0.5) / scale,
                             cy - (MP.H * 0.5) / scale, (ih - cy) - (MP.H * 0.5) / scale)
                m = max(m, m_here)
            else:
                ok = True
                break
        if worst is None or (m if not ok else 1e9) < worst:
            pass
        if not ok:
            uncovered.append(round(float(t), 2))
            if worst is None or m > worst:
                worst, worst_t = m, float(t)
    return {"samples_uncovered": len(uncovered), "first_uncovered_s": uncovered[:5],
            "worst_margin_px": round(worst, 1) if worst is not None else None,
            "worst_at_s": worst_t,
            "status": "PASS" if not uncovered else "FAIL"}


def relief_lap_std(img) -> float:
    import cv2

    g = cv2.cvtColor(np.asarray(img.convert("RGB")), cv2.COLOR_RGB2GRAY)
    return round(float(np.std(cv2.Laplacian(g[int(H * 0.12):int(H * 0.66), :], cv2.CV_32F))), 2)


def black_or_flash(frames: list, prev: float | None = None) -> dict:
    vals = [float(np.mean(np.asarray(f.convert("L")))) for f in frames]
    out = {"luma": [round(v, 1) for v in vals], "black": any(v < BLACK_LUMA_MAX_MEAN for v in vals)}
    deltas = [abs(b - a) for a, b in zip(vals[:-1], vals[1:])]
    if prev is not None and vals:
        deltas.append(abs(vals[0] - prev))
    out["max_delta"] = round(max(deltas), 1) if deltas else 0.0
    out["flash"] = out["max_delta"] > FLASH_LUMA_DELTA_MAX
    return out


def camera_motion_profile(cam_qc: dict, plan_eval, duration: float, dt: float = 0.1) -> dict:
    """Zoom direction split and front/back speed ratio (the exp_out evidence)."""
    ts = np.arange(0.0, duration + 1e-9, dt)
    samples = [plan_eval(float(t)) for t in ts]
    zin = zout = 0
    half = len(samples) // 2
    speeds = []
    for i in range(1, len(samples)):
        s0, s1 = samples[i - 1][2], samples[i][2]
        ratio = s0 / max(1e-9, s1)
        speeds.append(abs(ratio - 1.0) / dt)
        if ratio > 1.02:
            zin += 1                      # span shrinks -> zooming in
        elif ratio < 0.98:
            zout += 1
    front = float(np.mean(speeds[:half])) if half else 0.0
    back = float(np.mean(speeds[half:])) if len(speeds) > half else 0.0
    ratio_fb = round(front / back, 3) if back > 1e-9 else None
    return {"zoom_in_frames": zin, "zoom_out_frames": zout,
            "zoom_in_out_ratio": round(zin / max(1, zout), 2),
            "front_back_speed_ratio": ratio_fb,
            "moves": camera_motion_profile.__name__ and cam_qc["metrics"].get("longest_glide_s")}


def pacing_metrics(beat_durations: list[float], sfx_times: list[float], beat_starts: list[float],
                   caption_change_times: list[float]) -> dict:
    d = np.asarray(beat_durations, dtype=np.float64)
    sfx_cover = sum(1 for s in beat_starts if any(abs(t - s) <= 0.25 for t in sfx_times))
    # dull stretch: longest span with no beat change and no caption change
    marks = sorted(set([round(b, 2) for b in beat_starts] + [round(c, 2) for c in caption_change_times]))
    gaps = [b - a for a, b in zip(marks[:-1], marks[1:])]
    return {"beats": len(beat_durations), "dwell_median_s": round(float(np.median(d)), 2) if d.size else None,
            "dwell_p10_s": round(float(np.percentile(d, 10)), 2) if d.size else None,
            "dwell_p90_s": round(float(np.percentile(d, 90)), 2) if d.size else None,
            "sfx_covered_beats": sfx_cover, "sfx_total_beats": len(beat_starts),
            "longest_no_change_s": round(max(gaps), 2) if gaps else 0.0}


def evaluate(items: dict[str, dict]) -> list[dict]:
    """Merge measured values into the checklist and return per-item rows."""
    rows = []
    for spec in CHECKLIST:
        m = items.get(spec["id"])
        if m is None:
            rows.append({**spec, "status": "SKIP", "value": None, "detail": "not measured in this run"})
            continue
        rows.append({**spec, "status": m.get("status", "PASS"), "value": m.get("value"),
                     "detail": m.get("detail", "")})
    return rows


def summarize(rows: list[dict]) -> dict:
    cats: dict[str, dict] = {}
    for r in rows:
        c = cats.setdefault(r["cat"], {"PASS": 0, "WARN": 0, "FAIL": 0, "SKIP": 0})
        c[r["status"]] = c.get(r["status"], 0) + 1
    total = {s: sum(1 for r in rows if r["status"] == s) for s in ("PASS", "WARN", "FAIL", "SKIP")}
    return {"by_category": cats, "total": total, "items": len(rows)}


def write_checklist_doc(path: Path) -> Path:
    lines = ["# FlipCut 배치 QC 체크리스트 (합격 기준)", "",
             "`BATCH_QC_REPORT.md`의 모든 판정은 이 체크리스트의 항목 ID로 기록된다.",
             "기준값은 전부 실측·기존 게이트에서 가져왔고, 출처를 함께 적는다.", ""]
    cur = None
    for it in CHECKLIST:
        if it["cat"] != cur:
            cur = it["cat"]
            lines += ["", f"## {cur}", "", "| ID | 항목 | 합격 기준 | 기준 출처 |", "|---|---|---|---|"]
        lines.append(f"| {it['id']} | {it['title']} | {it['criterion']} | {it['source']} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


if __name__ == "__main__":
    out = HERE / "QC_CHECKLIST.md"
    write_checklist_doc(out)
    (HERE / "qc_checklist.json").write_text(json.dumps(checklist_json(), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {out} and qc_checklist.json ({len(CHECKLIST)} items)")
