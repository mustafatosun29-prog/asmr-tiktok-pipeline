#!/usr/bin/env python3
"""Labirent yarışı: iki renkli su aynı labirenti doldurur, "hangi renk daha çok yer kaplar?"

Su tepeden iki ayrı musluktan girer, her zaman ulaşabildiği en alt boşluğa akar ve oradan yukarı doğru
dolar. Açık kolu çok olan renk daha hızlı ilerler; önünü kapatan renk ötekini durdurabilir. Yılbaşında
labirent çam ağacı, diğer günlerde tohuma göre kalp, daire ya da elmas biçimindedir.
Fikir havuzu: references/fikir-havuzu.md (su + labirent); biçim, yarış kuralı ve kod bu projeye özgüdür.

  sim_labirent.py <cikti.mp4> [--tohum 7] [--tema normal|yilbasi] [--final-yazi 2027] [--dil en|tr] [--sure 19]
"""
import argparse, heapq, math, os, subprocess, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--tohum", type=int, default=7)
ap.add_argument("--tema", choices=["normal", "yilbasi"], default="normal")
ap.add_argument("--final-yazi", default="")
ap.add_argument("--dil", choices=["en", "tr"], default="en")
ap.add_argument("--sure", type=float, default=19, help="dolma süresi (sn)")
a = ap.parse_args()
rng = np.random.default_rng(a.tohum)
W, H, FPS = 1080, 1920, 30
HC, YOL = 27, 17                      # hücre aralığı ve su yolu kalınlığı
UST, BOY = 420, 1130                  # labirentin üst kenarı ve yüksekliği
SAT, SUT = BOY // HC, 35
X0 = W / 2 - (SUT - 1) * HC / 2
FINAL = 3.4
YAZI_Y = 1130                          # final yazısı: güvenli alanın içinde, şeklin ortasında

RENKLER = {"red": ((255, 70, 85), "RED", "KIRMIZI"), "gold": ((255, 200, 60), "GOLD", "ALTIN"),
           "blue": ((60, 170, 255), "BLUE", "MAVİ"), "pink": ((255, 95, 190), "PINK", "PEMBE"),
           "green": ((70, 225, 130), "GREEN", "YEŞİL"), "orange": ((255, 145, 50), "ORANGE", "TURUNCU")}
if a.tema == "yilbasi":
    BICIM, cift = "agac", [("red", "gold"), ("gold", "blue"), ("red", "blue"), ("pink", "gold")]
    ZEMIN, BOS = (10, 16, 30), (24, 62, 50)
else:
    BICIM = ["kalp", "daire", "elmas"][rng.integers(3)]
    cift = [("blue", "orange"), ("pink", "blue"), ("green", "pink"), ("gold", "blue")]
    ZEMIN, BOS = (13, 13, 24), (42, 44, 68)
RK = [RENKLER[k] for k in cift[rng.integers(len(cift))]]

def icinde(r, c):
    y, x = r / (SAT - 1), (c - (SUT - 1) / 2) / ((SUT - 1) / 2)
    if BICIM == "agac":
        for ust, alt, w0, w1 in ((0, .34, .10, .56), (.34, .66, .26, .80), (.66, 1.01, .42, 1.0)):
            if ust <= y < alt:
                return abs(x) <= w0 + (w1 - w0) * (y - ust) / (alt - ust) + 1e-6
    if BICIM == "daire":
        return x * x + (2 * y - 1) ** 2 <= 1.0
    if BICIM == "elmas":
        return abs(x) + abs(2 * y - 1) <= 1.04
    X, Y = x * 1.18, 1.22 - 2.25 * y                                     # kalp
    return (X * X + Y * Y - 1) ** 3 - X * X * Y ** 3 <= 0

def konum(h):
    return X0 + h[1] * HC, UST + h[0] * HC

def uret():
    huc = {(r, c) for r in range(SAT) for c in range(SUT) if icinde(r, c)}
    bas = min(huc, key=lambda h: (h[0], abs(h[1] - SUT // 2)))
    kom, gor, yig = {h: [] for h in huc}, {bas}, [bas]
    while yig:
        r, c = yig[-1]
        ad = [n for n in ((r+1, c), (r-1, c), (r, c+1), (r, c-1)) if n in huc and n not in gor]
        if not ad:
            yig.pop(); continue
        n = ad[rng.integers(len(ad))]
        kom[(r, c)].append(n); kom[n].append((r, c)); gor.add(n); yig.append(n)
    huc &= gor
    kom = {h: kom[h] for h in huc}
    for h in sorted(huc):                                              # birkaç ek geçit: tıkanma azalır
        if rng.random() < 0.16:
            r, c = h
            ad = [n for n in ((r+1, c), (r, c+1)) if n in huc and n not in kom[h]]
            if ad:
                n = ad[rng.integers(len(ad))]; kom[h].append(n); kom[n].append(h)
    ust = sorted(huc, key=lambda h: h[0])[:max(8, len(huc) // 40)]
    return huc, kom, min(ust, key=lambda h: (h[1], h[0])), max(ust, key=lambda h: (h[1], -h[0]))

def akit(huc, kom, b0, b1):
    """(zaman, hücre, önceki, takım) listesi; zaman birimsizdir, sonra süreye ölçeklenir."""
    sahip, yigin, ol, zaman = {}, [[], []], [], [0.0, 0.0]
    for k, b in enumerate((b0, b1)):
        heapq.heappush(yigin[k], (-b[0], 0.0, b, None))
    sayi, oncu, degisim, sonan = [0, 0], None, 0, 0
    while yigin[0] or yigin[1]:
        k = min((j for j in (0, 1) if yigin[j]), key=lambda j: zaman[j])
        while yigin[k] and yigin[k][0][2] in sahip:
            heapq.heappop(yigin[k])
        if not yigin[k]:
            zaman[k] = max(zaman); continue
        _, _, h, onc = heapq.heappop(yigin[k])
        kol = len({x[2] for x in yigin[k] if x[2] not in sahip}) + 1
        zaman[k] += 1 / math.sqrt(kol)
        sahip[h] = k; sayi[k] += 1; ol.append((zaman[k], h, onc, k))
        for n in kom[h]:
            if n not in sahip:
                heapq.heappush(yigin[k], (-n[0], float(rng.random()), n, h))
        on = 0 if sayi[0] > sayi[1] + 6 else 1 if sayi[1] > sayi[0] + 6 else oncu
        if oncu is not None and on != oncu:
            degisim += 1; sonan = len(ol)
        oncu = on
    ol.sort(key=lambda x: x[0])
    return ol, sayi, degisim, sonan / len(ol)

# Çekişmeli bir labirent ara: iki renk de yer kaplasın ve liderlik değişsin. Kazanan seçilmez.
eniyi = None
for _ in range(300):
    huc, kom, b0, b1 = uret()
    ol, sayi, deg, gec = akit(huc, kom, b0, b1)
    pay = max(sayi) / sum(sayi)
    if sayi[0] == sayi[1]:
        continue
    puan = min(deg, 3) + 3 * min(gec, 0.5) - 12 * max(0, pay - 0.56)
    if eniyi is None or puan > eniyi[0]:
        eniyi = (puan, huc, kom, (b0, b1), ol, sayi, deg)
    if deg >= 2 and gec >= 0.4 and pay <= 0.56:
        break
_, huc, kom, bas, ol, sayi, deg = eniyi
TOP = len(ol)
# hız: eşit aralıkla başlar, sonda biraz hızlanır; iki renk çoğunlukla aynı anda akar
tmax = ol[-1][0]
ol = [(a.sure * (0.35 * i / TOP + 0.65 * t / tmax), h, o, k) for i, (t, h, o, k) in enumerate(ol)]
BITIS = ol[-1][0] + 0.35
KZ = int(sayi[1] > sayi[0])

def font(b):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", b)
def sigdir(yazi, b, en):
    while font(b).getlength(yazi) > en:
        b -= 2
    return font(b)
en = a.dil == "en"
S1, S2 = ("WHICH COLOR", "FILLS MORE?") if en else ("HANGİ RENK", "DAHA ÇOK DOLDURUR?")
AD = [r[1 if en else 2] for r in RK]
KAZ = f"{AD[KZ]} WINS!" if en else f"{AD[KZ]} KAZANDI!"

statik = Image.new("RGB", (W, H), ZEMIN)
sd = ImageDraw.Draw(statik)
def boru(dr, p, q, renk, g):
    dr.line([p, q], fill=renk, width=g)
    for x, y in (p, q):
        dr.ellipse([x - g / 2, y - g / 2, x + g / 2, y + g / 2], fill=renk)
if BICIM == "agac":
    gy = UST + (SAT - 1) * HC
    sd.rounded_rectangle([W/2 - 58, gy + 18, W/2 + 58, gy + 100], 10, fill=(104, 66, 42))
for h in huc:
    for n in kom[h]:
        boru(sd, konum(h), konum(n), BOS, YOL)
su = Image.new("RGB", (W, H), (0, 0, 0)); sudr = ImageDraw.Draw(su)
kar = rng.uniform([0, 0], [W, H], (46, 2)) if a.tema == "yilbasi" else None
hl = sorted(huc)
sus = [h for h in (hl[i] for i in rng.permutation(len(hl)))
       if h[0] > 4 and abs(konum(h)[1] - YAZI_Y) > 120][:34]       # yıldızın ve final yazısının altına süs koyma

tmp = tempfile.mkdtemp(); vp = os.path.join(tmp, "v.mp4")
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                       "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                       "-pix_fmt", "yuv420p", vp], stdin=subprocess.PIPE)
GEC = 0.12                                      # bir hücrenin dolma süresi
NF = int((BITIS + FINAL) * FPS)
ilk, dolu = 0, [0, 0]
akan, biten = [], {}
def renk_ton(k, r):
    return tuple(int(v * (1.0 - 0.28 * r / SAT)) for v in RK[k][0])
gost = [0.0, 0.0]
def yildiz(dr, cx, cy, R, renk):
    dr.polygon([(cx + (R if j % 2 == 0 else R * .43) * math.cos(-math.pi/2 + j*math.pi/5),
                 cy + (R if j % 2 == 0 else R * .43) * math.sin(-math.pi/2 + j*math.pi/5)) for j in range(10)], fill=renk)
for f in range(NF):
    t = f / FPS
    while ilk < TOP and ol[ilk][0] <= t:
        akan.append(ol[ilk]); dolu[ol[ilk][3]] += 1; ilk += 1
    uclar, kalan = [], []
    for o in akan:
        u = min(1.0, (t - o[0] + 1 / FPS) / GEC)
        q = konum(o[1]); p = konum(o[2]) if o[2] else (q[0], q[1] - HC)
        e = (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u)
        # aşağı renk biraz koyulaşır: derinlik hissi
        boru(sudr, p, e, renk_ton(o[3], o[1][0]), YOL)
        uclar.append(e)
        if u < 1:
            kalan.append(o)
        else:                                    # ek geçitler: aynı renkse birleşir, farklıysa ortada duvar kalır
            h, k = o[1], o[3]; biten[h] = k
            for n in kom[h]:
                if n not in biten or n == o[2]:
                    continue
                m = konum(n)
                if biten[n] == k:
                    boru(sudr, q, m, renk_ton(k, h[0]), YOL)
                else:
                    dx, dy = (m[0] - q[0]) / HC, (m[1] - q[1]) / HC
                    ox, oy = (q[0] + m[0]) / 2, (q[1] + m[1]) / 2
                    sudr.line([q, (ox, oy)], fill=renk_ton(k, h[0]), width=YOL)
                    sudr.line([(ox, oy), m], fill=renk_ton(biten[n], n[0]), width=YOL)
                    sudr.line([(ox - dy * 9, oy - dx * 9), (ox + dy * 9, oy + dx * 9)], fill=ZEMIN, width=6)
    akan = kalan
    son = max(0.0, t - BITIS)
    maske = su.convert("L").point(lambda v: 255 if v else 0)
    img = statik.copy()
    if kar is not None:
        kd = ImageDraw.Draw(img); kar[:, 1] = (kar[:, 1] + 1.3) % H
        for x, y in kar:
            if (y > 400) and (abs(x - W/2) > 250 + 290 * min(1, max(0, (y - UST) / BOY))):
                kd.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(120, 130, 160))
    isik = su.reduce(6).filter(ImageFilter.GaussianBlur(4)).resize((W, H), Image.BILINEAR)
    guc = 0.55 + (0.35 * abs(math.sin(son * 3.2)) if son else 0)
    img = ImageChops.add(img, isik.point(lambda v: int(v * guc)))
    img.paste(su, (0, 0), maske)
    dr = ImageDraw.Draw(img)
    for x, y in uclar:
        dr.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(255, 255, 255))
    if t < BITIS:                                # musluk akışı
        for k in (0, 1):
            x, y = konum(bas[k]); sal = 2 * math.sin(t * 17 + k)
            if any(o[3] == k for o in ol[ilk:]):
                dr.line([(x, 372), (x + sal, y)], fill=RK[k][0], width=9)
            dr.rounded_rectangle([x - 19, 356, x + 19, 378], 7, fill=(190, 196, 212))
    # başlık ve canlı sonuç çubuğu
    if son <= 0:
        dr.text((W/2, 112), S1, font=font(54), fill=(255, 255, 255), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0))
        dr.text((W/2, 186), S2, font=sigdir(S2, 76, 900), fill=(255, 215, 70), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0))
    else:
        b = 1 + 0.16 * max(0, 1 - son / 0.35)
        dr.text((W/2, 150), KAZ, font=sigdir(KAZ, int(100 * b), 960), fill=RK[KZ][0], anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
    for k in (0, 1):
        gost[k] += (dolu[k] - gost[k]) * 0.35
    if ilk == TOP:
        gost = list(map(float, dolu))
    bx0, bx1, by0, by1 = 120, W - 120, 262, 322
    enk = bx1 - bx0
    dr.rounded_rectangle([bx0, by0, bx1, by1], 28, fill=(38, 42, 60))
    for k in (0, 1):
        g = max(56, enk * gost[k] / TOP)
        kut = [bx0, by0, bx0 + g, by1] if k == 0 else [bx1 - g, by0, bx1, by1]
        dr.rounded_rectangle(kut, 28, fill=RK[k][0])
        yz = f"{100 * gost[k] / TOP:.0f}%" if ilk < TOP else f"{100 * dolu[k] / TOP:.1f}%"
        dr.text((bx0 + 24, 292) if k == 0 else (bx1 - 24, 292), yz, font=font(38), fill=(255, 255, 255),
                anchor="lm" if k == 0 else "rm", stroke_width=4, stroke_fill=(0, 0, 0))
    if son > 0:
        for i, h in enumerate(sus):
            if son > 0.25 + i * 0.035:
                x, y = konum(h); r = 11 + 2.5 * math.sin(son * 6 + i)
                dr.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255) if i % 2 else (255, 225, 120), outline=(20, 20, 30), width=2)
        if BICIM == "agac" and son > 0.2:
            yildiz(dr, W/2, UST - 28, 46 * min(1, (son - 0.2) / 0.3) + 3 * math.sin(son * 5), (255, 215, 60))
        if a.final_yazi and son > 1.4:
            u = min(1.0, (son - 1.4) / 0.4)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(ov).text((W/2, YAZI_Y), a.final_yazi, font=font(190), fill=(255, 215, 90, int(255 * u)),
                                    anchor="mm", stroke_width=14, stroke_fill=(10, 12, 24, int(255 * u)))
            img.paste(ov, (0, 0), ov)
    ff.stdin.write(img.tobytes())
ff.stdin.close(); ff.wait()
SURE = NF / FPS

# ---- ses: her renk kendi oktavında pentatonik; su doldukça perde yükselir, altta hafif akış sesi
SR = 48000
ses = np.zeros((int(SURE * SR) + 3 * SR, 2))
def ekle(t0, sig, pan=0.5):
    i = int(t0 * SR); n = min(len(sig), len(ses) - i)
    if n > 0:
        ses[i:i+n, 0] += sig[:n] * math.sqrt(1 - pan); ses[i:i+n, 1] += sig[:n] * math.sqrt(pan)
def ton(fr, sure, son, g):
    tt = np.arange(int(sure * SR)) / SR
    return g * np.minimum(1, tt / .004) * np.exp(-tt * son) * (np.sin(2*np.pi*fr*tt) + .3*np.sin(4*np.pi*fr*tt) + .1*np.sin(6*np.pi*fr*tt))
PENTA = [0, 2, 4, 7, 9]
sonnota = [-1.0, -1.0]
say = 0
for t, h, _, k in ol:
    if t - sonnota[k] < 0.13:
        continue
    sonnota[k] = t; say += 1
    d = int((1 - h[0] / SAT) * 9) + (say % 3)
    ekle(t, ton((392 if k == 0 else 523.25) * 2 ** ((PENTA[d % 5] + 12 * (d // 5)) / 12), .5, 9, .16), .25 + .5 * h[1] / SUT)
n = int((BITIS + .4) * SR)
g = np.fft.rfft(rng.normal(size=n)); fr = np.fft.rfftfreq(n, 1 / SR)
g *= np.exp(-((fr - 700) / 450) ** 2)
g = np.fft.irfft(g, n); g /= np.abs(g).max(); tt = np.arange(n) / SR
ekle(0, .10 * g * (1 + .35 * np.sin(2*np.pi*1.7*tt)) * np.minimum(1, (tt[-1] - tt) / .4))
for j, nt in enumerate([0, 4, 7, 12, 16, 19, 24]):
    ekle(BITIS + .11 * j, ton(523.25 * 2 ** (nt / 12), 1.2, 3, .26), .2 + .1 * j)
for nt in (-12, 0, 4, 7, 12):
    ekle(BITIS + 1.4, ton(523.25 * 2 ** (nt / 12), 3.0, 1.1, .13))
ses = ses[: int(SURE * SR)]
ses = np.tanh(ses / np.percentile(np.abs(ses), 99.8)) * .46
ses[-int(.25 * SR):] *= np.linspace(1, 0, int(.25 * SR))[:, None]
wp = os.path.join(tmp, "a.wav")
with wave.open(wp, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((ses * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vp, "-i", wp, "-c:v", "copy", "-af",
                "lowpass=f=14000,aresample=192000,alimiter=limit=0.5:level=false,aresample=48000", "-c:a", "aac", "-b:a", "192k",
                "-shortest", "-movflags", "+faststart", a.out], check=True)
print(f"Hazır: {a.out}  (süre {SURE:.1f} sn, biçim {BICIM}, {AD[0]} {sayi[0]} - {AD[1]} {sayi[1]}, liderlik değişimi {deg})")
