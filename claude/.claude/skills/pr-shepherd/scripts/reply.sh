#!/usr/bin/env bash
# Post an agent reply (always prefixed with the robot marker so the watcher knows it's ours).
# Usage:
#   bash reply.sh thread  <thread_id> "<body>" [--resolve]   # reply in a review thread; --resolve only for bot threads
#   bash reply.sh comment <owner/repo> <pr> "<body>"          # top-level PR comment (for review bodies / issue comments)
set -euo pipefail
MARK=$'\U0001F916'
kind="$1"; shift
case "$kind" in
  thread)
    tid="$1"; body="$MARK $2"; resolve="${3:-}"
    gh api graphql -f query='mutation($t:ID!,$b:String!){addPullRequestReviewThreadReply(input:{pullRequestReviewThreadId:$t,body:$b}){comment{url}}}' \
      -f t="$tid" -f b="$body" --jq .data.addPullRequestReviewThreadReply.comment.url
    if [[ "$resolve" == "--resolve" ]]; then
      gh api graphql -f query='mutation($t:ID!){resolveReviewThread(input:{threadId:$t}){thread{isResolved}}}' \
        -f t="$tid" --jq '"resolved: \(.data.resolveReviewThread.thread.isResolved)"'
    fi ;;
  comment)
    gh pr comment "$2" -R "$1" --body "$MARK $3" ;;
  *) echo "unknown kind $kind" >&2; exit 2 ;;
esac
