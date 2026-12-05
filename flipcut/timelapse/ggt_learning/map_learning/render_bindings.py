"""Read-only crosswalk from learned map-profile metrics to existing renderer specs.

No file is updated automatically: the crosswalk is explicit so a reviewer can
apply only metrics that match the existing episode schema.
"""
from __future__ import annotations

BINDINGS = {
    "brandmap": {
        "repository_branch": "origin/feat/brandmap-tts-audio",
        "renderer": "ggt_template/brandmap/build.py",
        "spec_glob": "ggt_template/brandmap/spec/*.json",
        "fields": {
            "target_item_count": "regions[].  (one region/entity beat per row)",
            "item_dwell_s": "narration.beat_min; region t_on spacing",
            "opening_to_first_item_s": "hook.hold_to and first region t_on",
            "overview_share": "outro[].arrive and caption_t",
            "asset_type_mix": "regions[].brand or display asset policy",
        },
    },
    "rankingmap": {
        "repository_branch": "origin/feat/ranking-map-1to1",
        "renderer": "flipcut/ranking_map/episode.py",
        "spec_glob": "flipcut/ranking_map/episodes/*.json",
        "fields": {
            "target_item_count": "rank[].  (one ranked geographic unit per row)",
            "item_dwell_s": "sections.rank",
            "inter_item_gap_s": "rank-section cadence / reveal timing in episode.py",
            "overview_share": "sections.intro and sections.finale",
            "metric": "source and rank[].value/unit context",
        },
    },
}


def renderer_binding(profile: str) -> dict:
    """Return a defensive copy of the current binding declaration."""
    import copy
    if profile not in BINDINGS:
        raise ValueError(f"unsupported map profile: {profile}")
    return copy.deepcopy(BINDINGS[profile])
