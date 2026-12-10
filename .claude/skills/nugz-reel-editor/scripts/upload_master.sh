#!/usr/bin/env bash
# Upload master: the file posted to TikTok, Instagram Reels and YouTube Shorts.
# Every app re-compresses what it gets, so the upload must give its encoder as much as possible:
# 1080x1920, 30 fps constant, H.264 High, ~15-25 Mbps, BT.709 SDR, AAC 48 kHz, faststart.
# Re-encoding an 8 Mbps file at 20 Mbps adds NOTHING: the quality has to come from the render, so the
# edit script encodes its picture with MASTER_X264 (below) and the sound mix only copies the video.
#
#   bash upload_master.sh args                       # the x264 arguments to put in the renderer's ffmpeg call
#   bash upload_master.sh check FILM.mp4             # verify a file meets the spec (exit 1 if not)
#   bash upload_master.sh make PICTURE.mp4 MIX.mp4 OUT.mp4
#        # re-encode the picture of PICTURE (a high-quality render: CRF <= 12, ProRes or lossless) with
#        # MASTER_X264 and copy the audio of MIX (the final mix). Refuses a picture below 15 Mbps.
set -euo pipefail
MASTER_X264=(-c:v libx264 -preset slow -crf 12 -maxrate 25M -bufsize 50M -profile:v high -level:v 4.2
  -pix_fmt yuv420p -r 30 -g 60 -keyint_min 30 -sc_threshold 0 -bf 2
  -x264-params "aq-mode=3:deblock=-1,-1"
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv)
# aq-mode 3 spends bits in dark flat areas: our black backgrounds, dot grids and neon haze are what
# the apps' encoders turn into blocks and banding first. GOP 2 s, closed, constant frame rate.

probe() { ffprobe -v error -show_entries "$2" -of default=nw=1:nk=1 -select_streams "$3" "$1" | head -1; }

case "${1:-}" in
  args) printf '%q ' "${MASTER_X264[@]}"; echo ;;
  check)
    F="$2"; ok=1
    w=$(probe "$F" stream=width v:0); h=$(probe "$F" stream=height v:0); fr=$(probe "$F" stream=r_frame_rate v:0)
    vc=$(probe "$F" stream=codec_name v:0); pf=$(probe "$F" stream=pix_fmt v:0); tr=$(probe "$F" stream=color_transfer v:0)
    vb=$(probe "$F" stream=bit_rate v:0); ac=$(probe "$F" stream=codec_name a:0); sr=$(probe "$F" stream=sample_rate a:0)
    mv=$(head -c 200000 "$F" | grep -c moov || true)
    say() { printf '%-26s %-14s %s\n' "$1" "$2" "$3"; }
    chk() { if [ "$2" = ok ]; then say "$1" "$3" OK; else say "$1" "$3" "FAIL ($4)"; ok=0; fi; }
    chk "size" "$([ "$w$h" = 10801920 ] && echo ok)" "${w}x${h}" "need 1080x1920"
    chk "frame rate" "$([ "$fr" = 30/1 ] && echo ok)" "$fr" "need 30/1 constant"
    chk "video codec" "$([ "$vc" = h264 ] && echo ok)" "$vc" "need h264"
    chk "pixel format" "$([ "$pf" = yuv420p ] && echo ok)" "$pf" "need yuv420p"
    chk "transfer (SDR)" "$([ "$tr" = bt709 ] && echo ok)" "$tr" "HDR / untagged: tone-map to BT.709"
    chk "video bitrate" "$([ "${vb:-0}" -ge 15000000 ] && echo ok)" "$(( ${vb:-0} / 1000 )) kb/s" "below 15 Mb/s: render the picture with 'upload_master.sh args'"
    chk "audio" "$([ "$ac" = aac ] && [ "$sr" = 48000 ] && echo ok)" "$ac $sr" "need AAC 48 kHz"
    chk "faststart" "$([ "$mv" -ge 1 ] && echo ok)" "moov at start" "remux with -movflags +faststart"
    [ $ok = 1 ] && echo "UPLOAD MASTER OK: $F" || { echo "NOT an upload master: $F"; exit 1; } ;;
  make)
    PIC="$2"; MIX="$3"; OUT="$4"
    vb=$(probe "$PIC" stream=bit_rate v:0); vc=$(probe "$PIC" stream=codec_name v:0)
    if [ "$vc" = h264 ] && [ "${vb:-0}" -lt 15000000 ]; then
      echo "REFUSED: $PIC is H.264 at $(( vb / 1000 )) kb/s; re-encoding it higher adds no quality." >&2
      echo "Re-render the picture with: $(bash "$0" args)" >&2; exit 2; fi
    ffmpeg -v error -y -i "$PIC" -i "$MIX" -map 0:v:0 -map 1:a:0 "${MASTER_X264[@]}" -c:a copy -shortest \
      -movflags +faststart "$OUT"
    bash "$0" check "$OUT" ;;
  *) sed -n '2,13p' "$0"; exit 1 ;;
esac
