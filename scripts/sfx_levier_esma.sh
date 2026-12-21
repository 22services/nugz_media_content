#!/usr/bin/env bash
# Rebuild the sound of the reel « Levier ESMA ×30 vs ×400 » from its frozen folder.
#   bash scripts/sfx_levier_esma.sh [analysis/levier_esma/sound_v2] [OUT.mp4]
# Needs: bash scripts/setup_sound_tools.sh once; exports/levier_esma/picture.mp4 + voice_lav2.wav
# (scripts/edit_levier_esma.py, then scripts/voice_master.py chain voice_raw.wav voice_lav2.wav --preset lav2 --gain 26 --post-gain 7);
# v1 (sound_v1, voice_lav.wav, preset lav, post-gain 6) is in git history at commit 6b5ac26.
# v3: PICTURE=exports/levier_esma/picture_v3.mp4 TIMELINE=exports/levier_esma/timeline_v3.json
#     VOICE_WAV=exports/levier_esma/voice_lav3.wav (preset lav3 --gain 26 --post-gain 11) bash scripts/sfx_levier_esma.sh \
#     analysis/levier_esma/sound_v3 exports/levier_esma/levier_esma_v3.mp4   (= scripts/sfx_levier_esma_v3.sh)
# the Mixkit music in $SFX_LIBRARY/mixkit/music_cbpd_400.mp3 (https://assets.mixkit.co/music/400/400.mp3);
# the user's TBZ pack in original/SCRIPT_LEVIER_ESMA/sfx_user/.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"; cd "$REPO"
SOUND="${1:-analysis/levier_esma/sound_v2}"; OUT="${2:-exports/levier_esma/levier_esma_v2.mp4}"
export SFX_LIBRARY="${SFX_LIBRARY:-$HOME/sfx_library}" PICTURE="${PICTURE:-$REPO/exports/levier_esma/picture.mp4}"
SKILL="$HOME/.claude/skills/real-sfx"; TOP="$(mktemp -d)"; export WORK="$TOP"
grep -h '"url"' "$SOUND/library_manifest.jsonl" > "$WORK/dl.jsonl" 2>/dev/null || true
[ -s "$WORK/dl.jsonl" ] && python3 -I scripts/restore_sfx_library.py "$WORK/dl.jsonl" "$SFX_LIBRARY" >/dev/null
python3 -I scripts/levier_esma_sound.py "$SOUND" "$WORK/stems"
export WORK="$WORK/stems"
python3 -c 'import os,sys;sys.stdout.write(os.path.expandvars(open(sys.argv[1]).read()))' "$SOUND/cue_sheet.json" > "$WORK/cues.json"
(cd "$SKILL" && python3 scripts/mix.py "$WORK/cues.json" --out "$WORK/result/mix.mp4" --voice-safe --target-lufs -14 \
   ${MIX_ARGS:-} | tee "$WORK/mix.log" | grep -E "loudness|cues:|WARN|warn" || true)
(cd "$SKILL" && python3 scripts/critique.py "$WORK/result/mix_resolved_cues.json" "$WORK/result/mix_sfx_track.wav" > "$WORK/critique.md") || true
grep -E "PASS|FIX" "$WORK/critique.md" || true
mkdir -p "$(dirname "$OUT")"
cp "$WORK/result/mix.mp4" "$OUT"; cp "$WORK/result/mix_sfx_track.wav" "${OUT%.mp4}_sfx_track.wav"
cp "$WORK/voice.wav" "${OUT%.mp4}_voice_stem.wav"; cp "$WORK/music.wav" "${OUT%.mp4}_music_stem.wav"
cp "$WORK/critique.md" "$SOUND/critique.md"; cp "$WORK/result/mix_cue_report.md" "$SOUND/cue_report.md"; cp "$WORK/mix.log" "$SOUND/mix.log"
for f in "$WORK"/result/*_masking.json "$WORK"/result/mix_resolved_cues.json; do [ -f "$f" ] && cp "$f" "$SOUND/"; done
sed -i "s#$WORK/##g; s#$SFX_LIBRARY/#sfx_library/#g; s#$REPO/##g" "$SOUND/critique.md" "$SOUND/cue_report.md" "$SOUND/mix.log" "$SOUND"/*.json
if [ -n "${KEEP:-}" ]; then rm -rf "${KEEP:?}"; mv "$TOP" "$KEEP"; else rm -rf "${TOP:?}"; fi; echo "done $OUT"
