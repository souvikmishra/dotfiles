# Reference flow: 7 bars at 120 BPM (T = 14 s, beat = 0.5 s)

Use this as the starting plan when the user picks the reference flow. Re-time it to the measured BPM
(time = ((bar-1)*4 + (beat-1)) * 60/BPM). Sizes are world px with the shape centered at (720, 720).
Ink = #0A0A0A, paper = #FFFFFF, canvas = #ECEAE6.

| Beat | Time | Cursor | Shape becomes (w×h · radius · fill) | Content | Sound |
|---|---|---|---|---|---|
| 1.1 | 0.0 | resting just below-right of the button | button 300×96 · 48 · ink | "Get started" | — |
| 1.2 | 0.5 | click | press scale 0.97 | label blurs out | click |
| 1.3 | 1.0 | drifts off | circle 96×96 · 48 · ink | loader arc spins | — |
| 1.4 | 1.5 | — | (loader completes a lap) | arc closes → check draws | success |
| 2.1 | 2.0 | moves up | dynamic island 380×80 · 40 · ink | album dot + "Now playing" + bars | pop |
| 2.2 | 2.5 | click island | music player 560×300 · 36 · ink | art, title, artist, progress, ◀◀ ▶ ▶▶ | click |
| 2.3 | 3.0 | click play | (same) | play → pause morph, progress starts | tick |
| 2.4 | 3.5 | press progress knob | (same) | knob grows 1.4× | tick |
| 3.1 | 4.0 | drag right | (same) | scrub 30% → 72%, time label follows | — |
| 3.2 | 4.5 | release | volume slider 560×88 · 44 · paper | speaker icon + fill track | pop |
| 3.3 | 5.0 | press + drag right | (same) | fill follows cursor | tick |
| 3.4 | 5.5 | drag past max | slider stretches (rubber, ≤ +28 px) | speaker shows 3 waves | — |
| 4.1 | 6.0 | release | springs back; becomes toggle 152×84 · 42 · ink | knob on left | pop |
| 4.2 | 6.5 | click | (toggle) | knob flips right, two-edge stretch | tick |
| 4.3 | 7.0 | click | (toggle) | knob flips left | tick |
| 4.4 | 7.5 | moves right | tab bar 520×84 · 42 · paper | knob stretches into tab indicator under "Day" | whoosh |
| 5.1 | 8.0 | click "Week" | (tabs) | indicator slides, leading edge first | tick |
| 5.2 | 8.5 | click "Month" | (tabs) | indicator slides | tick |
| 5.3 | 9.0 | moves into card | chart card 640×440 · 32 · paper | tabs on top, line chart draws itself | whoosh |
| 5.4 | 9.5 | hovers line | (chart) | tooltip pops on point 4 | tick |
| 6.1 | 10.0 | slides along line | (chart) | tooltip follows to point 7 | — |
| 6.2 | 10.5 | press ⌘K (cursor still) | palette 600×360 · 24 · paper | input + 5 commands | pop |
| 6.3 | 11.0 | — | (palette) | types "ex" → 3 results, list height springs | key ×2 |
| 6.4 | 11.5 | — | (palette) | types "port" → "Export report" highlighted | key ×4 |
| 7.1 | 12.0 | — (Enter) | toast 420×84 · 42 · ink | check + "Report exported" | success |
| 7.2 | 12.5 | drifts back | (toast) | holds | — |
| 7.3 | 13.0 | approaches button spot | button 300×96 · 48 · ink | "Get started" enters | pop |
| 7.4 | 13.5 | settles at the 1.1 position | (button) | identical to frame 0 | — |

Distinct states: button, loader, check, dynamic island, music player, volume slider, toggle, tabs,
chart, command palette, toast (11). Drags: scrub held 2.4 → 3.2 (3.5–4.5 s), volume held 3.3 → 4.1
(5.0–6.0 s, rubber-band stretch on 3.4).
