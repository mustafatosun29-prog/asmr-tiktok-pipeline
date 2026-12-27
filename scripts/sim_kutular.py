#!/usr/bin/env python3
"""Bölünen kutular: top her sekişte büyür, kutusunu doldurunca kutu dörde bölünür (1, 4, 16 ... 1024).
İlk bölünmeden sonra dört köşe dört renkle yarışır; bütün küçük kutularını ilk dolduran renk kazanır.

  sim_kutular.py <cikti.mp4> [--tohum 7] [--tema normal|yilbasi] [--final-yazi ...] [--dil en|tr]
                 [--fps 60] [--onizleme]
Küre çizimi ve ışık sim_katlama.py ile ortaktır (numba gerekir; yoksa ücretsiz kurulur).
"""
import argparse, math, os, subprocess, tempfile, wave
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from sim_katlama import W, H, TON, kureler, njit, tonla, yazi

BX, BY, BS = 40, 470, 1000                 # tahta
SON = 5                                    # 4**5 = 1024 kutu
SURE = (2.6, 4.6, 4.3, 3.9, 3.5, 3.6)      # her basamağın yaklaşık süresi
R0, RSON = 0.17, 0.485                     # kutu kenarına göre ilk ve son yarıçap
RENK = {"red": ((255, 56, 72), "KIRMIZI"), "blue": ((40, 120, 255), "MAVİ"), "yellow": ((255, 204, 40), "SARI"),
        "green": ((38, 205, 104), "YEŞİL"), "purple": ((170, 76, 255), "MOR"), "orange": ((255, 128, 24), "TURUNCU"),
        "cyan": ((36, 214, 236), "TURKUAZ"), "pink": ((255, 92, 178), "PEMBE"), "white": ((236, 242, 255), "BEYAZ")}
PALET = [("red", "blue", "yellow", "green"), ("cyan", "pink", "yellow", "white"), ("orange", "blue", "green", "pink"),
         ("purple", "yellow", "red", "cyan"), ("green", "orange", "purple", "white"), ("blue", "yellow", "pink", "green")]
YILBASI = [("red", "green", "yellow", "white"), ("green", "red", "cyan", "yellow"), ("red", "white", "green", "blue")]


def cekismeli(tohum, fps):
    """Sonucu erken belli olan yarışı eler: son lider değişimi sürenin %65'inden sonra olmalı."""
    en_iyi = None
    for i in range(12):
        s = simule(tohum + 1000 * i, fps); n = int(s[2] * fps)
        lider = np.array([k["yuz"].argmax() for k in s[0][:n]]); d = np.flatnonzero(np.diff(lider))
        oran = (d[-1] if len(d) else 0) / n
        if en_iyi is None or oran > en_iyi[0]: en_iyi = (oran, s)
        if oran > 0.65: break
    return en_iyi[1]


def dogrusal(c):
    return (np.array(c) / 255.0) ** 2.2


def simule(tohum, fps):
    rng = np.random.default_rng(tohum)
    SUB = 960 // fps; dt = 1 / 960
    adet = round((RSON - R0) / 0.0175)                                       # bir kutuyu dolduran sekiş sayısı
    # sütunlar: kutu merkezi, kenar, basamak, köşe; top konumu/hızı kutu merkezine göre, kenar birimi
    kx, ky = np.array([BX + BS / 2]), np.array([BY + BS / 2]); ks = np.array([float(BS)])
    kd, kq = np.zeros(1, int), np.full(1, -1)
    a = rng.uniform(0.6, 1.0)
    p = np.array([[-0.10, -0.22]]); v = np.array([[math.cos(a), math.sin(a)]])
    r = np.array([R0]); r1 = r.copy(); vur = np.full(1, -9.0); dog = np.full(1, -9.0); dolu = np.full(1, 99.0)
    hiz = np.ones(1)
    tempo = [None] * (SON + 1)
    for d in range(SON + 1):                                                 # sekişler arası yola göre basamağın hızı
        yol = sum((1 - 2 * (R0 + i * 0.0175)) / 1.27 / 1.0 for i in range(adet)) / 1.0
        tempo[d] = yol / SURE[d]
    kare, olay, biten = [], [], {}
    t = 0.0; f = 0; bitis = None
    while bitis is None or t < bitis + 3.4:
        for _ in range(SUB):
            t += dt
            canli = dolu > 90
            if not canli.any(): continue
            sn = (tempo[0] if kd[0] == 0 else np.array(tempo)[kd]) * hiz
            p[canli] += (v * np.reshape(sn, (-1, 1)))[canli] * dt
            sinir = 0.5 - r
            tas = (np.abs(p) > sinir[:, None]) & canli[:, None]
            v = np.where(tas, -np.sign(p) * np.abs(v), v)
            hit = tas.any(1)
            if hit.any():
                i = np.flatnonzero(hit)
                r[i] = np.minimum(RSON, r[i] + 0.0175); vur[i] = t
                # sekiş açısı hafif değişir; yatay ya da dikeye takılıp kalmaz
                ac = np.arctan2(v[i, 1], v[i, 0]) + rng.normal(0, 0.05, len(i))
                yon = np.stack([np.cos(ac), np.sin(ac)], 1)
                yon = np.sign(v[i]) * np.maximum(np.abs(yon), 0.33); v[i] = yon / np.linalg.norm(yon, axis=1)[:, None]
                for j in i[:6]:
                    olay.append((t, "sek", int(kd[j]), int(kq[j]), (r[j] - R0) / (RSON - R0), float(kx[j] / W), len(i)))
            lim = (0.5 - r)[:, None]
            p = np.clip(p, -lim, lim)
            tam = np.flatnonzero((r >= RSON - 1e-9) & canli)
            if len(tam):
                bol = tam[kd[tam] < SON]; bit = tam[kd[tam] == SON]
                dolu[bit] = t
                for j in bit[:3]: olay.append((t, "dol", SON, int(kq[j]), 1, float(kx[j] / W), len(bit)))
                if len(bol):
                    n = len(bol); isr = np.array([(-1, -1), (1, -1), (-1, 1), (1, 1)])
                    C = np.repeat(bol, 4); s = np.tile(isr, (n, 1))
                    for j in bol[:4]: olay.append((t, "bol", int(kd[j]), int(kq[j]), 1, float(kx[j] / W), n))
                    ns = ks[C] / 2; nd = kd[C] + 1
                    nq = np.where(kd[C] == 0, np.tile(np.arange(4), n), kq[C])
                    ac = rng.uniform(0.35, 1.22, 4 * n)
                    yv = np.stack([np.cos(ac), np.sin(ac)], 1) * s
                    yh = np.exp(rng.normal(0, 0.09, 4 * n))
                    kal = np.setdiff1d(np.arange(len(ks)), bol)
                    kx, ky = np.r_[kx[kal], kx[C] + s[:, 0] * ns / 2], np.r_[ky[kal], ky[C] + s[:, 1] * ns / 2]
                    ks, kd, kq = np.r_[ks[kal], ns], np.r_[kd[kal], nd], np.r_[kq[kal], nq]
                    p = np.r_[p[kal], -s * (0.5 - R0)]; v = np.r_[v[kal], yv]
                    r = np.r_[r[kal], np.full(4 * n, R0)]; vur = np.r_[vur[kal], np.full(4 * n, t)]
                    dog = np.r_[dog[kal], np.full(4 * n, t)]; dolu = np.r_[dolu[kal], np.full(4 * n, 99.0)]
                    hiz = np.r_[hiz[kal], yh]
        yuz = np.zeros(4); kalan = np.full(4, 999)
        if kd[0] > 0:
            ic = np.where(dolu < 90, 1.0, (r - R0) / (RSON - R0))
            pay = (kd - 1 + ic) / SON * (ks / (BS / 2)) ** 2
            yuz = np.bincount(kq, pay, 4)
            if (kd == SON).all(): kalan = np.bincount(kq[dolu > 90], minlength=4)
            for q in range(4):
                if q not in biten and (dolu[kq == q] < 90).all() and (kd[kq == q] == SON).all():
                    biten[q] = t
            if biten and bitis is None:
                bitis = t; kazanan = min(biten, key=biten.get)
                donuk = np.minimum(yuz, 0.999); donuk[kazanan] = 1.0; dkal = kalan           # skor bitiş anında donar
            if bitis is not None: yuz, kalan = donuk, dkal
        kare.append(dict(kx=kx.astype(np.float32), ky=ky.astype(np.float32), ks=ks.astype(np.float32), kq=kq.copy(),
                         x=(kx + p[:, 0] * ks).astype(np.float32), y=(ky + p[:, 1] * ks).astype(np.float32), r=(r * ks).astype(np.float32),
                         vur=(t - vur).astype(np.float32), dog=(t - dog).astype(np.float32), dolu=(dolu < 90), yuz=yuz, kalan=kalan))
        f += 1
        if t > 60: raise SystemExit("yarış 60 sn'de bitmedi; başka tohum dene")
    return kare, olay, bitis, kazanan


@njit(cache=True, fastmath=True)
def kutu_ciz(img, kx, ky, ks, c, parla):
    """Yuvarlak köşeli camsı hücreler; duvara vurunca kenar parlar."""
    for i in range(len(kx)):
        s = ks[i]; bos = 1.0 + min(6.0, s * 0.010); y2 = s / 2 - bos; kos = min(34.0, s * 0.16); kal = 1.0 + min(3.4, s * 0.008)
        for py in range(int(ky[i] - s / 2), int(ky[i] + s / 2) + 1):
            for px in range(int(kx[i] - s / 2), int(kx[i] + s / 2) + 1):
                dx, dy = abs(px + 0.5 - kx[i]) - (y2 - kos), abs(py + 0.5 - ky[i]) - (y2 - kos)
                u = math.sqrt(max(dx, 0.0) ** 2 + max(dy, 0.0) ** 2) + min(max(dx, dy), 0.0) - kos
                if u > 0.5: continue
                kap = min(1.0, 0.5 - u)
                kenar = min(1.0, max(0.0, (u + kal + 0.5)))
                ic = 0.045 + 0.05 * (py - ky[i] + s / 2) / s + 0.10 * parla[i]
                g = ic * (1 - kenar) + (0.26 + 0.95 * parla[i]) * kenar
                g += 0.16 * parla[i] * math.exp(u / (0.05 * s + 2))
                for k in range(3):
                    img[py, px, k] = img[py, px, k] * (1 - kap) + (c[i, k] * g + 0.004) * kap


def bolum_ciz(is_):
    yol, fps, f0, kare, palet, zemin, adlar, bitis, kazanan, metin, kucuk, snow = is_
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
                           "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-threads", "1", "-pix_fmt", "yuv420p", yol], stdin=subprocess.PIPE)
    cik = np.empty((H, W, 3), np.uint8); perde = np.ones(1)
    koseler = np.array([(BX, BY), (BX + BS, BY), (BX, BY + BS), (BX + BS, BY + BS)], float)
    hexler = [tuple(int(x) for x in (np.clip(p, 0, 1) ** (1 / 2.2) * 255)) for p in palet]
    for a, k in enumerate(kare):
        t = (f0 + a + 1) / fps
        img = zemin.astype(np.float32).copy()
        for (sx, sy, sr, sv, sf) in snow:
            yy = (sy + sv * t) % (H + 40) - 20; xx = sx + 22 * math.sin(t * 0.8 + sf)
            if BX - 8 < xx < BX + BS + 8 and BY - 8 < yy < BY + BS + 8 or yy < 380: continue
            y0, x0 = int(yy), int(xx); ya, yb, xa, xb = max(0, y0 - 9), min(H, y0 + 10), max(0, x0 - 9), min(W, x0 + 10)
            if ya >= yb or xa >= xb: continue
            gy, gx = np.mgrid[ya:yb, xa:xb]                                  # yumuşak kenarlı yuvarlak kar tanesi
            img[ya:yb, xa:xb] += (0.22 * np.clip(sr + 0.5 - np.hypot(gx - xx, gy - yy), 0, 1))[..., None].astype(np.float32)
        renk = np.where(k["kq"][:, None] < 0, 0.0, palet[np.maximum(k["kq"], 0)])
        if k["kq"][0] < 0:                                                   # ilk top dört rengin arasında gezer
            u = (t * 1.3) % 4; i = int(u); renk = (palet[i] * (1 - u % 1) + palet[(i + 1) % 4] * (u % 1))[None, :]
        renk = renk.astype(np.float32)
        parla = np.exp(-k["vur"] / 0.10) * np.where(k["dolu"], 0.35, 1.0) * np.clip(k["ks"] / 130, 0.35, 1) ** 0.5
        parla = np.maximum(parla, np.exp(-k["dog"] / 0.16) * 0.9)
        if k["kalan"].max() <= 40 and t <= bitis + 0.25:                     # son boş kutular göze çarpsın
            parla = np.where(k["dolu"], parla, np.maximum(parla, 0.75 + 0.25 * math.sin(t * 22)))
        dalga = None
        if t > bitis + 0.25:                                                 # kazananın rengi köşesinden bütün tahtaya yayılır
            dalga = (t - bitis - 0.25) * 1150
            u = np.hypot(k["kx"] - koseler[kazanan][0], k["ky"] - koseler[kazanan][1])
            g = np.clip((dalga - u) / 60, 0, 1)[:, None].astype(np.float32)
            renk = renk * (1 - g) + palet[kazanan].astype(np.float32) * g
            nabiz = 0.30 + 0.22 * math.exp(-((t - bitis - 0.25) % 0.9) / 0.25)            # kazanan tahta canlı kalsın
            parla = np.maximum(np.maximum(parla, np.exp(-((dalga - u) / 85) ** 2) * 1.2), nabiz * g[:, 0])
        kutu_ciz(img, k["kx"], k["ky"], k["ks"], np.maximum(renk, 0.02).astype(np.float32), parla.astype(np.float32))
        gol = np.zeros((H, W), np.float32)
        # sekişte hafif büyüyüp yerine oturan yarıçap
        nefes = 1 + 0.05 * np.exp(-k["vur"] / 0.05) * (k["r"] < 0.45 * k["ks"])
        ic = 1 - 2 * (1.0 + np.minimum(6.0, k["ks"] * 0.010)) / k["ks"]          # hücrenin içine sığdır, kenardan taşmasın
        X, Y = k["kx"] + (k["x"] - k["kx"]) * ic, k["ky"] + (k["y"] - k["ky"]) * ic
        bosluk = k["ks"] * ic / 2 - np.maximum(np.abs(X - k["kx"]), np.abs(Y - k["ky"]))
        rr = np.minimum(k["r"] * ic * nefes, bosluk)
        r2 = renk * (1 + 0.55 * parla[:, None]) if dalga else renk * (1 + 0.25 * np.exp(-k["vur"] / 0.08))[:, None]
        kureler(img, gol, X.astype(np.float32), Y.astype(np.float32), rr.astype(np.float32), r2.astype(np.float32),
                -400 + (t - bitis - 1.7) * 1500 if t > bitis + 1.7 else -9999.0)
        p8 = Image.fromarray((np.clip(img[::8, ::8] - 0.50, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))
        tonla(img, np.asarray(p8.resize((W, H), Image.BILINEAR)), perde, TON, cik)
        im = Image.fromarray(cik); d = ImageDraw.Draw(im)
        def yz(xy, m, boy, c=(255, 255, 255), kalin=True, en=1000, st=4):
            while yazi(boy, kalin).getlength(m) > en: boy -= 2
            d.text(xy, m, font=yazi(boy, kalin), fill=c, anchor="mm", stroke_width=st, stroke_fill=(0, 0, 0))
        n = len(k["ks"])
        if t < bitis + 0.25:
            yz((W / 2, 105), metin[0] if n == 1 else metin[1], 50, kalin=False, st=3)
            b = 1 + 0.16 * max(0.0, 1 - float(k["dog"].min()) / 0.18)
            yz((W / 2, 222), f"{n:,}", int(150 * b), st=5)
            yz((W / 2, 326), metin[2] if n > 1 else metin[3], 36, (200, 206, 224), False, st=2)
        else:
            b = 1 + 0.25 * max(0.0, 1 - (t - bitis - 0.25) / 0.25)
            yz((W / 2, 112), kucuk or metin[4], 50, kalin=False, st=3)
            yz((W / 2, 235), adlar[kazanan] + metin[5], int(112 * b), hexler[kazanan], en=960, st=6)
        if n > 1:
            for q in range(4):
                x = BX + 14 if q % 2 == 0 else BX + BS - 95                  # sağda uygulama düğmelerinden uzak dursun
                y = BY - 48 if q < 2 else BY + BS + 50
                v, kln = float(k["yuz"][q]), int(k["kalan"][q])
                m = "100%" if kln == 0 else f"{kln} {metin[6]}" if kln <= 40 else f"{min(99, int(v * 100))}%"
                d.text((x, y), m, font=yazi(56), fill=hexler[q], anchor="lm" if q % 2 == 0 else "rm", stroke_width=4, stroke_fill=(0, 0, 0))
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    if ff.wait(): raise RuntimeError("ffmpeg hatası")
    return yol


def ses_yap(yol, olay, bitis, sure, tohum):
    SR = 48000; rng = np.random.default_rng(tohum + 1)
    s = np.zeros((int(sure * SR) + 5 * SR, 2))
    def ekle(t0, sig, pan=0.5):
        i = int(max(0, t0) * SR); s[i:i + len(sig), 0] += sig * math.sqrt(1 - pan); s[i:i + len(sig), 1] += sig * math.sqrt(pan)
    bel = {}
    def can(yt, uz, son, g):
        a = (yt, uz, son)
        if a not in bel:
            t = np.arange(int(uz * SR)) / SR; fr = 261.63 * 2 ** (yt / 12)
            bel[a] = np.minimum(1, t / 0.003) * np.minimum(1, (uz - t) / 0.01) * (np.sin(2 * np.pi * fr * t) * np.exp(-son * t)
                     + 0.32 * np.sin(4 * np.pi * fr * t) * np.exp(-son * 2 * t) + 0.10 * np.sin(6.02 * np.pi * fr * t) * np.exp(-son * 3 * t))
        return bel[a] * g
    t = np.arange(int(0.35 * SR)) / SR
    davul = np.sin(2 * np.pi * (46 * t + 5.5 * (1 - np.exp(-t * 26)))) * np.exp(-t * 10)
    pen = [0, 2, 4, 7, 9]
    kok = (0, 5, -3, 2)                                                      # her köşenin kendi sesi, aynı dizide
    son_ses = -1.0
    for (tt, tur, d, q, u, pan, n) in olay:
        pan = 0.15 + 0.7 * pan
        if tur == "bol":
            g = (0.75, 0.42, 0.22, 0.12, 0.07)[d]
            ekle(tt, davul * g, 0.5)
            for j, a in enumerate((0, 4, 7, 12)): ekle(tt + 0.028 * j, can(12 + a, 1.0, 5, g * 0.30), pan)
        else:
            if d >= 3 and tt - son_ses < 0.012: continue
            son_ses = tt
            b = int(u * 12); yt = pen[(b + max(q, 0)) % 5] + 12 * ((b + max(q, 0)) // 5) + (0, 0, 7, 12, 12, 12)[d]
            ekle(tt, can(yt, (0.9, 0.6, 0.35, 0.22, 0.16, 0.13)[d], (5, 7, 12, 18, 24, 30)[d], (0.34, 0.26, 0.17, 0.11, 0.075, 0.06)[d]), pan)
    # finale doğru yükselen zemin
    g0 = bitis * 0.55; m = int((bitis - g0) * SR); u = np.arange(m) / m; faz = 2 * np.pi * np.cumsum(65.4 * 2 ** (u * 1.0)) / SR
    ekle(g0, 0.13 * u ** 1.6 * (np.sin(faz) + 0.5 * np.sin(2 * faz) + 0.3 * np.sin(3 * faz)))
    ekle(bitis + 0.02, davul * 0.8)
    for j, a in enumerate((0, 4, 7, 12, 16, 19, 24, 28)): ekle(bitis + 0.25 + 0.07 * j, can(12 + a, 2.6, 1.7, 0.18), 0.15 + 0.1 * j)
    for a in (-24, -12, 0, 4, 7): ekle(bitis + 0.25, can(a, 4.2, 0.8, 0.14))
    s = s[:int(sure * SR)]
    s = np.tanh(s / np.percentile(np.abs(s), 99.7) * 0.95) * 0.50
    k = int(0.4 * SR); s[-k:] *= np.linspace(1, 0, k)[:, None]
    with wave.open(yol, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((s * 32767).astype(np.int16).tobytes())


def ana():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--tohum", type=int, default=7)
    ap.add_argument("--tema", choices=["normal", "yilbasi"], default="normal")
    ap.add_argument("--final-yazi", default="", help="finalde kazananın üstündeki küçük satır")
    ap.add_argument("--dil", choices=["en", "tr"], default="en")
    ap.add_argument("--fps", type=int, default=60, choices=[30, 60])
    ap.add_argument("--onizleme", action="store_true")
    a = ap.parse_args()
    rng = np.random.default_rng(a.tohum + 99); en = a.dil == "en"
    liste = YILBASI if a.tema == "yilbasi" else PALET
    ad = list(rng.permutation(liste[rng.integers(len(liste))]))
    palet = np.array([dogrusal(RENK[x][0]) for x in ad])
    kare, olay, bitis, kaz = cekismeli(a.tohum, a.fps); NF = len(kare); sure = NF / a.fps
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    zemin = np.zeros((H, W, 3), np.float32) + np.array([0.006, 0.007, 0.014], np.float32)
    for q, (cx, cy) in enumerate(((0, 300), (W, 300), (0, 1650), (W, 1650))):  # köşe renklerinin yumuşak ışığı
        zemin += (np.exp(-(((xx - cx) / 520) ** 2 + ((yy - cy) / 520) ** 2))[..., None] * palet[q] * 0.045).astype(np.float32)
    zemin *= (1 + rng.normal(0, 0.05, (H, W, 1))).astype(np.float32)         # bant oluşmasın
    kar = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(2, 5), rng.uniform(50, 130), rng.uniform(0, 6)) for _ in range(70)] if a.tema == "yilbasi" else []
    adlar = [x.upper() if en else RENK[x][1] for x in ad]
    metin = ("FILL THE BOX, IT SPLITS IN 4", "WHICH CORNER FILLS UP FIRST?", "BALLS", "EVERY BOUNCE = BIGGER", "1,024 BALLS LATER", " WINS!", "LEFT") if en else \
            ("KUTU DOLUNCA 4'E BÖLÜNÜR", "HANGİ KÖŞE ÖNCE DOLAR?", "TOP", "HER SEKİŞTE BÜYÜR", "1.024 TOP SONRA", " KAZANDI!", "KALDI")
    tmp = tempfile.mkdtemp()
    ortak = lambda yol, f0, f1: (yol, a.fps, f0, kare[f0:f1], palet, zemin, adlar, bitis, kaz, metin, a.final_yazi, kar)
    if a.onizleme:
        for i, t in enumerate((0.05, 1.5, 3.2, 7, 11, 15, 19, bitis - .5, bitis + .7, sure - .1)):
            f = min(NF - 1, int(t * a.fps)); q = bolum_ciz(ortak(os.path.join(tmp, "o.mp4"), f, f + 1))
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", q, "-frames:v", "1", f"{a.out}_{i:02d}.png"], check=True)
    else:
        isci = max(1, os.cpu_count() or 1); sinir = np.linspace(0, NF, isci * 5 + 1).astype(int)
        with ProcessPoolExecutor(isci) as ex:
            yollar = list(ex.map(bolum_ciz, [ortak(os.path.join(tmp, f"{i:03d}.mp4"), sinir[i], sinir[i + 1]) for i in range(isci * 5)]))
        with open(os.path.join(tmp, "l.txt"), "w") as fl: fl.writelines(f"file '{p}'\n" for p in yollar)
        ses_yap(os.path.join(tmp, "a.wav"), olay, bitis, sure, a.tohum)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "l.txt"), "-i", os.path.join(tmp, "a.wav"),
                        "-c:v", "copy", "-af", "lowpass=f=15000,alimiter=limit=0.6:level=false", "-c:a", "aac", "-b:a", "192k", "-shortest",
                        "-movflags", "+faststart", a.out], check=True)
    print(f"Hazır: {a.out}  (süre {sure:.1f} sn, bitiş {bitis:.1f} sn, kazanan {ad[kaz]}, yüzdeler {[int(100 * v) for v in kare[int(bitis * a.fps) - 1]['yuz']]})")


if __name__ == "__main__":
    ana()
