#!/usr/bin/env bash
# v5 = arcade picture + voice + music + the SFX layer of analysis/sound_v5 (see scripts/sfx_build.sh).
# Usage: bash scripts/sfx_v5.sh MUSIC.mp3 [OUT.mp4]
exec bash "$(dirname "$0")/sfx_build.sh" analysis/sound_v5 "$1" "${2:-exports/v5_arcade_sfx/nugz_levier_x30_x400_arcade_v5.mp4}"
