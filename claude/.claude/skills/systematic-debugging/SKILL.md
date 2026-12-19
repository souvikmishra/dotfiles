---
name: systematic-debugging
description: Use when a bug, failing test, broken build or unexpected behavior isn't obvious from the first read, or when a fix already failed once. Find the root cause before changing code.
---

# Systematic debugging

Understand why it breaks before you change anything. A fix without a cause is a guess, and guesses
stack into new bugs. For a one-line typo with an obvious cause, just fix it; this is for everything else.

## 1. Investigate
- Read the whole error and stack trace: file, line, code. It often names the answer.
- Reproduce it reliably. If you can't, gather more data before theorizing.
- Check what changed: `git diff`, recent commits, dependency or config changes, environment.
- In a multi-part system (CI → build → signing, API → service → DB), log what enters and leaves
  each boundary once, to find *which* layer breaks before digging into one.
- Trace a bad value back to where it originates and fix it there, not where it surfaces
  (`root-cause-tracing.md`).

## 2. Compare
Find similar code that works. If you're following a reference, read it fully. List the differences
between working and broken, including the ones that "can't matter".

## 3. Hypothesize and test
State one hypothesis ("X is the cause because Y") and test it with the smallest change, one variable
at a time. If it's wrong, form a new one; don't pile more fixes on top. If you don't understand
something, say so rather than guessing.

## 4. Fix
- Reproduce the bug in a test or script first when practical, so you can see it go from failing to passing.
- Make one fix at the cause. No bundled refactors.
- Check the original symptom is gone and nothing else broke (see `verification-before-completion`).

## When to stop and talk
If three fixes have failed, or each fix surfaces a new problem somewhere else, the design is probably
the issue, not the next hypothesis. Stop and discuss the approach with the user before a fourth attempt.

If the cause really is external (timing, network, a third party), say what you ruled out, then add
handling (retry, timeout, a clear error) and logging for next time.

## References in this folder
- `root-cause-tracing.md`: trace backward through the call stack to the original trigger.
- `defense-in-depth.md`: add validation at several layers once the cause is known.
- `condition-based-waiting.md`: replace arbitrary sleeps in flaky tests with condition polling.
- `find-polluter.sh`: bisect which test leaves state that breaks another.

Adapted from [obra/superpowers](https://github.com/obra/superpowers) (MIT, see `LICENSE`).
