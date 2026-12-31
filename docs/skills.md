# Skills cheat sheet

You don't need to remember skill names. Say what you want. Three things pick the skill for you:

1. **Each skill's description.** Claude matches it against your words.
2. **Routing rules** in `claude/.claude/CLAUDE.md` ("Pick skills by situation"). They map situations to skills.
3. **The UI check hook** (`claude/.claude/hooks/ui-check-gate.py`). If product UI files changed this turn (by Claude or its subagents) and no check ran, Claude has to run one or say why not before it finishes. Files outside the project, and folders like `docs/`, `design/` and `outputs/`, don't count. Claude Code shows this as "Stop hook blocking error": it's a reminder, not a failure.

You'll see `Using <skill> because …` when one runs, and `Worth running: <skill>` when one was skipped. Saying "yes" to that line is the habit.

The full guide, with what each skill writes and never touches, is in [skills-playbook.html](skills-playbook.html) (open it locally).

## Say this → this runs

| You say | Runs | Writes |
|---|---|---|
| "document our design system" | create-design-md | `DESIGN.md` at the repo root |
| "make it feel like linear.app" (or drop a screenshot) | extract-taste | `taste/<slug>/` canvas, then "use the taste in taste/<slug> to build …" |
| "try three versions of this header" | create-canvas | a canvas page plus an item list in source |
| "show me all my Button variants" | component-canvas | a component inventory page |
| "this card looks generic, fix it" / "deslop" | baseline-ui | edits the code |
| "what's wrong with this screen?" | improve-ui | up to 3 proven findings, then `design-plans/*.md`. Never edits code |
| (automatic, after UI edits) | baseline-ui, plus fixing-accessibility / fixing-motion-performance / fixing-metadata if relevant | small targeted fixes |
| "the animation stutters" | fixing-motion-performance | edits the code |
| "how should this open and close?" | web-animation-design | advice and code |
| "store screenshots in a phone frame" | device-frames | PNG, video or React mockup |
| "a photo of it on a laptop" | photographing-software | 3000×2000 still (slow) |
| "a launch video" showing the real app on a screen | filming-software | 1080p MP4 (slowest, asks you to OK the shot list) |
| "a promo", "kinetic type", "a logo sting", "a social ad" | motionmaxxing | 1080p MP4 plus the editable HTML and a NOTE.md with its check results |
| "icons for the sidebar" · "a diagram of how sync works" | draw-icons · anatomy | SVGs · an isometric figure |
| "what did I build this week?" | session-reels | a local reel feed. MP4 export needs `CHROME_PATH` set to Brave |
| "write this week's update" | progress-update | an evidence-linked update |
| new feature with open questions | plan mode, questions first | a plan to approve |
| `/pstack:poteto-mode` plus a goal and a pass/fail check (you type it; Claude only suggests it for big or risky coding tasks) | pstack | code and PRs. That run may merge the PRs it opened and remove the worktrees it created |
| a bug whose cause isn't obvious | systematic-debugging | root cause before a fix |
| "review this diff" · review comments to act on | /code-review · receiving-code-review | findings · fixes or reasoned pushback |
| about to say "done" | verification-before-completion | the check that proves it |
| a PR push | pr-shepherd | watched until it merges |

## Chains

- **Design system first:** create-design-md → improve-ui reads `DESIGN.md` → a fresh session runs "implement design-plans/<file>" → the UI checks run.
- **Borrow a look:** extract-taste → "use the taste in taste/<slug> to build the settings page".
- **Explore, then polish:** create-canvas → pick a winner → baseline-ui.
- **Launch visuals:** device-frames → photographing-software → filming-software (each builds on the one before).

## Look-alikes

- **baseline-ui vs improve-ui:** fix it now vs tell me what's wrong (read-only, plans).
- **create-canvas vs component-canvas:** try new versions vs see the existing ones.
- **create-design-md vs extract-taste:** document *my* design system vs capture *someone else's* style.
- **device-frames vs photographing-software vs filming-software:** flat mockup vs photo-real still vs video.
- **filming-software vs motionmaxxing:** your real UI filmed on a screen vs designed motion graphics built around one brand idea.
- **Removed on 2026-12-19:** the superpowers and code-review plugins (built-in plan mode, `/code-review`, worktrees and subagents cover them; three of its skills live on here as lighter forks), ui-skills-root, product-launch-video and the standalone remotion-* sub-skills (remotion-best-practices bundles them).

## Habits

- **Say the outcome, not the tool.** "Make it feel calmer", not "run baseline-ui".
- **Not sure what's off?** Ask "what's wrong with this?" before "make it better".
- **New design project:** make `DESIGN.md` once. Everything after reads it.
- **Friday:** "what did I build this week?", then "write this week's update".

Added a skill? Add a row here, in the playbook, and in the CLAUDE.md table.
