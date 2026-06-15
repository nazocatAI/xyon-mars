#!/bin/bash
# render_resume.sh — XYON Mars cinematic render with auto-resume.
# Detects last saved frame, picks up there. Loops with retries if Blender crashes.
# Output: /Volumes/2/xyon_mars/frames/mars_####.png
set -u
cd /Users/sou/xyon_mars

OUTDIR=/Volumes/2/xyon_mars/frames
mkdir -p "$OUTDIR"

F_END=3600
MAX_RETRIES=20

for try in $(seq 1 $MAX_RETRIES); do
  # Find latest frame on disk
  last=$(ls "$OUTDIR"/mars_*.png 2>/dev/null | tail -1 | sed -E 's/.*mars_0*([0-9]+)\.png/\1/')
  if [ -z "$last" ]; then last=0; fi
  start=$((last + 1))
  if [ "$start" -gt "$F_END" ]; then
    echo ">>> All $F_END frames already rendered."
    exit 0
  fi
  echo "[render] attempt $try/$MAX_RETRIES — starting at frame $start"

  caffeinate -dimsu /Applications/Blender.app/Contents/MacOS/Blender -b \
    /Users/sou/xyon_mars/xyon_mars.blend \
    --python /Users/sou/xyon_mars/xyon_enhance.py \
    --python /Users/sou/xyon_mars/xyon_materials.py \
    --python /Users/sou/xyon_mars/xyon_textured_planets.py \
    --python /Users/sou/xyon_mars/xyon_anim.py \
    -o "$OUTDIR/mars_####" \
    -s "$start" -e "$F_END" -a

  exit_code=$?
  echo "[render] blender exited $exit_code"

  # If we made it to the end frame, succeed
  if [ -f "$OUTDIR/mars_$(printf '%04d' $F_END).png" ]; then
    echo ">>> Reached final frame $F_END."
    exit 0
  fi
  echo "[render] crashed/interrupted; will retry in 8s"
  sleep 8
done
echo "ERROR: exhausted $MAX_RETRIES retries"
exit 1
