#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/work"
PY="uv run --extra media python"
case "$1" in
  preview) shift; $PY render.py preview "$@" ;;
  audio) $PY audio.py ;;
  video) $PY render.py encode ;;
  mux)
    ffmpeg -v error -y -i ../out/video.mp4 -i ../out/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -ar 48000 -movflags +faststart -shortest ../out/master.mp4 ;;
esac
