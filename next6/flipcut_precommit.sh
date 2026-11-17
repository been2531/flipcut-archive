#!/usr/bin/env bash
# Block commits containing token/credential-shaped strings or secret-named files.
fail=0
while IFS= read -r -d '' f; do
  case "$(basename "$f")" in
    *token*|*cookie*|*oauth*|*credential*|*secret*|*.pem|*.key|.env*|id_rsa*) echo "pre-commit: secret-like filename blocked: $f"; fail=1; continue;;
  esac
  if git show ":$f" 2>/dev/null | grep -qaE 'gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|ya29\.[A-Za-z0-9_-]{20,}|1//0[A-Za-z0-9_-]{30,}|AIza[0-9A-Za-z_-]{35}|sk-[A-Za-z0-9_-]{32,}|xox[abposr]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"(refresh_token|access_token|client_secret)"[[:space:]]*:[[:space:]]*"[^"]{12,}"|GOCSPX-[A-Za-z0-9_-]{20,}'; then
    echo "pre-commit: token-like content blocked: $f"; fail=1
  fi
  sz=$(git cat-file -s ":$f" 2>/dev/null || echo 0)
  if [ "$sz" -gt 49000000 ]; then echo "pre-commit: file >49MB blocked: $f"; fail=1; fi
done < <(git diff --cached --name-only --diff-filter=AM -z)
exit $fail
