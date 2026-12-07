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
}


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


def chain(inp, out, preset):
    run(["ffmpeg", "-v", "error", "-y", "-i", inp, "-af", PRESETS[preset], "-ac", "1", "-ar", str(SR),
         "-c:a", "pcm_s24le", out])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["raw", "chain"]); ap.add_argument("paths", nargs="+")
    ap.add_argument("--preset", default="v8", choices=sorted(PRESETS))
    a = ap.parse_args()
    if a.cmd == "raw": raw(a.paths[0])
    else: chain(a.paths[0], a.paths[1], a.preset)
    print("ok", a.paths[-1])
