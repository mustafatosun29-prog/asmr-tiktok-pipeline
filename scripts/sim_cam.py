#!/usr/bin/env python3
"""Cam dayanır mı: toplar cam tabana yağar; cam esner, çatlar ve tam N. topta kırılır, hepsi aşağı dökülür.
Soru: "Kaç top camı kırar?" N tohumdan gelir (380-560). Ekrandaki sayı cama ya da yığına gerçekten değen top sayısıdır.

  sim_cam.py <cikti.mp4> [--tohum 7] [--tema normal|yilbasi] [--final-yazi ...] [--dil en|tr] [--fps 60] [--onizleme]
numba gerekir; yoksa ücretsiz kurulur.
"""
import argparse, math, os, subprocess, tempfile, wave
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from sim_katlama import W, H, TON, njit, tonla, yazi

SOL, SAG = 90, 990                          # duvarlar
AGIZ, CAM, KAL, TABAN = 420, 1170, 62, 1690   # hazne ağzı, camın üstü, cam kalınlığı, zemin
PALET = [  # fon + dalga renkleri (doğrusal)
    ((0.030, 0.040, 0.095), [(0.02, 0.36, 0.90), (0.06, 0.66, 0.20), (0.95, 0.72, 0.05), (1.0, 0.30, 0.03), (0.90, 0.04, 0.18), (0.60, 0.05, 0.75)]),
    ((0.070, 0.035, 0.095), [(0.95, 0.10, 0.45), (1.0, 0.42, 0.12), (1.0, 0.80, 0.20), (0.15, 0.75, 0.35), (0.05, 0.50, 0.90), (0.45, 0.15, 0.90)]),
    ((0.022, 0.070, 0.075), [(1.0, 0.78, 0.35), (1.0, 0.40, 0.10), (0.85, 0.05, 0.10), (0.90, 0.88, 0.85), (0.05, 0.60, 0.70), (0.02, 0.22, 0.60)]),
    ((0.045, 0.040, 0.115), [(0.10, 0.85, 0.55), (0.05, 0.60, 0.90), (0.35, 0.20, 0.95), (0.90, 0.12, 0.70), (1.0, 0.28, 0.15), (1.0, 0.75, 0.10)])]
YIL = ((0.018, 0.070, 0.045), [(0.80, 0.02, 0.04), (0.95, 0.62, 0.12), (0.03, 0.42, 0.10), (0.90, 0.90, 0.90), (0.80, 0.02, 0.04), (0.95, 0.62, 0.12)])


def delik(z):
    """Kırılmadan z saniye sonra ortadan açılan boşluğun yarı genişliği (0-1)."""
    return 0.0 if z <= 0 else 0.13 + z / 1.25


@njit(cache=True)
def adim(x, v, r, n, degdi, ys0, D, bos, h, alt, vur):
    """n topu alt kez h saniye ilerlet (konum tabanlı). bos: ortadaki boşluğun yarı genişliği (0-1); D: ortadaki esneme."""
    B = 42; GX, GY = 28, 50; bas = np.full((GY, GX), -1); son = np.empty(len(x), np.int64); on = np.empty_like(x); yk = (SOL + SAG) / 2; yg = (SAG - SOL) / 2
    for _ in range(alt):
        bas[:] = -1
        for i in range(n):
            if bos > 0:                                                      # duvara yaslı dik top sütunları devrilsin
                if x[i, 0] < SOL + r[i] + 4: v[i, 0] += 1100 * h
                elif x[i, 0] > SAG - r[i] - 4: v[i, 0] -= 1100 * h
            v[i, 1] += 2600 * h; on[i, 0] = x[i, 0]; on[i, 1] = x[i, 1]; x[i, 0] += v[i, 0] * h; x[i, 1] += v[i, 1] * h
            a, b = min(GY - 1, max(0, int(x[i, 1] / B))), min(GX - 1, max(0, int(x[i, 0] / B))); son[i] = bas[a, b]; bas[a, b] = i
        for it in range(4):
            for i in range(n):
                a, b = min(GY - 1, max(0, int(x[i, 1] / B))), min(GX - 1, max(0, int(x[i, 0] / B)))
                for aa in range(max(0, a - 1), min(GY, a + 2)):
                    for bb in range(max(0, b - 1), min(GX, b + 2)):
                        j = bas[aa, bb]
                        while j >= 0:
                            if j < i:
                                dx, dy = x[i, 0] - x[j, 0], x[i, 1] - x[j, 1]; d2 = dx * dx + dy * dy; R = r[i] + r[j]
                                if d2 < R * R and d2 > 1e-9:
                                    d = math.sqrt(d2); k = (R - d) * 0.5; nx, ny = dx / d, dy / d
                                    x[i, 0] += nx * k; x[i, 1] += ny * k; x[j, 0] -= nx * k; x[j, 1] -= ny * k
                                    tx = (x[i, 0] - on[i, 0]) - (x[j, 0] - on[j, 0]); ty = (x[i, 1] - on[i, 1]) - (x[j, 1] - on[j, 1])
                                    c = -tx * ny + ty * nx; c = max(-0.12 * k, min(0.12 * k, c)) * 0.5
                                    x[i, 0] += ny * c; x[i, 1] -= nx * c; x[j, 0] -= ny * c; x[j, 1] += nx * c
                                    if degdi[i] != degdi[j]: degdi[i] = 1; degdi[j] = 1
                            j = son[j]
            for i in range(n):
                if x[i, 0] < SOL + r[i]: x[i, 0] = SOL + r[i]
                if x[i, 0] > SAG - r[i]: x[i, 0] = SAG - r[i]
                u = (x[i, 0] - yk) / yg
                if abs(u) >= bos:
                    y = ys0 + D * (1 - u * u) - r[i]
                    if x[i, 1] > y and (bos == 0 or on[i, 1] < y + 8): x[i, 1] = y; degdi[i] = 1; x[i, 0] -= (x[i, 0] - on[i, 0]) * 0.06
                if x[i, 1] > TABAN - r[i]:
                    if it == 0 and v[i, 1] > 350: vur[0] += 1
                    x[i, 1] = TABAN - r[i]; x[i, 0] -= (x[i, 0] - on[i, 0]) * 0.10
        for i in range(n):
            v[i, 0] = (x[i, 0] - on[i, 0]) / h * 0.9985; v[i, 1] = (x[i, 1] - on[i, 1]) / h * 0.9995
            if v[i, 1] < -260: v[i, 1] = -260
            s = math.sqrt(v[i, 0] ** 2 + v[i, 1] ** 2)
            if s > 1900: v[i, 0] *= 1900 / s; v[i, 1] *= 1900 / s


@njit(cache=True, fastmath=True)
def toplar(img, x, r, renk, n, ust):
    for i in range(n):
        cx, cy, R = x[i, 0], x[i, 1], r[i]
        for a in range(max(ust, int(cy - R - 1)), min(H, int(cy + R + 2))):
            for b in range(max(0, int(cx - R - 1)), min(W, int(cx + R + 2))):
                u, w = (b - cx) / R, (a - cy) / R; q = math.sqrt(u * u + w * w); k = min(1.0, max(0.0, (1 - q) * R + 0.5))
                if k <= 0: continue
                z = math.sqrt(max(0.0, 1 - q * q)); isik = max(0.0, -0.45 * u - 0.66 * w + 0.60 * z)
                g = 0.20 + 0.95 * isik; sp = max(0.0, 1 - ((u + 0.36) ** 2 + (w + 0.42) ** 2) / 0.050); sp = sp * sp * 0.85
                ke = 0.22 * max(0.0, q - 0.72) / 0.28 * max(0.0, w)          # alttan yansıyan ışık
                for c in range(3): img[a, b, c] += k * (renk[i, c] * (g + ke) + sp - img[a, b, c])


def catlaklar(rng, N):
    """Her çatlak: (doğduğu top sayısı, [(x, y 0-1, x, y, başlama 0-1, bitme 0-1)...])."""
    oran = sorted(rng.uniform(0.18, 0.97, 7)); oran[0] = rng.uniform(0.07, 0.11); cat = []
    def dal(x, y, yon, dik, uz, t0, liste, derin):
        n = max(2, int(uz / 22))
        for i in range(n):
            t1 = t0 + (1 - t0) / n * 1.0 if i == n - 1 else t0 + 0.9 * (1 - t0) / n
            x2 = x + yon * rng.uniform(10, 34); y2 = min(1.0, max(0.0, y + dik * rng.uniform(0.04, 0.34) + rng.normal(0, 0.05)))
            liste.append((x, y, x2, y2, t0, t1, (4, 2, 1)[derin] if i < n * 0.6 else (2, 1, 1)[derin])); x, y, t0 = x2, y2, t1
            if derin < 2 and rng.random() < 0.17: dal(x, y, yon * rng.choice([-1, 1, 1]), rng.choice([-1, 1]), uz * 0.45, t0, liste, derin + 1)
            if y in (0.0, 1.0): dik = -dik
    for k, o in enumerate(oran):
        ls = []; x = (SOL + SAG) / 2 + rng.normal(0, 215 if k else 40)
        for yon in (-1, 1): dal(x, 1.0, yon, -1, rng.uniform(50, 120) * (1 + 1.5 * o), 0.0, ls, 0)
        cat.append([int(o * N), ls])
    return cat


def coz(tohum, fps, tema):
    rng = np.random.default_rng(tohum); N = int(rng.integers(380, 561)); pal = YIL if tema == "yilbasi" else PALET[rng.integers(len(PALET))]
    r = rng.uniform(14.5, 18.5, N); r[-1] = 24.0
    dal = int(rng.integers(55, 85)); ren = np.array([pal[1][(i // dal) % len(pal[1])] for i in range(N)]) * rng.uniform(0.82, 1.12, (N, 1)); ren[-1] = (1.0, 0.74, 0.16) if tema != "yilbasi" else (0.95, 0.95, 1.0)
    ara = int(N * rng.uniform(0.50, 0.72))                                   # yanıltıcı duraklama
    hiz = (N - 40) / 10.5; t = -0.30; cik = []
    for i in range(N - 1):
        cik.append(t); t += max(1 / hiz, 0.21 * 0.90 ** i)
        if i == ara - 1: t += 0.90
        if i == ara: t += 0.45
    x = np.zeros((N, 2)); v = np.zeros((N, 2)); degdi = np.zeros(N, np.int64); onceki = []
    for i in range(N):                                                       # hazneden çıkış yeri: son çıkanlarla çakışmasın
        for _ in range(60):
            p = rng.uniform(SOL + 45, SAG - 45) if i not in (0, ara, N - 1) else W / 2 + rng.normal(0, 45)
            if all(abs(p - q) > 46 for q in onceki[-7:]): break
        onceki.append(p); x[i] = (p, AGIZ - 25)
        v[i] = (rng.normal(0, 40), 260)
    x[0, 1] = AGIZ + 210; v[0, 1] = 1050; x[1, 1] = AGIZ + 30; v[1, 1] = 500; cik[1] = 0.0   # ilk karede düşen top olsun
    cat = catlaklar(rng, N); cat.append([ara + 1, catlaklar(rng, N)[6][1]]); son_cat = catlaklar(rng, N)[5:7]
    kare, D, dal_, DS = [], 0.0, 0.0, []; say, olay, ses = [], [], []; kirik = None; bek = None; SUB = 720 // fps; zaman = 0.0; f = 0; cizgi = []; parca = None; hedef = 0.0
    dogan = {}
    while True:
        t = f / fps; yv = 1.0
        if kirik is None:
            n = int(np.searchsorted(cik, t, side="right")); y = int(degdi[:n].sum())
            if n == N - 1 and y == N - 1 and bek is None: bek = t; olay.append(("bekle", t))
            if bek is not None and t > bek + 0.95: n = N
            for k, (dg, ls) in enumerate(cat):
                if y >= dg and k not in dogan: dogan[k] = t; olay.append(("catlak", t)); dal_ = 1.0; cizgi.append((t, 0.35, ls))
            if bek is not None and len(cizgi) == len(cat):                   # son bekleyişte çatlak yavaşça yürür
                for c in son_cat: cizgi.append((bek + 0.05, 1.0, c[1]))
            if bek is not None and any(abs(t - bek - 0.42 * j) < 0.5 / fps for j in range(4)): dal_ = 1.3     # kalp atışıyla cam titrer
            hedef = 34 * (y / N) ** 1.25; dal_ *= 0.92; D += (hedef - D) * 0.10
            if n == N and degdi[-1]: kirik = f; olay.append(("kirik", t))
        else:
            s = t - kirik / fps; yv = 0.20 if s < 0.55 else min(1.0, 0.20 + 0.80 * (s - 0.55) / 0.5)
        kare.append(x[:n].astype(np.float32).copy()); say.append(int(degdi[:n].sum())); DS.append(D + 4.5 * dal_ * math.sin(t * 70)); vur = np.zeros(1, np.int64); eski = degdi.sum()
        zaman += yv / fps if kirik is not None else 0
        adim(x, v, r, n, degdi, float(CAM), DS[-1], delik(zaman) if kirik is not None else 0.0, yv / 720, SUB, vur); ses.append((int(degdi.sum() - eski), int(vur[0]), zaman)); f += 1
        if kirik is not None and t > kirik / fps + 5.4: break
        if t > 60: raise RuntimeError("oturmadı")
    # cam kırıkları
    nx, ny = 26, 4; g = np.stack(np.meshgrid(np.linspace(SOL, SAG, nx), np.linspace(0, KAL, ny)), -1); jit = rng.uniform(-0.38, 0.38, g.shape) * [(SAG - SOL) / nx, KAL / ny]
    jit[:, 0, 0] = jit[:, -1, 0] = 0; jit[0, :, 1] = jit[-1, :, 1] = 0; g = g + jit; u = (g[..., 0] - W / 2) / ((SAG - SOL) / 2); g[..., 1] += CAM + D * (1 - u * u); kir = []
    for a in range(ny - 1):
        for b in range(nx - 1):
            p = [g[a, b], g[a, b + 1], g[a + 1, b + 1], g[a + 1, b]]
            for uc in (((0, 1, 2), (0, 2, 3)) if rng.random() < 0.5 else ((0, 1, 3), (1, 2, 3))):
                q = np.array([p[k] for k in uc]); m = q.mean(0); uz = (m[0] - W / 2) / 450
                kir.append((q - m, m, np.array([uz * 260 + rng.normal(0, 150), rng.uniform(-420, 260) * (1.1 - abs(uz))]), rng.normal(0, 7), rng.uniform(0.25, 0.9)))
    return dict(N=N, r=r, ren=ren, kare=kare, say=say, D=DS, cizgi=cizgi, olay=olay, ses=ses, kirik=kirik, kir=kir, bek=bek, sure=f / fps, fon=pal[0])


def bolum_ciz(is_):
    yol, fps, f0, f1, s, kare, metin, kucuk, snow = is_
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
                           "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-threads", "1", "-pix_fmt", "yuv420p", yol], stdin=subprocess.PIPE)
    cik = np.empty((H, W, 3), np.uint8); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); N, K = s["N"], s["kirik"]
    isik = 0.40 + 1.0 * np.exp(-(((xx - W / 2) / 640) ** 2 + ((yy - 1000) / 760) ** 2)); gren = 1 + np.random.default_rng(3).normal(0, 0.03, (H, W)).astype(np.float32)
    ic = ((xx > SOL) & (xx < SAG) & (yy > AGIZ) & (yy < TABAN)).astype(np.float32)
    fon = np.array(s["fon"], np.float32)[None, None] * (isik * gren * (1 - 0.30 * ic))[..., None]
    for a, b in ((SOL - 14, SOL), (SAG, SAG + 14)):                         # cam duvarlar
        fon[AGIZ:TABAN + 14, a:b] += np.array([0.10, 0.14, 0.18], np.float32); fon[AGIZ:TABAN + 14, a + 3:a + 5] += 0.28
    fon[TABAN:TABAN + 14, SOL - 14:SAG + 14] += np.array([0.12, 0.16, 0.20], np.float32); fon[TABAN:TABAN + 2, SOL:SAG] += 0.25
    kol = np.arange(SOL, SAG); u = (kol - W / 2) / ((SAG - SOL) / 2); perde = np.ones(1)
    for f in range(f0, f1):
        t = f / fps; x = kare[f - f0]; n = len(x); img = fon.copy(); D = s["D"][min(f, K)]; yuk = min(1.0, s["say"][f] / N)
        for (sx, sy, sr, sv, sf) in snow:
            y1 = (sy + sv * t) % (H + 40) - 20; x1 = sx + 22 * math.sin(t * 0.8 + sf); ya, yb, xa, xb = max(0, int(y1) - 8), min(H, int(y1) + 9), max(0, int(x1) - 8), min(W, int(x1) + 9)
            if ya >= yb or xa >= xb or y1 < 400: continue
            gy, gx = np.mgrid[ya:yb, xa:xb]; img[ya:yb, xa:xb] += (0.16 * np.clip(sr + 0.5 - np.hypot(gx - x1, gy - y1), 0, 1))[..., None].astype(np.float32)
        ince = Image.new("L", (W, H), 0); di = ImageDraw.Draw(ince)
        if f > K:
            for (q, m, hv, w, al) in s["kir"]:
                z = s["ses"][f][2] - max(0.0, (abs(m[0] - W / 2) / 450 - 0.13) * 1.25)
                if z <= 0: continue
                y = m[1] + hv[1] * z + 1150 * z * z; bit = TABAN - 8
                if y > bit: continue
                al = al * min(1.0, (bit - y) / 300)
                px = m[0] + hv[0] * z; px = 2 * (SOL + 20) - px if px < SOL + 20 else px; px = 2 * (SAG - 20) - px if px > SAG - 20 else px; px = min(SAG - 20, max(SOL + 20, px)); c, si = math.cos(w * z), math.sin(w * z); p = [(px + a * c - b * si, y + a * si + b * c) for a, b in q]
                di.polygon(p, fill=int(35 + 75 * al)); di.line(p + [p[0]], fill=int(110 + 145 * al) if y < bit - 160 else int(255 * al), width=2)
            c2 = np.asarray(ince, np.float32)[..., None] / 255; img = np.ascontiguousarray((img * (1 - 0.5 * c2) + c2 * np.array([1.0, 0.62, 0.52], np.float32)).astype(np.float32))
        toplar(img, x.astype(np.float64), s["r"], s["ren"], n, AGIZ - 20)
        bos = 0.0 if f <= K else delik(s["ses"][f][2])
        if bos < 1:                                                          # cam taban: esner, yük arttıkça kızarır
            nab = 1.0 if s["bek"] is None or t < s["bek"] or f > K else 1 + 0.9 * math.exp(-((t - s["bek"]) % 0.42) / 0.13)
            ys = CAM + D * (1 - u * u); renk = np.array([0.10, 0.34, 0.42]) * (1 - yuk ** 2) + np.array([0.70, 0.17, 0.10]) * yuk ** 2 * nab
            sat = np.arange(CAM - 8, CAM + KAL + 56)[:, None]; w = np.clip(sat - ys[None] + 0.5, 0, 1) * np.clip(ys[None] + KAL - sat + 0.5, 0, 1)
            w = w * np.clip((np.abs(u) - bos) * 450 + 0.5 + 9 * np.sin(sat * 0.35), 0, 1) if bos > 0 else w; v = (sat - ys[None]) / KAL; par = 0.35 + 0.9 * np.exp(-((v - 0.03) / 0.045) ** 2) * 1.6 + 0.5 * np.exp(-((v - 0.96) / 0.05) ** 2) + 0.18 * np.exp(-((v - 0.28) / 0.10) ** 2)
            bl = img[CAM - 8:CAM + KAL + 56, SOL:SAG]; bl[:] = bl * (1 - 0.38 * w[..., None]) + (w * par)[..., None] * renk
            for a in (SOL - 14, SAG - 26):                                   # yan tutucular
                img[CAM + KAL + 1:CAM + KAL + 22, a:a + 40] = (0.30, 0.32, 0.36); img[CAM + KAL + 1:CAM + KAL + 4, a:a + 40] = (0.7, 0.72, 0.76)
        for a in (AGIZ - 34,): img[a:a + 34, SOL - 24:SAG + 24] = np.linspace(0.42, 0.10, 34)[:, None, None] * np.array([0.8, 0.9, 1.0]); img[a:a + 3, SOL - 24:SAG + 24] = 0.8
        if K <= f < K + 5: img[AGIZ:TABAN] += 0.40 * (1 - (f - K) / 5) * np.exp(-((yy[AGIZ:TABAN] - CAM) / 170) ** 2 - ((xx[AGIZ:TABAN] - W / 2) / 330) ** 2)[..., None]
        cz = Image.new("L", (W, H), 0); d = ImageDraw.Draw(cz);
        if bos < 1:
            def nk(px, py): return px, CAM + D * (1 - ((px - W / 2) / 450) ** 2) + py * KAL
            for (t0, sr, ls) in s["cizgi"]:
                g = (t - t0) / sr
                if g <= 0: continue
                for (a, b, a2, b2, u0, u1, kn) in ls:
                    if g <= u0 or min(abs(a - W / 2), abs(a2 - W / 2)) < bos * 450 or not (SOL < a < SAG and SOL < a2 < SAG): continue
                    q = min(1.0, (g - u0) / max(1e-6, u1 - u0)); d.line([nk(a, b), nk(a + (a2 - a) * q, b + (b2 - b) * q)], fill=(150, 190, 235, 255, 255)[kn], width=kn)
        if f >= min([c[0] for c in s["cizgi"]], default=9) * fps:
            c1 = np.asarray(cz, np.float32) / 255; img += (0.95 * c1)[..., None]
        img = np.ascontiguousarray(img.astype(np.float32))
        p8 = Image.fromarray((np.clip(img[::8, ::8] - 0.62, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))
        tonla(img, np.asarray(p8.resize((W, H), Image.BILINEAR)), perde, TON, cik)
        if K < f < K + 24:
            q = int(round(13 * (1 - (f - K) / 24) * math.sin((f - K) * 2.1))); cik2 = np.roll(cik, q, 0)
        else: cik2 = cik
        im = Image.fromarray(cik2); d = ImageDraw.Draw(im); SARI = (255, 214, 64)
        def yz(xy, m, boy, c=(255, 255, 255), kalin=True, en=980, st=4):
            while yazi(boy, kalin).getlength(m) > en: boy -= 2
            d.text(xy, m, font=yazi(boy, kalin), fill=c, anchor="mm", stroke_width=st, stroke_fill=(0, 0, 0))
        k = s["say"][f]
        if f <= K:
            yz((W / 2, 92), metin[0], 54, st=4); yz((W / 2, 205), str(k), int(150 * (1 + (0.10 if f and s["say"][f - 1] != k and k < 12 else 0))), SARI, st=6)
            yz((W / 2, 312), metin[4] if s["bek"] is not None and t > s["bek"] + 0.10 else (metin[1] if k == 1 else metin[2]), 56, st=4)
        else:
            b = 1 + 0.16 * max(0.0, 1 - (f - K) / 16)
            yz((W / 2, 92), kucuk or metin[3], 54, st=4); yz((W / 2, 205), str(N), int(158 * b), SARI, st=6); yz((W / 2, 312), metin[2], 56, st=4)
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    if ff.wait(): raise RuntimeError("ffmpeg hatası")
    return yol


def ses_yap(yol, s, fps, tohum):
    SR = 48000; rng = np.random.default_rng(tohum + 1); sure = s["sure"]; o = np.zeros((int(sure * SR) + 6 * SR, 2)); kt = s["kirik"] / fps
    def ekle(t0, sig, pan=0.5):
        i = int(max(0, t0) * SR); o[i:i + len(sig), 0] += sig * math.sqrt(1 - pan); o[i:i + len(sig), 1] += sig * math.sqrt(pan)
    def bant(n, a, b):
        S = np.fft.rfft(rng.normal(0, 1, n)); fr = np.fft.rfftfreq(n, 1 / SR)
        S *= np.exp(-((np.log(np.maximum(fr, 1)) - math.log(math.sqrt(a * b))) / (math.log(b / a) / 2)) ** 2); q = np.fft.irfft(S, n); return q / np.abs(q).max()
    def can(fr, uz, son, g):
        t = np.arange(int(uz * SR)) / SR
        return g * np.minimum(1, t / 0.002) * np.minimum(1, (uz - t) / 0.02) * (np.sin(2 * np.pi * fr * t) + 0.35 * np.sin(2 * np.pi * fr * 2.76 * t) * np.exp(-son * t)) * np.exp(-son * t)
    tt = np.arange(int(0.45 * SR)) / SR; davul = np.sin(2 * np.pi * (46 * tt + 5 * (1 - np.exp(-tt * 28)))) * np.exp(-tt * 9)
    pen = [0, 2, 4, 7, 9]; sayac = 0
    tik = [bant(int(0.04 * SR), q, q * 2) * np.exp(-np.arange(int(0.04 * SR)) / SR * 130) for q in (900, 1300, 1900, 2700) for _ in range(3)]
    for f, (yeni, yer, _) in enumerate(s["ses"]):
        if f <= s["kirik"]:
            for j in range(yeni):
                sayac += 1; az = max(0.30, 1 - sayac / 40)
                ekle((f + rng.random()) / fps, tik[rng.integers(len(tik))] * 0.20 * az, rng.uniform(0.15, 0.85))
                if sayac < 14 or sayac % 5 == 0:
                    k = int(sayac / s["N"] * 14); ekle(f / fps, can(523.25 * 2 ** ((pen[(k + sayac // 5) % 5] + 12 * (k // 5)) / 12), 0.35, 12, 0.13 * max(0.5, az)), rng.uniform(0.2, 0.8))
        for j in range(min(6, yer)): ekle((f + rng.random()) / fps, tik[rng.integers(len(tik))] * rng.uniform(0.06, 0.15), rng.uniform(0.1, 0.9))
    for ad, t in s["olay"]:
        if ad == "catlak":                                                   # gıcırtı + çıtırtı
            ekle(t, bant(int(0.05 * SR), 2500, 9000) * np.exp(-np.arange(int(0.05 * SR)) / SR * 90) * 0.50); ekle(t, davul * 0.35)
            for _ in range(7): n = int(0.018 * SR); ekle(t + rng.exponential(0.09), bant(n, 3000, 9000) * np.exp(-np.arange(n) / n * 5) * rng.uniform(0.10, 0.28), rng.uniform(0.2, 0.8))
        if ad == "bekle":                                                    # son bekleyiş: kalp atışı + yükselen ses
            for j in range(4): ekle(t + 0.42 * j, davul * 0.45)
            n = int((kt - t) * SR); u = np.arange(n) / n; ekle(t, 0.10 * u ** 1.5 * np.sin(2 * np.pi * np.cumsum(98 * 2 ** (u * 1.5)) / SR) * np.minimum(1, (1 - u) * 80))
            for _ in range(16): n = int(0.015 * SR); ekle(t + rng.uniform(0.15, 1.6), bant(n, 3000, 9000) * np.exp(-np.arange(n) / n * 5) * rng.uniform(0.06, 0.18), rng.uniform(0.2, 0.8))
    n = int(1.3 * SR); q = np.arange(n) / SR; ekle(kt, bant(n, 2200, 10000) * np.exp(-q * 5.5) * 0.75); ekle(kt, davul * 1.0); ekle(kt, bant(n, 300, 1400) * np.exp(-q * 9) * 0.45)
    for _ in range(60): ekle(kt + rng.exponential(0.45), can(rng.uniform(2100, 6800), 0.35, rng.uniform(12, 26), rng.uniform(0.03, 0.10)), rng.uniform(0.05, 0.95))
    n = int(2.2 * SR); q = np.arange(n) / SR; ekle(kt + 0.5, bant(n, 180, 900) * np.minimum(1, q / 0.5) * np.exp(-np.maximum(0, q - 0.8) * 2.6) * 0.22)   # dökülme uğultusu
    b = kt + 1.0
    for j, k in enumerate((0, 4, 7, 12, 16, 19, 24)): ekle(b + 0.07 * j, can(523.25 * 2 ** (k / 12), 2.6, 1.8, 0.13), 0.15 + 0.11 * j)
    n = int((sure - b) * SR); q = np.arange(n) / SR
    for j, k in enumerate((-12, -5, 0, 4, 7)): fr = 261.63 * 2 ** (k / 12); ekle(b, 0.045 * np.minimum(1, q / 0.6) * (np.sin(2 * np.pi * fr * q) + 0.35 * np.sin(2 * np.pi * fr * 1.003 * q)), 0.2 + 0.15 * j)
    o = o[:int(sure * SR)]; o = np.tanh(o / np.percentile(np.abs(o), 99.7) * 0.95) * 0.50; k = int(0.4 * SR); o[-k:] *= np.linspace(1, 0, k)[:, None]
    with wave.open(yol, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((o * 32767).astype(np.int16).tobytes())


def ana():
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--tohum", type=int, default=7)
    ap.add_argument("--tema", choices=["normal", "yilbasi"], default="normal"); ap.add_argument("--final-yazi", default="", help="finalde sayının üstündeki satır")
    ap.add_argument("--dil", choices=["en", "tr"], default="en"); ap.add_argument("--fps", type=int, default=60, choices=[30, 60]); ap.add_argument("--onizleme", action="store_true"); a = ap.parse_args()
    s = coz(a.tohum, a.fps, a.tema); NF = len(s["kare"]); rng = np.random.default_rng(a.tohum + 99); kt = s["kirik"] / a.fps
    metin = ("HOW MANY BALLS BREAK THE GLASS?", "BALL", "BALLS", "THE GLASS BROKE AT", "ONE MORE...") if a.dil == "en" else ("KAÇ TOP CAMI KIRAR?", "TOP", "TOP", "CAM KIRILDI", "BİR TANE DAHA...")
    snow = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(2, 5), rng.uniform(50, 130), rng.uniform(0, 6)) for _ in range(70)] if a.tema == "yilbasi" else []
    tmp = tempfile.mkdtemp(); hafif = {k: v for k, v in s.items() if k != "kare"}
    def ortak(yol, f0, f1): return (yol, a.fps, f0, f1, hafif, s["kare"][f0:f1], metin, a.final_yazi, snow)
    if a.onizleme:
        for i, t in enumerate((0.0, 0.5, 1.5, 3.0, 9.0, s["bek"] - 1, s["bek"] + 0.7, kt + 0.05, kt + 0.8, kt + 1.3, kt + 2.0, s["sure"] - 0.1)):
            f = min(NF - 1, int(t * a.fps)); q = bolum_ciz(ortak(os.path.join(tmp, "o.mp4"), f, f + 1)); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", q, "-frames:v", "1", f"{a.out}_{i:02d}.png"], check=True)
    else:
        isci = max(1, os.cpu_count() or 1); sn = np.linspace(0, NF, isci * 6 + 1).astype(int)
        with ProcessPoolExecutor(isci) as ex: yollar = list(ex.map(bolum_ciz, [ortak(os.path.join(tmp, f"{i:03d}.mp4"), sn[i], sn[i + 1]) for i in range(isci * 6)]))
        with open(os.path.join(tmp, "l.txt"), "w") as fl: fl.writelines(f"file '{p}'\n" for p in yollar)
        ses_yap(os.path.join(tmp, "a.wav"), s, a.fps, a.tohum)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "l.txt"), "-i", os.path.join(tmp, "a.wav"), "-c:v", "copy",
                        "-af", "lowpass=f=15000,alimiter=limit=0.6:level=false", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out], check=True)
    print(f"Hazır: {a.out}  (süre {s['sure']:.1f} sn, {s['N']} top, kırılma {kt:.1f} sn)")


if __name__ == "__main__":
    ana()
