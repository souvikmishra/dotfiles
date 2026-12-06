#!/usr/bin/env bash
# PreToolUse(Bash) guard: refuse git commands that turn off commit/tag signing or skip git hooks.
# Why: on 2026-12-06 a commit was pushed unsigned with `-c commit.gpgsign=false` (memory: sign-commits-always).
# Exception: `tag.gpgSign=false` is allowed only for lightweight dagster-v* tags (repo convention).
cmd=$(jq -r '.tool_input.command // ""')
lc=$(printf '%s' "$cmd" | tr '[:upper:]' '[:lower:]')
case "$lc" in *git*) ;; *) exit 0 ;; esac
reason=""
if printf '%s' "$lc" | grep -Eq 'commit\.gpgsign[= ]+(false|0|no|off)|--no-gpg-sign|--no-verify'; then
  reason="Blocked: this git command disables commit signing or skips git hooks. Commits must be GPG-signed and hooks must run (memory: sign-commits-always). If signing fails, stop and ask the user."
elif printf '%s' "$lc" | grep -Eq 'tag\.gpgsign[= ]+(false|0|no|off)' && ! printf '%s' "$lc" | grep -q 'dagster-v'; then
  reason="Blocked: tag.gpgSign=false is only allowed for lightweight dagster-v* tags (memory: sign-commits-always)."
fi
[ -z "$reason" ] && exit 0
jq -n --arg r "$reason" '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"deny",permissionDecisionReason:$r}}'
