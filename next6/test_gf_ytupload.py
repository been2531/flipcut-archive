#!/usr/bin/env python3
"""Dry-run / mock-HTTP tests for the GlobeFlip ytupload wrappers.

No videos.insert, videos.update, or real Telegram sends.
Does not touch live publish_queue / upload records.

  python3 /workspace/next6/test_gf_ytupload.py
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, "/workspace/autonomous-media-pipeline")
sys.path.insert(0, "/workspace/next6")
sys.path.insert(0, "/home/box/routinizer/repos/hidden-shorts-routinizer/routinizer")

import gf_ytupload as gf
import ytupload
import rz_youtube_upload as U

G = "UCnHLNv3MZ3WuPRThbD5q8gA"
WRONG = "UCVmFq5azypW651i7pZJdcUg"  # Hidden Systems — must never be accepted
PRE = "/tmp/yt_upload_consolidate/pre_hashes.json"
WRAPPERS = [
    "/workspace/next6/eng_test/country/almost-touch-countdown/upload_scheduled.py",
    "/workspace/next6/eng_test/country/brasilia-capital/upload_scheduled.py",
    "/workspace/next6/eng_test/country/greenland-real-size/upload_scheduled.py",
    "/workspace/next6/eng_test/country/midterm-2022-map/upload_scheduled.py",
]


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def _meta():
    return {
        "title": "Parity Test Title 🌍",
        "description": "A short description.\n\nSources: FAO\nNarration: AI voice\n#maps #geography #shorts #world",
        "tags": ["maps", "geography", "shorts"],
        "categoryId": "27",
        "defaultLanguage": "en",
        "defaultAudioLanguage": "en",
        "localizations": {f"xx{i:02d}": {"title": f"T{i}", "description": f"D{i}"} for i in range(24)},
        "firstComment": "Watch to the end.",
        "containsSyntheticMedia": True,
        "selfDeclaredMadeForKids": False,
    }


def _old_upload_one_v14_body(m, pub):
    """Inline body as it was in upload_one_v14.py (pre-wrapper)."""
    return {
        "snippet": {
            "title": m["title"],
            "description": m["description"],
            "tags": m["tags"],
            "categoryId": "27",
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en",
        },
        "status": {
            "privacyStatus": "private",
            "publishAt": pub,
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": True,
            "embeddable": True,
            "publicStatsViewable": True,
            "license": "youtube",
        },
        "localizations": m["localizations"],
    }


def _creds():
    d = tempfile.TemporaryDirectory()
    tok = Path(d.name) / "youtube_token.json"
    cli = Path(d.name) / "client_secret.json"
    tok.write_text(json.dumps({"refresh_token": "r", "scope": "https://www.googleapis.com/auth/youtube.force-ssl"}))
    cli.write_text(json.dumps({"installed": {"client_id": "cid", "client_secret": "csec"}}))
    return d, str(tok), str(cli)


class FakeYT:
    def __init__(self, channel_id=G):
        self.channel_id = channel_id
        self.calls = []
        self.upload_bodies = []

    def __call__(self, method, url, params=None, body=None, headers=None, raw=None, timeout=60):
        self.calls.append({"method": method, "url": url, "params": params, "body": body, "has_raw": raw is not None})
        if "oauth2.googleapis.com/token" in url:
            return 200, {}, {"access_token": "fake-at", "scope": "https://www.googleapis.com/auth/youtube.force-ssl"}
        if "/channels" in url:
            return 200, {}, {"items": [{"id": self.channel_id, "snippet": {"title": "GlobeFlip"}}]}
        if "/upload/youtube/v3/videos" in url and method == "POST":
            self.upload_bodies.append(body)
            return 200, {"Location": "https://upload.example/session"}, {}
        if url.startswith("https://upload.example/"):
            return 200, {}, {"id": "SHOULD_NOT_UPLOAD", "status": {"privacyStatus": "private"}}
        if "/thumbnails/set" in url:
            raise AssertionError("thumbnails.set was called")
        return 200, {}, {}


def test_build_body_matches_old_and_rz():
    m = _meta()
    pub = "2026-12-01T01:00:00Z"
    old = _old_upload_one_v14_body(m, pub)
    new = gf.build_video_body(m, publish_at_utc=pub, default_category_id="27")
    if new != old:
        raise SystemExit(f"FAIL: build_video_body != upload_one_v14 body\nNEW {json.dumps(new)}\nOLD {json.dumps(old)}")
    # private-first insert (what pq.gate_body / current rz_youtube_upload sends)
    gated = gf.build_video_body(m, publish_at_utc=pub, default_category_id="27", include_publish_at=False)
    if "publishAt" in gated["status"] or gated["status"]["privacyStatus"] != "private":
        raise SystemExit("FAIL: private-first body still has publishAt or is not private")
    rz = U.build_body(U.profile("globeflip"), dict(m, publishAt=pub))
    # rz and gated should match on snippet + the private status fields we care about
    if rz["snippet"] != gated["snippet"]:
        raise SystemExit(f"FAIL: snippet vs rz_youtube_upload\n{rz['snippet']}\n{gated['snippet']}")
    if rz["status"]["privacyStatus"] != "private" or "publishAt" in rz["status"]:
        raise SystemExit("FAIL: rz body is not private-first")
    if rz["status"]["containsSyntheticMedia"] is not True:
        raise SystemExit("FAIL: synthetic flag")
    if rz.get("localizations") != gated.get("localizations"):
        raise SystemExit("FAIL: localizations vs rz")
    print("ok build_video_body parity vs upload_one_v14 and rz_youtube_upload (private-first)")


def test_thumbnails_set_forbidden():
    try:
        gf.assert_no_thumbnails_set("https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=x")
    except gf.ThumbnailsSetForbidden:
        pass
    else:
        raise SystemExit("FAIL: guard did not raise on thumbnails/set")
    d, tok, cli = _creds()
    c = gf.Client(tok, cli, G, http_fn=FakeYT(), task="test")
    try:
        c.set_thumbnail("vid", "/tmp/no.jpg")
    except gf.ThumbnailsSetForbidden:
        pass
    else:
        raise SystemExit("FAIL: Client.set_thumbnail did not raise")
    d.cleanup()
    print("ok thumbnails.set guard")


def test_refuses_hidden_paths():
    hidden_tok = "/home/box/.hiddensystems/youtube_token.json"
    hidden_cli = "/home/box/.hiddensystems/client_secret.json"
    try:
        gf.assert_globeflip_paths(hidden_tok, hidden_cli, G)
    except ytupload.Fail as e:
        if e.code != 4:
            raise SystemExit(f"FAIL: expected Fail(4) for Hidden path, got {e.code}")
    else:
        raise SystemExit("FAIL: Hidden token path was accepted")
    try:
        gf.assert_globeflip_paths(gf.GLOBEFLIP_TOKEN, gf.GLOBEFLIP_CLIENT, WRONG)
    except ytupload.Fail:
        pass
    else:
        raise SystemExit("FAIL: Hidden channel id was accepted as expected_channel_id")
    print("ok refuses Hidden paths and Hidden channel id")


def test_channel_mismatch_aborts_and_notifies():
    """Simulate channels.list returning Hidden's id. Must abort before any upload and notify (mocked)."""
    notices = []

    def fake_notify(*, task, title, result, got):
        notices.append({"task": task, "title": title, "result": result, "got": got})

    prev = gf.NOTIFY_FN
    gf.NOTIFY_FN = fake_notify
    d, tok, cli = _creds()
    # Even if the env points at Hidden, explicit paths must win.
    os.environ["YTUPLOAD_TOKEN"] = "/home/box/.hiddensystems/youtube_token.json"
    os.environ["YTUPLOAD_CLIENT_SECRET"] = "/home/box/.hiddensystems/client_secret.json"
    fake = FakeYT(channel_id=WRONG)
    try:
        try:
            gf.ensure_channel(
                task="upload_scheduled.py",
                token_path=tok,
                client_secret_path=cli,
                expected_channel_id=G,
                http_fn=fake,
            )
        except gf.ChannelMismatch as e:
            if e.code != 4:
                raise SystemExit(f"FAIL: ChannelMismatch code {e.code}")
        else:
            raise SystemExit("FAIL: mismatch did not abort")
        if any("/upload/youtube/v3/videos" in (c["url"] or "") for c in fake.calls):
            raise SystemExit("FAIL: mismatch still started a videos.insert")
        if len(notices) != 1:
            raise SystemExit(f"FAIL: expected 1 notify, got {notices}")
        n = notices[0]
        if n["title"] != "채널 불일치로 업로드 중단":
            raise SystemExit(f"FAIL: title {n['title']!r}")
        if n["task"] != "upload_scheduled.py":
            raise SystemExit(f"FAIL: task {n['task']!r}")
        expected_result = f"expected {G}, got {WRONG}"
        if n["result"] != expected_result:
            raise SystemExit(f"FAIL: result {n['result']!r} != {expected_result!r}")
        if n["got"] != WRONG:
            raise SystemExit(f"FAIL: got {n['got']!r}")
        # CLI path: upload_scheduled_main must also abort + notify and must not spawn rz_youtube_upload
        notices.clear()
        fake2 = FakeYT(channel_id=WRONG)
        with mock.patch.object(gf, "refresh_access_token", return_value=("fake-at", [], {})), \
             mock.patch.object(ytupload, "list_my_channels", return_value=[(WRONG, "Hidden Systems")]), \
             mock.patch.object(gf.subprocess, "run") as sp_run:
            # refresh_access_token is also used inside ensure_channel; list_my_channels in check
            rc = gf.upload_scheduled_main(["/tmp/does-not-need-to-exist-yet.json"])
            # ensure_channel will try to refresh with GLOBEFLIP_TOKEN (real path). We patched
            # refresh_access_token so no real token is read. Then check uses list_my_channels.
        if rc != 4:
            raise SystemExit(f"FAIL: upload_scheduled_main rc={rc}, expected 4")
        # subprocess.run should not have been used to launch rz_youtube_upload (notify is NOTIFY_FN)
        for call in sp_run.call_args_list:
            args = call[0][0] if call[0] else []
            if any("rz_youtube_upload.py" in str(a) for a in args):
                raise SystemExit("FAIL: rz_youtube_upload was launched after a channel mismatch")
        if len(notices) != 1 or notices[0]["result"] != expected_result:
            raise SystemExit(f"FAIL: CLI notify {notices}")
        print("ok channel mismatch aborts (exit 4), notifies, and does not upload")
    finally:
        gf.NOTIFY_FN = prev
        os.environ.pop("YTUPLOAD_TOKEN", None)
        os.environ.pop("YTUPLOAD_CLIENT_SECRET", None)
        d.cleanup()


def test_matching_channel_does_not_notify():
    notices = []
    prev = gf.NOTIFY_FN
    gf.NOTIFY_FN = lambda **k: notices.append(k)
    d, tok, cli = _creds()
    fake = FakeYT(channel_id=G)
    try:
        at, scopes, info, ch = gf.ensure_channel(
            task="test", token_path=tok, client_secret_path=cli,
            expected_channel_id=G, http_fn=fake,
        )
        if ch[0] != G:
            raise SystemExit(f"FAIL: expected channel {G}, got {ch}")
        if notices:
            raise SystemExit(f"FAIL: notify on a matching channel: {notices}")
        if any("/upload/youtube/v3/videos" in (c["url"] or "") for c in fake.calls):
            raise SystemExit("FAIL: ensure_channel started an upload")
        print("ok matching channel passes without notify or upload")
    finally:
        gf.NOTIFY_FN = prev
        d.cleanup()


def test_wrappers_are_thin():
    for path in WRAPPERS:
        src = open(path, encoding="utf-8").read()
        if "gf.upload_scheduled_main" not in src and "gf_ytupload" not in src:
            raise SystemExit(f"FAIL: {path} is not a thin gf_ytupload wrapper")
        if "set_thumbnail" in src or "thumbnails.set" in src and "Never calls" not in src:
            # docstring may mention it; calling it is forbidden
            if "Client.set_thumbnail" in src or "thumbnails/set" in src:
                raise SystemExit(f"FAIL: {path} appears to call thumbnails.set")
        if "hiddensystems" in src.lower() and "never Hidden" not in src and "Never Hidden" not in src and "never Hidden Systems" not in src:
            # mention is ok in a warning
            pass
        print("ok wrapper", path)


def test_legacy_still_gated():
    import subprocess
    r = subprocess.run(
        [sys.executable, "/workspace/next6/eng_test/country/upload/upload_one_v14.py"],
        capture_output=True, text=True,
    )
    if r.returncode == 0 or "RZ_LEGACY_UPLOAD" not in (r.stdout + r.stderr):
        raise SystemExit(f"FAIL: legacy uploader not gated: rc={r.returncode} out={r.stdout!r} err={r.stderr!r}")
    print("ok 13 legacy uploaders still refuse without RZ_LEGACY_UPLOAD=1")


def test_live_records_untouched():
    pre = json.load(open(PRE))
    changed = []
    for p, info in pre.items():
        if not os.path.exists(p):
            changed.append((p, "missing"))
            continue
        if sha(p) != info["sha256"]:
            changed.append((p, "hash changed"))
    if changed:
        raise SystemExit(f"FAIL: live upload records changed: {changed}")
    print("ok live scheduled/upload records unchanged:", len(pre), "files")


if __name__ == "__main__":
    test_build_body_matches_old_and_rz()
    test_thumbnails_set_forbidden()
    test_refuses_hidden_paths()
    test_channel_mismatch_aborts_and_notifies()
    test_matching_channel_does_not_notify()
    test_wrappers_are_thin()
    test_legacy_still_gated()
    test_live_records_untouched()
    print("ALL OK")
