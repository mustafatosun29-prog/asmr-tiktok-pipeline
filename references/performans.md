# Performans ayarı (haftalık ajan günceller)

Kullanıcı 21 Aralık'ta "farklı farklı izlenme verilerine göre takılsın" dedi. Haftalık fikir ajanı her pazar
son 14 günün paylaşımlarının izlenme verisine bakar ve bu dosyayı günceller. Günlük görevler şablonu seçmeden
önce bu dosyayı okur ve SKILL.md'deki listeyi buna göre düzenler.

## Kurallar (ajan için)
- **Birinci kaynak Metricool** (ücretsiz plan, kredi harcamaz; 25 Aralık'ta bağlandı). getBrandSettings ile marka
  kimliğini al, getAnalyticsDataByMetrics ile son 14 günü çek (her ağ ayrı çağrı):
  - YouTube: YTVV02 tarih, YTVV17 başlık, YTVV06 izlenme, YTVV08 ortalama izlenme süresi, YTVV09 beğeni, YTVV12 paylaşım.
  - TikTok: TKPO02 tarih, TKPO05 açıklama, TKPO06 süre, TKPO07 izlenme, TKPO08 beğeni, TKPO13 sonuna kadar izleyen %,
    TKPO15 ortalama izleme süresi (son ikisi kişisel hesapta boş gelebilir).
  - Boş ya da 0 satır "izlenme yok" demek değildir; veri henüz gelmemiştir. O zaman aşağıdaki vidIQ yoluna geç.
  - Metricool yalnızca okumak içindir: oradan paylaşım yapma, plan yükseltme ya da deneme başlatma.
- Yedek veri: vidIQ'nun ücretsiz araçları (vidiq_social_post_list vb.). vidIQ kredisi harcayan analiz araçları da
  kullanılabilir, ama yalnızca şu koşullarda (kullanıcı 21 Aralık'ta: "günlük 3 video, 2 platform, toplam 6
  paylaşım sorunsuz yüklendikten sonra harcanan kredinin sorunu yok, ücretsiz olduğu sürece"):
  1. O günün 3 slotunun TikTok + YouTube paylaşımlarının hepsi (6) `completed` ya da kendi saatine `scheduled`.
     Biri eksik ya da hatalıysa kredi harcama.
  2. Yalnızca hesaptaki ücretsiz kredi kullanılır; kredi ya da paket SATIN ALINMAZ, ödeme bağlantısı açılmaz.
  3. Ertesi günün 3 paylaşımına yetecek krediyi bırak (vidiq_balance ile kontrol et).
  Veri yine yoksa bu dosyayı değiştirme ve nedenini bildir.
- Her şablonun son 14 gündeki ortalama izlenmesini (TikTok + YouTube) hesapla; en az 2 paylaşımı olmayan
  şablonu değerlendirme.
- **Öne çıkan:** ortalaması en yüksek en fazla 2 şablon. Günlük listede iki kez yer alır (daha sık çıkar).
- **Dinlenen:** ortalaması genel ortalamanın yarısından düşük en fazla 1 şablon. Bir hafta listeden çıkar.
  Aynı şablon üst üste iki hafta dinlendirilmez. Aktif listede her zaman en az 5 farklı şablon kalır.
- Yeni eklenen şablon ilk 2 haftasında dinlendirilmez.

## Bu haftanın ayarı
Güncelleme: 2026-12-24 (kullanıcı izlenmelerin düştüğünü söyledi; ara ayar yapıldı)

Öne çıkan: İç içe halkalar
Dinlenen: —

## Geçmiş
| Hafta | Öne çıkan | Dinlenen | Not |
|---|---|---|---|
| 24 Aralık (ara) | İç içe halkalar | — | aşağıdaki veri |

## 24 Aralık verisi
- YouTube ortanca izlenme: 8-15 Aralık 1263, 16-21 Aralık 1056, 22-23 Aralık 578 (son günler henüz tam olgunlaşmadı).
- TikTok ortanca izlenme: 9-15 Aralık 68, 16-19 Aralık 97, 20-24 Aralık 98. Düşen ortanca değil, tek tük büyük
  çıkışlar: 1000'i geçen üç video 16 ve 18 Aralık'ta (iki halka videosu 1455 ve 1203, "2 top → 400 top" 1052).
- Ortak yön: üçünde de toplar gözle görünür biçimde çoğalıyor ve başlıkta sayı var. Yeni fikirlerde bunu dene.
- 22-23 Aralık'ta YouTube'da zayıf kalanlar bayrak (245), Galton'un ikinci videosu (340) ve tuğla (412). Örnek
  sayısı az ve şablonlar yeni olduğu için dinlendirilmedi; 27 Aralık'ta yeniden bak.
- 15-19 sn'lik eski videolar YouTube'da 22 sn ve üzerinden biraz iyiydi, ama dönem de farklıydı: kesin sonuç değil.
