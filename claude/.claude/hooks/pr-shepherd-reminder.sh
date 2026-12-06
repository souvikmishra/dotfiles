#!/usr/bin/env bash
# PostToolUse(Bash): after `gh pr create` or a branch `git push`, remind the model to run pr-shepherd.
# Why: 2026-12-06 PR #179 was pushed and left unwatched (memory: shepherd-every-pr).
cmd=$(jq -r '.tool_input.command // ""')
if printf '%s' "$cmd" | grep -Eq 'gh pr create|git( -C [^ ]+)? push' \
   && ! printf '%s' "$cmd" | grep -Eq -- '--delete|:refs/heads/|refs/tags/|dagster-v'; then
  jq -n '{hookSpecificOutput:{hookEventName:"PostToolUse",additionalContext:"Reminder (user rule): you just pushed to or opened a PR. Invoke the pr-shepherd skill now and keep its watcher running; tell the user when it is READY (CI green, every review bot reviewed the HEAD sha). Never merge it yourself."}}'
fi
exit 0
