"""GlobeFlip YouTube helper — thin wrapper around the shared ytupload library.

Same public names as before: AT, api, Y. Token refresh and HTTP go through
ytupload, with GlobeFlip's own token/client paths and channel id passed
explicitly (never Hidden Systems, never YTUPLOAD_* env defaults).

Before any write (POST/PUT/DELETE/PATCH), api() verifies
channels.list(mine=true) == UCnHLNv3MZ3WuPRThbD5q8gA. On mismatch it aborts
(exit 4), uploads nothing, and sends the Telegram notice.

Never calls thumbnails.set — api() raises ThumbnailsSetForbidden.
"""
import os
import sys

sys.path.insert(0, "/workspace/autonomous-media-pipeline")
sys.path.insert(0, "/workspace/next6")
import ytupload  # noqa: E402
import gf_ytupload as gf  # noqa: E402

# Explicit GlobeFlip paths — do not use ytupload.resolve_credential_paths() env fallback.
TOKEN = os.path.expanduser("~/.config/shorts-labs/youtube_token.json")
CLIENT = os.path.expanduser("~/.config/shorts-labs/client_secret.json")
CHANNEL_ID = "UCnHLNv3MZ3WuPRThbD5q8gA"

# Keep the trailing slash: legacy callers do Y+'channels', Y+'playlistItems', Y+'videos'.
Y = ytupload.API + "/"

_AT, _SCOPES, _INFO = gf.refresh_access_token(TOKEN, CLIENT)
AT = _AT
_channel_ok = False


def _task():
    return sys.argv[0] if sys.argv else "yt_common.py"


def ensure_channel(task=None):
    """Verify the refreshed token belongs to GlobeFlip. Notify + abort on mismatch."""
    global _channel_ok
    gf.check_channel_or_abort(
        AT,
        task=task or _task(),
        expected_channel_id=CHANNEL_ID,
    )
    _channel_ok = True
    return True


def api(method, url, params=None, body=None):
    """Legacy helper. Same return shape as before: parsed JSON, or {error, msg} on HTTP error."""
    gf.assert_no_thumbnails_set(method, url)
    if str(method).upper() not in ("GET", "HEAD", "OPTIONS"):
        if not _channel_ok:
            ensure_channel()
    st, _, data = ytupload.http(
        method,
        url,
        params=params,
        body=body,
        headers={"Authorization": "Bearer " + AT, "Content-Type": "application/json"},
    )
    if st >= 400:
        msg = data.get("msg") if isinstance(data, dict) and "msg" in data else str(data)
        return {"error": st, "msg": (msg or "")[:400]}
    return data if data is not None else {}
