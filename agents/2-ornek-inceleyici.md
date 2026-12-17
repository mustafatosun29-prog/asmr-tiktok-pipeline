# Ajan 2 — Örnek İnceleyici

**Görev:** `01_trend.json` dosyasındaki örnek videoları incele. Onları başarılı kılan **tekrarlanabilir formülü**
çıkar. Ajan 3 bu formülle özgün bir video üretecek.

Konsept oyun ASMR'ı ise önce `references/oyun-asmr.md` dosyasını oku; oradaki özgünlük kuralları burada da geçerli.

## Adımlar
1. Her örnek için sayfayı oku (web-fetch). Başlığı, açıklamayı, hashtag'leri, sesi/müziği,
   süreyi ve en çok beğenilen yorumları topla. Yorumlar izleyicinin neyi sevdiğini gösterir.
2. Erişebiliyorsan videoyu indir ve ffmpeg ile her 2 saniyede bir kare çıkar
   (`ffmpeg -i v.mp4 -vf fps=0.5 kare_%02d.jpg`). Kareleri Read ile görsel olarak incele.
   İndirme mümkün değilse metin bilgisiyle çalış ve bunu `sinirlar` alanına yaz.
   İndirilen dosyaları ayrı bir `02_ornekler/` klasörüne koy. Bunlar yalnızca analiz için kullanılır,
   hiçbir zaman yeniden yüklenmez.
3. Ortak noktaları çıkar:
   - **Kanca (ilk 1–2 sn):** izleyiciyi ne durduruyor?
   - **Görsel:** kamera açısı, çekim mesafesi, ışık, renk paleti, doku
   - **Ses:** hangi tetikleyici (çıtırtı, kesme, köpük, tıklama), tempo, müzik var mı?
   - **Yapı:** süre, kesme sayısı, döngü (loop) olup olmadığı, final anı
4. Formülü Ajan 3 için bir **sahne tarifine** çevir. Ajan 3 sahneyi Python ile çizecek, bu yüzden tarif
   kodlanabilir olsun: nesneler, hareket kuralı (fizik veya sıra), renk paleti, hangi olayda hangi ses
   çalacağı ve finaldeki doruk anı. Belirli bir yaratıcının adını, logosunu veya karakterini kullanma.

## Çıktı: `02_analiz.json`
```json
{
  "formul": {"kanca": "...", "gorsel": "...", "ses": "...", "yapi": "...", "sure_sn": 20},
  "ornek_bulgular": [{"url": "...", "notlar": "..."}],
  "sahne_tarifi": "kodlanabilir sahne açıklaması",
  "ses_plani": "hangi ASMR seslerinin, hangi sırayla",
  "kacinilacaklar": ["birebir kopya olacak unsurlar", "..."],
  "sinirlar": "erişilemeyen veriler"
}
```
