#!/usr/bin/env python3
"""Voice remaster for the reel: raw cut voice -> AI de-reverb (room echo) -> EQ / compression / de-ess chain.

  python3 -I scripts/voice_master.py raw  OUT_raw.wav                    # the edit's voice, cut, untouched
  python3 -I scripts/voice_master.py chain IN.wav OUT.wav [--preset v8]   # EQ/comp/de-ess on a (de-reverbed) wav

De-reverb runs between the two with audio-separator (UVR models, CPU):
  audio-separator RAW.wav -m dereverb_mel_band_roformer_anvuew_sdr_19.1729.ckpt --output_format WAV
Then audio_v3.py takes the result with VOICE_WAV=... (same timeline as the cut list).

Chain (order and settings from the usual dialogue references, starting points tuned by measurement):
  high-pass 80 Hz -> cut mud 250 Hz and boxiness 500 Hz -> compressor 1 (gentle) -> compressor 2 (levelling)
  -> de-esser ~6.5 kHz -> presence +2.5 dB at 3.5 kHz, air shelf above 10 kHz -> peak limiter.
"""
import argparse, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "original/video_01_brut_nugz.MOV")
CUT = os.path.join(ROOT, "exports/v2/cutlist_v2.json")
SR = 48000

PRESETS = {
    # each value is an ffmpeg -af chain. v8: settings from measurement of the raw voice (1/3-octave
    # long-term spectrum: broad +4..+9 dB bump 250-500 Hz = small-room boxiness, top falls -12 dB from
    # 2.5 to 8 kHz = veiled) and the Gemini blind diagnosis ("small-room boxiness, early reflections,
    # 30-50 cm mic"). Ranked best of 4 in blind A/B (3 runs, 2 models); WPE/Roformer de-reverb gave nothing
    # consistent (the room tail is short: an EQ problem, not a reverb tail), cross-checked with MuseHub / Cedar / Audiospectra / Orphiq dialogue EQ guides.
    "v8": ",".join([
        "highpass=f=85:poles=2,highpass=f=85:poles=2",   # 24 dB/oct: rumble, desk thumps
        "equalizer=f=380:t=q:w=0.9:g=-2",                # broad room bump 250-500 Hz
        "equalizer=f=280:t=q:w=2.2:g=-3",                # boxiness resonance
        "equalizer=f=470:t=q:w=2.8:g=-2.5",              # hollow / small-room resonance
        "acompressor=threshold=-22dB:ratio=4:attack=5:release=60:knee=3:makeup=2",   # 1: peaks
        "equalizer=f=3200:t=q:w=1.2:g=2.5",              # presence (French consonants on a phone)
        "highshelf=f=9500:g=3",                          # air: open the veiled top
        "deesser=i=0.4:m=0.5:f=0.55:s=o",                # after the boost, catches s/ch
        "acompressor=threshold=-20dB:ratio=2.5:attack=15:release=200:makeup=1.5",  # 2: levelling
        "alimiter=limit=0.89:level=false",
    ]),
    # lav: shoot of 2026-12-09 (Levier ESMA V2), lavalier on the chest, recorded very low (-44.5 LUFS on speech,
    # peaks -22 dBFS). Measured on speech only (1/3-octave, pink-flattened): +8 dB chest/box bump at 400-630 Hz,
    # -6..-8 dB from 3 to 6.3 kHz, -15 dB at 10 kHz. Full correction (c4) sounded harsh; half of it (c6) won the
    # blind A/B 3 runs of 4 (Gemini, loudness-matched, vs raw-gain and c4: overall 7.5 vs 5.8 / 6.0, least boxy and dull).
    # Use with --gain 26 (static gain before the chain: the compressors' thresholds assume a voice near -18 LUFS).
    "lav": ",".join([
        "highpass=f=80:poles=2,highpass=f=80:poles=2",
        "equalizer=f=480:t=q:w=1.0:g=-4",                # chest / box resonance of a lavalier
        "equalizer=f=3000:t=q:w=0.8:g=2.5",              # consonants (French on a phone)
        "equalizer=f=6000:t=q:w=1.0:g=1.5",              # the top the shirt muffles
        "highshelf=f=11000:g=2",                         # air
        "deesser=i=0.4:m=0.5:f=0.55:s=o",
        "acompressor=threshold=-24dB:ratio=3:attack=5:release=60:knee=3:makeup=2",
        "acompressor=threshold=-20dB:ratio=2.5:attack=15:release=200:makeup=1.5",
        "alimiter=limit=0.89:level=false",
    ]),
    # lav2: Levier ESMA v2, after the user's "delete the echo on my voice" (v1 = lav). Two measured causes:
    # (1) long-term spectrum vs the accepted reel-1 v8 voice (speech frames, 1/3 octave, 0 dB at 1 kHz): the chest-worn lav
    #     carried +4..+6.6 dB at 100-315 Hz (chest resonance + small-room build-up) = the "boxy / hollow / distant" every
    #     blind Gemini note named; (2) the two compressors + post-gain slowed the decay after each word (-25 -> -20 dB/100 ms)
    #     and lifted the room tail 6 dB (tail 80-250 ms after a phrase: -39.8 -> -33.8 dB re speech). Fix: match EQ
    #     (within +-3 dB of v8 from 125 Hz to 8 kHz) + the downward expander of expand() after the chain (decay -29.6 dB/100 ms,
    #     tail -40 dB, room floor -54 dB). AI de-reverb (VoiceFixer modes 0/1) was tried again: rated no drier, artefacts.
    "lav2": ",".join([
        "highpass=f=80:poles=2,highpass=f=80:poles=2",
        "equalizer=f=100:t=q:w=1.0:g=-3",                # lav chest thump
        "equalizer=f=160:t=q:w=1.0:g=-6",                # chest resonance
        "equalizer=f=280:t=q:w=1.2:g=-3",                # small-room boxiness
        "equalizer=f=480:t=q:w=1.0:g=-4",
        "equalizer=f=2000:t=q:w=1.0:g=-2.5",             # nasal edge the 3 kHz boost would exaggerate
        "equalizer=f=3000:t=q:w=0.8:g=2.5",
        "equalizer=f=6000:t=q:w=1.0:g=1.5",
        "highshelf=f=11000:g=3",
        "deesser=i=0.4:m=0.5:f=0.55:s=o",
        "acompressor=threshold=-24dB:ratio=3:attack=5:release=60:knee=3:makeup=2",
        "acompressor=threshold=-20dB:ratio=2.5:attack=15:release=200:makeup=1.5",
        "alimiter=limit=0.89:level=false",
    ]),
    # lav3: Levier ESMA v3, after the user's "the mic sounds saturated" on v2. The recording is NOT clipped (kept takes peak
    # at -19.5 dBFS, no flat tops, no extra HF on loud frames); the grit came from the chain. Measured on a 140 Hz
    # voice-like tone with a 4 Hz syllable envelope: lav2's fast first compressor (5 ms / 60 ms) adds 1.07 % THD, both
    # compressors 1.36 %; a 2:1 compressor at 20 ms / 250 ms adds 0.21 %; the limiter at 5 ms / 150 ms 0.01 % even 4 dB
    # into it (2 ms / 40 ms: 0.25 %). lav2 also flattened the voice: speech-frame loudness spread p90-p10 3.7 dB (crushed)
    # vs 5.2 dB here. Same match EQ and expander as lav2 (echo kept off: decay -28.5 vs -27.2 dB/100 ms, tail -38.6 vs
    # -37.5 dB), the 3/6/11 kHz boosts eased (+2/+1/+1.5 dB) and a lighter de-esser: sibilance p99 -3.6 vs -3.5 dB re speech.
    # Use with --gain 26 --post-gain 10: about -14.6 LUFS (the mix master then adds ~0.5 dB, no work for its fast limiter);
    # its own slow limiter acts on 6.5 % of the 10 ms frames, 1.2 dB median, 3.8 dB p95.
    "lav3": ",".join([
        "highpass=f=80:poles=2,highpass=f=80:poles=2",
        # phase rotator (broadcast trick, phase only, no level or tone change): this voice's waveform is very asymmetric,
        # peaks 15-22 dB over the local RMS; 4 allpasses at 300 Hz take 2.1 dB off the highest peak and 2.5 dB off the
        # 99.5th percentile, so the limiter works less for the same loudness
        "allpass=f=300:t=q:w=0.7,allpass=f=300:t=q:w=0.7,allpass=f=300:t=q:w=0.7,allpass=f=300:t=q:w=0.7",
        "equalizer=f=100:t=q:w=1.0:g=-3",
        "equalizer=f=160:t=q:w=1.0:g=-6",
        "equalizer=f=280:t=q:w=1.2:g=-3",
        "equalizer=f=480:t=q:w=1.0:g=-4",
        "equalizer=f=2000:t=q:w=1.0:g=-2.5",
        "equalizer=f=3000:t=q:w=0.8:g=2",
        "equalizer=f=6000:t=q:w=1.0:g=1",
        "highshelf=f=11000:g=1.5",
        "deesser=i=0.3:m=0.5:f=0.55:s=o",
        "acompressor=threshold=-26dB:ratio=2:attack=20:release=250:knee=6:makeup=2",     # gentle: no gain ripple per pitch cycle
        "acompressor=threshold=-20dB:ratio=1.5:attack=50:release=500:knee=6:makeup=1",   # slow levelling between phrases
        "alimiter=limit=0.84:attack=5:release=150:level=false",                          # catches peaks only, -1.5 dBFS so the mix master stays idle
    ]),
}
EXPAND = {"lav2": dict(below=22.0, ratio=2.5, rng=16.0), "lav3": dict(below=22.0, ratio=2.5, rng=16.0)}   # presets that end with the downward expander


def expand(path, below=22.0, ratio=2.5, rng=16.0, att=0.003, rel=0.070, hold=0.040, look=0.006):
    """Downward expander (in place): frames more than `below` dB under the speech level (median of the loudest 40 %
    of 2 ms frames) are pushed down `ratio`:1, at most `rng` dB; opens in 3 ms with 6 ms look-ahead (no clipped
    onsets), holds 40 ms and closes in 70 ms (word ends keep their natural decay, the room after them goes)."""
    import numpy as np
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                     capture_output=True, check=True).stdout, np.float32).astype(np.float64)
    h = int(0.002 * SR); n = len(x) // h
    e = 10 * np.log10(np.mean(x[:n * h].reshape(n, h) ** 2, 1) + 1e-12)
    T = np.median(e[e > np.percentile(e, 60)]) - below
    g = np.clip((e - T) * (ratio - 1), -rng, 0.0)
    out = np.empty(n); cur = 0.0; hc = 0; a = np.exp(-0.002 / att); r = np.exp(-0.002 / rel); hn = int(hold / 0.002)
    for i in range(n):
        t = g[i]
        if t >= cur: cur = a * cur + (1 - a) * t; hc = hn
        elif hc > 0: hc -= 1
        else: cur = r * cur + (1 - r) * t
        out[i] = cur
    L = int(look / 0.002); out = np.concatenate([out[L:], np.full(L, out[-1])])
    gs = np.repeat(10 ** (out / 20), h); gs = np.concatenate([gs, np.full(len(x) - len(gs), gs[-1])])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s24le", path],
                   input=(x * gs).tobytes(), check=True)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit(f"FAILED {' '.join(cmd[:6])}\n{r.stderr[-1500:]}")


def raw(out):
    pieces = json.load(open(CUT))["pieces"]
    fc, lab = [], []
    for p in pieces:          # same cuts and 10-12 ms de-click fades as audio_v3.py, nothing else
        d = p["dur"]
        fc.append(f"[0:a]atrim=start={p['a']:.4f}:end={p['b']:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,"
                  f"afade=t=out:st={d-0.012:.4f}:d=0.012[a{p['i']}]"); lab.append(f"[a{p['i']}]")
    fc.append("".join(lab) + f"concat=n={len(pieces)}:v=0:a=1[sp]")
    run(["ffmpeg", "-v", "error", "-y", "-i", SRC, "-filter_complex", ";".join(fc), "-map", "[sp]",
         "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s24le", out])


def chain(inp, out, preset, gain=0.0, post_gain=0.0):
    af = PRESETS[preset]
    if post_gain:   # make-up after the compressors, into the final limiter: what lets the master reach -14 LUFS at -1 dBTP
        if "alimiter=limit=0.89:level=false" in af:   # v8 / lav / lav2, unchanged so their frozen masters rebuild
            af = af.replace("alimiter=limit=0.89:level=false", f"volume={post_gain}dB,alimiter=limit=0.89:attack=2:release=40:level=false")
        else:                                          # lav3 and later: the preset sets its own (slow) limiter
            i = af.rindex("alimiter="); af = af[:i] + f"volume={post_gain}dB," + af[i:]
    run(["ffmpeg", "-v", "error", "-y", "-i", inp, "-af", (f"volume={gain}dB," if gain else "") + af, "-ac", "1", "-ar", str(SR),
         "-c:a", "pcm_s24le", out])
    if preset in EXPAND: expand(out, **EXPAND[preset])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["raw", "chain"]); ap.add_argument("paths", nargs="+")
    ap.add_argument("--preset", default="v8", choices=sorted(PRESETS))
    ap.add_argument("--gain", type=float, default=0.0, help="static gain in dB before the chain (lav: 26)")
    ap.add_argument("--post-gain", type=float, default=0.0,
                    help="make-up in dB after the compressors, into the limiter (levier_esma: 6 -> about -15.5 LUFS)")
    a = ap.parse_args()
    if a.cmd == "raw": raw(a.paths[0])
    else: chain(a.paths[0], a.paths[1], a.preset, a.gain, a.post_gain)
    print("ok", a.paths[-1])
