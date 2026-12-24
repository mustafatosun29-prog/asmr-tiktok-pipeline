#!/usr/bin/env python3
"""Katlama: tek bir top her vuruşta ikiye bölünür (1, 2, 4 ... 4096), ekranı doldurur ve toplar yerine
oturunca gizli bir resim ortaya çıkar. Toplar ışıklı küre olarak çizilir, müzik vuruşlara bağlıdır.

Önce fizik çalışır, her topun son yeri öğrenilir; top baştan beri o yerdeki resim rengini taşır.
Resimler bu dosyada kodla çizilir, dışarıdan görsel kullanılmaz.

  sim_katlama.py <cikti.mp4> [--tohum 7] [--resim oto|gunbatimi|gezegen|kalp|kedi|karpuz|roket|cicek|mantar|agac|kardanadam|hediye]
                 [--tema normal|yilbasi] [--final-yazi ...] [--dil en|tr] [--fps 60] [--onizleme]
numba gerekir (yoksa ücretsiz olarak pip ile kurulur).
"""
import argparse, math, os, subprocess, sys, tempfile, wave
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
try:
    from numba import njit
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "numba"], check=True)
    from numba import njit

W, H = 1080, 1920
KAT = 12                                   # 2**12 = 4096 top
R0, RS = 180.0, 10.55                      # ilk ve son yarıçap
UST = 360                                  # yazı alanı: dolum bunun altında kalır
KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "font")
RESIM = {"gunbatimi": ("A SUNSET", "GÜN BATIMI"), "gezegen": ("A PLANET", "GEZEGEN"), "kalp": ("A HEART", "KALP"),
         "kedi": ("A CAT", "KEDİ"), "karpuz": ("A WATERMELON", "KARPUZ"), "roket": ("A ROCKET", "ROKET"),
         "cicek": ("A FLOWER", "ÇİÇEK"), "mantar": ("A MUSHROOM", "MANTAR"), "agac": ("A CHRISTMAS TREE", "YILBAŞI AĞACI"),
         "kardanadam": ("A SNOWMAN", "KARDAN ADAM"), "hediye": ("A GIFT", "HEDİYE")}
KIS = ("agac", "kardanadam", "hediye")


# ------------------------------------------------------------------ resimler
def resim_ciz(ad):
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    def zemin(ust, alt):
        t = np.linspace(0, 1, H)[:, None, None]
        im.paste(Image.fromarray(np.broadcast_to(np.array(ust) * (1 - t) + np.array(alt) * t, (H, W, 3)).astype(np.uint8)))
    def daire(x, y, r, c, ry=None):
        d.ellipse([x - r, y - (ry or r), x + r, y + (ry or r)], fill=c)
    cx, cy = W / 2, 1080
    if ad == "gunbatimi":
        for i, c in enumerate([(62, 28, 110), (118, 36, 130), (196, 48, 118), (244, 92, 84), (255, 146, 60), (255, 198, 84)]):
            d.rectangle([0, 330 + i * 150 if i else 0, W, H], fill=c)
        daire(cx, 1150, 250, (255, 244, 170))
        d.rectangle([0, 1230, W, H], fill=(20, 60, 130))
        for i, (y, w) in enumerate([(1262, 230), (1322, 180), (1382, 205), (1442, 140), (1502, 165), (1562, 95), (1622, 120)]):
            d.rectangle([cx - w, y, cx + w, y + 27], fill=(255, 190, 90))
        d.polygon([(0, 1230), (0, 1060), (150, 990), (330, 1130), (420, 1230)], fill=(48, 22, 84))
        d.polygon([(W, 1230), (W, 1010), (930, 960), (780, 1110), (690, 1230)], fill=(48, 22, 84))
    elif ad == "gezegen":
        zemin((44, 60, 170), (96, 48, 176))
        g = np.random.default_rng(3)
        for _ in range(34):
            daire(g.uniform(0, W), g.uniform(UST, H), 15, (235, 235, 255))
        halka = Image.new("RGBA", (W, H)); h = ImageDraw.Draw(halka)
        h.ellipse([cx - 480, cy - 150, cx + 480, cy + 150], outline=(255, 208, 120, 255), width=62)
        halka = halka.rotate(18, center=(cx, cy), resample=Image.BICUBIC)
        im.paste(halka, (0, 0), halka)
        daire(cx, cy, 300, (255, 120, 84))
        m = Image.new("L", (W, H)); ImageDraw.Draw(m).ellipse([cx - 300, cy - 300, cx + 300, cy + 300], fill=255)
        s = Image.new("RGB", (W, H), (255, 120, 84)); sd = ImageDraw.Draw(s)
        for y0, y1, c in ((-300, -190, (255, 176, 110)), (-110, -40, (222, 74, 86)), (40, 120, (255, 160, 100)), (200, 300, (190, 56, 96))):
            sd.rectangle([0, cy + y0, W, cy + y1], fill=c)
        s = s.rotate(18, center=(cx, cy)); im.paste(s, (0, 0), m)
        on = np.array(halka); on[:, :, 3][np.add.outer(np.arange(H) - cy, -(np.arange(W) - cx) * -math.tan(math.radians(18))) < 0] = 0
        on = Image.fromarray(on); im.paste(on, (0, 0), on)
    elif ad == "kalp":
        zemin((255, 196, 214), (255, 150, 186))
        a = np.linspace(0, 2 * math.pi, 300)
        kx, ky = 16 * np.sin(a) ** 3, 13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)
        for k, c in ((31, (255, 255, 255)), (27, (226, 24, 66))):
            d.polygon([(cx + x * k, cy - 20 - y * k) for x, y in zip(kx, ky)], fill=c)
        daire(cx - 210, cy - 190, 62, (255, 130, 150), 48)
    elif ad == "kedi":
        zemin((30, 160, 170), (20, 110, 140))
        t, k = (255, 160, 56), (214, 104, 28)
        for s in (-1, 1):
            d.polygon([(cx + s * 380, cy - 480), (cx + s * 360, cy - 40), (cx + s * 90, cy - 270)], fill=t)
            d.polygon([(cx + s * 330, cy - 370), (cx + s * 325, cy - 170), (cx + s * 185, cy - 270)], fill=(255, 150, 160))
        daire(cx, cy + 30, 400, t, 350)
        for x in (-90, 0, 90):
            d.rounded_rectangle([cx + x - 24, cy - 330, cx + x + 24, cy - 170 + (0 if x else 40)], 24, fill=k)
        for s in (-1, 1):
            daire(cx + s * 170, cy - 20, 92, (255, 255, 255)); daire(cx + s * 170, cy - 20, 50, (20, 30, 40), 82)
            daire(cx + s * 75, cy + 170, 100, (255, 238, 214), 78)
            for q in (-1, 1):
                d.line([(cx + s * 230, cy + 165 + q * 18), (cx + s * 500, cy + 165 + q * 70)], fill=(255, 255, 255), width=22)
        d.polygon([(cx - 55, cy + 85), (cx + 55, cy + 85), (cx, cy + 145)], fill=(240, 70, 100))
    elif ad == "karpuz":
        zemin((40, 190, 220), (30, 140, 210))
        for r, c in ((500, (24, 120, 60)), (450, (200, 240, 170)), (415, (240, 50, 70))):
            d.pieslice([cx - r, cy - 260 - r, cx + r, cy - 260 + r], 0, 180, fill=c)
        for x, y in ((-250, -170), (-85, -170), (85, -170), (250, -170), (-170, -50), (0, -50), (170, -50), (-85, 65), (85, 65)):
            daire(cx + x, cy + y, 27, (30, 16, 24), 44)
    elif ad == "roket":
        zemin((36, 70, 180), (120, 60, 190))
        g = np.random.default_rng(5)
        for _ in range(30):
            daire(g.uniform(0, W), g.uniform(UST, H), 15, (255, 240, 190))
        d.polygon([(cx - 130, cy + 270), (cx + 130, cy + 270), (cx, cy + 620)], fill=(255, 130, 30))
        d.polygon([(cx - 75, cy + 270), (cx + 75, cy + 270), (cx, cy + 480)], fill=(255, 235, 110))
        for s in (-1, 1):
            d.polygon([(cx + s * 150, cy + 20), (cx + s * 330, cy + 320), (cx + s * 140, cy + 260)], fill=(230, 50, 70))
        daire(cx, cy - 110, 190, (240, 244, 255), 430)
        m = Image.new("L", (W, H)); ImageDraw.Draw(m).ellipse([cx - 190, cy - 540, cx + 190, cy + 320], fill=255)
        ImageDraw.Draw(m).rectangle([0, cy - 330, W, H], fill=0); im.paste((230, 50, 70), (0, 0), m)
        daire(cx, cy - 130, 112, (90, 100, 140)); daire(cx, cy - 130, 80, (70, 200, 250))
    elif ad == "cicek":
        zemin((120, 210, 250), (170, 235, 250))
        d.rectangle([0, 1640, W, H], fill=(60, 170, 80))
        d.rectangle([cx - 26, cy, cx + 26, H], fill=(30, 130, 60))
        for s in (-1, 1):
            d.polygon([(cx, 1600), (cx + s * 260, 1440), (cx + s * 210, 1560)], fill=(30, 130, 60))
        for i in range(8):
            a = i * math.pi / 4
            daire(cx + 235 * math.cos(a), cy - 130 + 235 * math.sin(a), 128, (240, 60, 140) if i % 2 else (255, 110, 175))
        daire(cx, cy - 130, 150, (255, 205, 50)); daire(cx, cy - 130, 85, (235, 150, 30))
    elif ad == "mantar":
        zemin((60, 60, 130), (40, 100, 110))
        d.rectangle([0, 1600, W, H], fill=(50, 150, 70))
        d.rounded_rectangle([cx - 160, cy - 30, cx + 160, 1650], 90, fill=(255, 236, 206))
        d.pieslice([cx - 450, cy - 470, cx + 450, cy + 430], 180, 360, fill=(222, 40, 50))
        d.rounded_rectangle([cx - 450, cy - 60, cx + 450, cy + 40], 50, fill=(222, 40, 50))
        for x, y, r in ((0, -300, 95), (-260, -140, 78), (255, -130, 84), (-20, -70, 52), (-150, -330, 40)):
            daire(cx + x, cy + y, r, (255, 250, 245))
        for s in (-1, 1):
            daire(cx + s * 70, cy + 180, 26, (50, 40, 50), 42)
    elif ad == "kardanadam":
        zemin((60, 150, 230), (150, 210, 250))
        d.rectangle([0, 1660, W, H], fill=(214, 232, 250))
        for s in (-1, 1):
            d.line([(cx + s * 190, 1130), (cx + s * 430, 960)], fill=(120, 70, 36), width=36)
            d.line([(cx + s * 350, 1015), (cx + s * 440, 1060)], fill=(120, 70, 36), width=28)
        daire(cx, 1470, 300, (255, 255, 255)); daire(cx, 1130, 225, (255, 255, 255)); daire(cx, 830, 170, (255, 255, 255))
        d.rectangle([cx - 210, 680, cx + 210, 735], fill=(36, 34, 60)); d.rectangle([cx - 135, 500, cx + 135, 700], fill=(36, 34, 60))
        d.rectangle([cx - 135, 630, cx + 135, 682], fill=(230, 40, 60))
        d.rounded_rectangle([cx - 185, 945, cx + 185, 1015], 34, fill=(230, 40, 60)); d.rectangle([cx + 70, 980, cx + 140, 1200], fill=(230, 40, 60))
        for s in (-1, 1): daire(cx + s * 65, 805, 27, (30, 30, 50))
        d.polygon([(cx - 15, 840), (cx - 15, 890), (cx + 150, 875)], fill=(255, 130, 20))
        for y in (1100, 1190, 1400, 1500): daire(cx - 20, y, 26, (30, 30, 50))
    elif ad == "hediye":
        zemin((22, 130, 100), (30, 160, 120))
        d.rectangle([cx - 340, 1000, cx + 340, 1580], fill=(226, 36, 60)); d.rectangle([cx - 390, 860, cx + 390, 1010], fill=(250, 74, 90))
        d.rectangle([cx - 390, 1010, cx + 390, 1032], fill=(150, 16, 44)); d.rectangle([cx - 62, 860, cx + 62, 1580], fill=(255, 214, 70))
        for s in (-1, 1):
            d.polygon([(cx, 850), (cx + s * 330, 640), (cx + s * 330, 880)], fill=(255, 214, 70)); daire(cx + s * 300, 760, 122, (255, 214, 70))
            daire(cx + s * 270, 762, 58, (206, 146, 24))
        daire(cx, 830, 72, (255, 236, 140))
    else:                                                                    # agac
        zemin((30, 60, 160), (60, 110, 200))
        d.rectangle([0, 1640, W, H], fill=(240, 246, 255))
        d.rectangle([cx - 65, 1500, cx + 65, 1680], fill=(120, 72, 40))
        for y, w, h in ((600, 230, 330), (800, 330, 370), (1040, 430, 480)):
            d.polygon([(cx, y), (cx - w, y + h), (cx + w, y + h)], fill=(20, 140, 76))
        d.polygon([(cx + (105 if j % 2 == 0 else 46) * math.sin(j * math.pi / 5), 575 - (105 if j % 2 == 0 else 46) * math.cos(j * math.pi / 5)) for j in range(10)], fill=(255, 220, 60))
        for i, (x, y) in enumerate(((-70, 830), (80, 890), (-150, 1070), (30, 1090), (170, 1130), (-270, 1430), (-110, 1380), (60, 1420), (240, 1440), (-40, 1260), (120, 1290))):
            daire(cx + x, y, 33, [(255, 60, 70), (255, 210, 60), (90, 190, 255)][i % 3])
    return im


# ------------------------------------------------------------------ fizik (konum tabanlı)
@njit(cache=True, fastmath=True)
def adim(x, y, vx, vy, r, n, dt, g, tekrar, hucre, bas, sonraki, darbe):
    gc, gr = int(W / hucre) + 3, int((H + 2400) / hucre) + 3
    ox, oy = x[:n].copy(), y[:n].copy()
    for i in range(n):
        vy[i] += g * dt
        x[i] += vx[i] * dt; y[i] += vy[i] * dt
    for tk in range(tekrar):
        bas[:gc * gr] = -1
        for i in range(n):
            c = min(gc - 1, max(0, int(x[i] / hucre) + 1)); q = min(gr - 1, max(0, int((y[i] + 2400) / hucre) + 1))
            k = q * gc + c; sonraki[i] = bas[k]; bas[k] = i
        for i in range(n):
            c = min(gc - 1, max(0, int(x[i] / hucre) + 1)); q = min(gr - 1, max(0, int((y[i] + 2400) / hucre) + 1))
            for b in range(max(0, q - 1), min(gr, q + 2)):
                for a in range(max(0, c - 1), min(gc, c + 2)):
                    j = bas[b * gc + a]
                    while j >= 0:
                        if j > i:
                            dx, dy = x[i] - x[j], y[i] - y[j]; m = r[i] + r[j]; u2 = dx * dx + dy * dy
                            if u2 < m * m:
                                u = math.sqrt(u2) + 1e-6; it = (m - u) / u
                                wi = r[j] * r[j] / (r[i] * r[i] + r[j] * r[j])
                                x[i] += dx * it * wi; y[i] += dy * it * wi
                                x[j] -= dx * it * (1 - wi); y[j] -= dy * it * (1 - wi)
                        j = sonraki[j]
            if x[i] < r[i]: x[i] = r[i]
            if x[i] > W - r[i]: x[i] = W - r[i]
            if y[i] > H - r[i]: y[i] = H - r[i]
    for i in range(n):
        nx, ny = (x[i] - ox[i]) / dt, (y[i] - oy[i]) / dt
        dv = math.hypot(nx - vx[i], ny - vy[i])
        if dv > 260: darbe[0] += 1; darbe[1] += min(dv, 2500)
        if y[i] >= H - r[i] - 0.01 and vy[i] > 350: ny = -0.42 * vy[i]       # zemin sekmesi
        if x[i] <= r[i] + 0.01 and vx[i] < -200: nx = -0.5 * vx[i]
        if x[i] >= W - r[i] - 0.01 and vx[i] > 200: nx = -0.5 * vx[i]
        s = math.hypot(nx, ny)
        if s > 2600: nx *= 2600 / s; ny *= 2600 / s
        if s < 6: nx *= 0.6; ny *= 0.6                                     # yerine oturan titremesin
        vx[i], vy[i] = nx * 0.9994, ny * 0.9994


def simule(tohum, fps):
    rng = np.random.default_rng(tohum)
    N = 2 ** KAT
    x, y, vx, vy = (np.zeros(N) for _ in range(4))
    rr = np.zeros(N)                       # şu anki yarıçap
    rh = np.zeros(N); rb = np.zeros(N); rt = np.full(N, -9.0)               # hedef, başlangıç ve büyüme anı
    boy = np.clip(rng.normal(1, 0.045, N), 0.9, 1.1)
    x[0], y[0], vx[0], vy[0] = W * rng.uniform(0.40, 0.60), 620, rng.choice([-1, 1]) * 170, 300
    rh[0] = rb[0] = rr[0] = R0
    vurus = [0.60]
    for k in range(KAT - 1):
        vurus.append(vurus[-1] + 1.52 - 0.034 * k)
    bitis = vurus[-1] + 8.5
    q = (RS / R0) ** (1 / KAT)
    n, SUB = 1, int(480 / fps)
    dt = 1 / fps / SUB
    bas, sonraki = np.empty(400000, np.int64), np.empty(N, np.int64)
    bekle, kare, ses = [], [], []
    k = 0
    for f in range(int(bitis * fps)):
        t = f / fps
        if k < KAT and t >= vurus[k]:
            yay = 0 if k < 2 else 0.24
            bekle += [(t + rng.uniform(0, yay), i, k) for i in range(n)]
            k += 1
        kal = []
        for (tb, i, kk) in bekle:
            if tb > t:
                kal.append((tb, i, kk)); continue
            j = n; n += 1
            aci = rng.uniform(-0.5, 0.5) if kk < 3 else rng.uniform(0, 2 * math.pi)
            ux, uy = math.cos(aci), math.sin(aci)
            r = rr[i]
            yuk = (1500, 1450, 1400, 1300, 1250, 1200, 1150, 1100, 1050, 1000, 1000, 1500)[kk]
            itme = 380 if kk < 5 else 240
            x[j], y[j] = x[i] - ux * r * 0.5, y[i] - uy * r * 0.5
            x[i], y[i] = x[i] + ux * r * 0.5, y[i] + uy * r * 0.5
            vx0 = vx[i] * 0.5
            for b, s in ((i, 1), (j, -1)):
                vx[b] = vx0 + s * ux * itme + rng.normal(0, 90)
                vy[b] = -yuk * rng.uniform(0.35, 1.0)
                rb[b] = r * 0.5; rh[b] = R0 * q ** (kk + 1) * (boy[b] if kk > 5 else 1); rt[b] = t
        bekle = kal
        u = np.clip((t - rt[:n]) / 0.16, 0, 1); u = 1 - (1 - u) ** 3
        rr[:n] = rb[:n] + (rh[:n] - rb[:n]) * u
        d = np.zeros(2)
        for _ in range(SUB):
            adim(x, y, vx, vy, rr, n, dt, 2700.0, 2, 2.02 * rr[:n].max(), bas, sonraki, d)
        kare.append((x[:n].astype(np.float32), y[:n].astype(np.float32), rr[:n].astype(np.float32)))
        ses.append((d[0], d[1] / max(1, d[0]), float(rr[:n].mean())))
    return kare, ses, vurus


# ------------------------------------------------------------------ çizim
@njit(cache=True, fastmath=True)
def kureler(img, golge, x, y, r, renk, isik):
    """Işıklı küreler: yumuşak kutu ışığı yansıması, kenar parıltısı, alttan renkli yansıma."""
    for i in range(len(x)):
        R = r[i]; cr, cg, cb = renk[i, 0], renk[i, 1], renk[i, 2]
        for py in range(max(0, int(y[i] - R - 1)), min(H, int(y[i] + R + 2))):
            for px in range(max(0, int(x[i] - R - 1)), min(W, int(x[i] + R + 2))):
                dx, dy = px + 0.5 - x[i], py + 0.5 - y[i]
                u = math.sqrt(dx * dx + dy * dy)
                kap = R + 0.5 - u
                if kap <= 0: continue
                kap = min(1.0, kap)
                nx, ny = dx / R, dy / R
                nz = math.sqrt(max(0.0, 1 - nx * nx - ny * ny))
                dif = max(0.0, (-0.42 * nx - 0.62 * ny + 0.66 * nz + 0.25) / 1.25)
                alt = max(0.0, ny) * 0.16
                ao = 0.42 + 0.58 * nz
                k = (0.20 + 0.95 * dif) * ao + alt
                rx, ry, rz = 2 * nz * nx, 2 * nz * ny, 2 * nz * nz - 1       # yansıma yönü
                a, b = (rx + 0.62) / 0.30, (ry + 0.70) / 0.20                # büyük yumuşak kutu ışık
                m = max(abs(a), abs(b)); kutu = min(1.0, max(0.0, (1.15 - m) / 0.3)) if rz > -0.4 else 0.0
                kose = max(0.0, 0.80 * nx + 0.55 * ny)                       # sağ alttan ince kenar ışığı
                serit = kose ** 3 * (1 - nz) ** 2 * 0.55
                fr = (1 - nz) ** 4 * 0.34 * max(0.0, 0.6 - 0.6 * ny)
                sp = kutu * 0.80 + serit + fr
                bant = abs((px * 0.86 + py * 0.5) - isik)                   # finaldeki ışık süpürmesi
                if bant < 130: k *= 1 + 0.9 * (1 - bant / 130); sp += 0.25 * (1 - bant / 130) * nz
                for c, v in ((0, cr), (1, cg), (2, cb)):
                    img[py, px, c] = img[py, px, c] * (1 - kap) + (v * k + sp) * kap
                golge[py, px] = 1.0


_L = np.linspace(0, 8, 32769); _L = 1.12 * _L * (1 + _L / 6.0) / (1 + _L * 0.45)
TON = (np.clip(_L, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)                  # doğrusal ışıktan ekrana


@njit(cache=True, fastmath=True)
def zemin_koy(img, gol, gl, zemin):
    for y in range(H):
        for x in range(W):
            if gol[y, x] == 0:                                               # gölge 20 px sağa, 34 px aşağı düşer
                k = 1 - 0.62 * (gl[y - 34, x - 20] if y >= 34 and x >= 20 else 0.0)
                for c in range(3): img[y, x, c] = zemin[y, x, c] * k


@njit(cache=True, fastmath=True)
def tonla(img, isilti, perde, ton, cik):
    for y in range(H):
        p = perde[y] if y < len(perde) else 1.0
        for x in range(W):
            for c in range(3):
                v = (img[y, x, c] + isilti[y, x, c] * 0.00215686) * p
                cik[y, x, c] = ton[int(min(8.0, max(0.0, v)) * 4096)]


def yazi(boy, kalin=True):
    p = os.path.join(KOK, "Poppins-ExtraBold.ttf" if kalin else "Poppins-SemiBold.ttf")
    return ImageFont.truetype(p, boy)


def bolum_ciz(is_):
    yol, fps, f0, f1, kare, renk, zemin, ustyazi, sayilar, oturma, sonad, hedefyazi, kucuk = is_
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-threads", "1",
                           "-pix_fmt", "yuv420p", yol], stdin=subprocess.PIPE)
    ort = np.linspace(0, 1, UST + 60)
    cik = np.empty((H, W, 3), np.uint8)
    perde = np.clip((ort - 0.45) / 0.55, 0, 1) ** 2 * 0.78 + 0.22
    for f in range(f0, f1):
        t = f / fps
        x, y, r = kare[f - f0]
        gol = np.zeros((H, W), np.float32)
        img = np.zeros((H, W, 3), np.float32)
        isik = -400 + (t - oturma - 0.5) * 2300 if t > oturma + 0.5 else -9999.0
        kureler(img, gol, x, y, r, renk[:len(x)], isik)
        kay = Image.fromarray((gol * 255).astype(np.uint8)).reduce(8)
        gl = np.asarray(kay.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR), np.float32) / 255
        zemin_koy(img, gol, gl, zemin)
        p8 = Image.fromarray((np.clip(img[::8, ::8] - 0.62, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))
        tonla(img, np.asarray(p8.resize((W, H), Image.BILINEAR)), perde, TON, cik)
        im = Image.fromarray(cik); d = ImageDraw.Draw(im)
        n, tv = sayilar[f - f0]
        if t < oturma + 0.35:
            d.text((W / 2, 118), ustyazi if n < 256 else hedefyazi, font=yazi(50, False), fill=(255, 255, 255), anchor="mm",
                   stroke_width=3, stroke_fill=(0, 0, 0))
            b = 1 + 0.22 * max(0.0, 1 - tv / 0.22)
            d.text((W / 2, 232), f"{n:,}", font=yazi(int(150 * b)), fill=(255, 255, 255), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0))
        else:
            b = 1 + 0.25 * max(0.0, 1 - (t - oturma - 0.35) / 0.25)
            d.text((W / 2, 118), kucuk or f"{n:,}", font=yazi(56), fill=(255, 255, 255), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
            boy = 116
            while yazi(boy).getlength(sonad) > 940: boy -= 4
            d.text((W / 2, 235), sonad, font=yazi(int(boy * b)), fill=(255, 222, 89), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError("ffmpeg hatası")
    return yol


# ------------------------------------------------------------------ ses
def ses_yap(yol, ses, vurus, sure, fps, oturma, tohum):
    SR = 48000
    rng = np.random.default_rng(tohum + 1)
    s = np.zeros((int(sure * SR) + 4 * SR, 2))
    def ekle(t0, sig, pan=0.5):
        i = int(t0 * SR); m = min(len(sig), len(s) - i)
        if m > 0:
            s[i:i + m, 0] += sig[:m] * math.sqrt(1 - pan); s[i:i + m, 1] += sig[:m] * math.sqrt(pan)
    def can(fr, uz, son, g):
        t = np.arange(int(uz * SR)) / SR
        return g * np.minimum(1, t / 0.004) * (np.sin(2 * np.pi * fr * t) * np.exp(-son * t) + 0.35 * np.sin(2 * np.pi * 2.0 * fr * t) * np.exp(-son * 1.8 * t)
                                               + 0.12 * np.sin(2 * np.pi * 3.01 * fr * t) * np.exp(-son * 3 * t))
    t = np.arange(int(0.32 * SR)) / SR
    davul = 0.55 * np.sin(2 * np.pi * (48 * t + 5.5 * (1 - np.exp(-t * 26)))) * np.exp(-t * 11)
    # dört akorluk döngü; her katlamada melodi bir basamak çıkar
    akor = [(0, 4, 7), (-3, 0, 4), (-7, -3, 0), (-5, -1, 2)]
    melodi = [0, 4, 7, 9, 12, 14, 16, 19, 21, 24, 26, 28]
    for k, v in enumerate(vurus):
        ekle(v, davul)
        ekle(v, can(261.63 * 2 ** (melodi[k] / 12), 1.4, 3.4, 0.30))
        son_ = (vurus + [vurus[-1] + 1.2])[k + 1] - v
        for j, a in enumerate(akor[k % 4]):
            ekle(v + 0.01 * j, can(261.63 * 2 ** (a / 12), 1.7, 2.2, 0.085), 0.3 + 0.2 * j)
            ekle(v + son_ * (j + 1) / 4, can(523.25 * 2 ** (a / 12), 0.6, 7, 0.07), 0.75 - 0.25 * j)
    for f, (sayi, siddet, r) in enumerate(ses):                             # çarpma tıkırtıları: küçük top ince ses
        for _ in range(int(min(5, math.ceil(sayi / 9))) if sayi else 0):
            fr = min(3600, 210 * (R0 / max(r, 1)) ** 0.88) * rng.uniform(0.85, 1.18)
            t = np.arange(int(0.045 * SR)) / SR
            ekle(f / fps + rng.uniform(0, 1 / fps), min(1, siddet / 1300) * 0.055 * np.sin(2 * np.pi * fr * t) * np.exp(-t * 95), rng.uniform(0.15, 0.85))
    ekle(0.0, can(196.0, 1.2, 3.0, 0.22)); ekle(0.3, can(261.63, 0.9, 4.0, 0.16))                # açılış sessiz kalmasın
    g0 = vurus[-1] + 0.6; gs = oturma + 0.35 - g0                                               # cevaba kadar yükselen gerilim
    t = np.arange(int(gs * SR)) / SR
    faz = 2 * np.pi * np.cumsum(130.81 * 2 ** (t / gs)) / SR
    ekle(g0, 0.20 * (t / gs) ** 1.2 * np.minimum(1, (gs - t) / 0.03) * (np.sin(faz) + 0.5 * np.sin(1.5 * faz) + 0.35 * np.sin(2 * faz)))
    tt = g0
    while tt < oturma + 0.3:                                                                    # hızlanan tıkırtı
        u = (tt - g0) / gs
        ekle(tt, can(523.25 * 2 ** (math.floor(u * 12) / 12), 0.22, 16, 0.08 + 0.12 * u), 0.35 + 0.3 * (int(tt * 50) % 2))
        tt += 0.24 - 0.15 * u
    for j, a in enumerate((0, 4, 7, 12, 16, 19, 24)):
        ekle(oturma + 0.35 + 0.075 * j, can(523.25 * 2 ** (a / 12), 2.2, 2.0, 0.17), 0.2 + 0.1 * j)
    for a in (-24, -12, 0, 4, 7):
        ekle(oturma + 0.35, can(261.63 * 2 ** (a / 12), 3.6, 0.9, 0.13))
    s = s[:int(sure * SR)]
    s = np.tanh(s / np.percentile(np.abs(s), 99.8) * 0.95) * 0.62
    k = int(0.35 * SR); s[-k:] *= np.linspace(1, 0, k)[:, None]
    with wave.open(yol, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((s * 32767).astype(np.int16).tobytes())


def ana():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--tohum", type=int, default=7)
    ap.add_argument("--resim", default="oto", choices=["oto"] + list(RESIM))
    ap.add_argument("--tema", choices=["normal", "yilbasi"], default="normal")
    ap.add_argument("--final-yazi", default="", help="sonda cevabın üstündeki küçük satır; cevabın kendisi hep yazılır")
    ap.add_argument("--dil", choices=["en", "tr"], default="en")
    ap.add_argument("--fps", type=int, default=60, choices=[30, 60])
    ap.add_argument("--onizleme", action="store_true", help="yalnızca birkaç kareyi PNG olarak yazar")
    a = ap.parse_args()
    adlar = [k for k in RESIM if (k in KIS) == (a.tema == "yilbasi")]
    ad = a.resim if a.resim != "oto" else adlar[np.random.default_rng(a.tohum).integers(len(adlar))]
    en = a.dil == "en"
    kare, ses, vurus = simule(a.tohum, a.fps)
    x, y, r = kare[-1]
    # her top son yerindeki resim rengini taşır
    rs = np.asarray(resim_ciz(ad), np.float32) / 255
    renk = rs[np.clip(y, 0, H - 1).astype(int), np.clip(x, 0, W - 1).astype(int)] ** 2.2
    renk = (0.02 + renk * 0.98) * np.random.default_rng(a.tohum).uniform(0.88, 1.08, (len(x), 1))
    renk = renk.astype(np.float32)
    # oturma anı: bundan sonra toplar neredeyse kıpırdamaz
    son = kare[-1]; oturma = len(kare) / a.fps - 1
    for f in range(len(kare) - 1, 0, -1):
        if len(kare[f][0]) < len(x) or np.percentile(np.hypot(kare[f][0] - son[0], kare[f][1] - son[1]), 97) > 30:
            oturma = f / a.fps; break
    kare = kare[:int((oturma + 3.6) * a.fps)]; NF = len(kare); sure = NF / a.fps
    fon = rs[UST + 40:UST + 200, 20:200].reshape(-1, 3).mean(0) ** 2.2       # zemin, resmin fon renginin koyusu
    fon = fon / max(fon.max(), .05) * 0.75 + 0.02
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = np.exp(-(((xx - W * .4) / 900) ** 2 + ((yy - 700) / 1100) ** 2))[..., None]
    zemin = (np.array([0.012, 0.013, 0.022]) + 0.11 * fon * v).astype(np.float32)
    sayilar = []
    for f in range(NF):
        once = [q for q in vurus if q <= f / a.fps]
        sayilar.append((len(kare[f][0]), f / a.fps - once[-1] if once else 9))
    ust = "IT DOUBLES EVERY BEAT" if en else "HER VURUŞTA İKİYE KATLANIYOR"
    hedef = "GUESS THE HIDDEN PICTURE" if en else "GİZLİ RESMİ TAHMİN ET"
    sonad = RESIM[ad][0 if en else 1] + "!"
    ortak = lambda yol, f0, f1: (yol, a.fps, f0, f1, kare[f0:f1], renk, zemin, ust, sayilar[f0:f1], oturma, sonad, hedef, a.final_yazi)
    tmp = tempfile.mkdtemp()
    if a.onizleme:
        for t in (0.1, 1.2, 4, 9, 13, 16.5, vurus[-1] + .4, oturma, oturma + .95, sure - .1):
            f = min(NF - 1, int(t * a.fps)); p = bolum_ciz(ortak(os.path.join(tmp, "o.mp4"), f, f + 1))
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", p, "-frames:v", "1", f"{a.out}_{f:05d}.png"], check=True)
    else:
        isci = max(1, os.cpu_count() or 1)
        sinir = np.linspace(0, NF, isci * 4 + 1).astype(int)
        isler = [ortak(os.path.join(tmp, f"{i:03d}.mp4"), sinir[i], sinir[i + 1]) for i in range(isci * 4)]
        with ProcessPoolExecutor(isci) as ex:
            yollar = list(ex.map(bolum_ciz, isler))
        with open(os.path.join(tmp, "l.txt"), "w") as fl:
            fl.writelines(f"file '{p}'\n" for p in yollar)
        ses_yap(os.path.join(tmp, "a.wav"), ses[:NF], vurus, sure, a.fps, oturma, a.tohum)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "l.txt"),
                        "-i", os.path.join(tmp, "a.wav"), "-c:v", "copy", "-af", "lowpass=f=15000,alimiter=limit=0.6:level=false",
                        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out], check=True)
    print(f"Hazır: {a.out}  (süre {sure:.1f} sn, resim {ad}, {len(x)} top, oturma {oturma:.1f} sn, en üst top y={np.percentile(y, .5):.0f})")


if __name__ == "__main__":
    ana()
