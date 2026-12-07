#!/usr/bin/env bash
# Build a reel's sound from a frozen sound folder (analysis/sound_vN/: cue_sheet.json, library_manifest.jsonl,
# base.env): voice + music base (audio_v3.py, SFX=0, settings from base.env), then the SFX layer placed by
# Real SFX, then its critique. Needs: bash scripts/setup_sound_tools.sh once; the Mixkit music
# (https://assets.mixkit.co/music/400/400.mp3).
# Usage: bash scripts/sfx_build.sh analysis/sound_v6 MUSIC.mp3 OUT.mp4 [PICTURE.mp4]
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"; cd "$REPO"
SOUND="$1"; MUSIC="$2"; OUT="$3"; PICTURE="${4:-exports/v4_arcade/picture_arcade.mp4}"
export SFX_LIBRARY="${SFX_LIBRARY:-$HOME/sfx_library}"
SKILL="$HOME/.claude/skills/real-sfx"; WORK="$(mktemp -d)"; mkdir -p "$(dirname "$OUT")" "$WORK/stems" "$WORK/nosfx"
python3 -I scripts/restore_sfx_library.py "$SOUND/library_manifest.jsonl" "$SFX_LIBRARY" >/dev/null
# 1. base: voice + ducked music, no SFX (audio_v3.py's SFX dir is unused with SFX=0 but must exist)
for k in whoosh slide pop click tick impact heartbeat reject confirm clickerr tunnel rumble swoosh; do
  cp "$(find "$SFX_LIBRARY" -type f \( -name "*.wav" -o -name "*.mp3" \) -printf "%s %p\n" | sort -n | tail -1 | cut -d" " -f2-)" "$WORK/nosfx/$k.mp3"; done
set -a; [ -f "$SOUND/base.env" ] && . "$SOUND/base.env"; set +a
PICTURE="$PICTURE" SFX=0 STEMS="$WORK/stems" OUT="$WORK/base.mp4" python3 -I scripts/audio_v3.py "$WORK/tmp" "$WORK/nosfx" "$MUSIC"
# 2. SFX: the frozen cue sheet, placed by Real SFX
BASE_VIDEO="$WORK/base.mp4" python3 -c 'import os,sys;sys.stdout.write(os.path.expandvars(open(sys.argv[1]).read()))' \
  "$SOUND/cue_sheet.json" > "$WORK/cues.json"
(cd "$SKILL" && python3 scripts/mix.py "$WORK/cues.json" --out "$WORK/result/mix.mp4" --voice-safe --target-lufs -14 ${MIX_ARGS:-} | tee "${MIX_LOG:-/dev/null}" | grep -E "loudness|cues:")
(cd "$SKILL" && python3 scripts/critique.py "$WORK/result/mix_resolved_cues.json" "$WORK/result/mix_sfx_track.wav" > "$WORK/critique.md") || true
grep -E "PASS|FIX" "$WORK/critique.md"
cp "$WORK/result/mix.mp4" "$OUT"; cp "$WORK/result/mix_sfx_track.wav" "${OUT%.mp4}_sfx_track.wav"
cp "$WORK/critique.md" "$SOUND/critique.md"; cp "$WORK/result/mix_cue_report.md" "$SOUND/cue_report.md"
sed -i "s#$WORK/##g; s#$SFX_LIBRARY/#sfx_library/#g" "$SOUND/critique.md" "$SOUND/cue_report.md"
rm -rf "$WORK"; echo "done $OUT"
