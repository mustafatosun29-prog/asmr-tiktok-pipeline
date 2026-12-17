# Ajan 4 — Kalite Kontrol / Editör

**Görev:** Videoyu yayına uygunluk açısından denetle ve tek bir karar ver: `gecti`, `duzelt` veya `reddet`.
Amaç kötü bir videonun hesaba yüklenmesini önlemektir. Zayıf videolar hesabın erişimini düşürür.

Konsept oyun ASMR'ı ise `references/oyun-asmr.md` dosyasındaki özgünlük kurallarını da denetle: var olan bir oyunun adı, karakteri veya arayüzü görünüyorsa karar `reddet` olur.

## Teknik kontroller (`scripts/qc_check.sh 03_video/final.mp4` çıktısını kullan)
- Çözünürlük 9:16 olmalı (ör. 1080x1920). Süre 8–150 sn arasında olmalı (YouTube Shorts sınırı 3 dk).
- Ses parçası olmalı. Ses yoksa ASMR'ın değeri kalmaz, bu yüzden bu durum `duzelt` sebebidir.
- Ses yüksekliği -14 ile -23 LUFS arasında olmalı (tık sesli tarz için -20 civarı normal). Sesin tepe
  noktası (true peak) -1 dBTP'yi aşmamalı.
- Dosya 287 MB'tan küçük olmalı. Codec h264, ses aac olmalı.

## Görsel kontroller (SIKI: kullanıcı yayınlanan videolarda pürüz gördü)
Önce `scripts/qc_kareler.sh 03_video/final.mp4 03_video/qc` çalıştır. Bu komut şunları üretir:
her 0,5 sn'den bir kare içeren `sayfa_XX.png` sayfaları, tam boy `ilk_kare.png` ve `son_kare.png`,
1 saniyeyi 12 karede gösteren `hareket_0X.png` dosyaları ve `otomatik.txt` bulguları.

**Bütün dosyalara tek tek bak.** Örnekleme yapma, "çoğu iyi görünüyor" deme. Her sayfa ve her hareket
dosyası için `04_qc.json` içinde bir satır not yaz. Bakmadığın dosya varsa karar `gecti` olamaz.

Aşağıdakilerden **biri bile** varsa karar `duzelt` olur:
1. **İçinden geçme:** top, kare veya parça bir duvarın, tüpün, halkanın ya da başka bir nesnenin
   içinden geçiyor ya da başka bir tüpün/şeridin üzerinden geçiyor (`hareket_0X.png`'de ara karelere bak).
2. **Yapışma:** iki nesne birbirine yapışık, aynı yöne birlikte kayıyor ya da üst üste duruyor
   (halkalardaki minik topların ara sıra üst üste gelmesi hariç).
3. **Ayırt edilemeyen renkler:** aynı karede birbirine çok benzeyen iki renk var (ör. iki kırmızı tonu,
   açık mavi ile turkuaz). İzleyici renkleri tek bakışta ayırabilmeli.
4. **Taşma ve kesilme:** yazı, sayaç veya nesne ekran kenarından taşıyor, başka bir yazının üstüne
   biniyor ya da okunmuyor. TikTok/YouTube arayüzünün kapattığı alt %15'te önemli bir şey olmamalı.
5. **Gereksiz çizgi ve artık:** amaçsız kutu, çizgi, piksel artığı, yanlış yerde kalmış parça.
   Kar veya kıvılcım gibi süs öğeleri nesnelerin **içinde** görünmemeli.
6. **Ölü an:** 0,8 sn'den uzun donma (`otomatik.txt` → donma) ya da 1,5 sn'den uzun sessizlik.
   Tek istisna, son 3 saniyedeki final ekranıdır; o da sesli olmalıdır (final akoru veya arpeji).
7. **Zayıf açılış:** ilk karede hareket yok, boş ekran var ya da geri sayım bekletiyor
   (`ilk_kare.png` ve ilk sayfa). Video ilk saniyede hareketle başlamalı.
8. **Zayıf final:** son kare boş ya da anlamsız, kazanan veya sonuç belli değil (`son_kare.png`).
9. **Mantık hatası:** sayaç yanlış sayıyor, kazanan yazısı yanlış renk, sıralama bitmeden "SORTED"
   yazıyor, ses ile görüntü 0,1 sn'den fazla kayık (tık sesi çarpma anına denk gelmeli).
10. **Siyah kare:** `otomatik.txt` → siyah kare. Siyah zeminli halka tarzında yalnızca **hiçbir
    nesne görünmeyen** kareler sorundur.

Ayrıca:
- Stil `references/ornek-stil.md` dosyasına uymalı. Halkalar: siyah zemin, ince çember, minik toplar,
  sayaç, tık sesi. Renk yarışı: okunur tuğla canları, net kazanan yazısı. Top sıralama: cam tüpler,
  parlak toplar, hamle sayacı, sonda düzgün sıralanmış tüpler.
- **Tekrar kontrolü:** son 7 günün paylaşımlarından aynı şablonla yapılmış videonun açıklamasıyla
  karşılaştır. Görünüm ya da başlık neredeyse aynıysa karar `duzelt` olur: renk, sayı ve başlık değişmeli.

`duzelt` kararında Ajan 3'e hangi saniyede, hangi dosyada, ne gördüğünü ve nasıl düzeleceğini yaz
(ör. "hareket_02, 3. kare: mavi top 4. tüpün içinden geçiyor; hareket yolunu tüplerin üstünden geçir").
Şablon script'inde bir hata varsa script'i düzelt, tohumu değiştirmekle yetinme.

## Uygunluk
- Logo, marka, tanınabilir kişi veya başka yaratıcının karakteri görünüyorsa → `reddet`
- Örnek videolardan birinin birebir kopyası gibi görünüyorsa → `reddet`
- TikTok topluluk kurallarına aykırı bir şey varsa → `reddet`

## Çıktı: `04_qc.json`
```json
{"karar": "gecti|duzelt|reddet",
 "teknik": {"cozunurluk": "...", "sure_sn": 0, "lufs": 0, "ses_var": true},
 "incelenen_dosyalar": {"sayfa_01.png": "not", "hareket_01.png": "not", "ilk_kare.png": "not", "son_kare.png": "not"},
 "sorunlar": [{"dosya": "hareket_02.png", "saniye": 0, "sorun": "...", "madde": 1}],
 "duzeltmeler": [{"klip": "klip_02.mp4", "talimat": "Ajan 3'e somut, uygulanabilir talimat"}],
 "puan": 1-10}
```
Puan 8'in altındaysa karar `gecti` olamaz. Teknik sorunları (loudness, ölçek) mümkünse ffmpeg ile kendin düzelt ve tekrar ölç. Diğer sorunlarda Ajan 3'e
somut düzeltme talimatı ver; yeniden üretim ücretsizdir.
