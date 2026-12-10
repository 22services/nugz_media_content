#!/usr/bin/env python3
"""Dead-air and clipped-ending check of an edited reel's voice (the « blank of 1 sec » the user hears).

  python3 -I cut_check.py VOICE.wav [timeline.json] [--min-gap 0.4] [--rel 32]

VOICE.wav = the voice on the reel timeline (voice_raw.wav or the remastered stem). Speech = 10 ms frames
(120 Hz-6 kHz) within --rel dB of the speech level (95th percentile). Reports:
  * every silence >= --min-gap seconds, and which cut it touches (from timeline.json items t0/dur/seg/scene)
    — a silence at a cut is dead air to remove unless the VOIX column asks for that pause;
  * every cut whose speech ends < 0.12 s before the cut (ending clipped: « you switch to the next line too
    quickly ») or > 0.35 s before it (dead air on picture).
Exit code 1 if any silence at a cut is >= --min-gap, so it can gate a render.
"""
import argparse, json, subprocess, sys
import numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("voice"); ap.add_argument("timeline", nargs="?")
ap.add_argument("--min-gap", type=float, default=0.4); ap.add_argument("--rel", type=float, default=32.0)
a = ap.parse_args()
SR = 48000
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", a.voice, "-ac", "1", "-ar", str(SR), "-af",
                                  "highpass=f=120,lowpass=f=6000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32)
h = SR // 100; n = len(x) // h
e = 10 * np.log10(np.mean(x[:n * h].reshape(n, h) ** 2, 1) + 1e-14)
sp = e > np.percentile(e, 95) - a.rel
# fill 1-2 frame holes (plosive closures) so a word is one run
for k in range(1, n - 2):
    if not sp[k] and sp[k - 1] and (sp[k + 1] or sp[k + 2]): sp[k] = True
items = json.load(open(a.timeline))["items"] if a.timeline else []
cuts = [(it["t0"], it) for it in items[1:]]
def near_cut(t0, t1):   # the silence overlaps the half second before the cut or the 0.3 s after it
    return [it for c, it in cuts if t0 < c + 0.3 and t1 > c - 0.5]
bad = 0; print(f"silences >= {a.min_gap:.2f} s (speech = within {a.rel:.0f} dB of the speech level):")
k = 0
while k < n:
    if sp[k]: k += 1; continue
    j = k
    while j < n and not sp[j]: j += 1
    t0, t1 = k / 100, j / 100
    if t1 - t0 >= a.min_gap and k > 0 and j < n:
        at = near_cut(t0, t1); tag = ""
        if at:
            tag = "  <-- AT CUT into " + ", ".join(f"{it.get('seg', 'gap')} ({it['scene']})" for it in at); bad += 1
        print(f"  {t0:7.2f}-{t1:7.2f}  {t1 - t0:4.2f} s{tag}")
    k = j
if items:
    print("cut endings (speech end -> cut):")
    for c, it in cuts:
        k = int(c * 100) - 1
        while k > 0 and not sp[k] and c - k / 100 < 1.5: k -= 1
        d = c - (k + 1) / 100
        prev = items[items.index(it) - 1]
        joined = "src" in it and prev.get("src") == it.get("src") and "b" in prev and "a" in it and abs(prev["b"] - it["a"]) < 0.01
        if joined: flag = "  (same take, continuous)"
        else: flag = "  CLIPPED (< 0.12 s)" if d < 0.12 else ("  DEAD AIR (> 0.35 s)" if d > 0.35 else "")
        print(f"  {c:7.2f}  {prev.get('seg', 'gap'):>5s} -> {it.get('seg', 'gap'):<5s} {d:4.2f} s{flag}")
print(f"{bad} silence(s) >= {a.min_gap} s at a cut" + (" — fix them (or justify each by a VOIX pause)" if bad else " — OK"))
sys.exit(1 if bad else 0)
