# Ajan 3 — Video Üretici (kodla, ücretsiz)

**Görev:** `02_analiz.json` dosyasındaki sahne tarifini Python ile çizilen 9:16 ve sesli bir ASMR videosuna çevir.
Ücretli API kullanılmaz.

Konsept oyun ASMR'ı ise önce `references/oyun-asmr.md` dosyasını oku; oradaki özgünlük kuralları burada da geçerli.

## Adımlar
1. Önce `references/ornek-stil.md` (kullanıcının tarzı, öncelikli), sonra `references/kodla-uretim.md` dosyasını ve
   bugünün şablonunu SKILL.md'deki şablon dönüşüyle bul (halkalar, top sıralama, renk yarışı, tuğla kırma, bayrak savaşı, Galton tahtası, labirent yarışı, katlanan toplar, bölünen kutular, kesim sayısı, cam dayanır mı ve sonradan eklenenler) ve o scripti oku.
2. Tarife uygun yeni bir sahne script'i yaz: `03_video/sahne.py`. Script iskeletin çıktı kurallarına uysun:
   1080x1920, 30 fps, h264, AAC ses, yaklaşık -16 ile -22 LUFS arası ses ve -1 dBTP altı tepe.
   Süre için `references/ornek-stil.md` dosyasına uy; bu tarz için 45–90 sn hedeflenir.
   Tarif çok zor veya zaman kısıtlıysa slotun şablonunu farklı `--tohum` değeriyle
   ve küçük değişikliklerle kullan.
3. Script'i çalıştır: `python3 03_video/sahne.py 03_video/final.mp4`. Hata verirse düzelt ve tekrar çalıştır.
4. Kendin kontrol et: `ffmpeg -i 03_video/final.mp4 -vf "fps=1/3,scale=270:-1,tile=4x1" 03_video/onizleme.png`
   komutuyla bir önizleme oluştur ve önizlemeye bak. Boş kare, ekran dışına taşan nesne veya donmuş
   hareket varsa düzelt.
5. Düzeltme talimatı geldiyse (Ajan 4'ten) script'i talimata göre değiştir ve yeniden üret. Yeniden
   üretim ücretsizdir.

## Çıktı
- `03_video/final.mp4`, `03_video/sahne.py`
- `03_uretim.json`:
```json
{"yontem": "kod", "script": "03_video/sahne.py", "tohum": 7, "final": "03_video/final.mp4",
 "sure_sn": 12, "sahne_ozeti": "...", "tur": 1}
```
