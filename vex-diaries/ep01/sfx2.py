"""Synthesised SFX + low drone bed for Vex Diaries Ep 01, then mixed with the voiceover."""
import numpy as np, subprocess, wave, os
HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000; DUR = 60.0
N = int(SR * DUR)
rng = np.random.default_rng(3)
fx = np.zeros(N); bed = np.zeros(N)

def add(buf, t, sig, gain):
    if t >= 9.34: t += 1.2  # pause inserted in the voiceover after "gone in ten days"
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

cuts = [3.01, 7.62, 9.40, 15.90, 23.80, 26.40, 30.80, 32.32, 38.08, 41.90, 44.60, 47.12, 48.68, 53.2]
for c in cuts: add(fx, c - 0.12, whoosh(), 0.10)
for b in [9.44, 10.40, 11.12, 11.92, 13.68, 14.40, 2.84, 5.36, 6.40]: add(fx, b, pop(), 0.35)
for h in [12.547, 22.24, 22.853, 28.37, 46.16]: add(fx, h, thud(), 0.55)
for s in [8.36, 28.45, 47.2]: add(fx, s + 0.1, thud(), 0.45)
pass
for k in [35.72, 35.92, 36.16, 36.40]: add(fx, k, beep(), 0.08)
add(fx, 7.62, beep(), 0.30); add(fx, 7.74, beep(), 0.22)  # message ding
for k in np.arange(41.95, 44.5, 0.27): add(fx, k, drip(), 0.12)

# drone bed: low pad with slow movement, ducks into the reflect ending, silent on end card tail
t = np.arange(N) / SR
pad = (np.sin(2 * np.pi * 55 * t) + 0.6 * np.sin(2 * np.pi * 82.4 * t + 0.4 * np.sin(2 * np.pi * 0.15 * t))
       + 0.3 * np.sin(2 * np.pi * 110 * t)) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.5 * t))
pulse = np.sin(2 * np.pi * 48 * t) * np.exp(-((t * 1.5) % 1.0) * 10)  # heartbeat-ish pulse at 90 bpm
lvl = np.clip(t / 0.5, 0, 1) * np.where(t < 48.68, 1.0, 0.6) * np.clip((DUR - t) / 1.0, 0, 1)
bed = (pad * 0.05 + pulse * 0.09 * (t < 48.68)) * lvl

mixfx = fx + bed
def wr(path, x):
    x = np.clip(x, -1, 1)
    st = np.stack([x, x], 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())
os.makedirs(os.path.join(HERE, "build"), exist_ok=True)
wr(os.path.join(HERE, "build", "fx_bed_v2.wav"), mixfx)
print("fx ok")
