#!/usr/bin/env python3
"""GlobeFlip (FlipCut) publish queue: uploads go up PRIVATE, then flipcut_publish_gate.py makes them
public / scheduled only after the custom thumbnail is confirmed live.

Upload scripts call (stdlib only, no secrets):
    sys.path.insert(0, "/home/box/routinizer/repos/flipcut-archive-routinizer/routinizer")
    import fc_publish_queue as pq
    body["status"] = pq.private_status(body["status"])          # strips publishAt, forces private
    ... upload ...
    pq.register(video_id, meta_path, meta)                       # intended privacy/publishAt + thumb path
  (or pq.register_safe(..., publishAt=PUB, thumb=TH): never raises; alerts gate_register_failed instead)
  Later status PUTs in the same script: {"id": V, "status": pq.post_upload_status(st2, V)}

Manual / repair CLI:
    fc_publish_queue.py add <videoId> <meta.json>      # register an already-uploaded private video
    fc_publish_queue.py list

Queue file: /home/box/routinizer/flipcut/publish_queue.json
  {"items": {"<videoId>": {videoId, title, meta, thumb, intended_privacy, intended_publishAt,
                            registered_at, state, ...}}}
  state: pending -> (thumb_needed) -> confirmed -> flipping -> scheduled | published | done_private
         or done_external (someone else changed privacy) / flip_uncertain (needs a human look)
"""
import fcntl
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rz_common as rz  # noqa: E402

QDIR = os.path.join(rz.ROOT, "flipcut")
QUEUE = os.environ.get("FC_PUBLISH_QUEUE", os.path.join(QDIR, "publish_queue.json"))
LOCK = os.path.join(rz.ROOT, "locks", "publish_queue.write.lock")
NEVER_QUEUE = {"hoxrMGGBlhs"}  # already public with its thumbnail (2026-11-03)
FLIPPED = ("scheduled", "published", "done_external", "flip_uncertain")


def private_status(status):
    """Copy of an upload status body that is always private with no publishAt."""
    s = dict(status)
    s.pop("publishAt", None)
    s["privacyStatus"] = "private"
    return s


def gate_body(body):
    """In-place: force the upload body's status private with no publishAt. Returns body (for json.dumps(pq.gate_body(body)))."""
    body["status"] = private_status(body.get("status", {}))
    return body


def in_queue(video_id):
    return video_id in load()["items"]


def post_upload_status(status, video_id):
    """Status body for a later videos.update(status) in an uploader (synthetic flag fix, verify step, post_verify.py):
    - video not in the gate queue (uploaded before the gate existed) -> unchanged (legacy behaviour)
    - in the queue, not yet flipped by the gate                      -> private, no publishAt
    - already flipped by the gate                                    -> keep what the gate set (never undo it)"""
    it = load()["items"].get(video_id)
    if not it:
        return status
    s = private_status(status)
    if it.get("state") in FLIPPED:
        tgt = it.get("verified") or it.get("claim_target") or it.get("external_status") or {}
        if tgt.get("privacyStatus"):
            s["privacyStatus"] = tgt["privacyStatus"]
        if tgt.get("publishAt"):
            s["publishAt"] = tgt["publishAt"]
    return s


def load():
    try:
        q = json.load(open(QUEUE, encoding="utf-8"))
    except FileNotFoundError:
        q = {}
    q.setdefault("items", {})
    return q


class Locked:
    """with Locked() as q: ...mutate q...  -> saved atomically on exit (re-read under lock, never clobbers)."""

    def __enter__(self):
        os.makedirs(QDIR, exist_ok=True)
        os.makedirs(os.path.dirname(LOCK), exist_ok=True)
        self.lk = open(LOCK, "a+")
        fcntl.flock(self.lk, fcntl.LOCK_EX)
        self.q = load()
        return self.q

    def __exit__(self, et, *a):
        try:
            if et is None:
                rz.atomic_write_json(QUEUE, self.q)
        finally:
            fcntl.flock(self.lk, fcntl.LOCK_UN)
            self.lk.close()


def _thumb_path(meta_path, meta):
    t = meta.get("thumbnail_file")
    if t and not os.path.isabs(t):
        t = os.path.join(os.path.dirname(os.path.abspath(meta_path)), t)
    if not t or not os.path.exists(t):
        import glob
        c = sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(meta_path)), "thumb", "*.jpg")))
        t = c[0] if c else t
    return t


def register(video_id, meta_path, meta=None, uploaded_status=None, publishAt=None, privacy=None, thumb=None, channel="globeflip"):
    """Add an uploaded (private) video to the publish queue. Idempotent: re-registering keeps progress.
    publishAt / privacy / thumb override meta.json (scripts whose schedule comes from argv or a constant)."""
    if video_id in NEVER_QUEUE:
        return None
    meta = meta if meta is not None else json.load(open(meta_path, encoding="utf-8"))
    pa = publishAt or meta.get("publishAt")
    intended = "private+publishAt" if pa else (privacy or meta.get("privacyStatus", "private"))
    assert intended in ("private+publishAt", "public", "unlisted", "private"), f"bad privacyStatus {intended}"
    thumb = thumb if thumb and os.path.exists(thumb) else _thumb_path(meta_path, meta)
    with Locked() as q:
        cur = q["items"].get(video_id)
        if cur:
            return cur
        q["items"][video_id] = it = dict(
            videoId=video_id, channel=channel, title=meta.get("title"), meta=os.path.abspath(meta_path), thumb=thumb,
            thumb_exists=bool(thumb and os.path.exists(thumb)),
            intended_privacy="public" if pa else intended, intended_publishAt=pa,
            uploaded_status=uploaded_status, registered_at=rz.iso(), state="pending",
            studio_edit=f"https://studio.youtube.com/video/{video_id}/edit")
    return it


def register_safe(video_id, meta_path, meta=None, **kw):
    """register() that never raises (an uploader must still write its upload.json); on failure it appends a
    gate_register_failed alert so the AI registers it by hand: fc_publish_queue.py add <id> <meta.json>."""
    try:
        it = register(video_id, meta_path, meta, **kw)
        print("publish gate: registered", video_id, "(private until the thumbnail is confirmed) ->", QUEUE, flush=True)
        return it
    except Exception as e:  # noqa: BLE001
        print("PUBLISH GATE REGISTER FAILED", video_id, type(e).__name__, str(e)[:200], flush=True)
        try:
            with open(rz.ALERTS, "a", encoding="utf-8") as f:
                f.write(json.dumps(dict(at=rz.iso(), watcher="fc_publish_queue", kind="gate_register_failed", key=video_id,
                                        severity="error", dry_run=False, meta=meta_path,
                                        message=f"{type(e).__name__}: {str(e)[:200]}; video is PRIVATE and not in the "
                                                f"publish queue. Run: fc_publish_queue.py add {video_id} {meta_path}"),
                                   ensure_ascii=False) + "\n")
        except OSError:
            pass
        return None


def main():
    if len(sys.argv) >= 4 and sys.argv[1] == "add":
        print(json.dumps(register(sys.argv[2], sys.argv[3]), ensure_ascii=False, indent=1))
    elif len(sys.argv) >= 2 and sys.argv[1] == "list":
        for vid, it in load()["items"].items():
            print(vid, it["state"], it.get("intended_privacy"), it.get("intended_publishAt"), it.get("title"))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
