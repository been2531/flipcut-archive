import copy

import pytest

from flipcut.timelapse.ggt_learning.map_learning.core import (
    ManifestError, SCHEMA, analyze_manifest, validate_manifest,
)


def brand_manifest():
    return {
        "schema": SCHEMA,
        "profile": "brandmap",
        "topic_family": "sports-stars",
        "references": [{
            "id": "sample-brandmap", "title": "Sample", "url": "https://example.test/v",
            "duration_s": 12,
            "items": [
                {"label": "A Player", "location": "Osaka", "start_s": 2, "end_s": 3,
                 "asset_type": "portrait"},
                {"label": "B Player", "location": "Tokyo", "start_s": 3.5, "end_s": 5,
                 "asset_type": "team_mark"},
            ],
            "overview": {"start_s": 10, "end_s": 12},
        }],
    }


def rank_manifest():
    return {
        "schema": SCHEMA,
        "profile": "rankingmap", "topic_family": "population",
        "metric": "population", "direction": "descending",
        "references": [{
            "id": "sample-rank", "title": "Sample ranking", "url": "https://example.test/r",
            "duration_s": 8,
            "items": [
                {"rank": 1, "label": "A", "location": "Region A", "value": 100,
                 "start_s": 1, "end_s": 2},
                {"rank": 2, "label": "B", "location": "Region B", "value": 80,
                 "start_s": 2, "end_s": 3},
            ],
        }],
    }


def test_brandmap_profile_aggregates_dwell_and_overview():
    result = analyze_manifest(brand_manifest())
    assert result["profile"] == "brandmap"
    assert result["renderer_binding"]["repository_branch"] == "origin/feat/brandmap-tts-audio"
    assert result["renderer_binding"]["renderer"] == "ggt_template/brandmap/build.py"
    assert result["renderer_binding"]["spec_glob"] == "ggt_template/brandmap/spec/*.json"
    assert result["suggested_profile"]["target_item_count"] == 2
    assert result["videos"][0]["item_dwell_s"]["median"] == 1.25
    assert result["videos"][0]["overview_share"] == pytest.approx(1 / 6, abs=0.0001)
    assert result["videos"][0]["ordered_entities"][0]["asset_type"] == "portrait"


def test_cue_annotations_measure_observed_sync_without_scoring_it():
    data = brand_manifest()
    data["references"][0]["items"][0]["cues"] = {
        "region_start_s": 1.8, "logo_start_s": 2.0,
        "voice_start_s": 2.1, "voice_end_s": 2.8,
        "caption_start_s": 1.9, "caption_end_s": 3.0,
        "voice_text": "A Player in Osaka", "caption_text": "A Player — Osaka",
        "caption_relation": "faithful_paraphrase", "caption_position": "lower band",
        "caption_treatment": "white text with dark outline", "caption_line_count": 1,
        "readability": "clear",
    }
    result = analyze_manifest(data)
    video = result["videos"][0]
    assert video["cue_annotated_items"] == 1
    assert video["cue_sync_offsets_s"]["voice_minus_logo_start_s"]["median"] == 0.1
    assert video["cue_sync_offsets_s"]["voice_minus_caption_start_s"]["median"] == 0.2
    assert video["cue_sync_offsets_s"]["caption_end_minus_voice_end_s"]["median"] == 0.2
    assert result["suggested_profile"]["cue_annotated_item_coverage"] == 0.5
    assert result["suggested_profile"]["caption_relation_counts"] == {"faithful_paraphrase": 1}


def test_rejects_invalid_caption_relation():
    data = brand_manifest()
    data["references"][0]["items"][0]["cues"] = {"caption_relation": "looks-good"}
    with pytest.raises(ManifestError, match="caption_relation"):
        validate_manifest(data)


def test_rankingmap_profile_preserves_rank_and_metric():
    result = analyze_manifest(rank_manifest())
    video = result["videos"][0]
    assert result["renderer_binding"]["repository_branch"] == "origin/feat/ranking-map-1to1"
    assert result["renderer_binding"]["renderer"] == "flipcut/ranking_map/episode.py"
    assert result["renderer_binding"]["spec_glob"] == "flipcut/ranking_map/episodes/*.json"
    assert video["metric"] == "population"
    assert video["ranks_monotonic"] is True
    assert [x["rank"] for x in video["ordered_ranks"]] == [1, 2]
    assert result["suggested_profile"]["direction"] == "descending"


def test_rejects_brandmap_event_without_location():
    data = brand_manifest()
    del data["references"][0]["items"][0]["location"]
    with pytest.raises(ManifestError, match="location"):
        validate_manifest(data)


def test_rejects_inconsistent_timing():
    data = brand_manifest()
    data["references"][0]["items"][1]["start_s"] = 1.5
    with pytest.raises(ManifestError, match="ordered by start_s"):
        validate_manifest(data)


def test_analysis_is_deterministic():
    data = brand_manifest()
    assert analyze_manifest(data) == analyze_manifest(copy.deepcopy(data))
