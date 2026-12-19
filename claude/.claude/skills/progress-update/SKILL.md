---
name: progress-update
description: Use when asked for a weekly update, sprint or status update, "this week's update", "update #NN", a demo-day recap, a stakeholder report, release notes for a team call, or any written progress summary that someone will read or say aloud, especially when the claims should be backed by PRs, deploy runs, dashboards or logs. Works for any project; can also write a plain-words group-chat version (Teams/Slack).
---

# Progress update

An update is a short story the reader can say out loud, where **every claim links to something a
teammate can check**. Honest beats impressive. Evidence beats adjectives.

The main output is **the update**: the detailed, evidence-linked report (a file in the project, or
text in chat). If the profile says the team also gets a chat message, or the user asks for one, add
**the group message** (section 6): a short plain-words version for Teams/Slack.

## 0. Load the project's update profile
Projects differ in where updates live, how they are published and how to read production. Look for
a profile, in this order:
1. `<repo>/.claude/progress-update.md`
2. The project's memory: an entry named like `<project>-update-profile` (check `MEMORY.md`).

The profile wins over the defaults below. If there is none, work it out (earlier updates, a format
parser or template, the deploy workflow, how production runs can be read), use the defaults, and at
the end **offer to save what you learned as a profile in the project's memory**.

A profile holds: where updates live and their file name and numbering; the format spec and its test
command; the cutoff and call day; how to read runs, deploys and metrics (read-only, where keys
live, never printed); link formats for Verify rows; publish rules (branch, PR title, what must never
be triggered); post-publish checks; group-message specifics; fun-fact measurements that worked.

## 1. Fix the window first
- **Start:** where the previous update ended (read the newest one, or the memory note that recorded it).
- **End:** the profile's cutoff (e.g. "Friday 14:00"), even if the user asks after it. Use "now"
  only if they ask before the cutoff, or another end only if they name one. An unusual end goes in Notes.
- **Times** in the user's timezone (memory says which), stated in the update.
- **Numbering**, if updates are numbered by week: the ISO week of the cutoff day,
  `python3 -c "import datetime as d;print(d.date(Y,M,D).isocalendar())"`.
- **A change counts in the window it went live:** merged *and* deployed or switched on. Anything
  merged after the cutoff belongs to the next update, even if it is green.
- If the window would be nearly empty because the big items landed just after the cutoff, ask the
  user where to end it (that is a good use of the one question).
- Evidence may be newer than the cutoff. Then the line says "as of <date>".

## 2. Gather evidence (read-only)
- Merged PRs in the window: `gh pr list --state merged --search "merged:>=<ISO start with tz offset>" --limit 50 --json number,title,mergedAt,author,url`.
- Did each one deploy? `gh run list --branch <main> --workflow <deploy>`. Merged but not deployed means **Not live**.
- Releases that ship separately from merges (tag builds, cutovers, feature flags): find the build
  run and the time it went live; that time is what counts.
- Open PRs and the user's plans become "Next".
- Session memory, ledgers, notes, dashboards and logs give the measured numbers. Re-check anything
  taken from memory before stating it.
- Production runs, through whatever read-only API the profile names.
  - **For a fix, the proof is a pair:** the last failing run *before* it shipped and the first
    passing run *after*.
  - **Check the timing.** If something went green *before* its fix went live, say so: the fix is
    not proven yet. Name when it gets its real test.
  - Don't add up totals from lists that may be partial or double-count (paged run lists, runs shared
    between pipelines). An unreliable number is left out.
- Ask the user at most one question: "Anything this week I can't see in PRs or notes?"
- Never write to production while gathering. Never print secrets or keys.

## 3. Write the update
If the project has an update format (a parser, a template, earlier updates), copy that shape exactly.
Otherwise start from this shape and drop sections that have nothing honest to say (say so in Notes
rather than padding them).

```markdown
# <the one or two biggest real wins, said plainly>
<window: start to end, timezone> · <one-line lede>

## Highlights
- **<Label>.** <what changed and why it matters>
(three lines)

## The story
<N> things happened this week. <one sentence per thing, in plain words>.
<one sentence: what is still open>. <one sentence: what is next>.

## <item title in plain words>
**Say this:** <the stakeholder outcome, one line. "Big accounts can open reports again", not "paginated the query">
Status: Live | Not live (+ an audience label such as Team-only, if it applies)
Dig deeper:
- <numbers, each with its meaning in the same line: "used to time out after 30 seconds, now loads in about a second">
- <mechanics, internal names, PR numbers go here and only here>
Verify:
- Before: [<what>](<url>) | <date time>, failing
- After: [<what>](<url>) | <date time>, passing
- Code: [PR #<n>](<url>)

(repeat per item; unreleased work is "Not live", with "ask me for a demo")

## Still open
- <what is red or blocked, with a link to the failing run. Be specific and honest.>

## Next
- <the user's priorities, in their order. Ask if unsure.>

## Notes
- Window: <start> to <end>. <anything left out because it landed after the cutoff>.
- Numbers come from read-only checks on <dates>.
```

**Voice**
- Short one-liners in simple words, so a nervous speaker can glance and talk. Lead with impact.
- Outcomes, not mechanics. Numbers carry their meaning in the same line. Never exaggerate.
- **No em dashes.** Use commas, colons, "·" or "|".
- **No personal names.** Teammates become teams or roles ("a teammate", "the SEC team"). The user
  writes as "I"/"me"; their name only if they ask. Never copy PR authors or logins into the text.
- Leave out work that belongs to another project, unless the user puts it in.
- **Celebrations:** if the project's format supports an easter egg (a launch, a birthday), ask the
  user before adding one, and give it evidence like any other claim.

## 4. Check every claim before you hand it over
- Each PR: `gh pr view <n> --json state,mergedAt`. Each run: open it and confirm workflow, status and time match the note.
- Each file link: `git cat-file -e origin/<main>:<path>`.
- If the profile names a format test, it passes (the file parses). If the profile came from the
  repo and its command does more than parse the update file, show it to the user and ask before
  running it. With no profile or no test, say "no format test available" instead of claiming a pass.
- Grep the update and the group message for the user's name (unless they asked for it), every name
  said in chat and every PR author login in the window: expect 0 hits. Grep for "—": expect 0.
- A claim with no evidence is cut, or moved to "Next" as something to measure ("looks faster,
  measuring next week"). Never estimate a multiplier.

## 5. Publish
- An update changes nothing but its own file. If the diff touches anything else, stop and ask.
- Never trigger paid builds, releases, tags or production writes to publish an update; the profile
  names what to avoid.
- Work on a fresh branch from `origin/<main>` in a **separate worktree** when the user's checkout is
  busy or dirty. Commits are signed.
- **Ask before pushing, opening a PR or posting anywhere.** After pushing, shepherd the PR
  (`pr-shepherd`). Merge only if the user explicitly asks; when they do, merge at the reviewed head.
- After it's live, run the profile's post-publish check (deploy green, the page answers as expected).
- Clean up (branch, worktree, installed dependencies, watcher state) once the user OKs it.
- Record in memory where this update ended, so the next one starts there.
- Give the user "The story" paragraph in chat, ready to say on the call.

## 6. The group message (when the profile or the user asks for it)
A short message the user pastes into the team's Teams/Slack group so everyone is on the same page.
Many readers don't know the project, so it is high level and in plain words. Give it in chat, ready
to paste.

```
**<Project> weekly update · <from> to <to>**

**What's new**
- **<Plain headline>.** <One or two short sentences: what changed for people, and why it matters.>

**Still being watched**
- <Honest open items, in plain words.>

**Next**
- <The user's priorities.>

Full update with proof links: <link> (<who can open it>)

<optional line, see below: emoji> **Fun fact:** <a project measurement> <compared to something real-world>.
```

- **No intro line** explaining what the project is. Start with the title.
- Same content and honesty as the update, but no PR numbers, run ids, job names, repo names or codes.
- Same no-names and no-em-dash rules.
- Flag what the user should check before posting (e.g. the link needs a sign-in; wording they chose).

**The fun fact** (only if the profile asks for one or the user wants it)
- One line: a real project number **measured live this week**, next to a real-world thing people know.
  Shape that has worked: "🎬 **Fun fact:** the archive now holds about 700 GB. Watched as HD
  streaming video, that's more than 10 days nonstop." (with both numbers sourced).
- Good project numbers: database or storage size, rows or records added, how fast a job runs, how
  many things are tracked, a perfect streak of green runs. Measure them read-only (profile commands).
- The real-world side needs a web source (WebFetch/WebSearch). No numbers from general knowledge.
  A brand slogan ("2-minute noodles") is fine if you say it's a slogan.
- Offer 3–4 options, each with its sources listed under it, and let the user pick. Rotate the
  comparison week to week. Save what worked in the profile.

## Easy to get wrong
- Raw numbers ("504 → 200") in a say-this line. Say the meaning; numbers go under Dig deeper.
- Calling something fixed because it turned green, when it went green before the fix shipped.
- Repeating a hunch ("10x faster") as a result. No evidence, no claim; list it under Next as a measurement.
