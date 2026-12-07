#!/bin/bash
# Assemble video.mp4: each scene rendered to its own 7.5 s segment
# (single still -> zoompan, 225 frames at 30 fps), then concatenated.
# Rendering segments separately avoids filter-graph crosstalk between
# looped image inputs, which previously repeated scene 1 throughout.
set -e
cd "$(dirname "$0")"
mkdir -p segments
for i in 1 2 3 4 5 6 7 8; do
  ffmpeg -y -v error -loop 1 -i "scenes/scene-$i.png" \
    -vf "zoompan=z='min(zoom+0.0006,1.14)':d=225:s=1080x1920:fps=30" \
    -frames:v 225 -c:v libx264 -pix_fmt yuv420p -r 30 -crf 20 \
    "segments/seg-$i.mp4"
done
: > segments/list.txt
for i in 1 2 3 4 5 6 7 8; do echo "file 'seg-$i.mp4'" >> segments/list.txt; done
ffmpeg -y -v error -f concat -safe 0 -i segments/list.txt -i audio.wav \
  -map 0:v -map 1:a -c:v libx264 -pix_fmt yuv420p -r 30 -crf 20 \
  -c:a aac -b:a 128k -shortest video.mp4
echo BUILT
