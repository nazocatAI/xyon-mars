#!/bin/bash
# make_movie.sh — XYON Mars cinematic post-processing (Marvel rocket launch grade)
# bloom: aggressive engine glow + lens streaks, teal-orange grade, vignette, film grain
set -e
cd /Users/sou/xyon_mars

FRAMES="/Volumes/2/xyon_mars/frames/mars_%04d.png"
OUTPUT="/Volumes/2/xyon_mars/xyon_mars.mp4"
FPS=24

echo ">>> Building cinematic XYON Mars video..."

ffmpeg -y -framerate $FPS -start_number 1 -i "$FRAMES" \
  -filter_complex "
    [0:v]format=rgba,split=3[base][bloom_in][streak_in];

    [bloom_in]
      eq=brightness=0.0:contrast=1.15:saturation=1.3,
      boxblur=lr=14:lp=3,
      curves=r='0/0 0.5/0.65 1/1':g='0/0 0.5/0.60 1/0.95':b='0/0 0.5/0.55 1/0.88'
    [bloom];

    [streak_in]
      eq=brightness=-0.15:contrast=1.4:saturation=0.8,
      boxblur=lr=1:lp=1:cr=60:cp=1,
      curves=all='0/0 0.6/0 0.75/0.5 1/1'
    [streaks];

    [base][bloom]blend=all_mode=screen:all_opacity=0.35,
    [0:v][streaks]blend=all_mode=screen:all_opacity=0.18,
    curves=
      r='0/0.01 0.20/0.21 0.50/0.53 0.80/0.82 1/0.99':
      g='0/0.005 0.20/0.205 0.50/0.51 0.80/0.78 1/0.96':
      b='0/0.05 0.20/0.23 0.50/0.48 0.80/0.70 1/0.88',
    vignette=PI/3.2,
    noise=alls=5:allf=t+u,
    unsharp=5:5:0.8:3:3:0.0,
    format=yuv420p
  " \
  -c:v libx264 -preset slow -crf 13 \
  -movflags +faststart \
  "$OUTPUT"

echo ">>> Done: $OUTPUT"
ls -lh "$OUTPUT"
