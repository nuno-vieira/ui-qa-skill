#!/usr/bin/env bash
# Encodes a screen recording (.mov, .mp4, .webm) for the QA report.
#
#   encode.sh [--audio] <in> <out.mp4> [speed=1.5] [trim_start_seconds=0] [width=540]
#
# Speeds the clip up, resamples it to a constant 30 fps, scales it to 540 px
# wide (or the width given) and encodes H.264 Main. Audio is stripped by default;
# pass --audio for audio/video products or features (voice memos, video player,
# calls, sound effects) to keep and time-stretch the audio track when present.
# The constant frame rate matters: a sped-up screen recording otherwise has a
# variable frame rate that many web players refuse to play.
set -euo pipefail

usage() {
  echo "usage: encode.sh [--audio] <in> <out.mp4> [speed=1.5] [trim_start=0] [width=540]" >&2
  exit 2
}

KEEP_AUDIO=0
ARGS=()
while (( $# > 0 )); do
  case "$1" in
    --audio)
      KEEP_AUDIO=1
      shift
      ;;
    --)
      shift
      ARGS+=("$@")
      break
      ;;
    -*)
      usage
      ;;
    *)
      ARGS+=("$1")
      shift
      ;;
  esac
done

(( ${#ARGS[@]} >= 2 )) || usage
IN=${ARGS[0]}
OUT=${ARGS[1]}
SPEED=${ARGS[2]:-1.5}
TRIM=${ARGS[3]:-0}
WIDTH=${ARGS[4]:-540}

atempo_filter() {
  awk -v s="$1" 'BEGIN {
    chain = ""
    while (s > 2.0) { chain = chain (chain ? "," : "") "atempo=2.0"; s /= 2.0 }
    while (s < 0.5) { chain = chain (chain ? "," : "") "atempo=0.5"; s /= 0.5 }
    chain = chain (chain ? "," : "") sprintf("atempo=%.6g", s)
    print chain
  }'
}

AUDIO_ARGS=(-an)
if (( KEEP_AUDIO )); then
  HAS_AUDIO=$(ffprobe -v error -select_streams a:0 -show_entries stream=codec_type -of csv=p=0 "$IN" || true)
  if [[ -n "$HAS_AUDIO" ]]; then
    if awk -v s="$SPEED" 'BEGIN { exit !(s == 1.0) }'; then
      AUDIO_ARGS=(-c:a aac -b:a 128k)
    else
      AUDIO_ARGS=(-af "$(atempo_filter "$SPEED")" -c:a aac -b:a 128k)
    fi
  else
    echo "warning: --audio requested but $IN has no audio stream" >&2
  fi
fi

mkdir -p "$(dirname "$OUT")"
ffmpeg -nostdin -loglevel error -y -ss "$TRIM" -i "$IN" \
  -vf "setpts=PTS/$SPEED,fps=30,scale=$WIDTH:-2" \
  -c:v libx264 -profile:v main -level 4.0 -pix_fmt yuv420p -crf 28 -preset fast \
  -movflags +faststart "${AUDIO_ARGS[@]}" "$OUT"

printf "%s %.1fs %s\n" "$(basename "$OUT")" \
  "$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT")" \
  "$(du -h "$OUT" | cut -f1)"
