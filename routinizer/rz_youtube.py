"""Minimal YouTube Data/Analytics client for Routinizer watchers (stdlib only).
Reads the OAuth client + refresh token from ~/.config/shorts-labs/ (same files as the FlipCut uploader).
Never prints or stores tokens."""
import json
import os
import urllib.error
import urllib.parse
import urllib.request

CONF = os.path.expanduser("~/.config/shorts-labs")
CLIENT = os.environ.get("YOUTUBE_CLIENT_SECRETS", os.path.join(CONF, "client_secret.json"))
TOKEN = os.environ.get("YOUTUBE_TOKEN", os.path.join(CONF, "youtube_token.json"))
Y = "https://www.googleapis.com/youtube/v3"
A = "https://youtubeanalytics.googleapis.com/v2/reports"
CHANNEL = "UCnHLNv3MZ3WuPRThbD5q8gA"  # FlipCut (from UPLOAD_QUEUE.json)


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
        try:
            err = json.loads(e.read().decode()).get("error", e.code)
        except ValueError:
            err = e.code
        raise AuthError(f"token refresh failed: {err}")
    return r["access_token"]


def get(at, url, params):
    """Read-only GET. Returns parsed json; raises AuthError on 401, RuntimeError on other HTTP errors."""
    import time
    u = url + "?" + urllib.parse.urlencode(params)
    for attempt in range(3):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"Authorization": "Bearer " + at}), timeout=60))
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:300]
            if e.code == 401:
                raise AuthError(f"HTTP 401 {msg}")
            if e.code >= 500 and attempt < 2:
                time.sleep(3 * (attempt + 1))
                continue
            raise RuntimeError(f"GET {url.rsplit('/', 1)[-1]} HTTP {e.code}: {msg}")
        except (urllib.error.URLError, OSError) as e:  # transient network/TLS errors
            if attempt < 2:
                time.sleep(3 * (attempt + 1))
                continue
            raise RuntimeError(f"GET {url.rsplit('/', 1)[-1]} network error: {e}")


def channel(at):
    return get(at, Y + "/channels", dict(part="contentDetails,statistics", mine="true"))["items"][0]


def all_uploads(at, ch, limit=500):
    """Every video on the channel (incl. private/scheduled) with snippet/status/statistics/contentDetails."""
    up = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, tok = [], None
    while len(ids) < limit:
        p = dict(part="contentDetails", playlistId=up, maxResults=50)
        if tok:
            p["pageToken"] = tok
        r = get(at, Y + "/playlistItems", p)
        ids += [i["contentDetails"]["videoId"] for i in r.get("items", [])]
        tok = r.get("nextPageToken")
        if not tok:
            break
    vids = {}
    for i in range(0, len(ids), 50):
        r = get(at, Y + "/videos", dict(part="snippet,contentDetails,statistics,status", id=",".join(ids[i:i + 50])))
        for v in r.get("items", []):
            vids[v["id"]] = dict(title=v["snippet"]["title"], pub=v["snippet"]["publishedAt"], dur=v["contentDetails"]["duration"],
                                 status=v["status"]["privacyStatus"], pubAt=v["status"].get("publishAt"), stats=v["statistics"])
    return vids


def report(at, **params):
    """Analytics query. get() retries transient errors; a final failure returns {'error': ...} (like weekly_1029.py) so one bad query
    doesn't sink the whole collection."""
    try:
        return get(at, A, dict(ids="channel==MINE", **params))
    except RuntimeError as e:
        return {"error": str(e)[:200]}
