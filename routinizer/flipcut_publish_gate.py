#!/usr/bin/env python3
"""GlobeFlip (FlipCut) publish gate: a video goes public / gets its publishAt ONLY after its custom thumbnail
is confirmed live.

Flow
  1. Upload scripts upload PRIVATE (no publishAt) and call fc_publish_queue.register() -> publish_queue.json.
  2. Shorts Studio (AI with a browser) uploads thumb/*.jpg in YouTube Studio /video/<id>/edit.
     This script NEVER calls the YouTube thumbnails endpoint (code refuses any URL containing it).
  3. Every cycle (~3 min) for each pending item: videos.list (owner OAuth) -> snippet.thumbnails high + maxres
     URLs (signed i9.ytimg.com URLs for private videos) -> download -> centre 9:16 crop -> 16x16 dHash +
     64x36 grey mean-abs-diff vs the local thumb. Both images must match on CONFIRM_N consecutive cycles
     (>= 2 min apart) -> confirmed. (Studio shows stale values right after save; served images lag 2-3 min.)
  4. Confirmed -> videos.update part=status: private+publishAt if intended publishAt is > 5 min ahead,
     else the intended privacy (public/unlisted). Claim marker written before the call; verified after.
  5. Not confirmed THUMB_GRACE min after registration, or intended publish time passed -> stays private,
     ONE thumb_needed alert in alerts.jsonl (dedupe by video id). Keeps polling; flips as soon as confirmed.

Never: flips a video not in the queue, flips twice, publishes an unconfirmed thumbnail, touches a video
whose privacy someone else already changed (-> done_external).

Usage
  flipcut_publish_gate.py --once --dry-run          # read-only (no queue/alerts writes, no videos.update)
  flipcut_publish_gate.py --check <videoId> <thumb.jpg>   # read-only detection test on any channel video
  flipcut_publish_gate.py --interval 180            # LIVE loop
"""
import argparse
import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rz_common as rz  # noqa: E402
import rz_youtube as yt  # noqa: E402
import fc_publish_queue as pq  # noqa: E402

NAME = "flipcut_publish_gate"
HANDLED = os.path.join(rz.ROOT, "handled.jsonl")
OVERDUE_S = 15 * 60
THUMB_GRACE_S = int(os.environ.get("FC_THUMB_GRACE_MIN", "20")) * 60
HANDLED_RECHECK_S = 30 * 60
CONFIRM_N = 2
CONFIRM_GAP_S = 120
SCHEDULE_MIN_AHEAD_S = 5 * 60
DH_MAX = 40      # of 256 bits   (observed: match 1-16, non-match >= 107)
MAD_MAX = 12.0   # grey 0-255    (observed: match 0.4-1.1, non-match >= 22)
DONE = ("scheduled", "published", "done_private", "done_external", "flip_uncertain", "missing", "held", "superseded")  # held: routinizer upload hold (never flipped while held); superseded: replaced by a re-upload, never flipped


# ---------- image check ----------
def _img(b):
    from PIL import Image
    return Image.open(io.BytesIO(b) if isinstance(b, bytes) else b).convert("RGB")


def _crop916(im):
    w, h = im.size
    if w > h:  # vertical video letterboxed in 16:9 (blurred side bands)
        cw = round(h * 9 / 16)
        x = (w - cw) // 2
        im = im.crop((x, 0, x + cw, h))
    return im


def _feat(im):
    import numpy as np
    from PIL import Image
    im = _crop916(im)
    g = np.asarray(im.convert("L").resize((17, 16), Image.LANCZOS), dtype=float)
    s = np.asarray(im.convert("L").resize((36, 64), Image.LANCZOS), dtype=float)
    return (g[:, 1:] > g[:, :-1]).flatten(), s


def compare(served, local):
    a, b = _feat(served), _feat(local)
    return int((a[0] != b[0]).sum()), round(float(abs(a[1] - b[1]).mean()), 2)


def fetch(url):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"Cache-Control": "no-cache"}), timeout=30)
        return r.read()
    except urllib.error.HTTPError as e:
        return e.code
    except (urllib.error.URLError, OSError):
        return None


def thumb_check(snippet, local_path):
    """-> (matched: bool, detail dict). Both 'high' and 'maxres' (or 'standard') served images must match."""
    th = snippet.get("thumbnails", {})
    local = _img(local_path)
    det, ok = {}, True
    for k in ("high", "maxres" if "maxres" in th else "standard"):
        if k not in th:
            det[k] = "absent"; ok = False; continue
        b = fetch(th[k]["url"])
        if not isinstance(b, bytes):
            det[k] = f"fetch {b}"; ok = False; continue
        dh, mad = compare(_img(b), local)
        m = dh <= DH_MAX and mad <= MAD_MAX
        det[k] = dict(dhash=dh, mad=mad, match=m, signed="sqp=" in th[k]["url"])
        ok = ok and m
    return ok, det


# ---------- YouTube ----------
def api_put_status(at, video_id, status):
    url = yt.Y + "/videos?part=status"
    assert "thumbnail" not in url.lower()  # never the thumbnails endpoint
    body = json.dumps({"id": video_id, "status": status}).encode()
    r = urllib.request.Request(url, data=body, method="PUT",
                               headers={"Authorization": "Bearer " + at, "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=60))


WRITE_SCOPES = ("https://www.googleapis.com/auth/youtube", "https://www.googleapis.com/auth/youtube.force-ssl")
CHANNELS = os.environ.get("RZ_CHANNELS", "/home/box/routinizer/channels.json")
_DEFAULT = {"globeflip": {"channel_id": yt.CHANNEL, "token": yt.TOKEN, "client": yt.CLIENT}}


def channel_auth(ch):
    """-> (access_token, scopes) for a channel profile, after verifying the token's own channel id (before any write)."""
    try:
        prof = json.load(open(CHANNELS, encoding="utf-8"))[ch]
    except (OSError, ValueError, KeyError):
        prof = _DEFAULT[ch]
    c = json.load(open(os.path.expanduser(prof["client"])))
    c = c.get("installed") or c.get("web") or c
    t = json.load(open(os.path.expanduser(prof["token"])))
    body = urllib.parse.urlencode(dict(client_id=c["client_id"], client_secret=c["client_secret"],
                                       refresh_token=t["refresh_token"], grant_type="refresh_token")).encode()
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data=body), timeout=30))
    except urllib.error.HTTPError as e:
        raise yt.AuthError(f"token refresh failed: HTTP {e.code}")
    at = r["access_token"]
    ids = [i["id"] for i in yt.get(at, yt.Y + "/channels", dict(part="id", mine="true")).get("items", [])]
    if ids != [prof["channel_id"]]:
        raise RuntimeError(f"token channel {ids} != expected {prof['channel_id']}")
    return at, (r.get("scope") or t.get("scope") or "").split()


def list_videos(at, ids):
    out = {}
    for i in range(0, len(ids), 50):
        for v in yt.get(at, yt.Y + "/videos", dict(part="snippet,status", id=",".join(ids[i:i + 50]))).get("items", []):
            out[v["id"]] = v
    return out


STATUS_READ_ONLY = ("uploadStatus", "failureReason", "rejectionReason", "madeForKids")


def target_status(it, cur_status, t):
    """-> (kind, status_body) or (None, None) when nothing to do (intended private)."""
    # full status as read back (part=status only -> snippet/localizations untouched); drop read-only keys + the two we set
    keep = {k: v for k, v in cur_status.items() if k not in STATUS_READ_ONLY and k not in ("privacyStatus", "publishAt")}
    keep["selfDeclaredMadeForKids"] = cur_status.get("selfDeclaredMadeForKids", cur_status.get("madeForKids", False))
    # videos.list omits containsSyntheticMedia and a status PUT without it resets the AI-content label -> always true
    # (meta may only say false explicitly)
    try:
        keep["containsSyntheticMedia"] = bool(json.load(open(it["meta"], encoding="utf-8")).get("containsSyntheticMedia", True))
    except (OSError, ValueError, KeyError, TypeError):
        keep["containsSyntheticMedia"] = True
    pa = rz.parse_time(it.get("intended_publishAt"))
    if pa and (pa - t).total_seconds() > SCHEDULE_MIN_AHEAD_S:
        return "scheduled", dict(keep, privacyStatus="private",
                                 publishAt=pa.astimezone(rz._dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    priv = it.get("intended_privacy") or "public"
    if priv == "private":
        return None, None
    return "published", dict(keep, privacyStatus=priv)


def handled(video_id):
    try:
        for line in open(HANDLED, encoding="utf-8"):
            try:
                h = json.loads(line)
            except ValueError:
                continue
            if (h.get("kind") or h.get("type")) == "thumb_needed" and h.get("key") == video_id:
                return h
    except FileNotFoundError:
        pass
    return None


def alert_exists(kind, key):
    try:
        for line in open(rz.ALERTS, encoding="utf-8"):
            if f'"kind": "{kind}"' in line and f'"key": "{key}"' in line and '"dry_run": false' in line:
                return True
    except FileNotFoundError:
        pass
    return False


# ---------- cycle ----------
def update_item(vid, dry, **kw):
    if dry:
        return
    with pq.Locked() as q:
        if vid in q["items"]:
            q["items"][vid].update(kw)


def cycle(st, dry):
    items = {k: v for k, v in pq.load()["items"].items() if v.get("state") not in DONE}
    t = rz.now()
    if not items:
        st.heartbeat(result="idle", pending=0, dry_run=dry)
        return

    def overdue(it):
        pa = rz.parse_time(it.get("intended_publishAt"))
        ref = pa or rz.parse_time(it.get("registered_at"))
        return ref and (t - ref).total_seconds() > OVERDUE_S

    busy, why = rz.box_busy()
    if busy and not any(overdue(i) for i in items.values()):
        rz.log(NAME, "skip cycle (yield):", why)
        st.heartbeat(result="yielded", reason=why, pending=len(items), dry_run=dry)
        return
    auth, vids = {}, {}
    for ch in sorted({i.get("channel", "globeflip") for i in items.values()}):
        try:
            auth[ch] = channel_auth(ch)
        except (yt.AuthError, RuntimeError, KeyError, OSError, ValueError) as e:
            rz.alert(st, "token_expired" if isinstance(e, yt.AuthError) else "channel_guard", ch,
                     f"{ch}: YouTube auth/channel check failed: {str(e)[:200]}; its queue items are skipped", severity="error", dry_run=dry)
            continue
        vids.update(list_videos(auth[ch][0], [k for k, i in items.items() if i.get("channel", "globeflip") == ch]))
    if not auth:
        st.heartbeat(result="auth_error", dry_run=dry)
        return
    conf = st.data.setdefault("confirm", {})
    report = []
    for vid, it in items.items():
        ch = it.get("channel", "globeflip")
        if ch not in auth:
            report.append((vid, f"SKIP {ch} auth failed")); continue
        at, scopes = auth[ch]
        v = vids.get(vid)
        if not v:
            rz.alert(st, "video_missing", vid, f"publish queue item {vid} not found on channel", dry_run=dry)
            update_item(vid, dry, state="missing", missing_at=rz.iso())
            report.append((vid, "MISSING")); continue
        s = v["status"]
        if it.get("state") == "flipping":  # crashed mid-flip: verify only, never re-send
            ok = s.get("privacyStatus") != "private" or s.get("publishAt")
            update_item(vid, dry, state="flip_uncertain" if not ok else ("scheduled" if s.get("publishAt") else "published"),
                        verified=s, verified_at=rz.iso())
            if not ok:
                rz.alert(st, "flip_uncertain", vid, "flip claim exists but video still private; not retrying", severity="error",
                         dry_run=dry, studio_edit=f"https://studio.youtube.com/video/{vid}/edit")
            report.append((vid, f"VERIFY claimed flip -> {s.get('privacyStatus')} {s.get('publishAt')}")); continue
        if s.get("privacyStatus") != "private" or s.get("publishAt"):
            update_item(vid, dry, state="done_external", external_status=s, done_at=rz.iso())
            report.append((vid, f"SKIP already {s.get('privacyStatus')} publishAt={s.get('publishAt')} (changed by someone else)"))
            continue
        thumb = it.get("thumb")
        if not thumb or not os.path.exists(thumb):
            matched, det = False, {"local": f"missing {thumb}"}
        else:
            matched, det = thumb_check(v["snippet"], thumb)
        c = conf.setdefault(vid, dict(n=0, first=None))
        if matched:
            c["n"] += 1
            c["first"] = c["first"] or time.time()
        else:
            c.update(n=0, first=None)
        confirmed = c["n"] >= CONFIRM_N and time.time() - c["first"] >= CONFIRM_GAP_S
        if not confirmed:
            age = (t - rz.parse_time(it["registered_at"])).total_seconds()
            pa = rz.parse_time(it.get("intended_publishAt"))
            late = age > THUMB_GRACE_S or (pa and t >= pa)
            h = handled(vid)
            if late and not matched and not h and not alert_exists("thumb_needed", vid):
                rz.alert(st, "thumb_needed", vid,
                         f"'{it.get('title')}' is PRIVATE and its custom thumbnail is not live yet. Upload the thumb in Studio "
                         f"(never thumbnails.set); the gate publishes it automatically once the served image matches.",
                         repeat_hours=24 * 365, dry_run=dry, videoId=vid, title=it.get("title"),
                         studio_edit=f"https://studio.youtube.com/video/{vid}/edit", thumb=thumb,
                         intended_privacy=it.get("intended_privacy"), intended_publishAt=it.get("intended_publishAt"))
                update_item(vid, dry, state="thumb_needed", thumb_needed_at=rz.iso())
            elif h and not matched and (t - rz.parse_time(h["handled_at"])).total_seconds() > HANDLED_RECHECK_S:
                rz.alert(st, "thumb_unconfirmed", vid, "thumb_needed marked handled >30 min ago but served thumbnail "
                         "still does not match the local thumb; still private", repeat_hours=24 * 365, dry_run=dry,
                         videoId=vid, studio_edit=f"https://studio.youtube.com/video/{vid}/edit", thumb=thumb, check=det)
            report.append((vid, f"WAIT thumb match={matched} n={c['n']} {json.dumps(det)}")); continue
        kind, body = target_status(it, s, t)
        if kind is None:
            update_item(vid, dry, state="done_private", confirmed_at=rz.iso(), check=det)
            report.append((vid, "CONFIRMED; intended private -> nothing to flip")); continue
        if dry:
            report.append((vid, f"WOULD FLIP -> {kind} {body.get('privacyStatus')} {body.get('publishAt', '')} {json.dumps(det)}"))
            continue
        if not any(x in scopes for x in WRITE_SCOPES):
            rz.alert(st, "scope_missing", ch, f"{ch} token lacks youtube/youtube.force-ssl: cannot publish {vid}; re-auth that "
                     f"channel with youtube.force-ssl (video stays private, thumbnail confirmed)", severity="error",
                     repeat_hours=24, dry_run=dry)
            report.append((vid, "CONFIRMED but token cannot videos.update")); continue
        update_item(vid, dry, state="flipping", claim_at=rz.iso(), claim_target=body, check=det)
        try:
            resp = api_put_status(at, vid, body).get("status", {})
            for _ in range(6):  # videos.list is eventually consistent right after an update
                v2 = list_videos(at, [vid]).get(vid, {}).get("status", {})
                good = v2.get("privacyStatus") == body["privacyStatus"] and (kind != "scheduled" or v2.get("publishAt"))
                if good:
                    break
                time.sleep(10)
            if not good and resp.get("privacyStatus") == body["privacyStatus"] and (kind != "scheduled" or resp.get("publishAt")):
                good, v2 = True, dict(resp, verified_from="update_response")
            update_item(vid, dry, state=kind if good else "flip_uncertain", verified=v2, flipped_at=rz.iso())
            conf.pop(vid, None)
            rz.alert(st, "published" if kind == "published" else "scheduled", vid,
                     f"'{it.get('title')}' thumbnail confirmed -> {v2.get('privacyStatus')} {v2.get('publishAt') or ''}",
                     severity="info" if good else "error", repeat_hours=24 * 365, videoId=vid)
            report.append((vid, f"FLIPPED -> {v2.get('privacyStatus')} {v2.get('publishAt')}"))
        except Exception as ex:  # noqa: BLE001
            update_item(vid, dry, state="flip_uncertain", error=str(ex)[:300])
            rz.alert(st, "flip_uncertain", vid, f"videos.update failed: {str(ex)[:200]}; left as is, not retrying",
                     severity="error", studio_edit=f"https://studio.youtube.com/video/{vid}/edit")
            report.append((vid, "FLIP FAILED"))
    for vid, what in report:
        rz.log(NAME, vid, what)
    st.data["history"].append(dict(at=rz.iso(), dry=dry, report=report))
    st.heartbeat(result="ok", pending=len(items), dry_run=dry, report=report)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--interval", type=int, default=180)
    ap.add_argument("--check", nargs=2, metavar=("VIDEO_ID", "THUMB"))
    a = ap.parse_args()
    if a.check:
        at = yt.access_token()
        v = list_videos(at, [a.check[0]])[a.check[0]]
        print(a.check[0], v["status"]["privacyStatus"], json.dumps(thumb_check(v["snippet"], a.check[1])))
        return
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
