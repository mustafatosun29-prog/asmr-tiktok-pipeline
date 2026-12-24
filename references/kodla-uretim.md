# Kodla Video Üretimi (ücretsiz)

Kullanıcı ücretli API istemiyor. Videolar bu ortamda Python (numpy, Pillow) ve ffmpeg ile üretilir.
API, anahtar veya kredi gerekmez. TikTok'taki "satisfying simulation" videoları da böyle yapılır.

## Hazır şablonlar
`scripts/sim_halkalar.py`: **kullanıcının seçtiği mekanik, varsayılan** (bkz. `ornek-stil.md`). İç içe dönen
halkalar kırılır, toplar çoğalır, sayaç artar ve finalde toplar serbest kalır.
`scripts/sim_top_siralama.py`: **top sıralama** (YouTube'da en iyi tür; öğlen slotunun varsayılanı).

`scripts/sim_yaris.py`: **renk yarışı** (2. örnek; oyun slotunun varsayılanı). Kareler tuğla kırıp şeritlerden
geçer, kapı açılınca bitişe ilk değen kazanır (bkz. `ornek-stil.md`).

`scripts/sim_tugla.py`: **tuğla kırma** (3. örnek; akşam slotunda 3 günde bir). Labirent, otomatik raket, güçlendirmeler, çoğalan toplar, YOU WIN finali.

`scripts/sim_renk_savasi.py --bayrak`: **bayrak savaşı** (ülke bayraklı toplar; duvarda çoğalır, çarpışmada ülke değiştirir). `--bayrak` olmadan renkli toplarla "which color survives".

`scripts/sim_cogalan.py`: aynı minimal tarzda, yaya değince bölünen toplar (çeşitlilik için).

`scripts/sim_bounce.py <cikti.mp4> --sure 12 --tohum <sayı>`: Çember içinde zıplayan top. Top her
çarpmada büyür, rengi değişir ve pentatonik bir nota çalar. Bu script'i **başlangıç noktası** olarak kullan.
Her gün aynı videoyu basmak yerine yeni bir sahne yaz.

## Yeni sahne yazma (her gün yapılması beklenen)
`02_analiz.json` dosyasındaki formüle uygun yeni bir script yaz: `03_video/sahne.py`.
`sim_bounce.py` dosyasındaki iskeleti kopyala. Bu iskelet şunları yapar: 540x960 boyutunda çizer, 2x
büyütür, ham kareleri ffmpeg'e aktarır, olaylardan sesi sentezler ve -14 LUFS'a normalize eder.

Oyun ASMR'ı sahne fikirleri:
- **Top sıralama:** renkli toplar tüpler arasında tek tek yer değiştirir ve sonunda renkler ayrışır. Her toplamada "tık" sesi çalar.
- **Dönen boşluklu halkalar:** top içteki halkadaki boşluktan dışarı kaçar, her kaçışta halka patlar ve akor çalar.
- **Domino veya bilye yolu:** zincirleme hareket olur, her çarpmada yükselen bir nota çalar.
- **Piksel boyama:** gizli bir desen hücre hücre dolar, her hücrede yumuşak "pop" sesi çalar.
- ~~Klavye ASMR~~ (az izlendi, kullanma): üstten görülen bir klavyede tuşlar ritmik biçimde basılır. Ses, kısa filtrelenmiş gürültüyle sentezlenen "thock" sesidir.

Klasik slot için stilize fikirler (gerçekçi slime veya sabun kodla yapılamaz):
- ~~Kum/blok kesme~~ (az izlendi, kullanma): Ses: kısa gürültü + düşük geçiren filtre ile "kesme" sesi.
- Kum veya parçacık dökülmesi ve yığılması. Ses: yumuşak beyaz gürültü dokusu.
- Renk karışımı veya mürekkep yayılması. Ses: sakin, yavaş tonlar.

Ses kuralları: müzik değil ASMR dokusu üret. Sesler yumuşak, tok ve tekrar eden olsun. Ani ve
yüksek sesler kullanma. Her görsel olay bir sesle eşleşsin; tatmin hissini bu eşleşme yaratır.
Sesi asla internetten indirme. Hepsini numpy ile sentezle, böylece telif riski olmaz.

Görsel kurallar: koyu sade arka plan, doygun renkler ve akıcı 30 fps hareket kullan. Video ilk
saniyede hareketle başlasın. Son 2 saniyede bir "doruk" anı olsun (patlama, tamamlanma).
Var olan bir oyunun adı, karakteri veya görünümü kullanılmaz (bkz. `oyun-asmr.md`).

Hız: 4 çekirdekte 12 saniyelik bir video yaklaşık 6 saniyede üretilir. Script hata verirse düzelt ve tekrar çalıştır.

## sim_plinko.py (rotasyonda)
Galton tahtası: 700 top üçgen çivi dizisinden seker, 15 bölmede çan eğrisi oluşur; "WHICH BIN WINS?".
`sim_plinko.py <out> [--tohum] [--tema normal|yilbasi] [--final-yazi] [--top 700] [--sira 14] [--dil en|tr]`.
Süre ~32 sn. Huni tohuma göre kayar, kazanan bölme 7-9 arasında değişir. Kullanıcı onaylamadan günlük dönüşe ekleme.
Yeni fikirler için references/fikir-havuzu.md.

## sim_labirent.py (rotasyonda)

İki renkli su labirent yarışı. Ayrıntı: references/ornek-stil.md, "Labirent yarışı".

## 24 Aralık düzeltmeleri (tuğla ve bayrak)

- `sim_tugla.py`: ses yaklaşık -16 LUFS; sayaç ve tohuma göre değişen başlık üstte, toplar oraya giremez; kapsüller
  kenardan kesilmez ve üst üste düşmez.
- `sim_renk_savasi.py`: toplar yalnızca boş yere doğar, iç içe geçmez, yapışıp kaymaz. 14. sn'den sonra savaş
  kızışır; 60 tohumda video 27-42 sn sürdü. Benzer renkli ülkeler birlikte seçilmez. Kendi kopyanda ayrıca düzeltme yapma.
