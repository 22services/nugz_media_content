#!/usr/bin/env bash
# v7 = v6 + effects you can actually hear (story beats +6..+8 dB, lighter ducking under the voice) and a real
# metal door slam instead of the sci-fi reject buzzer on TRADE IMPOSSIBLE. See analysis/sound_v7/.
# Usage: bash scripts/sfx_v7.sh MUSIC.mp3 [OUT.mp4]
exec bash "$(dirname "$0")/sfx_build.sh" analysis/sound_v7 "$1" "${2:-exports/v7_arcade_sfx/nugz_levier_x30_x400_arcade_v7.mp4}"
