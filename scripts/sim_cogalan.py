#!/usr/bin/env python3
"""Kullanıcının örnek videosu tarzında 'çoğalan toplar' simülasyonu.

Siyah zemin, ince beyaz çember, içinde minik renkli toplar. Çemberin kenarında dönen gri bir yay
vardır. Yaya değen top ikiye bölünür, üstteki sayaç artar. Her çarpma keskin bir tık sesi çıkarır;
toplar çoğaldıkça tıklar yağmura döner. Müzik yoktur.

Kullanım:
  sim_cogalan.py <cikti.mp4> [--sure 75] [--tohum 7] [--etiket TOPLAR] [--tema normal|yilbasi]
                 [--max-top 600]
Yalnızca numpy, Pillow ve ffmpeg kullanır; ücretsizdir.
"""
import argparse, math, os, subprocess, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--sure", type=float, default=75)
ap.add_argument("--tohum", type=int, default=7)
ap.add_argument("--etiket", default="TOPLAR")
ap.add_argument("--tema", choices=["normal", "yilbasi"], default="normal")
ap.add_argument("--max-top", type=int, default=600)
a = ap.parse_args()
rng = np.random.default_rng(a.tohum)

W, H, FPS = 1080, 1920, 30
CX, CY, R = W / 2, H * 0.53, 470.0
BR = 6.0                                   # top yarıçapı (minik toplar)
G = 1400.0                                 # yerçekimi
SUB = 4                                    # kare başına fizik alt adımı
DT = 1 / FPS / SUB
NF = int(a.sure * FPS)

if a.tema == "yilbasi":
    PALET = [(255, 215, 90), (230, 50, 60), (40, 200, 110), (245, 245, 255), (255, 170, 60)]
    YAY_RENK, CEMBER, ZEMIN = (225, 190, 90), (235, 235, 245), (4, 6, 14)
else:
    PALET = [(255, 235, 80), (90, 230, 120), (255, 140, 60), (80, 170, 255), (245, 245, 245), (255, 80, 90)]
    YAY_RENK, CEMBER, ZEMIN = (170, 180, 190), (220, 220, 225), (0, 0, 0)

FONT_SAYI = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 92)
FONT_ETK = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)

# Başlangıç: tek top, üstten serbest düşüş
pos = np.array([[CX + rng.uniform(-40, 40), CY - 200.0]])
vel = np.array([[rng.uniform(-120, 120), 0.0]])
renk = [PALET[rng.integers(len(PALET))]]
yay_aci = rng.uniform(0, 2 * np.pi)
YAY_HIZ = 1.6                               # rad/sn
olaylar = []                                # (zaman, tür) -> ses
kar = rng.uniform([0, 0], [W, H], size=(70, 2)) if a.tema == "yilbasi" else None

def yay_genislik(t):
    # Yay periyodik olarak büyüyüp küçülür (örnekteki gibi gelip gider)
    return np.radians(10 + 45 * max(0.0, math.sin(t * 0.9)))

tmp = tempfile.mkdtemp()
vpath = os.path.join(tmp, "v.mp4")
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                       "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                       "-pix_fmt", "yuv420p", "-crf", "20", vpath], stdin=subprocess.PIPE)
c = np.array([CX, CY])
for f in range(NF):
    t = f / FPS
    for s in range(SUB):
        ts = t + s * DT
        vel[:, 1] += G * DT
        pos += vel * DT
        d = pos - c
        dist = np.linalg.norm(d, axis=1)
        hit = dist + BR >= R
        if hit.any():
            n = d[hit] / dist[hit, None]
            v = vel[hit]
            v = v - 2 * np.sum(v * n, axis=1)[:, None] * n
            # Enerjiyi koru: toplar hep yükseğe zıplasın (örnekteki canlılık)
            sp = np.linalg.norm(v, axis=1)[:, None]
            v = v / np.maximum(sp, 1e-6) * np.clip(sp, 900, 1500)
            vel[hit] = v
            pos[hit] = c + n * (R - BR - 0.5)
            acilar = np.arctan2(n[:, 1], n[:, 0])
            fark = np.abs((acilar - yay_aci + np.pi) % (2 * np.pi) - np.pi)
            bol = fark <= yay_genislik(ts) / 2
            idx = np.nonzero(hit)[0]
            for k in range(len(idx)):
                olaylar.append((ts, "bol" if bol[k] else "tik"))
            if bol.any() and len(pos) < a.max_top:
                yeni = idx[bol][: a.max_top - len(pos)]
                p2 = pos[yeni].copy()
                v2 = vel[yeni].copy()
                rot = rng.uniform(0.25, 0.6, len(yeni)) * rng.choice([-1, 1], len(yeni))
                cs, sn = np.cos(rot), np.sin(rot)
                v2 = np.stack([v2[:, 0] * cs - v2[:, 1] * sn, v2[:, 0] * sn + v2[:, 1] * cs], axis=1)
                pos = np.vstack([pos, p2]); vel = np.vstack([vel, v2])
                renk += [PALET[rng.integers(len(PALET))] for _ in yeni]
        yay_aci = (yay_aci + YAY_HIZ * DT) % (2 * np.pi)

    img = Image.new("RGB", (W, H), ZEMIN)
    dr = ImageDraw.Draw(img)
    if kar is not None:                      # yılbaşı: hafif yağan kar
        kar[:, 1] = (kar[:, 1] + 1.2) % H
        kar[:, 0] = (kar[:, 0] + 0.4 * np.sin(t + kar[:, 1] / 90)) % W
        for x, y in kar:
            dr.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(60, 64, 80))
    dr.ellipse([CX - R - 3, CY - R - 3, CX + R + 3, CY + R + 3], outline=CEMBER, width=3)
    gw = yay_genislik(t)
    if gw > np.radians(12):
        bas = math.degrees(yay_aci - gw / 2); son = math.degrees(yay_aci + gw / 2)
        rr = R - 12
        dr.arc([CX - rr, CY - rr, CX + rr, CY + rr], bas, son, fill=YAY_RENK, width=22)
    for (x, y), col in zip(pos, renk):
        dr.ellipse([x - BR, y - BR, x + BR, y + BR], fill=col)
    sayi = str(len(pos))
    dr.text((CX, CY - R - 175), a.etiket, font=FONT_ETK, fill=(200, 200, 200), anchor="mm")
    dr.text((CX, CY - R - 110), sayi, font=FONT_SAYI, fill=(255, 255, 255), anchor="mm")
    ff.stdin.write(img.tobytes())
ff.stdin.close(); ff.wait()

# Ses: her çarpma kısa ve keskin bir tık; bölünmeler biraz daha parlak.
SR = 48000
audio = np.zeros(int(a.sure * SR) + SR)
L = int(0.006 * SR)
env = np.exp(-np.arange(L) / (0.0012 * SR))
# Aynı anda çok fazla tık olursa duvar gibi olmasın: 2 ms'lik kova başına en fazla 3 tık
kova = {}
for ts, tur in olaylar:
    k = int(ts * 500)
    if kova.get(k, 0) >= 3:
        continue
    kova[k] = kova.get(k, 0) + 1
    i0 = int(ts * SR)
    nz = rng.normal(0, 1, L)
    nz = np.diff(np.concatenate([[0], nz]))          # yüksek geçiren: keskin tık
    tik = nz * env * (0.9 if tur == "bol" else rng.uniform(0.35, 0.6))
    if tur == "bol":
        tt = np.arange(L) / SR
        tik += 0.5 * np.sin(2 * np.pi * rng.choice([1800, 2200, 2600]) * tt) * env
    audio[i0:i0 + L] += tik
audio = audio[: int(a.sure * SR)]
audio = np.tanh(audio / max(1e-9, np.percentile(np.abs(audio), 99.9)))   # yumuşak sınırlama
pcm = (np.repeat(audio[:, None], 2, axis=1) * 0.8 * 32767).astype(np.int16)
wpath = os.path.join(tmp, "a.wav")
with wave.open(wpath, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vpath, "-i", wpath, "-c:v", "copy",
                "-af", "lowpass=f=14000,aresample=192000,alimiter=limit=0.5:level=false,aresample=48000", "-c:a", "aac", "-b:a", "192k", "-shortest",
                "-movflags", "+faststart", a.out], check=True)
print(f"Hazır: {a.out}  (son top sayısı: {len(pos)}, çarpma: {len(olaylar)})")
