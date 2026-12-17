#!/usr/bin/env python3
"""Top sıralama (ball sort): kanalın YouTube'da en çok izlenen türü, ücretsiz ve kodla.

Cam tüplerde karışık renkli parlak toplar var. Çözücü bulmacayı çözer, toplar tek tek kalkıp kavis
çizerek doğru tüpe düşer. Her düşüşte cam "tink" sesi gelir, tüp tamamlanınca akor çalar ve tüp
parlar. Bütün tüpler bitince final parıltısı ve isteğe bağlı final yazısı gelir. Üstte hamle sayacı var.

Bulmaca her tohumda farklıdır. Çözüm aranırken önce akıllı hamleler denenir, yani video gereksiz
gidip gelme içermez.

Kullanım:
  sim_top_siralama.py <cikti.mp4> [--renk 7] [--tohum 7] [--hiz 1.0] [--baslik "SORT IT"]
                      [--tema normal|yilbasi] [--final-yazi ""]
Süre renk sayısıyla ve hızla belirlenir: --renk 5 ~15 sn, --renk 6 ~21 sn, --renk 7 ~28 sn.
Script sonunda süreyi yazar.
"""
import argparse, heapq, math, os, subprocess, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--renk", type=int, default=7, choices=range(4, 8))
ap.add_argument("--tohum", type=int, default=7)
ap.add_argument("--hiz", type=float, default=1.0, help="1.0 normal, 0.8 sakin, 1.3 hızlı")
ap.add_argument("--baslik", default="")
ap.add_argument("--tema", choices=["normal", "yilbasi"], default="normal")
ap.add_argument("--final-yazi", default="")
a = ap.parse_args()
rng = np.random.default_rng(a.tohum)

W, H, FPS = 1080, 1920, 30
KAP = 4
N = a.renk
T = N + 2
YIL = a.tema == "yilbasi"
if YIL:
    ZEMIN_UST, ZEMIN_ALT = (10, 18, 40), (2, 4, 12)
    PALET = [(230, 40, 50), (40, 190, 100), (250, 205, 60), (245, 245, 250), (70, 140, 240),
             (190, 90, 230), (255, 140, 40)]
else:
    ZEMIN_UST, ZEMIN_ALT = (24, 20, 48), (6, 6, 14)
    PALET = [(240, 60, 60), (70, 205, 100), (255, 215, 60), (70, 140, 255), (175, 95, 255),
             (255, 145, 40), (240, 240, 240)]   # birbirine benzemeyen 7 renk
renkler = [PALET[i] for i in rng.permutation(len(PALET))[:N]]

# ---- Bulmaca ve çözüm ----
def coz(bas):
    def h(s):
        k = 0
        for tb in s:
            for i in range(1, len(tb)):
                k += tb[i] != tb[i - 1]
            if tb and len(set(tb)) == 1 and len(tb) < KAP:
                k += 0.5
        return k
    start = tuple(tuple(t) for t in bas)
    sayac = 0
    yigin = [(h(start), 0, sayac, start, None)]
    onceki = {start: None}
    while yigin and sayac < 400000:
        _, g, _, s, _ = heapq.heappop(yigin)
        if all(len(t) == 0 or (len(t) == KAP and len(set(t)) == 1) for t in s):
            yol = []
            while onceki[s] is not None:
                p, mv = onceki[s]
                yol.append(mv); s = p
            return yol[::-1]
        for i, ti in enumerate(s):
            if not ti:
                continue
            c = ti[-1]
            if len(ti) == KAP and len(set(ti)) == 1:
                continue
            for j, tj in enumerate(s):
                if i == j or len(tj) >= KAP or (tj and tj[-1] != c):
                    continue
                if not tj and len(set(ti)) == 1:
                    continue           # tek renkli tüpü boşa taşımak anlamsız
                ns = list(s)
                ns[i] = ti[:-1]; ns[j] = tj + (c,)
                ns = tuple(ns)
                if ns in onceki:
                    continue
                onceki[ns] = (s, (i, j))
                sayac += 1
                heapq.heappush(yigin, (g + 1 + 3 * h(ns), g + 1, sayac, ns, None))
    return None

for deneme in range(50):
    toplar = np.repeat(np.arange(N), KAP)
    rng.shuffle(toplar)
    tup = [list(toplar[i * KAP:(i + 1) * KAP]) for i in range(N)] + [[], []]
    if any(len(set(t)) == 1 for t in tup[:N]):
        continue                       # başta hazır tüp olmasın
    yol = coz(tup)
    if yol:
        break
else:
    raise SystemExit("Çözülebilir bulmaca bulunamadı, başka --tohum dene.")

# ---- Yerleşim ----
# Tek sıra: toplar hiçbir zaman başka bir tüpün içinden geçmez.
BOSLUK = 16
TW = min(118, (W - 40 - (T + 1) * BOSLUK) / T)
BR = int(TW * 0.40)
ADIM = 2 * BR + 10
TH_ = KAP * ADIM + 44
Y0 = 1000 - TH_ / 2
x_bas = (W - T * TW - (T - 1) * BOSLUK) / 2
konum = {t: (x_bas + t * (TW + BOSLUK), Y0) for t in range(T)}

def top_xy(t, n):
    x, y = konum[t]
    return x + TW / 2, y + TH_ - 22 - BR - n * ADIM

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
F_BAS, F_SAY, F_KUC, F_FIN = (ImageFont.truetype(FB, 58), ImageFont.truetype(FB, 96),
                              ImageFont.truetype(FB, 28), ImageFont.truetype(FB, 170))
baslik = a.baslik or ("SORT THE BALLS" if not YIL else "SORT THE ORNAMENTS")

def zemin():
    g = np.linspace(0, 1, H)[:, None, None]
    arr = (np.array(ZEMIN_UST) * (1 - g) + np.array(ZEMIN_ALT) * g) * np.ones((1, W, 1))
    img = Image.fromarray(arr.astype(np.uint8))
    d = ImageDraw.Draw(img)
    d.text((W / 2, 200), baslik, font=F_BAS, fill=(235, 235, 245), anchor="mm")
    d.text((W / 2, 300), "MOVES", font=F_KUC, fill=(150, 150, 170), anchor="mm")
    return img
ZEMIN = zemin()

def top_ciz(d, x, y, col, parla=0.0):
    d.ellipse([x - BR, y - BR, x + BR, y + BR], fill=col)
    koyu = tuple(int(c * 0.72) for c in col)
    d.ellipse([x - BR * 0.85, y - BR * 0.65, x + BR * 0.95, y + BR * 0.95], fill=koyu)
    d.ellipse([x - BR * 0.92, y - BR * 0.92, x + BR * 0.8, y + BR * 0.7], fill=col)
    d.ellipse([x - BR * 0.55, y - BR * 0.65, x - BR * 0.1, y - BR * 0.25], fill=tuple(min(255, int(c * 0.4 + 160)) for c in col))
    if parla > 0:
        r2 = BR + 10 * parla
        d.ellipse([x - r2, y - r2, x + r2, y + r2], outline=(255, 255, 255), width=2)

def tup_ciz(d, t, parla):
    x, y = konum[t]
    renk_ = (200, 210, 230) if parla <= 0 else tuple(int(200 + 55 * parla) for _ in range(3))
    cam = tuple(int(c * 0.55 + 18) for c in ZEMIN_UST)      # buzlu cam: arkadaki kar/kıvılcım görünmez
    d.rounded_rectangle([x, y, x + TW, y + TH_], int(TW / 2) - 2, fill=cam, outline=renk_, width=5)
    if parla > 0:
        d.rounded_rectangle([x - 8, y - 8, x + TW + 8, y + TH_ + 8], int(TW / 2) + 6, outline=(255, 240, 180), width=int(2 + 4 * parla))

# ---- Animasyon zaman çizelgesi ----
HAMLE = 0.62 / a.hiz       # bir hamlenin süresi
ARA = 0.12 / a.hiz
GIRIS = 0.6
FINAL = 2.5
sure = GIRIS + len(yol) * (HAMLE + ARA) + FINAL
NF = int(sure * FPS)
durum = [list(t) for t in tup]
olaylar = []
tamam_zaman = {}
tmp = tempfile.mkdtemp()
vpath = os.path.join(tmp, "v.mp4")
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                       "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                       "-pix_fmt", "yuv420p", "-crf", "20", vpath], stdin=subprocess.PIPE)
yapildi = 0
kivilcim = []
kar = rng.uniform([0, 0], [W, H], size=(70, 2)) if YIL else None
for f in range(NF):
    t = f / FPS
    PER = HAMLE + ARA
    # Bir hamle, top hedef tüpe indiği anda uygulanır; bekleme arasında top yeni yerinde kalır.
    bitti = 0 if t < GIRIS + HAMLE else min(len(yol), int((t - GIRIS - HAMLE) // PER) + 1)
    while yapildi < bitti:
        i, j = yol[yapildi]
        durum[j].append(durum[i].pop())
        te = GIRIS + yapildi * PER + HAMLE
        olaylar.append((te, "tink", len(durum[j])))
        if len(durum[j]) == KAP and len(set(durum[j])) == 1 and j not in tamam_zaman:
            tamam_zaman[j] = te
            olaylar.append((te + 0.02, "akor", len(tamam_zaman)))
            cx, cy = konum[j][0] + TW / 2, konum[j][1]
            for _ in range(30):
                ang = rng.uniform(0, 2 * np.pi); sp = rng.uniform(150, 500)
                kivilcim.append([cx, cy + 40, math.cos(ang) * sp, math.sin(ang) * sp - 200, 1.0,
                                 renkler[durum[j][0]]])
        yapildi += 1
    k = yapildi
    img = ZEMIN.copy()
    d = ImageDraw.Draw(img)
    if kar is not None:
        kar[:, 1] = (kar[:, 1] + 1.3) % H
        for x, y in kar:
            d.ellipse([x - 2.5, y - 2.5, x + 2.5, y + 2.5], fill=(90, 100, 130))
    d.text((W / 2, 380), str(yapildi), font=F_SAY, fill=(255, 255, 255), anchor="mm")
    hareketli = None
    if k < len(yol) and t >= GIRIS + k * PER:
        p = (t - GIRIS - k * PER) / HAMLE
        if p < 1:
            hareketli = (yol[k], p)
    assert sum(len(x) for x in durum) == N * KAP     # top kaybolmaz, çoğalmaz
    for tt in range(T):
        pz = 0.0
        if tt in tamam_zaman:
            pz = max(0.0, 1 - (t - tamam_zaman[tt]) / 0.8)
        tup_ciz(d, tt, pz)
        n_ciz = len(durum[tt]) - (1 if hareketli and hareketli[0][0] == tt else 0)
        for n in range(n_ciz):
            x, y = top_xy(tt, n)
            top_ciz(d, x, y, renkler[durum[tt][n]])
    if hareketli:
        (i, j), p = hareketli
        x0, y0 = top_xy(i, len(durum[i]) - 1)
        x1, y1 = top_xy(j, len(durum[j]))
        ust = Y0 - BR - 40
        if p < 0.3:                                  # yukarı kalk
            q = p / 0.3; q = 1 - (1 - q) ** 2
            x, y = x0, y0 + (ust - y0) * q
        elif p < 0.7:                                # kavis
            q = (p - 0.3) / 0.4; q = q * q * (3 - 2 * q)
            x = x0 + (x1 - x0) * q; y = ust - min(120, 0.25 * abs(x1 - x0)) * math.sin(math.pi * q)
        else:                                        # düş
            q = (p - 0.7) / 0.3; q = q * q
            x, y = x1, ust + (y1 - ust) * q
        top_ciz(d, x, y, renkler[durum[i][-1]])
    yeni = []
    for s in kivilcim:
        s[3] += 900 / FPS; s[0] += s[2] / FPS; s[1] += s[3] / FPS; s[4] -= 1 / (1.2 * FPS)
        if s[4] > 0:
            r = 4 + 4 * s[4]
            d.ellipse([s[0] - r, s[1] - r, s[0] + r, s[1] + r], fill=s[5])
            yeni.append(s)
    kivilcim = yeni
    if yapildi >= len(yol):
        t_bitis = GIRIS + len(yol) * (HAMLE + ARA)
        al = min(1.0, (t - t_bitis) / 0.6)
        yazi = a.final_yazi or "SORTED!"
        d.text((W / 2, Y0 + TH_ + 200), yazi, font=F_FIN if a.final_yazi else F_SAY,
               fill=tuple(int(255 * al) for _ in range(3)), anchor="mm")
    ff.stdin.write(img.tobytes())
ff.stdin.close(); ff.wait()
olaylar.append((GIRIS + len(yol) * (HAMLE + ARA) + 0.1, "final", 0))

# ---- Ses ----
SR = 48000
audio = np.zeros(int(sure * SR) + 3 * SR)
PENTA = [0, 2, 4, 7, 9, 12, 14, 16, 19]
def ton(fr, dur, dec, harm=((1, 1),)):
    tt = np.arange(int(dur * SR)) / SR
    return sum(np.sin(2 * np.pi * fr * m * tt) * w for m, w in harm) * np.exp(-tt * dec)
for ts, tur, n in olaylar:
    i0 = int(ts * SR)
    if tur == "tink":
        fr = 1400 * 2 ** (PENTA[min(n, 8)] / 12)
        s = ton(fr, 0.35, 14, ((1, 1), (2.76, 0.35), (5.4, 0.12))) * 0.5
        L = int(0.004 * SR)
        s[:L] += np.diff(np.concatenate([[0], rng.normal(0, 1, L)])) * 0.5
    elif tur == "akor":
        kok = 523.25 * 2 ** (PENTA[(n - 1) % 9] / 12)
        s = sum(ton(kok * m, 1.6, 2.5, ((1, 1), (2, 0.3))) for m in (1, 1.25, 1.5)) * 0.35
    else:
        s = np.zeros(int(3 * SR))
        for j, nt in enumerate([0, 4, 7, 12, 16, 19, 24]):
            p = ton(784 * 2 ** (nt / 12), 2.2, 2.0, ((1, 1), (2, 0.3))) * 0.3
            o = int(j * 0.09 * SR); s[o:o + len(p)] += p[: len(s) - o]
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
print(f"Hazır: {a.out}  (süre: {sure:.1f} sn, hamle: {len(yol)}, renk: {N}, tüp: {T})")
