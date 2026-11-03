#!/usr/bin/env python3
"""FlipCut weekly stats collector (replaces the data-gathering half of "FlipCut 주간 성과 비교", Thu 10:17 KST).

Generalized /workspace/next6/weekly_1029.py (same query set, same output schema, rolling dates):
  week  = the 7 days ending yesterday (KST), prev = the 7 days before, life = 2026-09-01..yesterday
Writes /workspace/next6/weekly_stats_YYYYMMDD.json (same keys as weekly_stats_1029.json: vids,w,l,cw,cl,tot,totp,pv)
plus a compact comparison /workspace/next6/weekly_summary_YYYYMMDD.json, then raises ONE alert
`weekly_stats_ready` so the bot only has to read the summary and write insights. All API calls are read-only GETs.

Loop mode: wakes every --interval s, collects once per ISO week on/after Thursday 10:00 KST (configurable).
  flipcut_weekly_stats.py --once --dry-run   # collect now, write to /home/box/routinizer/dryrun/, no alert file
  flipcut_weekly_stats.py --interval 3600    # LIVE loop
"""
import argparse
import datetime as dt
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rz_common as rz  # noqa: E402
import rz_youtube as yt  # noqa: E402

NAME = "flipcut_weekly_stats"
OUT_DIR = os.environ.get("FC_STATS_DIR", "/workspace/next6")
DRY_DIR = os.path.join(rz.ROOT, "dryrun")
MET = "views,likes,comments,averageViewDuration,averageViewPercentage,subscribersGained"


def rows_by_video(t):
    h = [c["name"] for c in t.get("columnHeaders", [])]
    return {r[0]: dict(zip(h[1:], r[1:])) for r in t.get("rows", []) or []}


def totals(t):
    h = [c["name"] for c in t.get("columnHeaders", [])]
    r = (t.get("rows") or [[None] * len(h)])[0]
    return dict(zip(h, r))


def pct(a, b):
    try:
        return round(100.0 * (a - b) / b, 1) if b else None
    except TypeError:
        return None


def collect(at):
    today = rz.now().astimezone(rz.KST).date()
    end = today - dt.timedelta(days=1)
    wk = dict(startDate=str(end - dt.timedelta(days=6)), endDate=str(end))
    prev = dict(startDate=str(end - dt.timedelta(days=13)), endDate=str(end - dt.timedelta(days=7)))
    life = dict(startDate="2026-09-01", endDate=str(end))
    ch = yt.channel(at)
    vids = yt.all_uploads(at, ch)
    w = yt.report(at, metrics=MET, dimensions="video", maxResults=200, sort="-views", **wk)
    l = yt.report(at, metrics=MET, dimensions="video", maxResults=200, sort="-views", **life)
    cw = yt.report(at, metrics="views,averageViewPercentage", dimensions="country", sort="-views", maxResults=10, **wk)
    cl = yt.report(at, metrics="views", dimensions="country", sort="-views", maxResults=10, **life)
    tot = yt.report(at, metrics=MET, **wk)
    totp = yt.report(at, metrics=MET, **prev)
    pv = {}
    recent = str(end - dt.timedelta(days=9))
    for vid, v in vids.items():
        if v["status"] == "public" and v["pub"] >= recent:
            pv[vid] = yt.report(at, metrics="views", dimensions="country", filters="video==" + vid, sort="-views", maxResults=3, **life)
    raw = dict(vids=vids, w=w, l=l, cw=cw, cl=cl, tot=tot, totp=totp, pv=pv,
               _meta=dict(collected_at=rz.iso(), week=wk, prev=prev, life=life, channel_stats=ch["statistics"], by="routinizer"))
    T, P, W = totals(tot), totals(totp), rows_by_video(w)
    per = []
    for vid, m in sorted(W.items(), key=lambda x: -(x[1].get("views") or 0)):
        v = vids.get(vid, {})
        per.append(dict(id=vid, title=v.get("title", "")[:70], published=v.get("pub", "")[:10], week_views=m.get("views"),
                        avg_view_pct=m.get("averageViewPercentage"), avg_view_s=m.get("averageViewDuration"), subs=m.get("subscribersGained")))
    summary = dict(
        week=wk, prev=prev, collected_at=rz.iso(),
        totals=dict(this=T, prev=P, change_pct={k: pct(T.get(k), P.get(k)) for k in ("views", "subscribersGained", "averageViewPercentage", "likes")}),
        channel=ch["statistics"],
        top_videos_this_week=per[:10],
        new_public_this_week=[dict(id=k, title=v["title"][:70], pub=v["pub"][:16]) for k, v in vids.items() if v["status"] == "public" and v["pub"][:10] >= wk["startDate"]],
        scheduled=[dict(id=k, title=v["title"][:70], publishAt=v["pubAt"]) for k, v in vids.items() if v["status"] == "private" and v.get("pubAt")],
        top_countries_week=(cw.get("rows") or [])[:5],
    )
    return today, raw, summary


def due(st, args):
    t = rz.now().astimezone(rz.KST)
    wk = t.strftime("%G-W%V")
    return (t.isoweekday() > args.weekday or (t.isoweekday() == args.weekday and t.hour >= args.hour)) and st.data.get("last_week") != wk, wk


def run(st, args):
    ok, wk = due(st, args)
    if not (ok or args.once):
        st.heartbeat(result="not_due", last_week=st.data.get("last_week"))
        return
    busy, why = rz.box_busy()
    if busy and not args.once and st.data.get("deferred_since", time.time()) > time.time() - 3 * 3600:
        st.data.setdefault("deferred_since", time.time())
        st.heartbeat(result="yielded", reason=why)
        return  # stats are not urgent: wait up to 3 h for a quiet box
    try:
        at = yt.access_token()
        today, raw, summary = collect(at)
    except yt.AuthError as e:
        rz.alert(st, "token_expired", "youtube", f"YouTube auth failed: {e}", severity="error", dry_run=args.dry_run)
        st.heartbeat(result="auth_error")
        return
    d = DRY_DIR if args.dry_run else OUT_DIR
    os.makedirs(d, exist_ok=True)
    tag = today.strftime("%m%d")
    rawp, sump = os.path.join(d, f"weekly_stats_{tag}.json"), os.path.join(d, f"weekly_summary_{tag}.json")
    rz.atomic_write_json(rawp, raw)
    rz.atomic_write_json(sump, summary)
    t = summary["totals"]
    rz.log(NAME, f"week {summary['week']} views {t['this'].get('views')} (prev {t['prev'].get('views')}, {t['change_pct'].get('views')}%) "
                 f"subs+ {t['this'].get('subscribersGained')} | top: {[(v['title'][:30], v['week_views']) for v in summary['top_videos_this_week'][:3]]}")
    rz.log(NAME, "wrote", rawp, sump)
    rz.alert(st, "weekly_stats_ready", wk, f"Weekly stats collected: {sump}", severity="info", repeat_hours=24 * 8,
             dry_run=args.dry_run, summary=sump, raw=rawp)
    if not args.dry_run:
        st.data["last_week"] = wk
        st.data.pop("deferred_since", None)
    st.heartbeat(result="collected", summary=sump, dry_run=args.dry_run)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--interval", type=int, default=3600)
    ap.add_argument("--weekday", type=int, default=4, help="ISO weekday to collect on (4 = Thursday)")
    ap.add_argument("--hour", type=int, default=10)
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
