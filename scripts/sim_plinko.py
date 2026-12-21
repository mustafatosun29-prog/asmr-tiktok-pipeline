#!/usr/bin/env python3
"""Galton tahtası (plinko): "hangi bölme kazanır?" videosu (kendi kendine oynar).

Yüzlerce top üstteki huniden düşer, üçgen dizilmiş çivilere çarparak sağa sola seker ve alttaki
bölmelerde birikir; bölmeler yavaş yavaş çan eğrisi çizer. Her çivi, soldan sağa yükselen bir
pentatonik notayı çalar. Bütün toplar düşünce en dolu bölme parlar: "BIN 8 WINS!".
Fikir: açık kaynak "Galton board" projelerinden (bkz. references/fikir-havuzu.md); kod bu projeye
özgüdür.

Kullanım:
  sim_plinko.py <cikti.mp4> [--tohum 7] [--tema normal|yilbasi] [--final-yazi 2027]
                [--top 700] [--sira 14] [--dil en|tr]
Yalnızca numpy, Pillow ve ffmpeg kullanır; ücretsizdir.
"""
import argparse, math, os, subprocess, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--tohum", type=int, default=7)
ap.add_argument("--tema", choices=["normal", "yilbasi"], default="normal")
ap.add_argument("--final-yazi", default="")
ap.add_argument("--top", type=int, default=700, help="toplam top sayısı")
ap.add_argument("--sira", type=int, default=14, help="çivi sırası sayısı")
ap.add_argument("--dil", choices=["en", "tr"], default="en")
a = ap.parse_args()
rng = np.random.default_rng(a.tohum)

W, H, FPS = 1080, 1920, 30
SUB = 4
DT = 1 / FPS / SUB
G = 1500.0
BR = 6                     # top yarıçapı
PR = 7                     # çivi yarıçapı
SP = 64                    # çivi aralığı
NR = a.sira
Y0 = 360                   # ilk çivi sırası
DY = 58
BIN_Y = Y0 + (NR - 1) * DY + 50       # bölmelerin üst kenarı
BIN_B = 1700                          # bölme tabanı
NB = NR + 1                           # bölme sayısı
BIN_X0 = W / 2 - NB * SP / 2
FINAL = 3.8
ISINMA = int(1.3 * FPS)      # ilk 1,3 sn kayda alınmaz: video toplar akarken başlar

if a.tema == "yilbasi":
    ZEMIN, CIVI = (16, 20, 34), (235, 200, 90)
    TOP_RENK = [(220, 50, 60), (245, 200, 60), (50, 170, 90), (235, 235, 240), (90, 160, 235)]
else:
    ZEMIN, CIVI = (20, 20, 26), (210, 210, 220)
    TOP_RENK = [(255, 95, 110), (255, 200, 70), (90, 210, 140), (100, 170, 255), (190, 120, 255)]

# ---- çiviler: i. sırada i+3 çivi, ortalanmış
civiler = []
for i in range(NR):
    n = i + 3
    for j in range(n):
        civiler.append((W / 2 + (j - (n - 1) / 2) * SP, Y0 + i * DY))
CV = np.array(civiler)

def sinir(y):
    """y yüksekliğinde tahtanın sol/sağ duvarı (üçgenin kenarı + yarım aralık)."""
    i = np.clip((y - Y0) / DY, 0, NR - 1)
    yari = ((i + 3) - 1) / 2 * SP + SP * 0.55
    return W / 2 - yari, W / 2 + yari

# ---- durum
P = np.zeros((0, 2)); V = np.zeros((0, 2)); C = np.zeros(0, int)
dogan = 0
bin_say = np.zeros(NB, int)
olay = []
bitti_t = None
kazanan = None
yigin = Image.new("RGBA", (W, H), (0, 0, 0, 0))      # bölmelere oturan toplar burada birikir
ydr = ImageDraw.Draw(yigin)
KATAR = 5                                            # bir bölme satırına kaç top sığar
def yerles(b, renk):
    k = bin_say[b]
    satir, sut = divmod(k, KATAR)
    x = BIN_X0 + b * SP + (SP - KATAR * 2 * BR) / 2 + BR + sut * 2 * BR
    y = BIN_B - BR - satir * 2 * BR * 0.92
    ydr.ellipse([x - BR, y - BR, x + BR, y + BR], fill=renk + (255,))
    bin_say[b] += 1

KAYMA = rng.uniform(-1.6, 1.6) * SP / 2           # huninin ortalama kayması (tohuma göre)
FAZ = rng.uniform(0, 2 * math.pi)
def huni_x(t):
    """Toplar huniden düşer; huni tohuma göre biraz sağda/solda durur ve yavaşça salınır."""
    return W / 2 + KAYMA + 0.35 * SP * math.sin(0.25 * t + FAZ)

def dogum_hizi(t):
    return min(32.0, 16 + 1.0 * t)                   # top/sn, gittikçe artar

FONT_B = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 64)
FONT_K = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
FONT_M = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
FONT_W = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 86)
FONT_F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 120)
BASLIK = "WHICH BIN WINS?" if a.dil == "en" else "HANGİ BÖLME KAZANIR?"
kar = rng.uniform([0, 0], [W, H], size=(60, 2)) if a.tema == "yilbasi" else None

# statik zemin: çiviler ve bölme çizgileri
statik = Image.new("RGB", (W, H), ZEMIN)
sd = ImageDraw.Draw(statik)
for x, y in civiler:
    sd.ellipse([x - PR, y - PR, x + PR, y + PR], fill=CIVI)
for b in range(NB + 1):
    x = BIN_X0 + b * SP
    sd.rounded_rectangle([x - 3, BIN_Y, x + 3, BIN_B + 6], 3, fill=(90, 92, 110))
sd.rounded_rectangle([BIN_X0 - 3, BIN_B + 4, BIN_X0 + NB * SP + 3, BIN_B + 12], 4, fill=(90, 92, 110))
sd.text((W / 2, 160), BASLIK, font=FONT_B, fill=(255, 255, 255), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0))

tmp = tempfile.mkdtemp()
vpath = os.path.join(tmp, "v.mp4")
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                       "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                       "-pix_fmt", "yuv420p", "-crf", "20", vpath], stdin=subprocess.PIPE)

birikim = 0.0
f = 0
son_f = 10 ** 9
while f < son_f:
    t = f / FPS
    if bitti_t is None:
        for s in range(SUB):
            ts = t + s * DT
            birikim += dogum_hizi(ts) * DT
            while birikim >= 1 and dogan < a.top:
                birikim -= 1; dogan += 1
                P = np.vstack([P, [huni_x(ts) + rng.uniform(-14, 14), Y0 - 45]])
                V = np.vstack([V, [rng.uniform(-30, 30), 0]])
                C = np.append(C, rng.integers(len(TOP_RENK)))
            if len(P) == 0:
                continue
            V[:, 1] += G * DT
            P += V * DT
            # çivi çarpışmaları
            d = P[:, None, :] - CV[None, :, :]
            uz = np.hypot(d[..., 0], d[..., 1])
            bi, ci = np.nonzero(uz < BR + PR)
            gor = set()
            for b, c in zip(bi.tolist(), ci.tolist()):
                if b in gor:
                    continue
                gor.add(b)
                n = d[b, c] / max(uz[b, c], 1e-6)
                vn = np.dot(V[b], n)
                if vn < 0:
                    V[b] -= 1.3 * vn * n                  # esneklik 0.3
                    V[b, 0] += rng.normal(0, 12)
                    olay.append((ts, "civi", CV[c, 0]))
                P[b] = CV[c] + n * (BR + PR + 0.5)
            # yan duvarlar (üçgen kenarı)
            sol, sag = sinir(P[:, 1])
            m = P[:, 0] < sol; V[m, 0] = np.abs(V[m, 0]) * 0.6; P[m, 0] = sol[m]
            m = P[:, 0] > sag; V[m, 0] = -np.abs(V[m, 0]) * 0.6; P[m, 0] = sag[m]
            V[:, 0] = np.clip(V[:, 0], -170, 170)
            V[:, 0] *= 0.995                         # hafif hava direnci
            # bölmeye giren top yerleşir
            m = P[:, 1] > BIN_Y + 10
            if m.any():
                for b_i in np.nonzero(m)[0].tolist():
                    b = int(np.clip((P[b_i, 0] - BIN_X0) // SP, 0, NB - 1))
                    yerles(b, TOP_RENK[C[b_i]])
                    olay.append((ts, "dus", b))
                keep = ~m
                P, V, C = P[keep], V[keep], C[keep]
        if dogan >= a.top and len(P) == 0:
            bitti_t = t
            kazanan = int(np.argmax(bin_say))
            son_f = f + int(FINAL * FPS)
            olay.append((t + 0.3, "kazan", 0))
            olay.append((t + 1.6, "akor", 0))

    # ---- kare
    img = statik.copy()
    dr = ImageDraw.Draw(img)
    if kar is not None:
        kar[:, 1] = (kar[:, 1] + 1.0) % H
        for x, y in kar:
            dr.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(70, 74, 96))
    if bitti_t is not None:
        x = BIN_X0 + kazanan * SP
        al = min(1.0, (t - bitti_t) / 0.4)
        dr.rounded_rectangle([x + 2, BIN_Y - 6, x + SP - 2, BIN_B + 2], 8,
                             outline=(255, 215, 60), width=max(1, int(6 * al)))
    img.paste(yigin, (0, 0), yigin)
    for (x, y), c in zip(P, C):
        dr.ellipse([x - BR, y - BR, x + BR, y + BR], fill=TOP_RENK[c])
    # bölme sayaçları ve toplam
    for b in range(NB):
        cx = BIN_X0 + b * SP + SP / 2
        renk = (255, 215, 60) if (bitti_t is not None and b == kazanan) else (200, 200, 210)
        dr.text((cx, BIN_B + 40), str(bin_say[b]), font=FONT_K, fill=renk, anchor="mm")
        dr.text((cx, BIN_B + 72), str(b + 1), font=FONT_K, fill=(120, 122, 140), anchor="mm")
    dr.text((W / 2, 245), f"{bin_say.sum()} / {a.top}", font=FONT_M, fill=(210, 210, 216), anchor="mm")
    if bitti_t is not None and t >= bitti_t + 0.3:
        u = min(1.0, (t - bitti_t - 0.3) / 0.4)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        od.rounded_rectangle([140, 520, W - 140, 860], 36, fill=(28, 28, 36, int(235 * u)))
        yazi = f"BIN {kazanan + 1} WINS!" if a.dil == "en" else f"{kazanan + 1}. BÖLME KAZANDI!"
        od.text((W / 2, 620), yazi, font=FONT_W if len(yazi) <= 12 else FONT_B, fill=(255, 215, 60, int(255 * u)),
                anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, int(255 * u)))
        for i in range(3):
            if t >= bitti_t + 0.7 + 0.3 * i:
                cx, cy = W / 2 + (i - 1) * 110, 770
                nok = [(cx + (40 if j % 2 == 0 else 17) * math.cos(-math.pi / 2 + j * math.pi / 5),
                        cy + (40 if j % 2 == 0 else 17) * math.sin(-math.pi / 2 + j * math.pi / 5)) for j in range(10)]
                od.polygon(nok, fill=(255, 205, 40, int(255 * u)))
        if a.final_yazi and t >= bitti_t + 1.6:
            u2 = min(1.0, (t - bitti_t - 1.6) / 0.5)
            od.text((W / 2, 1000), a.final_yazi, font=FONT_F, fill=(255, 215, 90, int(255 * u2)),
                    anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0, int(255 * u2)))
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    if f >= ISINMA:
        ff.stdin.write(img.tobytes())
    f += 1
ff.stdin.close(); ff.wait()
SURE = (f - ISINMA) / FPS
KAY = ISINMA / FPS
olay = [(ts - KAY, tr, d) for ts, tr, d in olay if ts >= KAY]
bitti_t -= KAY

# ---- ses: çiviler soldan sağa pentatonik, düşüş yumuşak tık
SR = 48000
audio = np.zeros(int(SURE * SR) + 3 * SR)
def ekle(t0, sig):
    i0 = int(t0 * SR)
    if i0 >= len(audio):
        return
    n = min(len(sig), len(audio) - i0)
    audio[i0:i0 + n] += sig[:n]

PENTA = [0, 2, 4, 7, 9]
kova = {}
for ts, tr, d in olay:
    if tr in ("civi", "dus"):
        kv = (int(ts * 100), tr)
        if kova.get(kv, 0) >= (2 if tr == "civi" else 1):
            continue
        kova[kv] = kova.get(kv, 0) + 1
    if tr == "civi":
        k = int(np.clip((d - 60) / (W - 120) * 10, 0, 9))
        nota = PENTA[k % 5] + 12 * (k // 5)
        fr = 523.25 * 2 ** (nota / 12)
        n = int(0.08 * SR); tt = np.arange(n) / SR
        ekle(ts, 0.16 * (np.sin(2 * np.pi * fr * tt) + 0.25 * np.sin(6 * np.pi * fr * tt)) * np.exp(-tt * 45))
    elif tr == "dus":
        n = int(0.04 * SR); tt = np.arange(n) / SR
        ekle(ts, 0.10 * np.sin(2 * np.pi * 220 * tt) * np.exp(-tt * 90))
    elif tr == "kazan":
        for j, nota in enumerate([0, 4, 7, 12, 16, 19, 24]):
            fr = 523.25 * 2 ** (nota / 12); n = int(0.9 * SR); tt = np.arange(n) / SR
            ekle(ts + 0.12 * j, 0.32 * np.sin(2 * np.pi * fr * tt) * np.exp(-tt * 3.5))
    elif tr == "akor":
        n = int(2.2 * SR); tt = np.arange(n) / SR
        zarf = np.minimum(1, tt / 0.05) * np.exp(-tt * 1.4)
        for nota in (0, 4, 7, 12):
            ekle(ts, 0.12 * np.sin(2 * np.pi * 523.25 * 2 ** (nota / 12) * tt) * zarf)
audio = audio[: int(SURE * SR)]
audio = np.tanh(audio / max(1e-9, np.percentile(np.abs(audio), 99.9)))
pcm = (np.repeat(audio[:, None], 2, axis=1) * 0.8 * 32767).astype(np.int16)
wpath = os.path.join(tmp, "a.wav")
with wave.open(wpath, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vpath, "-i", wpath, "-c:v", "copy",
                "-af", "lowpass=f=14000,aresample=192000,alimiter=limit=0.5:level=false,aresample=48000",
                "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out], check=True)
print(f"Hazır: {a.out}  (süre: {SURE:.1f} sn, bitiş: {bitti_t:.1f} sn, kazanan bölme: {kazanan + 1}, "
      f"dağılım: {bin_say.tolist()})")
