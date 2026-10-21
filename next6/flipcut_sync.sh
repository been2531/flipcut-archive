#!/usr/bin/env bash
[ -n "${FLIPCUT_GH_TOKEN:-}" ] && export GH_TOKEN="$FLIPCUT_GH_TOKEN"
# FlipCut -> GitHub backup. Idempotent; safe to run anytime. Never deletes anything.
#   bash /workspace/next6/flipcut_sync.sh            # sync + commit + push + upload changed videos
#   FC_NO_VIDEOS=1 bash /workspace/next6/flipcut_sync.sh   # skip release uploads
set -uo pipefail
REPO="${FC_REPO:-been2531/flipcut-archive}"
CLONE="${FC_CLONE:-/workspace/flipcut-archive}"
STATE=/workspace/.flipcut_sync_state
LOG=/workspace/next6/flipcut_sync.log
HERE=/workspace/next6
mkdir -p "$STATE"
exec 9>"$STATE/lock"
if ! flock -n 9; then echo "$(date '+%F %T %Z') another sync is running; exit" >>"$LOG"; exit 0; fi
# log everything, but scrub anything token-shaped
exec > >(sed -u -E 's/(gh[pousr]_|github_pat_)[A-Za-z0-9_]+/[REDACTED]/g' | tee -a "$LOG") 2>&1
echo "=== $(date '+%F %T %Z') flipcut_sync start"
GITC=(git -C "$CLONE" -c credential.helper= -c 'credential.helper=!gh auth git-credential' -c http.postBuffer=1048576000)

# 1) select files (read-only on working dirs)
python3 "$HERE/flipcut_select.py" "$STATE/sel" || { echo "select failed"; exit 1; }

# 2) clone / init
REMOTE_OK=0
if gh repo view "$REPO" --json name >/dev/null 2>&1; then REMOTE_OK=1; fi
if [ ! -d "$CLONE/.git" ]; then
  if [ $REMOTE_OK = 1 ] && [ "$(gh api "repos/$REPO" --jq .size 2>/dev/null)" != "0" ]; then
    git -c credential.helper= -c 'credential.helper=!gh auth git-credential' clone "https://github.com/$REPO.git" "$CLONE"
  else
    mkdir -p "$CLONE" && git -C "$CLONE" init -q -b main && git -C "$CLONE" remote add origin "https://github.com/$REPO.git"
  fi
fi
git -C "$CLONE" config user.name "FlipCut Shorts Manager"
git -C "$CLONE" config user.email "been2531@users.noreply.github.com"
if [ $REMOTE_OK = 1 ] && "${GITC[@]}" ls-remote --exit-code origin main >/dev/null 2>&1; then
  "${GITC[@]}" pull -q --rebase origin main || echo "WARN: pull failed"
fi

# 3) copy (rsync, no --delete: files removed from working dirs stay in the archive)
if command -v rsync >/dev/null; then
  rsync -a --files-from="$STATE/sel/git_files.txt" /workspace/ "$CLONE/"
else   # fallback: tar pipe (same effect, copies only listed files)
  tar -C /workspace -cf - -T "$STATE/sel/git_files.txt" | tar -C "$CLONE" -xf -
fi

# 4) repo housekeeping files
cp "$HERE/flipcut_RESTORE.md" "$CLONE/RESTORE.md" 2>/dev/null || true
cp "$HERE/flipcut_gitignore" "$CLONE/.gitignore"
mkdir -p "$CLONE/.githooks" && cp "$HERE/flipcut_precommit.sh" "$CLONE/.githooks/pre-commit" && chmod +x "$CLONE/.githooks/pre-commit"
git -C "$CLONE" config core.hooksPath .githooks
python3 - "$STATE/sel/extra.json" "$CLONE/SKIPPED.json" <<'PY'
import json,sys; e=json.load(open(sys.argv[1])); json.dump(e["skipped"],open(sys.argv[2],"w"),indent=1)
PY

# 5) videos -> release assets (updates VIDEOS_MANIFEST.json)
if [ $REMOTE_OK = 1 ] && [ -z "${FC_NO_VIDEOS:-}" ]; then
  # releases need at least one commit on the remote
  if ! "${GITC[@]}" ls-remote --exit-code origin main >/dev/null 2>&1; then
    "${GITC[@]}" add -A && "${GITC[@]}" commit -q -m "FlipCut archive initial sync" && "${GITC[@]}" push -q -u origin main || echo "WARN: initial push failed"
  fi
  FC_REPO="$REPO" FC_CLONE="$CLONE" python3 "$HERE/flipcut_release.py" "$STATE/sel" || echo "WARN: some video uploads failed (will retry next run)"
fi

# 6) commit + push
"${GITC[@]}" add -A
if ! "${GITC[@]}" diff --cached --quiet; then
  N=$("${GITC[@]}" diff --cached --name-only | wc -l)
  "${GITC[@]}" commit -q -m "sync $(date '+%F %H:%M %Z') ($N files)" || { echo "ERROR: commit blocked (pre-commit secret check?)"; exit 1; }
  echo "committed $N files"
else
  echo "no file changes"
fi
if [ $REMOTE_OK = 1 ]; then
  "${GITC[@]}" push -q -u origin main && echo "pushed to github.com/$REPO" || echo "ERROR: push failed"
else
  echo "ERROR: remote repo $REPO not found/accessible - committed locally only in $CLONE"
fi
echo "=== $(date '+%F %T %Z') flipcut_sync done (repo size $(du -sh "$CLONE/.git" | cut -f1))"
