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

# Routinizer: GlobeFlip publish gate (thumbnail first, then public)

A GlobeFlip (FlipCut) video goes public / gets its publishAt **only after its custom thumbnail is confirmed live**.

1. Upload scripts upload **private, no publishAt** and register the video:
   ```python
   sys.path.insert(0, "/home/box/routinizer/repos/flipcut-archive-routinizer/routinizer")
   import fc_publish_queue as pq
   body["status"] = pq.private_status(body["status"])        # forces private, strips publishAt
   ...resumable upload...
   pq.register(video_id, meta_json_path, meta)                 # intended publishAt/privacy + thumb/*.jpg path
   ```
   Already-uploaded private video: `python3 fc_publish_queue.py add <videoId> <meta.json>`; `fc_publish_queue.py list`.
   Queue: `/home/box/routinizer/flipcut/publish_queue.json` (`items.<videoId>.state`: pending, thumb_needed,
   flipping, scheduled, published, done_private, done_external, flip_uncertain, missing).
   First user: `eng_test/country/midterm-2022-map/upload_scheduled.py` (backup `upload_scheduled.py.bak_20261103_pregate`).
2. Shorts Studio (browser) uploads the thumb in Studio `/video/<id>/edit`. **Nothing here ever calls thumbnails.set.**
3. `flipcut_publish_gate.py` (every 3 min): videos.list (owner OAuth) -> `snippet.thumbnails` high + maxres URLs
   (private videos get signed `i9.ytimg.com/...?sqp=` URLs; public `i.ytimg.com/vi/<id>/` 404s while private) ->
   centre 9:16 crop -> 16x16 dHash (<= 40/256) + 64x36 grey mean-abs-diff (<= 12) vs the local thumb. Both images must
   match on 2 consecutive cycles >= 2 min apart (Studio shows stale values; served images lag 2-3 min).
4. Confirmed -> `videos.update part=status`: private + publishAt if intended publishAt is > 5 min ahead, else the intended
   privacy (public/unlisted). Claim (`state=flipping`) written before the call, verified after; never re-sent.
   Videos not in the queue, or whose privacy someone already changed (`done_external`), are never touched.
5. Not confirmed 20 min after registration (`FC_THUMB_GRACE_MIN`) or intended publish time passed -> stays private and
   ONE `thumb_needed` alert (dedupe by video id). Gate keeps polling and flips as soon as the thumbnail matches
   (publishAt already past -> public immediately).

`thumb_needed` alert (alerts.jsonl):
```json
{"at": "...+09:00", "watcher": "flipcut_publish_gate", "kind": "thumb_needed", "key": "<videoId>", "severity": "warn",
 "message": "...", "dry_run": false, "videoId": "<videoId>", "title": "...",
 "studio_edit": "https://studio.youtube.com/video/<videoId>/edit", "thumb": "/abs/path/thumb/<x>.jpg",
 "intended_privacy": "public", "intended_publishAt": "2026-11-05T09:00:00Z|null"}
```
Shorts Studio, after uploading the thumb in Studio, appends to `/home/box/routinizer/handled.jsonl`:
`{"kind":"thumb_needed","key":"<videoId>","handled_at":"<iso +09:00>","by":"Shorts Studio","note":"thumb uploaded in Studio"}`
(do NOT change privacy yourself; the gate does it after confirming). If still unmatched 30 min after handled_at ->
one `thumb_unconfirmed` alert. Other alerts: `scheduled` / `published` (info, after a flip), `flip_uncertain` (error,
never retried), `video_missing`, `token_expired`, `watcher_error`.

```bash
python3 repos/flipcut-archive-routinizer/routinizer/flipcut_publish_gate.py --check <videoId> <thumb.jpg>  # read-only
python3 repos/flipcut-archive-routinizer/routinizer/flipcut_publish_gate.py --once --dry-run
nohup nice -n 10 python3 -u repos/flipcut-archive-routinizer/routinizer/flipcut_publish_gate.py --interval 180 >> logs/flipcut_publish_gate.log 2>&1 &
```
Gated uploaders (2026-11-03; originals kept as `<name>.bak_20261103_pregate`): `country/midterm-2022-map/upload_scheduled.py`,
`country/upload/upload_{country,kix,naro,naro2,saemangeum,batch3,batch4,one_v14}.py`, `country/upload/replace_{batch4_v13_8,batch4_v14,upload}.py`,
`remake/upload_remake.py`, `eng_test/upload_ab.py`; helpers `country/upload/post_verify.py`, `country/upload/retire_old.py`.
Each: upload body via `pq.gate_body(body)` (private, no publishAt) -> `pq.register_safe(id, meta, m, publishAt=PUB, thumb=TH)`
-> upload.json gets `publish_gate`, `intended_publishAt`, `privacyStatus: private` (its `publishAt` key keeps the INTENDED time
because resume/verify code reads it) -> later status PUTs use `pq.post_upload_status(st2, V)` (pending: private/no publishAt;
already flipped by the gate: keep the gate's result; not in queue = pre-gate video: unchanged) -> "publishAt == PUB" verify
checks also accept "in gate queue and no publishAt". Their old `thumbnails.set` blocks are disabled (`if False:`).
Not edited: `set_thumb.py` (a thumbnails.set-only tool: do not run it), `remake/upload_queue.py` / `queue_v1_stopped.py`
(wrappers that call `upload_remake.py`, they never upload or schedule), `geo_template/` (off limits).

Caveats: a thumb that equals the video's own opening frame can't be told apart from an auto frame; remake episodes have no
`thumb/*.jpg`, so the gate can never confirm them (-> thumb_needed) until a thumb file is put in `<ep>/thumb/`.
