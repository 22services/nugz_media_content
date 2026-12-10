"""SFX-under-voice check (user rule 2026-12-07: no effect within ~7 dB of the mix while the voice talks).

  python3 -I scripts/sfx_vs_voice.py MIX.mp4 BASE.wav VOICE.wav RESOLVED_CUES.json

The SFX contribution = final mix - master gain x base (voice + music stems, least-squares gain), compared with the
whole mix in 100 ms blocks (50 ms hop) where the voice really talks: window RMS within 12 dB of the voice's
speech median (room tone and word tails between words are not "talking": hits placed there may stand out)."""
import json, subprocess, sys, numpy as np
mixf, basef, voicef, cuesf = sys.argv[1:5]
def dec(p, ch=1):
    r = subprocess.run(["ffmpeg","-v","error","-i",p,"-ac",str(ch),"-ar","48000","-f","f32le","-"],capture_output=True).stdout
    return np.frombuffer(r, np.float32).copy()
mix, base, voice = dec(mixf), dec(basef), dec(voicef)
n = min(len(mix), len(base), len(voice)); mix, base, voice = mix[:n], base[:n], voice[:n]
G = np.dot(mix, base) / np.dot(base, base)           # the master gain applied to the base (least squares)
sfx = mix - G * base
sr, w = 48000, 4800; hop = 2400
cues = json.load(open(cuesf))["cues"]
rows = []
lv = np.array([20*np.log10(np.sqrt(np.mean(voice[i:i+w]**2))+1e-9) for i in range(0, n - w, hop)])
talk_floor = np.median(lv[lv > -32]) - 12.0
for k, i in enumerate(range(0, n - w, hop)):
    if lv[k] < talk_floor: continue                                  # voice not talking here
    m = 20*np.log10(np.sqrt(np.mean(mix[i:i+w]**2))+1e-9); s = 20*np.log10(np.sqrt(np.mean(sfx[i:i+w]**2))+1e-9)
    rows.append((i/sr, s-m))
rows.sort(key=lambda r: -r[1])
print(f"master gain on base {20*np.log10(G):+.1f} dB; speech windows {len(rows)}")
print("worst SFX-vs-mix while the voice talks (rule: <= -7 dB):")
seen=[]
for t, d in rows:
    if any(abs(t-x)<0.3 for x in seen): continue
    seen.append(t)
    near = [c['label'][:40] for c in cues if t-0.6 <= c['t'] <= t+0.45]
    print(f"  {t:6.2f}s  {d:+5.1f} dB  {near}")
    if len(seen) >= 12: break
print("windows over -7 dB:", sum(1 for r in rows if r[1] > -7), "of", len(rows))
