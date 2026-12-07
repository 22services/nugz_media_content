#!/usr/bin/env bash
# v8 = arcade picture + remastered voice (scripts/voice_master.py, preset v8) + music + the SFX layer of
# analysis/sound_v8 (see scripts/sfx_build.sh). Usage: bash scripts/sfx_v8.sh MUSIC.mp3 [OUT.mp4]
set -euo pipefail; cd "$(dirname "$0")/.."
mkdir -p exports/v8_arcade_sfx
python3 -I scripts/voice_master.py raw exports/v8_arcade_sfx/voice_raw.wav
python3 -I scripts/voice_master.py chain exports/v8_arcade_sfx/voice_raw.wav exports/v8_arcade_sfx/voice_v8.wav
exec bash scripts/sfx_build.sh analysis/sound_v8 "$1" "${2:-exports/v8_arcade_sfx/nugz_levier_x30_x400_arcade_v8.mp4}"
