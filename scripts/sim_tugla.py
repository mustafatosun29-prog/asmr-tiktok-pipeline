#!/usr/bin/env python3
"""Kendi kendine oynayan tuğla kırma (brick breaker) videosu.

Üstte labirent desenli piksel tuğla duvarı vardır: koyu koridorlar, koridorları çevreleyen gri
çelik tuğlalar, aralarda kahverengi bloklar ve pembe/şarap rengi dolgu. Altta raket kendi kendine
hareket eder. Bazı sarı tuğlalar kırılınca güçlendirme düşer:
  +3  -> raketten 3 yeni top çıkar
  x3  -> her top üçe katlanır
  <-> -> raket 8 sn genişler
Toplar çoğaldıkça duvar hızla erir. Tüm tuğlalar kırılınca "YOU WIN!" ve yıldızlar çıkar.

Kullanım:
  sim_tugla.py <cikti.mp4> [--tohum 7] [--tema normal|yilbasi] [--final-yazi 2027]
               [--max-sure 85] [--max-top 700] [--guc 26]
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
ap.add_argument("--max-sure", type=float, default=85)
ap.add_argument("--max-top", type=int, default=700)
ap.add_argument("--guc", type=int, default=44, help="güçlendirme tuğlası sayısı")
ap.add_argument("--artis", type=float, default=4.0, help="top tavanının saniyedeki artışı (tempo)")
ap.add_argument("--sans", type=float, default=0.05, help="sıradan tuğladan güçlendirme düşme olasılığı")
a = ap.parse_args()
rng = np.random.default_rng(a.tohum)

W, H, FPS = 1080, 1920, 30
CS = 20                                   # hücre boyu (px)
GC, GR = W // CS, 50                      # 54 sütun x 50 satır
GY = 230                                  # ızgaranın üst kenarı
GB = GY + GR * CS                         # ızgaranın alt kenarı (1070)
PY = 1560                                 # raket yüksekliği
KAYIP_Y = 1720
BR = 6                                    # top yarıçapı
HIZ = 720.0                               # top hızı px/sn
SUB = 4
DT = 1 / FPS / SUB

# ---- renkler
if a.tema == "yilbasi":
    DOLGU, BLOK, CELIK = (150, 38, 52), (30, 105, 62), (150, 150, 160)
else:
    DOLGU, BLOK, CELIK = (128, 52, 84), (112, 66, 38), (120, 120, 126)
ALTIN = (250, 205, 40)
ZEMIN = (22, 22, 26)
KORIDOR = (14, 14, 16)

# ---- labirent üret: hp 0=boş, 1=dolgu, 2=blok, 3=çelik; guc: 0 yok, 1 +3, 2 x3, 3 geniş
hp = np.ones((GR, GC), np.int16)
tur = np.ones((GR, GC), np.int8)          # 1 dolgu, 2 blok, 3 çelik (renk için)
koridor = np.zeros((GR, GC), bool)

def kaz(r0, c0, r1, c1, k=3):
    """(r0,c0)-(r1,c1) düz çizgisi boyunca k kalınlığında koridor aç."""
    rr = range(min(r0, r1), max(r0, r1) + k)
    cc = range(min(c0, c1), max(c0, c1) + k)
    for r in rr:
        for c in cc:
            if 0 <= r < GR and 0 <= c < GC:
                koridor[r, c] = True

# Yılan gibi kıvrılan bir yol: alttan girer, sağa sola dolanarak yukarı çıkar
r, c = GR - 1, int(rng.integers(10, GC - 12))
GIRIS_X = c * CS + 1.5 * CS
kaz(r, c, GR - 6, c)
r = GR - 6
yon = 1 if c < GC // 2 else -1
ILK_YON = yon
while r > 6:
    hedef_c = int(rng.integers(GC - 9, GC - 4)) if yon > 0 else int(rng.integers(3, 8))
    kaz(r, c, r, hedef_c); c = hedef_c
    yeni_r = max(4, r - int(rng.integers(6, 10)))
    kaz(yeni_r, c, r, c); r = yeni_r
    yon = -yon
# üstte bir tur daha
hedef_c = int(rng.integers(GC - 9, GC - 4)) if yon > 0 else int(rng.integers(3, 8))
kaz(r, c, r, hedef_c)

hp[koridor] = 0; tur[koridor] = 0
# koridoru çevreleyen 1 hücrelik çelik duvar
kom = np.zeros_like(koridor)
for dr in (-1, 0, 1):
    for dc in (-1, 0, 1):
        kom |= np.roll(np.roll(koridor, dr, 0), dc, 1)
celik = kom & ~koridor
celik[:, 0] &= koridor[:, 0] | True
hp[celik] = 2; tur[celik] = 3
# koridor alttan açık kalsın (girişin altındaki çelik yok)
hp[GR - 1, koridor[GR - 1]] = 0

# Kahverengi bloklar: dolgu içinde rastgele dikdörtgenler
for _ in range(int(rng.integers(5, 8))):
    h_, w_ = int(rng.integers(3, 7)), int(rng.integers(6, 16))
    r0, c0 = int(rng.integers(1, GR - h_ - 1)), int(rng.integers(1, GC - w_ - 1))
    alan = (slice(r0, r0 + h_), slice(c0, c0 + w_))
    m = tur[alan] == 1
    hp[alan][m] = 2; tur[alan][m] = 2

# Güçlendirme tuğlaları: çelik duvar üzerinde sarı hücreler
guc = np.zeros((GR, GC), np.int8)
aday = np.argwhere(tur == 3)
sec = aday[rng.choice(len(aday), size=min(a.guc, len(aday)), replace=False)]
for i, (gr, gc) in enumerate(sec):
    guc[gr, gc] = [1, 2, 1, 2, 3][i % 5]
    hp[gr, gc] = 1                        # sarı tuğla tek vuruşta kırılır

RENK = {1: DOLGU, 2: BLOK, 3: CELIK}
toplam_tugla = int((hp > 0).sum())

# ---- durum
# açılış: 3 top art arda (aralarında mesafe) neredeyse dik olarak koridora girer
_ac = [math.radians(-90 + ILK_YON * d) for d in (rng.uniform(38, 46), rng.uniform(30, 36), rng.uniform(48, 54))]
pos = np.array([[GIRIS_X + ILK_YON * 25.0 * i, GY + (GR - 5) * CS + CS / 2] for i in range(3)])  # labirentin ilk koridorunda başlar
vel = np.array([[HIZ * math.cos(x), HIZ * math.sin(x)] for x in _ac])
pad_x, pad_w0 = GIRIS_X, 160.0
genis_bitis = -1.0
dusen = []                                 # [x, y, tür]
olay = []                                  # (t, tür, deger)
kirik = 0
bitti_t = None
supur_hiz = None

FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 46)
FONT_S = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 66)
FONT_K = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
FONT_B = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 86)
FONT_F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 120)
BASLIK = ["CAN 3 BALLS CLEAR THE WALL?", "HOW FAST WILL IT FALL?", "3 BALLS VS THE MAZE", "WAIT FOR THE LAST BRICK"][(a.tohum // 10 + a.tohum) % 4]
GUC_RENK = {1: (40, 190, 210), 2: (150, 220, 60), 3: (30, 120, 50)}
GUC_YAZI = {1: "+3", 2: "x3", 3: "<->"}


def hucre(x, y):
    c = np.clip((x // CS).astype(int), 0, GC - 1)
    r = ((y - GY) // CS).astype(int)
    icinde = (y >= GY) & (y < GB) & (x >= 0) & (x < W)
    r = np.clip(r, 0, GR - 1)
    return r, c, icinde


def vur(r, c, t):
    """Vurulan hücrelere hasar ver; kırılanları say, güçlendirme düşür."""
    global kirik
    if len(r) == 0:
        return
    hp_once = hp[r, c].copy()
    np.subtract.at(hp, (r, c), 1)
    np.maximum(hp, 0, out=hp)
    kirilan = (hp_once > 0) & (hp[r, c] == 0)
    for rr, cc in set(zip(r[kirilan].tolist(), c[kirilan].tolist())):
        kirik += 1
        olay.append((t, "kir", int(tur[rr, cc])))
        tur[rr, cc] = 0
        g = int(guc[rr, cc])
        if not g and len(dusen) < 6 and rng.random() < (a.sans * 3 if t < 12 else a.sans):
            g = int(rng.choice([1, 2, 2, 3]))
        if g:
            # kapsül kenardan kesilmesin ve başka bir kapsülle üst üste düşmesin
            x0, y0 = min(max(cc * CS + CS / 2, 26), W - 26), GY + rr * CS + CS / 2
            for kay in sorted(range(-480, 481, 24), key=abs):
                x = x0 + kay
                if 26 <= x <= W - 26 and all(math.hypot(x - d[0], y0 - d[1]) > 46 for d in dusen):
                    break
            dusen.append([x, y0, g])
            guc[rr, cc] = 0
    for rr, cc in zip(r[~kirilan].tolist(), c[~kirilan].tolist()):
        olay.append((t, "tik", 0))


NF_MAX = int(a.max_sure * FPS)
tmp = tempfile.mkdtemp()
vpath = os.path.join(tmp, "v.mp4")
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                       "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                       "-pix_fmt", "yuv420p", "-crf", "20", vpath], stdin=subprocess.PIPE)

kar = rng.uniform([0, 0], [W, H], size=(60, 2)) if a.tema == "yilbasi" else None
son_f = NF_MAX
f = 0
while f < son_f:
    t = f / FPS
    pad_w = pad_w0 * (1.8 if t < genis_bitis else 1.0)
    for s in range(SUB):
        ts = t + s * DT
        if len(pos):
            # x ekseni
            nx = pos[:, 0] + vel[:, 0] * DT
            duvar = (nx < BR) | (nx > W - BR)
            vel[duvar, 0] *= -1
            nx = np.clip(nx, BR, W - BR)
            r, c, ic = hucre(nx + np.sign(vel[:, 0]) * 0, pos[:, 1])
            dolu = ic & (hp[r, c] > 0)
            if dolu.any():
                vur(r[dolu], c[dolu], ts)
                vel[dolu, 0] *= -1
                nx[dolu] = pos[dolu, 0]
            pos[:, 0] = nx
            # y ekseni
            ny = pos[:, 1] + vel[:, 1] * DT
            tavan = ny < GY + BR                  # üstteki başlık alanına top girmesin
            vel[tavan, 1] = np.abs(vel[tavan, 1]); ny[tavan] = GY + BR
            r, c, ic = hucre(pos[:, 0], ny)
            dolu = ic & (hp[r, c] > 0)
            if dolu.any():
                vur(r[dolu], c[dolu], ts)
                vel[dolu, 1] *= -1
                ny[dolu] = pos[dolu, 1]
            # raket
            ras = (vel[:, 1] > 0) & (pos[:, 1] <= PY) & (ny >= PY) & (np.abs(pos[:, 0] - pad_x) <= pad_w / 2 + BR)
            if ras.any():
                ofs = np.clip((pos[ras, 0] - pad_x) / (pad_w / 2), -1, 1)
                aci = np.radians(-90 + ofs * 60 + rng.uniform(-4, 4, ras.sum()))
                vel[ras, 0] = HIZ * np.cos(aci); vel[ras, 1] = HIZ * np.sin(aci)
                ny[ras] = PY - 1
                for _ in range(min(3, int(ras.sum()))):
                    olay.append((ts, "raket", 0))
            pos[:, 1] = ny
            kalan = pos[:, 1] < KAYIP_Y
            pos, vel = pos[kalan], vel[kalan]
        # düşen güçlendirmeler
        for d in dusen:
            d[1] += 420 * DT
        yakalanan = [d for d in dusen if abs(d[1] - PY) < 10 and abs(d[0] - pad_x) <= pad_w / 2 + 18]
        for d in yakalanan:
            dusen.remove(d)
            olay.append((ts, "guc", d[2]))
            tavan = min(a.max_top, int(6 + a.artis * ts))
            if d[2] == 1 and len(pos) < tavan:
                yeni = np.array([[pad_x + dx, PY - 14] for dx in (-20, 0, 20)], float)
                aci = np.radians(-90 + np.array([-30, 0, 30]) + rng.uniform(-5, 5, 3))
                pos = np.vstack([pos, yeni]) if len(pos) else yeni
                v2 = np.stack([HIZ * np.cos(aci), HIZ * np.sin(aci)], 1)
                vel = np.vstack([vel, v2]) if len(vel) else v2
            elif d[2] == 2 and len(pos):
                n = min(len(pos), max(0, (tavan - len(pos)) // 2))
                if n > 0:
                    i = rng.choice(len(pos), n, replace=False)
                    for rot in (0.45, -0.45):
                        cs_, sn_ = math.cos(rot), math.sin(rot)
                        v2 = np.stack([vel[i, 0] * cs_ - vel[i, 1] * sn_, vel[i, 0] * sn_ + vel[i, 1] * cs_], 1)
                        pos = np.vstack([pos, pos[i]]); vel = np.vstack([vel, v2])
            elif d[2] == 3:
                genis_bitis = ts + 8
        dusen = [d for d in dusen if d[1] < KAYIP_Y]

    # top kalmadıysa raketten yeni top
    if len(pos) == 0 and bitti_t is None:
        aci = math.radians(-90 + rng.uniform(-30, 30))
        pos = np.array([[pad_x, PY - 14.0]]); vel = np.array([[HIZ * math.cos(aci), HIZ * math.sin(aci)]])
        olay.append((t, "raket", 0))
    # top azalınca raket 0,5 sn'de bir yeni top atar: duvar yarım kalmasın
    elif bitti_t is None and t > 5 and len(pos) < min(20, 8 + (t - 5) / 2) and f % (FPS // 2) == 0:
        aci = math.radians(-90 + rng.uniform(-35, 35))
        pos = np.vstack([pos, [[pad_x, PY - 14.0]]]); vel = np.vstack([vel, [[HIZ * math.cos(aci), HIZ * math.sin(aci)]]])
        olay.append((t, "raket", 0))
    # raket: aşağı inen en alçak topu (yoksa düşen güçlendirmeyi) takip et
    hedef = None
    if dusen:
        en = max(dusen, key=lambda d: d[1])
        if en[1] > PY - 400:
            hedef = en[0]
    if hedef is None and len(pos):
        inen = vel[:, 1] > 0
        if inen.any():
            idx = np.nonzero(inen)[0]
            hedef = pos[idx[np.argmax(pos[idx, 1])], 0]
        else:
            hedef = pos[np.argmax(pos[:, 1]), 0]
    if hedef is not None:
        pad_x += float(np.clip(hedef - pad_x, -1500 / FPS, 1500 / FPS))
    pad_x = float(np.clip(pad_x, pad_w / 2, W - pad_w / 2))

    # final süpürmesi: %98'den sonra kalan son tuğlalar ~1 sn içinde sırayla patlar (uzun kuyruk olmasın)
    kalan_n = int((hp > 0).sum())
    if bitti_t is None and 0 < kalan_n <= max(8, int(toplam_tugla * (0.02 + max(0, t - 34) * 0.01))):
        if supur_hiz is None:
            supur_hiz = max(1, int(math.ceil(kalan_n / (1.0 * FPS))))
        kk = np.argwhere(hp > 0)
        sec_ = kk[rng.choice(len(kk), min(supur_hiz, len(kk)), replace=False)]
        hp[sec_[:, 0], sec_[:, 1]] = 1
        vur(sec_[:, 0], sec_[:, 1], t)
    if bitti_t is None and (hp > 0).sum() == 0:
        bitti_t = t
        son_f = min(NF_MAX + int(3.5 * FPS), f + int(3.5 * FPS))
        olay.append((t, "kazan", 0))
        dusen = []

    # ---- çizim: ızgara numpy ile
    tuval = np.empty((GR, GC, 3), np.uint8)
    tuval[:] = KORIDOR
    for k, col in RENK.items():
        tuval[(hp > 0) & (tur == k)] = col
    tuval[(hp > 0) & (guc > 0)] = ALTIN
    # yarı kırık tuğlalar biraz koyu
    yari = (hp > 0) & (((tur == 2) & (hp == 1)) | ((tur == 3) & (hp < 2)))
    tuval[yari] = (tuval[yari] * 0.72).astype(np.uint8)
    blok = np.repeat(np.repeat(tuval, CS, 0), CS, 1)
    dolu_maske = np.repeat(np.repeat(hp > 0, CS, 0), CS, 1)
    cizgi = np.zeros((CS, CS), bool); cizgi[0, :] = True; cizgi[:, 0] = True
    cizgi = np.tile(cizgi, (GR, GC)) & dolu_maske
    blok[cizgi] = (blok[cizgi] * 0.55).astype(np.uint8)
    kare = np.empty((H, W, 3), np.uint8); kare[:] = ZEMIN
    kare[GY:GB] = blok
    img = Image.fromarray(kare)
    dr = ImageDraw.Draw(img)
    if kar is not None:
        kar[:, 1] = (kar[:, 1] + 1.0) % H
        for x, y in kar:
            if GB <= y:
                dr.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(70, 72, 86))
    # raket
    dr.rounded_rectangle([pad_x - pad_w / 2, PY, pad_x + pad_w / 2, PY + 14], 5, fill=(235, 80, 80))
    # düşen güçlendirmeler
    for x, y, g in dusen:
        dr.ellipse([x - 18, y - 18, x + 18, y + 18], fill=GUC_RENK[g], outline=(255, 255, 255), width=2)
        if g == 3:                                # genişletme: çift yönlü ok
            dr.line([(x - 8, y), (x + 8, y)], fill=(255, 255, 255), width=4)
            for yn in (-1, 1):
                dr.polygon([(x + yn * 14, y), (x + yn * 6, y - 7), (x + yn * 6, y + 7)], fill=(255, 255, 255))
        else:
            dr.text((x, y), GUC_YAZI[g], font=FONT_K, fill=(255, 255, 255), anchor="mm")
    for x, y in pos:
        dr.ellipse([x - BR, y - BR, x + BR, y + BR], fill=(245, 245, 245))
    # alt bilgi
    yuzde = int(100 * kirik / max(1, toplam_tugla))
    dr.text((W / 2, 98), BASLIK, font=FONT, fill=(255, 255, 255), anchor="mm",
            stroke_width=4, stroke_fill=(0, 0, 0))
    dr.text((W / 2, 170), f"{len(pos)} BALLS  ·  {yuzde}%", font=FONT_S, fill=(255, 215, 70), anchor="mm",
            stroke_width=5, stroke_fill=(0, 0, 0))
    dr.line([(0, GY - 3), (W, GY - 3)], fill=(235, 235, 240), width=5)
    if bitti_t is not None and t >= bitti_t + 0.2:
        al = min(1.0, (t - bitti_t - 0.2) / 0.5)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        od.rounded_rectangle([170, 780, W - 170, 1120], 36, fill=(30, 30, 34, int(235 * al)))
        od.text((W / 2, 870), "YOU WIN!", font=FONT_B, fill=(255, 255, 255, int(255 * al)), anchor="mm")
        for i in range(3):
            cx = W / 2 + (i - 1) * 110; cy = 1010
            nok = []
            for k in range(10):
                rr_ = 42 if k % 2 == 0 else 18
                aa = -math.pi / 2 + k * math.pi / 5
                nok.append((cx + rr_ * math.cos(aa), cy + rr_ * math.sin(aa)))
            if t >= bitti_t + 0.5 + 0.35 * i:
                od.polygon(nok, fill=(255, 205, 40, int(255 * al)))
        if a.final_yazi:
            od.text((W / 2, 1290), a.final_yazi, font=FONT_F, fill=(255, 215, 90, int(255 * al)),
                    anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0, int(255 * al)))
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

kova = {}
for ts, tr, d in olay:
    if tr in ("kir", "tik", "raket"):
        k = int(ts * 200)                     # 5 ms'lik kova başına en fazla 2 ses
        if kova.get(k, 0) >= 2:
            continue
        kova[k] = kova.get(k, 0) + 1
    if tr == "kir":
        fr = {1: 1320, 2: 990, 3: 660}.get(d, 1100) * rng.uniform(0.97, 1.03)
        n = int(0.05 * SR); tt = np.arange(n) / SR
        ekle(ts, 0.28 * np.sin(2 * np.pi * fr * tt) * np.exp(-tt * 70))
    elif tr == "tik":
        n = int(0.02 * SR); tt = np.arange(n) / SR
        ekle(ts, 0.12 * np.sin(2 * np.pi * 520 * tt) * np.exp(-tt * 160))
    elif tr == "raket":
        n = int(0.06 * SR); tt = np.arange(n) / SR
        ekle(ts, 0.22 * np.sin(2 * np.pi * 330 * tt) * np.exp(-tt * 50))
    elif tr == "guc":
        for j, nota in enumerate([0, 7, 12]):
            fr = 784 * 2 ** (nota / 12); n = int(0.25 * SR); tt = np.arange(n) / SR
            ekle(ts + 0.06 * j, 0.25 * np.sin(2 * np.pi * fr * tt) * np.exp(-tt * 9))
    elif tr == "kazan":
        for j, nota in enumerate([0, 4, 7, 12, 16, 19, 24]):
            fr = 523.25 * 2 ** (nota / 12); n = int(0.9 * SR); tt = np.arange(n) / SR
            ekle(ts + 0.12 * j, 0.32 * np.sin(2 * np.pi * fr * tt) * np.exp(-tt * 3.5))
audio = audio[: int(SURE * SR)]
audio = np.tanh(audio / max(1e-9, np.percentile(np.abs(audio), 99.9)))
pcm = (np.repeat(audio[:, None], 2, axis=1) * 0.5 * 32767).astype(np.int16)
wpath = os.path.join(tmp, "a.wav")
with wave.open(wpath, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vpath, "-i", wpath, "-c:v", "copy",
                "-af", "lowpass=f=14000,aresample=192000,alimiter=limit=0.5:level=false,aresample=48000",
                "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out], check=True)
kalan_t = int((hp > 0).sum())
print(f"Hazır: {a.out}  (süre: {SURE:.1f} sn, kazanma: {bitti_t if bitti_t is None else round(bitti_t, 1)} sn, "
      f"kalan tuğla: {kalan_t}/{toplam_tugla}, son top: {len(pos)})")
if bitti_t is None:
    raise SystemExit("HATA: duvar bitmedi, final yok. Başka tohumla yeniden üret.")
