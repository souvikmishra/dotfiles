---
name: receiving-code-review
description: Use when acting on code review feedback (from the user, a teammate or a review bot), especially when a suggestion seems unclear, unnecessary or wrong for this codebase.
---

# Receiving code review

Treat review comments as claims to check, not orders. The goal is correct code, not agreement.

## For each round
1. Read all the feedback first. If any item is unclear, ask about it before implementing the
   others: items are often related.
2. Check each suggestion against the code. Is it correct for this codebase, stack and supported
   versions? Would it break something? Is there a reason the current code is the way it is?
3. Act:
   - **Correct:** fix it, then say briefly what changed and where.
   - **Wrong or missing context:** push back with the technical reason ("target is macOS 10.15, this
     API needs 13").
   - **Can't verify:** say what you'd need to check it, and ask how to proceed.
   - **Adds unused "proper" machinery:** check whether anything uses it. If nothing does, propose
     removing it instead.
   - **Conflicts with a decision the user made:** raise it with the user before changing anything.
4. Order the work: blocking issues (breakage, security), then simple fixes, then larger changes.
   Test as you go.

## Tone
Skip performative agreement and thanks ("You're absolutely right!", "Great catch!"). Show you heard
it by fixing it or giving the reason you won't. If your pushback was wrong, say so in one line and fix it.

## Where to reply
Reply to an inline GitHub comment in its own thread
(`gh api repos/{owner}/{repo}/pulls/{pr}/comments/{id}/replies -f body="<reply>"`), not as a
top-level PR comment. If `pr-shepherd` is running or watching the PR, reply with its `reply.sh`
instead: the watcher only recognizes replies that carry its marker, and treats others as unanswered.

Adapted from [obra/superpowers](https://github.com/obra/superpowers) (MIT, see `LICENSE`).
