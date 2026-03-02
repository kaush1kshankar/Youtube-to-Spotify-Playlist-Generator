#!/usr/bin/env bash
set -euo pipefail
read -rp "Remote URL: " REMOTE_URL
if ! git remote | grep -q '^origin$'; then
  git remote add origin "$REMOTE_URL"
else
  git remote set-url origin "$REMOTE_URL"
fi
git push -u origin "$(git rev-parse --abbrev-ref HEAD)"
