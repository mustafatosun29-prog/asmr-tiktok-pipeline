#!/usr/bin/env bash
# Hattın ön koşullarını kontrol eder. Hiçbir sırrı yazdırmaz.
ok(){ echo "  [OK]   $1"; }; no(){ echo "  [EKSİK] $1"; }
echo "ASMR hattı ortam kontrolü:"
command -v ffmpeg  >/dev/null && ok "ffmpeg"  || no "ffmpeg (apt-get install -y ffmpeg)"
python3 -c "import numpy, PIL" 2>/dev/null && ok "numpy + Pillow" || no "numpy/Pillow (pip install numpy pillow)"
echo "  [BİLGİ] Birincil yükleme yolu vidIQ bağlayıcısı; aşağıdakiler yalnızca yedek yol için."
for v in TIKTOK_CLIENT_KEY TIKTOK_CLIENT_SECRET TIKTOK_REFRESH_TOKEN; do
  [ -n "${!v:-}" ] && ok "$v tanımlı" || no "$v (yedek yol kullanılamaz)"
done
