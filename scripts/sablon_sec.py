#!/usr/bin/env python3
"""Günün slotu için şablon seçer; art arda günlerde ve aynı gün içinde tekrarı önler.

  sablon_sec.py --slot 0|1|2 [--bugun "tuğla kırma,..."] [--dun "bayrak savaşı,..."] [--tarih YYYY-MM-DD]

Liste SKILL.md'deki numaralı "Şablon listesi"nden, haftalık ayar references/performans.md'den okunur.
--bugun / --dun: bugün ve dün paylaşılmış şablonların adları (virgülle; paylaşım listesinden).
"""
import argparse, datetime as dt, os, re, sys

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ap = argparse.ArgumentParser()
ap.add_argument("--slot", type=int, choices=[0, 1, 2], required=True)
ap.add_argument("--bugun", default="")
ap.add_argument("--dun", default="")
ap.add_argument("--tarih", default="")
a = ap.parse_args()

def sade(s):
    return s.strip().replace("İ", "i").replace("I", "ı").lower()

def adlar(s):
    return [sade(x) for x in s.split(",") if x.strip(" —-")]

skill = open(os.path.join(KOK, "SKILL.md"), encoding="utf-8").read()
bolum = skill[skill.index("Şablon listesi (sıra önemli)"):]
bolum = bolum[:bolum.index("Liste büyüyebilir")]
liste = [(ad, k) for ad, k in re.findall(r"^\d+\. \*\*(.+?)\*\* `(.+?)`", bolum, re.M)
         if os.path.exists(os.path.join(KOK, k.split()[0]))]
bilinen = {sade(ad) for ad, _ in liste}

one, dinlenen = [], []
p = os.path.join(KOK, "references", "performans.md")
if os.path.exists(p):
    m = open(p, encoding="utf-8").read()
    for et, hedef in (("Öne çıkan", one), ("Dinlenen", dinlenen)):
        r = re.search(rf"^{et}:(.*)$", m, re.M)
        hedef += adlar(r.group(1)) if r else []
bugun, dun = adlar(a.bugun), adlar(a.dun)
for ad in one + dinlenen + bugun + dun:
    if ad not in bilinen:
        sys.exit(f"Bilinmeyen şablon adı: {ad!r}. Geçerli adlar: {', '.join(x for x, _ in liste)}")

aktif = [x for x in liste if sade(x[0]) not in dinlenen]
aktif += [x for x in aktif if sade(x[0]) in one]
N = len(aktif)
gun = dt.date.fromisoformat(a.tarih) if a.tarih else dt.datetime.now(dt.timezone(dt.timedelta(hours=3))).date()
n = gun.toordinal()
# Her gün listede 3 ilerler (N >= 6 iken ardışık günler çakışmaz); slotların sırası 2 günde bir kayar.
i = (3 * n + 2 + (a.slot + n // 2) % 3) % N
sira = [aktif[(i + k) % N] for k in range(N)]
uygun = [x for x in sira if sade(x[0]) not in bugun]
secim = next((x for x in uygun if sade(x[0]) not in dun), uygun[0] if uygun else sira[0])
print(f"şablon: {secim[0]}\nscript: {secim[1]}\nyılın günü: {gun.timetuple().tm_yday}")
if secim != sira[0]:
    print(f"not: dönüş sırası {sira[0][0]} idi; bugün ya da dün paylaşıldığı için geçildi")
