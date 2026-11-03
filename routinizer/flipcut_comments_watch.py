#!/usr/bin/env python3
"""FlipCut comment watcher (replaces the daily "FlipCut 공개 후 댓글 달기 & 고정" routine).

Same logic as /workspace/next6/yt_pending_comments.mts, in a light loop:
  - reads /workspace/next6/pending_comments.json  [{videoId, ep, title, publishAt, comment, ...}]
  - no pending items -> heartbeat only, no network
  - for each video that YouTube reports as public:
      * skip if our state already recorded a comment for it
      * skip (and mark done) if our channel already has a top-level comment on it (routine/human did it)
      * else post e.comment (LIVE mode only), record it, remove the item from pending_comments.json
  - YouTube API cannot pin comments, so every new post raises a `pin_needed` alert for the AI/browser.

Alerts (-> /home/box/routinizer/alerts.jsonl): token_expired / auth_error, video_missing,
private_over_3d (publishAt passed > 3 days and still not public), comment_failed, scan_incomplete, pin_needed.

Yields to heavy Shorts renders: skips a cycle when busy unless a public-due item is > 15 min overdue.

Secrets: OAuth client + refresh token are only READ from ~/.config/shorts-labs/ (same files as the TS uploader).

Usage:
  flipcut_comments_watch.py --once --dry-run     # read-only check (no comment, no file writes except state/heartbeat)
  flipcut_comments_watch.py --interval 1800      # LIVE loop (posts comments)
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rz_common as rz  # noqa: E402

NAME = "flipcut_comments"
PENDING = os.environ.get("FC_PENDING", "/workspace/next6/pending_comments.json")
POSTED_LOG = os.environ.get("FC_POSTED_LOG", "/workspace/next6/posted_comments_routinizer.jsonl")
CONF = os.path.expanduser("~/.config/shorts-labs")
CLIENT = os.environ.get("YOUTUBE_CLIENT_SECRETS", os.path.join(CONF, "client_secret.json"))
TOKEN = os.environ.get("YOUTUBE_TOKEN", os.path.join(CONF, "youtube_token.json"))
Y = "https://www.googleapis.com/youtube/v3"
OVERDUE_S = 15 * 60
PRIVATE_ALERT_S = 3 * 86400
MAX_PAGES = 20


class AuthError(Exception):
    pass


def access_token():
    try:
        c = json.load(open(CLIENT))
        c = c.get("installed") or c.get("web") or c
        rt = json.load(open(TOKEN))["refresh_token"]
    except (OSError, KeyError, ValueError) as e:
        raise AuthError(f"credential files unreadable: {type(e).__name__}")
    body = urllib.parse.urlencode(dict(client_id=c["client_id"], client_secret=c["client_secret"],
                                       refresh_token=rt, grant_type="refresh_token")).encode()
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data=body), timeout=30))
    except urllib.error.HTTPError as e:
        j = {}
        try:
            j = json.loads(e.read().decode())
        except ValueError:
            pass
        raise AuthError(f"token refresh failed: {j.get('error', e.code)}")
    return r["access_token"]


def api(at, method, path, params=None, body=None):
    u = Y + path + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(u, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + at, "Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")[:300]
        if e.code == 401:
            raise AuthError(f"HTTP 401 {msg}")
        raise RuntimeError(f"{method} {path} HTTP {e.code}: {msg}")


def our_comment(at, video_id, channel_id):
    """Return (comment_id or None, complete_scan: bool)."""
    tok = None
    for _ in range(MAX_PAGES):
        p = dict(part="snippet", videoId=video_id, maxResults=100, order="time")
        if tok:
            p["pageToken"] = tok
        r = api(at, "GET", "/commentThreads", p)
        for c in r.get("items", []):
            if c["snippet"]["topLevelComment"]["snippet"].get("authorChannelId", {}).get("value") == channel_id:
                return c["id"], True
        tok = r.get("nextPageToken")
        if not tok:
            return None, True
    return None, False


def load_pending():
    try:
        return json.load(open(PENDING, encoding="utf-8"))
    except FileNotFoundError:
        return []


def remove_done(done_ids):
    """Re-read pending under a lock and drop only the processed videoIds (never clobber concurrent edits)."""
    import fcntl
    with open(os.path.join(rz.ROOT, "locks", "pending_comments.write.lock"), "a+") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        cur = load_pending()
        left = [e for e in cur if e.get("videoId") not in done_ids]
        if len(left) != len(cur):
            rz.atomic_write_json(PENDING, left)


def cycle(st, dry):
    pend = load_pending()
    t = rz.now()
    if not pend:
        st.heartbeat(result="idle", pending=0)
        return
    due = [e for e in pend if not e.get("publishAt") or rz.parse_time(e["publishAt"]) <= t]
    overdue = [e for e in due if not e.get("publishAt") or (t - rz.parse_time(e["publishAt"])).total_seconds() > OVERDUE_S]
    busy, why = rz.box_busy()
    if busy and not overdue:
        rz.log(NAME, "skip cycle (yield):", why)
        st.heartbeat(result="yielded", reason=why, pending=len(pend))
        return
    if not due:
        st.heartbeat(result="nothing_due", pending=len(pend),
                     next_due=min(e["publishAt"] for e in pend if e.get("publishAt")))
        return

    try:
        at = access_token()
        ch = api(at, "GET", "/channels", dict(part="snippet", mine="true"))["items"][0]["id"]
    except AuthError as e:
        rz.alert(st, "token_expired", "youtube", f"YouTube auth failed: {e}. Re-login needed (npm run upload -- login).",
                 severity="error", dry_run=dry)
        st.heartbeat(result="auth_error")
        return
    ids = [e["videoId"] for e in pend]
    vids = {}
    for i in range(0, len(ids), 50):
        for v in api(at, "GET", "/videos", dict(part="status,snippet", id=",".join(ids[i:i + 50]))).get("items", []):
            vids[v["id"]] = v

    posted_state = st.data.setdefault("posted", {})
    done, report = set(), []
    for e in pend:
        vid = e["videoId"]
        v = vids.get(vid)
        if not v:
            rz.alert(st, "video_missing", vid, f"{e.get('ep')}: video not found on channel", dry_run=dry)
            report.append((vid, "MISSING"))
            continue
        status = v["status"]["privacyStatus"]
        if status != "public":
            pa = rz.parse_time(e.get("publishAt") or v["status"].get("publishAt"))
            if pa and (t - pa).total_seconds() > PRIVATE_ALERT_S:
                rz.alert(st, "private_over_3d", vid, f"{e.get('ep')} still {status}; publishAt {e.get('publishAt')} was >3 days ago",
                         repeat_hours=24, dry_run=dry, title=v["snippet"]["title"])
            report.append((vid, f"STILL {status} (publishAt {e.get('publishAt')})"))
            continue
        if vid in posted_state:
            report.append((vid, f"SKIP state already posted {posted_state[vid]['commentId']}"))
            done.add(vid)
            continue
        cid, complete = our_comment(at, vid, ch)
        if cid:
            report.append((vid, f"SKIP existing comment {cid} (routine/human already did it)"))
            if not dry:
                posted_state[vid] = dict(commentId=cid, at=rz.iso(), by="existing")
            done.add(vid)
            continue
        if not complete:
            rz.alert(st, "scan_incomplete", vid, f"could not scan all comments on {vid}; not posting", dry_run=dry)
            report.append((vid, "SKIP scan incomplete"))
            continue
        if dry:
            report.append((vid, f"WOULD POST comment ({len(e['comment'])} chars) on public video '{v['snippet']['title']}'"))
            continue
        try:
            r = api(at, "POST", "/commentThreads?part=snippet", body={"snippet": {"videoId": vid, "topLevelComment": {"snippet": {"textOriginal": e["comment"]}}}})
        except Exception as ex:  # noqa: BLE001
            rz.alert(st, "comment_failed", vid, f"post failed: {str(ex)[:200]}", severity="error")
            report.append((vid, "FAIL"))
            continue
        posted_state[vid] = dict(commentId=r["id"], at=rz.iso(), by="routinizer")
        st.save()  # persist immediately: never double-post even if we crash below
        with open(POSTED_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(dict(e, commentId=r["id"], posted_at=rz.iso()), ensure_ascii=False) + "\n")
        rz.alert(st, "pin_needed", vid, f"Posted comment {r['id']} on '{v['snippet']['title']}'. YouTube API can't pin; pin it in Studio.",
                 severity="info", repeat_hours=24 * 365, commentId=r["id"],
                 url=f"https://studio.youtube.com/video/{vid}/comments")
        report.append((vid, f"POSTED {r['id']}"))
        done.add(vid)
    for vid, what in report:
        rz.log(NAME, vid, what)
    if done and not dry:
        remove_done(done)
    st.data["history"].append(dict(at=rz.iso(), dry=dry, report=report))
    st.heartbeat(result="ok", pending=len(pend) - len(done), dry_run=dry, report=report)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="read-only: no comments, no edits to pending_comments.json")
    ap.add_argument("--interval", type=int, default=1800)
    a = ap.parse_args()
    with rz.SingleInstance(NAME + ("_dry" if a.dry_run else "")):
        st = rz.State(NAME + ("_dry" if a.dry_run else ""))
        while True:
            try:
                cycle(st, a.dry_run)
            except Exception as ex:  # noqa: BLE001
                rz.alert(st, "watcher_error", "cycle", f"{type(ex).__name__}: {str(ex)[:300]}", severity="error", dry_run=a.dry_run)
                st.heartbeat(result="error", error=str(ex)[:300])
            st.save()
            if a.once:
                break
            time.sleep(a.interval)


if __name__ == "__main__":
    main()
