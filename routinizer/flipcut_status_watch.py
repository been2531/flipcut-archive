#!/usr/bin/env python3
"""FlipCut daily status collector (replaces the status-reading half of "FlipCut 자율 운영·개선" / monetization checks).

Each cycle builds one snapshot (all read-only):
  channel stats (subs, views, videos), 90-day views (Analytics), upload pipeline on YouTube
  (public / scheduled private+publishAt / private without publishAt, next & last scheduled slot, runway days),
  pending first comments, routinizer watcher heartbeats, last flipcut_sync result, YouTube token health.
Writes /home/box/routinizer/flipcut/status_latest.json (+ dated copy) and compares with the previous snapshot.
Raises ONE alert `status_changed` (with the list of material changes) only when something material changed:
  token failure, scheduled runway < --min-runway days (incl. empty queue), video went public / new upload,
  subscriber milestone crossed, video newly private without publishAt, YPP threshold progress milestone, sync ERROR, watcher heartbeat stale.
Otherwise it stays silent, so the bot is only woken when there is something to judge.

  flipcut_status_watch.py --once --dry-run        # snapshot -> /home/box/routinizer/dryrun/, compares, no alert file
  flipcut_status_watch.py --interval 21600        # LIVE loop (every 6 h)
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rz_common as rz  # noqa: E402
import rz_youtube as yt  # noqa: E402

NAME = "flipcut_status"
OUT = os.path.join(rz.ROOT, "flipcut")
PENDING = "/workspace/next6/pending_comments.json"
SYNC_LOG = "/workspace/next6/flipcut_sync.log"
SUB_MILESTONES = [50, 100, 250, 500, 1000, 2500, 5000, 10000, 50000, 100000]
# YPP (Shorts path): 1,000 subs + 10M Shorts views / 90 d; expanded tier: 500 subs + 3M views / 90 d
VIEW_MILESTONES = [100_000, 500_000, 1_000_000, 3_000_000, 10_000_000]


def last_sync():
    try:
        lines = open(SYNC_LOG, encoding="utf-8", errors="replace").read().splitlines()[-40:]
    except FileNotFoundError:
        return None
    starts = [i for i, l in enumerate(lines) if "flipcut_sync start" in l]
    block = lines[starts[-1]:] if starts else lines
    return dict(started=(block[0][4:27] if block else None), errors=[l for l in block if "ERROR" in l][:3],
                done=any("flipcut_sync done" in l for l in block))


def heartbeats():
    out = {}
    for p in glob.glob(os.path.join(rz.ROOT, "state", "*.heartbeat.json")):
        if "_dry" in p:
            continue
        try:
            h = json.load(open(p))
            out[h["watcher"]] = dict(at=h["at"], result=h.get("result"))
        except (ValueError, KeyError):
            pass
    return out


def snapshot():
    now = rz.now()
    snap = dict(at=rz.iso(), token="ok")
    try:
        at = yt.access_token()
        ch = yt.channel(at)
    except yt.AuthError as e:
        snap["token"] = f"error: {e}"
        return snap
    vids = yt.all_uploads(at, ch)
    s = ch["statistics"]
    snap["channel"] = dict(subs=int(s.get("subscriberCount", 0)), views=int(s.get("viewCount", 0)), videos=int(s.get("videoCount", 0)))
    end = now.astimezone(rz.KST).date() - dt.timedelta(days=1)
    r = yt.report(at, metrics="views", startDate=str(end - dt.timedelta(days=89)), endDate=str(end))
    snap["views_90d"] = (r.get("rows") or [[None]])[0][0] if "error" not in r else None
    sched = sorted([dict(id=k, title=v["title"][:60], publishAt=v["pubAt"]) for k, v in vids.items()
                    if v["status"] == "private" and v.get("pubAt") and rz.parse_time(v["pubAt"]) > now], key=lambda x: x["publishAt"])
    snap["videos"] = dict(
        public=sorted(k for k, v in vids.items() if v["status"] == "public"),
        scheduled=sched,
        private_unscheduled=[dict(id=k, title=v["title"][:60]) for k, v in vids.items() if v["status"] == "private" and not v.get("pubAt")],
        unlisted=[k for k, v in vids.items() if v["status"] == "unlisted"],
    )
    last = rz.parse_time(sched[-1]["publishAt"]) if sched else None
    snap["runway_days"] = round((last - now).total_seconds() / 86400, 1) if last else 0.0
    snap["next_publish"] = sched[0]["publishAt"] if sched else None
    try:
        pend = json.load(open(PENDING))
    except (FileNotFoundError, ValueError):
        pend = []
    snap["pending_comments"] = [e.get("videoId") for e in pend]
    snap["sync"] = last_sync()
    snap["watchers"] = heartbeats()
    return snap


def crossed(old, new, marks):
    return [m for m in marks if old is not None and new is not None and old < m <= new]


def diff(prev, cur, args):
    ch = []
    if cur.get("token") != "ok":
        ch.append(f"YouTube token problem: {cur['token']}")
        return ch
    if cur["runway_days"] < args.min_runway:
        ch.append(f"upload runway {cur['runway_days']} d (< {args.min_runway}); scheduled={len(cur['videos']['scheduled'])}, next={cur['next_publish']}")
    if cur.get("sync") and cur["sync"]["errors"]:
        ch.append(f"flipcut_sync errors: {cur['sync']['errors']}")
    for w, h in cur.get("watchers", {}).items():
        age = (rz.now() - rz.parse_time(h["at"])).total_seconds() / 3600
        if age > args.stale_hours and w != NAME:
            ch.append(f"watcher {w} heartbeat stale ({age:.1f} h)")
    if not prev or prev.get("token") != "ok":
        return ch
    newpub = sorted(set(cur["videos"]["public"]) - set(prev["videos"]["public"]))
    if newpub:
        ch.append(f"went public: {newpub}")
    newpriv = sorted({v["id"] for v in cur["videos"]["private_unscheduled"]} - {v["id"] for v in prev["videos"]["private_unscheduled"]})
    if newpriv:  # e.g. an upload that lost its schedule, or a video pulled back to private
        ch.append(f"newly private without publishAt: {newpriv[:5]}")
    newsched = sorted({v["id"] for v in cur["videos"]["scheduled"]} - {v["id"] for v in prev["videos"]["scheduled"]})
    if newsched:
        ch.append(f"newly scheduled: {newsched}")
    for m in crossed(prev["channel"]["subs"], cur["channel"]["subs"], SUB_MILESTONES):
        ch.append(f"subscribers crossed {m} (now {cur['channel']['subs']})")
    for m in crossed(prev.get("views_90d"), cur.get("views_90d"), VIEW_MILESTONES):
        ch.append(f"90-day views crossed {m:,} (now {cur['views_90d']:,})")
    return ch


def run(st, args):
    busy, why = rz.box_busy()
    if busy and not args.once and st.data.get("deferred_since", time.time()) > time.time() - 2 * 3600:
        st.data.setdefault("deferred_since", time.time())
        st.heartbeat(result="yielded", reason=why)
        return
    st.data.pop("deferred_since", None)
    d = os.path.join(rz.ROOT, "dryrun") if args.dry_run else OUT
    os.makedirs(d, exist_ok=True)
    latest = os.path.join(OUT, "status_latest.json")
    prev = json.load(open(latest)) if os.path.exists(latest) else None
    cur = snapshot()
    changes = diff(prev, cur, args)
    cur["changes"] = changes
    rz.atomic_write_json(os.path.join(d, "status_latest.json"), cur)
    rz.atomic_write_json(os.path.join(d, f"status_{rz.now().astimezone(rz.KST):%Y%m%d_%H%M}.json"), cur)
    rz.log(NAME, f"subs={cur.get('channel', {}).get('subs')} views90d={cur.get('views_90d')} scheduled={len(cur.get('videos', {}).get('scheduled', []))} "
                 f"runway={cur.get('runway_days')}d pending_comments={len(cur.get('pending_comments', []))}")
    for c in changes:
        rz.log(NAME, "CHANGE:", c)
    if changes:
        key = re.sub(r"\W+", "_", "|".join(sorted(changes)))[:120]
        rz.alert(st, "status_changed", key, "; ".join(changes)[:600], severity="warn", repeat_hours=24, dry_run=args.dry_run,
                 snapshot=os.path.join(d, "status_latest.json"))
    st.heartbeat(result="ok", changes=len(changes), dry_run=args.dry_run)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--interval", type=int, default=21600)
    ap.add_argument("--min-runway", type=float, default=2.0, help="alert when scheduled uploads cover fewer days than this")
    ap.add_argument("--stale-hours", type=float, default=3.0)
    a = ap.parse_args()
    with rz.SingleInstance(NAME + ("_dry" if a.dry_run else "")):
        st = rz.State(NAME + ("_dry" if a.dry_run else ""))
        while True:
            try:
                run(st, a)
            except Exception as ex:  # noqa: BLE001
                rz.alert(st, "watcher_error", "cycle", f"{type(ex).__name__}: {str(ex)[:300]}", severity="error", dry_run=a.dry_run)
                st.heartbeat(result="error", error=str(ex)[:300])
            st.save()
            if a.once:
                break
            time.sleep(a.interval)


if __name__ == "__main__":
    main()
