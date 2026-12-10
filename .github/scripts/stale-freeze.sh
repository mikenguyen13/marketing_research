#!/bin/sh
# Lists chapters whose committed _freeze/ cache no longer matches their source.
#
# Quarto keys each cache on the md5 of the chapter source with LF line endings,
# so any edit to a chapter, prose included, changes that hash. With the book's
# freeze: auto, Quarto would then re-execute the chapter, which fails on a runner
# that has none of the chapter R packages. CI therefore renders with
# --profile ci (_quarto-ci.yml, freeze: true), and this script names the
# chapters whose cache is behind so a local render can refresh them. It reports
# a notice, not a failure, so the run stays green.
stale=""
for json in _freeze/*/execute-results/html.json; do
  [ -f "$json" ] || continue
  name=$(basename "$(dirname "$(dirname "$json")")")
  src=""
  for ext in qmd Rmd; do
    if [ -f "$name.$ext" ]; then
      src="$name.$ext"
      break
    fi
  done
  [ -n "$src" ] || continue
  cached=$(sed -n 's/^ *"hash": *"\([0-9a-f]*\)".*/\1/p' "$json" | head -n 1)
  current=$(tr -d '\r' < "$src" | md5sum | cut -d' ' -f1)
  [ "$cached" = "$current" ] || stale="$stale $src"
done

if [ -n "$stale" ]; then
  echo "::notice::_freeze/ is behind the source for:$stale. CI renders these from their cached output. Render them locally and commit _freeze/ to refresh."
else
  echo "Every _freeze/ cache matches its chapter source."
fi
