#!/usr/bin/env python3
"""GlobeFlip adapter over the shared ytupload library (not a fork).

Import::

    import sys
    sys.path.insert(0, "/workspace/autonomous-media-pipeline")
    import ytupload
    sys.path.insert(0, "/workspace/next6")
    import gf_ytupload as gf

Hard rules
----------
* GlobeFlip and Hidden Systems are different YouTube channels. This adapter
  never reads YTUPLOAD_TOKEN / YTUPLOAD_CLIENT_SECRET (those could point at
  Hidden). Every call passes GlobeFlip's token, client secret, and channel id
  explicitly.
* Before any write: channels.list(mine=true) must equal
  UCnHLNv3MZ3WuPRThbD5q8gA. On mismatch, abort (exit 4), upload nothing, and
  notify Telegram.
* Never call set_thumbnail / thumbnails.set — the wrapper raises
  ThumbnailsSetForbidden.
* Live episode CLI still delegates to rz_youtube_upload.py (Routinizer
  contract: approval, QC, private-first publish gate). This file only adds
  the channel preflight and ytupload helpers.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

AMP = "/workspace/autonomous-media-pipeline"
if AMP not in sys.path:
    sys.path.insert(0, AMP)
import ytupload  # noqa: E402

# Explicit GlobeFlip credentials — never Hidden's, never env-inferred defaults.
GLOBEFLIP_TOKEN = os.path.expanduser("~/.config/shorts-labs/youtube_token.json")
GLOBEFLIP_CLIENT = os.path.expanduser("~/.config/shorts-labs/client_secret.json")
GLOBEFLIP_CHANNEL_ID = "UCnHLNv3MZ3WuPRThbD5q8gA"
NOTIFY = "/home/box/routinizer/notify_telegram.py"
RZ_UPLOADER = "/home/box/routinizer/rz_youtube_upload.py"

# Tests replace this to avoid a real Telegram send.
NOTIFY_FN = None


class ThumbnailsSetForbidden(RuntimeError):
    """Raised if anything in the GlobeFlip wrapper tries to call thumbnails.set."""


class ChannelMismatch(SystemExit):
    """Wrong YouTube channel. code is always 4."""

    def __init__(self, message, got=""):
        super().__init__(4)
        self.code = 4
        self.got = got
        self.message = message

    def __str__(self):
        return self.message


def _is_hidden_path(path):
    if not path:
        return False
    norm = os.path.abspath(os.path.expanduser(str(path))).replace("\\", "/").lower()
    return "/.hiddensystems/" in f"/{norm}/" or norm.endswith("/.hiddensystems") or "/hiddensystems/" in norm


def assert_globeflip_paths(token_path, client_secret_path, expected_channel_id):
    """Reject missing args, Hidden paths, or the wrong expected channel id."""
    if not token_path or not client_secret_path or not expected_channel_id:
        raise ytupload.Fail(4, "token_path, client_secret_path, and expected_channel_id must be passed explicitly (no shared defaults)")
    if _is_hidden_path(token_path) or _is_hidden_path(client_secret_path):
        raise ytupload.Fail(4, "refusing Hidden Systems credential path on the GlobeFlip wrapper")
    if expected_channel_id != GLOBEFLIP_CHANNEL_ID:
        raise ytupload.Fail(4, f"GlobeFlip wrappers must pass expected_channel_id={GLOBEFLIP_CHANNEL_ID}, got {expected_channel_id}")


def assert_no_thumbnails_set(*parts):
    blob = " ".join("" if p is None else str(p) for p in parts).lower()
    if "thumbnails/set" in blob or "thumbnails.set" in blob:
        raise ThumbnailsSetForbidden(
            "thumbnails.set is forbidden for GlobeFlip (set the cover in YouTube Studio; the publish gate confirms it)"
        )


def notify_channel_mismatch(task, got):
    """Send the required Telegram abort notice. Tests assign NOTIFY_FN to intercept."""
    got_s = got if isinstance(got, str) else (got or "")
    title = "채널 불일치로 업로드 중단"
    result = f"expected {GLOBEFLIP_CHANNEL_ID}, got {got_s}"
    if NOTIFY_FN is not None:
        return NOTIFY_FN(task=str(task), title=title, result=result, got=got_s)
    cmd = [
        sys.executable, NOTIFY, "send",
        "--status", "❌",
        "--title", title,
        "--bot", "GlobeFlip",
        "--task", str(task),
        "--result", result,
        "--immediate",
    ]
    subprocess.run(cmd, check=False)


def _ids_from_list(ids):
    """ids is [(id, title), ...] from list_my_channels."""
    if not ids:
        return ""
    if len(ids) == 1:
        return ids[0][0]
    return ",".join(i[0] for i in ids)


def check_channel_or_abort(access_token, *, task, expected_channel_id=GLOBEFLIP_CHANNEL_ID,
                           http_fn=None, notify=True):
    """channels.list(mine=true) must be exactly expected_channel_id. Else notify + abort (exit 4)."""
    if expected_channel_id != GLOBEFLIP_CHANNEL_ID:
        raise ytupload.Fail(4, f"GlobeFlip wrappers must pass expected_channel_id={GLOBEFLIP_CHANNEL_ID}")
    ids = ytupload.list_my_channels(access_token, http_fn=http_fn)
    got = _ids_from_list(ids)
    if not ids or ids[0][0] != expected_channel_id or len(ids) != 1:
        if notify:
            notify_channel_mismatch(task, got)
        raise ChannelMismatch(
            f"CHANNEL CHECK FAIL: expected {expected_channel_id}, token has {ids} - aborting, nothing uploaded",
            got=got,
        )
    return ids[0]


def refresh_access_token(token_path, client_secret_path, *, http_fn=None):
    """Always called with explicit GlobeFlip (or test) paths — never env defaults."""
    assert_globeflip_paths(token_path, client_secret_path, GLOBEFLIP_CHANNEL_ID)
    return ytupload.refresh_access_token(token_path, client_secret_path, http_fn=http_fn)


def ensure_channel(task, token_path=None, client_secret_path=None, expected_channel_id=None,
                   *, http_fn=None, access_token=None):
    """Refresh (if needed) and verify the token is GlobeFlip. Call before any write."""
    token_path = token_path or GLOBEFLIP_TOKEN
    client_secret_path = client_secret_path or GLOBEFLIP_CLIENT
    expected_channel_id = expected_channel_id or GLOBEFLIP_CHANNEL_ID
    # The or-defaults above are GlobeFlip constants, never Hidden / never env.
    assert_globeflip_paths(token_path, client_secret_path, expected_channel_id)
    if access_token is None:
        access_token, scopes, info = refresh_access_token(token_path, client_secret_path, http_fn=http_fn)
    else:
        scopes, info = [], {}
    ch = check_channel_or_abort(access_token, task=task, expected_channel_id=expected_channel_id, http_fn=http_fn)
    return access_token, scopes, info, ch


def build_video_body(meta, publish_at_utc=None, *, default_category_id="27", include_publish_at=True, **kwargs):
    """Delegate to ytupload.build_video_body with GlobeFlip category default 27."""
    return ytupload.build_video_body(
        meta,
        publish_at_utc=publish_at_utc,
        default_category_id=default_category_id,
        include_publish_at=include_publish_at,
        **kwargs,
    )


class Client(ytupload.Client):
    """ytupload.Client pinned to an explicit token/client/channel (no env fallback)."""

    def __init__(self, token_path, client_secret_path, expected_channel_id, *, http_fn=None, task=None):
        assert_globeflip_paths(token_path, client_secret_path, expected_channel_id)
        # Pass paths explicitly so ytupload.resolve_credential_paths never consults YTUPLOAD_* env.
        super().__init__(token_path, client_secret_path, expected_channel_id, http_fn=http_fn)
        self.task = task or sys.argv[0] or "gf_ytupload"

    def authenticate(self):
        try:
            return super().authenticate()
        except ytupload.Fail as e:
            if e.code == 4:
                got = ""
                # Try to include the id the token actually has, if the message has it.
                notify_channel_mismatch(self.task, getattr(e, "got", "") or _extract_got(str(e)))
            raise

    def upload_video(self, path, body):
        self._require_guard()
        assert_no_thumbnails_set(path, json.dumps(body) if isinstance(body, dict) else body)
        return super().upload_video(path, body)

    def update_status(self, video_id, status):
        self._require_guard()
        return super().update_status(video_id, status)

    def add_to_playlist(self, video_id, playlist_id, position=None):
        self._require_guard()
        return super().add_to_playlist(video_id, playlist_id, position=position)

    def upload_captions(self, video_id, srt_path, lang, name=None):
        self._require_guard()
        return super().upload_captions(video_id, srt_path, lang, name=name)

    def set_thumbnail(self, video_id, image_path):
        raise ThumbnailsSetForbidden(
            "thumbnails.set is forbidden for GlobeFlip (set the cover in YouTube Studio; the publish gate confirms it)"
        )


def _extract_got(msg):
    # check_channel message: "expected X, token has [(id, title)]"
    return msg


# --------------- live upload_scheduled.py CLI (same argv as before) ---------------
def upload_scheduled_main(argv=None):
    """upload_scheduled.py <meta.json> [--go] [--replace]

    Channel preflight (explicit GlobeFlip token + UCnHLNv3MZ3WuPRThbD5q8gA),
    then the existing Routinizer path: rz_youtube_upload.py. Dry-run unless --go.
    Never calls thumbnails.set.
    """
    import glob

    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.split("live upload_scheduled")[0] if False else "upload_scheduled.py <meta.json> [--go] [--replace]", file=sys.stderr)
        return 2
    meta = os.path.abspath(argv[0])
    go = "--go" in argv
    replace = "--replace" in argv
    task = meta if os.path.exists(meta) else (argv[0] if argv else "upload_scheduled.py")
    # Preflight BEFORE any upload/write (including the rz_youtube_upload child).
    try:
        ensure_channel(task=task, token_path=GLOBEFLIP_TOKEN, client_secret_path=GLOBEFLIP_CLIENT,
                       expected_channel_id=GLOBEFLIP_CHANNEL_ID)
    except ChannelMismatch as e:
        print("REFUSED:", e, file=sys.stderr)
        return 4
    except ytupload.Fail as e:
        print("REFUSED:", e, file=sys.stderr)
        return e.code

    m = json.load(open(meta, encoding="utf-8"))
    ep = os.path.dirname(meta)
    slug = os.path.basename(ep)
    _ensure_srt(m, ep, slug)
    up = os.path.join(ep, "upload.json")
    if go and os.path.exists(up) and json.load(open(up)).get("id") and not replace:
        print(
            f"REFUSED: {slug} already uploaded as {json.load(open(up))['id']} ({up}); "
            "add --replace only for an approved re-upload",
            file=sys.stderr,
        )
        return 2
    args = [sys.executable, RZ_UPLOADER, "upload", "--channel", "globeflip", "--meta", meta]
    video, thumb, slot = _ggt_package_args(ep, slug, m)
    if video:
        args += ["--video", video]
    if thumb and not m.get("thumbnail_file"):
        args += ["--thumb", thumb]
    if slot:
        args += ["--publish-at", slot]
    if not go:
        args.append("--dry-run")
    return subprocess.run(args).returncode


def _ensure_srt(m, ep, slug):
    import glob

    RZ = "/home/box/routinizer"
    SRT_DIR = "/workspace/next6/eng_test/country/upload"
    srt = m.get("captions_srt") or os.path.join(SRT_DIR, f"{slug}.en.srt")
    ggt_dir = os.path.join(ep, "ggt")
    is_ggt = (
        os.path.isfile(os.path.join(ggt_dir, "scenes.py"))
        and os.path.isfile(os.path.join(ggt_dir, "build_summary.json"))
        and not os.path.exists(os.path.join(ggt_dir, "ep_ggt.py"))
    )
    if is_ggt and not os.path.exists(srt):
        sys.path.insert(0, os.path.dirname(os.path.realpath(RZ_UPLOADER)))
        import rz_srt_from_ggt  # noqa: WPS433
        print("building EN captions:", rz_srt_from_ggt.write_for(ep), flush=True)
    if not os.path.exists(srt):
        if (
            os.path.dirname(os.path.abspath(m.get("file", ""))) == ggt_dir
            and os.path.exists(f"{ggt_dir}/episode.json")
            and os.path.exists(f"{ggt_dir}/build_ggt/timeline.json")
            and "caps" in json.load(open(f"{ggt_dir}/episode.json"))
        ):
            cmd = ["python3", f"{SRT_DIR}/gen_srt_fc.py", ggt_dir, srt]
        else:
            rs = [
                f for f in sorted(
                    glob.glob(f"{ep}/*.py") + glob.glob(f"{ep}/v*/*.py"),
                    key=os.path.getmtime, reverse=True,
                )
                if not os.path.basename(f).startswith("upload_")
                and "\nCHUNKS = {" in open(f, errors="ignore").read()
            ]
            cmd = (["/workspace/venv-map/bin/python", f"{RZ}/rz_srt_from_render.py", rs[0], srt] if rs else None)
        if cmd:
            print("building EN captions:", " ".join(cmd[1:]), flush=True)
            subprocess.run(["nice", "-n", "10"] + cmd, check=False)
        if not os.path.exists(srt):
            print("WARN: no EN .srt could be built; the unified uploader will refuse (captions required)", flush=True)


def _ggt_package_args(ep, slug, m):
    ggt_dir = os.path.join(ep, "ggt")
    is_ggt = (
        os.path.isfile(os.path.join(ggt_dir, "scenes.py"))
        and os.path.isfile(os.path.join(ggt_dir, "build_summary.json"))
        and not os.path.exists(os.path.join(ggt_dir, "ep_ggt.py"))
    )
    if m.get("file") or not is_ggt:
        return m.get("file"), m.get("thumbnail_file"), None
    pkg_path = os.path.join(ep, "package.json")
    if not os.path.exists(pkg_path):
        return None, m.get("thumbnail_file"), None
    pk = json.load(open(pkg_path, encoding="utf-8"))
    cover = pk.get("cover") or os.path.join(ep, "thumb", f"cover_{slug}.jpg")
    slot = None
    if not (m.get("publishAt") or m.get("publish_at_kst")):
        sys.path.insert(0, os.path.dirname(os.path.realpath(RZ_UPLOADER)))
        import rz_ai_queue  # noqa: WPS433
        slot = rz_ai_queue.approval_slot_utc("globeflip", slug)
    return pk.get("mp4"), cover, slot


if __name__ == "__main__":
    sys.exit(upload_scheduled_main())
