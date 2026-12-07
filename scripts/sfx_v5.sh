#!/usr/bin/env bash
# v5 = the arcade reel's picture + voice + music (unchanged) + a new SFX layer made with the 3-tool kit:
# Openverse (real recordings) -> Earshot (ranked by listening, realness-checked) -> Real SFX (placed, levelled,
# ducked under the voice, critiqued). The choices are frozen in analysis/sound_v5/cue_sheet.json.
# Needs: bash scripts/setup_sound_tools.sh once; exports/v4_arcade/picture_arcade.mp4; the Mixkit music
# (https://assets.mixkit.co/music/400/400.mp3).
# Usage: bash scripts/sfx_v5.sh MUSIC.mp3 [OUT.mp4]
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"; cd "$REPO"
MUSIC="$1"; OUT="${2:-exports/v5_arcade_sfx/nugz_levier_x30_x400_arcade_v5.mp4}"
export SFX_LIBRARY="${SFX_LIBRARY:-$HOME/sfx_library}"
SKILL="$HOME/.claude/skills/real-sfx"; WORK="$(mktemp -d)"; mkdir -p "$(dirname "$OUT")" "$WORK/stems"
# 1. base: voice + ducked music, no SFX (audio_v3.py with SFX=0; its SFX dir is unused but must exist)
mkdir -p "$WORK/nosfx"; for k in whoosh slide pop click tick impact heartbeat reject confirm clickerr tunnel rumble swoosh; do
  cp "$SFX_LIBRARY/mixkit/error/mixkit_scifi_reject_notification_896.wav" "$WORK/nosfx/$k.mp3"; done
PICTURE=exports/v4_arcade/picture_arcade.mp4 SFX=0 STEMS="$WORK/stems" OUT="$WORK/base.mp4" \
  python3 -I scripts/audio_v3.py "$WORK/tmp" "$WORK/nosfx" "$MUSIC"
# 2. SFX: the frozen cue sheet, placed by Real SFX
BASE_VIDEO="$WORK/base.mp4" python3 -c 'import os,sys;sys.stdout.write(os.path.expandvars(open(sys.argv[1]).read()))' \
  analysis/sound_v5/cue_sheet.json > "$WORK/cues.json"
(cd "$SKILL" && python3 scripts/mix.py "$WORK/cues.json" --out "$WORK/result/v5.mp4" --voice-safe --target-lufs -14 | grep -E "loudness|cues:")
(cd "$SKILL" && python3 scripts/critique.py "$WORK/result/v5_resolved_cues.json" "$WORK/result/v5_sfx_track.wav" | grep -E "PASS|FIX")
cp "$WORK/result/v5.mp4" "$OUT"; cp "$WORK/result/v5_sfx_track.wav" "${OUT%.mp4}_sfx_track.wav"
echo "done $OUT"
