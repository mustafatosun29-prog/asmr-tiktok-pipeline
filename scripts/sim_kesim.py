#!/usr/bin/env python3
"""Kesim sayısı: üç boyutlu bir şekil önce yavaş, sonra çok hızlı kesilir; bir an durur, açılır ve binlerce parçaya dökülür.
Soru: "36 kesim = kaç parça?" Sayı, dökülen parçaların gerçek sayısıdır (çok ince kırıntılar
dökülmede kaldırılır ve sayılmaz).

  sim_kesim.py <cikti.mp4> [--tohum 7] [--tema normal|yilbasi] [--sekil oto|karpuz|...] [--final-yazi ...]
               [--dil en|tr] [--fps 60] [--onizleme]
Her parça = kutu ∩ elipsoit; ışın izleme ile çizilir (numba gerekir; yoksa ücretsiz kurulur).
"""
import argparse, math, os, subprocess, tempfile, wave
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from sim_katlama import W, H, TON, njit, tonla, yazi

SEKIL = {"karpuz": (0, (1.14, 0.96, 0.96)), "gezegen": (1, (1.0, 1.0, 1.0)), "seker": (2, (1.0, 1.0, 1.0)),
         "kivi": (3, (1.12, 0.92, 0.92)), "ejder": (4, (1.10, 0.95, 0.95)), "portakal": (5, (1.0, 0.97, 1.0)),
         "sus": (6, (1.0, 1.0, 1.0)), "naneli": (7, (1.0, 1.0, 1.0))}
NORMAL = ["karpuz", "gezegen", "seker", "kivi", "ejder", "portakal"]
YILBASI = ["sus", "naneli"]
ZEMIN = {"karpuz": (0.050, 0.120, 0.105), "gezegen": (0.030, 0.036, 0.090), "seker": (0.075, 0.045, 0.125), "kivi": (0.045, 0.060, 0.150),
         "ejder": (0.110, 0.090, 0.230), "portakal": (0.035, 0.070, 0.130), "sus": (0.030, 0.085, 0.060), "naneli": (0.035, 0.075, 0.105)}
YUK = 1.32                                  # şeklin merkez yüksekliği
MERKEZ_Y = 1010                             # kamera hedefinin ekrandaki satırı


@njit(cache=True, fastmath=True)
def hsh(i, j, k):
    n = (i * 374761393 + j * 668265263 + k * 2147483647 // 7) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


@njit(cache=True, fastmath=True)
def gur(x, y, z):
    ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - ix, y - iy, z - iz
    fx, fy, fz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    s = 0.0
    for a in range(2):
        for b in range(2):
            for c in range(2):
                s += hsh(ix + a, iy + b, iz + c) * (fx if a else 1 - fx) * (fy if b else 1 - fy) * (fz if c else 1 - fz)
    return s


@njit(cache=True, fastmath=True)
def kar(a, b, t):
    t = min(1.0, max(0.0, t))
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


@njit(cache=True, fastmath=True)
def tane(x, y, z, bol, yar, olas):
    """En yakın çekirdeğe uzaklık / yarıçap (1'den küçükse çekirdeğin içinde)."""
    x += 0.41 * bol; y += 0.37 * bol; z += 0.46 * bol
    i, j, k = math.floor(x / bol - 0.5), math.floor(y / bol - 0.5), math.floor(z / bol - 0.5); en = 9.0
    for a in range(i, i + 2):                                                # en yakın 8 hücre: her kesitte aynı sıklık
        for b in range(j, j + 2):
            for c in range(k, k + 2):
                if hsh(a, b, c) > olas: continue
                cx = (a + 0.2 + 0.6 * hsh(a + 31, b, c)) * bol; cy = (b + 0.2 + 0.6 * hsh(a, b + 57, c)) * bol; cz = (c + 0.2 + 0.6 * hsh(a, b, c + 91)) * bol
                en = min(en, math.sqrt((x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2) / yar)
    return en


@njit(cache=True, fastmath=True)
def doku(tur, x, y, z, r, dis):
    """(renk doğrusal, parlaklık, ışıma). r: elipsoit birimiyle merkeze uzaklık; dis: dış kabuk mu."""
    sp, em = 0.25, 0.0
    if tur == 0:
        if dis:
            a = math.atan2(z, y) * 7 / math.pi + 1.1 * gur(x * 4, y * 4, z * 4)
            u = abs((a % 2.0) - 1.0)
            return kar((0.012, 0.085, 0.022), (0.13, 0.42, 0.06), (u - 0.45) * 5), 0.55, 0.0
        if r > 0.965: return (0.03, 0.17, 0.03), sp, em
        if r > 0.86: return kar((0.86, 0.45, 0.36), (0.55, 0.78, 0.36), (r - 0.875) / 0.05), sp, em
        c = kar((0.92, 0.045, 0.055), (0.88, 0.10, 0.085), r)
        g = 0.88 + 0.24 * gur(x * 16, y * 16, z * 16)
        if 0.35 < r < 0.80 and tane(x, y, z, 0.21, 0.042, 0.62) < 1: return (0.018, 0.009, 0.007), 0.9, 0.0
        return (c[0] * g, c[1] * g, c[2] * g), sp, em
    if tur == 1:
        if dis:
            g = 0.6 * gur(x * 2.3 + 7, y * 2.3, z * 2.3) + 0.28 * gur(x * 5, y * 5 + 3, z * 5) + 0.12 * gur(x * 11, y * 11, z * 11 + 5)
            bulut = gur(x * 3 + 20, y * 6, z * 3) * 0.7 + 0.3 * gur(x * 9, y * 14 + 9, z * 9)
            if abs(y) > 0.86 + 0.1 * g: c = (0.80, 0.86, 0.92)
            elif g > 0.53: c = kar((0.07, 0.30, 0.06), (0.36, 0.27, 0.11), (g - 0.54) * 9)
            else: c = kar((0.010, 0.05, 0.26), (0.02, 0.24, 0.50), (g - 0.35) * 5.5)
            return kar(c, (0.9, 0.93, 0.96), (bulut - 0.60) * 6), 0.45, 0.0
        g = gur(x * 9, y * 9, z * 9)
        if r > 0.94: return (0.16, 0.085, 0.045), 0.05, 0.0
        if r > 0.60: return kar((0.95, 0.24, 0.02), (0.42, 0.045, 0.015), (r - 0.60) / 0.30 + 0.5 * (g - 0.5)), 0.08, 0.22 * (1 - (r - 0.6) / 0.34)
        if r > 0.32: return kar((1.0, 0.66, 0.10), (1.0, 0.36, 0.02), (r - 0.34) / 0.24 + 0.4 * (g - 0.5)), 0.08, 0.28
        return (1.0, 0.90, 0.52), 0.08, 0.38
    if tur == 2 or tur == 6:
        if tur == 2:
            if dis:
                b = gur(x * 13, y * 13, z * 13)
                if b > 0.70: return ((0.95, 0.10, 0.25), (0.05, 0.35, 0.90), (0.98, 0.62, 0.03), (0.10, 0.65, 0.20))[int(hsh(math.floor(x * 4), math.floor(y * 4), math.floor(z * 4)) * 3.99)], 0.7, 0.0
                return (0.84, 0.84, 0.86), 0.7, 0.0
            pal = ((0.95, 0.95, 0.92), (0.93, 0.05, 0.10), (1.0, 0.30, 0.02), (1.0, 0.72, 0.04), (0.10, 0.62, 0.12), (0.02, 0.46, 0.80), (0.10, 0.10, 0.72), (0.42, 0.05, 0.62), (0.92, 0.12, 0.45), (0.95, 0.95, 0.92))
            u = (1 - r) * 10.0
        else:
            if dis:
                yy = y + 0.05 * math.sin(math.atan2(z, x) * 9)
                if abs(abs(yy) - 0.30) < 0.045: return (0.95, 0.58, 0.10), 1.0, 0.0
                if abs(yy) < 0.21 and abs(((math.atan2(z, x) / math.pi * 6) % 1.0) - 0.5) + abs(y) * 2.1 < 0.40: return (0.90, 0.92, 0.95), 0.8, 0.0
                return (0.62, 0.012, 0.025), 1.0, 0.0
            pal = ((0.95, 0.60, 0.10), (0.80, 0.02, 0.04), (0.93, 0.93, 0.92), (0.03, 0.36, 0.09), (0.93, 0.93, 0.92), (0.80, 0.02, 0.04), (0.95, 0.60, 0.10), (0.03, 0.36, 0.09), (0.93, 0.93, 0.92), (0.95, 0.60, 0.10))
            u = (1 - r) * 9.0 + 0.62
        i = min(9, int(u)); f = u - i
        c = pal[i]; k = 1.0 if f > 0.06 else 0.72
        return (c[0] * k, c[1] * k, c[2] * k), 0.45, 0.0
    if tur == 3:
        if dis:
            g = 0.7 + 0.6 * gur(x * 30, y * 30, z * 30)
            return (0.22 * g, 0.115 * g, 0.040 * g), 0.06, 0.0
        q = math.sqrt((y / 0.92) ** 2 + (z / 0.92) ** 2) / max(0.05, math.sqrt(max(0.0, 1 - (x / 1.12) ** 2)))
        if r > 0.965: return (0.20, 0.12, 0.03), sp, em
        if q < 0.24 * math.sqrt(max(0.0, 1 - (x / 0.80) ** 2)): return kar((0.86, 0.88, 0.58), (0.52, 0.72, 0.16), (q - 0.15) * 9), sp, em
        a = math.atan2(z, y); cz = 0.5 + 0.5 * math.sin(a * 22 + 2 * gur(x * 3, y * 3, z * 3))
        if 0.27 < q < 0.56 and tane(x, y, z, 0.088, 0.030, 0.95) < 1: return (0.012, 0.010, 0.010), 0.9, 0.0
        return kar((0.42, 0.66, 0.075), (0.15, 0.42, 0.018), (q - 0.22) * 1.3 + 0.28 * cz * (1 - q)), 0.35, 0.0
    if tur == 4:
        if dis:
            a = math.atan2(z, y); u = (x * 3.2 + abs(((a / math.pi * 5 + math.floor(x * 3.2) * 0.5) % 1.0) - 0.5) * 1.4) % 1.0
            return kar((0.85, 0.03, 0.26), (0.32, 0.55, 0.06), (u - 0.78) * 5), 0.45, 0.0
        if r > 0.90: return kar((0.96, 0.30, 0.52), (0.85, 0.02, 0.27), (r - 0.90) * 18), sp, em
        if tane(x, y, z, 0.082, 0.017, 0.75) < 1: return (0.012, 0.010, 0.014), 0.8, 0.0
        return (0.70, 0.68, 0.70), 0.35, 0.0
    if tur == 5:
        if dis:
            g = 0.90 + 0.2 * gur(x * 26, y * 26, z * 26)
            return (0.98 * g, 0.27 * g, 0.008), 0.6, 0.0
        q = math.sqrt(x * x + z * z)
        if r > 0.955: return (0.98, 0.33, 0.01), sp, em
        if r > 0.885 or q < 0.035: return (0.95, 0.80, 0.55), 0.1, 0.0
        u = (math.atan2(z, x) / math.pi * 5 + 0.25) % 1.0; d = min(u, 1 - u) * math.pi / 5 * q
        if d < 0.016: return (0.97, 0.76, 0.42), 0.1, 0.0
        g = 0.80 + 0.45 * gur(x * 9, y * 26, z * 9)
        return (1.0 * g, 0.30 * g, 0.012), 0.5, 0.0
    if x * x + z * z < 0.022: return (0.92, 0.92, 0.92), 0.7, 0.0             # şeritler merkezde incelip tırtıklanmasın
    a = math.atan2(z, x) / math.pi * 4 + r * 1.5                             # naneli şeker: kırmızı-beyaz girdap
    u = abs((a % 1.0) - 0.5) * 2
    if u > 0.5: return (0.92, 0.92, 0.92), 0.7, 0.0
    return (0.84, 0.015, 0.05), 0.7, 0.0


@njit(cache=True, fastmath=True)
def vur(ox, oy, oz, dx, dy, dz, lo, hi, rad):
    """Yerel ışın ile kutu ∩ elipsoit; (t, yüz): yüz 0-2 kutu ekseni, 3 dış kabuk, -1 ıska."""
    t0, t1, yz = -1e9, 1e9, -1
    o = (ox, oy, oz); d = (dx, dy, dz)
    for a in range(3):
        if abs(d[a]) < 1e-9:
            if o[a] < lo[a] or o[a] > hi[a]: return 0.0, -1
            continue
        u, v = (lo[a] - o[a]) / d[a], (hi[a] - o[a]) / d[a]
        if u > v: u, v = v, u
        if u > t0: t0 = u; yz = a
        if v < t1: t1 = v
        if t0 > t1: return 0.0, -1
    A = B = C = 0.0
    for a in range(3):
        p, q = o[a] / rad[a], d[a] / rad[a]
        A += q * q; B += p * q; C += p * p
    D = B * B - A * (C - 1)
    if D <= 0: return 0.0, -1
    D = math.sqrt(D); u, v = (-B - D) / A, (-B + D) / A
    if u > t0: t0 = u; yz = 3
    if v < t1: t1 = v
    if t0 >= t1: return 0.0, -1
    return t0, yz


@njit(cache=True, fastmath=True)
def derinlik(zb, kim, yuzb, P, R, C, lo, hi, br, rad, sira, X, Y, F, hed, olc, cx, cy):
    """Ortografik derinlik tamponu; parçalar önden arkaya."""
    Hh, Ww = zb.shape
    for s in range(len(sira)):
        i = sira[s]
        ex, ey, ez = P[i, 0] - hed[0], P[i, 1] - hed[1], P[i, 2] - hed[2]
        sx = (ex * X[0] + ey * X[1] + ez * X[2]) * olc + cx; sy = cy - (ex * Y[0] + ey * Y[1] + ez * Y[2]) * olc
        zc = ex * F[0] + ey * F[1] + ez * F[2]; b = br[i] * olc + 1; yak = zc - br[i]
        x0, x1, y0, y1 = max(0, int(sx - b)), min(Ww, int(sx + b) + 1), max(0, int(sy - b)), min(Hh, int(sy + b) + 1)
        if x0 >= x1 or y0 >= y1: continue
        Ri = R[i]
        dx, dy, dz = Ri[0, 0] * F[0] + Ri[1, 0] * F[1] + Ri[2, 0] * F[2], Ri[0, 1] * F[0] + Ri[1, 1] * F[1] + Ri[2, 1] * F[2], Ri[0, 2] * F[0] + Ri[1, 2] * F[1] + Ri[2, 2] * F[2]
        ax, ay, az = Ri[0, 0] * X[0] + Ri[1, 0] * X[1] + Ri[2, 0] * X[2], Ri[0, 1] * X[0] + Ri[1, 1] * X[1] + Ri[2, 1] * X[2], Ri[0, 2] * X[0] + Ri[1, 2] * X[1] + Ri[2, 2] * X[2]
        bx, by, bz = Ri[0, 0] * Y[0] + Ri[1, 0] * Y[1] + Ri[2, 0] * Y[2], Ri[0, 1] * Y[0] + Ri[1, 1] * Y[1] + Ri[2, 1] * Y[2], Ri[0, 2] * Y[0] + Ri[1, 2] * Y[1] + Ri[2, 2] * Y[2]
        l, h = lo[i], hi[i]
        for py in range(y0, y1):
            v = (sy - py - 0.5) / olc
            for px in range(x0, x1):
                if zb[py, px] <= yak: continue
                u = (px + 0.5 - sx) / olc
                if u * u + v * v > br[i] * br[i]: continue
                t, f = vur(C[i, 0] + ax * u + bx * v, C[i, 1] + ay * u + by * v, C[i, 2] + az * u + bz * v, dx, dy, dz, l, h, rad)
                if f >= 0 and zc + t < zb[py, px]: zb[py, px] = zc + t; kim[py, px] = i; yuzb[py, px] = f


@njit(cache=True, fastmath=True)
def golge_oku(gz, wx, wy, wz, LX, LY, LF, gol, gc, sapma, n, adim):
    u = (wx * LX[0] + wy * LX[1] + wz * LX[2]) * gol + gc; v = gc - (wx * LY[0] + wy * LY[1] + wz * LY[2]) * gol
    d = wx * LF[0] + wy * LF[1] + wz * LF[2] - sapma; s = 0.0
    for a in range(n):
        for b in range(n):
            fx, fy = u + (a - (n - 1) / 2) * adim, v + (b - (n - 1) / 2) * adim
            i, j = int(fy), int(fx)
            if 0 <= i < gz.shape[0] and 0 <= j < gz.shape[1] and gz[i, j] < d: s += 1
    return s / (n * n)


@njit(cache=True, fastmath=True)
def uzak(i, u, v, P, R, C, lo, hi, rad, X, Y, F, hed):
    """Işının tek parçaya derinliği (ıska: 1e9)."""
    Ri = R[i]
    zc = (P[i, 0] - hed[0]) * F[0] + (P[i, 1] - hed[1]) * F[1] + (P[i, 2] - hed[2]) * F[2]
    w0, w1, w2 = hed[0] + X[0] * u + Y[0] * v + F[0] * zc - P[i, 0], hed[1] + X[1] * u + Y[1] * v + F[1] * zc - P[i, 1], hed[2] + X[2] * u + Y[2] * v + F[2] * zc - P[i, 2]
    t, f = vur(C[i, 0] + Ri[0, 0] * w0 + Ri[1, 0] * w1 + Ri[2, 0] * w2, C[i, 1] + Ri[0, 1] * w0 + Ri[1, 1] * w1 + Ri[2, 1] * w2, C[i, 2] + Ri[0, 2] * w0 + Ri[1, 2] * w1 + Ri[2, 2] * w2,
               Ri[0, 0] * F[0] + Ri[1, 0] * F[1] + Ri[2, 0] * F[2], Ri[0, 1] * F[0] + Ri[1, 1] * F[1] + Ri[2, 1] * F[2], Ri[0, 2] * F[0] + Ri[1, 2] * F[1] + Ri[2, 2] * F[2], lo[i], hi[i], rad)
    return zc + t if f >= 0 else 1e9


@njit(cache=True, fastmath=True)
def isikla(i, u, v, P, R, C, lo, hi, rad, X, Y, F, hed, L, gz, LX, LY, LF, gol, gc, tur, w, d, o, p, n, out):
    """Bir ışını tek parçayla kesiştirip rengini out'a yazar; derinlik döner (ıska: 1e9)."""
    Ri = R[i]
    zc = 0.0
    for a in range(3): zc += (P[i, a] - hed[a]) * F[a]
    for a in range(3): w[a] = hed[a] + X[a] * u + Y[a] * v + F[a] * zc - P[i, a]
    for a in range(3):
        o[a] = C[i, a] + Ri[0, a] * w[0] + Ri[1, a] * w[1] + Ri[2, a] * w[2]
        d[a] = Ri[0, a] * F[0] + Ri[1, a] * F[1] + Ri[2, a] * F[2]
    t, f = vur(o[0], o[1], o[2], d[0], d[1], d[2], lo[i], hi[i], rad)
    if f < 0: return 1e9
    kenar = 0.0
    for a in range(3): p[a] = o[a] + d[a] * t; n[a] = 0.0
    if f < 3:
        n[f] = -1.0 if d[f] > 0 else 1.0
        m = 9.0
        for a in range(3):
            if a != f: m = min(m, p[a] - lo[i, a], hi[i, a] - p[a])
        en = min(hi[i, 0] - lo[i, 0], hi[i, 1] - lo[i, 1], hi[i, 2] - lo[i, 2])
        kenar = max(0.0, 1 - m / min(0.018, 0.10 * en))
    else:
        for a in range(3): n[a] = p[a] / rad[a] ** 2
        nb = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2)
        for a in range(3): n[a] /= nb
    N0, N1, N2 = Ri[0, 0] * n[0] + Ri[0, 1] * n[1] + Ri[0, 2] * n[2], Ri[1, 0] * n[0] + Ri[1, 1] * n[1] + Ri[1, 2] * n[2], Ri[2, 0] * n[0] + Ri[2, 1] * n[1] + Ri[2, 2] * n[2]
    r = math.sqrt((p[0] / rad[0]) ** 2 + (p[1] / rad[1]) ** 2 + (p[2] / rad[2]) ** 2)
    c, sp, em = doku(tur, p[0], p[1], p[2], r, f == 3)
    wx, wy, wz = P[i, 0] + w[0] + F[0] * t, P[i, 1] + w[1] + F[1] * t, P[i, 2] + w[2] + F[2] * t
    ndl = N0 * L[0] + N1 * L[1] + N2 * L[2]
    g = 1 - golge_oku(gz, wx + N0 * 0.03, wy + N1 * 0.03, wz + N2 * 0.03, LX, LY, LF, gol, gc, 0.035, 3, 1.0) if ndl > 0 else 0.0
    dif = max(0.0, 0.88 * ndl + 0.12) * (0.12 + 0.88 * g) * 0.98
    yanal = max(0.0, N0 * X[0] + N1 * X[1] + N2 * X[2])
    amb = 0.36 + 0.13 * N1 + 0.12 * yanal
    hx, hy, hz = L[0] - F[0], L[1] - F[1], L[2] - F[2]; hn = math.sqrt(hx * hx + hy * hy + hz * hz)
    nh = max(0.0, (N0 * hx + N1 * hy + N2 * hz) / hn)
    fre = (1 - abs(N0 * F[0] + N1 * F[1] + N2 * F[2])) ** 4
    s = sp * ((nh ** 70) * 1.1 * g + 0.20 * fre * (f == 3)) + (0.05 * kenar)
    k = (dif + amb) * (1 + 0.22 * kenar)
    for a in range(3): out[a] = c[a] * (k + em) + s
    return zc + t


@njit(cache=True, fastmath=True)
def ciz(img, zb, kim, yuzb, P, R, C, lo, hi, rad, X, Y, F, hed, olc, cx, cy, L, gz, LX, LY, LF, gol, gc, tur):
    """Boyama; parça ya da yüz sınırlarında 4 örnekli kenar yumuşatma."""
    Hh, Ww = zb.shape; out = np.empty(3); ids = np.empty(9, np.int64); w = np.empty(3); d = np.empty(3); o = np.empty(3); p = np.empty(3); nn = np.empty(3)
    off = ((-0.125, -0.375), (0.375, -0.125), (0.125, 0.375), (-0.375, 0.125))
    for py in range(1, Hh - 1):
        for px in range(1, Ww - 1):
            i, f = kim[py, px], yuzb[py, px]; n = 0; sinir = False
            for a in range(-1, 2):
                for b in range(-1, 2):
                    j = kim[py + a, px + b]
                    if j != i or yuzb[py + a, px + b] != f: sinir = True
                    if j >= 0:
                        var = False
                        for q in range(n):
                            if ids[q] == j: var = True
                        if not var: ids[n] = j; n += 1
            if n == 0: continue
            if not sinir:
                isikla(i, (px + 0.5 - cx) / olc, (cy - py - 0.5) / olc, P, R, C, lo, hi, rad, X, Y, F, hed, L, gz, LX, LY, LF, gol, gc, tur, w, d, o, p, nn, out)
                img[py, px, 0] = out[0]; img[py, px, 1] = out[1]; img[py, px, 2] = out[2]
                continue
            t0 = t1 = t2 = 0.0
            for (ax, ay) in off:
                en, ek = 1e8, -1; c0, c1, c2 = img[py, px, 0], img[py, px, 1], img[py, px, 2]
                u, v = (px + 0.5 + ax - cx) / olc, (cy - py - 0.5 - ay) / olc
                for q in range(n):
                    z = uzak(ids[q], u, v, P, R, C, lo, hi, rad, X, Y, F, hed)
                    if z < en: en = z; ek = ids[q]
                if ek >= 0:
                    isikla(ek, u, v, P, R, C, lo, hi, rad, X, Y, F, hed, L, gz, LX, LY, LF, gol, gc, tur, w, d, o, p, nn, out)
                    c0, c1, c2 = out[0], out[1], out[2]
                t0 += c0; t1 += c1; t2 += c2
            img[py, px, 0] = t0 / 4; img[py, px, 1] = t1 / 4; img[py, px, 2] = t2 / 4


@njit(cache=True, fastmath=True)
def zemin_golge(out, X, Y, F, hed, olc, cx, cy, gz, LX, LY, LF, gol, gc, bol, adim):
    for i in range(out.shape[0]):
        for j in range(out.shape[1]):
            u, v = ((j + 0.5) * bol - cx) / olc, (cy - (i + 0.5) * bol) / olc
            x, y, z = hed[0] + X[0] * u + Y[0] * v, hed[1] + X[1] * u + Y[1] * v, hed[2] + X[2] * u + Y[2] * v
            t = -y / F[1]
            out[i, j] = golge_oku(gz, x + F[0] * t, 0.0, z + F[2] * t, LX, LY, LF, gol, gc, 0.02, 7, adim)


@njit(cache=True, fastmath=True)
def bicak(img, zb, q, qz, ile, guc, ax, x, b2, sup, yon, X, Y, F, hed, olc, cx, cy):
    """Kesen ışık düzlemi. Şeklin arkasında/içinde kalan kısmı gizlenir; yüzeyde kesit eğrisi parlar."""
    px0, py0 = q[0, 0] + (q[2, 0] - q[0, 0]) * ile, q[0, 1] + (q[2, 1] - q[0, 1]) * ile
    ux, uy = q[1, 0] - q[0, 0], q[1, 1] - q[0, 1]; uu = ux * ux + uy * uy
    vx, vy = q[2, 0] - q[0, 0], q[2, 1] - q[0, 1]; det = ux * vy - uy * vx
    z0 = qz[0] + (qz[2] - qz[0]) * ile
    x0, x1 = max(0, int(q[:, 0].min()) - 40), min(img.shape[1], int(q[:, 0].max()) + 40)
    y0, y1 = max(0, int(q[:, 1].min()) - 40), min(img.shape[0], int(q[:, 1].max()) + 40)
    for py in range(y0, y1):
        for px in range(x0, x1):
            dx, dy = px - px0, py - py0; g = 0.0; zz = zb[py, px]
            s = min(1.0, max(0.0, (dx * ux + dy * uy) / uu))
            if z0 + s * (qz[1] - qz[0]) < zz:
                d2 = (dx - s * ux) ** 2 + (dy - s * uy) ** 2
                g = (1.5 * math.exp(-d2 / 10) + 0.35 * math.exp(-d2 / 260)) * min(1.0, 5 * min(s, 1 - s) + 0.05)
            if abs(det) > 1:
                a = (dx * vy - dy * vx) / det; b = (ux * dy - uy * dx) / det
                if 0 < a < 1 and -ile < b < 0 and z0 + a * (qz[1] - qz[0]) + b * (qz[2] - qz[0]) < zz: g += 0.20 * math.exp(b * 4) * min(1.0, 5 * min(a, 1 - a))
            if zz < 1e8:
                u, v = (px + 0.5 - cx) / olc, (cy - py - 0.5) / olc
                w = abs(hed[ax] + X[ax] * u + Y[ax] * v + F[ax] * zz - (x + (1.32 if ax == 1 else 0.0)))
                k = (hed[b2] + X[b2] * u + Y[b2] * v + F[b2] * zz - (1.32 if b2 == 1 else 0.0) - sup) * yon
                if w < 0.05 and k < 0: g += (1.4 * math.exp(-(w / 0.009) ** 2) + 0.25 * math.exp(-w / 0.015)) * math.exp(k * 1.2)
            g *= guc
            if g > 0.003: img[py, px, 0] += g * 0.86; img[py, px, 1] += g * 0.95; img[py, px, 2] += g


@njit(cache=True, fastmath=True)
def temas_golge(zg, P, br, X, Y, hed, olc, cx, cy, bol, eg):
    """Zemine yakın parçaların altına belirgin temas gölgesi."""
    for i in range(len(P)):
        g = 0.75 * (1 - (P[i, 1] - 0.5 * br[i]) / 0.22)
        if g <= 0.02: continue
        g = min(0.75, g); dx, dz = P[i, 0] - hed[0], P[i, 2] - hed[2]; dy = -hed[1]
        sx = ((dx * X[0] + dz * X[2]) * olc + cx) / bol + 0.4; sy = (cy - (dx * Y[0] + dy * Y[1] + dz * Y[2]) * olc) / bol
        a = br[i] * olc / bol * 1.05; b = a * eg + 0.3; m = int(2.5 * a) + 2
        for y in range(max(0, int(sy) - m), min(zg.shape[0], int(sy) + m + 1)):
            for x in range(max(0, int(sx) - m), min(zg.shape[1], int(sx) + m + 1)):
                k = g * math.exp(-((x + 0.5 - sx) / a) ** 2 - ((y + 0.5 - sy) / b) ** 2)
                zg[y, x] = max(zg[y, x], k) if zg[y, x] > 0.6 else min(1.0, zg[y, x] + k * 0.8 * (1 - zg[y, x]))


@njit(cache=True)
def komsular(x, br, pay, cift):
    """Yakın parça çiftleri (ızgara karma)."""
    n = len(x); h = 2 * br.max() + pay; G, Gy = 48, 24
    bas = np.zeros(G * G * Gy + 1, np.int64); hc = np.empty(n, np.int64); liste = np.empty(n, np.int64)
    for i in range(n):
        a, b, c = min(G - 1, max(0, int(x[i, 0] / h + G / 2))), min(Gy - 1, max(0, int(x[i, 1] / h))), min(G - 1, max(0, int(x[i, 2] / h + G / 2)))
        hc[i] = (a * G + c) * Gy + b; bas[hc[i] + 1] += 1
    for k in range(G * G * Gy): bas[k + 1] += bas[k]
    say = bas[:-1].copy(); m = 0
    for i in range(n): liste[say[hc[i]]] = i; say[hc[i]] += 1
    for i in range(n):
        b = hc[i] % Gy; c = (hc[i] // Gy) % G; a = hc[i] // Gy // G
        for aa in range(max(0, a - 1), min(G, a + 2)):
            for cc in range(max(0, c - 1), min(G, c + 2)):
                for bb in range(max(0, b - 1), min(Gy, b + 2)):
                    k = (aa * G + cc) * Gy + bb
                    for q in range(bas[k], bas[k + 1]):
                        e = liste[q]
                        if e <= i: continue
                        d = (x[i, 0] - x[e, 0]) ** 2 + (x[i, 1] - x[e, 1]) ** 2 + (x[i, 2] - x[e, 2]) ** 2
                        if d < (br[i] + br[e] + pay) ** 2 and m < len(cift): cift[m, 0] = i; cift[m, 1] = e; m += 1
    return m


@njit(cache=True)
def cevir(R, i, a, b, c):
    """Küçük dönüş (a, b, c) uygula."""
    for k in range(3):
        x, y, z = R[i, 0, k], R[i, 1, k], R[i, 2, k]
        R[i, 0, k] = x + b * z - c * y; R[i, 1, k] = y + c * x - a * z; R[i, 2, k] = z + a * y - b * x


@njit(cache=True)
def temas(i, j, l0, l1, l2, n0, n1, n2, d, x, R, x0, R0, im, ik, com, mu, it, yap):
    """i cisminin yerel köşesi l, j cismine (j<0: zemin) n yönünde d kadar gömülü: konum + sürtünme düzeltmesi."""
    r0 = R[i, 0, 0] * l0 + R[i, 0, 1] * l1 + R[i, 0, 2] * l2; r1 = R[i, 1, 0] * l0 + R[i, 1, 1] * l1 + R[i, 1, 2] * l2; r2 = R[i, 2, 0] * l0 + R[i, 2, 1] * l1 + R[i, 2, 2] * l2
    e0 = x[i, 0] + r0 - (x0[i, 0] + R0[i, 0, 0] * l0 + R0[i, 0, 1] * l1 + R0[i, 0, 2] * l2)
    e1 = x[i, 1] + r1 - (x0[i, 1] + R0[i, 1, 0] * l0 + R0[i, 1, 1] * l1 + R0[i, 1, 2] * l2)
    e2 = x[i, 2] + r2 - (x0[i, 2] + R0[i, 2, 0] * l0 + R0[i, 2, 1] * l1 + R0[i, 2, 2] * l2)
    s0 = s1 = s2 = 0.0
    if j >= 0:
        s0, s1, s2 = x[i, 0] + r0 - x[j, 0], x[i, 1] + r1 - x[j, 1], x[i, 2] + r2 - x[j, 2]
        q0 = R[j, 0, 0] * s0 + R[j, 1, 0] * s1 + R[j, 2, 0] * s2; q1 = R[j, 0, 1] * s0 + R[j, 1, 1] * s1 + R[j, 2, 1] * s2; q2 = R[j, 0, 2] * s0 + R[j, 1, 2] * s1 + R[j, 2, 2] * s2
        e0 -= x[j, 0] + s0 - (x0[j, 0] + R0[j, 0, 0] * q0 + R0[j, 0, 1] * q1 + R0[j, 0, 2] * q2)
        e1 -= x[j, 1] + s1 - (x0[j, 1] + R0[j, 1, 0] * q0 + R0[j, 1, 1] * q1 + R0[j, 1, 2] * q2)
        e2 -= x[j, 2] + s2 - (x0[j, 2] + R0[j, 2, 0] * q0 + R0[j, 2, 1] * q1 + R0[j, 2, 2] * q2)
    en = e0 * n0 + e1 * n1 + e2 * n2; yk = max(0.0, -en); ds = min(d, yk + yap)
    if yap < 1e-4:                                                           # oturma: ayırma yalnız konumu düzeltir, hıza (zıplamaya) dönüşmez
        g = min(max(0.0, d - yk - 0.001), it) / (im[i] + (im[j] if j >= 0 else 0.0)); d = min(d, yk)
        for a in range(3):
            u = g * (n0 if a == 0 else n1 if a == 1 else n2)
            x[i, a] += u * im[i]; x0[i, a] += u * im[i]
            if j >= 0: x[j, a] -= u * im[j]; x0[j, a] -= u * im[j]
    else: d = min(d, yk + it)     # sekme yok: yaklaşmayı durdur + yavaş ayır (it); sürtünme gerçek baskıdan (yap: ek tutunma)
    e0 -= en * n0; e1 -= en * n1; e2 -= en * n2
    et = math.sqrt(e0 * e0 + e1 * e1 + e2 * e2); lam = 0.0
    for faz in range(2):
        if faz == 0: b0, b1, b2, c = n0, n1, n2, d
        else:
            if et < 1e-9: return
            b0, b1, b2, c = -e0 / et, -e1 / et, -e2 / et, et
        a0, a1, a2 = r1 * b2 - r2 * b1, r2 * b0 - r0 * b2, r0 * b1 - r1 * b0
        w = im[i] + ik[i] * (a0 * a0 + a1 * a1 + a2 * a2)
        if j >= 0:
            t0, t1, t2 = s1 * b2 - s2 * b1, s2 * b0 - s0 * b2, s0 * b1 - s1 * b0
            w += im[j] + ik[j] * (t0 * t0 + t1 * t1 + t2 * t2)
        k = c / w
        if faz == 0: lam = ds / w
        else: k = min(k, mu * lam)
        x[i, 0] += k * im[i] * b0; x[i, 1] += k * im[i] * b1; x[i, 2] += k * im[i] * b2
        cevir(R, i, k * ik[i] * a0, k * ik[i] * a1, k * ik[i] * a2)
        if j >= 0:
            x[j, 0] -= k * im[j] * b0; x[j, 1] -= k * im[j] * b1; x[j, 2] -= k * im[j] * b2
            cevir(R, j, -k * ik[j] * t0, -k * ik[j] * t1, -k * ik[j] * t2)


@njit(cache=True)
def fizik(x, v, R, w, kose, lo, hi, com, rad, im, ik, br, adim, h, vurus, son, cift, MU, it, yap):
    """Katı cisimler: konum tabanlı köşe-yüz teması, durağan sürtünme (köşeler gerçek parçanın köşeleri)."""
    n = len(x); ncift = komsular(x, br, 0.05, cift); x0 = x.copy(); R0 = R.copy()
    A = np.empty((8, 3)); B = np.empty((8, 3)); pa = np.empty(8); pb = np.empty(8); secq = np.empty(16, np.int64); seck = np.empty(16, np.int64); secd = np.empty(16)
    for ad in range(adim):
        for i in range(n):
            if im[i] == 0:
                for a in range(3): v[i, a] = 0; w[i, a] = 0; x0[i, a] = x[i, a]; R0[i, a, 0] = R[i, a, 0]; R0[i, a, 1] = R[i, a, 1]; R0[i, a, 2] = R[i, a, 2]
                continue
            v[i, 1] -= 8.0 * h
            for a in range(3): x0[i, a] = x[i, a]; x[i, a] += v[i, a] * h
            for a in range(3):
                for b in range(3): R0[i, a, b] = R[i, a, b]
            cevir(R, i, w[i, 0] * h, w[i, 1] * h, w[i, 2] * h)
        for m in range(ncift):
            i, j = cift[m, 0], cift[m, 1]
            if im[i] == 0 and im[j] == 0: continue
            dx, dy, dz = x[i, 0] - x[j, 0], x[i, 1] - x[j, 1], x[i, 2] - x[j, 2]
            if dx * dx + dy * dy + dz * dz > (br[i] + br[j]) ** 2: continue
            for k in range(8):                                               # köşeler j'nin merkezine göre
                for a in range(3):
                    A[k, a] = x[i, a] - x[j, a] + R[i, a, 0] * kose[i, k, 0] + R[i, a, 1] * kose[i, k, 1] + R[i, a, 2] * kose[i, k, 2]
                    B[k, a] = R[j, a, 0] * kose[j, k, 0] + R[j, a, 1] * kose[j, k, 1] + R[j, a, 2] * kose[j, k, 2]
            en = 1e9; n0 = n1 = n2 = 0.0; ayrik = False                      # ayırma ekseni: 6 yüz + 9 kenar çarpımı
            for e in range(15):
                if e < 3: b0, b1, b2 = R[i, 0, e], R[i, 1, e], R[i, 2, e]
                elif e < 6: b0, b1, b2 = R[j, 0, e - 3], R[j, 1, e - 3], R[j, 2, e - 3]
                else:
                    c, d = (e - 6) // 3, (e - 6) % 3
                    b0 = R[i, 1, c] * R[j, 2, d] - R[i, 2, c] * R[j, 1, d]; b1 = R[i, 2, c] * R[j, 0, d] - R[i, 0, c] * R[j, 2, d]; b2 = R[i, 0, c] * R[j, 1, d] - R[i, 1, c] * R[j, 0, d]
                    u = math.sqrt(b0 * b0 + b1 * b1 + b2 * b2)
                    if u < 0.15: continue
                    b0 /= u; b1 /= u; b2 /= u
                a0 = c0 = 1e9; a1 = c1 = -1e9
                for k in range(8):
                    u = A[k, 0] * b0 + A[k, 1] * b1 + A[k, 2] * b2; a0 = min(a0, u); a1 = max(a1, u)
                    u = B[k, 0] * b0 + B[k, 1] * b1 + B[k, 2] * b2; c0 = min(c0, u); c1 = max(c1, u)
                u, d_ = c1 - a0, a1 - c0
                if u <= 0 or d_ <= 0: ayrik = True; break
                sg = 1.0
                if d_ < u: u = d_; sg = -1.0
                if u * (1.0 if e < 6 else 1.05) < en: en = u; n0, n1, n2 = b0 * sg, b1 * sg, b2 * sg
            if ayrik: continue
            a0 = 1e9; c1 = -1e9; ka = kb = 0                                 # n: j'den i'ye
            for k in range(8):
                pa[k] = A[k, 0] * n0 + A[k, 1] * n1 + A[k, 2] * n2; pb[k] = B[k, 0] * n0 + B[k, 1] * n1 + B[k, 2] * n2
                if pa[k] < a0: a0 = pa[k]; ka = k
                if pb[k] > c1: c1 = pb[k]; kb = k
            say = 0
            for yon in range(2):
                q, t = (i, j) if yon == 0 else (j, i); sg = 1.0 if yon == 0 else -1.0
                for k in range(8):
                    d = c1 - pa[k] if yon == 0 else pb[k] - a0
                    if d <= 0: continue
                    ic = True
                    for a in range(3):                                       # yanal olarak öteki kutunun içinde mi
                        f = R[t, 0, a] * n0 + R[t, 1, a] * n1 + R[t, 2, a] * n2
                        if abs(f) > 0.9: continue
                        if yon == 0: u = R[t, 0, a] * A[k, 0] + R[t, 1, a] * A[k, 1] + R[t, 2, a] * A[k, 2]
                        else: u = R[t, 0, a] * (B[k, 0] - dx) + R[t, 1, a] * (B[k, 1] - dy) + R[t, 2, a] * (B[k, 2] - dz)
                        u += com[t, a]
                        if u < lo[t, a] - 0.004 or u > hi[t, a] + 0.004: ic = False
                    if ic: secq[say] = yon; seck[say] = k; secd[say] = d; say += 1
            if say == 0: secq[0] = 0; seck[0] = ka; secd[0] = en; say = 1
            for c in range(say):
                q, t = (i, j) if secq[c] == 0 else (j, i); sg = 1.0 if secq[c] == 0 else -1.0; k = seck[c]
                d = secd[c]
                if c:                                                        # önceki düzeltmelerden sonra kalan derinlik
                    y0 = (x[i, 0] - x[j, 0] - dx) * n0 + (x[i, 1] - x[j, 1] - dy) * n1 + (x[i, 2] - x[j, 2] - dz) * n2
                    d -= y0
                    if d <= 0: continue
                temas(q, t, kose[q, k, 0], kose[q, k, 1], kose[q, k, 2], n0 * sg, n1 * sg, n2 * sg, d, x, R, x0, R0, im, ik, com, MU, it, yap)
        for i in range(n):
            if x[i, 1] > br[i] or im[i] == 0: continue
            ilk = True
            for k in range(kose.shape[1]):
                l0, l1, l2 = kose[i, k, 0], kose[i, k, 1], kose[i, k, 2]
                y = x[i, 1] + R[i, 1, 0] * l0 + R[i, 1, 1] * l1 + R[i, 1, 2] * l2
                if y < 0:
                    if ilk and v[i, 1] < -0.8: vurus[0] += 1; ilk = False
                    temas(i, -1, l0, l1, l2, 0.0, 1.0, 0.0, -y, x, R, x0, R0, im, ik, com, MU * 1.3, it, yap)
        for i in range(n):
            if im[i] == 0: continue
            for a in range(3):
                for b in range(a):
                    d = R[i, 0, a] * R[i, 0, b] + R[i, 1, a] * R[i, 1, b] + R[i, 2, a] * R[i, 2, b]
                    for c in range(3): R[i, c, a] -= d * R[i, c, b]
                d = math.sqrt(R[i, 0, a] ** 2 + R[i, 1, a] ** 2 + R[i, 2, a] ** 2)
                for c in range(3): R[i, c, a] /= d
            for a in range(3): v[i, a] = (x[i, a] - x0[i, a]) / h * son[i]
            m21 = m02 = m10 = 0.0
            for k in range(3):
                m21 += R[i, 2, k] * R0[i, 1, k] - R[i, 1, k] * R0[i, 2, k]; m02 += R[i, 0, k] * R0[i, 2, k] - R[i, 2, k] * R0[i, 0, k]; m10 += R[i, 1, k] * R0[i, 0, k] - R[i, 0, k] * R0[i, 1, k]
            w[i, 0] = m21 / 2 / h * son[i]; w[i, 1] = m02 / 2 / h * son[i]; w[i, 2] = m10 / 2 / h * son[i]
            hz = math.sqrt(v[i, 0] ** 2 + v[i, 1] ** 2 + v[i, 2] ** 2)
            if hz > 5: v[i, 0] *= 5 / hz; v[i, 1] *= 5 / hz; v[i, 2] *= 5 / hz
            yat = math.sqrt(v[i, 0] ** 2 + v[i, 2] ** 2); uz = math.sqrt(x[i, 0] ** 2 + x[i, 2] ** 2); sn = 1.6 - 1.2 * min(1.0, max(0.0, (uz - 1.15) / 0.60))
            if yat > sn: v[i, 0] *= sn / yat; v[i, 2] *= sn / yat
            if yap < 1e-4: v[i, 1] = min(v[i, 1], 0.25)
            dn = math.sqrt(w[i, 0] ** 2 + w[i, 1] ** 2 + w[i, 2] ** 2)
            if dn > 14: w[i, 0] *= 14 / dn; w[i, 1] *= 14 / dn; w[i, 2] *= 14 / dn


def parcalar(kes, rad):
    """Kesim konumlarından boş olmayan bütün hücreler: lo, hi, merkez, hücre indeksi merkezleri."""
    B = 0.0025; ek = []
    for a in range(3):
        k = sorted(kes[a]); u = [-rad[a]] + k + [rad[a]]
        ek.append([(u[i] + (B if i else 0), u[i + 1] - (B if i + 1 < len(u) - 1 else 0)) for i in range(len(u) - 1)])
    g = np.stack(np.meshgrid(*[range(len(x)) for x in ek], indexing="ij"), -1).reshape(-1, 3)
    lo = np.array([[ek[a][i[a]][0] for a in range(3)] for i in g]); hi = np.array([[ek[a][i[a]][1] for a in range(3)] for i in g])
    yakin = np.clip(0, lo, hi) / rad
    s = (yakin ** 2).sum(1) < 0.995
    lo, hi = lo[s], hi[s]
    # kutuyu, içindeki elipsoit parçasına daralt (küçük kabuk parçaları için sıkı sınır)
    for a in range(3):
        b, c = [x for x in range(3) if x != a]
        y = np.clip(0, lo, hi) / rad
        uz = rad[a] * np.sqrt(np.maximum(0, 1 - y[:, b] ** 2 - y[:, c] ** 2))
        lo[:, a], hi[:, a] = np.maximum(lo[:, a], -uz), np.minimum(hi[:, a], uz)
    hi = np.maximum(hi, lo + 1e-4)
    return lo, hi


def yumus(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def plan_yap(tohum, rad):
    rng = np.random.default_rng(tohum)
    n = rng.integers(11, 15, 3)
    yer = [[-rad[a] + 2 * rad[a] * (i + 1) / (n[a] + 1) for i in range(n[a])] for a in range(3)]
    orta = [yer[a][n[a] // 2] for a in range(3)]
    kes = [(0.12, 0, orta[0], 0.30), (2.05, 2, orta[2], 0.26), (3.75, 1, orta[1], 0.24)]
    kalan = [(a, x) for a in (0, 2, 1) for x in (yer[a] if a != 1 else yer[a][::-1]) if x != orta[a]]
    t = 5.25
    for i, (a, x) in enumerate(kalan):
        u = i / (len(kalan) - 1); ar = 0.34 * (1 - u) ** 1.7 + 0.085
        kes.append((t, a, x, min(0.13, ar * 0.9))); t += ar
    son = kes[-1][0] + kes[-1][3]
    return kes, dict(son=son, ac=son + 0.75, birak=son + 2.7, bit=son + 7.9), n


SURT = 0.45


def ustte(x, br):
    """Üstünde başka parça olmayanlar (1) ve ötekiler (0)."""
    d = np.hypot(x[:, None, 0] - x[None, :, 0], x[:, None, 2] - x[None, :, 2]); dy = x[None, :, 1] - x[:, None, 1]
    return (~((d < 0.9 * br[:, None]) & (dy > 0.35 * br[:, None])).any(1)).astype(float)


def sahne(tohum, rad, fps):
    """Dökülmeyi çöz; desteksiz ya da kendi kendine zıplayan parça kalırsa başka savrulmayla yeniden dene (parça sayısı değişmez)."""
    en = None
    for d in range(8):
        s = dokul(tohum, rad, fps, d)
        kusur = 2 * len(s[1]["asili"]) + s[1]["ziplayan"] + s[1]["uyanik"]
        if en is None or kusur < en[0]: en = (kusur, s)
        if kusur == 0: break
    return en[1]


def dokul(tohum, rad, fps, dene):
    kes, z, n = plan_yap(tohum, rad)
    asama = [parcalar([[], [], []], rad)]
    akt = [[], [], []]
    for (t, a, x, d) in kes: akt[a].append(x); asama.append(parcalar(akt, rad))
    lo, hi = asama[-1]; E = 0.34
    # hacim, ağırlık merkezi ve dönme yarıçapı (örnekleme)
    u = (np.arange(7) + 0.5) / 7; q = np.stack(np.meshgrid(u, u, u, indexing="ij"), -1).reshape(-1, 3)
    nk = lo[:, None] + (hi - lo)[:, None] * q[None]; ic = ((nk / rad) ** 2).sum(2) < 1
    say = ic.sum(1); hac = (hi - lo).prod(1) * say / len(q); tam = np.median(np.sort(hac)[-len(hac) // 3:])
    ek = (hi - lo).min(1) / np.cbrt(tam)
    kal = (hac > 0.05 * tam) & (ek > 0.16)                                   # kırıntılar dökülmede yok olur ve sayılmaz
    lo, hi, nk, ic, say, hac = lo[kal], hi[kal], nk[kal], ic[kal], say[kal], hac[kal]; C = (lo + hi) / 2
    com = (nk * ic[..., None]).sum(1) / say[:, None]
    k2 = (((nk - com[:, None]) ** 2).sum(2) * ic).sum(1) / say / 1.5 + 1e-5
    # köşeler: elipsoit dışında kalan kutu köşesi ağırlık merkezine doğru yüzeye çekilir
    ks = np.stack([np.where([(b >> a) & 1 for a in range(3)], hi, lo) for b in range(8)], 1)
    dc = (ks - com[:, None]) / rad; oc = np.repeat((com / rad)[:, None], 8, 1)
    A, B, D = (dc ** 2).sum(2), (dc * oc).sum(2), (oc ** 2).sum(2) - 1
    T = np.minimum(1, (-B + np.sqrt(np.maximum(0, B * B - A * D))) / A)
    kose = (ks - com[:, None]) * T[..., None]
    br = np.linalg.norm(kose, axis=2).max(1) + 0.004
    im = tam / hac; ik = im / k2
    rng = np.random.default_rng(tohum + 5 + 1000 * dene); KALK = 0.24
    x = C * (1 + E) + (com - C) + np.array([0, YUK + KALK, 0]); v = C * np.array([0.5, 0.0, 0.5]) + rng.normal(0, 0.08, C.shape)
    R = np.tile(np.eye(3), (len(C), 1, 1)); w = rng.normal(0, 2.0, C.shape); cift = np.empty((len(C) * 60, 2), np.int64)
    kare, ses = [], []; SUB = 720 // fps; ust = np.zeros(len(C)); yavas = np.zeros(len(C)); uyku = np.zeros(len(C), bool); bitti = None; f = 0

    def denetim():
        """Açıktaki parçaları sönümsüz bırak; düşen varsa desteği yoktur."""
        a, b, c, d = x.copy(), np.zeros_like(v), R.copy(), np.zeros_like(w)
        for _ in range(24): fizik(a, b, c, d, kose, lo, hi, com, rad, im * ust, ik * ust, br, SUB, 1 / 720, np.zeros(2), np.full(len(C), 0.9995), cift, 0.8, 0.00005, 0.00002)
        return np.flatnonzero((ust > 0) & (x[:, 1] - a[:, 1] > 0.05))

    while bitti is None or f <= bitti + 2.3 * fps:                           # yığın gerçekten oturunca 2,3 sn daha göster
        kare.append(((x + np.einsum("nij,nj->ni", R, C - com)).astype(np.float32), R.astype(np.float32)))
        vr = np.zeros(2); t = f / fps; f += 1
        if bitti is None:
            if f == 1: gx, gR = x.copy(), R.copy()
            gom = 0.9998 if t < 1.0 else 0.9998 - 0.12 * (min(1.0, (t - 1.0) / 1.1)) ** 2
            if t >= 1.5 and not ust.any(): ust = ustte(x, br)
            son_ = np.where(ust > 0, max(gom, 0.9975 - 0.006 * min(1.0, max(0.0, (t - 2.6) / 1.4))), gom)                  # gömülüler ağırlaşıp 2,1 sn'de kilitlenir, açıktakiler kendi kendine oturur
            acik = np.ones(len(C)) if t < 2.1 else ust * ~uyku
            it, yap = (0.0004, 0.0004) if t < 1.5 else (0.0003, 0.00002)
            fizik(x, v, R, w, kose, lo, hi, com, rad, im * acik, ik * acik, br, SUB, 1 / 720, vr, son_, cift, SURT if t < 1.5 else 0.8, it, yap)
            if f % 6 == 0:                                                   # 0,1 sn'lik net yer değiştirme (titreşim değil) ölçülür
                hiz = np.linalg.norm(x - gx, axis=1) + 0.1 * np.abs(R - gR).max((1, 2)); gx, gR = x.copy(), R.copy()
                yavas = np.where(hiz < 0.004 + 0.012 * min(1.0, max(0.0, (t - 3.0) / 1.5)), yavas + 6, 0)
            if t >= 2.1:
                for i in np.flatnonzero((ust > 0) & ~uyku & (yavas > 11)):   # altındaki komşuları da durduysa uyut
                    d = np.linalg.norm(x - x[i], axis=1)
                    alt = (d < 0.95 * (br + br[i])) & (x[:, 1] < x[i, 1]) & (ust > 0)
                    if not (alt & (yavas < 6)).any(): uyku[i] = True
                if t >= 2.4 and (uyku | (ust == 0)).all() or t > 6.0:
                    asili = denetim()
                    if len(asili) and t < 6.0: uyku[asili] = False; yavas[asili] = 0; v[asili] = 0; w[asili] = 0
                    else: bitti = f
        ses.append(vr)
    z["asili"] = asili
    y = np.array([k[0][:, 1] for k in kare[int(2.5 * fps):bitti + 1]]); z["ziplayan"] = int(((y - np.minimum.accumulate(y, 0)).max(0) > 0.037).sum())   # > 8 px yükselen
    z["dene"] = dene; z["olc"] = min(230.0, 512 / float(np.hypot(kare[-1][0][:, 0], kare[-1][0][:, 2]).max() + 0.09)); z["oturma"] = bitti / fps; z["bit"] = z["birak"] + (f - 1) / fps; z["uyanik"] = int(((ust > 0) & ~uyku).sum())
    asama.append((lo, hi, kal))
    return kes, z, n, asama, kare, np.array(ses), E


def goruntu(t, kes, z):
    """Kamera: dönüş, ölçek (piksel/birim), hedef yükseklik."""
    a = 0.62 + 0.10 * t
    ac = yumus((t - z["ac"]) / 1.5); dus = yumus((t - z["birak"] - 0.1) / 1.3); yak = yumus((t - 5.0) / 1.0)
    olc = 340 + 40 * yak; olc += (285 - olc) * ac; olc += (z["olc"] - olc) * dus
    hy = YUK + 0.16 * ac; hy += (0.36 - hy) * dus
    return a, olc, hy


def bolum_ciz(is_):
    (yol, fps, f0, f1, kes, z, asama, dus, dus0, E, rad, tur, taban, cuts, metin, kucuk, snow, parca) = is_
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
                           "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-threads", "1", "-pix_fmt", "yuv420p", yol], stdin=subprocess.PIPE)
    cik = np.empty((H, W, 3), np.uint8); perde = np.ones(1); rad = np.array(rad, float); eg = 0.52
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    isik = 0.42 + 1.05 * np.exp(-(((xx - W / 2) / 620) ** 2 + ((yy - 1060) / 700) ** 2))
    gren = 1 + np.random.default_rng(3).normal(0, 0.035, (H, W)).astype(np.float32)
    fon = (np.array(taban, np.float32) * 0.62)[None, None] * (isik * gren)[..., None]
    for f in range(f0, f1):
        t = f / fps
        a, olc, hy = goruntu(t, kes, z)
        F = np.array([-math.sin(a) * math.cos(eg), -math.sin(eg), -math.cos(a) * math.cos(eg)])
        X = np.array([math.cos(a), 0, -math.sin(a)]); Y = np.cross(X, F); hed = np.array([0, hy, 0.0])
        L = -0.42 * X + 0.86 * np.array([0, 1.0, 0]) - 0.36 * np.array([F[0], 0, F[2]]) / math.cos(eg); L /= np.linalg.norm(L)
        biten = sum(1 for k in kes if t >= k[0] + k[3] * 0.55)
        titre = 0.0
        if t < z["birak"]:
            lo, hi = asama[biten]; C = (lo + hi) / 2
            if t > z["birak"] - 0.15:                                        # kırıntılar yavaşça küçülüp kaybolur
                kc = np.where(asama[-1][2], 1.0, max(0.02, (z["birak"] - t) / 0.15))[:, None]; lo, hi = C + (lo - C) * kc, C + (hi - C) * kc
            e = np.zeros(3)
            for i, (tk, ax, x, d) in enumerate(kes):
                u = t - tk - d * 0.55
                if u < 0: break
                if i < 3: e[ax] += (0.62, 0.62, 0.62)[i] * yumus(u / 0.28) * (1 - yumus((u - 0.95) / 0.35)) + 0.016 * yumus((u - 0.9) / 0.3)
                else: e[ax] += 0.055 * math.exp(-u / 0.07) * min(1, u / 0.02)
                titre += math.exp(-u / 0.05) * (0.004 if i > 2 else 0.007)
            e += (E - e) * yumus((t - z["ac"]) / 1.5)
            P = C * (1 + e) + np.array([0, YUK + 0.03 * math.sin(t * 1.7) * (1 - yumus((t - z["ac"]) / 1.5)) + 0.24 * yumus((t - z["ac"]) / 1.5), 0]); R = np.tile(np.eye(3), (len(C), 1, 1))
        else:
            lo, hi = asama[-1][:2]; C = (lo + hi) / 2; P, R = dus[f - dus0]; P = P.astype(float); R = R.astype(float)
        hed = hed + X * titre * math.sin(f * 2.4)
        br = np.linalg.norm(hi - lo, axis=1) / 2 + 1e-4
        # gölge haritası
        LF = -L; LX = np.cross(LF, [0, 1.0, 0]); LX /= np.linalg.norm(LX); LY = np.cross(LX, LF)
        GN, gol = 560, 84.0; gz = np.full((GN, GN), 1e9)
        kb, yb = np.full((GN, GN), -1, np.int32), np.zeros((GN, GN), np.int8)
        derinlik(gz, kb, yb, P, R, C, lo, hi, br, rad, np.argsort(P @ LF - br), LX, LY, LF, np.zeros(3), gol, GN / 2, GN / 2)
        zg = np.zeros((H // 6, W // 6), np.float32)
        zemin_golge(zg, X, Y, F, hed, olc, W / 2, MERKEZ_Y, gz, LX, LY, LF, gol, GN / 2, 6, 3.0 - 1.9 * yumus((t - z["birak"]) / 1.0))
        if t >= z["birak"]: temas_golge(zg, P, br, X, Y, hed, olc, W / 2, MERKEZ_Y, 6, math.sin(eg))
        gg = np.asarray(Image.fromarray((zg * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8 if t >= z["birak"] else 1.5)).resize((W, H), Image.BICUBIC), np.float32) / 255
        img = (fon * (1 - 0.74 * np.clip(gg, 0, 1))[..., None]).astype(np.float32)
        for (sx, sy, sr, sv, sf) in snow:
            y1 = (sy + sv * t) % (H + 40) - 20; x1 = sx + 22 * math.sin(t * 0.8 + sf); ya, yb_, xa, xb = max(0, int(y1) - 8), min(H, int(y1) + 9), max(0, int(x1) - 8), min(W, int(x1) + 9)
            if ya >= yb_ or xa >= xb or y1 < 380: continue
            gy, gx = np.mgrid[ya:yb_, xa:xb]; img[ya:yb_, xa:xb] += (0.20 * np.clip(sr + 0.5 - np.hypot(gx - x1, gy - y1), 0, 1))[..., None].astype(np.float32)
        zb = np.full((H, W), 1e9); kim = np.full((H, W), -1, np.int32); yuzb = np.zeros((H, W), np.int8)
        derinlik(zb, kim, yuzb, P, R, C, lo, hi, br, rad, np.argsort(P @ F - br), X, Y, F, hed, olc, W / 2, MERKEZ_Y)
        ciz(img, zb, kim, yuzb, P, R, C, lo, hi, rad, X, Y, F, hed, olc, W / 2, MERKEZ_Y, L, gz, LX, LY, LF, gol, GN / 2, tur)
        for (tk, ax, x, d) in kes:
            u = (t - tk) / d
            if -0.02 <= u <= 1.5:
                m = 1.22; c = [np.zeros(3) for _ in range(4)]
                b1, b2 = ((2, 1), (0, 2), (0, 1))[ax]                        # kenar ekseni, süpürme ekseni
                yon = (1, -1) if b2 == 1 else (-1, 1)
                for k in range(4): c[k][ax] = x; c[k][b1] = -m if k % 2 == 0 else m; c[k][b2] = yon[0] * m if k < 2 else yon[1] * m
                dn = [v + [0, YUK, 0] - hed for v in c]
                q = np.array([[v @ X * olc + W / 2, MERKEZ_Y - v @ Y * olc] for v in dn]); qz = np.array([v @ F for v in dn])
                ile = min(1.0, max(0.0, u)); sup = (yon[0] + (yon[1] - yon[0]) * ile) * m
                bicak(img, zb, q, qz, ile, 1.0 if u < 1 else max(0.0, 1 - (u - 1) / 0.5), ax, x, b2, sup, float(np.sign(yon[1])), X, Y, F, hed, olc, W / 2, MERKEZ_Y)
        p8 = Image.fromarray((np.clip(img[::8, ::8] - 0.62, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))
        tonla(img, np.asarray(p8.resize((W, H), Image.BILINEAR)), perde, TON, cik)
        im = Image.fromarray(cik); d = ImageDraw.Draw(im)
        def yz(xy, m, boy, c=(255, 255, 255), kalin=True, en=980, st=4):
            while yazi(boy, kalin).getlength(m) > en: boy -= 2
            d.text(xy, m, font=yazi(boy, kalin), fill=c, anchor="mm", stroke_width=st, stroke_fill=(0, 0, 0))
        SARI = (255, 214, 64); say = t - z["birak"] - 0.15
        if say < 0:
            yz((W / 2, 105), metin[0].format(cuts), 50, kalin=False, st=3)
            son_t = max([k[0] + k[3] * 0.55 for k in kes[:biten]], default=-9)
            b = 1 + 0.12 * max(0.0, 1 - (t - son_t) / 0.12)
            yz((W / 2, 222), metin[1 if biten == 1 else 2].format(biten), int(128 * b), st=5)
            if biten == cuts and t > z["son"] + 0.25: yz((W / 2, 338), metin[3], 60, SARI, st=4)
            elif biten: yz((W / 2, 338), metin[4].format(len(asama[biten][0]) if biten <= 3 else "?"), 60, SARI if biten <= 3 else (200, 206, 224), st=4)
        else:
            yz((W / 2, 105), kucuk or metin[5].format(cuts), 50, kalin=False, st=3)
            u = min(1.0, say / 1.7); v = parca if u >= 1 else int(parca * (1 - (1 - u) ** 2.2))
            b = 1 + (0.20 * max(0.0, 1 - (say - 1.7) / 0.25) if u >= 1 else 0)
            m = f"{v:,}"
            yz((W / 2, 230), m if metin[6] == "PIECES" else m.replace(",", "."), int(158 * b), SARI, st=6)
            yz((W / 2, 348), metin[6], 60, st=4)
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    if ff.wait(): raise RuntimeError("ffmpeg hatası")
    return yol


def ses_yap(yol, kes, z, vurus, fps, sure, tohum):
    SR = 48000; rng = np.random.default_rng(tohum + 1)
    s = np.zeros((int(sure * SR) + 5 * SR, 2))
    def ekle(t0, sig, pan=0.5):
        i = int(max(0, t0) * SR); s[i:i + len(sig), 0] += sig * math.sqrt(1 - pan); s[i:i + len(sig), 1] += sig * math.sqrt(pan)
    def bant(n, a, b):
        S = np.fft.rfft(rng.normal(0, 1, n)); fr = np.fft.rfftfreq(n, 1 / SR)
        S *= np.exp(-((np.log(np.maximum(fr, 1)) - math.log(math.sqrt(a * b))) / (math.log(b / a) / 2)) ** 2); x = np.fft.irfft(S, n); return x / np.abs(x).max()
    def can(fr, uz, son, g):
        t = np.arange(int(uz * SR)) / SR
        return g * np.minimum(1, t / 0.003) * np.minimum(1, (uz - t) / 0.02) * (np.sin(2 * np.pi * fr * t) * np.exp(-son * t) + 0.3 * np.sin(4 * np.pi * fr * t) * np.exp(-2 * son * t))
    tt = np.arange(int(0.30 * SR)) / SR; davul = np.sin(2 * np.pi * (50 * tt + 5 * (1 - np.exp(-tt * 28)))) * np.exp(-tt * 13)
    pen = [0, 2, 4, 7, 9]
    for i, (t, a, x, d) in enumerate(kes):                                   # hışırtı + sulu kesim + yükselen nota
        yav = i < 3; n = int((d + 0.10) * SR); u = np.arange(n) / n
        ekle(t, bant(n, 2500, 7500) * np.sin(np.pi * u) ** 2 * (0.26 if yav else 0.14), 0.35 + 0.3 * (i % 2))
        n = int((0.16 if yav else 0.07) * SR); u = np.arange(n) / n
        ekle(t + d * 0.5, bant(n, 350, 1700) * np.exp(-u * 5) * np.minimum(1, u * 40) * (0.42 if yav else 0.26))
        ekle(t + d * 0.5, davul * (0.55 if yav else 0.20))
        k = i if yav else (i - 3) * 14 // len(kes); fr = 261.63 * 2 ** ((pen[k % 5] + 12 * (k // 5)) / 12)
        ekle(t + d * 0.55, can(fr, 0.9 if yav else 0.30, 5 if yav else 13, 0.26 if yav else 0.15), 0.3 + 0.4 * (i % 2))
    ekle(z["son"] + 0.25, can(392.0, 0.8, 5, 0.16)); ekle(z["son"] + 0.40, can(523.25, 0.9, 5, 0.16))   # soru
    n = int((z["birak"] - z["ac"]) * SR); u = np.arange(n) / n; faz = 2 * np.pi * np.cumsum(65.4 * 2 ** (u * 1.4)) / SR   # açılırken yükselen ses
    ekle(z["ac"], (0.20 * u ** 1.3 * (np.sin(faz) + 0.5 * np.sin(2 * faz) + 0.3 * np.sin(3 * faz)) + 0.05 * u * bant(n, 900, 4000)) * np.minimum(1, (1 - u) * 60))
    for j, k in enumerate((0, 4, 7, 11, 14)): ekle(z["ac"] + 0.1 + 0.28 * j, can(523.25 * 2 ** (k / 12), 1.4, 3, 0.10), 0.2 + 0.15 * j)
    ekle(z["birak"], davul * 0.8)
    tik = [bant(int(0.045 * SR), f, f * 2.4) * np.exp(-np.arange(int(0.045 * SR)) / SR * 110) for f in (320, 480, 700, 1000, 1400) for _ in range(3)]
    for f, (adet, guc) in enumerate(vurus):                                  # gerçek zemin çarpışmaları
        for _ in range(min(9, int(math.ceil(adet / 4)))):
            ekle(z["birak"] + (f + rng.random()) / fps, tik[rng.integers(len(tik))] * rng.uniform(0.07, 0.17), rng.uniform(0.1, 0.9))
    b = z["birak"] + 1.85
    ekle(b, davul * 0.8)
    for j, a in enumerate((0, 4, 7, 12, 16, 19, 24)): ekle(b + 0.06 * j, can(523.25 * 2 ** (a / 12), 2.6, 1.8, 0.17), 0.15 + 0.11 * j)
    for a in (-24, -12, 0, 4, 7): ekle(b, can(261.63 * 2 ** (a / 12), 3.4, 1.0, 0.13))
    # yığın otururken ve finalde: yumuşak akor yastığı + oturma anında üç küçük nota
    n = int((sure - b) * SR); t = np.arange(n) / SR; zarf = np.minimum(1, t / 1.6)
    for j, k in enumerate((-12, -5, 0, 4, 7)):
        fr = 261.63 * 2 ** (k / 12); ekle(b, 0.030 * zarf * (1 + 0.25 * np.sin(2 * np.pi * (0.21 + 0.05 * j) * t + j)) * (np.sin(2 * np.pi * fr * t) + 0.35 * np.sin(2 * np.pi * fr * 1.003 * t)), 0.2 + 0.15 * j)
    o = z["birak"] + z["oturma"]
    for j, k in enumerate((7, 12, 19)): ekle(o + 0.14 * j, can(523.25 * 2 ** (k / 12), 2.4, 1.9, 0.12), 0.3 + 0.2 * j)
    s = s[:int(sure * SR)]
    s = np.tanh(s / np.percentile(np.abs(s), 99.7) * 0.95) * 0.50
    k = int(0.4 * SR); s[-k:] *= np.linspace(1, 0, k)[:, None]
    with wave.open(yol, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((s * 32767).astype(np.int16).tobytes())


def ana():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--tohum", type=int, default=7)
    ap.add_argument("--tema", choices=["normal", "yilbasi"], default="normal")
    ap.add_argument("--sekil", choices=["oto"] + list(SEKIL), default="oto")
    ap.add_argument("--final-yazi", default="", help="finalde sayının üstündeki küçük satır")
    ap.add_argument("--dil", choices=["en", "tr"], default="en")
    ap.add_argument("--fps", type=int, default=60, choices=[30, 60])
    ap.add_argument("--onizleme", action="store_true")
    a = ap.parse_args()
    rng = np.random.default_rng(a.tohum + 99); liste = YILBASI if a.tema == "yilbasi" else NORMAL
    ad = a.sekil if a.sekil != "oto" else liste[rng.integers(len(liste))]
    tur, rad = SEKIL[ad]; rad = np.array(rad)
    kes, z, n, asama, dus, vurus, E = sahne(a.tohum, rad, a.fps)
    cuts, parca, sure = len(kes), len(asama[-1][0]), z["bit"]; NF = int(sure * a.fps); d0 = math.ceil(z["birak"] * a.fps)
    metin = ("{} CUTS. GUESS THE PIECES!", "{} CUT", "{} CUTS", "HOW MANY PIECES?", "= {} PIECES", "{} CUTS LATER", "PIECES") if a.dil == "en" else \
            ("{} KESİM. KAÇ PARÇA OLUR?", "{} KESİM", "{} KESİM", "KAÇ PARÇA OLDU?", "= {} PARÇA", "{} KESİM SONRA", "PARÇA")
    snow = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(2, 5), rng.uniform(50, 130), rng.uniform(0, 6)) for _ in range(70)] if a.tema == "yilbasi" else []
    tmp = tempfile.mkdtemp()
    def ortak(yol, f0, f1):
        i0 = max(0, f0 - d0); return (yol, a.fps, f0, f1, kes, z, asama, dus[i0:max(i0, f1 - d0)], d0 + i0, E, rad, tur, ZEMIN[ad], cuts, metin, a.final_yazi, snow, parca)
    if a.onizleme:
        zs = (0.0, 0.7, 1.4, 3.2, 5.0, 8.0, z["son"] + .5, z["birak"] - .1, z["birak"] + .45, z["birak"] + .9, z["birak"] + 2.1, sure - .1)
        for i, t in enumerate(zs):
            f = min(NF - 1, int(t * a.fps)); q = bolum_ciz(ortak(os.path.join(tmp, "o.mp4"), f, f + 1))
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", q, "-frames:v", "1", f"{a.out}_{i:02d}.png"], check=True)
    else:
        isci = max(1, os.cpu_count() or 1); sinir = np.linspace(0, NF, isci * 6 + 1).astype(int)
        with ProcessPoolExecutor(isci) as ex:
            yollar = list(ex.map(bolum_ciz, [ortak(os.path.join(tmp, f"{i:03d}.mp4"), sinir[i], sinir[i + 1]) for i in range(isci * 6)]))
        with open(os.path.join(tmp, "l.txt"), "w") as fl: fl.writelines(f"file '{p}'\n" for p in yollar)
        ses_yap(os.path.join(tmp, "a.wav"), kes, z, vurus, a.fps, sure, a.tohum)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "l.txt"), "-i", os.path.join(tmp, "a.wav"),
                        "-c:v", "copy", "-af", "lowpass=f=15000,alimiter=limit=0.6:level=false", "-c:a", "aac", "-b:a", "192k", "-shortest",
                        "-movflags", "+faststart", a.out], check=True)
    print(f"Hazır: {a.out}  (süre {sure:.1f} sn, şekil {ad}, {cuts} kesim, {parca} parça, desteksiz {len(z['asili'])}, zıplayan {z['ziplayan']})")


if __name__ == "__main__":
    ana()
