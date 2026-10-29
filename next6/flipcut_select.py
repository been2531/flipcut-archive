#!/usr/bin/env python3
"""FlipCut archive selector. Prints (to files) the list of files to put in git
and the list of deliverable videos for GitHub Releases. Read-only on sources."""
import os, re, sys, json, time

ROOTS = ["next6", "xshorts", "bgmstudy"]          # relative to /workspace
BASE = "/workspace"
MAX_GIT = 49 * 1024 * 1024      # hard cap for any file in git
MAX_IMG = 2 * 1024 * 1024       # images/sheets
MAX_AUDIO = 2 * 1024 * 1024     # only sfx library audio
# icon libraries: geo_template/assets/icon_lib (free 3D sets, small PNGs) + icons_hf_web (Higgsfield 4K web renders)
ICON_LIB = "next6/eng_test/geo_template/assets/icon_lib/"
HF_WEB = "next6/eng_test/geo_template/assets/icons_hf_web/"
MAX_IMG_HFWEB = 25 * 1024 * 1024       # per 4K render
HFWEB_BUDGET = 400 * 1024 * 1024       # total in git; beyond this -> skipped["too_big"] (move to a release tarball)
TEXT_EXT = {"py","sh","js","mjs","mts","cjs","ts","tsx","md","json","txt","yaml","yml","toml",
            "cfg","ini","conf","csv","tsv","geojson","srt","vtt","ass","cuts","loud","html","css",
            "tmpl","jsonl","xml","svg"}
IMG_EXT = {"jpg","jpeg","png","webp","gif"}
AUD_EXT = {"mp3","wav","ogg","m4a","flac"}
SKIP_DIRS = {"__pycache__","node_modules",".git","frames","frame","fr","thumbs","tiles","cache",
             "_cache",".cache",".fc_cache","_lcache","tts","parts","_scratch","tmp","p","takes","tts_test","dl"}
SKIP_DIR_RE = re.compile(r"^(frames?_.*|.*_frames?|venv.*|\.venv)$")
SECRET_NAME_RE = re.compile(r"(token|cookie|oauth|credential|secret|client_id|client_secret|passw|apikey|api_key|\.pem$|\.key$|^\.env|id_rsa|session)", re.I)
SECRET_CONTENT_RE = re.compile(rb"(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|ya29\.[A-Za-z0-9_\-]{20,}|1//0[A-Za-z0-9_\-]{30,}|AIza[0-9A-Za-z_\-]{35}|sk-[A-Za-z0-9_\-]{32,}|xox[abposr]-[A-Za-z0-9\-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|\"(refresh_token|access_token|client_secret)\"\s*:\s*\"[^\"]{12,}\"|GOCSPX-[A-Za-z0-9_\-]{20,})")
OWN_VIDEO_ROOT = "next6/eng_test/"
REF_DIR = "next6/eng_test/research1021/"
YTID = re.compile(r"^([A-Za-z0-9_-]{11})(?:_lq)?\.mp4$")
MIN_AGE = 120   # seconds: skip files still being written

def ext(n): return n.rsplit(".",1)[-1].lower() if "." in n else ""

def main(out_dir):
    now = time.time()
    git, vids, refs, skipped = [], [], [], {"secret_name":[], "secret_content":[], "too_big":[], "young":[]}
    hfweb_bytes = 0
    for r in ROOTS:
        top = os.path.join(BASE, r)
        if not os.path.isdir(top): continue
        for dp, dns, fns in os.walk(top):
            rel_dp = os.path.relpath(dp, BASE)
            keep = []
            for d in dns:
                if d == "tts" and rel_dp.endswith("/ggt"): keep.append(d); continue
                if d == "thumbs" and rel_dp.endswith("geo_template"): keep.append(d); continue   # thumbnail composer code (fc_post thumb stage)   # episode tts: words/takes json only (timing source of truth)
                if d in SKIP_DIRS or SKIP_DIR_RE.match(d): continue
                if rel_dp.endswith("voices") and d == "raw": continue
                if rel_dp.endswith("maps3") and d == "tiles": continue
                if rel_dp.startswith("xshorts") and d.startswith("sec_"): continue   # raw SEC filings, re-downloadable
                keep.append(d)
            dns[:] = keep
            for f in fns:
                p = os.path.join(dp, f); rel = os.path.relpath(p, BASE)
                try: st = os.lstat(p)
                except OSError: continue
                if not os.path.isfile(p) or os.path.islink(p): continue
                e = ext(f); sz = st.st_size
                if "/ggt/tts" in rel and not (e == "json" or re.match(r"^L\d+[a-z]?_c\.wav$", f)): continue
                if "/ggt/tts" in rel and e == "wav": ok_voice = sz <= MAX_GIT
                else: ok_voice = False
                if e == "mp4":
                    if rel.startswith("xshorts/study/"):
                        refs.append({"path": rel, "size": sz, "source": "third-party X post (downloaded for study)"})
                        continue
                    if rel.startswith(REF_DIR):
                        m = YTID.match(f)
                        refs.append({"path": rel, "size": sz,
                                     "youtube_url": ("https://www.youtube.com/shorts/"+m.group(1)) if m and not f[:2] in ("A1","B1") else None})
                        continue
                    if (rel.startswith(OWN_VIDEO_ROOT) or rel.startswith("xshorts/")) and f != "video.mp4" or (rel.startswith("xshorts/work/") and f == "video.mp4"):
                        if now - st.st_mtime < MIN_AGE: skipped["young"].append(rel); continue
                        vids.append(rel)
                    continue
                if SECRET_NAME_RE.search(f): skipped["secret_name"].append(rel); continue
                ok = False
                if e in TEXT_EXT or f in ("Makefile","Dockerfile") or e in ("bak",) or re.search(r"\.(py|md|json|sh|mts|js)\.bak", f):
                    ok = sz <= MAX_GIT
                elif e in IMG_EXT and rel.startswith(HF_WEB):
                    if now - st.st_mtime < MIN_AGE: skipped["young"].append(rel); continue
                    if sz > MAX_IMG_HFWEB or hfweb_bytes + sz > HFWEB_BUDGET: skipped["too_big"].append(rel); continue
                    ok = True; hfweb_bytes += sz
                elif e in IMG_EXT: ok = sz <= MAX_IMG
                elif e in AUD_EXT: ok = (("/sfxlib/" in rel) and sz <= MAX_AUDIO) or ok_voice
                if not ok:
                    if e in TEXT_EXT and sz > MAX_GIT: skipped["too_big"].append(rel)
                    continue
                if e in TEXT_EXT or e == "bak" or ".bak" in f:
                    try:
                        with open(p, "rb") as fh: data = fh.read()
                        if SECRET_CONTENT_RE.search(data): skipped["secret_content"].append(rel); continue
                    except OSError: continue
                git.append(rel)
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir,"git_files.txt"),"w").write("\n".join(git)+"\n")
    open(os.path.join(out_dir,"videos.txt"),"w").write("\n".join(vids)+"\n")
    json.dump({"third_party_refs": refs, "skipped": skipped}, open(os.path.join(out_dir,"extra.json"),"w"), indent=1)
    tot = sum(os.path.getsize(os.path.join(BASE,x)) for x in git)
    print(f"git_files={len(git)} git_bytes={tot} videos={len(vids)} refs={len(refs)} "
          f"skip_secret_name={len(skipped['secret_name'])} skip_secret_content={len(skipped['secret_content'])} "
          f"skip_big={len(skipped['too_big'])} skip_young={len(skipped['young'])}")

if __name__ == "__main__": main(sys.argv[1])
