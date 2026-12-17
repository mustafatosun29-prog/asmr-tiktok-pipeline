#!/usr/bin/env python3
"""Renk yarışı: kullanıcının 2. örneğinden esinlenen, kuşbakışı labirent yarışı (ücretsiz, kodla).

Renkli kareler başlangıç alanından seker, dar şeritlere girer, şerit ağzındaki tuğlaları çarpa çarpa
kırar (her tuğlanın üstünde kalan can yazar), üstteki salona çıkar. Salonu bitiş koridorundan ayıran
koyu kapı zamanla geri çekilir; kapı açılınca dama bayraklı bitişe ilk değen renk kazanır. Kazanan
büyük yazıyla duyurulur, konfeti saçılır.

Düzen her tohumda değişir (şerit sayısı, hangi şeritte alt tuğla var, tuğla canları, bitişin sol ya da
sağda olması, kapının açılma anı). Ses tamamen sentezlenir: geri sayım bipleri, duvarda tık, tuğlada
tok vuruş, kırılmada çatırtı ve çan, kapıda yükselen ton, kazanınca arpej.

Kullanım:
  sim_yaris.py <cikti.mp4> [--sure 60] [--tohum 7] [--renk 4] [--baslik "WHICH COLOR WINS?"]
               [--dil en|tr] [--tema normal|yilbasi] [--final-yazi ""]
--sure hedeftir: kapı yaklaşık bu sürenin %55-75'inde açılır, video kazanandan ~4 sn sonra biter.
Hiçbir koşulda --sure + 30 sn'yi geçmez (takılırsa bitişe en yakın renk kazanır).
"""
import argparse, math, os, subprocess, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--sure", type=float, default=60)
ap.add_argument("--tohum", type=int, default=7)
ap.add_argument("--renk", type=int, default=4, choices=[2, 3, 4, 5])
ap.add_argument("--baslik", default=None)
ap.add_argument("--dil", choices=["en", "tr"], default="en")
ap.add_argument("--tema", choices=["normal", "yilbasi"], default="normal")
ap.add_argument("--final-yazi", default="")
ap.add_argument("--geri-sayim", type=float, default=0.0, help="başta geri sayım sn (0: yarış ilk karede başlar)")
a = ap.parse_args()
rng = np.random.default_rng(a.tohum)

W, H, FPS = 1080, 1920, 30
SUB = 8
DT = 1 / FPS / SUB
S = 40                       # kare boyu
HIZ = 560.0
GERI_SAYIM = a.geri_sayim
L, R, TOP, BOT = 110, 970, 330, 1640
YIL = a.tema == "yilbasi"

if YIL:
    ZEMIN, CERCEVE, PIST, DUVAR = (6, 10, 24), (24, 36, 62), (232, 240, 247), (40, 56, 92)
    TUGLA, TUGLA_CIZGI, KAPI = (190, 40, 50), (240, 200, 90), (10, 14, 30)
    RENKLER = [((220, 40, 50), "RED", "KIRMIZI"), ((30, 170, 90), "GREEN", "YEŞİL"),
               ((240, 190, 40), "GOLD", "ALTIN"), ((80, 160, 240), "ICE", "BUZ"),
               ((170, 90, 220), "PURPLE", "MOR")]
    DAMA = [(255, 255, 255), (220, 170, 40)]
else:
    ZEMIN, CERCEVE, PIST, DUVAR = (0, 0, 0), (140, 140, 140), (222, 222, 218), (140, 140, 140)
    TUGLA, TUGLA_CIZGI, KAPI = (30, 120, 80), (20, 80, 52), (40, 42, 52)
    RENKLER = [((40, 90, 230), "BLUE", "MAVİ"), ((225, 40, 40), "RED", "KIRMIZI"),
               ((245, 200, 20), "YELLOW", "SARI"), ((20, 140, 80), "GREEN", "YEŞİL"),
               ((150, 70, 210), "PURPLE", "MOR")]
    DAMA = [(255, 255, 255), (0, 0, 0)]
baslik = a.baslik or ("WHICH COLOR WINS?" if a.dil == "en" else "HANGİ RENK KAZANIR?")

# ---- Düzen ----
sol_bitis = bool(rng.integers(2))
KOR_ALT = TOP + 130                       # koridorun altı
duvar = []                                # sabit katı dikdörtgenler (x0, y0, x1, y1)
duvar += [(0, 0, L, H), (R, 0, W, H), (0, 0, W, TOP), (0, BOT, W, H)]
KAPI_G = 140
if sol_bitis:
    bitis = (L, TOP, L + 120, KOR_ALT)
    duvar.append((L, KOR_ALT, R - KAPI_G, KOR_ALT + 30))
    kapi0, kapi1 = R - KAPI_G, R           # kapı sola değil sağa doğru çekilir
else:
    bitis = (R - 120, TOP, R, KOR_ALT)
    duvar.append((L + KAPI_G, KOR_ALT, R, KOR_ALT + 30))
    kapi0, kapi1 = L, L + KAPI_G
SALON_ALT = KOR_ALT + 30 + int(rng.uniform(150, 200))
SERIT_ALT = BOT - int(rng.uniform(240, 300))
N = int(rng.integers(4, 7))
LW = 72
PW = (R - L - N * LW) / (N - 1)
serit_x = [L + i * (LW + PW) for i in range(N)]
for i in range(N - 1):
    duvar.append((serit_x[i] + LW, SALON_ALT, serit_x[i + 1], SERIT_ALT))
TH = 42
tuglalar = []                              # [x0, y0, x1, y1, can, can0, catlak_listesi]
for i, x in enumerate(serit_x):
    can = int(rng.integers(3, 7))
    tuglalar.append([x, SALON_ALT, x + LW, SALON_ALT + TH, can, can, []])
    if rng.random() < 0.6:
        can = int(rng.integers(2, 5))
        tuglalar.append([x, SERIT_ALT - TH, x + LW, SERIT_ALT, can, can, []])

# ---- Yarışçılar ----
K = a.renk
ren = [RENKLER[i] for i in rng.permutation(len(RENKLER))[:K]]
pos = np.zeros((K, 2)); vel = np.zeros((K, 2))
for k in range(K):
    pos[k] = [L + 60 + k * (R - L - 160) / max(1, K - 1), BOT - 110 - rng.uniform(0, 60)]
    ang = rng.uniform(-2.6, -0.5)
    vel[k] = [math.cos(ang) * HIZ, math.sin(ang) * HIZ]
iz = [[] for _ in range(K)]
puan = [0] * K

T_KAPI = a.sure * rng.uniform(0.55, 0.75)
T_ZAYIF = a.sure * 0.5
son_zayif = T_ZAYIF
T_YON = a.sure * 0.5
T_SON = a.sure + 30
kazanan, kazan_kare = None, None
olaylar = []          # (zaman, tür, k)
parca = []            # [x, y, vx, vy, renk, ömür, boy]
kar = rng.uniform([0, 0], [W, H], size=(80, 2)) if YIL else None

def kapi_x():
    """Kapının o anki dikdörtgeni (None: tamamen açık)."""
    t = zaman
    p = min(1.0, max(0.0, (t - T_KAPI) / 5.0))
    if p >= 1:
        return None
    w = KAPI_G * (1 - p)
    if sol_bitis:
        return (kapi1 - w, KOR_ALT, kapi1, KOR_ALT + 30)
    return (kapi0, KOR_ALT, kapi0 + w, KOR_ALT + 30)

def engeller():
    e = [(r, None) for r in duvar]
    e += [((b[0], b[1], b[2], b[3]), b) for b in tuglalar if b[4] > 0]
    g = kapi_x()
    if g:
        e.append((g, "kapi"))
    return e

def hedef(p):
    x, y = p[0] + S / 2, p[1] + S / 2
    if y < KOR_ALT:
        return np.array([(bitis[0] + bitis[2]) / 2, (bitis[1] + bitis[3]) / 2])
    if y < SALON_ALT:
        gx = (kapi0 + kapi1) / 2
        return np.array([gx, KOR_ALT - 40])
    if y < SERIT_ALT:
        return np.array([x, SALON_ALT - 60])
    acik = [sx + LW / 2 for sx in serit_x]
    gx = min(acik, key=lambda c: abs(c - x))
    return np.array([gx, SERIT_ALT - 60])

def sek(k, eksen):
    """Seken hızı hafifçe çevir, eksene yapışmasın."""
    v = vel[k].copy()
    v[eksen] = -v[eksen]
    ang = math.atan2(v[1], v[0]) + rng.uniform(-0.18, 0.18)
    v = np.array([math.cos(ang), math.sin(ang)]) * HIZ
    for e in (0, 1):
        if abs(v[e]) < 0.22 * HIZ:
            v[e] = math.copysign(0.22 * HIZ, v[e] if v[e] != 0 else 1)
    vel[k] = v / np.linalg.norm(v) * HIZ

def patlat(b, renk_):
    for _ in range(26):
        ang = rng.uniform(0, 2 * np.pi); sp = rng.uniform(120, 520)
        parca.append([rng.uniform(b[0], b[2]), rng.uniform(b[1], b[3]), math.cos(ang) * sp,
                      math.sin(ang) * sp, renk_, 1.0, rng.uniform(6, 14)])

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
F_BAS, F_KUC, F_BUY, F_SAY = (ImageFont.truetype(FB, 64), ImageFont.truetype(FB, 26),
                              ImageFont.truetype(FB, 104), ImageFont.truetype(FB, 260))

def zemin_ciz():
    img = Image.new("RGB", (W, H), ZEMIN)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([L - 44, TOP - 44, R + 44, BOT + 44], 36, fill=CERCEVE)
    d.rectangle([L, TOP, R, BOT], fill=PIST)
    for r in duvar[4:]:
        d.rectangle(r, fill=DUVAR, outline=(60, 60, 60) if not YIL else (20, 28, 50), width=2)
    hx = 6; hy = 4
    cw = (bitis[2] - bitis[0]) / hx; ch = (bitis[3] - bitis[1]) / hy
    for i in range(hx):
        for j in range(hy):
            d.rectangle([bitis[0] + i * cw, bitis[1] + j * ch, bitis[0] + (i + 1) * cw, bitis[1] + (j + 1) * ch],
                        fill=DAMA[(i + j) % 2])
    d.text((W / 2, 170), baslik, font=F_BAS, fill=(255, 255, 255), anchor="mm")
    return img

ZEMIN_IMG = zemin_ciz()

def tugla_ciz(d, b):
    x0, y0, x1, y1, can, can0, cat = b
    d.rectangle([x0, y0, x1, y1], fill=TUGLA, outline=TUGLA_CIZGI, width=2)
    if YIL:   # hediye kutusu kurdelesi
        mx = (x0 + x1) / 2; my = (y0 + y1) / 2
        d.rectangle([mx - 4, y0, mx + 4, y1], fill=TUGLA_CIZGI)
        d.rectangle([x0, my - 4, x1, my + 4], fill=TUGLA_CIZGI)
    else:
        for row in range(3):
            yy = y0 + row * (y1 - y0) / 3
            d.line([x0, yy, x1, yy], fill=TUGLA_CIZGI, width=2)
            off = 0 if row % 2 == 0 else (x1 - x0) / 4
            for c in range(3):
                xx = x0 + off + c * (x1 - x0) / 2
                if x0 < xx < x1:
                    d.line([xx, yy, xx, yy + (y1 - y0) / 3], fill=TUGLA_CIZGI, width=2)
    for c in cat:
        d.line(c, fill=(15, 15, 15), width=2)
    d.text(((x0 + x1) / 2, (y0 + y1) / 2), str(can), font=F_KUC, fill=(255, 255, 255), anchor="mm",
           stroke_width=2, stroke_fill=(0, 0, 0))

tmp = tempfile.mkdtemp()
vpath = os.path.join(tmp, "v.mp4")
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                       "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                       "-pix_fmt", "yuv420p", "-crf", "20", vpath], stdin=subprocess.PIPE)
for i in range(int(GERI_SAYIM)):
    olaylar.append((float(i), "bip", 0))
olaylar.append((GERI_SAYIM, "basla", 0))
olaylar.append((T_KAPI, "kapi", 0))
f = 0
zaman = 0.0
while True:
    t = f / FPS
    if kazanan is None and t >= GERI_SAYIM:
        if t >= son_zayif:              # geç kalınırsa tuğlalar kendiliğinden çatlar (her 2 sn'de 1 can)
            son_zayif += 2.0
            for b in tuglalar:
                if b[4] > 1:
                    b[4] -= 1
                    cx = rng.uniform(b[0] + 8, b[2] - 8)
                    b[6].append([cx, b[1] + 3, cx + rng.uniform(-14, 14), b[3] - 3])
                    olaylar.append((t, "tok", 0))
        guc = min(1.0, max(0.0, (t - T_YON) / (a.sure * 0.5))) * 900.0
        for s in range(SUB):
            zaman = t + s * DT
            eng = engeller()
            for k in range(K):
                if guc > 0:
                    yon = hedef(pos[k]) - (pos[k] + S / 2)
                    n = np.linalg.norm(yon)
                    if n > 1:
                        v = vel[k] + yon / n * guc * DT
                        vel[k] = v / np.linalg.norm(v) * HIZ
                for eksen in (0, 1):
                    pos[k][eksen] += vel[k][eksen] * DT
                    for r, kaynak in eng:
                        if kaynak is not None and not isinstance(kaynak, str) and kaynak[4] <= 0:
                            continue
                        if (pos[k][0] < r[2] and pos[k][0] + S > r[0] and pos[k][1] < r[3] and pos[k][1] + S > r[1]):
                            if vel[k][eksen] > 0:
                                pos[k][eksen] = r[eksen] - S - 0.01
                            else:
                                pos[k][eksen] = r[eksen + 2] + 0.01
                            sek(k, eksen)
                            if kaynak is None or kaynak == "kapi":
                                olaylar.append((zaman, "tik", k))
                            else:
                                kaynak[4] -= 1
                                puan[k] += 1
                                if kaynak[4] <= 0:
                                    olaylar.append((zaman, "kir", k))
                                    patlat(kaynak, TUGLA)
                                else:
                                    olaylar.append((zaman, "tok", k))
                                    cx = rng.uniform(kaynak[0] + 8, kaynak[2] - 8)
                                    kaynak[6].append([cx, kaynak[1] + 3, cx + rng.uniform(-14, 14), kaynak[3] - 3])
                            break
            for i in range(K):                       # yarışçılar birbirine çarpar
                for j in range(i + 1, K):
                    d = (pos[j] + S / 2) - (pos[i] + S / 2)
                    if abs(d[0]) < S and abs(d[1]) < S:
                        # Çarpışan kareler birbirinden ayrılıp zıt yönlere seker (yapışık gitmezler)
                        e = 0 if S - abs(d[0]) < S - abs(d[1]) else 1
                        yon = 1.0 if d[e] >= 0 else -1.0
                        ort = (S - abs(d[e])) / 2 + 0.5
                        pos[i][e] -= yon * ort; pos[j][e] += yon * ort
                        if vel[i][e] * yon > 0 or vel[j][e] * yon < 0:
                            olaylar.append((zaman, "tik", i))
                        vel[i][e] = -yon * abs(vel[i][e]); vel[j][e] = yon * abs(vel[j][e])
            for k in range(K):
                if (pos[k][0] < bitis[2] and pos[k][0] + S > bitis[0] and pos[k][1] < bitis[3]
                        and pos[k][1] + S > bitis[1]):
                    kazanan = k
                    break
            if kazanan is None and zaman >= T_SON:
                hb = np.array([(bitis[0] + bitis[2]) / 2, (bitis[1] + bitis[3]) / 2])
                kazanan = int(np.argmin([np.linalg.norm(p + S / 2 - hb) for p in pos]))
            if kazanan is not None:
                kazan_kare = f
                olaylar.append((zaman, "kazan", kazanan))
                for _ in range(160):
                    ang = rng.uniform(0, 2 * np.pi); sp = rng.uniform(200, 900)
                    col = ren[kazanan][0] if rng.random() < 0.5 else RENKLER[rng.integers(len(RENKLER))][0]
                    parca.append([W / 2, H * 0.45, math.cos(ang) * sp, math.sin(ang) * sp - 300,
                                  col, 1.0, rng.uniform(8, 18)])
                break
    zaman = t

    img = ZEMIN_IMG.copy()
    d = ImageDraw.Draw(img)
    for b in tuglalar:
        if b[4] > 0:
            tugla_ciz(d, b)
    g = kapi_x()
    if g:
        d.rectangle(g, fill=KAPI)
    for k in range(K):
        iz[k].append(pos[k].copy())
        iz[k] = iz[k][-9:]
        col = ren[k][0]
        for j, p in enumerate(iz[k][:-1]):
            q = (j + 1) / len(iz[k])
            sz = S * (0.25 + 0.45 * q)
            c2 = tuple(int(c * q + PIST[i] * (1 - q)) for i, c in enumerate(col))
            cx, cy = p[0] + S / 2, p[1] + S / 2
            d.rectangle([cx - sz / 2, cy - sz / 2, cx + sz / 2, cy + sz / 2], fill=c2)
    for k in range(K):
        x, y = pos[k]
        d.rectangle([x, y, x + S, y + S], fill=ren[k][0], outline=(20, 20, 20), width=3)
    yeni = []
    for p in parca:
        p[3] += 900 / FPS; p[0] += p[2] / FPS; p[1] += p[3] / FPS; p[2] *= 0.98
        p[5] -= 1 / (1.8 * FPS)
        if p[5] > 0 and -50 < p[1] < H + 50:
            s2 = p[6] * (0.5 + 0.5 * p[5])
            d.rectangle([p[0] - s2 / 2, p[1] - s2 / 2, p[0] + s2 / 2, p[1] + s2 / 2], fill=p[4])
            yeni.append(p)
    parca = yeni
    if kar is not None:
        kar[:, 1] = (kar[:, 1] + 1.4) % H
        kar[:, 0] = (kar[:, 0] + 0.5 * np.sin(t + kar[:, 1] / 80)) % W
        for x, y in kar:
            if not (L - 44 < x < R + 44 and TOP - 44 < y < BOT + 44):
                d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(200, 210, 230))
    # Alt şerit: renk başına kırdığı tuğla vuruşu
    cw = (R - L) / K
    for k in range(K):
        cx = L + cw * (k + 0.5)
        d.rectangle([cx - 18, BOT + 80, cx + 18, BOT + 116], fill=ren[k][0], outline=(255, 255, 255), width=2)
        d.text((cx, BOT + 150), str(puan[k]), font=F_KUC, fill=(230, 230, 230), anchor="mm")
    if t < GERI_SAYIM:
        d.text((W / 2, (SALON_ALT + SERIT_ALT) / 2), str(int(GERI_SAYIM) - int(t)), font=F_SAY, fill=(255, 255, 255),
               anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
    if kazanan is not None:
        al = min(1.0, (f - kazan_kare) / (0.4 * FPS))
        isim = ren[kazanan][1] if a.dil == "en" else ren[kazanan][2]
        yazi = f"{isim} WINS!" if a.dil == "en" else f"{isim} KAZANDI!"
        col = tuple(int(c * al + 255 * (1 - al)) for c in ren[kazanan][0])
        d.text((W / 2, H * 0.45), yazi, font=F_BUY, fill=col, anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
        if a.final_yazi:
            d.text((W / 2, H * 0.45 + 140), a.final_yazi, font=F_BUY, fill=(255, 255, 255), anchor="mm",
                   stroke_width=8, stroke_fill=(0, 0, 0))
    ff.stdin.write(img.tobytes())
    f += 1
    if kazan_kare is not None and f >= kazan_kare + int(2.8 * FPS):
        break
ff.stdin.close(); ff.wait()
sure = f / FPS

# ---- Ses ----
SR = 48000
audio = np.zeros(int(sure * SR) + 3 * SR)
def nz(n):
    return np.diff(np.concatenate([[0], rng.normal(0, 1, n)]))
def ton(fr, dur, dec, harm=((1, 1),)):
    tt = np.arange(int(dur * SR)) / SR
    return sum(np.sin(2 * np.pi * fr * m * tt) * w for m, w in harm) * np.exp(-tt * dec)
kova = {}
PITCH = [1900, 2300, 2700, 3100, 3500]
for ts, tur, k in olaylar:
    i0 = int(ts * SR)
    if tur == "tik":
        kb = int(ts * 500)
        if kova.get(kb, 0) >= 3:
            continue
        kova[kb] = kova.get(kb, 0) + 1
        Ln = int(0.006 * SR); env = np.exp(-np.arange(Ln) / (0.0012 * SR))
        s = (nz(Ln) * 0.7 + ton(PITCH[k], 0.006, 0)[:Ln] * 0.4) * env * rng.uniform(0.25, 0.4)
    elif tur == "tok":
        s = ton(170, 0.12, 40) * 0.9
        Ln = int(0.03 * SR); s[:Ln] += nz(Ln) * np.exp(-np.arange(Ln) / (0.004 * SR)) * 0.6
    elif tur == "kir":
        Ln = int(0.25 * SR); tt = np.arange(Ln) / SR
        s = nz(Ln) * np.exp(-tt * 18) * 0.9 + ton(130, 0.25, 22) * 0.8
        s2 = ton(1567, 0.9, 5, ((1, 1), (2, 0.3), (3, 0.12))) * 0.35
        s = np.concatenate([s, np.zeros(len(s2) - len(s))]) + s2
    elif tur == "bip":
        s = ton(660, 0.25, 8) * 0.6
    elif tur == "basla":
        s = ton(1320, 0.45, 5, ((1, 1), (2, 0.3))) * 0.6
    elif tur == "kapi":
        tt = np.arange(int(5 * SR)) / SR
        fr = 180 + 260 * tt / 5
        s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * 0.25 * np.minimum(1, tt) * np.exp(-(tt - 4.5).clip(0) * 6)
    else:  # kazan: arpej
        s = np.zeros(int(2.6 * SR))
        for j, nt in enumerate([0, 4, 7, 12, 16]):
            p = ton(523.25 * 2 ** (nt / 12), 2.0, 2.2, ((1, 1), (2, 0.4), (3, 0.15))) * 0.45
            o = int(j * 0.11 * SR)
            s[o:o + len(p)] += p
    audio[i0:i0 + len(s)] += s[: len(audio) - i0]
audio = audio[: int(sure * SR)]
audio = np.tanh(audio / max(1e-9, np.percentile(np.abs(audio), 99.95)))
pcm = (np.repeat(audio[:, None], 2, axis=1) * 0.8 * 32767).astype(np.int16)
wpath = os.path.join(tmp, "a.wav")
with wave.open(wpath, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vpath, "-i", wpath, "-c:v", "copy",
                "-af", "lowpass=f=14000,aresample=192000,alimiter=limit=0.5:level=false,aresample=48000",
                "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out], check=True)
isim = ren[kazanan][1]
print(f"Hazır: {a.out}  (süre: {sure:.1f} sn, kazanan: {isim}, kapı: {T_KAPI:.1f} sn, şerit: {N})")
