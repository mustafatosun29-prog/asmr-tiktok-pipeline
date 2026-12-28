# Kullanıcının Stil Örnekleri (öncelikli)

Kullanıcı beğendiği tarzı iki örnek videoyla gösterdi. Bu dosya o videodan çıkarıldı ve trend
araştırmasının **önüne geçer**. Yeni sahne yazarken bu kurallara uy.

## Örnek videonun özeti
X (Twitter) paylaşımının ekran kaydı. Video yaklaşık 1:40 uzunluğunda, sayaç etiketi "BOLINHAS"
(Portekizce "toplar"), 2,3 bin beğeni almış.
- Simsiyah zemin, ortada **ince beyaz bir çember** (çizgi kalınlığı yaklaşık 2–3 px).
- Çemberin içinde **minicik renkli toplar** var (çapı yaklaşık 10–12 px; sarı, yeşil, turuncu, mavi,
  beyaz, kırmızı). Toplar iz bırakmaz. Yerçekimi var ve toplar hep yükseğe zıplar, enerji kaybetmez.
- Çemberin kenarında **gri, kalın bir yay** dolaşır, gelip gider ve boyu değişir.
- Çemberin üstünde küçük harfli bir etiket ve altında **büyük bir sayaç** var. Toplar **çoğaldıkça**
  sayaç artar: 1 → 2 → 3 → 5 → 8 → … Videoyu sürükleyen şey bu büyüme.
- **Ses:** müzik yok. Her çarpmada kısa ve keskin bir **tık** sesi var. Toplar çoğaldıkça tıklar
  sıklaşır ve tık yağmuruna döner. Ses seviyesi yaklaşık -20 LUFS.
- **Minimalizm:** parıltı, iz, arka plan süsü veya yazı efekti yok. Bütün dikkat sayıda ve seste.

## Kullanıcının seçtiği mekanik: İÇ İÇE HALKALAR (varsayılan)
Kullanıcı deneme videolarını gördü ve mekanik olarak **iç içe dönen halkaları** seçti:
- Ortada tek bir top var. Etrafında boşluklu, farklı hız ve yönde dönen **30 ince halka** var.
- Bir top halkanın boşluğundan çıkınca o halka parçalanıp dökülür, 2 yeni top doğar, sayaç artar
  ve cam gibi bir akor çalar. Altta "kalan halka / toplam" göstergesi var.
- **Final:** son halka kırılınca bütün toplar serbest kalıp ekrandan dökülür. İsteğe bağlı olarak
  ortada final yazısı belirir (yılbaşında "2027").
- Şablon: `scripts/sim_halkalar.py`. Video, son halka kırılınca kendiliğinden biter (genelde 50–65 sn).

## Slotlara göre şablon (rotasyon)
Slotlar sabit şablona bağlı değildir. Şablonu `scripts/sablon_sec.py` seçer (bkz. SKILL.md); dün ya da
bugün paylaşılan şablon tekrar kullanılmaz.
Halkalar çift günlerde enerjik, tek günlerde `--sakin` olur.

## Bayrak savaşı (kullanıcı 18–19 Aralık'ta istedi)
- Şablon: `scripts/sim_renk_savasi.py <cikti.mp4> --bayrak --tohum <tarih> [--ulkeler TR,BR,US,JP]
  [--tema yilbasi] [--final-yazi 2027] [--dil en|tr]`. Bayrak görselleri `assets/bayraklar/` (flag-icons, MIT).
- Her ülke 3 topla başlar; top duvara çarptıkça +1 çoğalır; farklı ülkeden toplar çarpışınca biri
  diğerinin ülkesine geçer; sayısı sıfıra inen ülke "OUT" olur, tek ülke kalınca "X WINS!".
  Varsayılan tempo (kullanıcı "biraz daha yavaş" istedi): `--hiz 380 --donusum 0.05`; değiştirme. Video 34–45 sn.
- Ülkeler: `--ulkeler` verilmezse rastgele 4 ülke seçilir. Türkiye'yi her 2 bayrak videosundan birine koy
  (ör. `--ulkeler TR,` + 3 farklı renkli ülke). Renkler çok yakınsa script hata
  verir; o zaman başka ülke seç (çalışan örnekler: TR,BR,US,JP ya da TR,DE,AR,MX). Kazanan simülasyonla belirlenir; sonucu elle seçme.
- Açıklama fikri: "Hangi ülkeyi tutuyorsun? Yorumlara yaz", "Bayrağın kazanırsa beğen".

## Tuğla kırma (3. örnek, kullanıcı 18 Aralık'ta onayladı)
- Kullanıcının örneği: piksel tuğla duvarın içinde kıvrılan çelik çerçeveli bir labirent, altta otomatik
  raket, sarı tuğlalardan düşen "+3", "x3" ve raketi genişleten "<->" kapsülleri, yüzlerce topa
  çoğalan toplar, sonda "YOU WIN!" ve 3 yıldız. Yazı yok, yalnızca ses ve hareket.
- Şablon: `scripts/sim_tugla.py <cikti.mp4> --tohum <tarih> [--tema yilbasi] [--final-yazi 2027]
  [--max-sure 75] [--artis 4] [--guc 44] [--sans 0.05]`. Labirent her tohumda farklıdır.
- Tempo: kullanıcı "biraz daha yavaş" istedi. Varsayılan `--artis 4` ile video 30–36 sn sürer; bunu
  değiştirme (3 ile 5 arasında oynatılabilir). Bu tür için 45–90 sn kuralı geçerli değildir.
- Açılışta 3 top doğrudan labirentin ilk koridorunda başlar; son %2 tuğla ~1 sn içinde sırayla patlar.
- QC: ilk 5 sn'de toplar koridorda ilerliyor mu, ortada 3 sn'den uzun "boş" an var mı, final ekranı
  tam mı (YOU WIN + 3 yıldız + final yazısı) kontrol et.
- Açıklama fikri: "Kaç topla bitecek? Tahmin et", "Labirent mi kazanır top mu?" gibi; son 7 günü tekrarlama.

## Veriye göre öncelik (17 Aralık 2026 analizi)
- YouTube: top sıralama videoları ortalama ~1.900 izlenme ve %86–127 izlenme oranı aldı; en iyisi
  oydu. Kavanoza kum ~1.230, klavye ~1.180 (izlenme oranı düşük), kum kesme ~880 (en zayıf).
- TikTok: halka videoları en iyi sonucu aldı (1.447 ve 1.195). Renk yarışı ilk iki gün 65–84 izlenme
  aldı; henüz erken, gün aşırı denenmeye devam ediyor.
- Kısa ve döngüye giren videolar YouTube'da tekrar izleniyor (%100 üstü izlenme oranı). Top sıralama
  bu yüzden 20–40 sn tutulur.
- İnteraktif kullanımda kullanıcı hangisini isterse onu kullan. Belirtmezse halkalarla başla.

## Halkalar için kurallar
1. **Hazır şablon:** `scripts/sim_halkalar.py` (varsayılan). Parametreler: `--tohum` (her gün
   farklı; tarih kullan, ör. 20261216), `--halka`, `--bosluk`, `--dogum`, `--etiket`,
   `--tema normal|yilbasi`, `--final-yazi`, `--sakin` (akşam slotu için). Eski çoğalan toplar
   şablonu (`scripts/sim_cogalan.py`) yalnızca ara sıra çeşitlilik için kullanılabilir.
2. **Varyasyon üret, aynısını basma.** Halka mekaniği sabit kalır; her gün küçük şeyleri değiştir:
   halka sayısı (24–36), boşluk genişliği, dönüş hızları, top renkleri, halka renkleri (ör. gökkuşağı
   geçişi), çember yerine altıgen halkalar, final yazısı. `--bosluk` ve `--halka` değerlerini, video
   45–90 sn sürecek şekilde ayarla. Script sonunda süreyi yazar; aralık dışındaysa ayarı değiştirip
   yeniden üret. Görsel dil
   (siyah zemin, ince çizgi, minik toplar, büyük sayaç, tık sesi) aynı kalsın.
3. **Süre:** örnek uzun bir video. **45–90 sn** hedefle; 10–30 sn sınırı bu tarz için geçerli değil.
   Video kısa tutulmak zorunda değil, çünkü sayaç büyüdükçe izleyici sonunu görmek ister.
4. **Etiket:** Portekizce "BOLINHAS" yazısını kopyalama. "TOPLAR", "BALLS" veya temaya uygun bir
   kelime kullan (yılbaşında ör. "SÜSLER", "KAR TANELERİ").
5. **Yılbaşı döneminde:** `--tema yilbasi` kullan. Sadece renkler (altın, kırmızı, yeşil, beyaz) ve
   hafif yağan kar değişir; minimal stil korunur. `references/yilbasi.md` dosyasındaki fikirleri bu
   tarza uyarla. Örneğin süs topları çoğalsın, kar taneleri çoğalsın, finalde "2027" yazsın.
6. **Kopya yok:** Örnekteki hesap adı, profil, arayüz ve "BOLINHAS" yazısı kullanılmaz. Yalnızca
   genel tarz ve mekanik alınır.

## 2. örnek: RENK YARIŞI ("hangi renk kazanır?")
X paylaşımının ekran kaydı (6 sn'lik kesit, sessiz). Kuşbakışı bir labirent yarışı:
- Koyu gri çerçeve içinde açık gri pist. Bir köşede **dama desenli bitiş** var. Bitişe giden üst
  koridoru alttaki salondan **koyu bir kapı** ayırıyor.
- Ortada dar dikey **şeritler** ve aralarında kalın duvarlar var. Şerit ağızlarında **yeşil tuğla
  bloklar** var. Renkli **kareler** (mavi, kırmızı, sarı, yeşil) izlerini bırakarak seker, tuğlalara
  çarpıp şeritlerden yukarı tırmanır.
- Videoyu sürükleyen şey: "hangi renk önce bitişe ulaşacak?" merakı.

Uygulama: `scripts/sim_yaris.py <cikti.mp4> --tohum <tarih> [--sure 60] [--renk 4] [--dil en|tr]
[--baslik "..."] [--tema normal|yilbasi] [--final-yazi 2027]`.
- Yarış ilk karede başlar (geri sayım yok; `--geri-sayim 3` ile eklenebilir). Kareler sabit hızla seker. Tuğlanın üstünde kalan **can** yazar; her
  vuruşta can azalır, çatlak çizilir, sonunda tuğla parçalanır.
- Kapı, `--sure` değerinin %55–75'i kadar zaman geçince 5 sn'de geri çekilir. Bitişe ilk değen
  renk kazanır: büyük "BLUE WINS!" yazısı çıkar ve konfeti patlar. Video kazanandan 4 sn sonra biter.
- Altta her rengin tuğla vuruş sayısı görünür.
- Ses tamamen sentezlenir (örnek sessizdi): bip, tık, tok vuruş, çatırtı + çan, kapı tonu, arpej.
- Düzen tohuma göre değişir: 4–6 şerit, bitiş solda veya sağda, tuğla canları, kapı zamanı. Her gün
  farklı `--tohum` kullan. Varyasyon için `--renk` (2–5), `--dil` ve `--baslik` değerlerini değiştir.
- `--sure 60` genelde 48–56 sn, `--sure 70` yaklaşık 65 sn verir; 45–90 sn aralığında tut.
- Yılbaşında `--tema yilbasi --final-yazi 2027` kullan: lacivert duvarlar, hediye kutusu tuğlalar,
  altın bitiş, kar.
- **Kopya yok:** örnekteki hesap adı, profil, X arayüzü ve birebir labirent çizimi kullanılmaz.
  Düzen her tohumda farklı üretilir.
- Kalite kontrolde bu tarzın ölçütü: açık pist, okunur tuğla canları, net kazanan yazısı, ses var.
  Siyah zemin veya ince çember şartı bu tarzda aranmaz.
- Açıklama için öneri: izleyiciye "Which color are you rooting for? 👇" diye sor, yorumu tetikler.

## 3. tür: TOP SIRALAMA (YouTube'un en iyisi)
`scripts/sim_top_siralama.py <cikti.mp4> --tohum <tarih> [--renk 6-9] [--hiz 0.8-1.3]
[--baslik "..."] [--tema normal|yilbasi] [--final-yazi 2027]`.
- Koyu degrade zemin, ince cam tüpler, parlak toplar. Çözücü bulmacayı çözer; toplar kavis çizip
  doğru tüpe düşer. Her düşüşte cam "tink", tüp tamamlanınca akor ve kıvılcım, sonda final arpeji.
- Üstte büyük hamle sayacı var, sonda "SORTED!" ya da final yazısı çıkar.
- Süre: `--renk 6` yaklaşık 21 sn, `--renk 7-8` yaklaşık 28 sn. 20–40 sn aralığında tut.
- Her gün `--renk` ve `--hiz` değerini değiştir. Başlığı da değiştir: "SORT THE BALLS",
  "CAN YOU SOLVE IT?", "SATISFYING SORT" gibi. Yılbaşında `--tema yilbasi` ile "SORT THE ORNAMENTS"
  yazar.
- Bu tür için 45–90 sn kuralı geçerli değildir.

## Galton tahtası (21 Aralık'ta eklendi)
- Şablon: `scripts/sim_plinko.py <cikti.mp4> --tohum <tarih> [--tema yilbasi] [--final-yazi 2027] [--dil en|tr]`.
- 700 top çivilerden seker, 15 bölmede çan eğrisi oluşur, en dolu bölme kazanır. Video ~32 sn.
- Varsayılan değerleri değiştirme. Açıklamada izleyiciye hangi bölmeyi tuttuğunu sor.

## Labirent yarışı (24 Aralık'ta eklendi)
- Şablon: `scripts/sim_labirent.py <cikti.mp4> --tohum <tarih> [--tema yilbasi] [--final-yazi 2027] [--dil en|tr]`.
- İki renkli su aynı labirenti doldurur, daha çok yer kaplayan renk kazanır. Yılbaşında çam ağacı, diğer günlerde
  tohuma göre kalp, daire ya da elmas. Süre ~23 sn; `--sure` değerini değiştirme.
- Kazananı elle seçme; açıklamada kazananı yazma, hangi rengi tuttuğunu sor. Açıklamada "maze" kelimesi geçsin
  ki ertesi gün şablon tanınsın ("color race" yazma, o Renk yarışı'dır).

## Katlanan toplar (25 Aralık'ta eklendi)
- Şablon: `scripts/sim_katlama.py <cikti.mp4> --tohum <tarih> [--tema yilbasi] [--resim oto] [--dil en|tr]`.
- Tek top her vuruşta ikiye bölünür (1 → 4.096) ve toplar yerine oturunca gizli bir resim çıkar. Süre ~22 sn, 60 kare/sn.
- Normal resimler: gunbatimi, gezegen, kalp, kedi, karpuz, roket, cicek, mantar. Yılbaşı: agac, kardanadam, hediye.
  Son 30 günün paylaşımlarında çıkan resmi tekrar kullanma; gerekirse `--resim` ile başka birini seç.
- `--final-yazi` verme: cevap (resmin adı) zaten yazılır.
- Üretim 4 çekirdekte ~1,5 dk sürer; komutu 10 dk zaman sınırıyla çalıştır. numba yoksa script kendisi kurar (ücretsiz).
- Açıklamada sayı ve tahmin sorusu olsun ("1 ball → 4,096. What's the hidden picture?"), **cevabı yazma**.
  "doubles" ya da "hidden picture" geçsin ki ertesi gün şablon tanınsın.

## Bölünen kutular (27 Aralık'ta eklendi)
- Şablon: `scripts/sim_kutular.py <cikti.mp4> --tohum <tarih> [--tema yilbasi] [--dil en|tr]`. Süre ~27 sn, 60 kare/sn.
- Top her sekişte büyür; kutusunu doldurunca kutu dörde bölünür (1 → 1.024 top). İlk bölünmeden sonra dört köşe dört
  renkle yarışır, 256 küçük kutusunu ilk dolduran renk kazanır. Renkler ve kazanan tohumdan gelir, elle seçme.
- Script sonucu erken belli olan yarışı kendisi eler. Çıktıdaki kazananı açıklamaya **yazma**.
- `--final-yazi` finalde yalnızca kazananın üstündeki küçük satırı değiştirir.
- Üretim 4 çekirdekte ~1,5 dk sürer; komutu 10 dk zaman sınırıyla çalıştır. numba yoksa ücretsiz kurulur.
- Açıklamada sayı ve tahmin sorusu olsun ("1 ball splits into 1,024. Which corner fills up first?"). "splits" ya da
  "corner" geçsin ki ertesi gün şablon tanınsın.

## Kesim sayısı (27 Aralık'ta eklendi)
- Şablon: `scripts/sim_kesim.py <cikti.mp4> --tohum <tarih> [--tema yilbasi] [--sekil oto|karpuz|gezegen|seker|kivi|ejder|portakal] [--dil en|tr]`.
  Yılbaşı temasında şekiller `sus` ve `naneli`. Süre ~22-24 sn, 60 kare/sn.
- Şekil üç yavaş kesimle bölünür (2, 4, 8 parça), sonra kesimler hızlanır, bir an durur ve gerçek fizikle küplere dökülür.
  Sayaç gerçek parçayı sayar; kırıntılar dökülürken silinir ve sayılmaz.
- Son 30 günde paylaşılan şekli tekrar etme: açıklamalara bak, `--sekil` ile farklı birini seç. Açıklamada şeklin adı geçsin.
- Script dökülmeyi kendi denetler ve gerekirse 8 kez yeniden çözer. Çıktı satırında "desteksiz" ya da "zıplayan" 0 değilse başka
  tohumla yeniden üret.
- Final karesinde tepedeki parçalara bak: ucunun üstünde duran varsa başka tohum dene. Karpuz, kivi, portakal, şeker ve naneli
  videoları ilk çıktıklarında kesimler, renkler ve final ayrıca dikkatle incelenmeli (onay gezegen, süs ve ejder videolarıyla verildi).
- Üretim 4 çekirdekte ~4-5 dk sürer; komutu 10 dk zaman sınırıyla ya da arka planda çalıştır. numba yoksa ücretsiz kurulur.
- Sonucu açıklamaya **yazma**, tahmin iste ("38 cuts through a watermelon. How many pieces?"). "cuts" ya da "pieces" geçsin ki
  ertesi gün şablon tanınsın.

## Cam dayanır mı (28 Aralık'ta eklendi)
- Şablon: `scripts/sim_cam.py <cikti.mp4> --tohum <tarih> [--tema yilbasi] [--dil en|tr]`. Süre ~21 sn, 60 kare/sn.
- Toplar cam tabana yağar; cam esner, kızarır, çatlar. Ortada yanıltıcı bir duraklama olur, sonda "ONE MORE..." yazar ve son
  top camı ortadan kırar. Kıran sayı (380-560) ve renkler tohumdan gelir, elle seçme.
- Finaldeki sayıyı açıklamaya **yazma**, tahmin iste ("How many balls until the glass breaks?"). "glass" geçsin ki ertesi gün
  şablon tanınsın.
- Üretim 4 çekirdekte ~2-3 dk sürer; komutu 10 dk zaman sınırıyla çalıştır. numba yoksa ücretsiz kurulur.
