#!/usr/bin/env bash
# Poll a PR until it needs attention, then print the classification JSON and exit.
# Costs no tokens while waiting. Run with Bash run_in_background; you are re-invoked when it exits.
# Exits when: phase is CONFLICT/CI_FAILED/REVIEW_ACTION/STALE_REVIEW/READY/BLOCKED_ON_HUMAN with a fingerprint
# not yet acted on (state.py reported), or DONE (merged/closed).
# Usage: bash pr-wait.sh <owner/repo> <pr> [fast_interval=60] [slow_interval=240]
set -uo pipefail
repo="$1"; pr="$2"; fast="${3:-60}"; slow="${4:-240}"
here="$(cd "$(dirname "$0")" && pwd)"
dir="$(python3 "$here/state.py" "$repo" "$pr" dir)"
python3 "$here/state.py" "$repo" "$pr" init >/dev/null
interval="$fast"; errors=0

while true; do
  if snap="$(bash "$here/pr-state.sh" "$repo" "$pr" 2>"$dir/last-error.txt")"; then
    errors=0
    result="$(printf '%s' "$snap" | python3 "$here/classify.py" - "$dir/state.json")" || result=""
    if [[ -n "$result" ]]; then
      printf '%s' "$snap" > "$dir/last-snapshot.json"
      phase="$(jq -r .phase <<<"$result")"
      changed="$(jq -r .changed <<<"$result")"
      if [[ "$phase" == "DONE" || "$changed" == "true" ]]; then
        printf '%s\n' "$result"; exit 0
      fi
      # Settled-and-quiet states poll slowly; anything in flight polls fast.
      [[ "$phase" == READY || "$phase" == BLOCKED_ON_HUMAN ]] && interval="$slow" || interval="$fast"
    fi
  else
    # Permanent errors (auth, PR/repo gone) exit; anything else (network, laptop sleep, rate limit) backs off.
    if grep -qiE 'Bad credentials|HTTP 401|Could not resolve to a (PullRequest|Repository)|not logged in' "$dir/last-error.txt"; then
      echo "{\"phase\":\"ERROR\",\"error\":$(jq -Rs . <"$dir/last-error.txt")}"; exit 1
    fi
    errors=$((errors + 1))
    sleep $(( errors * fast < 600 ? errors * fast : 600 )); continue
  fi
  sleep "$interval"
done
