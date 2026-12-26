#!/usr/bin/env bash
# Tilt a screenshot into a 3D slab: tilt.sh <screenshot> <crop WxH+X+Y> <output.webp> [left|right]
set -euo pipefail
work=$(mktemp -d); trap 'rm -r "$work"' EXIT
magick "$1" -crop "$2" +repage -resize 960x600^ -gravity north -extent 960x600 "$work/flat.png"
if [ "${4:-left}" = left ]; then
  face="0,0 60,70  960,0 900,20  960,600 940,640  0,600 30,560"
  side="30,560 940,640 940,662 32,580"; edge="900,20 940,640 958,648 916,30"
else
  face="0,0 100,20  960,0 940,70  960,600 970,560  0,600 60,640"
  side="60,640 970,560 968,580 60,662"; edge="100,20 60,640 42,648 84,30"
fi
magick "$work/flat.png" -alpha set -virtual-pixel transparent -background none \
  -define distort:viewport=1000x680 -filter Lanczos -distort Perspective "$face" "$work/face.png"
magick -size 1000x680 xc:none -fill '#1a2bc4' -draw "polygon $side" -fill '#38b9ff' -draw "polygon $edge" \
  "$work/face.png" -composite -quality 86 "$3"
