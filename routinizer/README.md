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
