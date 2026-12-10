#!/usr/bin/env python3
"""Measure the « echo » of a voice before and after the remaster (Claude can't hear it; this is what to look at).

  python3 -I echo_meter.py RAW.wav MASTERED.wav [REFERENCE.wav]

Per file: decay slope in the first 150 ms after each phrase end (dB / 100 ms, 500 Hz-4 kHz; a dry voice falls
fast), the level 80-250 ms after the phrase end relative to the 300 ms before it (the room tail), and the room
floor between phrases (10th percentile vs the speech level). A remaster must not be roomier than the raw: if the
compressors slowed the decay or lifted the tail, add the downward expander (`voice_master.py`, preset lav2).
With REFERENCE (a voice the team accepted, e.g. exports/v8_arcade_sfx/voice_v8.wav), also prints the 1/3-octave
long-term spectrum of the speech frames of each file, 0 dB at 1 kHz, and MASTERED - REFERENCE: more than +3 dB
between 100 and 400 Hz = boxy / chesty / "hollow room", what listeners call echo on a chest-worn lav.
"""
import subprocess, sys
import numpy as np

SR = 48000
F = [100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000]
def rd(p, af=None):
    cmd = ["ffmpeg", "-v", "error", "-i", p] + (["-af", af] if af else []) + ["-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)
def decay(p):
    x = rd(p, "highpass=f=500,lowpass=f=4000"); h = 480; n = len(x) // h
    e = 10 * np.log10(np.mean(x[:n * h].reshape(n, h) ** 2, 1) + 1e-12)
    med = np.median(e[e > np.percentile(e, 60)]); sl, tl = [], []; i = 30
    while i < n - 40:
        if e[i] > med - 12 and np.all(e[i + 6:i + 31] < med - 25) and e[i + 1] < e[i]:
            pre = 10 * np.log10(np.mean(10 ** (e[i - 30:i] / 10))); post = 10 * np.log10(np.mean(10 ** (e[i + 8:i + 25] / 10)))
            sl.append(np.polyfit(np.arange(16), e[i:i + 16], 1)[0] * 10); tl.append(post - pre); i += 30
        else: i += 1
    return len(sl), np.median(sl) if sl else float("nan"), np.median(tl) if tl else float("nan"), np.percentile(e, 10) - med
def ltas(p):
    x = rd(p); n, hop = 4096, 2048; win = np.hanning(n)
    fr = np.array([x[i:i + n] * win for i in range(0, len(x) - n, hop)]); en = (fr ** 2).sum(1)
    P = (np.abs(np.fft.rfft(fr[en > np.percentile(en, 50)], axis=1)) ** 2).mean(0); f = np.fft.rfftfreq(n, 1 / SR)
    out = np.array([10 * np.log10(P[(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))].mean() + 1e-20) for c in F])
    return out - out[F.index(1000)]
files = sys.argv[1:]
for p in files:
    k, s, t, fl = decay(p)
    print(f"{p.split('/')[-1]:30s} phrase ends {k:3d}  decay {s:6.1f} dB/100ms  tail {t:6.1f} dB  floor {fl:6.1f} dB")
if len(files) >= 3:
    L = [ltas(p) for p in files]
    print("Hz     " + "  ".join(f"{p.split('/')[-1][:10]:>10s}" for p in files) + "   mastered-reference")
    for i, c in enumerate(F):
        d = L[1][i] - L[2][i]
        print(f"{c:6d} " + "  ".join(f"{l[i]:10.1f}" for l in L) + f"   {d:+6.1f}" + ("  <- boxy" if c <= 400 and d > 3 else ""))
