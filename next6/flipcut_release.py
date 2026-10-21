#!/usr/bin/env python3
"""Upload changed FlipCut deliverable videos as GitHub Release assets and keep
VIDEOS_MANIFEST.json in the archive repo. Only files whose sha256 changed are uploaded.
Never deletes assets or releases."""
import os, sys, json, hashlib, subprocess, time, datetime, tempfile

BASE = "/workspace"
REPO = os.environ.get("FC_REPO", "been2531/flipcut-archive")
CLONE = os.environ.get("FC_CLONE", "/workspace/flipcut-archive")
STATE = "/workspace/.flipcut_sync_state"
MANIFEST = os.path.join(CLONE, "VIDEOS_MANIFEST.json")
MAX_ASSET = 2 * 1024**3 - 1

def log(*a): print("[release]", *a, flush=True)

def sha256(p, cache):
    st = os.stat(p); key = f"{p}|{st.st_size}|{int(st.st_mtime)}"
    if key in cache: return cache[key]
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    cache[key] = h.hexdigest(); return cache[key]

def gh(*args, check=True):
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"gh {args[0]} {args[1] if len(args)>1 else ''} failed: {r.stderr.strip()[:300]}")
    return r

def main(sel_dir):
    os.makedirs(STATE, exist_ok=True)
    cpath = os.path.join(STATE, "sha_cache.json")
    cache = json.load(open(cpath)) if os.path.exists(cpath) else {}
    man = json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {"videos": {}, "third_party_refs": []}
    extra = json.load(open(os.path.join(sel_dir, "extra.json")))
    vids = [l for l in open(os.path.join(sel_dir, "videos.txt")).read().split("\n") if l]
    tag = "videos-" + datetime.datetime.now().strftime("%Y%m%d")
    have_tag = None
    by_sha = {v["sha256"]: v for v in man["videos"].values() if v.get("url")}
    uploaded, reused, failed = 0, 0, 0
    tmpd = tempfile.mkdtemp(prefix="fc_assets_")
    try:
        for rel in vids:
            p = os.path.join(BASE, rel)
            if not os.path.exists(p): continue
            sz = os.path.getsize(p)
            if sz > MAX_ASSET: log("too big for release asset, skipped:", rel); continue
            digest = sha256(p, cache)
            old = man["videos"].get(rel)
            if old and old.get("sha256") == digest and old.get("url"):
                continue
            entry = {"path": rel, "size": sz, "sha256": digest,
                     "mtime": datetime.datetime.fromtimestamp(os.path.getmtime(p)).isoformat(timespec="seconds")}
            if digest in by_sha:     # identical bytes already uploaded under another path
                src = by_sha[digest]
                entry.update(tag=src["tag"], asset=src["asset"], url=src["url"], dedup_of=src["path"])
                man["videos"][rel] = entry; reused += 1; continue
            if have_tag is None:
                r = gh("release", "view", tag, "-R", REPO, check=False)
                if r.returncode != 0:
                    gh("release", "create", tag, "-R", REPO, "--title", f"FlipCut videos {tag[7:]}",
                       "--notes", "Rolling daily release of FlipCut deliverable videos. See VIDEOS_MANIFEST.json for original paths.")
                have_tag = True
            asset = rel.replace("/", "__")
            link = os.path.join(tmpd, asset)
            if os.path.lexists(link): os.remove(link)
            os.symlink(p, link)
            try:
                gh("release", "upload", tag, link, "-R", REPO, "--clobber")
            except Exception as e:
                log("upload failed:", rel, str(e)[:200]); failed += 1; continue
            url = f"https://github.com/{REPO}/releases/download/{tag}/{asset}"
            entry.update(tag=tag, asset=asset, url=url)
            man["videos"][rel] = entry; by_sha[digest] = entry; uploaded += 1
            log("uploaded", rel, f"{sz/1e6:.1f}MB")
            json.dump(man, open(MANIFEST, "w"), indent=1, sort_keys=True)   # save progress
    finally:
        json.dump(cache, open(cpath, "w"))
        for f in os.listdir(tmpd): os.remove(os.path.join(tmpd, f))
        os.rmdir(tmpd)
    refs = {r["path"]: r for r in man.get("third_party_refs", [])}
    for r in extra["third_party_refs"]: refs[r["path"]] = r
    man["third_party_refs"] = sorted(refs.values(), key=lambda r: r["path"])
    man["note"] = ("videos: our own deliverables, stored as GitHub Release assets (url). "
                   "third_party_refs: downloaded reference videos NOT uploaded (copyright); re-download from youtube_url if needed.")
    man["updated"] = datetime.datetime.now().isoformat(timespec="seconds")
    json.dump(man, open(MANIFEST, "w"), indent=1, sort_keys=True)
    log(f"uploaded={uploaded} dedup_reused={reused} failed={failed} total_tracked={len(man['videos'])}")
    return 1 if failed else 0

if __name__ == "__main__": sys.exit(main(sys.argv[1]))
