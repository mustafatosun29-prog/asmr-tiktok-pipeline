# Fikir havuzu (açık kaynak projelerden ilham)

Kullanıcı 21 Aralık'ta "bu tarz açık projeler varsa onlardan fikir al, ekle; haftada bir ajan kontrol
etsin" dedi. Kural: **yalnızca mekanik fikri alınır.** Başkalarının kodu, videosu, görseli, müziği,
adı ya da markası kopyalanmaz; şablon bizim kendi Python + numpy + Pillow + ffmpeg kodumuzla yazılır.
Belirli bir oyunun ya da kanalın birebir kopyası yapılmaz.

## Taranan kaynaklar

| Kaynak | Lisans | Son bakış |
|---|---|---|
| github.com/haiderfarooq3/physics-reel (en zengin kaynak, ~50 fikir) | MIT | 2026-12-27 |
| github.com/Steven-ODell/mesmer | belirtilmemiş | 2026-12-21 |
| github.com/maybe-raven/multiply-or-release | MIT / Apache-2.0 | 2026-12-21 |
| github.com/StanislavPetrovV/Python-Galton-Board- | MIT | 2026-12-21 |
| github.com/bluelove0836-netizen/physics-shorts | MIT | 2026-12-24 (yalnızca README) |
| github.com/yurchik228336/zalipalki | MIT | 2026-12-24 (yalnızca README) |
| github.com/ManvirBal08/satisfying-simulations | belirtilmemiş | 2026-12-24 (yalnızca README) |
| github.com/modeusfloaaa/bounce-studio | belirtilmemiş | 2026-12-24 (yalnızca README) |
| github.com/iamrahul25/satisfying-simulations | belirtilmemiş | 2026-12-24 (yalnızca README) |
| github.com/oggynjack/slicez (Blender ile 3B meyve kesme; demo videosu incelendi) | MIT | 2026-12-27 |
| github.com/lachlanspangler/PhysicsSims (fikir listesi ve izlenme araştırması) | belirtilmemiş | 2026-12-27 (belgeler) |
| github.com/prakrbh/simreel | belirtilmemiş | 2026-12-27 (yalnızca README) |
| github.com/bikramadhikari001/engaging-animations | README'de MIT | 2026-12-27 (yalnızca README) |
| github.com/atlasman/pixpop | MIT | 2026-12-27 (yalnızca README) |
| github.com/arqvdl/yt---p | belirtilmemiş | 2026-12-27 (yalnızca dosya listesi) |

Haftalık ajan yeni kaynakları bu tabloya ekler, depolardaki örnek videoları (ör. docs/*.mp4) ffmpeg ile kareye
böler ve inceler (kod çalıştırmaz), durumu "yapıldı" olan fikirleri işaretler.

## Fikirler

Durum: `bekliyor` (henüz yapılmadı), `deneme` (şablon yazıldı, kullanıcı onayı bekliyor),
`rotasyonda` (onaylandı, günlük dönüşte), `elendi`.

| # | Fikir | Kısa tarif | Kanca / sayaç | Durum |
|---|---|---|---|---|
| 1 | Galton tahtası (Plinko) | Yüzlerce top çivilerden sekerek alttaki bölmelere düşer, çan eğrisi oluşur. Çiviler gamda nota çalar. | "Hangi bölme en çok dolacak?" | rotasyonda (`sim_plinko.py`) |
| 2 | Hızlanan top | Uzun kıvrımlı yolda ince çizgiler; top her çizgiyi kırdıkça hızlanır, sonda duvara çarpar. | kırılan çizgi sayısı | bekliyor |
| 3 | Büyüyen top | Dönen çokgen/çemberde top her sekişte büyür, sonunda alanı doldurur. | top çapı % | bekliyor |
| 4 | Bölünen top (çokgende) | Her duvar çarpışmasında top ikiye bölünür, çokgen dolup patlar. | top sayısı | bekliyor (sim_cogalan'a benzer, farkı belirgin olmalı) |
| 5 | Kara delik | Dönen disk kara deliğe spiral çizerek düşer; her yutuşta delik büyür. | yutulan parçacık | bekliyor |
| 6 | Poliritim yaylar | İç içe yaylarda noktalar biraz farklı hızlarda döner; çizgiye her değişte çan çalar, döngü sonunda hizalanır. | hizalanmaya kalan sn | bekliyor |
| 7 | Sarkaç dalgası | Farklı periyotlu sarkaçlar yılan ve örgü desenleri yapıp tekrar hizalanır. | — | bekliyor |
| 8 | Alan savaşı (pong wars) | Toplar yalnızca kendi renginde gezip sınırdaki kareleri çalar. | alan % | elendi (denendi, hep %25'te dengeleniyor) |
| 9 | Çarpıştır ve birleştir | Düşen aynı renkli/ boyutlu toplar birleşip büyür, son formda biter. | en büyük boyut | bekliyor |
| 10 | Çarp ya da sal | Bilyeler parkurdan geçip "x2 / x4 / ateş" bölmelerine düşer; her bilyenin taretini besler, taretler kare savaşı yapar. | kazanan taret | bekliyor (karmaşık) |
| 11 | Pres ve üçleme | Dairesel odada plakalar kapanır; sıkışan her top yeni renkte üç top olur, oda patlar. | top sayısı | bekliyor |
| 12 | Labirent sel | İki renkli su aynı labirenti doldurur; önünü kapatan renk ötekini durdurur. | "hangi renk daha çok doldurur?", canlı % | rotasyonda (`sim_labirent.py`) |
| 13 | Son bayrak kalır | Çok sayıda bayrak topu daralan, dönen boşluklu halkada; dışarı düşen elenir, son kalan kazanır. | kalan ülke sayısı | bekliyor (öncelikli) |
| 14 | Taşana kadar çoğalma | Pres/çene her kapandığında toplar katlanır, kap taşınca biter. İlk katlanma ilk saniyede olmalı. | dev top sayacı | rotasyonda (`sim_katlama.py`, 15 ile birleşti) |
| 15 | Toplar yazı oluyor | Yağan toplar yerleşip bir sayı ya da şekil oluşturur | kalan top | rotasyonda (`sim_katlama.py`, 14 ile birleşti) |
| 16 | Domino zinciri | Tek dokunuşla uzayan, kıvrımlı zincir; sonda büyük taş. | devrilen taş | bekliyor |
| 17 | Bölünen kutular | Top her sekişte büyür, kutusunu doldurunca kutu dörde bölünür; bizim yorumumuz: dört renk dört köşede yarışır. | 1 → 1.024 top, canlı % | rotasyonda (`sim_kutular.py`) |
| 18 | Kesim sayısı | Bir şekil birkaç yavaş kesimden sonra çok hızlı kesilir, bir an durur, binlerce küpe dağılır. | "39 kesim = kaç parça?" | rotasyonda (`sim_kesim.py`) |
| 19 | Cam dayanır mı | Toplar cam zemine yağar, ağırlık sayacı artar, çatlaklar yayılır, cam kırılır. | "kaç top camı kırar?" | rotasyonda (`sim_cam.py`) |
| 20 | Kum saati | Binlerce top dar boğazdan akar; boşalınca saat döner, video başa sorunsuz bağlanır. | kalan top | bekliyor |
| 21 | Patlamış mısır | Taneler ısınıp önce tek tek, sonra hep birden patlar ve tencereden taşar. | patlayan tane | bekliyor |

Görsel dersler (physics-reel demo videosundan): iki satırlı kanca ve renkli ikinci satır, tek ve çok büyük canlı
sayaç, parlama (glow), belirgin bir doruk anı.

## Yeni şablon eklerken

1. Fikri kendi kodunla `scripts/sim_<ad>.py` olarak yaz; CLI diğer şablonlarla aynı olsun
   (`<cikti.mp4> --tohum --tema normal|yilbasi --final-yazi`).
2. 9:16, 30 fps, 20–60 sn; ilk 2 sn'de hareket; sonda net bir final ekranı; ses olaylardan sentezlenir.
3. En az 2 tohumla üret, `scripts/qc_kareler.sh` ile sıkı QC yap.
4. Onayı kullanıcı değil bir ajan verir (kullanıcı 21 Aralık'ta "onay vermeme gerek yok, bir ajan benim yerime
   onay versin" dedi). Şablonu yazan ajan değil, **bağımsız bir inceleme alt ajanı** karar verir: QC karelerini
   ve agents/4-kalite-kontrol.md ölçütlerini kullanır, puan ≥ 8 ve hata maddesi yoksa ONAY, yoksa RET.
   Ek ölçütler: mevcut şablonlardan görünür biçimde farklı mı, ilk 2 sn'de dikkat çekiyor mu, sonuç tahmin
   edilemez mi, başkasının birebir kopyası değil mi.
5. ONAY: SKILL.md'deki listenin sonuna ekle, ornek-stil.md'ye kısa bölüm yaz, durumu `rotasyonda` yap.
   Günlük görevler skill'i depodan indirdiği için başka bir şey güncellemek gerekmez. RET: durumu `elendi`
   yap ve nedenini yaz. Kullanıcıya ne yapıldığını bildir; video yine de ilk kez günlük dönüşte paylaşılır.
