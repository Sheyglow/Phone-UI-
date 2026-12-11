"""Soft music-box "Happy Birthday" (public-domain melody) + warm pad, two passes, plus party SFX.
Writes build/music.wav. Usage: python3 music.py DURATION"""
import numpy as np, wave, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 37.0
N = int(SR * DUR)
out = np.zeros(N)
rng = np.random.default_rng(5)

F = dict(C3=130.81, E3=164.81, F3=174.61, G3=196.0, A3=220.0, Bb3=233.08, B3=246.94, C4=261.63, D4=293.66, E4=329.63,
         F4=349.23, G4=392.0, A4=440.0, B4=493.88, C5=523.25, D5=587.33, E5=659.25, F5=698.46, G5=783.99)

MEL = [("G4", .75), ("G4", .25),
       ("A4", 1), ("G4", 1), ("C5", 1),
       ("B4", 2), ("G4", .75), ("G4", .25),
       ("A4", 1), ("G4", 1), ("D5", 1),
       ("C5", 2), ("G4", .75), ("G4", .25),
       ("G5", 1), ("E5", 1), ("C5", 1),
       ("B4", 1), ("A4", 1), ("F5", .75), ("F5", .25),
       ("E5", 1), ("C5", 1), ("D5", 1),
       ("C5", 3)]
CHORDS = [["C4", "E4", "G4"], ["G3", "B3", "D4"], ["G3", "B3", "D4"], ["C4", "E4", "G4"],
          ["C4", "E4", "Bb3"], ["F3", "A3", "C4"], ["C4", "E4", "G4"], ["C4", "E4", "G4"]]


def add(t, sig, g):
    i = int(t * SR); j = min(N, i + len(sig))
    if i < N: out[i:j] += sig[:j - i] * g


def box(f, dur=1.4):
    n = int(dur * SR); t = np.arange(n) / SR
    e = np.exp(-t * 3.2) * np.minimum(1, t / 0.004)
    return (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 3) +
            0.12 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t * 6)) * e


def pad(fs, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    env = np.minimum(1, t / 0.35) * np.minimum(1, (dur - t) / 0.4).clip(0, 1)
    s = sum(np.sin(2 * np.pi * F[x] / 2 * t) + 0.5 * np.sin(2 * np.pi * F[x] * t * 1.003) for x in fs)
    return s * env / len(fs)


def play_song(t0, beat, vol, with_pad=True):
    t = t0
    for note, b in MEL:
        add(t, box(F[note]), vol)
        t += b * beat
    if with_pad:
        start = t0 + 1 * beat  # first full bar after the pickup
        for k, ch in enumerate(CHORDS):
            add(start + k * 3 * beat, pad(ch, 3 * beat + 0.3), vol * 0.32)
    return t


def confetti_pop():
    n = int(0.25 * SR); t = np.arange(n) / SR
    return rng.normal(0, 1, n) * np.exp(-t * 30) * 0.8 + np.sin(2 * np.pi * 180 * t) * np.exp(-t * 25)


def chime():
    n = int(1.2 * SR); t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * t) * np.exp(-t * (2 + k)) for k, f in enumerate([1568, 2093, 2637])) / 3


if __name__ == "__main__":
    beat = 0.66  # ~91 bpm, 3/4
    end1 = play_song(0.4, beat, 0.16, with_pad=True)
    play_song(end1 + 0.6, beat, 0.20, with_pad=True)
    for tp in [float(x) for x in os.environ.get("POPS", "").split(",") if x]:
        add(tp, confetti_pop(), 0.35)
    for tc in [float(x) for x in os.environ.get("CHIMES", "").split(",") if x]:
        add(tc, chime(), 0.25)
    if os.environ.get("OUTRO"):  # warm closing chord + sparkle that rings under the end card
        to = float(os.environ["OUTRO"])
        add(to, pad(["C4", "E4", "G4"], DUR - to + 0.5), 0.10)
        for k, nm in enumerate(["C5", "E5", "G5", "C5"]):
            add(to + 0.35 * k, box(F[nm] * (2 if k == 3 else 1), 2.2), 0.14)
    t = np.arange(N) / SR
    out *= np.clip((DUR - t) / 1.2, 0, 1)
    x = np.clip(out, -1, 1)
    os.makedirs(os.path.join(HERE, "build"), exist_ok=True)
    with wave.open(os.path.join(HERE, "build", "music.wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.stack([x, x], 1) * 32767).astype(np.int16).tobytes())
    print("music ok, song ends", round(end1 + 0.6 + (end1 - 0.4), 2))
