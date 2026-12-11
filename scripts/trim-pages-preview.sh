#!/usr/bin/env bash
# Shrink the GitHub Pages preview build. Run only on the Actions checkout,
# before hugo. It deletes frozen version trees from the working tree and
# tells the content adapters to emit pages for latest and main only.
# Nothing here is committed; the version directories stay in git.
set -euo pipefail

cd "$(dirname "$0")/.."

keep_dir() {
  case "$1" in
    latest|main|_index.md|_content.gotmpl) return 0 ;;
    *) return 1 ;;
  esac
}

for section in kubernetes standalone; do
  dir="content/docs/$section"
  [ -d "$dir" ] || continue
  for child in "$dir"/*; do
    [ -e "$child" ] || continue
    base="$(basename "$child")"
    if keep_dir "$base"; then
      continue
    fi
    rm -rf "$child"
  done
done

# Screenshots for the pre-1.3 UI. latest and main do not reference them.
rm -rf assets/img/1.2-earlier

python3 - << 'PY'
from pathlib import Path
repls = {
    Path("content/docs/kubernetes/_content.gotmpl"): (
        '{{ $targets := slice "latest" "main" "1.7.x" "1.6.x" "1.5.x" }}',
        '{{ $targets := slice "latest" "main" }}',
    ),
    Path("content/docs/standalone/_content.gotmpl"): (
        '{{ $targets := slice "latest/reference" "main/reference" "1.7.x/reference" "1.6.x/reference" "1.5.x/reference" }}',
        '{{ $targets := slice "latest/reference" "main/reference" }}',
    ),
}
for path, (old, new) in repls.items():
    text = path.read_text()
    if old not in text:
        raise SystemExit(f"trim-pages-preview: target list not found in {path}")
    path.write_text(text.replace(old, new, 1))
PY
