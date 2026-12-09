#!/usr/bin/env bash
# Download a raw video from Google Drive into original/<reel>/ (read-only, SHA-256 recorded).
# The Drive connector returns file content inline (base64), which cannot carry 200 MB - 2 GB videos,
# so big files come through Drive's direct-download URL. That URL only works when the file (or its
# folder) is shared "Anyone with the link - Viewer"; otherwise Google answers with a login page.
#
# Usage: bash drive_fetch.sh FILE_ID DEST_PATH
set -euo pipefail
ID="$1"; DEST="$2"; mkdir -p "$(dirname "$DEST")"
[ -e "$DEST" ] && { echo "exists, not overwritten: $DEST"; exit 0; }
TMP="$DEST.part"
for i in 1 2 3 4; do
  curl -sSL --fail --retry 3 -C - -o "$TMP" \
    "https://drive.usercontent.google.com/download?id=${ID}&export=download&confirm=t" && break || sleep $((2**i))
done
if head -c 512 "$TMP" | grep -qi "<html"; then
  rm -f "$TMP"
  echo "NOT SHARED BY LINK: Google returned a login page for $ID." >&2
  echo "Ask the user to set the reel's Drive folder to 'Anyone with the link - Viewer' (they can turn it off after)." >&2
  exit 2
fi
mv "$TMP" "$DEST"; chmod 0444 "$DEST"
ffprobe -v error -show_entries format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels \
  -of compact "$DEST" | head -5
sha256sum "$DEST" | tee -a "$(dirname "$DEST")/SHA256SUMS"
