#!/usr/bin/env python3
"""Ücretsiz 'satisfying' simülasyon videosu: çember içinde zıplayan top.
Her çarpmada top hızlanır, rengi değişir ve pentatonik bir nota çalar.
Kullanım: sim_bounce.py <cikti.mp4> [--sure 12] [--tohum 7]
Yalnızca numpy, Pillow ve ffmpeg kullanır; API veya ücret gerekmez."""
import argparse, colorsys, math, subprocess, wave, os, tempfile
import numpy as np
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("--sure", type=float, default=12)
ap.add_argument("--tohum", type=int, default=7)
a = ap.parse_args()
rng = np.random.default_rng(a.tohum)

W, H, FPS, SS = 540, 960, 30, 2          # yarım çözünürlükte çiz, 2x büyüt (yumuşak kenar)
CX, CY, R = W / 2, H / 2, 230
SUB = 8                                  # kare başına fizik alt adımı
g = 900.0
pos = np.array([CX + rng.uniform(-60, 60), CY - 120.0])
vel = np.array([rng.uniform(-250, 250), 0.0])
br = 14.0
hue = rng.uniform(0, 1)
trail, hits = [], []
nframes = int(a.sure * FPS)
notes = [0, 2, 4, 7, 9, 12, 14, 16, 19, 21]   # pentatonik (yarım ton)
note_i = 0

ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                       "-s", f"{W*SS}x{H*SS}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                       "-pix_fmt", "yuv420p", "-crf", "18", os.path.join(tempfile.gettempdir(), "_v.mp4")],
                      stdin=subprocess.PIPE)
for f in range(nframes):
    dt = 1 / FPS / SUB
    for s in range(SUB):
        vel[1] += g * dt
        pos += vel * dt
        d = pos - [CX, CY]; dist = np.linalg.norm(d)
        if dist + br >= R:
            n = d / dist
            vel -= 2 * np.dot(vel, n) * n          # yansıma
            vel *= 1.015                           # her çarpmada biraz hızlan
            pos = np.array([CX, CY]) + n * (R - br - 0.5)
            br = min(br + 1.2, R * 0.55)           # top büyür -> gerilim artar
            hue = (hue + 0.045) % 1
            hits.append(((f + s / SUB) / FPS, notes[note_i % len(notes)]))
            note_i += 1
    trail.append((pos.copy(), br, hue))
    trail = trail[-40:]
    img = Image.new("RGB", (W * SS, H * SS), (12, 12, 18))
    dr = ImageDraw.Draw(img)
    k = SS
    dr.ellipse([(CX - R - 4) * k, (CY - R - 4) * k, (CX + R + 4) * k, (CY + R + 4) * k],
               outline=(235, 235, 245), width=5 * k)
    for i, (p, rr, hh) in enumerate(trail):
        t = (i + 1) / len(trail)
        c = tuple(int(255 * v * (0.25 + 0.75 * t)) for v in colorsys.hsv_to_rgb(hh, 0.75, 1))
        dr.ellipse([(p[0] - rr) * k, (p[1] - rr) * k, (p[0] + rr) * k, (p[1] + rr) * k], fill=c)
    p, rr, hh = trail[-1]
    dr.ellipse([(p[0] - rr) * k, (p[1] - rr) * k, (p[0] + rr) * k, (p[1] + rr) * k],
               fill=tuple(int(255 * v) for v in colorsys.hsv_to_rgb(hh, 0.6, 1)),
               outline=(255, 255, 255), width=2 * k)
    ff.stdin.write(img.tobytes())
ff.stdin.close(); ff.wait()

# Ses: her çarpmaya yumuşak 'pluck' + hafif tık (ASMR dokusu)
SR = 48000
audio = np.zeros(int(a.sure * SR) + SR)
for t0, semi in hits:
    fr = 440 * 2 ** ((semi - 9) / 12)
    tt = np.arange(int(0.9 * SR)) / SR
    tone = (np.sin(2 * np.pi * fr * tt) + 0.3 * np.sin(4 * np.pi * fr * tt)) * np.exp(-tt * 5)
    click = rng.normal(0, 1, int(0.004 * SR)) * np.exp(-np.arange(int(0.004 * SR)) / 40)
    i0 = int(t0 * SR)
    audio[i0:i0 + len(tone)] += 0.25 * tone
    audio[i0:i0 + len(click)] += 0.15 * click
audio = audio[:int(a.sure * SR)]
audio /= max(1e-9, np.abs(audio).max()) / 0.8
pcm = (np.repeat(audio[:, None], 2, axis=1) * 32767).astype(np.int16)
wpath = os.path.join(tempfile.gettempdir(), "_a.wav")
with wave.open(wpath, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(tempfile.gettempdir(), "_v.mp4"),
                "-i", wpath, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac",
                "-b:a", "192k", "-shortest", "-movflags", "+faststart", a.out], check=True)
print(f"Hazır: {a.out}  ({len(hits)} çarpma)")
