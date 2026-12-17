#!/usr/bin/env bash
# Sıkı görsel kalite kontrolü için yardımcı.
# Kullanım: qc_kareler.sh <video.mp4> <cikti_klasoru>
#  - <klasor>/sayfa_XX.png : her 0,5 sn'den bir kare, sayfa başına 12 kare (6x2), 8 sn'lik dilimler.
#    Kalite kontrolcü BÜTÜN sayfalara tek tek bakar.
#  - <klasor>/ilk_kare.png, son_kare.png : tam boy (ilk saniye kancası ve final için).
#  - <klasor>/hareket_XX.png : 1 sn içindeki 12 kare (12 fps), videonun 3 farklı yerinden.
#    Hızlı hareket eden nesnelerin duvarlardan/tüplerden geçip geçmediğini görmek için.
#  - <klasor>/otomatik.txt : donma, siyah kare, sessizlik ve ses kırpılması bulguları.
set -euo pipefail
V="$1"; O="$2"; mkdir -p "$O"
SURE=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V")
ffmpeg -y -loglevel error -i "$V" -vf "fps=2,scale=300:-1,tile=6x2" "$O/sayfa_%02d.png"
ffmpeg -y -loglevel error -i "$V" -vf "select=eq(n\,0)" -frames:v 1 "$O/ilk_kare.png"
ffmpeg -y -loglevel error -sseof -0.1 -i "$V" -update 1 -frames:v 1 "$O/son_kare.png"
i=1
for oran in 0.2 0.5 0.8; do
  t=$(python3 -c "print(round($SURE*$oran,2))")
  ffmpeg -y -loglevel error -ss "$t" -t 1 -i "$V" -vf "fps=12,scale=360:-1,tile=6x2" -frames:v 1 "$O/hareket_0$i.png"
  i=$((i+1))
done
{
  echo "sure_sn=$SURE"
  echo "--- donma (0,8 sn'den uzun hareketsizlik; final hariç sorun) ---"
  ffmpeg -i "$V" -vf "freezedetect=n=0.0008:d=0.8" -an -f null - 2>&1 | grep -o "freeze_start: [0-9.]*\|freeze_duration: [0-9.]*" || echo "yok"
  echo "--- siyah kare ---"
  ffmpeg -i "$V" -vf "blackdetect=d=0.2:pix_th=0.05" -an -f null - 2>&1 | grep -o "black_start:[0-9.]* black_end:[0-9.]*" || echo "yok"
  echo "--- sessizlik (1,5 sn'den uzun) ---"
  ffmpeg -i "$V" -af "silencedetect=n=-50dB:d=1.5" -vn -f null - 2>&1 | grep -o "silence_start: [0-9.]*\|silence_duration: [0-9.]*" || echo "yok"
  echo "--- ses tepe (0 dBFS'e yakın örnek = kırpılma riski) ---"
  ffmpeg -i "$V" -af "astats=metadata=0" -vn -f null - 2>&1 | grep -m2 "Peak level dB" || true
} > "$O/otomatik.txt"
ls "$O"
cat "$O/otomatik.txt"
