#!/usr/bin/env python3
"""Scheduled release (PUBLISH_AT -> status.publishAt) for the Actions upload, and its guard rails.

Empty PUBLISH_AT is the old behaviour byte for byte (private, no publishAt field).  A value is
read as KST when it has no offset, sent as UTC `...Z`, and one that cannot be honoured (not
ISO-8601, in the past, inside the 15-minute lead) stops the run before the first network call,
so a typo can never upload something that silently is not scheduled.
"""
from __future__ import annotations

import datetime as dt
import json
import runpy
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import pytest
import yaml

PKG = Path(__file__).resolve().parent.parent
ROOT = PKG.parents[2]
sys.path.insert(0, str(PKG))

import yt_private_upload as U  # noqa: E402

EP = "red_sea"
CHANNEL = "UCnHLNv3MZ3WuPRThbD5q8gA"
NOW = dt.datetime(2026, 12, 4, 7, 40, tzinfo=dt.timezone.utc)      # 2026-12-04 16:40 KST


# ------------------------------------------------------------------ pure conversion ---

def test_empty_publish_at_is_no_schedule_at_all():
    for raw in (None, "", "   "):
        assert U.publish_at_plan(raw, now=NOW) == (None, None)
    body = U.video_body(U.META[EP])
    assert "publishAt" not in body["status"] and body["status"]["privacyStatus"] == "private"


def test_a_kst_time_becomes_utc_z():
    """The one the workflow documents: 10:00 KST is 01:00Z the same day."""
    assert U.publish_at_plan("2026-12-06 10:00", now=NOW) == ("2026-12-06T01:00:00Z", "2026-12-06 10:00 KST")
    assert U.publish_at_plan("2026-12-06T10:00", now=NOW) == ("2026-12-06T01:00:00Z", "2026-12-06 10:00 KST")
    assert U.publish_at_plan("  2026-12-06 10:00  ", now=NOW) == ("2026-12-06T01:00:00Z", "2026-12-06 10:00 KST")


@pytest.mark.parametrize("raw", ["2026-12-06T10:00:00+09:00", "2026-12-06T01:00:00Z", "2026-12-06T01:00+00:00"])
def test_an_iso_value_with_an_offset_is_taken_as_written(raw):
    utc, kst = U.publish_at_plan(raw, now=NOW)
    assert utc == "2026-12-06T01:00:00Z" and kst == "2026-12-06 10:00 KST"


def test_a_past_time_is_refused():
    with pytest.raises(U.PublishAtError) as e:
        U.publish_at_plan("2026-12-03 10:00", now=NOW)
    assert "2026-12-03 10:00 KST" in str(e.value)


def test_the_lead_is_fifteen_minutes_and_the_boundary_is_allowed():
    with pytest.raises(U.PublishAtError):
        U.publish_at_plan("2026-12-04 16:54", now=NOW)          # 14 min ahead, KST
    assert U.publish_at_plan("2026-12-04 16:55", now=NOW)[0] == "2026-12-04T07:55:00Z"   # exactly 15


@pytest.mark.parametrize("raw", ["tomorrow 10am", "2026-12-06", "10:00", "2026-13-40 10:00"])
def test_a_non_iso_value_is_refused(raw):
    with pytest.raises(U.PublishAtError) as e:
        U.publish_at_plan(raw, now=NOW)
    assert "ISO-8601" in str(e.value) or "no time" in str(e.value)


def test_the_body_carries_publish_at_beside_a_private_status():
    status = U.video_body(U.META[EP], "2026-12-06T01:00:00Z")["status"]
    assert status["privacyStatus"] == "private" and status["publishAt"] == "2026-12-06T01:00:00Z"
    assert U.video_body(U.META[EP])["snippet"]["categoryId"] == "27"


# ------------------------------------------------------------------ the real main() ---

class FakeHTTP:
    """Just enough YouTube for one private upload, recording every request it was given."""

    def __init__(self, existing_titles=()):
        self.calls, self.existing_titles = [], list(existing_titles)

    def __call__(self, method, url, body=None, raw=None, headers=None, tok=None, tries=4):
        self.calls.append({"method": method, "url": url, "body": body})
        if "/channels" in url:
            item = {"id": CHANNEL, "snippet": {"customUrl": "@globeflipx"},
                    "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}
            return 200, {}, json.dumps({"items": [item]}).encode()
        if "/playlistItems" in url and method == "GET":
            items = [{"snippet": {"title": t, "resourceId": {"videoId": "old"}}} for t in self.existing_titles]
            return 200, {}, json.dumps({"items": items}).encode()
        if "/playlists" in url and method == "GET":
            return 200, {}, json.dumps({"items": [{"id": "PL1", "snippet": {"title": "Current Issues"}}]}).encode()
        if "/playlistItems" in url:
            return 200, {}, b"{}"
        if url.startswith(U.UP):
            return 200, {"Location": "https://upload.example/session"}, b""
        if url == "https://upload.example/session":
            return 201, {}, json.dumps({"id": "vid1"}).encode()
        raise AssertionError(f"unexpected call: {method} {url}")

    @property
    def session_bodies(self):
        return [c["body"] for c in self.calls if c["url"].startswith(U.UP)]


def _pass_episode(out: Path, ep: str = EP) -> None:
    """A finished render whose QC says PASS (ci_common.verdict needs all four sidecars)."""
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{ep}.mp4").write_bytes(b"\x00" * 64)
    (out / f"{ep}_qc_motion_strip.json").write_text(json.dumps(
        {"status": "PASS", "checks": [{"metric": "jerk", "value": 0.1, "status": "PASS"}]}))
    (out / f"{ep}_qc_audio_pace.json").write_text(json.dumps(
        {"status": "PASS", "checks": [{"metric": "pace", "value": 1.0, "status": "PASS"}],
         "metrics": {"speech_active_s": 55.0}}))
    (out / f"{ep}.bot_qc.json").write_text(json.dumps({"fail": []}))
    (out / f"{ep}.label_qc.json").write_text(json.dumps({"pass": True}))


def _run(monkeypatch, tmp_path, http, publish_at=None, version=""):
    out = tmp_path / "ci_out"
    _pass_episode(out)
    for k, v in {"OUT_DIR": str(out), "EPISODES": EP, "EXPECT_CHANNEL_ID": CHANNEL,
                 "YT_CLIENT_ID": "id", "YT_CLIENT_SECRET": "secret", "YT_REFRESH_TOKEN": "refresh"}.items():
        monkeypatch.setenv(k, v)
    for k, v in (("PUBLISH_AT", publish_at), ("TITLE_VERSION", version)):
        if v:
            monkeypatch.setenv(k, v)
        else:
            monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(U, "http", http)
    monkeypatch.setattr(U, "access_token", lambda: "tok")
    assert U.main() == 0                     # the file's contract: always 0 so Telegram still runs
    return json.loads((out / "upload_results.json").read_text()), out


def test_without_publish_at_the_request_body_is_the_old_one(monkeypatch, tmp_path):
    http = FakeHTTP()
    res, _ = _run(monkeypatch, tmp_path, http)
    body = http.session_bodies[0]
    assert "publishAt" not in body["status"]
    assert body["status"]["privacyStatus"] == "private" and body["status"]["containsSyntheticMedia"] is True
    assert res["publish_at"] is None
    assert res["videos"][EP]["state"] == "uploaded PRIVATE"
    assert res["videos"][EP]["id"] == "vid1"


def test_publish_at_reaches_the_insert_body_as_utc_z(monkeypatch, tmp_path):
    http = FakeHTTP()
    res, _ = _run(monkeypatch, tmp_path, http, publish_at="2030-06-01 10:00")
    status = http.session_bodies[0]["status"]
    assert status["publishAt"] == "2030-06-01T01:00:00Z" and status["privacyStatus"] == "private"
    assert res["publish_at"] == {"utc": "2030-06-01T01:00:00Z", "kst": "2030-06-01 10:00 KST"}
    assert res["videos"][EP]["state"] == "uploaded PRIVATE, scheduled 2030-06-01 10:00 KST"
    assert res["error"] is None


def test_an_off_set_iso_input_lands_on_the_same_utc_second(monkeypatch, tmp_path):
    http = FakeHTTP()
    res, _ = _run(monkeypatch, tmp_path, http, publish_at="2030-06-01T10:00:00+09:00")
    assert http.session_bodies[0]["status"]["publishAt"] == "2030-06-01T01:00:00Z"
    assert res["publish_at"]["kst"] == "2030-06-01 10:00 KST"


def test_a_refused_publish_at_makes_no_network_call_at_all(monkeypatch, tmp_path):
    http = FakeHTTP()

    def never(*a, **k):
        raise AssertionError("a refused PUBLISH_AT must not touch the network")

    out = tmp_path / "ci_out"
    _pass_episode(out)
    for k, v in {"OUT_DIR": str(out), "EPISODES": EP, "EXPECT_CHANNEL_ID": CHANNEL,
                 "YT_CLIENT_ID": "id", "YT_CLIENT_SECRET": "secret", "YT_REFRESH_TOKEN": "refresh",
                 "PUBLISH_AT": "2020-01-01 10:00"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(U, "http", http)
    monkeypatch.setattr(U, "access_token", never)
    assert U.main() == 0
    res = json.loads((out / "upload_results.json").read_text())
    assert res["videos"] == {} and res["publish_at"] is None
    assert "nothing uploaded" in res["error"] and "2020-01-01 10:00 KST" in res["error"]
    assert http.calls == []


def test_a_typo_blocks_the_upload_instead_of_uploading_unscheduled(monkeypatch, tmp_path):
    http = FakeHTTP()
    res, _ = _run(monkeypatch, tmp_path, http, publish_at="tomorrow 10am")
    assert http.calls == [] and res["videos"] == {}
    assert "not ISO-8601" in res["error"]


def test_an_episode_already_on_the_channel_is_not_reuploaded_and_keeps_its_schedule(monkeypatch, tmp_path):
    http = FakeHTTP(existing_titles=[U.META[EP]["title"]])
    res, _ = _run(monkeypatch, tmp_path, http, publish_at="2030-06-01 10:00")
    assert http.session_bodies == []
    assert res["videos"][EP]["state"].startswith("already on the channel")
    assert "its release schedule was NOT changed" in res["videos"][EP]["state"]


# ------------------------------------------------------------------ Telegram one-liner ---

def _notify(monkeypatch, tmp_path, up: dict) -> str:
    """Run ci_notify.py as the workflow does, with the Telegram call captured instead of sent."""
    out = tmp_path / "ci_out"
    _pass_episode(out)
    (out / "upload_results.json").write_text(json.dumps(up))
    for k, v in {"TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_CHAT_ID": "c", "RUN_URL": "https://example/run/1",
                 "OUT_DIR": str(out), "EPISODES": EP, "JOB_STATUS": "success",
                 "RUN_EVENT": "workflow_dispatch", "UPLOAD_ENABLED": "true",
                 "PYTHONPATH": str(PKG)}.items():
        monkeypatch.setenv(k, v)
    sent = []

    class _Resp:
        status = 200

    def fake_urlopen(req, timeout=None):
        sent.append(req)
        return _Resp()

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(urllib.request, "Request",
                        lambda url, data=None, headers=None, method=None: type(
                            "R", (), {"url": url, "data": data})())
    runpy.run_path(str(PKG / "ci_notify.py"), run_name="__main__")
    assert sent, "ci_notify sent nothing"
    blob = b"".join(r.data for r in sent).decode("utf-8")
    return urllib.parse.unquote_plus(blob)


def test_telegram_says_the_video_publishes_itself(monkeypatch, tmp_path):
    up = {"videos": {EP: {"id": "vid1", "state": "uploaded PRIVATE, scheduled 2030-06-01 10:00 KST",
                          "studio": "https://studio/1"}},
          "playlist": None, "error": None,
          "publish_at": {"utc": "2030-06-01T01:00:00Z", "kst": "2030-06-01 10:00 KST"}}
    text = _notify(monkeypatch, tmp_path, up)
    assert "next: it publishes itself at 2030-06-01 10:00 KST" in text


def test_telegram_keeps_the_studio_reminder_without_a_schedule(monkeypatch, tmp_path):
    up = {"videos": {EP: {"id": "vid1", "state": "uploaded PRIVATE", "studio": "https://studio/1"}},
          "playlist": None, "error": None, "publish_at": None}
    text = _notify(monkeypatch, tmp_path, up)
    assert "make them public yourself" in text and "publishes itself" not in text


# ------------------------------------------------------------------ workflow wiring ---

def _definition() -> Path:
    """The workflow as this branch ships it: the draft when .github/workflows is out of the App token's reach."""
    draft = PKG / "docs" / "pr25-rerender.yml.draft"
    return draft if draft.exists() else ROOT / ".github" / "workflows" / "pr25-rerender.yml"


def test_publish_at_is_an_optional_dispatch_input_defaulting_to_private():
    wf = yaml.safe_load(_definition().read_text())
    field = wf[True]["workflow_dispatch"]["inputs"]["publish_at"]
    assert field["default"] == "" and field["required"] is False
    assert "KST" in field["description"] and "15 min" in field["description"]


def test_publish_at_reaches_the_uploader_through_the_environment_not_the_shell():
    wf = yaml.safe_load(_definition().read_text())
    upload = [s for s in wf["jobs"]["publish_and_notify"]["steps"] if "yt_private_upload.py" in (s.get("run") or "")]
    assert len(upload) == 1
    assert upload[0]["env"]["PUBLISH_AT"] == "${{ github.event.inputs.publish_at }}"
    assert "publish_at" not in upload[0]["run"]


def test_the_header_no_longer_claims_publishat_is_never_sent():
    text = _definition().read_text()
    assert "publishAt is never sent" not in text
    assert "status.publishAt" in text.split("jobs:")[0]
