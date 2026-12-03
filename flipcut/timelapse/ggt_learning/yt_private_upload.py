#!/usr/bin/env python3
"""Private YouTube upload for the Actions workflow (stdlib only; never prints a credential).

Uploads every episode whose QC verdict is not FAIL as PRIVATE, then adds it to the "Current Issues" playlist
(an existing one is reused; otherwise created PRIVATE).
Same insert body the box uploader uses (categoryId 27, selfDeclaredMadeForKids false, containsSyntheticMedia true).
The box uploader's contract (topic approval files, publish-gate queue, custom thumbnails, 24 localizations) lives on
the box and cannot run in CI, so this script keeps only the safe core: channel guard, private status, never twice.

Scheduled release: with PUBLISH_AT set, that same private upload also carries status.publishAt, so YouTube makes
the video public at that time and nobody has to press publish in Studio.  A naive value is read as KST (the
workflow sets TZ=Asia/Seoul); it must be at least MIN_LEAD_MINUTES ahead, or it is refused before any network
call and nothing is uploaded.  Without PUBLISH_AT the request body is the old one byte for byte.

env: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN, OUT_DIR, EPISODES, EXPECT_CHANNEL_ID,
     TITLE_VERSION (optional, e.g. "v2": the title becomes "<title> (v2)" so a re-render never collides with, or
     replaces, an earlier upload),
     PUBLISH_AT (optional: KST "2026-12-06 10:00" or any ISO-8601 with an offset; empty = no schedule)
Writes OUT_DIR/upload_results.json. Exit code is always 0 so the Telegram step still runs.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import ci_common as C

Y = "https://www.googleapis.com/youtube/v3"
UP = "https://www.googleapis.com/upload/youtube/v3/videos"
PLAYLIST_TITLE = "Current Issues"
PLAYLIST_ALIASES = ("current issues", "current affairs", "world issues")
KST = dt.timezone(dt.timedelta(hours=9), "KST")
MIN_LEAD_MINUTES = 15            # a release closer than this is almost certainly a typo, not a plan
META = {
    "red_sea": {
        "title": "Why 12% of World Trade Squeezes Through One Narrow Gap",
        "description": "The Red Sea, Bab el-Mandeb and the Suez Canal: how attacks on shipping pushed a huge share of "
                       "world trade around Africa.\n\n#Shorts #CurrentIssues #RedSea #Geopolitics",
        "tags": ["Red Sea", "Bab el-Mandeb", "Suez Canal", "Houthis", "shipping", "geopolitics", "current issues"],
    },
    "panama_canal": {
        "title": "Panama Canal: 5% of World Trade Through One Dry Lake",
        "description": "How the Panama Canal works, why a drought at Gatun Lake cuts crossings, and what it does to "
                       "global shipping.\n\n#Shorts #CurrentIssues #PanamaCanal #Geopolitics",
        "tags": ["Panama Canal", "Gatun Lake", "drought", "shipping", "global trade", "geopolitics", "current issues"],
    },
    "hormuz_strait": {
        "title": "Strait of Hormuz: The Gap That Carries a Fifth of the World's Oil",
        "description": "Why one narrow strait between Iran and Oman matters to the world's oil and gas supply.\n\n"
                       "#Shorts #CurrentIssues #StraitOfHormuz #Geopolitics",
        "tags": ["Strait of Hormuz", "oil", "Iran", "Oman", "shipping", "geopolitics", "current issues"],
    },
}


def http(method, url, body=None, raw=None, headers=None, tok=None, tries=4):
    h = dict(headers or {})
    if tok:
        h["Authorization"] = "Bearer " + tok
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    if body is not None and raw is None:
        h["Content-Type"] = "application/json; charset=UTF-8"
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=h, method=method)
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.status, dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            body_ = e.read()
            if e.code in (500, 502, 503, 504) and i < tries - 1:
                time.sleep(2 ** i)
                last = e
                continue
            return e.code, dict(e.headers), body_
        except (urllib.error.URLError, TimeoutError) as e:
            last = e
            time.sleep(2 ** i)
    raise RuntimeError(f"network error: {type(last).__name__}")


def jget(tok, path, **q):
    s, _, b = http("GET", f"{Y}{path}?{urllib.parse.urlencode(q)}", tok=tok)
    if s != 200:
        raise RuntimeError(f"GET {path} -> {s}")
    return json.loads(b)


class PublishAtError(ValueError):
    """A PUBLISH_AT that must stop the run before it touches the network."""


def publish_at_plan(raw, *, now=None, min_lead_minutes=MIN_LEAD_MINUTES):
    """PUBLISH_AT -> (UTC 'YYYY-MM-DDTHH:MM:SSZ', 'YYYY-MM-DD HH:MM KST'), or (None, None) when empty.

    A naive value is read as KST; a value with an offset is taken as written.  `now` (an aware
    datetime) and `min_lead_minutes` let a test pin the clock; their defaults are the real clock
    and the 15 minutes the workflow documents.
    """
    s = (raw or "").strip()
    if not s:
        return None, None
    if "T" not in s and " " not in s:
        raise PublishAtError(f"PUBLISH_AT {raw!r} has no time (\"2026-12-06\" would mean midnight KST); "
                             f"write it as \"2026-12-06 10:00\"")
    try:
        t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        raise PublishAtError(f"PUBLISH_AT is not ISO-8601: {raw!r} "
                             f"(use \"2026-12-06 10:00\" in KST, or an ISO-8601 value with an offset)") from None
    if t.tzinfo is None:
        t = t.replace(tzinfo=KST)
    utc = t.astimezone(dt.timezone.utc)
    ref = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    if utc < ref + dt.timedelta(minutes=min_lead_minutes):
        raise PublishAtError(f"PUBLISH_AT {t.astimezone(KST):%Y-%m-%d %H:%M} KST is not at least "
                             f"{min_lead_minutes} minutes ahead")
    return utc.strftime("%Y-%m-%dT%H:%M:%SZ"), t.astimezone(KST).strftime("%Y-%m-%d %H:%M KST")


def video_body(meta: dict, publish_at_utc=None) -> dict:
    """The insert body. privacyStatus is always private; publishAt appears only when one was asked for."""
    status = {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True,
              "embeddable": True, "publicStatsViewable": True, "license": "youtube"}
    if publish_at_utc:
        status["publishAt"] = publish_at_utc
    assert status["privacyStatus"] == "private"
    return {"snippet": {"title": meta["title"], "description": meta["description"], "tags": meta["tags"],
                         "categoryId": "27", "defaultLanguage": "en", "defaultAudioLanguage": "en"},
            "status": status}


def access_token() -> str:
    data = urllib.parse.urlencode({"client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
                                   "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    s, _, b = http("POST", "https://oauth2.googleapis.com/token", raw=data,
                   headers={"Content-Type": "application/x-www-form-urlencoded"}, tries=2)
    if s != 200:
        raise RuntimeError(f"token refresh failed ({s})")
    return json.loads(b)["access_token"]


def upload(tok: str, path: str, meta: dict, publish_at_utc=None) -> str:
    body = video_body(meta, publish_at_utc)
    size = os.path.getsize(path)
    s, h, b = http("POST", f"{UP}?uploadType=resumable&part=snippet,status", body=body, tok=tok,
                   headers={"X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)}, tries=2)
    if s != 200:
        raise RuntimeError(f"upload session -> {s}")
    loc = {k.lower(): v for k, v in h.items()}["location"]
    chunk = 8 * 1024 * 1024
    with open(path, "rb") as f:
        pos = 0
        while pos < size:
            part = f.read(chunk)
            end = pos + len(part) - 1
            s, _, b = http("PUT", loc, raw=part, headers={"Content-Range": f"bytes {pos}-{end}/{size}",
                                                         "Content-Type": "video/mp4"})
            if s in (200, 201):
                return json.loads(b)["id"]
            if s != 308:
                raise RuntimeError(f"upload chunk -> {s}")
            pos = end + 1
    raise RuntimeError("upload ended without a video id")


def find_playlist(tok: str):
    tokp = None
    while True:
        q = {"part": "snippet,status", "mine": "true", "maxResults": 50}
        if tokp:
            q["pageToken"] = tokp
        d = jget(tok, "/playlists", **q)
        for p in d.get("items", []):
            t = p["snippet"]["title"].strip().lower()
            if t in PLAYLIST_ALIASES or t == PLAYLIST_TITLE.lower():
                return p["id"]
        tokp = d.get("nextPageToken")
        if not tokp:
            return None


def main() -> int:
    out, eps = os.environ["OUT_DIR"], os.environ["EPISODES"].split()
    res = {"videos": {}, "playlist": None, "error": None, "publish_at": None}
    path = f"{out}/upload_results.json"
    try:
        # First thing, before any credential or HTTP call: a schedule that cannot be honoured
        # (not ISO, in the past, inside the 15-minute lead) stops the run with zero uploads.
        try:
            pub_utc, pub_kst = publish_at_plan(os.environ.get("PUBLISH_AT"))
        except PublishAtError as ex:
            res["error"] = f"nothing uploaded: {ex}"
            print("upload error:", res["error"])
            return 0
        if pub_utc:
            res["publish_at"] = {"utc": pub_utc, "kst": pub_kst}
            print("publish_at:", pub_kst, "->", pub_utc)
        todo = []
        for e in eps:
            v = C.verdict(out, e)
            if v["status"] == "FAIL":
                print(f"{e}: QC FAIL, upload skipped")
            elif not os.path.isfile(f"{out}/{e}.mp4"):
                print(f"{e}: no mp4, upload skipped")
            else:
                todo.append(e)
        if not todo:
            return 0
        if not all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")):
            res["error"] = "YouTube credentials are not set as repo secrets"
            return 0
        tok = access_token()
        ch = jget(tok, "/channels", part="id,snippet,contentDetails", mine="true")["items"][0]
        if ch["id"] != os.environ["EXPECT_CHANNEL_ID"]:
            res["error"] = "token belongs to a different channel; nothing uploaded"
            return 0
        print("channel ok:", ch["snippet"].get("customUrl"))
        existing = {}
        uploads_pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
        d = jget(tok, "/playlistItems", part="snippet", playlistId=uploads_pl, maxResults=50)
        for it in d.get("items", []):
            existing[it["snippet"]["title"]] = it["snippet"]["resourceId"]["videoId"]
        pl = find_playlist(tok)
        if not pl:
            s, _, b = http("POST", f"{Y}/playlists?part=snippet,status", tok=tok, tries=1,
                           body={"snippet": {"title": PLAYLIST_TITLE, "defaultLanguage": "en",
                                             "description": "Explainers on the issues in the news."},
                                 "status": {"privacyStatus": "private"}})
            if s != 200:
                raise RuntimeError(f"playlist create -> {s}")
            pl = json.loads(b)["id"]
        res["playlist"] = f"https://www.youtube.com/playlist?list={pl}"
        ver = (os.environ.get("TITLE_VERSION") or "").strip()
        for e in todo:
            m = dict(META[e])
            if ver:
                m["title"] = f"{m['title']} ({ver})"
            if m["title"] in existing:                       # never twice
                vid, state = existing[m["title"]], "already on the channel (not uploaded again)"
                if pub_kst:
                    state += "; its release schedule was NOT changed"
            else:
                vid, state = upload(tok, f"{out}/{e}.mp4", m, pub_utc), "uploaded PRIVATE"
                if pub_kst:
                    state += f", scheduled {pub_kst}"
                s, _, b = http("POST", f"{Y}/playlistItems?part=snippet", tok=tok, tries=2,
                               body={"snippet": {"playlistId": pl, "resourceId": {"kind": "youtube#video", "videoId": vid}}})
                if s != 200:
                    state += f" (playlist add failed {s})"
            res["videos"][e] = {"id": vid, "state": state, "studio": f"https://studio.youtube.com/video/{vid}/edit",
                                "watch": f"https://youtu.be/{vid}"}
            print(f"{e}: {state}")
    except Exception as ex:                                   # report, never retry through another route
        res["error"] = str(ex)[:200]
        print("upload error:", res["error"])
    finally:
        json.dump(res, open(path, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
