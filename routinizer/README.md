# Routinizer: FlipCut comment watcher

Replaces the daily Shorts Studio routine "FlipCut 공개 후 댓글 달기 & 고정" with a light Python loop
(same logic as `/workspace/next6/yt_pending_comments.mts`). Shorts work keeps top box priority.

- Input: `/workspace/next6/pending_comments.json` (unchanged format). Empty list -> no network.
- Every 30 min: videos that are public and have no top-level comment from our channel get `comment` posted,
  then the item is removed from pending (re-read under lock). Already-commented videos are skipped and dropped.
- Never double-posts: local state (`/home/box/routinizer/state/flipcut_comments.json`) + live check of
  commentThreads for our channel before every post.
- YouTube API can't pin comments -> `pin_needed` alert after each post.
- Alerts (wake AI): `/home/box/routinizer/alerts.jsonl`; heartbeat: `state/flipcut_comments.heartbeat.json`.
- Secrets: read only from `~/.config/shorts-labs/` (never in git).

```bash
cd /home/box/routinizer
python3 repos/flipcut-archive-routinizer/routinizer/flipcut_comments_watch.py --once --dry-run   # read-only
nohup nice -n 10 python3 -u repos/flipcut-archive-routinizer/routinizer/flipcut_comments_watch.py --interval 1800 \
  >> logs/flipcut_comments.log 2>&1 &                                                              # LIVE
```

# Routinizer: FlipCut weekly stats collector

`flipcut_weekly_stats.py`: generalized `/workspace/next6/weekly_1029.py` (same queries and output keys, rolling dates).
Thursday >= 10:00 KST, once per ISO week: writes `/workspace/next6/weekly_stats_MMDD.json` + `weekly_summary_MMDD.json`
(totals vs previous week, top videos, new public, scheduled, top countries) and one `weekly_stats_ready` alert.
Read-only API calls. Yields to heavy renders for up to 3 h.

```bash
python3 repos/flipcut-archive-routinizer/routinizer/flipcut_weekly_stats.py --once --dry-run   # -> /home/box/routinizer/dryrun/
nohup nice -n 10 python3 -u repos/flipcut-archive-routinizer/routinizer/flipcut_weekly_stats.py --interval 3600 >> logs/flipcut_weekly_stats.log 2>&1 &
```

# Routinizer: FlipCut status collector

`flipcut_status_watch.py`: every 6 h, read-only snapshot (channel stats, 90-day views, scheduled queue + runway,
pending comments, sync log, watcher heartbeats, token health) -> `/home/box/routinizer/flipcut/status_latest.json`.
Alert `status_changed` only on material changes (token error, runway < 2 d, new public/scheduled/private video,
sub or 90-day-view milestone, sync ERROR, stale watcher).

```bash
python3 repos/flipcut-archive-routinizer/routinizer/flipcut_status_watch.py --once --dry-run
nohup nice -n 10 python3 -u repos/flipcut-archive-routinizer/routinizer/flipcut_status_watch.py --interval 21600 >> logs/flipcut_status.log 2>&1 &
```

# Scheduled upload: NOT converted (yet)

Uploads are done by per-batch scripts (`eng_test/country/upload/upload_*.py`) with localizations, captions.insert,
playlists and verification, and the pipeline (`eng_test/geo_template`) is being rewritten. There is no stable
"render ready" contract yet, so uploads stay AI-driven. Future contract once the rewrite lands:
`<episode>/UPLOAD_READY.json` {file sha256, meta.json sha256, publishAt, approved_by, approved_msg} ->
watcher checks upload.json has no id + channel has no video with the same title -> claim -> resumable insert
(private + publishAt) -> captions.insert -> write upload.json -> verify; never thumbnails.set.
