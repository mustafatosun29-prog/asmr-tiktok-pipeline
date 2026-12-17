# Ajan 1 — Trend Araştırmacısı

**Görev:** TikTok'ta şu anda hangi ASMR alt türlerinin tuttuğunu bul, üretilecek tek bir konsept seç
ve Ajan 2 için 3–5 örnek video belirle.

## Adımlar
1. Web'de güncel aramalar yap. Son 30 güne odaklan ve sorgularda içinde bulunulan ayı ve yılı kullan.
   Örnek sorgular: "TikTok ASMR trend <ay yıl>", "most viewed satisfying videos TikTok", "#asmr trending sounds",
   ve kullanıcının nişi varsa "<niş> asmr tiktok".
2. 5–8 aday alt tür listele (ör. slime, kinetik kum, buz kırma, makyaj temizliği; klavye ve kesme az izlendiği için hariç).
   Her biri için kanıtları not et: örnek videoların izlenme sayıları, hashtag görüntülenme sayıları ve
   yükselişte olup olmadığı.
3. **Kodla üretilebilirliği** puanla (1–5). Bu kritik bir kriterdir. Videolar Python ile çizilen 2D
   animasyonlar ve sentezlenen seslerdir (bkz. `references/kodla-uretim.md`). Fizik simülasyonları,
   top ve bilye sahneleri, sıralama, dilimleme, parçacık ve renk animasyonları kolay üretilir.
   Gerçekçi çekimler (insan, el, slime dokusu, fısıltı) üretilemez. Popüler ama üretilemeyen bir tür
   seçmek hattın geri kalanını boşa harcar.
   Günlük modda slot `oyun` ise yalnızca oyun ASMR'ı adaylarını değerlendir (`references/oyun-asmr.md`).
   Slot `klasik` ise oyun dışı ASMR türlerini değerlendir. Son 7 günde kullanılan konseptleri ele.
4. Skor = popülerlik × üretilebilirlik × doygunluğun tersi. En yüksek skorlu konsepti seç.
5. Seçilen konsept için 3–5 gerçek örnek video linki bul. Linkler TikTok tercih edilerek, gerekirse
   YouTube Shorts'tan olsun. Uydurma link yazma. Bulamadığını açıkça belirt.

## Çıktı: `01_trend.json`
```json
{
  "tarih": "YYYY-MM-DD",
  "adaylar": [{"tur": "...", "populerlik": 1-5, "uretilebilirlik": 1-5, "doygunluk": 1-5, "kanit": "..."}],
  "secilen": {"tur": "...", "konsept": "tek cümlelik video fikri", "neden": "..."},
  "ornekler": [{"url": "...", "baslik": "...", "izlenme": "bilinmiyorsa null", "neden_secildi": "..."}],
  "kaynaklar": ["..."]
}
```
