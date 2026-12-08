#!/usr/bin/env bash
# Delete a finished PR's scratch state: the fixer worktree (if any), the skill's own clone (if any)
# and the PR's state dir under ~/.cache/pr-shepherd. Nothing else: never branches, repos or the
# user's checkout. Safe to run twice.
# Usage: bash cleanup.sh <owner/repo> <pr>
set -euo pipefail
S="$(cd "$(dirname "$0")" && pwd)"
repo="$1"; pr="$2"
D="$(python3 "$S/state.py" "$repo" "$pr" dir)"
root="$HOME/.cache/pr-shepherd"
case "$D" in
  "$root"/*/pr-*) ;;
  *) echo "refusing: $D is not a pr-shepherd state dir under $root" >&2; exit 1 ;;
esac
[[ -d "$D" ]] || { echo "nothing to clean: $D"; exit 0; }

wt="$D/wt"
if [[ -e "$wt/.git" ]]; then
  # The worktree hangs off a local clone (often the user's repo); remove it through git so that
  # clone's worktree list stays clean. If that fails (clone moved or gone), prune it afterwards.
  common="$(git -C "$wt" rev-parse --git-common-dir 2>/dev/null || true)"
  git -C "$wt" worktree remove --force "$wt" 2>/dev/null || true
  rm -rf "$wt"
  [[ -n "$common" && -d "$common" ]] && git --git-dir="$common" worktree prune 2>/dev/null || true
fi

rm -rf "$D"
rmdir "$(dirname "$D")" 2>/dev/null || true   # the repo dir, only if no other PR is using it
echo "removed $D"
