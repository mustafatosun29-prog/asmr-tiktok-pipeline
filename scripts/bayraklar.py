"""Ülke bayrakları. Önce assets/bayraklar/<KOD>.png kullanılır (flag-icons setinden indirilmiş,
MIT lisanslı, 1:1 kare); dosya yoksa bayrak Pillow ile basitçe çizilir.

bayrak_ciz(kod, boyut) -> RGBA kare görsel.
ULKELER[kod] = (boya rengi, renk grubu, İngilizce ad, Türkçe ad)
Renk grubu, aynı videoda birbirine benzeyen boya renklerinin seçilmemesi içindir.
"""
import math
from PIL import Image, ImageDraw

ULKELER = {
    "TR": ((220, 30, 45), "kirmizi", "TÜRKİYE", "TÜRKİYE"),
    "DE": ((240, 190, 20), "sari", "GERMANY", "ALMANYA"),
    "FR": ((40, 90, 190), "mavi", "FRANCE", "FRANSA"),
    "IT": ((30, 150, 75), "yesil", "ITALY", "İTALYA"),
    "JP": ((225, 225, 232), "beyaz", "JAPAN", "JAPONYA"),
    "BR": ((40, 170, 70), "yesil", "BRAZIL", "BREZİLYA"),
    "AR": ((110, 175, 230), "acikmavi", "ARGENTINA", "ARJANTİN"),
    "NL": ((245, 120, 20), "turuncu", "NETHERLANDS", "HOLLANDA"),
    "ES": ((235, 180, 20), "sari", "SPAIN", "İSPANYA"),
    "SE": ((30, 100, 180), "mavi", "SWEDEN", "İSVEÇ"),
    "UA": ((245, 205, 30), "sari", "UKRAINE", "UKRAYNA"),
    "PL": ((230, 230, 236), "beyaz", "POLAND", "POLONYA"),
    "US": ((50, 70, 150), "mavi", "USA", "ABD"),
    "MX": ((20, 120, 75), "yesil", "MEXICO", "MEKSİKA"),
    "PT": ((200, 30, 40), "kirmizi", "PORTUGAL", "PORTEKİZ"),
    "AZ": ((40, 160, 210), "acikmavi", "AZERBAIJAN", "AZERBAYCAN"),
    "GB": ((30, 50, 120), "mavi", "UK", "İNGİLTERE"),
    "KR": ((235, 235, 240), "beyaz", "KOREA", "KORE"),
    "CA": ((215, 40, 40), "kirmizi", "CANADA", "KANADA"),
    "GR": ((60, 120, 200), "acikmavi", "GREECE", "YUNANİSTAN"),
    "CH": ((210, 25, 35), "kirmizi", "SWITZERLAND", "İSVİÇRE"),
    "MA": ((190, 30, 45), "kirmizi", "MOROCCO", "FAS"),
    "SA": ((0, 110, 50), "yesil", "SAUDI ARABIA", "S. ARABİSTAN"),
    "IN": ((250, 150, 50), "turuncu", "INDIA", "HİNDİSTAN"),
    "NO": ((190, 30, 50), "kirmizi", "NORWAY", "NORVEÇ"),
    "DK": ((200, 16, 46), "kirmizi", "DENMARK", "DANİMARKA"),
}
import os as _os
PNG_DIZIN = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "assets", "bayraklar")

R_, W_, B_ = (227, 10, 23), (255, 255, 255), (0, 0, 0)


def _yildiz(dr, cx, cy, r, aci0, renk, ic=0.4):
    nok = []
    for k in range(10):
        rr = r if k % 2 == 0 else r * ic
        a = aci0 + k * math.pi / 5
        nok.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    dr.polygon(nok, fill=renk)


def _yatay(dr, s, renkler, oran=None):
    oran = oran or [1] * len(renkler)
    top = sum(oran); y = 0
    for r, o in zip(renkler, oran):
        h = s * o / top
        dr.rectangle([0, y, s, y + h + 1], fill=r); y += h


def _dikey(dr, s, renkler):
    w = s / len(renkler)
    for i, r in enumerate(renkler):
        dr.rectangle([i * w, 0, (i + 1) * w + 1, s], fill=r)


def bayrak_ciz(kod, s=96):
    yol = _os.path.join(PNG_DIZIN, f"{kod}.png")
    if _os.path.exists(yol):
        return Image.open(yol).convert("RGB").resize((s, s), Image.LANCZOS)
    im = Image.new("RGB", (s, s), W_)
    dr = ImageDraw.Draw(im)
    if kod == "TR":
        dr.rectangle([0, 0, s, s], fill=R_)
        cx, cy = s * 0.40, s * 0.5
        dr.ellipse([cx - s * .25, cy - s * .25, cx + s * .25, cy + s * .25], fill=W_)
        cx2 = cx + s * .0625
        dr.ellipse([cx2 - s * .2, cy - s * .2, cx2 + s * .2, cy + s * .2], fill=R_)
        _yildiz(dr, s * 0.70, cy, s * 0.125, math.pi, W_, 0.38)
    elif kod == "DE":
        _yatay(dr, s, [B_, (221, 0, 0), (255, 206, 0)])
    elif kod == "FR":
        _dikey(dr, s, [(0, 85, 164), W_, (239, 65, 53)])
    elif kod == "IT":
        _dikey(dr, s, [(0, 146, 70), W_, (206, 43, 55)])
    elif kod == "JP":
        dr.ellipse([s * .2, s * .2, s * .8, s * .8], fill=(188, 0, 45))
    elif kod == "BR":
        dr.rectangle([0, 0, s, s], fill=(0, 151, 57))
        dr.polygon([(s * .5, s * .1), (s * .95, s * .5), (s * .5, s * .9), (s * .05, s * .5)], fill=(254, 221, 0))
        dr.ellipse([s * .3, s * .3, s * .7, s * .7], fill=(1, 33, 105))
        dr.arc([s * .26, s * .38, s * .74, s * .86], 200, 340, fill=W_, width=max(2, s // 32))
    elif kod == "AR":
        _yatay(dr, s, [(116, 172, 223), W_, (116, 172, 223)])
        dr.ellipse([s * .42, s * .42, s * .58, s * .58], fill=(246, 180, 14))
    elif kod == "NL":
        _yatay(dr, s, [(174, 28, 40), W_, (33, 70, 139)])
    elif kod == "ES":
        _yatay(dr, s, [(170, 21, 27), (241, 191, 0), (170, 21, 27)], [1, 2, 1])
    elif kod == "SE":
        dr.rectangle([0, 0, s, s], fill=(0, 106, 167))
        dr.rectangle([s * .3, 0, s * .45, s], fill=(254, 204, 0))
        dr.rectangle([0, s * .425, s, s * .575], fill=(254, 204, 0))
    elif kod == "UA":
        _yatay(dr, s, [(0, 87, 183), (255, 215, 0)])
    elif kod == "PL":
        _yatay(dr, s, [W_, (220, 20, 60)])
    elif kod == "US":
        _yatay(dr, s, [(178, 34, 52) if i % 2 == 0 else W_ for i in range(9)])
        dr.rectangle([0, 0, s * .5, s * 5 / 9], fill=(60, 59, 110))
        for i in range(3):
            for j in range(3):
                _yildiz(dr, s * (.09 + .16 * j), s * (.1 + .17 * i), s * .045, -math.pi / 2, W_)
    elif kod == "MX":
        _dikey(dr, s, [(0, 104, 71), W_, (206, 17, 38)])
        dr.ellipse([s * .42, s * .42, s * .58, s * .58], fill=(140, 90, 40))
    elif kod == "PT":
        dr.rectangle([0, 0, s, s], fill=(255, 0, 0))
        dr.rectangle([0, 0, s * .4, s], fill=(0, 102, 0))
        dr.ellipse([s * .25, s * .35, s * .55, s * .65], fill=(255, 204, 0))
        dr.ellipse([s * .32, s * .42, s * .48, s * .58], fill=(255, 0, 0))
    elif kod == "AZ":
        _yatay(dr, s, [(0, 181, 226), (239, 51, 64), (80, 158, 47)])
        cx, cy = s * .46, s * .5
        dr.ellipse([cx - s * .12, cy - s * .12, cx + s * .12, cy + s * .12], fill=W_)
        dr.ellipse([cx - s * .09, cy - s * .1, cx + s * .11, cy + s * .1], fill=(239, 51, 64))
        _yildiz(dr, s * .62, cy, s * .06, 0, W_, 0.45)
    elif kod == "GB":
        dr.rectangle([0, 0, s, s], fill=(1, 33, 105))
        w = s * .2
        dr.line([(0, 0), (s, s)], fill=W_, width=int(w)); dr.line([(s, 0), (0, s)], fill=W_, width=int(w))
        dr.line([(0, 0), (s, s)], fill=(200, 16, 46), width=int(w / 3)); dr.line([(s, 0), (0, s)], fill=(200, 16, 46), width=int(w / 3))
        dr.rectangle([s * .4, 0, s * .6, s], fill=W_); dr.rectangle([0, s * .4, s, s * .6], fill=W_)
        dr.rectangle([s * .44, 0, s * .56, s], fill=(200, 16, 46)); dr.rectangle([0, s * .44, s, s * .56], fill=(200, 16, 46))
    else:
        raise ValueError(f"bilinmeyen ülke kodu: {kod}")
    return im


def top_sprite(kod, r, kenar=3, olcek=3):
    """Yuvarlak, beyaz kenarlı bayrak topu (RGBA, çap 2r)."""
    s = 2 * r * olcek
    bay = bayrak_ciz(kod, s).convert("RGBA")
    maske = Image.new("L", (s, s), 0)
    ImageDraw.Draw(maske).ellipse([0, 0, s - 1, s - 1], fill=255)
    sonuc = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(sonuc).ellipse([0, 0, s - 1, s - 1], fill=(255, 255, 255, 255))
    k = kenar * olcek
    ic_maske = Image.new("L", (s, s), 0)
    ImageDraw.Draw(ic_maske).ellipse([k, k, s - 1 - k, s - 1 - k], fill=255)
    sonuc.paste(bay, (0, 0), ic_maske)
    return sonuc.resize((2 * r, 2 * r), Image.LANCZOS)


EN_AZ_FARK = 100       # iki ülkenin boya renkleri arasındaki en küçük RGB uzaklığı


def renk_farki(a, b):
    return math.dist(ULKELER[a][0], ULKELER[b][0])


def ulke_sec(rng, n, zorunlu=()):
    """Boya renkleri birbirinden açıkça farklı n ülke seç."""
    for _ in range(200):
        secim = list(zorunlu)
        for k in rng.permutation(sorted(ULKELER)):
            if len(secim) >= n:
                return secim
            if k not in secim and all(ULKELER[k][1] != ULKELER[s][1] and renk_farki(k, s) >= EN_AZ_FARK for s in secim):
                secim.append(str(k))
        if len(secim) >= n:
            return secim
    raise ValueError("yeterince farklı renkte ülke bulunamadı")


def yakin_renkler(kodlar):
    """Boya renkleri birbirine fazla benzeyen çiftler."""
    return [(a, b) for i, a in enumerate(kodlar) for b in kodlar[i + 1:] if renk_farki(a, b) < EN_AZ_FARK]
