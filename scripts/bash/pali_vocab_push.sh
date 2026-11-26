#!/bin/bash

# Push generated vocabulary files in the DPD Pali courses repository.

set -euo pipefail

COURSES_DIR="$HOME/Documents/dpd-pali-courses"
GENERATED_PATHS=(
    "docs/generated/vocab"
    "docs/generated/abbreviations.md"
)

cd "$COURSES_DIR"

git status --short -- "${GENERATED_PATHS[@]}"

# Fallback: vocab_abbrev_pali_course.py normally commits its own output already.
# --porcelain also sees new untracked files, which git diff --quiet misses.
if [[ -n "$(git status --porcelain -- "${GENERATED_PATHS[@]}")" ]]; then
    git add -- "${GENERATED_PATHS[@]}"
    git commit -m "update pali course vocab" -- "${GENERATED_PATHS[@]}"
fi

# Push when any unpushed commit touches the generated pages, whoever made it.
if [[ -n "$(git log --oneline '@{u}..HEAD' -- "${GENERATED_PATHS[@]}")" ]]; then
    git push
fi
