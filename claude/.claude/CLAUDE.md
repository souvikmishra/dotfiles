# Rules for every session (all projects)

- **Shepherd every PR.** Whenever you open a PR or push to one, invoke the `pr-shepherd` skill in the same turn and keep its watcher running until the PR merges.
  - Tell the user when it is READY: CI green, and every review bot has reviewed the head commit.
  - Never stop after pushing without that report.
  - Never merge it yourself.
- **Sign every commit.** Never disable GPG signing (`commit.gpgsign=false`, `--no-gpg-sign`) or skip git hooks (`--no-verify`).
  - Check commits show `G` in `git log --format=%G?` before pushing.
  - If signing fails, stop and ask the user.
- **Linear first.** Any new task, issue or feature gets a Linear issue before the work starts: team Kivous (KIV), in the matching project (one project per app).
  - Look for an existing issue before creating one.
  - Keep its state in sync as the work moves. Linear is the source of truth.
  - If Linear isn't reachable from the session, say so instead of skipping it silently.
- **Only kill what you started.** Other sessions, the browser and Orca share this machine, so a loose match kills them too.
  - Save the PID when you start a server (`cmd & PID=$!`) and stop it with `kill "$PID"`. With a wrapper (`npx`, `npm run`), that PID may not be the server, so check the port is free afterwards.
  - PID lost, or the port still in use? List the listeners on your exact port with `lsof -nP -iTCP:<port> -sTCP:LISTEN`, check each one with `ps -o lstart=,command= -p <pid>`, then `kill` only the PIDs you confirmed are yours. Never pipe `lsof` into `kill`: without `-sTCP:LISTEN` it also returns browsers connected to that port.
  - Never use `killall` or a broad `pkill -f` (`next-server`, `node`, `chrome`, a username or a path).
  - On macOS, `pkill` and `pgrep` options go before the pattern. In `pkill -f "x" -u $USER`, `-u` and the username become extra patterns and match almost everything. Preview any pattern with `pgrep -fl` first.
- **Route agent browsing through containerized Blood Browser.** For web scraping, web research, page extraction, PDFs, screenshots of external/untrusted pages, or lightweight headless browser checks, use the `blood-browser` MCP server or `blood-browse` CLI (backed by the hardened persistent Docker container at `127.0.0.1:9223` / `9222`) and follow the `blood-browser` skill. Keep agent browsing strictly separate from the user's personal Brave browser and host files. Never stop the shared Docker container when done, and always use unique `--session` IDs or `browser.newContext()` so concurrent agents (Claude, Grok, Antigravity) never clash. Only use local Playwright Chromium for Remotion/video/filming, WebGL/3D, or cross-browser E2E suites.
- **Source every number and re-check stale facts.** Every number in chat, docs, or updates must cite a verifiable source (repo file/line, command, or "from the web" + URL); estimates must show inputs and arithmetic, never general-knowledge numbers. Before relaying a status claim from memory or a handoff that could have changed, re-check it with one quick read-only command, or label it unverified.
- **Give user-facing times in IST.** State times, deadlines, ETAs, and schedules in IST (UTC+5:30). Keep UTC in logs/commands and add UTC in brackets only when helpful to match raw output.
- **Doc design, voice, and privacy.** Unless asked otherwise, write docs, updates, and handoffs in a monochrome minimal style (single narrow column, no cards/2x2 grids/colored pills, tabular numbers) with short, plain-language one-liners that lead with measured impact. Never use em dashes anywhere. For shared handoffs or reports, refer to teams/roles rather than personal names unless asked.
- **Safe cleanup and destructive commands.**
  - Run any destructive command (delete, push, `rm`, prod write) once with full output captured; verify afterwards with a read-only command instead of re-running.
  - Before removing a worktree or folder, check `ps`/`lsof` for active processes or watchers running from it, not just files inside it.
  - Never edit or commit inside a worktree while a background agent or test suite is running against it.
  - After a PR merges, run safety checks and ask whether to delete the remote branch and clean up workspace state; do not delete unprompted.
- **pstack may merge and clean up its own work.** Only when I type a pstack command myself (such as `/pstack:poteto-mode`), that run may merge the PRs it opened and remove the worktrees it created, without asking first. It still checks a worktree for active processes and uncommitted work before removing it. Every other rule here still applies during the run, and a pstack skill started any other way gets no exception.

## Pick skills by situation

Match what is happening, not whether the user named a skill. The user rarely names skills.

| When | Use |
|---|---|
| You changed UI files (tsx/jsx/css/html) this turn and are about to say it's done | `baseline-ui` on the changed files (Tailwind/React projects; treat its MUSTs as defaults, the project's `DESIGN.md` and existing conventions win). Also `fixing-accessibility` if controls, forms or dialogs changed; `fixing-motion-performance` if animation changed; `fixing-metadata` if a page or route was added |
| "make it look better / polish / clean up / deslop", and they want it changed now | `baseline-ui` |
| "review / what's wrong with / critique / audit / hand off" a screen | `improve-ui` (read-only, writes `design-plans/`; never edits code) |
| Design work in a repo with no `DESIGN.md` | Offer `create-design-md` once |
| "in the style of", "I like how X looks", a reference URL, image or video | `extract-taste` |
| "try a few versions", "explore options", compare designs side by side | `create-canvas` |
| "show all my components / variants", a component inventory | `component-canvas` |
| Designing motion, easing, transitions | `web-animation-design` |
| Motion that stutters or janks | `fixing-motion-performance` |
| Store or launch visuals: framed screenshot · photo-real still · video of the real UI on a screen | `device-frames` · `photographing-software` · `filming-software` |
| Designed motion graphics: brand promo, kinetic type, logo sting, social ad | `motionmaxxing` |
| Icons · an explanatory figure or diagram | `draw-icons` · `anatomy` |
| "what did I build", a recap or highlight reel | `session-reels` |
| Weekly, sprint or status update | `progress-update` |
| New feature or behavior change with open design questions | Ask the questions first (plan mode for anything multi-step) |
| A big or risky coding task: several PRs, a large refactor, a hard performance problem | Suggest `/pstack:poteto-mode` in one line and let me type it. Never start it yourself |
| A bug or failing test whose cause isn't obvious, or a fix that already failed | `systematic-debugging` |
| Reviewing a diff · acting on review comments | `/code-review` · `receiving-code-review` |
| About to say it's done, fixed or passing, or to commit/push | `verification-before-completion` |
| A PR opened or pushed | `pr-shepherd` |
| Web scraping, web research, page extraction, PDFs, or headless browser checks on external/untrusted URLs | `blood-browser` (runs inside persistent hardened Docker container, isolated from personal Brave) |

- **Say which skill and why**, in one line, when you use one: "Using improve-ui because you asked what's wrong with this screen." The user learns the names from this.
- **Mention what you skipped.** If a row above matched but you didn't run its skill, end with one line: "Worth running: <skill> (<why>)."
