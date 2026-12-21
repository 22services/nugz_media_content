#!/usr/bin/env bash
# « Levier ESMA » V3: Stage animations + split screens (scripts/edit_levier_esma_v3.py) and the lav3 voice (no grit:
# gentle compression, phase rotator, slow limiter; see scripts/voice_master.py). Rebuilds the reel from analysis/levier_esma/sound_v3.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"; cd "$REPO"
E=exports/levier_esma
[ -f "$E/voice_lav3.wav" ] || python3 scripts/voice_master.py chain "$E/voice_raw.wav" "$E/voice_lav3.wav" --preset lav3 --gain 26 --post-gain 11
PICTURE="$REPO/$E/picture_v3.mp4" TIMELINE="$E/timeline_v3.json" VOICE_WAV="$REPO/$E/voice_lav3.wav" \
  bash scripts/sfx_levier_esma.sh analysis/levier_esma/sound_v3 "$E/levier_esma_v3.mp4"
