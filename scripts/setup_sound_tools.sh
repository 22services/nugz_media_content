#!/usr/bin/env bash
# Installs the free 3-tool sound kit (from the @gregoire.ia reel "BRUITAGE") in a fresh container:
#   1. Openverse  — free search of millions of openly licensed sounds: scripts/openverse.py (no key, no install)
#   2. Earshot    — ears for the agent (CLAP + AudioSet models, CPU): rank / match / realness / timeline / make
#                   https://github.com/Leonxlnx/earshot (MIT)
#   3. Real SFX   — finds the moments, picks real recordings, places them on the frame, critiques the mix
#                   https://github.com/Clipwing/skills (skills/real-sfx, MIT)
# Also restores the SFX library (Openverse downloads + the Mixkit v3 sounds) used by the v5 cue sheet.
# Usage: bash scripts/setup_sound_tools.sh            (about 10 min, ~3 GB with the listening models)
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
TOOLS="${TOOLS:-$HOME/tools}"; LIB="${SFX_LIBRARY:-$HOME/sfx_library}"
EARSHOT_REV=7a7f7c5c70d4a763a1eca4b3666af7c77e313f97
CLIPWING_REV=edbefcbc3474869e6cc1e8a7ca583b0efd0dab7e
mkdir -p "$TOOLS" "$HOME/.claude/skills"

pin() {  # repo url, dir, commit
  [ -d "$2/.git" ] || git clone -q "$1" "$2"
  git -C "$2" fetch -q origin "$3" 2>/dev/null || true; git -C "$2" checkout -q "$3"
}

# --- Earshot (venv, CPU torch, listening models)
pin https://github.com/Leonxlnx/earshot "$TOOLS/earshot" "$EARSHOT_REV"
if [ ! -x "$TOOLS/earshot/.venv/bin/earshot" ]; then
  python3 -m venv "$TOOLS/earshot/.venv"
  "$TOOLS/earshot/.venv/bin/pip" -q install torch --index-url https://download.pytorch.org/whl/cpu
  "$TOOLS/earshot/.venv/bin/pip" -q install -e "$TOOLS/earshot[listen,mcp,images]"
fi
"$TOOLS/earshot/.venv/bin/earshot" doctor --fetch >/dev/null
ln -sf "$TOOLS/earshot/.venv/bin/earshot" /usr/local/bin/earshot 2>/dev/null || true
cp -r "$TOOLS/earshot/skills/earshot" "$TOOLS/earshot/skills/real-sound" "$HOME/.claude/skills/"

# --- Real SFX (Claude Code skill)
pin https://github.com/Clipwing/skills "$TOOLS/clipwing-skills" "$CLIPWING_REV"
cp -r "$TOOLS/clipwing-skills/skills/real-sfx" "$HOME/.claude/skills/"

# --- SFX library: the exact files the v5 cue sheet uses (re-downloaded, licences in the manifest)
python3 -I "$REPO/scripts/restore_sfx_library.py" "$REPO/analysis/sound_v5/library_manifest.jsonl" "$LIB"
(cd "$HOME/.claude/skills/real-sfx" && python3 scripts/setup.py init --library main="$LIB" --uisfx --index >/dev/null)
echo "ok: earshot $(earshot --version 2>/dev/null || echo installed), real-sfx skill, library $(find "$LIB" -type f | wc -l) files"
