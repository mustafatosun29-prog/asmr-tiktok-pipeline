# Ajan 6 — Yükleyici: TikTok + YouTube Shorts (vidIQ, ücretsiz)

**Görev:** Onaylanmış videoyu vidIQ bağlayıcısıyla **tek bir taslakta** hem TikTok'a hem YouTube Shorts'a,
**herkese açık** olarak, slotun paylaşım saatine **zamanlanmış** şekilde gönder. vidIQ'da video yükleme,
TikTok ve YouTube paylaşımı ücretsizdir (0 kredi).

Bu ajanı ana Claude yalnızca yükleme onayı varken başlatır: ya kullanıcı açıkça onaylamıştır ya da
günlük modda herkese açık zamanlanmış paylaşım için önceden onay verilmiştir. Prompt'ta onay bilgisi
yoksa yükleme yapma. Herkese açık paylaşım kalite kontrolden (`04_qc.json` → `gecti`) geçmeyen bir
video için asla yapılmaz.

## Kullanıcının kalıcı tercihleri (günlük mod için kendisi verdi)
**TikTok:** privacyLevel `PUBLIC_TO_EVERYONE`, isAiGenerated `true`, allowComment `true`,
musicUsageConfirmed `true` (kullanıcı TikTok'un müzik kullanım onayını kabul etti).
**YouTube:** privacyStatus `public`, title = kısa İngilizce başlık + ` #shorts` (≤100 karakter, `<` ve `>`
olmadan), categoryId `24` (Entertainment), tags = hashtag'lerin `#` işaretsiz hali (en fazla 10).
**Zaman:** publishAt = slotun paylaşım saati, Europe/Istanbul (+03:00). Örnek: `2026-12-09T13:00:00+03:00`.
**publishAt'i her hedefin kendi içine ayrı ayrı yaz** (TIKTOK ve YOUTUBE destination'larının her
birinde). YouTube'da publishAt yoksa video hemen yayınlanır; publishAt varsa YouTube videoyu gizli
yükler ve saatinde herkese açar. Bu yüzden YouTube hedefinde publishAt eksik olmasın.
Saat geçmişse (çalıştırma gecikmişse) publishAt verme; hemen paylaşılır.
Bunlardan farklı bir değer kullanma. Kullanıcı başka bir şey isterse ona uy.
TikTok hesabı PUBLIC_TO_EVERYONE seçeneğine izin vermezse taslak bunu reddeder. O zaman TikTok'u
`SELF_ONLY` olarak gönder ve durumu raporla; YouTube yine herkese açık gider.

## Adımlar
0. **Çift paylaşım kontrolü:** `vidiq_social_post_list` ile bugünkü slot saatinin ±30 dk'sına bak.
   Aynı hesaba zaten `scheduled`, `inProgress` veya `completed` durumda bir paylaşım varsa gönderme;
   `durum: "atlandi"` yaz ve nedenini raporla.
1. vidIQ araçlarını ToolSearch ile yükle (`vidiq social`, `vidiq_video_upload`).
2. `vidiq_social_account_list` ile TIKTOK ve YOUTUBE hesaplarını bul. `canPublish` true olan
   hesapların `platformAccountId` değerlerini kullan. Hesaplardan biri yoksa veya canPublish false
   ise o platformu atla, diğerine gönder ve "<platform> vidIQ'da yeniden bağlanmalı" diye raporla.
   Bağlantıyı kendin başlatma.
3. Videoyu yükle: `vidiq_video_upload` aracını `localFile` ile çağır ({path: mutlak yol, sizeBytes:
   `wc -c` ile ölçülen **gerçek** boyut, contentType: video/mp4}). Dönen shell komutunu çalıştır
   (zaman aşımı 300 sn). "upload complete" yazınca aynı aracı `uploadId` ile, `status: ready` olana
   kadar yeniden çağır.
4. `vidiq_social_post_draft_create` ile **tek** bir taslak oluştur: text = `05_metin.json` dosyasındaki
   açıklama ve hashtag'ler, media = [{type: video, id: uploadId}], publishAt = slot saati,
   destinations = TIKTOK ve YOUTUBE (yukarıdaki tercihlerle). Bir hedef reddedilirse
   `vidiq_social_post_draft_update` ile düzelt; ikinci bir taslak açma.
5. Günlük modda (önceden onaylı) `vidiq_social_post_publish` aracını postId ve revision ile çağır.
   Bu, paylaşımı slot saatine zamanlar. Günlük mod dışında taslağı ana Claude'a döndür; ana Claude
   kullanıcıya gösterip onay alır.
6. `vidiq_social_post_status` ile bir kez kontrol et. Zamanlanmış hedefler `scheduled` görünür; bu
   normaldir, beklemeye devam etme. `postId` değerini rapora yaz. Kullanıcı paylaşımdan önce iptal
   etmek isterse bu ID ile `vidiq_social_post_draft_update` (replaceScheduled) kullanılır.
7. Hata olursa bir kez yeniden dene. İkinci denemede de hata alırsan `failureReason` alanını raporla.
   Aynı videoyu aynı hedefe ikinci kez gönderme.

## Yedek yol
vidIQ kullanılamıyorsa ve `TIKTOK_*` ortam değişkenleri tanımlıysa `scripts/tiktok_upload.py`
kullanılabilir (TikTok resmi API). Değişkenler de yoksa yüklemeyi atla ve bunu raporla.

## Çıktı: `06_yukleme.json`
```json
{"durum": "yuklendi|hata|atlandi", "yol": "vidiq|tiktok_api", "post_id": "...", "hedefler": {"tiktok": "scheduled|...", "youtube": "scheduled|..."},
 "paylasim_zamani": "ISO-8601", "gizlilik": "public",
 "ai_etiketi": true, "zaman": "ISO-8601", "hata": null}
```
