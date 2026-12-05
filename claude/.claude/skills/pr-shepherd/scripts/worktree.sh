#!/usr/bin/env bash
# Prepare an isolated, up-to-date checkout of the PR head so fixes never touch the user's working copy.
# Prints the worktree path. Detached HEAD at origin/<head>; push with: git push origin HEAD:<head>
# Usage: bash worktree.sh <owner/repo> <pr>   (run from the user's local clone if there is one)
set -euo pipefail
repo="$1"; pr="$2"
here="$(cd "$(dirname "$0")" && pwd)"
dir="$(python3 "$here/state.py" "$repo" "$pr" dir)"; mkdir -p "$dir"
wt="$dir/wt"
head="$(gh pr view "$pr" -R "$repo" --json headRefName --jq .headRefName)"

# Find a local clone of this repo to hang the worktree off; clone one if cwd isn't it.
src=""
if git rev-parse --show-toplevel >/dev/null 2>&1; then
  url="$(git remote get-url origin 2>/dev/null || true)"
  [[ "$url" == *"$repo"* || "$url" == *"$repo.git"* ]] && src="$(git rev-parse --show-toplevel)"
fi
if [[ -z "$src" ]]; then
  src="$dir/clone"
  [[ -d "$src/.git" ]] || gh repo clone "$repo" "$src" -- --quiet >&2
fi

# Several PRs' fixers can share one clone; retry when another git process holds a lock.
retry() { local i; for i in 1 2 3 4 5; do "$@" && return 0; sleep $((i * 2)); done; return 1; }

retry git -C "$src" fetch --quiet origin "+refs/heads/$head:refs/remotes/origin/$head" >&2
if [[ ! -e "$wt/.git" ]]; then
  retry git -C "$src" worktree add --quiet --detach "$wt" "origin/$head" >&2
else
  if [[ -n "$(git -C "$wt" status --porcelain)" ]]; then
    echo "worktree $wt has uncommitted changes; refusing to reset" >&2; exit 2
  fi
  git -C "$wt" checkout --quiet --detach "origin/$head" >&2
fi
echo "$wt"
