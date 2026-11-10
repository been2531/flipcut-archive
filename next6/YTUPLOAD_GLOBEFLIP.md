# GlobeFlip wrappers around shared `ytupload`

The shared library lives in the Hidden Systems repo
(`/workspace/autonomous-media-pipeline/ytupload`, commit 6ddb3b8) and is
**not** modified here. Import:

```python
import sys
sys.path.insert(0, "/workspace/autonomous-media-pipeline")
import ytupload
sys.path.insert(0, "/workspace/next6")
import gf_ytupload as gf
```

Every GlobeFlip call passes, explicitly:

- token: `~/.config/shorts-labs/youtube_token.json`
- client: `~/.config/shorts-labs/client_secret.json`
- expected channel: `UCnHLNv3MZ3WuPRThbD5q8gA`

No `YTUPLOAD_TOKEN` / `YTUPLOAD_CLIENT_SECRET` fallback (those could be Hidden's).
Hidden credential paths and Hidden's channel id are rejected.

Before any write: `channels.list(mine=true)` must equal that id. On mismatch
the wrapper aborts (exit 4), uploads nothing, and runs
`notify_telegram.py send --status ❌ --title "채널 불일치로 업로드 중단" ... --immediate`.

`set_thumbnail` / `thumbnails.set` raises `ThumbnailsSetForbidden`.

Live `upload_scheduled.py` still shells out to `rz_youtube_upload.py` after the
preflight, so Routinizer (topic approval, QC, private-first publish gate,
never-twice) stays in force. The 13 legacy batch uploaders still exit unless
`RZ_LEGACY_UPLOAD=1`; when that path is used they call `ensure_channel(...)`
with the explicit GlobeFlip paths first.

Tests: `python3 /workspace/next6/test_gf_ytupload.py` (mocked HTTP, no real
upload or Telegram send).

## Behaviours ytupload cannot express (not forked)

- Routinizer contract: topic approval, QC sha bind, cadence, never-twice
  records, first-comment queue, publish-gate registration. Kept in
  `rz_youtube_upload.py`.
- `containsSyntheticMedia=False` in `upload_ab.py` (and meta-driven flag in
  `upload_remake.py`). `build_video_body` always forces True. Those two
  scripts keep their inline body when the legacy path is used.
- Creating or deleting playlists / playlist items (`upload_kix.py`,
  `upload_naro.py`, the replace_* scripts). ytupload only has
  `add_to_playlist`.
- Title / URL / hashtag validation (lives in `rz_youtube_upload.build_body`).
- `notifySubscribers` on videos.insert.
- Hidden's allowlisted `thumbnails.set` stays in `rz_youtube_upload` and is
  not used for GlobeFlip.
