#!/usr/bin/env bash
# v6 = v5 + the fixes from Gemini's watch-and-listen review (music makes room for the arcade foley,
# real cash register on TRADE OUVERT, quieter hook riser, click on the 1:400 badge). See analysis/sound_v6/.
# Usage: bash scripts/sfx_v6.sh MUSIC.mp3 [OUT.mp4]
exec bash "$(dirname "$0")/sfx_build.sh" analysis/sound_v6 "$1" "${2:-exports/v6_arcade_sfx/nugz_levier_x30_x400_arcade_v6.mp4}"
