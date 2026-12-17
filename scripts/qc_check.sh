#!/usr/bin/env bash
# Kullanım: qc_check.sh <video.mp4>  -> teknik ölçümleri JSON olarak yazdırır
set -euo pipefail
f="$1"
w=$(ffprobe -v error -select_streams v:0 -show_entries stream=width  -of csv=p=0 "$f")
h=$(ffprobe -v error -select_streams v:0 -show_entries stream=height -of csv=p=0 "$f")
vc=$(ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of csv=p=0 "$f")
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
ac=$(ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of csv=p=0 "$f" || true)
size=$(stat -c %s "$f")
lufs=null; tp=null
if [ -n "$ac" ]; then
  stats=$(ffmpeg -hide_banner -i "$f" -af loudnorm=print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
  lufs=$(echo "$stats" | grep input_i  | grep -oE '[-0-9.]+' | head -1)
  tp=$(echo "$stats"   | grep input_tp | grep -oE '[-0-9.]+' | head -1)
fi
cat <<JSON
{"genislik": $w, "yukseklik": $h, "dikey_9_16": $([ $((w*16)) -eq $((h*9)) ] && echo true || echo false),
 "video_codec": "$vc", "ses_codec": "${ac:-}", "ses_var": $([ -n "$ac" ] && echo true || echo false),
 "sure_sn": $dur, "boyut_mb": $((size/1048576)), "lufs": ${lufs:-null}, "true_peak": ${tp:-null}}
JSON
