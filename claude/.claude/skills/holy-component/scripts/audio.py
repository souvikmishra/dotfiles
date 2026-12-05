#!/usr/bin/env python3
"""Audio tools for holy-component videos (numpy + ffmpeg only).

  audio.py grid SONG [--bpm 120] [--bars 7] [-o grid.json]   beat grid, downbeat, suggested start bar
  audio.py peaks FILE...                                      measured peak offset of each sound
  audio.py synth OUTDIR                                       UI sounds: click tick pop key success whoosh
  audio.py mix SONG --start S --dur D --cues cues.json -o out.wav [--no-song] [--song-gain 1.0]
        cues.json: [{"file": "sfx/click.wav", "t": 0.5, "gain": 0.5}, ...]  peak of each file lands on t
"""
import argparse
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

SR = 22050
HOP = 512
NFFT = 2048


def decode(path, sr=SR):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
        check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def spectrogram(x):
    win = np.hanning(NFFT).astype(np.float32)
    frames = np.lib.stride_tricks.sliding_window_view(x, NFFT)[::HOP] * win
    return np.abs(np.fft.rfft(frames, axis=1)).astype(np.float32)


def onset_env(S, fmax=None):
    if fmax:
        S = S[:, : int(fmax * NFFT / SR) + 1]
    L = np.log1p(100 * S)
    flux = np.maximum(0, np.diff(L, axis=0)).sum(1)
    flux = np.concatenate([[0], flux])
    k = 16  # remove slow trend so the comb fit sees transients
    flux = np.maximum(0, flux - np.convolve(flux, np.ones(k) / k, mode="same"))
    return flux / (flux.max() + 1e-9)


def fine_env(x):
    """1 ms-resolution onset envelope from raw energy, for sample-accurate phase."""
    h = SR // 1000
    e = np.cumsum(x.astype(np.float64) ** 2)
    k = 2 * h  # 2 ms window
    e = (e[k:] - e[:-k])[::h] / k
    d = np.maximum(0, np.diff(np.log(e + 1e-10)))
    return np.concatenate([[0], d]) , (np.arange(len(d) + 1) * h + k / 2) / SR


def fit_grid(env, fps, bpm_lo, bpm_hi):
    t_env = (np.arange(len(env)) * HOP + NFFT / 2) / SR  # frame centers
    dur = t_env[-1]
    best = (-1, None, None)
    for bpm in np.arange(bpm_lo, bpm_hi, 0.02):
        P = 60.0 / bpm
        phases = np.linspace(0, P, 48, endpoint=False)
        n = int((dur - P) / P)
        times = phases[:, None] + np.arange(n)[None, :] * P
        score = np.interp(times, t_env, env).mean(1)
        i = int(score.argmax())
        if score[i] > best[0]:
            best = (score[i], bpm, phases[i])
    _, bpm, phase = best
    return float(bpm), float(phase)


def refine_grid(x, bpm, phase):
    """Jointly refine BPM (+-0.1) and phase (+-60 ms) on the 1 ms energy envelope;
    spectral frames smear onsets and a tiny BPM error drifts over a whole song."""
    env, t_env = fine_env(x)
    best = (-1, bpm, phase)
    phases = phase + np.arange(-0.06, 0.0605, 0.001)
    for b in np.arange(bpm - 0.1, bpm + 0.1001, 0.002):
        P = 60.0 / b
        n = int((t_env[-1] - phase - 0.1) / P)
        times = np.clip(phases[:, None] + np.arange(n)[None, :] * P, 0, t_env[-1])
        sc = np.interp(times, t_env, env).mean(1)
        i = int(sc.argmax())
        if sc[i] > best[0]:
            best = (sc[i], b, phases[i])
    _, b, ph = best
    return float(b), float(ph % (60.0 / b))


def strength_near(times, t_env, env, win=0.04):
    """Mean of the envelope's local max within +-win of each time (robust to frame smear)."""
    out = []
    for t in times:
        m = (t_env > t - win) & (t_env < t + win)
        out.append(env[m].max() if m.any() else 0.0)
    return float(np.mean(out)) if out else 0.0


def cmd_grid(a):
    x = decode(a.song)
    S = spectrogram(x)
    fps = SR / HOP
    env = onset_env(S)
    lo, hi = (a.bpm * 0.92, a.bpm * 1.08) if a.bpm else (70, 180)
    bpm, phase = fit_grid(env, fps, lo, hi)
    bpm, phase = refine_grid(x, bpm, phase)
    P = 60 / bpm
    dur = len(x) / SR
    beats = np.arange(phase, dur, P)
    # Downbeat = the beat offset (0..3) with the strongest low-end (kick) onsets.
    low = onset_env(S, fmax=150)
    t_env = (np.arange(len(low)) * HOP + NFFT / 2) / SR
    strength = [strength_near(beats[m::4], t_env, low) for m in range(4)]
    m = int(np.argmax(strength))
    downbeats = beats[m::4]
    rms = []
    for i in range(len(downbeats)):
        s0 = int(downbeats[i] * SR)
        s1 = int(min(dur, downbeats[i] + 4 * P) * SR)
        seg = x[s0:s1]
        rms.append(float(20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9)) if len(seg) else -120.0)
    rms = np.array(rms)
    bars = a.bars
    usable = len(downbeats) - bars
    if usable > 0:
        win = np.array([rms[i:i + bars].mean() - rms[i:i + bars].std() for i in range(usable)])
        start = int(np.argmax(win >= win.max() - 1.5))  # earliest window within 1.5 dB of the best
    else:
        start = 0
    print(f"BPM {bpm:.2f}   beat {P:.4f}s   first beat {phase:.3f}s   downbeat offset {m}   song {dur:.1f}s")
    print(f"comb strength per beat offset: {', '.join(f'{s:.3f}' for s in strength)}")
    print("bar  downbeat(s)  loudness(dB)")
    for i, (t, r) in enumerate(zip(downbeats, rms)):
        mark = "  <- suggested start" if i == start else ""
        print(f"{i + 1:>3}  {t:>10.3f}  {r:>8.1f} {'#' * max(0, int((r + 40) / 1.5))}{mark}")
    loop = bars * 4 * P
    print(f"\nsuggested start: bar {start + 1} at {downbeats[start]:.3f}s; loop of {bars} bars = {loop:.4f}s")
    out = {"bpm": bpm, "beat": P, "first_beat": phase, "downbeat_offset": m,
           "downbeats": [round(float(t), 4) for t in downbeats], "bar_db": [round(r, 2) for r in rms],
           "suggested_start_bar": start + 1, "start": round(float(downbeats[start]), 4),
           "bars": bars, "duration": round(loop, 4)}
    Path(a.o).write_text(json.dumps(out, indent=2))
    print(f"wrote {a.o}")


def peak_of(path):
    x = decode(path, 48000)
    return float(np.argmax(np.abs(x)) / 48000), float(np.abs(x).max())


def cmd_peaks(a):
    for f in a.files:
        t, v = peak_of(f)
        print(f"{f}: peak at {t * 1000:.1f} ms (amplitude {v:.3f})")


def write_wav(path, y, sr=48000):
    y = y / (np.abs(y).max() + 1e-9) * 0.5  # -6 dBFS
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((y * 32767).astype("<i2").tobytes())


def cmd_synth(a):
    sr = 48000
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(7)
    t = lambda d: np.arange(int(d * sr)) / sr
    env = lambda tt, k: np.exp(-tt * k)
    fade_in = lambda y, ms=1.5: y * np.minimum(1, np.arange(len(y)) / (ms * sr / 1000))

    tt = t(0.05)
    click = 0.6 * np.diff(rng.standard_normal(len(tt) + 1)) * env(tt, 400) + np.sin(2 * np.pi * 2600 * tt) * env(tt, 160)
    tt = t(0.06)
    tick = np.sin(2 * np.pi * 1850 * tt) * env(tt, 110)
    tt = t(0.09)
    f = 380 + 700 * (1 - np.exp(-tt * 60))
    pop = np.sin(2 * np.pi * np.cumsum(f) / sr) * env(tt, 45)
    tt = t(0.03)
    key = np.diff(rng.standard_normal(len(tt) + 1)) * env(tt, 260) + 0.4 * np.sin(2 * np.pi * 3400 * tt) * env(tt, 300)
    tt = t(0.45)
    n1 = np.sin(2 * np.pi * 880 * tt) * env(tt, 14)
    n2 = np.sin(2 * np.pi * 1318.5 * tt) * env(tt, 12)
    success = n1 + np.concatenate([np.zeros(int(0.07 * sr)), n2[: len(tt) - int(0.07 * sr)]])
    tt = t(0.35)
    noise = rng.standard_normal(len(tt))
    for _ in range(3):  # crude low-pass
        noise = np.convolve(noise, np.ones(9) / 9, mode="same")
    whoosh = noise * np.sin(np.pi * tt / tt[-1]) ** 2
    for name, y in [("click", click), ("tick", tick), ("pop", pop), ("key", key), ("success", success), ("whoosh", whoosh)]:
        write_wav(out / f"{name}.wav", fade_in(y))
        print(f"{out / name}.wav  peak {np.argmax(np.abs(y)) / sr * 1000:.1f} ms")


def cmd_mix(a):
    cues = json.loads(Path(a.cues).read_text()) if a.cues else []
    D = a.dur
    inputs, chains, labels = [], [], []
    fmt = "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"
    if not a.no_song:
        inputs += ["-i", a.song]
        chains.append(f"[0:a]{fmt},atrim=start={a.start}:duration={D},asetpts=PTS-STARTPTS,"
                      f"volume={a.song_gain},afade=t=in:d=0.004,afade=t=out:st={D - 0.004:.4f}:d=0.004[m]")
        labels.append("[m]")
    else:
        inputs += ["-f", "lavfi", "-t", str(D), "-i", "anullsrc=r=48000:cl=stereo"]
        chains.append("[0:a]anull[m]")
        labels.append("[m]")
    for i, c in enumerate(cues, start=1):
        pk, _ = peak_of(c["file"])
        offset = c["t"] - pk
        inputs += ["-i", c["file"]]
        pre = f"atrim=start={-offset:.4f}," if offset < 0 else ""
        delay = f"adelay=delays={max(0, offset) * 1000:.1f}:all=1," if offset > 0 else ""
        chains.append(f"[{i}:a]{fmt},{pre}asetpts=PTS-STARTPTS,{delay}volume={c.get('gain', 0.5)}[c{i}]")
        labels.append(f"[c{i}]")
    graph = ";".join(chains) + f";{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=first,atrim=duration={D},alimiter=limit=0.95:latency=1[out]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", graph, "-map", "[out]",
                    "-ar", "48000", "-c:a", "pcm_s16le", a.o], check=True)
    print(f"wrote {a.o}  ({D:.3f}s, {len(cues)} cues, peaks aligned to cue times)")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("grid"); g.add_argument("song"); g.add_argument("--bpm", type=float); g.add_argument("--bars", type=int, default=7); g.add_argument("-o", default="grid.json")
    k = sub.add_parser("peaks"); k.add_argument("files", nargs="+")
    s = sub.add_parser("synth"); s.add_argument("outdir")
    m = sub.add_parser("mix"); m.add_argument("song", nargs="?"); m.add_argument("--start", type=float, default=0.0); m.add_argument("--dur", type=float, required=True)
    m.add_argument("--cues"); m.add_argument("-o", required=True); m.add_argument("--no-song", action="store_true"); m.add_argument("--song-gain", type=float, default=1.0)
    a = p.parse_args()
    if a.cmd == "mix" and not a.no_song and not a.song:
        sys.exit("mix: give SONG or --no-song")
    {"grid": cmd_grid, "peaks": cmd_peaks, "synth": cmd_synth, "mix": cmd_mix}[a.cmd](a)


if __name__ == "__main__":
    main()
