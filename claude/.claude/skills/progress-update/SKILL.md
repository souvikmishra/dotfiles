---
name: progress-update
description: Use when asked for a weekly update, sprint or status update, "this week's update", a demo-day recap, a stakeholder report, release notes for a team call, or any written progress summary that someone will read or say aloud, especially when the claims should be backed by PRs, deploy runs, dashboards or logs.
---

# Progress update

An update is a short story the reader can say out loud, where **every claim links to something a
teammate can check**. Honest beats impressive. Evidence beats adjectives.

## 1. Fix the window first
- **Start:** where the previous update ended (read the last one if it exists). **End:** the cutoff
  the user gives, or "now" (and say so in Notes).
- **A change counts in the window it went live:** merged *and* deployed or switched on. Anything
  merged after the cutoff belongs to the next update, even if it is green.
- Evidence may be newer than the cutoff. Then the line says "as of <date>".

## 2. Gather evidence (read-only)
- Merged PRs in the window: `gh pr list --state merged --search "merged:>=<ISO start>" --json number,title,mergedAt,url`.
- Did each one deploy? `gh run list --branch <main> --workflow <deploy>`. Merged but not deployed means **Not live**.
- Open PRs and the user's plans become "Next".
- Session memory, notes, dashboards and logs give the measured numbers.
- **For a fix, the proof is a pair:** the last failing run *before* it shipped and the first
  passing run *after*.
- Ask the user at most one question: "Anything this week I can't see in PRs or notes?"
- Never write to production while gathering. Never print secrets or keys.

## 3. Write it in this exact shape
If the project already has an update format (a parser, a template, earlier updates), copy that shape.
Otherwise, fill in this template. Every slot is required.

```markdown
# <the one or two biggest real wins, said plainly>
<window: start to end, timezone> · <one-line lede>

## The story
<N> things happened this week. <one sentence per thing, in plain words>.
<one sentence: what is still open>. <one sentence: what is next>.

## <item title in plain words>
**Say this:** <the stakeholder outcome, one line. "Big accounts can open reports again", not "paginated the query">
Status: Live | Not live
Dig deeper:
- <numbers, each with its meaning in the same line: "used to time out after 30 seconds, now loads in about a second">
- <mechanics, internal names, PR numbers go here and only here>
Verify:
- Before: [run <id>](<url>) | <date time>, failing
- After: [run <id>](<url>) | <date time>, passing
- Code: [PR #<n>](<url>)

(repeat per item)

## Still open
- <what is red or blocked, with a link to the failing run. Be specific and honest.>

## Next
- <the user's priorities, in their order>

## Notes
- Window: <start> to <end>. <anything left out because it landed after the cutoff>.
- Numbers come from read-only checks on <dates>.
```

**Voice:** short one-liners in simple words, so a nervous speaker can glance and talk. Lead with impact.
Write outcomes, not mechanics. Use commas, colons, "·" or "|" instead of em dashes.

## 4. Check every claim before you hand it over
- Each PR: `gh pr view <n> --json state,mergedAt`. Each run id: open it and confirm workflow, status and time match the note.
- Each file link: `git cat-file -e origin/<main>:<path>`.
- A claim with no evidence is cut, or moved to "Next" as something to measure ("looks faster, measuring next week"). Never estimate a multiplier.

## 5. Publish
- Ask before pushing, opening a PR or posting anywhere. An update never changes anything besides its own file.
- Give the user "The story" paragraph in chat too, ready to say on the call.

## Common mistakes
| Mistake | Instead |
|---|---|
| "504 → 200", "p95 1.2s" in the say-this line | Meaning in words; raw numbers go under Dig deeper |
| Run numbers mentioned but not linked | Every Verify row is a link plus a note with time and pass/fail |
| Listing a change merged after the cutoff as shipped | Notes: "landed after the cutoff, in next week's update" |
| Calling something live because the PR merged | Merged + deploy green = Live. Otherwise Not live |
| Repeating the user's hunch ("10x faster") | No evidence, no claim. Put it under Next as a measurement |
