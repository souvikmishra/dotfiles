---
name: holy-component
description: Use when the user asks for a "holy component" (also heard as hero/whole/motion component), a code-rendered UI motion-design video, a Dribbble-style reel where one shape morphs through UI states (button, loader, player, slider, toggle, tabs, chart, command palette, toast), or a looping cursor-driven UI animation synced to music.
---

# Holy Component

One shape, never cut, morphs through about 8–12 UI states. A cursor drives every change with real clicks
and drags, something happens on every beat of a ~120 BPM song, and the video loops seamlessly.
Everything is code: one HTML file whose every pixel is a pure function of time, rendered to MP4 with
Playwright + ffmpeg. No After Effects.

`$S` below = this skill's directory (`~/.claude/skills/holy-component`).

## The gates — in this order, no skipping

1. **Ask for the inputs** (below). Do not write code.
2. **Show the state list on the beat grid.** Wait for the user's approval. Still no stage code.
3. Set up the project and build `stage.html` from `$S/assets/stage.html`.
4. Render the beat sheet, look at it yourself, fix, repeat.
5. Mix audio, render the full video, run the loop check, deliver.

"Go fast" or "just build it" never skips gate 2. It means: send one compact plan, use defaults
for whatever was left unanswered, and keep iterating to a minimum. The plan is the cheapest place
to catch a wrong idea.

## 1. Inputs

Use one AskUserQuestion call; if that tool isn't available, ask the same questions in one plain
message. Skip any question the user's message already answered. If they named a product or
domain ("for my banking app"), make "Suggest a flow for my product" the first option. The
reference flow is a demo, not a default for every product.

- **Flow:** "Reference flow" (button → loader → check → dynamic island → music player → scrub →
  volume slider that rubber-bands past max → toggle → liquid tab indicator → tabs open into a
  self-drawing chart with tooltip → ⌘K → type to filter → enter → toast → button; plan in
  `references/reference-flow.md`) / "I'll list my own 8–12 states" / "Suggest a flow for my product".
- **Color:** pure black & white / one accent color (ask which hex).
- **Song:** "I'll give a file or link (royalty-free, ~120 BPM, e.g. Mixkit)" / "UI sounds only, no
  music" / "Silent". If they give nothing usable, say Mixkit's free-license music library is a good source.
- **Format:** 1440×1440 square, 7 bars (reference) / 8 bars / 1080×1350 portrait / 1920×1080.

If the user picks their own flow and lists fewer than 8 or more than 12 states, point out the pacing trade-off and let them decide.
Defaults for anything left unanswered: black & white, 1440×1440, 7 bars (8 if the flow needs it),
UI sounds at 120 BPM until a song arrives. If they want music but have no file yet, plan at 120 BPM
and re-time the plan once the song is analyzed. Any names, amounts or account numbers in the
content must be obviously fictional (e.g. "Alex Doe", "$1,240.00", "•••• 4242").

## 2. Beat-grid plan (approval gate)

Create the project folder now: `./holy-<slug>/` in the current directory, where slug is the
product or flow in kebab-case (e.g. `holy-banking`). Tell the user where it is. If there is a
song, make the venv (`python3 -m venv .venv && .venv/bin/pip install -q numpy`) and analyze the
song first, so the grid uses the **measured** BPM, not 120. Put downloads in their own `audio/`
folder and read them with `python3 -I`:

```bash
.venv/bin/python -I $S/scripts/audio.py grid audio/song.mp3 --bpm 120 --bars 7   # writes grid.json
```

It prints BPM, the first downbeat, per-bar loudness and a suggested start bar (start on a downbeat
where the song is already full). Then reply with this table, **one row per beat, no empty rows**.
Time is in seconds from loop start: `((bar-1)*4 + (beat-1)) * 60/BPM`.

| Beat | Time | Cursor | Shape becomes (w×h · radius · fill) | Content | Sound |
|---|---|---|---|---|---|
| 1.1 | 0.00 | rests on button | button 300×96 · 48 · ink | "Get started" | — |
| 1.2 | 0.50 | click | press 0.97 | label blurs out | click |
| … | | | | | |

Under the table, list: the distinct states (aim for 8–12: fewer feels thin, more feels rushed at ~120 BPM), each drag's start/end beat, and confirm
the last beat returns to the beat-1.1 shape **and cursor position**. Ask "Approve, or what should
change?" and iterate until they approve. Do not start building until they do.

Planning rules: a drag spans at least 2 beats. Clicks land on the beat, so the cursor's key sits
≥ 0.35 s before the click (it needs that long to settle). Morphs start on the beat and settle before
the next one. Never leave 2 beats in a row where only the cursor moves.

## 3. Setup and build

In the project folder from step 2:

```bash
cp $S/assets/stage.html stage.html
npm init -y >/dev/null && npm i -D playwright && npx playwright install chromium
[ -d .venv ] || (python3 -m venv .venv && .venv/bin/pip install -q numpy)
```

`$S/assets/stage.html` is a working 2-bar demo (button → loader → check → button) that already
holds the motion library. Read it fully before building, keep the library, and replace the demo
timeline with the approved plan. The contract:

- **Pure function of time.** All styles are set inside `seek(t)`: no CSS transitions or animations,
  no timers, no state carried between calls. `seek` must not wrap time itself (the renderer wraps),
  so `--loopcheck` can catch a broken loop.
- **One shape.** A single `#shape` element whose width, height, radius and fill are tracks. Each
  state's content is its own layer inside it, swapped by `layer()` (blur + fade + slight scale) with
  its own enter/exit times. The outgoing layer leaves on the beat and the incoming one enters 0.06–0.1 s later.
- **Springs, closed form.** `step()` is the underdamped step response. A value that changes target
  many times is a `track()`: one spring per change, summed. Tracks are periodic: the last key must
  equal the first, and `track` adds the previous loop's tails so `seek(0) === seek(T)`.
- **Two-edge springs.** A moving indicator (toggle knob, tab indicator) has a left and a right edge
  on `edgeTrack()`. The edge in the direction of travel rides the stiff spring and the trailing edge
  the soft one, so it stretches and then catches up.
- **Direct manipulation.** While the cursor is held, the value is computed from the cursor's
  position (`drag()`). On release it springs from wherever it was, carrying its release velocity.
  Past max it stretches with `rubber()`.
- **Cursor** lives in screen space at constant size. Its world position is a critically damped
  track, mapped through the camera. Clicks press it (scale ~0.88).
- **Camera** zooms so each state fills about half the frame. Derive its keys from each state's
  *target* box (not the animated size, or it cancels the morph). It uses a slower spring, ζ = 1.
- **Icons** are hand-drawn inline SVG on one 24 grid with one stroke width (1.75) and round caps.
  Play/pause is two 4-point polygons interpolated point by point (coordinates in the skeleton).

### Direction

Defaults, for when the brief and the product's own brand say nothing; a product's typeface,
palette or motion character wins. Dribbble-level UI motion. Light warm-gray canvas (`#ECEAE6`), black-and-white components (plus the
one accent if chosen), Geist only, weights 400/500/600. UI springs ζ 0.8–0.9 (≤ 1.5% overshoot),
f 2–3.5 Hz. The camera and cursor use ζ = 1.

**Avoid** unless the brief asks for it: bouncy easing (ζ < 0.75), particle bursts, glows, gradients on UI chrome, mismatched icon
strokes, dead time, stock "template" looks (centered hero text, emoji, drop-shadow soup). A single
soft shadow under the shape is fine.

## 4. Beat sheet: look before the full render

```bash
node $S/scripts/render.mjs stage.html --beats        # out/beats/sheet.png: one row per bar, one tile per beat
node $S/scripts/render.mjs stage.html --stateless    # seek order must not matter
node $S/scripts/render.mjs stage.html --loopcheck    # t=0 vs t=T (and one frame later) must be identical
```

Beat frames are taken 0.45 beat after each hit, when the change has settled (`--phase 0` shows the
hit itself). Read `out/beats/sheet.png` and every frame that looks off (`out/beats/<bar>-<beat>.png`). Fix anything
off the grid, cramped, clipped, overlapping, or too small to read at phone size. Re-render until a
pass finds nothing. For a quick motion check: `--video --fps 30 --sub 1` → `out/video.mp4`.

## 5. Audio and final render

```bash
.venv/bin/python -I $S/scripts/audio.py synth sfx/                 # click, tick, pop, key, success, whoosh
.venv/bin/python -I $S/scripts/audio.py peaks sfx/*.wav            # measured peak offset of each sound
.venv/bin/python -I $S/scripts/audio.py mix audio/song.mp3 --start <first_downbeat_of_start_bar> \
    --dur <T> --cues cues.json -o out/mix.wav
node $S/scripts/render.mjs stage.html --video --fps 60 --sub 4 --workers 4 --audio out/mix.wav
```

`cues.json` comes from the plan's Sound column: `[{"file": "sfx/click.wav", "t": 0.5, "gain": 0.5}]`.
`mix` places each sound so its **measured peak** lands on `t`. Use the user's own SFX if they gave any.
Without music, use `mix --no-song --dur <T> ...`. The video renders 4 subframes per frame and blends
them with ffmpeg `tmix` for motion blur at 60 fps. Expect about 6 s of rendering per second of
video with 4 workers. Run it in the background.

Deliver: run `--loopcheck` one last time, `open out/video.mp4`, and report the path, duration, BPM,
start bar and the loop-check result.

## Gotchas

| Symptom | Cause / fix |
|---|---|
| Text blurry after camera zoom | `will-change`, `translateZ` or a CSS filter left on a scaled ancestor. Never put `will-change` on anything the camera scales. Set `filter: none` when blur is 0. |
| Two labels overlap mid-morph | They share timing. Give each layer its own enter/exit and enter 0.06–0.1 s after the exit. |
| Loop stutters | The last key ≠ the first, a drag/one-off path isn't periodic, or the cursor's position or speed differs at T. Run `--loopcheck`. |
| Wobble that looks cheap | ζ too low. Keep UI ζ ≥ 0.8. |
| Camera fights the morph | Camera keyed off animated size. Key it off target sizes. |
| Fonts fall back in render | Fonts not loaded. The renderer awaits `window.stageReady`; keep that promise. |
| SFX feel late | Sound placed by file start. Use `mix`, which aligns the measured peak. |
| Drag snaps on release | Release ignored velocity. Use `drag()`, which passes it to `impulse()`. |
