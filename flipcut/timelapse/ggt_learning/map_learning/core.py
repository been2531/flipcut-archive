"""Deterministic shared core for map-format reference analysis.

This module turns reviewed timestamp annotations into reusable profile metrics.
It deliberately does not infer semantic facts or rewrite renderer specs: human-
verified labels and locations remain the source of truth.
"""
from __future__ import annotations

import json
import statistics
from collections import Counter
from pathlib import Path
from typing import Any

from .render_bindings import renderer_binding

SCHEMA = "flipcut.map_reference_learning/1.0"
PROFILES = {"brandmap", "rankingmap"}
CUE_TIME_FIELDS = (
    "region_start_s", "logo_start_s", "voice_start_s", "voice_end_s",
    "caption_start_s", "caption_end_s",
)
CAPTION_RELATIONS = {"verbatim", "faithful_paraphrase", "partial", "mismatch", "none", "unknown"}
CAMERA_MOVEMENTS = {"pan", "zoom_in", "zoom_out", "pan_zoom", "cut", "hold", "other"}
CAMERA_EVIDENCE = {"pixel_measured", "frame_estimated", "model_estimate", "unknown"}
DISPLAY_MODES = {"single", "sequence", "cluster", "hero_plus_count", "callout", "unknown"}


class ManifestError(ValueError):
    """Raised when a reference manifest is incomplete or internally inconsistent."""


def _number(value: Any, label: str, *, minimum: float = 0.0) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ManifestError(f"{label} must be numeric") from exc
    if parsed < minimum:
        raise ManifestError(f"{label} must be >= {minimum}")
    return parsed


def _validate_cues(cues: Any, where: str, duration: float) -> None:
    """Validate optional, reviewer-annotated presentation and sync observations."""
    if cues is None:
        return
    if not isinstance(cues, dict):
        raise ManifestError(f"{where}.cues must be an object")
    times: dict[str, float] = {}
    for field in CUE_TIME_FIELDS:
        if field in cues:
            times[field] = _number(cues[field], f"{where}.cues.{field}")
            if times[field] > duration + 0.05:
                raise ManifestError(f"{where}.cues.{field} must fit the video duration")
    for start, end in (("voice_start_s", "voice_end_s"), ("caption_start_s", "caption_end_s")):
        if start in times and end in times and times[end] <= times[start]:
            raise ManifestError(f"{where}.cues.{end} must be later than {start}")
    for field in ("voice_text", "caption_text", "caption_position", "caption_treatment", "readability"):
        if field in cues and not isinstance(cues[field], str):
            raise ManifestError(f"{where}.cues.{field} must be a string")
    relation = cues.get("caption_relation")
    if relation is not None and relation not in CAPTION_RELATIONS:
        raise ManifestError(f"{where}.cues.caption_relation must be one of {', '.join(sorted(CAPTION_RELATIONS))}")
    if "caption_line_count" in cues:
        count = cues["caption_line_count"]
        if not isinstance(count, int) or not 1 <= count <= 3:
            raise ManifestError(f"{where}.cues.caption_line_count must be an integer from 1 to 3")


def _validate_camera_segments(segments: Any, where: str, duration: float) -> None:
    """Validate optional, reviewer-annotated camera observations."""
    if segments is None:
        return
    if not isinstance(segments, list):
        raise ManifestError(f"{where}.camera_segments must be a list")
    previous_start = -1.0
    for index, segment in enumerate(segments):
        at = f"{where}.camera_segments[{index}]"
        if not isinstance(segment, dict):
            raise ManifestError(f"{at} must be an object")
        start = _number(segment.get("start_s"), f"{at}.start_s")
        end = _number(segment.get("end_s"), f"{at}.end_s", minimum=0.001)
        if end <= start or end > duration + 0.05:
            raise ManifestError(f"{at} must have end_s > start_s and fit the video duration")
        if start < previous_start:
            raise ManifestError(f"{where}.camera_segments must be ordered by start_s")
        previous_start = start
        if segment.get("movement") not in CAMERA_MOVEMENTS:
            raise ManifestError(f"{at}.movement must be one of {', '.join(sorted(CAMERA_MOVEMENTS))}")
        if segment.get("evidence_quality") not in CAMERA_EVIDENCE:
            raise ManifestError(f"{at}.evidence_quality must be one of {', '.join(sorted(CAMERA_EVIDENCE))}")
        for first, second in (("from_scale", "to_scale"), ("from_center", "to_center")):
            if (first in segment) != (second in segment):
                raise ManifestError(f"{at}.{first} and {second} must be provided together")
        for field in ("from_scale", "to_scale"):
            if field in segment:
                _number(segment[field], f"{at}.{field}", minimum=0.001)
        for field in ("from_center", "to_center"):
            if field in segment:
                point = segment[field]
                if not isinstance(point, list) or len(point) != 2:
                    raise ManifestError(f"{at}.{field} must be [longitude, latitude]")
                lon = _number(point[0], f"{at}.{field}[0]", minimum=-180)
                lat = _number(point[1], f"{at}.{field}[1]", minimum=-90)
                if lon > 180 or lat > 90:
                    raise ManifestError(f"{at}.{field} coordinates are out of range")
        if "subject_key" in segment and not isinstance(segment["subject_key"], str):
            raise ManifestError(f"{at}.subject_key must be a string")


def _cue_offsets(cues: dict[str, Any]) -> dict[str, float]:
    """Return observed cue offsets; positive values mean the second event is later."""
    pairs = {
        "voice_minus_logo_start_s": ("voice_start_s", "logo_start_s"),
        "voice_minus_caption_start_s": ("voice_start_s", "caption_start_s"),
        "caption_end_minus_voice_end_s": ("caption_end_s", "voice_end_s"),
        "logo_minus_region_start_s": ("logo_start_s", "region_start_s"),
    }
    return {name: round(float(cues[later]) - float(cues[earlier]), 3)
            for name, (later, earlier) in pairs.items()
            if later in cues and earlier in cues}


def validate_manifest(data: dict[str, Any]) -> dict[str, Any]:
    """Validate references and ordered annotations without mutating ``data``."""
    if data.get("schema") != SCHEMA:
        raise ManifestError(f"schema must be {SCHEMA!r}")
    profile = data.get("profile")
    if profile not in PROFILES:
        raise ManifestError(f"profile must be one of {', '.join(sorted(PROFILES))}")
    refs = data.get("references")
    if not isinstance(refs, list) or not refs:
        raise ManifestError("references must be a non-empty list")
    seen: set[str] = set()
    for idx, ref in enumerate(refs):
        where = f"references[{idx}]"
        if not isinstance(ref, dict):
            raise ManifestError(f"{where} must be an object")
        rid = str(ref.get("id", "")).strip()
        if not rid or rid in seen:
            raise ManifestError(f"{where}.id must be non-empty and unique")
        seen.add(rid)
        for field in ("title", "url"):
            if not str(ref.get(field, "")).strip():
                raise ManifestError(f"{where}.{field} is required")
        duration = _number(ref.get("duration_s"), f"{where}.duration_s", minimum=0.01)
        items = ref.get("items")
        if not isinstance(items, list) or not items:
            raise ManifestError(f"{where}.items must contain reviewed item annotations")
        previous_start = -1.0
        previous_rank = None
        for j, item in enumerate(items):
            item_where = f"{where}.items[{j}]"
            if not isinstance(item, dict):
                raise ManifestError(f"{item_where} must be an object")
            start = _number(item.get("start_s"), f"{item_where}.start_s")
            end = _number(item.get("end_s"), f"{item_where}.end_s", minimum=0.001)
            if end <= start or end > duration + 0.05:
                raise ManifestError(f"{item_where} must have end_s > start_s and fit the video duration")
            if start < previous_start:
                raise ManifestError(f"{where}.items must be ordered by start_s")
            previous_start = start
            if not str(item.get("label", "")).strip():
                raise ManifestError(f"{item_where}.label is required")
            _validate_cues(item.get("cues"), item_where, duration)
            if profile == "brandmap":
                if not str(item.get("location", "")).strip():
                    raise ManifestError(f"{item_where}.location is required for brandmap")
                if "location_key" in item and not str(item["location_key"]).strip():
                    raise ManifestError(f"{item_where}.location_key must be non-empty")
                if item.get("display_mode") is not None and item["display_mode"] not in DISPLAY_MODES:
                    raise ManifestError(f"{item_where}.display_mode must be one of {', '.join(sorted(DISPLAY_MODES))}")
            else:
                rank = item.get("rank")
                if not isinstance(rank, int) or rank < 1:
                    raise ManifestError(f"{item_where}.rank must be a positive integer")
                if previous_rank is not None and rank == previous_rank:
                    raise ManifestError(f"{where}.items must not repeat adjacent ranks")
                previous_rank = rank
                if "value" not in item:
                    raise ManifestError(f"{item_where}.value is required for rankingmap")
                if not str(item.get("location", "")).strip():
                    raise ManifestError(f"{item_where}.location is required for rankingmap")
        _validate_camera_segments(ref.get("camera_segments"), where, duration)
        overview = ref.get("overview")
        if overview is not None:
            if not isinstance(overview, dict):
                raise ManifestError(f"{where}.overview must be an object")
            start = _number(overview.get("start_s"), f"{where}.overview.start_s")
            end = _number(overview.get("end_s"), f"{where}.overview.end_s", minimum=0.001)
            if end <= start or end > duration + 0.05:
                raise ManifestError(f"{where}.overview must fit the video duration")
    return data


def _quantiles(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"p10": None, "median": None, "p90": None}
    values = sorted(values)

    def quantile(p: float) -> float:
        if len(values) == 1:
            return values[0]
        pos = (len(values) - 1) * p
        lo = int(pos)
        hi = min(lo + 1, len(values) - 1)
        frac = pos - lo
        return values[lo] * (1 - frac) + values[hi] * frac

    return {k: round(quantile(p), 3) for k, p in (("p10", .1), ("median", .5), ("p90", .9))}


def analyze_manifest(data: dict[str, Any]) -> dict[str, Any]:
    """Aggregate audited per-video annotations into an advisory profile."""
    validate_manifest(data)
    profile = data["profile"]
    videos = []
    all_dwells: list[float] = []
    all_gaps: list[float] = []
    item_counts: list[int] = []
    overview_shares: list[float] = []
    camera_zoom_factors: list[float] = []
    camera_zoom_by_quality: dict[str, list[float]] = {}
    location_unit_sizes: list[int] = []
    camera_segment_count = 0
    cue_offsets: dict[str, list[float]] = {}
    cue_item_count = 0
    caption_relations: Counter[str] = Counter()
    caption_positions: Counter[str] = Counter()
    caption_treatments: Counter[str] = Counter()
    for ref in data["references"]:
        items = ref["items"]
        duration = float(ref["duration_s"])
        starts = [float(x["start_s"]) for x in items]
        dwells = [float(x["end_s"]) - float(x["start_s"]) for x in items]
        gaps = [max(0.0, starts[i + 1] - float(items[i]["end_s"]))
                for i in range(len(items) - 1)]
        all_dwells.extend(dwells)
        all_gaps.extend(gaps)
        item_counts.append(len(items))
        overview = ref.get("overview")
        overview_s = (float(overview["end_s"]) - float(overview["start_s"])) if overview else 0.0
        overview_shares.append(overview_s / duration)
        camera_rows = []
        for segment in ref.get("camera_segments", []):
            start_s = float(segment["start_s"])
            end_s = float(segment["end_s"])
            camera_segment_count += 1
            camera_row = {
                "start_s": round(start_s, 3), "end_s": round(end_s, 3),
                "duration_s": round(end_s - start_s, 3),
                "movement": segment["movement"],
                "evidence_quality": segment["evidence_quality"],
            }
            if "from_scale" in segment:
                factor = float(segment["to_scale"]) / float(segment["from_scale"])
                camera_row.update({
                    "from_scale": float(segment["from_scale"]),
                    "to_scale": float(segment["to_scale"]),
                    "zoom_factor": round(factor, 3),
                })
                camera_zoom_factors.append(factor)
                camera_zoom_by_quality.setdefault(segment["evidence_quality"], []).append(factor)
            if "from_center" in segment:
                camera_row["from_center"] = segment["from_center"]
                camera_row["to_center"] = segment["to_center"]
            if segment.get("subject_key"):
                camera_row["subject_key"] = segment["subject_key"]
            camera_rows.append(camera_row)
        location_groups: dict[str, dict[str, Any]] = {}
        if profile == "brandmap":
            for item in items:
                key = str(item.get("location_key") or item["location"]).strip().casefold()
                group = location_groups.setdefault(key, {
                    "unit_key": str(item.get("location_key") or item["location"]).strip(),
                    "name": item["location"], "item_count": 0, "labels": [],
                    "display_mode_counts": Counter(),
                })
                group["item_count"] += 1
                group["labels"].append(item["label"])
                if item.get("display_mode"):
                    group["display_mode_counts"][item["display_mode"]] += 1
            location_unit_sizes.extend(group["item_count"] for group in location_groups.values())
        ref_offsets: dict[str, list[float]] = {}
        for item in items:
            cues = item.get("cues")
            if not cues:
                continue
            cue_item_count += 1
            for name, offset in _cue_offsets(cues).items():
                ref_offsets.setdefault(name, []).append(offset)
                cue_offsets.setdefault(name, []).append(offset)
            for field, counter in (("caption_relation", caption_relations),
                                   ("caption_position", caption_positions),
                                   ("caption_treatment", caption_treatments)):
                if cues.get(field):
                    counter[cues[field]] += 1
        row: dict[str, Any] = {
            "id": ref["id"], "title": ref["title"], "url": ref["url"],
            "duration_s": round(duration, 3), "item_count": len(items),
            "items_per_minute": round(len(items) * 60 / duration, 3),
            "opening_to_first_item_s": round(starts[0], 3),
            "item_dwell_s": _quantiles(dwells), "inter_item_gap_s": _quantiles(gaps),
            "overview_s": round(overview_s, 3),
            "overview_share": round(overview_s / duration, 4),
            "cue_annotated_items": sum(bool(x.get("cues")) for x in items),
            "cue_sync_offsets_s": {k: _quantiles(v) for k, v in sorted(ref_offsets.items())},
            "camera_segment_count": len(camera_rows),
            "camera_zoom_factor": _quantiles([x["zoom_factor"] for x in camera_rows if "zoom_factor" in x]),
            "camera_segments": camera_rows,
        }
        if profile == "brandmap":
            row["location_units"] = [
                {"unit_key": group["unit_key"], "name": group["name"],
                 "item_count": group["item_count"], "labels": group["labels"],
                 "display_mode_counts": dict(sorted(group["display_mode_counts"].items()))}
                for _, group in sorted(location_groups.items())]
            row["unit_density"] = {
                "location_unit_count": len(location_groups),
                "multi_entity_unit_count": sum(size > 1 for size in (g["item_count"] for g in location_groups.values())),
                "items_per_unit": _quantiles([g["item_count"] for g in location_groups.values()]),
                "max_items_in_unit": max((g["item_count"] for g in location_groups.values()), default=0),
            }
            row["ordered_entities"] = [
                {"label": x["label"], "location": x["location"],
                 "start_s": round(float(x["start_s"]), 3),
                 "end_s": round(float(x["end_s"]), 3),
                 "dwell_s": round(float(x["end_s"]) - float(x["start_s"]), 3),
                 "asset_type": x.get("asset_type", "text")}
                for x in items]
        else:
            ranks = [int(x["rank"]) for x in items]
            row["rank_direction"] = "ascending" if len(ranks) < 2 or ranks[-1] >= ranks[0] else "descending"
            row["ranks_monotonic"] = all(ranks[i] <= ranks[i + 1] for i in range(len(ranks) - 1)) or all(
                ranks[i] >= ranks[i + 1] for i in range(len(ranks) - 1))
            row["metric"] = ref.get("metric", data.get("metric", ""))
            row["ordered_ranks"] = [
                {"rank": int(x["rank"]), "label": x["label"], "location": x["location"],
                 "value": x["value"], "start_s": round(float(x["start_s"]), 3),
                 "end_s": round(float(x["end_s"]), 3)} for x in items]
        videos.append(row)
    duration_values = [float(ref["duration_s"]) for ref in data["references"]]
    result = {
        "schema": SCHEMA,
        "profile": profile,
        "topic_family": data.get("topic_family", ""),
        "references_analyzed": len(videos),
        "videos": videos,
        "renderer_binding": renderer_binding(profile),
        "suggested_profile": {
            "target_item_count": int(statistics.median(item_counts)),
            "item_dwell_s": _quantiles(all_dwells),
            "inter_item_gap_s": _quantiles(all_gaps),
            "duration_s": _quantiles(duration_values),
            "overview_share": _quantiles(overview_shares),
            "cue_annotated_item_coverage": round(cue_item_count / sum(item_counts), 4),
            "cue_sync_offsets_s": {k: _quantiles(v) for k, v in sorted(cue_offsets.items())},
            "caption_relation_counts": dict(sorted(caption_relations.items())),
            "caption_position_counts": dict(sorted(caption_positions.items())),
            "caption_treatment_counts": dict(sorted(caption_treatments.items())),
            "camera_segment_count": camera_segment_count,
            "camera_zoom_factor": _quantiles(camera_zoom_factors),
            "camera_zoom_factor_by_quality": {
                quality: _quantiles(values) for quality, values in sorted(camera_zoom_by_quality.items())},
            "evidence_policy": "advisory only; requires review before renderer spec changes",
        },
    }
    if profile == "brandmap":
        result["suggested_profile"]["items_per_location_unit"] = _quantiles(location_unit_sizes)
    if profile == "rankingmap":
        result["suggested_profile"]["metric"] = data.get("metric", "")
        result["suggested_profile"]["direction"] = data.get("direction", "")
    return result


def report_markdown(result: dict[str, Any]) -> str:
    """Produce a compact human-readable report with provenance links."""
    label = "위치형 엔티티맵" if result["profile"] == "brandmap" else "랭킹맵"
    lines = [f"# {label} 레퍼런스 분석", "",
             f"- 주제군: {result.get('topic_family') or '미지정'}",
             f"- 분석 표본: {result['references_analyzed']}편",
             "- 수치는 검토된 시간 주석과 선택 카메라 관찰에서 계산합니다. 렌더 스펙 자동 변경은 하지 않습니다.", "",
             "## 영상별 측정", "",
             "| 영상 | 항목 수 | 길이 | 항목/분 | 이름 노출 중앙값 | 전체 지도 비중 |",
             "|---|---:|---:|---:|---:|---:|"]
    for v in result["videos"]:
        lines.append(f"| [{v['title']}]({v['url']}) | {v['item_count']} | {v['duration_s']:.1f}s | "
                     f"{v['items_per_minute']:.1f} | {v['item_dwell_s']['median']:.2f}s | {v['overview_share']:.1%} |")
    camera_rows = [(v, segment) for v in result["videos"] for segment in v.get("camera_segments", [])]
    if camera_rows:
        lines += ["", "## 카메라 이동·줌 관찰", "",
                  "줌 배율은 overview 기준의 상대 배율입니다. `model_estimate`와 `frame_estimated`는 픽셀 계측값으로 취급하지 않습니다.", ""]
        for video, segment in camera_rows:
            zoom = f", {segment['zoom_factor']:.2f}×" if "zoom_factor" in segment else ""
            subject = f", {segment['subject_key']}" if segment.get("subject_key") else ""
            lines.append(f"- {video['title']} {segment['start_s']:.2f}–{segment['end_s']:.2f}s: "
                         f"{segment['movement']}{zoom}, 근거 `{segment['evidence_quality']}`{subject}")
    if result["profile"] == "brandmap":
        lines += ["", "## 행정구역별 후보 밀도", "",
                  "후보 개수 요약이며, 화면에서 동시에 배치 가능한 개수는 아닙니다. 표시 용량은 폴리곤의 실제 화면 면적과 로고 충돌 검사로 별도 산정해야 합니다.", ""]
        for video in result["videos"]:
            units = ", ".join(f"{unit['name']} {unit['item_count']}개" for unit in video.get("location_units", []))
            density = video["unit_density"]
            lines.append(f"- {video['title']}: {density['location_unit_count']}개 지역, "
                         f"복수 후보 지역 {density['multi_entity_unit_count']}개, 최대 {density['max_items_in_unit']}개/지역 — {units}")
    p = result["suggested_profile"]
    lines += ["", "## 제안 프로필", "",
              f"- 기준 항목 수(중앙값): {p['target_item_count']}",
              f"- 항목 노출시간 p10 / 중앙값 / p90: {p['item_dwell_s']['p10']} / {p['item_dwell_s']['median']} / {p['item_dwell_s']['p90']}초",
              f"- 전체 지도 노출 비중 중앙값: {p['overview_share']['median']}",
              f"- 주석된 카메라 구간: {p['camera_segment_count']}개; 상대 줌 배율 중앙값: {p['camera_zoom_factor']['median']}",
              f"- 음성·로고·자막 큐 주석 커버리지: {p['cue_annotated_item_coverage']:.1%}",
              "- 이 프로필은 제작 실험용 초기값입니다. 표본 범위와 작은 표본 수를 함께 고려해 검토 후 적용하세요.",
              "- 큐 오프셋과 자막 표현은 검토자가 표기한 관찰값의 요약이며, 권장 타이밍이나 자연스러움 점수가 아닙니다.",
              f"- 기준 브랜치: `{result['renderer_binding']['repository_branch']}`",
              f"- 기존 렌더러: `{result['renderer_binding']['renderer']}`",
              f"- 기존 입력 스펙: `{result['renderer_binding']['spec_glob']}`",
              "- 분석 결과는 렌더 스펙을 자동으로 덮어쓰지 않습니다.", "",
              "## 관찰 데이터", ""]
    for v in result["videos"]:
        lines.append(f"- {v['id']}: {v['title']} — {v['url']}")
    return "\n".join(lines) + "\n"


def load_json(path: str | Path) -> dict[str, Any]:
    return validate_manifest(json.loads(Path(path).read_text(encoding="utf-8")))
