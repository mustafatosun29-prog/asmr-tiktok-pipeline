#!/usr/bin/env bash
# Kullanım: assemble.sh <cikti.mp4> <klip1.mp4> [klip2.mp4 ...]
# Klipleri 1080x1920 boyutuna ölçekler ve kırpar, 30 fps'e çevirir, birleştirir
# ve sesi -14 LUFS seviyesine normalize eder.
set -euo pipefail
out="$1"; shift
[ "$#" -ge 1 ] || { echo "en az bir klip gerekli" >&2; exit 1; }
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
i=0
for c in "$@"; do
  i=$((i+1))
  if ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$c" | grep -q .; then
    ffmpeg -y -loglevel error -i "$c" \
      -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1" \
      -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -c:a aac -ar 48000 -ac 2 "$tmp/p$i.mp4"
  else
    # Sessiz klibe boş ses parçası ekle; böylece concat bozulmaz
    ffmpeg -y -loglevel error -i "$c" -f lavfi -i anullsrc=r=48000:cl=stereo -shortest \
      -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1" \
      -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -c:a aac -ar 48000 -ac 2 "$tmp/p$i.mp4"
  fi
  echo "file '$tmp/p$i.mp4'" >> "$tmp/list.txt"
done
ffmpeg -y -loglevel error -f concat -safe 0 -i "$tmp/list.txt" -c copy "$tmp/joined.mp4"
ffmpeg -y -loglevel error -i "$tmp/joined.mp4" -c:v copy \
  -af "loudnorm=I=-14:TP=-1.5:LRA=11" -c:a aac -b:a 192k -movflags +faststart "$out"
echo "Hazır: $out"
