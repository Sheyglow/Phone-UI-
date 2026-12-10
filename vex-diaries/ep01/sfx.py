"""Synthesised SFX + low drone bed for Vex Diaries Ep 01, then mixed with the voiceover."""
import numpy as np, subprocess, wave, os
HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000; DUR = 48.0
N = int(SR * DUR)
rng = np.random.default_rng(3)
fx = np.zeros(N); bed = np.zeros(N)

def add(buf, t, sig, gain):
    i = int(t * SR); j = min(N, i + len(sig)); buf[i:j] += sig[:j - i] * gain

def env(n, a=0.003, d=0.1):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)

def pop():
    n = int(0.09 * SR); t = np.arange(n) / SR
    f = 900 * np.exp(-t * 18) + 500
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.03)

def thud():
    n = int(0.6 * SR); t = np.arange(n) / SR
    f = 110 * np.exp(-t * 9) + 42
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.18)
    s += rng.normal(0, 1, n) * env(n, 0.001, 0.02) * 0.4
    return s

def whoosh(len_s=0.32):
    n = int(len_s * SR); w = rng.normal(0, 1, n)
    k = np.ones(40) / 40; w = np.convolve(w, k, "same")
    sh = np.sin(np.linspace(0, np.pi, n)) ** 2
    return w * sh * 3

def tick():
    n = int(0.02 * SR); return rng.normal(0, 1, n) * env(n, 0.0005, 0.004)

def drip():
    n = int(0.14 * SR); t = np.arange(n) / SR
    f = 700 + 900 * t / 0.14
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.04)

def beep():
    n = int(0.08 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * 1320 * t) * env(n, 0.004, 0.03)

cuts = [1.78, 4.85, 10.90, 13.10, 15.00, 21.95, 26.26, 29.08, 32.84, 35.80, 39.70, 44.50]
for c in cuts: add(fx, c - 0.12, whoosh(), 0.10)
for b in [5.154, 6.0, 6.8, 7.68, 9.36, 10.16]: add(fx, b, pop(), 0.35)
for h in [8.307, 13.19, 13.893, 19.49, 37.44]: add(fx, h, thud(), 0.55)
for s in [3.68, 19.6, 38.52]: add(fx, s + 0.1, thud(), 0.45)
for k in np.arange(1.84, 3.05, 0.055): add(fx, k, tick(), 0.25)
for k in [26.84, 27.04, 27.30, 27.52, 27.84, 28.16]: add(fx, k, beep(), 0.08)
for k in np.arange(33.3, 35.8, 0.27): add(fx, k, drip(), 0.18)

# drone bed: low pad with slow movement, ducks into the reflect ending, silent on end card tail
t = np.arange(N) / SR
pad = (np.sin(2 * np.pi * 55 * t) + 0.6 * np.sin(2 * np.pi * 82.4 * t + 0.4 * np.sin(2 * np.pi * 0.15 * t))
       + 0.3 * np.sin(2 * np.pi * 110 * t)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.5 * t))
pulse = np.sin(2 * np.pi * 48 * t) * np.exp(-((t * 1.5) % 1.0) * 10)  # heartbeat-ish pulse at 90 bpm
lvl = np.clip(t / 0.5, 0, 1) * np.where(t < 39.7, 1.0, 0.6) * np.clip((DUR - t) / 1.0, 0, 1)
bed = (pad * 0.05 + pulse * 0.09 * (t < 39.7)) * lvl

mixfx = fx + bed
def wr(path, x):
    x = np.clip(x, -1, 1)
    st = np.stack([x, x], 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())
os.makedirs(os.path.join(HERE, "build"), exist_ok=True)
wr(os.path.join(HERE, "build", "fx_bed.wav"), mixfx)
print("fx ok")
