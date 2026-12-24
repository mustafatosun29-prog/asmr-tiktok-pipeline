#!/usr/bin/env python3
"""Renk savaşı: "hangi renk hayatta kalır?" videosu (kendi kendine oynar).

Kare bir arenada 2-4 renkten toplar seker. Farklı renkten iki top çarpışınca biri diğerinin rengine
döner; kalabalık takımın kazanma şansı daha yüksektir (kartopu etkisi), bu yüzden savaş gittikçe
hızlanır ve renkler tek tek elenir ("OUT"). Toplar geçtikleri kareleri kendi rengine boyar, böylece
arka planda canlı bir bölge haritası oluşur. Tek renk kalınca "RED WINS!", yıldızlar ve final yazısı
gelir. Altta her rengin top sayısı çubuklarla gösterilir.

Kullanım:
  sim_renk_savasi.py <cikti.mp4> [--tohum 7] [--tema normal|yilbasi] [--final-yazi 2027]
                     [--renk 4] [--top 12] [--dil en|tr] [--bayrak] [--ulkeler TR,DE,BR,FR] [--max-sure 70] [--donusum 0.10] [--kartopu 1.2]
Yalnızca numpy, Pillow ve ffmpeg kullanır; ücretsizdir.
"""
import argparse, math, os, subprocess, tempfile, wave
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--tohum", type=int, default=7)
ap.add_argument("--tema", choices=["normal", "yilbasi"], default="normal")
ap.add_argument("--final-yazi", default="")
ap.add_argument("--renk", type=int, default=4, choices=[2, 3, 4])
ap.add_argument("--top", type=int, default=3, help="renk başına başlangıç top sayısı")
ap.add_argument("--hiz", type=float, default=380, help="top hızı (px/sn)")
ap.add_argument("--duvar-sans", type=float, default=0.3, help="duvara çarpan topun +1 top doğurma olasılığı")
ap.add_argument("--max-toplam", type=int, default=64, help="arenadaki en fazla top")
ap.add_argument("--dil", choices=["en", "tr"], default="en")
ap.add_argument("--bayrak", action="store_true", help="takımlar renk yerine ülke bayrakları olur")
ap.add_argument("--ulkeler", default="", help="bayrak modunda ülke kodları, ör. TR,DE,BR,FR (boşsa rastgele)")
ap.add_argument("--max-sure", type=float, default=70, help="bu sürede bitmezse en çok topu olan kazanır")
ap.add_argument("--donusum", type=float, default=0.05, help="farklı renkler çarpışınca renk değişme olasılığı (tempo)")
ap.add_argument("--kartopu", type=float, default=1.2,
                help="çarpışmada kalabalık takımın üstünlüğü (1 = yazı tura, büyüdükçe savaş hızlanır)")
a = ap.parse_args()
rng = np.random.default_rng(a.tohum)

W, H, FPS = 1080, 1920, 30
CS = 20
GC = GR = 50
GX, GY = (W - GC * CS) // 2, 380
GW = GH = GC * CS
BR = 15
HIZ = a.hiz
SUB = 3
DT = 1 / FPS / SUB
FINAL = 3.8

if a.tema == "yilbasi":
    PALET = [((214, 48, 58), "RED", "KIRMIZI"), ((40, 160, 90), "GREEN", "YEŞİL"),
             ((235, 185, 40), "GOLD", "ALTIN"), ((70, 150, 230), "ICE", "BUZ")]
else:
    PALET = [((232, 72, 85), "RED", "KIRMIZI"), ((60, 200, 120), "GREEN", "YEŞİL"),
             ((250, 200, 50), "YELLOW", "SARI"), ((70, 140, 240), "BLUE", "MAVİ")]
if a.bayrak:
    from bayraklar import ULKELER, ulke_sec, top_sprite, yakin_renkler
    BR = 18
    KODLAR = [k.strip().upper() for k in a.ulkeler.split(",") if k.strip()] or ulke_sec(rng, a.renk)
    if yakin_renkler(KODLAR):
        raise SystemExit(f"HATA: renkleri fazla benzeyen ülkeler: {yakin_renkler(KODLAR)}. --ulkeler listesini değiştir.")
    a.renk = len(KODLAR)
    RENK = np.array([ULKELER[k][0] for k in KODLAR], np.float32)
    AD = [ULKELER[k][2] if a.dil == "en" else ULKELER[k][3] for k in KODLAR]
    SPRITE = [top_sprite(k, BR) for k in KODLAR]
    IKON = [top_sprite(k, 22, kenar=2) for k in KODLAR]
    BUYUK = [top_sprite(k, 70, kenar=5) for k in KODLAR]
else:
    sira = rng.permutation(4)[: a.renk]
    RENK = np.array([PALET[i][0] for i in sira], np.float32)
    AD = [PALET[i][1] if a.dil == "en" else PALET[i][2] for i in sira]
N = a.renk
ZEMIN = (20, 20, 24)
BOS = np.array([36, 36, 44], np.float32)

# ---- başlangıç: her renk kendi köşesinde
merkez = [(0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75)]
if N == 2:
    merkez = [(0.25, 0.5), (0.75, 0.5)]
elif N == 3:
    merkez = [(0.5, 0.22), (0.24, 0.75), (0.76, 0.75)]
P, V, K = [], [], []
for k in range(N):
    cx, cy = merkez[k]
    for _ in range(a.top):
        for _deneme in range(200):
            p = np.array([cx * GW, cy * GH]) + rng.normal(0, 90, 2)
            p = np.clip(p, BR + 2, GW - BR - 2)
            if all(np.hypot(*(p - q)) > 2 * BR + 2 for q in P):
                break
        aci = rng.uniform(0, 2 * math.pi)
        P.append(p); V.append([HIZ * math.cos(aci), HIZ * math.sin(aci)]); K.append(k)
P = np.array(P, float); V = np.array(V, float); K = np.array(K, int)

# boya alanı: -1 boş; başta her rengin köşesi hafifçe boyalı
boya = -np.ones((GR, GC), int)
yy, xx = np.mgrid[0:GR, 0:GC]
for k in range(N):
    cx, cy = merkez[k]
    m = np.hypot(xx - cx * GC, yy - cy * GR) < 7
    boya[m] = k

olay = []
dogum = []            # (t, x, y, renk): duvardan doğan +1 top
donusum = []          # (t, x, y, yeni renk): halka efekti
elenme = {}           # renk -> elendiği an
bitti_t = None
kazanan = None

FONT_B = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 64)
FONT_M = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40)
FONT_K = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
FONT_W = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 92)
FONT_F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 120)
CIZGI = np.zeros((CS, CS), bool); CIZGI[0, :] = True; CIZGI[:, 0] = True
CIZGI = np.tile(CIZGI, (GR, GC))
if a.bayrak:
    BASLIK = "WHICH COUNTRY WINS?" if a.dil == "en" else "HANGİ ÜLKE KAZANIR?"
else:
    BASLIK = "WHICH COLOR SURVIVES?" if a.dil == "en" else "HANGİ RENK KALIR?"
kar = rng.uniform([0, 0], [W, H], size=(70, 2)) if a.tema == "yilbasi" else None
TABLO = np.vstack([RENK * 0.62 + BOS * 0.38, BOS[None]]).astype(np.uint8)   # boyalı kareler soluk

tmp = tempfile.mkdtemp()
vpath = os.path.join(tmp, "v.mp4")
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                       "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                       "-pix_fmt", "yuv420p", "-crf", "20", vpath], stdin=subprocess.PIPE)


def fizik(t):
    global P, V, K
    P += V * DT
    # duvarlar: çarpan top duvar-sans olasılıkla +1 top doğurur (aynı takım)
    for ax, lim in ((0, GW), (1, GH)):
        alt = P[:, ax] < BR; ust = P[:, ax] > lim - BR
        if alt.any() or ust.any():
            V[alt, ax] = np.abs(V[alt, ax]); V[ust, ax] = -np.abs(V[ust, ax])
            P[:, ax] = np.clip(P[:, ax], BR, lim - BR)
            olay.append((t, "duvar", 0))
            for i in np.nonzero(alt | ust)[0].tolist():
                if len(K) < a.max_toplam and rng.random() < a.duvar_sans:
                    yer = None                        # yeni top yalnızca boş yere doğar (iç içe geçme olmasın)
                    for deneme in range(12):
                        rot = rng.choice([-1, 1]) * rng.uniform(0.35, 0.7 + 0.12 * deneme)
                        cs_, sn_ = math.cos(rot), math.sin(rot)
                        v2 = np.array([V[i, 0] * cs_ - V[i, 1] * sn_, V[i, 0] * sn_ + V[i, 1] * cs_])
                        p2 = np.clip(P[i] + v2 / HIZ * (2 * BR + 6), BR, [GW - BR, GH - BR])
                        if np.hypot(*(P - p2).T).min() > 2 * BR + 1:
                            yer = p2
                            break
                    if yer is None:
                        continue
                    P = np.vstack([P, p2]); V = np.vstack([V, v2]); K = np.append(K, K[i])
                    dogum.append((t, p2[0], p2[1], int(K[i])))
                    olay.append((t, "dogum", int(K[i])))
    # top-top çarpışmaları
    d = P[:, None, :] - P[None, :, :]
    uz = np.hypot(d[..., 0], d[..., 1])
    i_, j_ = np.nonzero(np.triu(uz < 2 * BR, 1))
    sayim = np.bincount(K, minlength=N).astype(float)
    for i, j in zip(i_.tolist(), j_.tolist()):
        n = P[i] - P[j]; L = math.hypot(*n)
        if L < 1e-6:
            continue
        n /= L
        ort = (P[i] + P[j]) / 2                 # iç içe kalan çifti her durumda ayır
        P[i] = ort + n * BR * 1.01; P[j] = ort - n * BR * 1.01
        rv = np.dot(V[i] - V[j], n)
        if rv >= 0:
            if rv < 0.45 * HIZ:                 # ayrılıyor ama çok yavaş: birlikte kaymasınlar
                V[i] += (0.45 * HIZ - rv) / 2 * n; V[j] -= (0.45 * HIZ - rv) / 2 * n
            continue
        V[i] -= rv * n; V[j] += rv * n          # eşit kütleli esnek çarpışma
        for q in (i, j):                        # hız sabitlenince ayrılma kaybolmasın: yan yana kaymayı önler
            V[q] *= HIZ / max(1e-6, math.hypot(*V[q]))
        eksik = 0.45 * HIZ - np.dot(V[i] - V[j], n)
        if eksik > 0:
            V[i] += eksik / 2 * n; V[j] -= eksik / 2 * n
        # 14. sn'den sonra savaş giderek kızışır: video ~45 sn'yi geçmesin
        kizis = max(0.0, t - 14) + 4 * max(0.0, t - 32)
        p_don = min(0.5, a.donusum * (1 + kizis / 5)) if sayim.max() < 0.88 * len(K) else min(0.8, 0.35 + kizis * 0.005)
        ustun = a.kartopu + kizis * 0.03
        if K[i] != K[j] and rng.random() < p_don:
            wi, wj = sayim[K[i]] ** ustun, sayim[K[j]] ** ustun
            if rng.random() < wi / (wi + wj):
                kaz, kay = i, j
            else:
                kaz, kay = j, i
            sayim[K[kay]] -= 1; sayim[K[kaz]] += 1
            K[kay] = K[kaz]
            donusum.append((t, P[kay][0], P[kay][1], int(K[kaz])))
            olay.append((t, "donus", int(K[kaz])))
        else:
            olay.append((t, "tik", 0))  # aynı renk ya da değişmeyen çarpışma
    P[:, 0] = np.clip(P[:, 0], BR, GW - BR); P[:, 1] = np.clip(P[:, 1], BR, GH - BR)
    # hız sabit kalsın
    sp = np.hypot(V[:, 0], V[:, 1])[:, None]
    V *= HIZ / np.maximum(sp, 1e-6)
    # yan yana, neredeyse aynı yöne giden çiftleri ayır (değmeseler bile yapışık görünürler)
    d = P[:, None, :] - P[None, :, :]
    uz = np.hypot(d[..., 0], d[..., 1])
    for i, j in zip(*np.nonzero(np.triu(uz < 2 * BR + 6, 1))):
        n = d[i, j] / max(1e-6, uz[i, j])
        rv = np.dot(V[i] - V[j], n)
        if abs(rv) < 0.5 * HIZ:
            ek = (0.6 * HIZ - rv) / 2 * n
            for q, isa in ((i, 1), (j, -1)):
                V[q] += isa * ek
                V[q] *= HIZ / max(1e-6, math.hypot(*V[q]))
    # geçtiği kareyi boya
    c = np.clip((P[:, 0] // CS).astype(int), 0, GC - 1)
    r = np.clip((P[:, 1] // CS).astype(int), 0, GR - 1)
    boya[r, c] = K


NF_MAX = int((a.max_sure + FINAL) * FPS)
son_f = NF_MAX
f = 0
while f < son_f:
    t = f / FPS
    if bitti_t is None:
        for s in range(SUB):
            fizik(t + s * DT)
        sayim = np.bincount(K, minlength=N)
        for k in range(N):
            if sayim[k] == 0 and k not in elenme:
                elenme[k] = t; olay.append((t, "elen", k))
        canli = [k for k in range(N) if sayim[k] > 0]
        if len(canli) == 1 or t >= a.max_sure:
            bitti_t = t
            kazanan = int(np.argmax(sayim))
            son_f = f + int(FINAL * FPS)
            olay.append((t + 0.5, "kazan", kazanan))
            olay.append((t + 1.8, "akor", 0))
    else:
        # final: toplar sakinleşerek dolaşmaya devam etsin
        # aynı fizik yavaşlatılarak sürer (toplar iç içe geçmez), ama doğum, renk değişimi ve ses olmaz
        a.duvar_sans = 0
        DT = max(0.15, 1 - (t - bitti_t)) / FPS / SUB
        n_olay, n_don, K_son = len(olay), len(donusum), K.copy()
        for s in range(SUB):
            fizik(t)
        K = K_son
        del olay[n_olay:], donusum[n_don:]

    # ---- kare
    bl = TABLO[boya]                              # -1 -> son satır (boş)
    bl = np.repeat(np.repeat(bl, CS, 0), CS, 1)
    bl[CIZGI] = (bl[CIZGI] * 0.8).astype(np.uint8)
    kare = np.empty((H, W, 3), np.uint8); kare[:] = ZEMIN
    kare[GY:GY + GH, GX:GX + GW] = bl
    img = Image.fromarray(kare)
    dr = ImageDraw.Draw(img)
    if kar is not None:
        kar[:, 1] = (kar[:, 1] + 1.2) % H
        for x, y in kar:
            if not (GY - 10 <= y < GY + GH + 10 and GX - 10 <= x < GX + GW + 10):
                dr.ellipse([x - 2.5, y - 2.5, x + 2.5, y + 2.5], fill=(80, 82, 96))
    dr.rounded_rectangle([GX - 8, GY - 8, GX + GW + 8, GY + GH + 8], 14, outline=(235, 235, 240), width=5)
    dr.text((W / 2, 250), BASLIK, font=FONT_B, fill=(255, 255, 255), anchor="mm",
            stroke_width=4, stroke_fill=(0, 0, 0))
    for (t0, x, y, k) in dogum[-40:]:
        u = (t - t0) / 0.6
        if 0 <= u < 1:
            dr.text((GX + x, max(GY + 22, GY + y - BR - 10 - 30 * u)), "+1", font=FONT_K, anchor="mm",
                    fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
    for (t0, x, y, k) in donusum[-60:]:
        u = (t - t0) / 0.5
        if 0 <= u < 1:
            rr = BR + 34 * u
            dr.ellipse([GX + x - rr, GY + y - rr, GX + x + rr, GY + y + rr],
                       outline=tuple(int(v) for v in RENK[k]), width=max(1, int(5 * (1 - u))))
    for (x, y), k in zip(P, K):
        if a.bayrak:
            img.paste(SPRITE[k], (int(GX + x - BR), int(GY + y - BR)), SPRITE[k])
            continue
        c = tuple(int(v) for v in RENK[k])
        dr.ellipse([GX + x - BR, GY + y - BR, GX + x + BR, GY + y + BR], fill=c, outline=(255, 255, 255), width=3)
    # top sayısı çubukları
    sayim = np.bincount(K, minlength=N)
    toplam = len(K)
    y0 = GY + GH + 75
    for i in range(N):
        yi = y0 + i * 74
        c = tuple(int(v) for v in RENK[i])
        if a.bayrak:
            img.paste(IKON[i], (GX, yi - 22), IKON[i])
            dr.text((GX + 56, yi), AD[i], font=FONT_K, fill=(235, 235, 240), anchor="lm")
            bx0, bx1 = GX + 325, GX + GW - 110
        else:
            dr.text((GX, yi), AD[i], font=FONT_K, fill=c, anchor="lm")
            bx0, bx1 = GX + 200, GX + GW - 150
        dr.rounded_rectangle([bx0, yi - 16, bx1, yi + 16], 10, fill=(44, 44, 52))
        if sayim[i] > 0:
            dr.rounded_rectangle([bx0, yi - 16, bx0 + max(22, (bx1 - bx0) * sayim[i] / toplam), yi + 16], 10, fill=c)
            dr.text((GX + GW, yi), f"{sayim[i]}", font=FONT_K, fill=(235, 235, 240), anchor="rm")
        else:
            dr.text((GX + GW, yi), "OUT" if a.dil == "en" else "ELENDİ", font=FONT_K, fill=(255, 90, 90), anchor="rm")
    if kazanan is not None and t >= bitti_t + 0.5:
        u = min(1.0, (t - bitti_t - 0.5) / 0.4)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        dy = 60 if a.bayrak else 0          # bayrak modunda panelin üstüne büyük bayrak gelir
        od.rounded_rectangle([110, 640 - (130 if a.bayrak else 0), W - 110, 1000 + dy], 36, fill=(28, 28, 34, int(235 * u)))
        if a.bayrak:
            bb = BUYUK[kazanan].copy()
            bb.putalpha(bb.getchannel("A").point(lambda v: int(v * u)))
            ov.alpha_composite(bb, (int(W / 2 - 70), 535))
        yazi = f"{AD[kazanan]} WINS!" if a.dil == "en" else f"{AD[kazanan]} KAZANDI!"
        c = tuple(int(v) for v in RENK[kazanan])
        if max(c) < 200:      # koyu renk koyu panelde kaybolmasın
            c = tuple(int(v * 0.45 + 255 * 0.55) for v in c)
        od.text((W / 2, 740 + dy), yazi, font=FONT_W if len(yazi) <= 11 else FONT_B, fill=c + (int(255 * u),),
                anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, int(255 * u)))
        for i in range(3):
            if t >= bitti_t + 0.9 + 0.3 * i:
                cx, cy = W / 2 + (i - 1) * 110, 900 + dy
                nok = [(cx + (42 if j % 2 == 0 else 18) * math.cos(-math.pi / 2 + j * math.pi / 5),
                        cy + (42 if j % 2 == 0 else 18) * math.sin(-math.pi / 2 + j * math.pi / 5)) for j in range(10)]
                od.polygon(nok, fill=(255, 205, 40, int(255 * u)))
        if a.final_yazi and t >= bitti_t + 1.8:
            u2 = min(1.0, (t - bitti_t - 1.8) / 0.5)
            od.text((W / 2, 1200 + dy), a.final_yazi, font=FONT_F, fill=(255, 215, 90, int(255 * u2)),
                    anchor="mm", stroke_width=11, stroke_fill=(16, 16, 22, int(255 * u2)))
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    ff.stdin.write(img.tobytes())
    f += 1
ff.stdin.close(); ff.wait()
SURE = f / FPS

# ---- ses
SR = 48000
audio = np.zeros(int(SURE * SR) + 3 * SR)
def ekle(t0, sig):
    i0 = int(t0 * SR)
    if i0 >= len(audio):
        return
    n = min(len(sig), len(audio) - i0)
    audio[i0:i0 + n] += sig[:n]

NOTA = [0, 4, 7, 9]
kova = {}
for ts, tr, k in olay:
    if tr in ("donus", "tik", "duvar", "dogum"):
        kv = int(ts * 100)
        if kova.get(kv, 0) >= 2:
            continue
        kova[kv] = kova.get(kv, 0) + 1
    if tr == "donus":
        fr = 659.25 * 2 ** ((NOTA[k] + 12 * int(rng.integers(0, 2))) / 12)
        n = int(0.12 * SR); tt = np.arange(n) / SR
        ekle(ts, 0.28 * (np.sin(2 * np.pi * fr * tt) + 0.3 * np.sin(4 * np.pi * fr * tt)) * np.exp(-tt * 35))
    elif tr == "tik":
        n = int(0.03 * SR); tt = np.arange(n) / SR
        ekle(ts, 0.10 * np.sin(2 * np.pi * 420 * tt) * np.exp(-tt * 120))
    elif tr == "dogum":
        fr = 880 * 2 ** ((NOTA[k] + 12) / 12)
        n = int(0.08 * SR); tt = np.arange(n) / SR
        ekle(ts, 0.18 * np.sin(2 * np.pi * fr * tt) * np.exp(-tt * 40))
    elif tr == "duvar":
        n = int(0.025 * SR); tt = np.arange(n) / SR
        ekle(ts, 0.06 * np.sin(2 * np.pi * 260 * tt) * np.exp(-tt * 140))
    elif tr == "elen":
        for j, nota in enumerate([12, 7, 0]):
            fr = 392 * 2 ** (nota / 12); n = int(0.35 * SR); tt = np.arange(n) / SR
            ekle(ts + 0.09 * j, 0.28 * np.sin(2 * np.pi * fr * tt) * np.exp(-tt * 7))
    elif tr == "kazan":
        for j, nota in enumerate([0, 4, 7, 12, 16, 19, 24]):
            fr = 523.25 * 2 ** (nota / 12); n = int(0.9 * SR); tt = np.arange(n) / SR
            ekle(ts + 0.12 * j, 0.32 * np.sin(2 * np.pi * fr * tt) * np.exp(-tt * 3.5))
    elif tr == "akor":
        n = int(2.2 * SR); tt = np.arange(n) / SR
        zarf = np.minimum(1, tt / 0.05) * np.exp(-tt * 1.4)
        for nota in (0, 4, 7, 12):
            fr = 523.25 * 2 ** (nota / 12)
            ekle(ts, 0.12 * np.sin(2 * np.pi * fr * tt) * zarf)
audio = audio[: int(SURE * SR)]
audio = np.tanh(audio / max(1e-9, np.percentile(np.abs(audio), 99.9)))
pcm = (np.repeat(audio[:, None], 2, axis=1) * 0.8 * 32767).astype(np.int16)
wpath = os.path.join(tmp, "a.wav")
with wave.open(wpath, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vpath, "-i", wpath, "-c:v", "copy",
                "-af", "lowpass=f=14000,aresample=192000,alimiter=limit=0.5:level=false,aresample=48000",
                "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out], check=True)
print(f"Hazır: {a.out}  (süre: {SURE:.1f} sn, bitiş: {bitti_t:.1f} sn, kazanan: {AD[kazanan]}, "
      f"elenme: {', '.join(f'{AD[k]} {v:.1f}s' for k, v in sorted(elenme.items(), key=lambda x: x[1]))})")
