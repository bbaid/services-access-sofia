#!/usr/bin/env bash
# Publish the interactive map to GitHub Pages.
#
# Copies outputs/interactive/index.html -> docs/index.html, commits, and pushes.
# Usage:
#   scripts/publish.sh                 # copy, commit, push
#   scripts/publish.sh -m "message"    # custom commit message
#   scripts/publish.sh --no-push       # copy + commit only (you push later)
set -euo pipefail

# repo root = parent of this script's dir, regardless of where it's called from
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

SRC="outputs/interactive/index.html"
DST="docs/index.html"
MSG="Update interactive map"
PUSH=1

while [ $# -gt 0 ]; do
  case "$1" in
    -m|--message) MSG="$2"; shift 2 ;;
    --no-push)    PUSH=0; shift ;;
    -h|--help)    grep '^#' "$0" | grep -v '^#!' | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

# --- checks ---------------------------------------------------------------
[ -f "$SRC" ] || { echo "ERROR: $SRC not found. Run notebook 06 first." >&2; exit 1; }

if grep -q 'PASTE_YOUR_MAPBOX' "$SRC"; then
  echo "ERROR: $SRC still has the placeholder token." >&2
  echo "       Add a public pk.* token to config.local.json and re-run notebook 06." >&2
  exit 1
fi

if grep -q 'const TOKEN = ""' "$SRC"; then
  echo "ERROR: $SRC has an empty token — the map will render blank." >&2
  exit 1
fi

# --- publish --------------------------------------------------------------
mkdir -p docs
[ -f docs/.nojekyll ] || touch docs/.nojekyll
cp "$SRC" "$DST"
git add "$DST" docs/.nojekyll

if git diff --cached --quiet -- "$DST"; then
  echo "No change in $DST — nothing to publish."
  exit 0
fi

git commit -q -m "$MSG"
echo "Committed: $MSG"

if [ "$PUSH" -eq 1 ]; then
  BRANCH="$(git rev-parse --abbrev-ref HEAD)"
  git push origin "$BRANCH"
  echo "Pushed to origin/$BRANCH."
  echo "Live shortly at: https://bbaid.github.io/services-access-sofia/"
else
  echo "Skipped push (--no-push). Run 'git push' when ready."
fi
