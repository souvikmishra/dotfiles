---
name: verification-before-completion
description: Use before saying work is done, fixed or passing, and before committing, pushing or opening a PR. Run the check that proves the claim and report what it showed.
---

# Verification before completion

A claim of success needs fresh evidence from this session. "Should work" is not a status.

## How
1. Name the check that would prove the claim (test suite, build, lint, the original repro, a page load).
2. Run all of it, fresh. Read the output and exit code, and count failures.
3. Report what it showed: the passing result with its evidence, or the real state if it didn't pass.

## What counts as evidence
| Claim | Evidence | Not enough |
|---|---|---|
| Tests pass | the test run, 0 failures | an earlier run, "looks right" |
| Build works | the build exits 0 | lint passing |
| Bug fixed | the original symptom no longer reproduces | the code changed |
| Regression test is real | it fails without the fix and passes with it | it passes once |
| A subagent finished | the diff shows the change, and you checked it | its own report |
| Requirements met | each requirement checked against the result | tests green |

If you can't run the check (no access, too costly, needs the user), say so plainly and say what's
unverified. Don't round partial checks up to "done".

Adapted from [obra/superpowers](https://github.com/obra/superpowers) (MIT, see `LICENSE`).
