"""Happy Birthday, Daddy Dara: "A Man Worth Celebrating"  (SheyG Studio)

Cuts the five Google Flow clips in the order and ranges the user kept in their CapCut cut
(assets/user_capcut_cut.mp4), lays the ElevenLabs message over them line by line, adds
word-synced captions, gold confetti, a music-box Happy Birthday and an end card.

  python3 birthday.py base            -> build/base.mp4
  python3 birthday.py still 1.0 5.0   -> stills/
  python3 birthday.py render          -> build/picture.mp4
  python3 birthday.py audio           -> build/voice.wav (voice placed on the timeline)
"""
import math, os, subprocess, sys, io
from multiprocessing import Pool
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "vex-diaries", "ep01"))
from render import font, paste_sprite, prog, ease_out, back_out, clamp, F_BLACK, F_XB, F_BOLD, WHT  # noqa: E402
from render2 import cap_sprite, logo_s, logo_word, _shadowed  # noqa: E402

W, H, FPS = 1080, 1920, 30
GOLD = (255, 201, 74)
F_ITAL = "/usr/share/fonts/opentype/inter/InterDisplay-BoldItalic.otf"
A = lambda *p: os.path.join(HERE, *p)

# ---- the user's arrangement (clip, src_start, duration) ----
SEGS = [("01_turn_balloons.mp4", 0.00, 7.06),
        ("02_laugh_heart.mp4",   0.04, 6.02),
        ("03_wave_talk.mp4",     1.67, 5.89),
        ("04_confetti.mp4",      0.00, 8.00),
        ("05_cake_family.mp4",   1.96, 6.04)]
END_HOLD = 4.5                       # last frame held under the end card
DUR = round(sum(s[2] for s in SEGS) + END_HOLD, 2)

# ---- voice pieces, cut in the pauses: (vo_start, vo_end, out_start) ----
PIECES = [(0.00, 1.98, 3.00),    # Happy birthday, Uncle!            -> balloons appear, he turns to us
          (1.98, 10.98, 5.20),   # To the man ... never runs out.    -> laughing, hand on heart
          (10.98, 15.00, 14.50), # Some people ... You make it easy. -> waving
          (15.00, 20.22, 19.25), # May this new year ... praying for.-> confetti, arms up
          (20.22, 22.50, 24.60), # A man worth celebrating.          -> hands together
          (22.50, 28.40, 27.20)] # From all your nieces and nephews... We love you, Daddy Dara! -> cake + family

def out_t(v):
    for a, b, o in PIECES:
        if a <= v < b:
            return o + (v - a)
    return PIECES[-1][2] + (v - PIECES[-1][0])

def L(*ws):  # one caption line: (word, voice_time, colour)
    return [(w, out_t(t), c) for w, t, c in ws]

G, Wh = GOLD, WHT
_C = [  # (lines, size)   word times are take-2 voice timings
    ([L(("HAPPY", 0.08, Wh), ("BIRTHDAY,", 0.56, Wh)), L(("UNCLE!", 1.12, G))], 130),
    ([L(("TO", 2.208, Wh), ("THE", 2.32, Wh), ("MAN", 2.48, Wh), ("WHO", 2.8, Wh), ("ALWAYS", 3.2, Wh)),
      L(("SHOWS", 3.6, Wh), ("UP", 3.84, Wh), ("FOR", 4.0, Wh), ("THIS", 4.16, Wh), ("FAMILY…", 4.32, G))], 84),
    ([L(("WITH", 5.12, Wh), ("WISDOM", 5.44, G)), L(("WHEN", 5.92, Wh), ("WE'RE", 6.04, Wh), ("LOST,", 6.44, Wh))], 96),
    ([L(("LAUGHTER", 7.04, G)), L(("WHEN", 7.6, Wh), ("WE'RE", 7.72, Wh), ("DOWN,", 8.08, Wh))], 96),
    ([L(("AND", 8.68, Wh), ("LOVE", 8.88, G), ("THAT", 9.2, Wh)), L(("NEVER", 9.6, Wh), ("RUNS", 9.92, Wh), ("OUT.", 10.24, Wh))], 96),
    ([L(("SOME", 11.08, Wh), ("PEOPLE", 11.28, Wh), ("ARE", 11.6, Wh)), L(("EASY", 11.76, Wh), ("TO", 12.08, Wh), ("CELEBRATE.", 12.28, G))], 92),
    ([L(("YOU", 13.2, Wh), ("MAKE", 13.76, Wh)), L(("IT", 13.92, Wh), ("EASY.", 14.16, G))], 120),
    ([L(("MAY", 15.04, Wh), ("THIS", 15.2, Wh), ("NEW", 15.44, Wh), ("YEAR", 15.6, Wh), ("BRING", 15.84, Wh), ("YOU", 16.08, Wh)),
      L(("GOOD", 16.32, G), ("HEALTH,", 16.48, G), ("JOY,", 17.28, G))], 82),
    ([L(("AND", 17.84, Wh), ("EVERY", 18.08, Wh), ("GOOD", 18.4, Wh), ("THING", 18.64, Wh)),
      L(("YOU'VE", 18.84, Wh), ("BEEN", 19.04, Wh), ("PRAYING", 19.16, G), ("FOR.", 19.52, G))], 84),
    ([L(("A", 20.28, Wh), ("MAN", 20.6, Wh), ("WORTH", 20.88, Wh)), L(("CELEBRATING.", 21.2, G))], 104),
    ([L(("FROM", 22.514, Wh), ("ALL", 22.64, Wh), ("YOUR", 22.88, Wh)), L(("NIECES", 23.04, G), ("&", 23.4, G), ("NEPHEWS…", 23.52, G))], 100),
    ([L(("HAPPY", 24.56, Wh), ("BIRTHDAY,", 24.88, Wh)), L(("UNCLE!", 25.44, G))], 130),
    ([L(("WE", 26.36, Wh), ("LOVE", 26.64, G), ("YOU,", 26.96, Wh)), L(("DADDY", 27.12, G), ("DARA!", 27.44, G))], 120),
]
END_T = sum(s[2] for s in SEGS) + 0.25           # end card starts (just after "We love you, Daddy Dara!")
CHUNKS = []
for k, (lines, size) in enumerate(_C):
    a = lines[0][0][1] - 0.08
    b = _C[k + 1][0][0][0][1] - 0.08 if k + 1 < len(_C) else END_T
    CHUNKS.append((a, b, lines, size))
BURSTS = [3.0, 19.0, out_t(24.56), END_T + 0.4]  # confetti bursts
CUTS = [round(sum(s[2] for s in SEGS[:k + 1]), 2) for k in range(len(SEGS) - 1)]


# ---------- caption helper (word pop, auto-fit) ----------
def caption(c, lines, cy, size, t, path=F_BLACK, pop=0.14):
    f = font(path, size)
    widest = max(sum(f.getlength(w) for w, _, _ in ln) + f.getlength(" ") * (len(ln) - 1) for ln in lines)
    if widest > 960:
        size = int(size * 960 / widest); f = font(path, size)
    sp = f.getlength(" "); lh = size * 1.1
    y0 = cy - lh * (len(lines) - 1) / 2
    for li, ln in enumerate(lines):
        ws = [f.getlength(w) for w, _, _ in ln]
        x = W / 2 - (sum(ws) + sp * (len(ln) - 1)) / 2
        for (w, ta, col), ww in zip(ln, ws):
            p = prog(t, ta, pop)
            if p > 0:
                paste_sprite(c, cap_sprite(w, size, col, path), x + ww / 2, y0 + li * lh, 0.6 + 0.4 * back_out(p), ease_out(p * 1.7))
            x += ww + sp


# ---------- confetti ----------
RNG = np.random.default_rng(11)
CONF = []
for bt in BURSTS:
    for _ in range(140):
        CONF.append(dict(t0=bt, x=RNG.uniform(-60, W + 60), y=RNG.uniform(-500, -20), vy=RNG.uniform(260, 520),
                         sway=RNG.uniform(20, 70), ph=RNG.uniform(0, 6.3), spin=RNG.uniform(3, 9), w=RNG.uniform(10, 20),
                         h=RNG.uniform(5, 10), col=[GOLD, (255, 230, 150), (255, 255, 255), (240, 120, 150), (120, 200, 255)][RNG.integers(0, 5)]))

def confetti(c, t):
    d = ImageDraw.Draw(c)
    for p in CONF:
        dt = t - p["t0"]
        if dt < 0 or dt > 5:
            continue
        y = p["y"] + p["vy"] * dt
        if y > H + 30:
            continue
        x = p["x"] + p["sway"] * math.sin(p["ph"] + dt * 2.2)
        s = abs(math.cos(p["ph"] + dt * p["spin"]))
        w, h = p["w"], p["h"] * (0.25 + 0.75 * s)
        a = int(255 * clamp((5 - dt) / 1.0))
        ang = p["ph"] + dt * 1.5
        ca, sa = math.cos(ang), math.sin(ang)
        pts = [(x + ca * dx - sa * dy, y + sa * dx + ca * dy) for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
        d.polygon(pts, fill=p["col"] + (a,))


@lru_cache(None)
def wm():
    s, t = logo_s(80), logo_word(210)
    b = Image.new("RGBA", (s.width + t.width - 24, s.height), (0, 0, 0, 0))
    b.alpha_composite(s, (0, 0)); b.alpha_composite(t, (s.width - 24, (s.height - t.height) // 2))
    return b


def overlay(i):
    t = i / FPS
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dim = 0.0
    if t < 3.0:  # opening title while he looks away
        p = ease_out(prog(t, 0.2, 0.5)); q = 1 - ease_out(prog(t, 2.7, 0.3))
        paste_sprite(c, cap_sprite("HAPPY BIRTHDAY", 56, GOLD, F_XB), W / 2, 1180, 1, p * q)
        paste_sprite(c, cap_sprite("A MAN WORTH", 112, WHT), W / 2, 1320, 0.92 + 0.08 * p, ease_out(prog(t, 0.5, 0.4)) * q)
        paste_sprite(c, cap_sprite("CELEBRATING", 124, GOLD), W / 2, 1450, 0.92 + 0.08 * p, ease_out(prog(t, 0.9, 0.4)) * q)
    elif t < END_T:
        for a, b, lines, size in CHUNKS:
            if a - 0.05 <= t < b:
                caption(c, lines, 1460 if t < CUTS[-1] else 1270, size, t)
                break
    else:  # end card
        dim = 0.5 * ease_out(prog(t, END_T, 0.6))
        grow = 1 + 0.03 * prog(t, END_T, DUR - END_T)
        paste_sprite(c, cap_sprite("HAPPY BIRTHDAY, UNCLE", 62, GOLD, F_XB), W / 2, 1000, grow, ease_out(prog(t, END_T + 0.1, 0.5)))
        paste_sprite(c, cap_sprite("DADDY DARA", 150, WHT), W / 2, 1140, grow * (0.9 + 0.1 * ease_out(prog(t, END_T + 0.4, 0.5))),
                     ease_out(prog(t, END_T + 0.4, 0.5)))
        paste_sprite(c, cap_sprite("A man worth celebrating", 64, GOLD, F_ITAL), W / 2, 1275, grow, ease_out(prog(t, END_T + 1.0, 0.5)))
        paste_sprite(c, cap_sprite("We love you! From your nieces & nephews", 40, WHT, F_BOLD, 4), W / 2, 1390, grow, ease_out(prog(t, END_T + 1.6, 0.5)))
        q = ease_out(prog(t, END_T + 2.0, 0.6))
        paste_sprite(c, logo_s(120), W / 2, 1560, 1, q * 0.95)
        paste_sprite(c, logo_word(300), W / 2, 1650, 1, q * 0.95)
    confetti(c, t)
    if t < END_T:
        paste_sprite(c, wm(), W - 210, 150, 1, 0.55 * ease_out(prog(t, 0.3, 0.5)))
    flash = 0.0
    for ct in CUTS:
        if 0 <= t - ct < 0.12:
            flash = 1 - (t - ct) / 0.12
    return np.asarray(c).tobytes(), dim, flash


GRAD = None

def init():
    global GRAD
    y = np.linspace(0, 1, H)[:, None, None]
    GRAD = (1 - 0.40 * np.clip((y - 0.58) / 0.42, 0, 1)).astype(np.float32)


def composite(base, ov, dim, flash, t):
    f = base.astype(np.float32) * GRAD
    if dim: f *= 1 - dim
    if flash: f += flash * 45
    o = np.frombuffer(ov, np.uint8).reshape(H, W, 4).astype(np.float32)
    a = o[..., 3:4] / 255
    f = f * (1 - a) + o[..., :3] * a
    if t < 0.4: f *= t / 0.4
    if t > DUR - 0.5: f *= clamp((DUR - t) / 0.5)
    return np.clip(f, 0, 255).astype(np.uint8)


def build_base():
    args = ["ffmpeg", "-y", "-loglevel", "error"]; fc = []
    for i, (n, ss, d) in enumerate(SEGS):
        args += ["-i", A("assets", "clips", n)]
        f = (f"[{i}:v]fps=30,trim=start={ss}:duration={d},setpts=PTS-STARTPTS,scale=1080:1920:flags=lanczos,setsar=1,"
             f"eq=saturation=1.1:contrast=1.03,colorbalance=rm=0.03:gm=0.01:bm=-0.03,unsharp=5:5:0.6")
        if i == len(SEGS) - 1:
            f += f",tpad=stop_mode=clone:stop_duration={END_HOLD}"
        fc.append(f + f"[v{i}]")
    fc.append("".join(f"[v{i}]" for i in range(len(SEGS))) + f"concat=n={len(SEGS)}:v=1:a=0[o]")
    os.makedirs(A("build"), exist_ok=True)
    subprocess.run(args + ["-filter_complex", ";".join(fc), "-map", "[o]", "-c:v", "libx264", "-crf", "14", "-preset", "fast",
                           "-pix_fmt", "yuv420p", A("build", "base.mp4")], check=True)


def build_voice():
    parts = []; fc = []
    for k, (a, b, o) in enumerate(PIECES):
        fc.append(f"[0:a]aresample=48000,atrim=start={a}:end={b},asetpts=PTS-STARTPTS,adelay={int(o * 1000)}:all=1[p{k}]")
    fc.append("".join(f"[p{k}]" for k in range(len(PIECES))) + f"amix=inputs={len(PIECES)}:normalize=0,apad=whole_dur={DUR}[v]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", A("assets", "vo.mp3"), "-filter_complex", ";".join(fc), "-map", "[v]",
                    "-t", str(DUR), A("build", "voice.wav")], check=True)


def frames():
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", A("build", "base.mp4"), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n: return
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)


if __name__ == "__main__":
    cmd = sys.argv[1]
    init()
    if cmd == "base":
        build_base(); print("base", DUR)
    elif cmd == "audio":
        build_voice(); print("voice ok")
    elif cmd == "still":
        os.makedirs(A("stills"), exist_ok=True)
        for s in sys.argv[2:]:
            ts = float(s)
            png = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(ts), "-i", A("build", "base.mp4"), "-frames:v", "1",
                                  "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
            base = np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))
            ov, dim, fl = overlay(int(round(ts * FPS)))
            Image.fromarray(composite(base, ov, dim, fl, ts)).save(A("stills", f"t{ts:05.2f}.jpg"), quality=88)
    elif cmd == "render":
        n = int(round(DUR * FPS))
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                               "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", A("build", "picture.mp4")],
                              stdin=subprocess.PIPE)
        fr = frames(); base = None
        with Pool(4, initializer=init) as pool:
            for k, (ov, dim, fl) in enumerate(pool.imap(overlay, range(n), chunksize=6)):
                nb = next(fr, None)
                if nb is not None: base = nb
                ff.stdin.write(composite(base, ov, dim, fl, k / FPS).tobytes())
        ff.stdin.close(); ff.wait(); print("picture ok", n)
