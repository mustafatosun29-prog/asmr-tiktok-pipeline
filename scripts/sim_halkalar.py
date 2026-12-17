#!/usr/bin/env python3
"""İç içe dönen halkalar: kullanıcının seçtiği mekanik (örnek videonun minimal tarzında).

Ortada minik bir top, etrafında boşluklu ve farklı hızlarda dönen iç içe halkalar var. Toplar
yalnızca içteki ilk sağlam halkaya çarpar. Bir top o halkanın boşluğundan dışarı çıkınca halka
parçalanır, parçalar yerçekimiyle dökülür ve bir top daha doğar. Toplar çoğaldıkça halkalar daha hızlı
kırılır, böylece video hızlanarak doruğa çıkar. Son halka kırılınca bütün toplar serbest kalıp ekrandan
dökülür; isteğe bağlı final yazısı belirir (ör. "2027").

Görsel dil örnekle aynıdır: siyah zemin, ince çizgiler, minik renkli toplar, büyük sayaç, keskin tık
sesleri, müzik yok.

Kullanım:
  sim_halkalar.py <cikti.mp4> [--halka 30] [--bosluk 6.5] [--dogum 2] [--max-sure 90] [--tohum 7] [--etiket TOPLAR]
                  [--tema normal|yilbasi] [--final-yazi ""] [--sakin]
Video, son halka kırıldıktan yaklaşık 2,6 sn sonra, final arpejiyle biter. --max-sure yalnızca üst sınırdır; süre
dolmaya yaklaşırsa boşluklar kendiliğinden genişler, böylece final her zaman görünür.
"""
import argparse, math, os, subprocess, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--halka", type=int, default=30)
ap.add_argument("--max-sure", type=float, default=90)
ap.add_argument("--tohum", type=int, default=7)
ap.add_argument("--etiket", default="TOPLAR")
ap.add_argument("--tema", choices=["normal", "yilbasi"], default="normal")
ap.add_argument("--final-yazi", default="")
ap.add_argument("--sakin", action="store_true", help="akşam için: daha yavaş ve yumuşak")
ap.add_argument("--max-top", type=int, default=250)
ap.add_argument("--bosluk", type=float, default=6.5, help="halka boşluğu, derece")
ap.add_argument("--dogum", type=int, default=2, help="her kırılmada doğan top")
a = ap.parse_args()
rng = np.random.default_rng(a.tohum)

W, H, FPS = 1080, 1920, 30
CX, CY = W / 2, H * 0.54
R_DIS, R_IC = 480.0, 110.0
BR = 7.0
G = 900.0 if a.sakin else 1300.0
HIZ_MIN, HIZ_MAX = (650, 1000) if a.sakin else (850, 1350)
SUB = 4
DT = 1 / FPS / SUB
NF_MAX = int(a.max_sure * FPS)
c = np.array([CX, CY])

if a.tema == "yilbasi":
    PALET = [(255, 215, 90), (230, 50, 60), (40, 200, 110), (245, 245, 255), (255, 170, 60)]
    HALKA_RENK = [(225, 190, 90), (200, 60, 70), (60, 170, 100), (230, 230, 240)]
    ZEMIN = (4, 6, 14)
else:
    PALET = [(255, 235, 80), (90, 230, 120), (255, 140, 60), (80, 170, 255), (245, 245, 245), (255, 80, 90)]
    HALKA_RENK = [(225, 225, 230)]
    ZEMIN = (0, 0, 0)

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
F_SAYI, F_ETK, F_FIN = ImageFont.truetype(FB, 92), ImageFont.truetype(FB, 22), ImageFont.truetype(FB, 170)

# Halkalar: dıştan içe yarıçaplar; her birinin boşluğu, dönüş hızı ve yönü farklı
N = a.halka
yaricap = np.linspace(R_IC, R_DIS, N)
bosluk = np.radians(rng.uniform(0.8, 1.2, N) * a.bosluk)
aci = rng.uniform(0, 2 * np.pi, N)
donus = rng.uniform(0.5, 1.3, N) * rng.choice([-1, 1], N) * (0.7 if a.sakin else 1.0)
saglam = np.ones(N, bool)

pos = c + np.array([[rng.uniform(-15, 15), -20.0]])
vel = np.array([[rng.uniform(-300, 300), -200.0]])
renk = [PALET[rng.integers(len(PALET))]]
parcalar = []        # [x, y, vx, vy, açı1, açı2, yarıçap, renk, ömür]
olaylar = []         # (zaman, tür, halka_no)
bitis_kare = None
kar = rng.uniform([0, 0], [W, H], size=(70, 2)) if a.tema == "yilbasi" else None

def ic_halka():
    idx = np.nonzero(saglam)[0]
    return idx[0] if len(idx) else None

tmp = tempfile.mkdtemp()
vpath = os.path.join(tmp, "v.mp4")
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                       "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                       "-pix_fmt", "yuv420p", "-crf", "20", vpath], stdin=subprocess.PIPE)
f = 0
while f < NF_MAX:
    t = f / FPS
    # Süre dolmaya yaklaşırsa boşlukları genişlet: final her zaman görünsün
    genis = 1.0 + max(0.0, (t - 0.6 * a.max_sure) / (0.3 * a.max_sure)) * 2.5
    for s in range(SUB):
        ts = t + s * DT
        aci = (aci + donus * DT) % (2 * np.pi)
        vel[:, 1] += G * DT
        pos += vel * DT
        k = ic_halka()
        if k is None:
            continue
        r = yaricap[k]
        d = pos - c
        dist = np.linalg.norm(d, axis=1)
        hit = dist + BR >= r
        if not hit.any():
            continue
        n = d[hit] / dist[hit, None]
        acilar = np.arctan2(n[:, 1], n[:, 0])
        fark = np.abs((acilar - aci[k] + np.pi) % (2 * np.pi) - np.pi)
        gecti = fark <= bosluk[k] * genis / 2
        idx = np.nonzero(hit)[0]
        if gecti.any():
            # Halka kırılır: parçalara ayrılır, bir top doğar
            saglam[k] = False
            olaylar.append((ts, "kir", k))
            hr = HALKA_RENK[k % len(HALKA_RENK)]
            bas = aci[k] + bosluk[k] / 2
            kalan = 2 * np.pi - bosluk[k]
            for j in range(14):
                a1 = bas + kalan * j / 14
                a2 = a1 + kalan / 14
                am = (a1 + a2) / 2
                sp = rng.uniform(150, 420)
                parcalar.append([0.0, 0.0, math.cos(am) * sp, math.sin(am) * sp - 200, a1, a2, r, hr, 1.0])
            kaynak = idx[gecti][0]
            for _ in range(a.dogum):              # her kırılmada doğan top
                if len(pos) >= a.max_top:
                    break
                pos = np.vstack([pos, c + rng.normal(0, 20, 2)])
                ang = rng.uniform(0, 2 * np.pi)
                vel = np.vstack([vel, np.array([math.cos(ang), math.sin(ang)]) * rng.uniform(HIZ_MIN, HIZ_MAX)])
                renk.append(PALET[rng.integers(len(PALET))])
            if ic_halka() is None:
                bitis_kare = f + int(2.6 * FPS)        # boş ekranda uzun bekleme yok
                olaylar.append((ts + 0.15, "final", 0))
            continue
        # Boşluğa denk gelmeyenler seker; enerji korunur
        v = vel[hit]
        v = v - 2 * np.sum(v * n, axis=1)[:, None] * n
        spd = np.linalg.norm(v, axis=1)[:, None]
        v = v / np.maximum(spd, 1e-6) * np.clip(spd, HIZ_MIN, HIZ_MAX)
        vel[hit] = v
        pos[hit] = c + n * (r - BR - 0.5)
        for _ in idx:
            olaylar.append((ts, "tik", k))

    img = Image.new("RGB", (W, H), ZEMIN)
    dr = ImageDraw.Draw(img)
    if kar is not None:
        kar[:, 1] = (kar[:, 1] + 1.2) % H
        kar[:, 0] = (kar[:, 0] + 0.4 * np.sin(t + kar[:, 1] / 90)) % W
        for x, y in kar:
            dr.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(60, 64, 80))
    for k in range(N):
        if not saglam[k]:
            continue
        r = yaricap[k]
        g = bosluk[k] * genis
        bas = math.degrees(aci[k] + g / 2)
        son = math.degrees(aci[k] - g / 2 + 2 * np.pi)
        dr.arc([CX - r, CY - r, CX + r, CY + r], bas, son, fill=HALKA_RENK[k % len(HALKA_RENK)], width=3)
    yeni = []
    for p in parcalar:                        # kırılan halka parçaları dökülür ve söner
        p[2] *= 0.995; p[3] += G * 0.6 / FPS
        p[0] += p[2] / FPS; p[1] += p[3] / FPS
        p[8] -= 1 / (1.6 * FPS)
        if p[8] > 0:
            r = p[6]; col = tuple(int(v * p[8]) for v in p[7])
            dr.arc([CX + p[0] - r, CY + p[1] - r, CX + p[0] + r, CY + p[1] + r],
                   math.degrees(p[4]), math.degrees(p[5]), fill=col, width=4)
            yeni.append(p)
    parcalar = yeni
    for (x, y), col in zip(pos, renk):
        if -20 < x < W + 20 and -20 < y < H + 20:
            dr.ellipse([x - BR, y - BR, x + BR, y + BR], fill=col)
    dr.text((CX, CY - R_DIS - 190), a.etiket, font=F_ETK, fill=(200, 200, 200), anchor="mm")
    dr.text((CX, CY - R_DIS - 125), str(len(pos)), font=F_SAYI, fill=(255, 255, 255), anchor="mm")
    dr.text((CX, CY + R_DIS + 70), f"{int(saglam.sum())} / {N}", font=F_ETK, fill=(140, 140, 150), anchor="mm")
    if bitis_kare is not None and a.final_yazi:
        alfa = min(1.0, (f - (bitis_kare - int(2.6 * FPS))) / (0.5 * FPS))
        dr.text((CX, CY), a.final_yazi, font=F_FIN, fill=tuple(int(255 * alfa) for _ in range(3)), anchor="mm")
    ff.stdin.write(img.tobytes())
    f += 1
    if bitis_kare is not None and f >= bitis_kare:
        break
ff.stdin.close(); ff.wait()
sure = f / FPS

# Ses: çarpmada keskin tık (iç halkalarda daha tiz); kırılmada cam gibi parlak akor.
SR = 48000
audio = np.zeros(int(sure * SR) + SR)
L = int(0.006 * SR)
env = np.exp(-np.arange(L) / (0.0012 * SR))
kova = {}
PENTA = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21, 24, 26]
for ts, tur, k in olaylar:
    i0 = int(ts * SR)
    if tur == "tik":
        kb = int(ts * 500)
        if kova.get(kb, 0) >= 3:
            continue
        kova[kb] = kova.get(kb, 0) + 1
        nz = np.diff(np.concatenate([[0], rng.normal(0, 1, L)]))
        tt = np.arange(L) / SR
        ton = np.sin(2 * np.pi * (2600 - 120 * k) * tt)
        amp = rng.uniform(0.3, 0.5) * (0.6 if a.sakin else 1.0)
        audio[i0:i0 + L] += (nz * 0.8 + ton * 0.4) * env * amp
    elif tur == "final":                      # son halka: parlak arpej, sessiz bitiş olmasın
        Lk = int(2.6 * SR); fin = np.zeros(Lk)
        for j, nt in enumerate([0, 4, 7, 12, 16, 19, 24]):
            tt = np.arange(int(2.0 * SR)) / SR
            p = sum(np.sin(2 * np.pi * 523.25 * 2 ** (nt / 12) * m * tt) * w for m, w in [(1, 1), (2, 0.3)]) * np.exp(-tt * 2.2)
            o = int(j * 0.08 * SR); fin[o:o + len(p)] += p[: Lk - o] * 0.45
        audio[i0:i0 + Lk] += fin[: len(audio) - i0]
    else:
        Lk = int(1.4 * SR); tt = np.arange(Lk) / SR
        kok = 523.25 * 2 ** (PENTA[(N - 1 - k) % len(PENTA)] / 12)
        akor = sum(np.sin(2 * np.pi * kok * m * tt) * w for m, w in [(1, 1), (1.5, 0.5), (2, 0.35), (3, 0.15)])
        cam = np.diff(np.concatenate([[0], rng.normal(0, 1, Lk)])) * np.exp(-tt * 30) * 0.6
        audio[i0:i0 + Lk] += (akor * np.exp(-tt * 3.2) * 0.5 + cam)
audio = audio[: int(sure * SR)]
audio = np.tanh(audio / max(1e-9, np.percentile(np.abs(audio), 99.95)))
pcm = (np.repeat(audio[:, None], 2, axis=1) * 0.8 * 32767).astype(np.int16)
wpath = os.path.join(tmp, "a.wav")
with wave.open(wpath, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vpath, "-i", wpath, "-c:v", "copy",
                "-af", "lowpass=f=14000,aresample=192000,alimiter=limit=0.5:level=false,aresample=48000",
                "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out], check=True)
print(f"Hazır: {a.out}  (süre: {sure:.1f} sn, top: {len(pos)}, kırılan halka: {N - int(saglam.sum())}/{N})")
