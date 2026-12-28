---
name: asmr-tiktok-pipeline
description: Uçtan uca ASMR video hattı. 6 alt ajanla çalışır; trend araştırması, örnek video analizi, kodla (ücretsiz, Python ve ffmpeg) benzer video üretimi, kalite kontrol, başlık ve hashtag yazımı ve vidIQ ile TikTok ve YouTube Shorts'a zamanlanmış paylaşım yapar. Kullanıcı ASMR videosu üretmek, ASMR trendlerini incelemek, TikTok'a ASMR veya "satisfying" içerik hazırlamak ya da yüklemek, oyun ASMR'ı veya zıplayan top ve simülasyon videoları yapmak istediğinde, ya da "asmr pipeline", "asmr ajanları" veya "tiktok asmr" dediğinde bu skill'i kullan. Kullanıcı yalnızca tek bir adımı istese bile kullan.
compatibility: Agent aracı (alt ajanlar), WebSearch/web-fetch, Python 3 (numpy, Pillow), ffmpeg/ffprobe. Paylaşım için vidIQ bağlayıcısı ve vidIQ'ya bağlı TikTok hesabı ve YouTube kanalı gerekir (ücretsiz). Yedek olarak TikTok resmi API'si de kullanılabilir. Ücretli API kullanılmaz.
---

# ASMR → TikTok Ajan Hattı

Bu skill bir **orkestratör**dür. Sen (ana Claude) işi kendin yapmazsın: 6 uzman alt ajanı sırayla
`Agent` aracıyla başlatır, aralarındaki dosyaları taşır ve kullanıcıyla iletişimi yürütürsün.
Her ajanın ayrıntılı talimatı `agents/` klasöründedir; ajanı başlatırken o dosyanın yolunu prompt'a koy
ve ajandan önce onu okumasını iste. Bu sayede her ajan yalnızca kendi işine odaklanır ve ana bağlam şişmez.

## Ajanlar

| # | Ajan | Talimat dosyası | Girdi | Çıktı |
|---|------|-----------------|-------|-------|
| 1 | Trend Araştırmacısı | `agents/1-trend-arastirmaci.md` | kullanıcının isteği (varsa niş) | `01_trend.json` |
| 2 | Örnek İnceleyici | `agents/2-ornek-inceleyici.md` | `01_trend.json` | `02_analiz.json` |
| 3 | Video Üretici (kodla) | `agents/3-video-uretici.md` | `02_analiz.json` | `03_video/final.mp4` ve `03_uretim.json` |
| 4 | Kalite Kontrol | `agents/4-kalite-kontrol.md` | video ve analiz | `04_qc.json` |
| 5 | Başlık & Hashtag Yazarı | `agents/5-baslik-hashtag.md` | analiz ve QC | `05_metin.json` |
| 6 | TikTok Yükleyici | `agents/6-tiktok-yukleyici.md` | video ve metin | `06_yukleme.json` |

## Çalışma klasörü

Her çalıştırma için bir klasör aç: `asmr-runs/<YYYYMMDD-HHMM>-<kisa-konu>/`. Bütün ajanlar dosyalarını
buraya yazar ve buradan okur. Ajanlar birbirine yalnızca bu dosyalarla veri aktarır. Böylece bir adım
başarısız olursa hattın tamamını değil, yalnızca o adımı yeniden çalıştırabilirsin.

## Akış

1. **Başlangıç kontrolü.** Kullanıcıdan gerekirse niş ("slime", "sabun kesme" vb.), video sayısı ve süre
   tercihini öğren. Verilmemişse varsayılanlar şunlardır: kullanıcının tarzı (`references/ornek-stil.md`), 1 video, 45–90 sn, 9:16.
   Prompt'ta "GÜNLÜK MOD" geçiyorsa bu adımı atla ve aşağıdaki **Günlük mod** bölümüne uy.
   Ardından `scripts/check_env.sh` dosyasını çalıştır. vidIQ'da TikTok hesabı bağlı değilse bunu **en başta** söyle.
   Hattın geri kalanı yine çalışır; yalnızca yükleme adımı farklı yapılır (bkz. Ajan 6).
2. **Ajan 1 → Ajan 2**: sırayla çalıştır. Ajan 2, Ajan 1'in seçtiği örnek videoları inceler.
3. **Ajan 3**: kodla üretim (`references/kodla-uretim.md`). Ücretsizdir ve birkaç dakika sürer.
4. **Ajan 4**: kalite kontrol (sıkı kare kare inceleme, `scripts/qc_kareler.sh`).
   - `karar: "gecti"` ise önce kendin doğrula: `04_qc.json` içindeki `incelenen_dosyalar`, `03_video/qc`
     klasöründeki bütün `sayfa_*`, `hareket_*`, `ilk_kare` ve `son_kare` dosyalarını içermeli ve puan
     en az 8 olmalı. Ayrıca `hareket_*` dosyalarından en az birine ve `son_kare.png` dosyasına kendin
     bak. Eksik ya da şüpheli bir şey varsa Ajan 4'ü yeniden çalıştır. Sonra 5. adıma geç.
   - `karar: "duzelt"` ise `04_qc.json` dosyasındaki `duzeltmeler` listesiyle Ajan 3'ü yeniden başlat.
     **En fazla 3 tur** düzeltme yap. Sonuç hâlâ kalmıyorsa durup kullanıcıya göster ve ona sor.
     Sonsuz döngü zaman kaybettirir.
   - `karar: "reddet"` (telif riski, uygunsuz içerik vb.) ise dur ve kullanıcıya nedenini açıkla.
5. **Ajan 5**: başlık, açıklama ve hashtag'leri yazar.
6. **Yükleme öncesi onay (atlanamaz).** TikTok'a paylaşım herkese açık ve geri alınması zor bir eylemdir.
   Kullanıcıya şunları göster: video dosyasının yolu, süresi, açıklama metni, hashtag'ler ve gizlilik ayarı.
   Ardından açıkça onay iste. Kullanıcı bu çalıştırmada önceden "onay sormadan yükle" demediyse
   onay gelmeden Ajan 6'yı başlatma.
7. **Ajan 6**: vidIQ ile TikTok ve YouTube Shorts'a gönderir ve sonucu `06_yukleme.json` dosyasına yazar.
8. **Özet**: kullanıcıya kısa bir rapor ver. Raporda seçilen trend, üretilen video, QC sonucu, yükleme
   linki veya durumu ve sonraki video için 1–2 öneri bulunsun.

## Günlük mod (zamanlanmış çalıştırma)

Kullanıcı günde 3 video istiyor. Her gün üç zamanlanmış görev bu skill'i "GÜNLÜK MOD" ile çağırır.
Her görev **1 video** üretir:

Her slotun şablonu sabit değildir; aşağıdaki listeden bir **dönüşümle** seçilir (21 Aralık'ta kullanıcı
"hep aynı videolar yükleniyor" dedi: eski düzende her gün halka + top sıralama çıkıyordu).

Şablon listesi (sıra önemli):
0. **İç içe halkalar** `scripts/sim_halkalar.py` (çift günlerde enerjik, tek günlerde `--sakin`)
1. **Top sıralama** `scripts/sim_top_siralama.py`
2. **Renk yarışı** `scripts/sim_yaris.py`
3. **Tuğla kırma** `scripts/sim_tugla.py`
4. **Bayrak savaşı** `scripts/sim_renk_savasi.py --bayrak`
5. **Galton tahtası** `scripts/sim_plinko.py` ("which bin wins?")
6. **Labirent yarışı** `scripts/sim_labirent.py` ("which color fills more?"; açıklamalarda maze/labyrinth geçer)
7. **Katlanan toplar** `scripts/sim_katlama.py` ("1 ball doubles into 4,096"; açıklamalarda doubles/hidden picture geçer)
8. **Bölünen kutular** `scripts/sim_kutular.py` ("which corner fills up first?"; açıklamalarda splits/corner geçer)
9. **Kesim sayısı** `scripts/sim_kesim.py` ("38 cuts = how many pieces?"; açıklamalarda cuts/pieces geçer)
10. **Cam dayanır mı** `scripts/sim_cam.py` ("how many balls break the glass?"; açıklamalarda glass geçer)

Liste büyüyebilir: haftalık fikir ajanı QC'den ve bağımsız incelemeden geçen yeni şablonları sona ekler.

**Seçim `scripts/sablon_sec.py` ile yapılır, elle hesaplama:**
`python3 scripts/sablon_sec.py --slot S --bugun "<bugün paylaşılanlar>" --dun "<dün paylaşılanlar>"`
(S: 09:00 → 0, 13:00 → 1, 21:00 → 2; adlar yukarıdaki listedeki gibi, virgülle; hiç yoksa boş bırak.)
Dün ve bugün paylaşılan şablonları (Europe/Istanbul) paylaşım listesindeki açıklamalardan çıkar. Script bu
şablonları atlar, scripti eksik olanı kullanmaz ve `references/performans.md`'deki haftalık ayarı (öne çıkan
iki kez, dinlenen hiç) uygular. Eski formül aynı şablonu üç gün üst üste getirdiği için 24 Aralık'ta değişti.

| Slot | Paylaşım saati (TR) | s |
|------|---------------------|---|
| `sabah` | 09:00 | 0 |
| `oyun` | 13:00 | 1 |
| `klasik` | 21:00 | 2 |

**Sezonluk tema:** 15 Aralık – 1 Ocak arasında yalnızca **13:00 (`oyun`) slotu** yılbaşı temalı olur
(`references/yilbasi.md`, `--tema yilbasi`). 09:00 ve 21:00 slotları **normal temayla** çıkar. Kullanıcı 25 Aralık'ta
"2027'ye takılıp kalma" dedi: `--final-yazi 2027` yalnızca 31 Aralık ve 1 Ocak'ta kullanılır; öteki günler ekranda,
başlıkta ve açıklamada 2027 geçmez.

**Kullanıcının stil örnekleri:** `references/ornek-stil.md` varsa bütün ajanlar ona öncelik verir.
O dosya kullanıcının beğendiği videolardan çıkarılmış stil kurallarıdır ve trend araştırmasının
önüne geçer.

Günlük modda farklı olan kurallar:
- **Zamana takılma.** Paylaşım saati geçmiş olsa bile işi bitir ve hemen yayınla; saat kaçtı diye
  işi bırakma. Ajanlara gereksiz araştırma yaptırma: günlük modda trend araştırmasını kısa tut
  (en fazla 3–4 arama). Kaliteli tek bir video, uzun bir araştırmadan daha değerlidir.
- **Kullanıcıya soru sorma**, çünkü kimse sohbette beklemiyor. Eksik bilgide varsayılanı kullan.
  Varsayılanı olmayan bir engelde (vidIQ'da hiçbir hesap bağlı değil, yükleme hata veriyor, QC üç turda geçmedi)
  dur ve PushNotification ile nedenini bildir.
- **Yükleme onayı (6. adım) bu modda kullanıcı tarafından önceden verilmiştir:** TikTok ve YouTube
  Shorts'a **herkese açık**, slotun saatine (09:00 / 13:00 / 21:00) **zamanlanmış** paylaşım. Bu onay yalnızca
  kalite kontrolden `gecti` kararı alan videolar için geçerlidir. QC geçmezse hiçbir şey paylaşılmaz.
- Bitince PushNotification gönder: "🎬 <slot> videosu <saat>'te TikTok + YouTube'da yayınlanacak:
  <açıklama>. İptal etmek istersen saat gelmeden Claude'a 'bugünkü <slot> paylaşımını iptal et' yaz
  (post ID: <postId>)." Zamanlama arada bir saatten fazla pencere bırakır, böylece kullanıcı
  istemediği bir videoyu durdurabilir.
- **Tekrarı önle (zorunlu, ücretsiz).** Her çalıştırma yeni bir oturumda başlar ve önceki dosyalar
  durmaz. Bu yüzden işe başlamadan önce `vidiq_social_post_list` ile son 7 günün paylaşımlarını oku
  (0 kredi). Son 7 günün açıklamalarını ajan 3 ve 5'e ver ve şu kuralları uygula:
  - Bugünkü video, aynı şablonun son videosundan görünür biçimde farklı olsun: renk sayısı, halka
    sayısı, renk paleti, düzen. Bugünün tarihini `--tohum` olarak ver (ör. 20261218).
  - **Aynı gün aynı şablon iki kez kullanılmaz.** Bugün (Europe/Istanbul) hangi şablonlar
    paylaşıldı, açıklamalardan çıkar (ör. "color race / which color" = yarış, "rings" = halka,
    "ball sort / tubes" = top sıralama, "brick breaker / bricks" = tuğla kırma, "which country / flags" = bayrak savaşı). Slotun şablonu bugün zaten paylaşıldıysa (ör. 13:00 yanlışlıkla
    yarış attıysa) bugün hiç paylaşılmamış başka bir şablona geç. Aynı tohum + aynı ayar birebir aynı
    videoyu üretir; elle yeniden üretimde ya da aynı gün ikinci kez tohumu `YYYYMMDD` + slot no
    (09→1, 13→2, 21→3) yap (ör. 202612183).
  - Açıklama ve başlık son 7 günde kullanılan kalıpları tekrarlamasın. Örneğin art arda
    "X rings, 1 ornament… before 2027" yazma. Soru, meydan okuma, sayı tahmini ve "bekle" kancası
    gibi farklı açılışlar arasında dönüşümlü kullan.
- **Çift paylaşım yapma.** `vidiq_social_post_list` sonucunda bugünkü slot saatine (±30 dk) zaten
  `scheduled`, `inProgress` veya `completed` durumda bir TikTok ya da YouTube paylaşımı varsa yeni
  video üretme ve gönderme. Bunun yerine "bu slot zaten dolu" diye bildir.
- **Kaldırılan türler:** klavye ASMR'ı ve kum kesme az izlendi; kullanma. Kavanoza kum en fazla
  haftada bir kez kullanılabilir.
- **Bir platform bağlı değilse** onu atla, diğerine gönder ve bildirimde belirt.

## Ajanı başlatma şablonu

```
Sen ASMR hattında <AJAN ADI> ajanısın.
Önce şu talimat dosyasını oku ve ona uy: <skill-yolu>/agents/<dosya>.md
Çalışma klasörü: <run-klasörü>
Girdi dosyaları: <liste>
Kullanıcı tercihleri: <niş, süre, adet, dil>
<varsa: düzeltme talimatları>
İşin bitince çıktıyı belirtilen dosyaya yaz ve bana 3-5 satırlık özet dön.
```

Alt ajanların raporu kullanıcıya görünmez. Önemli bulguları sen aktar.

## Kısmi kullanım

Kullanıcı yalnızca bir parçayı isteyebilir. O zaman yalnızca ilgili ajanı (ve girdisini üreten
önceki ajanları) çalıştır:
- "Hangi ASMR türleri tutuyor?" → Ajan 1
- "Şu videoyu analiz et" → Ajan 2 (verilen linkle)
- "Bu videoya açıklama yaz" → Ajan 5
- "Hazır videoyu yükle" → Ajan 4 → Ajan 5 → onay → Ajan 6

## İlkeler (neden önemli?)

- **Benzer üret, kopyalama.** Örneklerden *formül* çıkarılır: tempo, ses türü, kamera açısı, renk paleti.
  Başkasının videosu, sesi veya karakteri yeniden yüklenmez. Kopya içerik TikTok'ta telif ihlali
  bildirimine ve hesap cezasına yol açar.
- **Yapay zeka etiketi.** TikTok, yapay zeka ile üretilmiş gerçekçi içerikler için "AI-generated"
  etiketi ister. Ajan 6 bu etiketi her zaman açar. Etiketsiz içerik kaldırılabilir.
- **Gizli bilgiler.** API anahtarları prompt'lara, dosyalara veya loglara yazılmaz.
- **Ücretsiz kal.** Kullanıcı ücretli servis istemiyor. Ücretli bir video API'si, kredi satın alımı
  veya CutPro üretimi önerme ve kullanma. Video kodla üretilir.

Kodla üretim için `references/kodla-uretim.md`, oyun ASMR'ı için `references/oyun-asmr.md` dosyasını oku.
