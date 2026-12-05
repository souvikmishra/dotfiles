#!/usr/bin/env bash
# Snapshot everything needed to decide what a PR needs next, as one JSON document.
# Usage: bash pr-state.sh <owner/repo> <pr-number>
set -euo pipefail
repo="$1"; num="$2"
owner="${repo%%/*}"; name="${repo##*/}"

read -r -d '' QUERY <<'GQL' || true
query($owner: String!, $name: String!, $num: Int!) {
  viewer { login }
  repository(owner: $owner, name: $name) {
    pullRequest(number: $num) {
      number url state isDraft mergeable mergeStateStatus reviewDecision
      headRefName baseRefName headRefOid
      commits(last: 1) { nodes { commit { oid committedDate
        statusCheckRollup { state contexts(first: 100) { nodes {
          __typename
          ... on CheckRun { name status conclusion detailsUrl isRequired(pullRequestNumber: $num)
                            checkSuite { workflowRun { databaseId } } }
          ... on StatusContext { context state targetUrl isRequired(pullRequestNumber: $num) }
        } } } } } }
      reviewRequests(first: 30) { nodes { requestedReviewer {
        __typename
        ... on User { login } ... on Bot { login } ... on Mannequin { login } ... on Team { slug name }
      } } }
      reviews(last: 50) { nodes { id state body submittedAt url author { login __typename } commit { oid } } }
      reviewThreads(first: 100) { nodes { id isResolved isOutdated path line
        comments(first: 50) { nodes { id databaseId body createdAt url author { login __typename } } } } }
      comments(last: 100) { nodes { id body createdAt updatedAt url author { login __typename } } }
    }
  }
}
GQL

snap="$(gh api graphql -f query="$QUERY" -F owner="$owner" -F name="$name" -F num="$num" \
  --jq '{viewer: .data.viewer.login, fetched_at: (now | todate), pr: .data.repository.pullRequest}')"

# How many base-branch commits the PR head is missing. GitHub only reports BEHIND when branch
# protection demands up-to-date branches, so measure it directly. null if the compare fails.
base="$(jq -r .pr.baseRefName <<<"$snap")"; head_sha="$(jq -r .pr.headRefOid <<<"$snap")"
behind="$(gh api "repos/$repo/compare/${base}...${head_sha}" --jq .behind_by 2>/dev/null || echo null)"
jq --argjson b "${behind:-null}" '.pr.behind_by = $b' <<<"$snap"
