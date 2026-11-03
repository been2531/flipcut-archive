#!/usr/bin/env python3
"""GlobeFlip (FlipCut) publish queue: uploads go up PRIVATE, then flipcut_publish_gate.py makes them
public / scheduled only after the custom thumbnail is confirmed live.

Upload scripts call (stdlib only, no secrets):
    sys.path.insert(0, "/home/box/routinizer/repos/flipcut-archive-routinizer/routinizer")
    import fc_publish_queue as pq
    body["status"] = pq.private_status(body["status"])          # strips publishAt, forces private
    ... upload ...
    pq.register(video_id, meta_path, meta)                       # intended privacy/publishAt + thumb path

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


def private_status(status):
    """Copy of an upload status body that is always private with no publishAt."""
    s = dict(status)
    s.pop("publishAt", None)
    s["privacyStatus"] = "private"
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


def register(video_id, meta_path, meta=None, uploaded_status=None):
    """Add an uploaded (private) video to the publish queue. Idempotent: re-registering keeps progress."""
    meta = meta if meta is not None else json.load(open(meta_path, encoding="utf-8"))
    pa = meta.get("publishAt")
    intended = "private+publishAt" if pa else meta.get("privacyStatus", "private")
    assert intended in ("private+publishAt", "public", "unlisted", "private"), f"bad privacyStatus {intended}"
    thumb = _thumb_path(meta_path, meta)
    with Locked() as q:
        cur = q["items"].get(video_id)
        if cur:
            return cur
        q["items"][video_id] = it = dict(
            videoId=video_id, title=meta.get("title"), meta=os.path.abspath(meta_path), thumb=thumb,
            thumb_exists=bool(thumb and os.path.exists(thumb)),
            intended_privacy="public" if pa else intended, intended_publishAt=pa,
            uploaded_status=uploaded_status, registered_at=rz.iso(), state="pending",
            studio_edit=f"https://studio.youtube.com/video/{video_id}/edit")
    return it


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
