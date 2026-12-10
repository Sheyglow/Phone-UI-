"""Vex Diaries, Episode 01: "Who Stole My Data?"  (SheyG Studio)

Renders a 1080x1920 / 30 fps vertical short synced to the ElevenLabs voiceover
(assets/vo_take2.mp3, word timings below). Usage:  python3 render.py [--still T ...]
"""
import math, random, subprocess, sys, os
from functools import lru_cache
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
A = lambda *p: os.path.join(HERE, *p)

W, H, FPS = 1080, 1920, 30
VO_LEN = 44.51
DUR = 48.0

BG = (13, 12, 18)
YEL = (255, 203, 5)
RED = (238, 56, 56)
WHT = (246, 243, 236)
GRY = (150, 147, 162)
GRN = (52, 211, 120)

FD = "/usr/share/fonts/opentype/inter/"
F_BLACK = FD + "InterDisplay-Black.otf"
F_XB = FD + "InterDisplay-ExtraBold.otf"
F_BOLD = FD + "Inter-Bold.otf"
F_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


@lru_cache(None)
def font(path, size):
    return ImageFont.truetype(path, size)


# ---------- easing ----------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def ease_out(x):
    x = clamp(x); return 1 - (1 - x) ** 3

def ease_io(x):
    x = clamp(x); return 3 * x * x - 2 * x * x * x

def back_out(x, s=2.2):
    x = clamp(x); x -= 1; return x * x * ((s + 1) * x + s) + 1

def prog(t, a, d):
    return clamp((t - a) / d) if d > 0 else float(t >= a)


# ---------- sprites ----------
@lru_cache(None)
def word_sprite(text, path, size, color, shadow=True):
    f = font(path, size)
    l, tp, r, b = f.getbbox(text)
    pad = 24
    w, h = r - l + pad * 2, b - tp + pad * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if shadow:
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((pad - l + 5, pad - tp + 7), text, font=f, fill=(0, 0, 0, 200))
        sh = sh.filter(ImageFilter.GaussianBlur(6))
        im.alpha_composite(sh)
    d.text((pad - l, pad - tp), text, font=f, fill=color)
    return im, pad, (-l, -tp)


def paste_sprite(canvas, spr, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if alpha <= 0.003:
        return
    im = spr
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if rot:
        im = im.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < 1:
        a = im.getchannel("A").point(lambda v: int(v * alpha))
        im = im.copy(); im.putalpha(a)
    canvas.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def words_block(canvas, lines, cy, size, t, path=F_BLACK, gap=1.12, pop=0.16, align_cx=W / 2):
    """lines: list of lines; each line a list of (word, t_appear, color)."""
    f = font(path, size)
    space = f.getlength(" ")
    lh = size * gap
    y0 = cy - lh * (len(lines) - 1) / 2
    for li, line in enumerate(lines):
        widths = [f.getlength(w) for w, _, _ in line]
        total = sum(widths) + space * (len(line) - 1)
        x = align_cx - total / 2
        y = y0 + li * lh
        for (w, ta, col), ww in zip(line, widths):
            p = prog(t, ta, pop)
            if p > 0:
                spr, pad, _ = word_sprite(w, path, size, col)
                sc = 0.55 + 0.45 * back_out(p)
                paste_sprite(canvas, spr, x + ww / 2, y, sc, ease_out(p * 1.6))
            x += ww + space


def text_center(canvas, text, cx, cy, size, color, path=F_BLACK, alpha=1.0, scale=1.0, rot=0.0):
    spr, _, _ = word_sprite(text, path, size, color)
    paste_sprite(canvas, spr, cx, cy, scale, alpha, rot)


@lru_cache(None)
def stamp_sprite(text, size, color):
    f = font(F_BLACK, size)
    l, tp, r, b = f.getbbox(text)
    padx, pady, bw = 34, 22, 9
    w, h = r - l + padx * 2, b - tp + pady * 2
    im = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, 10 + w, 10 + h), radius=16, outline=color, width=bw)
    d.text((10 + padx - l, 10 + pady - tp), text, font=f, fill=color)
    # grunge: knock out random specks so it reads as an ink stamp
    rng = random.Random(hash(text) & 0xffff)
    a = np.array(im)
    for _ in range(int(w * h / 900)):
        x, y = rng.randrange(im.width), rng.randrange(im.height)
        r0 = rng.choice((1, 2, 2, 3))
        a[max(0, y - r0):y + r0, max(0, x - r0):x + r0, 3] = (a[max(0, y - r0):y + r0, max(0, x - r0):x + r0, 3] * 0.25).astype(np.uint8)
    return Image.fromarray(a)


def stamp(canvas, text, cx, cy, size, color, t, ta, rot=-7):
    p = prog(t, ta, 0.18)
    if p <= 0:
        return
    sc = 1.0 + 1.4 * (1 - ease_out(p))
    paste_sprite(canvas, stamp_sprite(text, size, color), cx, cy, sc, ease_out(p * 1.5) * 0.95, rot)


def tag(canvas, text, x, y, color=YEL, size=30, alpha=1.0):
    spr, pad, (ox, oy) = word_sprite(text, F_MONO, size, color, shadow=False)
    paste_sprite(canvas, spr, x + spr.width / 2 - pad, y, 1.0, alpha)


def ellipse_draw(canvas, box, p, color=RED, width=9):
    """Hand-drawn ellipse that draws on over p in [0,1]."""
    if p <= 0:
        return
    x0, y0, x1, y1 = box
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    n = 90
    end = 1.12 * ease_out(p)
    pts = []
    for i in range(n + 1):
        u = end * i / n
        ang = -2.3 + u * 2 * math.pi
        wob = 1 + 0.045 * math.sin(u * 9.0) + 0.05 * u
        pts.append((cx + rx * wob * math.cos(ang), cy + ry * wob * math.sin(ang)))
    d = ImageDraw.Draw(canvas)
    d.line(pts, fill=color + (255,), width=width, joint="curve")


# ---------- background, grain, vignette ----------
def make_bg():
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(-1, 1, W)[None, :]
    glow = np.exp(-((x * 0.9) ** 2 + ((y - 0.38) * 2.0) ** 2))
    base = np.array(BG, float)[None, None, :] + glow[..., None] * np.array([26, 18, 34])[None, None, :]
    # faint grid, like an investigation board
    g = np.zeros((H, W))
    g[::90, :] = 1; g[:, ::90] = 1
    base += g[..., None] * 7
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")

BG_IMG = None
VIG = None
GRAIN = None

def init_globals():
    global BG_IMG, VIG, GRAIN
    BG_IMG = make_bg()
    y = np.linspace(-1, 1, H)[:, None]; x = np.linspace(-1, 1, W)[None, :]
    VIG = (1 - 0.55 * np.clip((x ** 2 * 0.8 + y ** 2 * 0.55) - 0.15, 0, 1))[..., None].astype(np.float32)
    rng = np.random.default_rng(7)
    GRAIN = [rng.normal(0, 9, (H // 2, W // 2)).astype(np.float32).repeat(2, 0).repeat(2, 1)[..., None] for _ in range(6)]


# ---------- source images ----------
SMS_RUNS = [(150, 330), (516, 696), (759, 939), (1125, 1305), (1491, 1671), (1857, 2037), (2223, 2403)]
SMS_X = (96, 978)
GB = [11.65, 7.49, 11.99, 8.83, 15.22, 10.69, 11.88]
BUB_T = [5.154, 6.00, 6.80, 7.68, 8.307, 9.36, 10.16]

@lru_cache(None)
def sms_bubbles():
    src = Image.open(A("assets", "sms.jpg")).convert("RGBA")
    out = []
    for y0, y1 in SMS_RUNS:
        b = src.crop((SMS_X[0], y0 - 4, SMS_X[1], y1 + 4))
        # round the crop so the black page edge doesn't show
        m = Image.new("L", b.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((6, 4, b.width - 6, b.height - 4), radius=80, fill=255)
        b.putalpha(m)
        out.append(b)
    return out

@lru_cache(None)
def monitor_img():
    return Image.open(A("assets", "monitor.jpg")).convert("RGBA")


def person_icon(d, cx, cy, s, color):
    d.ellipse((cx - s * 0.32, cy - s * 0.95, cx + s * 0.32, cy - s * 0.31), fill=color)
    d.rounded_rectangle((cx - s * 0.55, cy - s * 0.22, cx + s * 0.55, cy + s * 0.62), radius=int(s * 0.45), fill=color)


# ---------- scenes ----------
def shake(t, hits, amp=22, dur=0.35):
    dx = dy = 0.0
    for h in hits:
        if 0 <= t - h < dur:
            k = (1 - (t - h) / dur) ** 2 * amp
            dx += k * math.sin((t - h) * 95)
            dy += k * math.cos((t - h) * 77)
    return dx, dy


def scene_hook(c, t):
    tag(c, "CASE FILE #001", 120, 470, RED, 40, ease_out(prog(t, 0.0, 0.2)))
    words_block(c, [[("WHO", 0.08, WHT), ("STOLE", 0.32, WHT)],
                    [("MY", 0.64, WHT), ("DATA?", 0.88, YEL)]], 900, 160, t)
    p = prog(t, 0.95, 0.3)
    ImageDraw.Draw(c).rectangle((180, 1110, 180 + 720 * ease_out(p), 1122), fill=RED + (255,))


def scene_total(c, t):
    p = ease_out(prog(t, 1.84, 1.25))
    val = 77.75 * p
    tag(c, "TOTAL DATA USED", 120, 560, GRY, 38, ease_out(prog(t, 1.8, 0.2)))
    text_center(c, f"{val:.2f}", W / 2 - 70, 860, 300, WHT, scale=1 + 0.06 * (1 - p))
    text_center(c, "GB", W / 2 + 395, 905, 140, YEL, alpha=ease_out(prog(t, 2.56, 0.15)))
    stamp(c, "IN 7 DAYS", W / 2, 1210, 120, RED, t, 3.68, rot=-6)


def scene_sms(c, t):
    bubbles = sms_bubbles()
    tag(c, "EVIDENCE A  ·  DATA USAGE SMS", 90, 190, YEL, 34)
    n_in = sum(1 for bt in BUB_T if t >= bt)
    total = sum(GB[:n_in])
    text_center(c, f"RUNNING TOTAL  {total:.2f} GB", W / 2, 262, 50, RED if n_in >= 5 else WHT, path=F_XB)
    sc = 0.86
    bh = int(bubbles[0].height * sc)
    gap = 14
    y = 330
    for i, (b, bt) in enumerate(zip(bubbles, BUB_T)):
        p = prog(t, bt, 0.28)
        if p > 0:
            spr = b.resize((int(b.width * sc), bh), Image.BICUBIC)
            active = i == n_in - 1
            if not active:
                a = spr.getchannel("A").point(lambda v: int(v * 0.5)); spr.putalpha(a)
            x = 46 + (1 - ease_out(p)) * 900
            dx, dy = shake(t, [BUB_T[4]], 26) if i == 4 else (0, 0)
            c.alpha_composite(spr, (int(x + dx), int(y + dy)))
            if active:
                ImageDraw.Draw(c).rounded_rectangle((x + dx + 2, y + dy, x + dx + spr.width - 2, y + dy + bh),
                                                    radius=74, outline=(RED if i == 4 else YEL) + (255,), width=6)
            if i == 4:
                # circle "15.22GB" (crop coords ~ x 30..345, y 64..128)
                bx, by = x + dx, y + dy
                ellipse_draw(c, (bx + 2 * sc, by + 60 * sc, bx + 350 * sc, by + 142 * sc), prog(t, 8.45, 0.35))
            # GB label on the right of each bubble
            gb = f"{GB[i]:.2f}GB"
            col = RED if GB[i] > 12 else YEL
            text_center(c, gb, W - 138, y + bh / 2, 44, col, path=F_XB, alpha=ease_out(prog(t, bt + 0.12, 0.2)))
        y += bh + gap


def scene_wey(c, t):
    words_block(c, [[("DATA", 10.96, WHT), ("WEY", 11.2, WHT), ("I", 11.36, WHT)],
                    [("JUST", 11.52, WHT), ("BUY", 11.68, WHT)],
                    [("LAST", 11.92, YEL), ("WEEK", 12.16, YEL)],
                    [("KEH!", 12.4, RED)]], 920, 150, t)


def scene_bawo(c, t):
    dx, dy = shake(t, [13.19, 13.89], 30)
    words_block(c, [[("BAWO?", 13.19, YEL)]], 760 + dy, 230, t, align_cx=W / 2 + dx)
    words_block(c, [[("KILODE?!", 13.893, RED)]], 1060 - dy, 215, t, align_cx=W / 2 - dx)


# monitor card zoom
MON_FULL = (0, 0, 1419, 1221)
MON_CARD = (690, 640, 1360, 1220)
CLAUDE_BOX = (760, 925, 1080, 1035)

def lerp_box(a, b, u):
    return tuple(a[i] + (b[i] - a[i]) * u for i in range(4))

def scene_monitor(c, t):
    tag(c, "EVIDENCE B  ·  DATA MONITOR", 90, 190, YEL, 34)
    u = ease_io(prog(t, 17.3, 1.9))
    box = lerp_box(MON_FULL, MON_CARD, u)
    src = monitor_img()
    dw = 980
    aspect = (box[3] - box[1]) / (box[2] - box[0])
    dh = int(dw * aspect)
    view = src.crop(tuple(int(v) for v in box)).resize((dw, dh), Image.BICUBIC)
    m = Image.new("L", view.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, dw - 1, dh - 1), radius=36, fill=255)
    view.putalpha(m)
    x0, y0 = (W - dw) // 2, int(260 + (1 - u) * 160)
    dx, dy = shake(t, [19.49], 20)
    x0 += int(dx); y0 += int(dy)
    c.alpha_composite(view, (x0, y0))
    ImageDraw.Draw(c).rounded_rectangle((x0, y0, x0 + dw, y0 + dh), radius=36, outline=(60, 58, 70, 255), width=3)
    k = dw / (box[2] - box[0])
    cb = CLAUDE_BOX
    ellipse_draw(c, (x0 + (cb[0] - box[0]) * k, y0 + (cb[1] - box[1]) * k,
                     x0 + (cb[2] - box[0]) * k, y0 + (cb[3] - box[1]) * k), prog(t, 19.55, 0.35), RED, 11)
    stamp(c, "SUSPECT FOUND", W / 2, y0 + dh + 150, 92, RED, t, 19.6, rot=-5)
    p = prog(t, 20.16, 0.2)
    if p > 0:
        text_center(c, "24%", W / 2 - 150, y0 + dh + 360, 210, YEL, scale=0.6 + 0.4 * back_out(p), alpha=ease_out(p * 1.5))
        text_center(c, "OF ALL", W / 2 + 285, y0 + dh + 320, 58, WHT, path=F_XB, alpha=ease_out(prog(t, 20.6, 0.2)))
        text_center(c, "MY DATA", W / 2 + 285, y0 + dh + 392, 58, WHT, path=F_XB, alpha=ease_out(prog(t, 20.8, 0.2)))
    if t < 19.4:
        words_block(c, [[("SO", 15.04, WHT), ("I", 15.52, WHT), ("OPENED", 15.68, WHT), ("MY", 16.0, WHT)],
                        [("DATA", 16.24, YEL), ("MONITOR.", 16.64, YEL)]] if t < 17.4 else
                       [[("BIGGEST", 17.44, WHT), ("DATA", 18.0, WHT), ("USER…", 18.32, RED)]],
                    1560, 84, t)


def scene_team(c, t):
    words_block(c, [[("THEN", 22.0, GRY), ("I", 22.56, GRY), ("REMEMBERED…", 22.72, GRY)]], 420, 70, t, path=F_XB)
    d = ImageDraw.Draw(c)
    # one account in the middle
    p_acc = ease_out(prog(t, 25.12, 0.3))
    ax, ay = W / 2, 1080
    if p_acc > 0:
        d.rounded_rectangle((ax - 230, ay - 80, ax + 230, ay + 80), radius=28, fill=(30, 28, 38, int(255 * p_acc)),
                            outline=YEL + (int(255 * p_acc),), width=6)
        text_center(c, "1 ACCOUNT", ax, ay, 66, YEL, alpha=p_acc)
    xs = [W / 2 - 330, W / 2, W / 2 + 330]
    for i, px in enumerate(xs):
        p = prog(t, 23.92 + i * 0.16, 0.25)
        if p > 0:
            if p_acc > 0:
                d.line((px, 800, px + (ax - px) * p_acc * 0.85, 800 + (ay - 80 - 800) * p_acc), fill=GRY + (200,), width=5)
            lay = Image.new("RGBA", (260, 260), (0, 0, 0, 0))
            person_icon(ImageDraw.Draw(lay), 130, 150, 150, WHT if i else YEL)
            paste_sprite(c, lay, px, 700, 0.5 + 0.5 * back_out(p), ease_out(p * 1.5))
    words_block(c, [[("MY", 23.76, WHT), ("STUDIO", 23.92, WHT), ("TEAM…", 24.4, WHT)],
                    [("SHARES", 25.12, RED), ("MY", 25.32, RED), ("ACCOUNT.", 25.44, RED)]], 1420, 92, t)


SESS_T = [26.84, 27.04, 27.30, 27.52, 27.84, 28.16]

def folder_panel(c, t, top, blink_from=None):
    d = ImageDraw.Draw(c)
    x0, x1 = 150, W - 150
    rows = len(SESS_T)
    rh = 96
    bottom = top + 130 + rows * rh + 20
    d.rounded_rectangle((x0, top, x1, bottom), radius=34, fill=(24, 23, 31, 255), outline=(62, 60, 74, 255), width=3)
    # folder glyph + header
    fx, fy = x0 + 50, top + 52
    d.rounded_rectangle((fx, fy - 18, fx + 54, fy + 22), radius=6, outline=GRY + (255,), width=5)
    d.rectangle((fx, fy - 26, fx + 22, fy - 16), fill=GRY + (255,))
    d.line((fx + 8, fy - 22, fx + 48, fy + 18), fill=RED + (255,), width=6)
    tag(c, '"NO FOLDER"', fx + 80, fy, WHT, 44)
    for i, st in enumerate(SESS_T):
        p = prog(t, st, 0.22)
        if p <= 0:
            continue
        ry = top + 130 + i * rh
        off = (1 - ease_out(p)) * 60
        a = int(255 * ease_out(p))
        d.rounded_rectangle((x0 + 30, ry + off, x1 - 30, ry + rh - 16 + off), radius=20, fill=(36, 34, 46, a))
        d.rounded_rectangle((x0 + 70, ry + 30 + off, x0 + 70 + [420, 360, 470, 300, 400, 340][i], ry + 50 + off),
                            radius=10, fill=(90, 88, 104, a))
        on = 1.0
        if blink_from is not None and t >= blink_from:
            on = 0.35 + 0.65 * (0.5 + 0.5 * math.sin((t - blink_from) * 9 + i * 1.7))
        gx, gy = x1 - 85, ry + 40 + off
        r = 17
        glow = int(110 * on * a / 255)
        d.ellipse((gx - r * 2, gy - r * 2, gx + r * 2, gy + r * 2), fill=GRN + (glow // 3,))
        d.ellipse((gx - r, gy - r, gx + r, gy + r), fill=tuple(int(v * (0.3 + 0.7 * on)) for v in GRN) + (a,))
    return bottom


def scene_nofolder(c, t):
    words_block(c, [[("RUNNING", 26.84, WHT), ("SESSIONS", 27.04, WHT)],
                    [("UNDER", 27.52, WHT), ('"NO', 27.84, YEL), ('FOLDER"', 28.16, YEL)]], 420, 92, t)
    folder_panel(c, t, 640)


def scene_blink(c, t):
    folder_panel(c, t, 330, blink_from=29.12)
    words_block(c, [[("EVERY", 29.12, WHT), ("SESSION,", 29.44, WHT)],
                    [("A", 30.16, WHT), ("LITTLE", 30.24, WHT), ("GREEN", 30.56, GRN), ("LIGHT", 30.92, GRN)],
                    [("BLINKING", 31.16, WHT), ("ON", 31.52, WHT), ("MY", 31.68, WHT), ("SIDE…", 31.84, WHT)]],
                1390, 82, t)


def scene_tap(c, t):
    d = ImageDraw.Draw(c)
    # data "tank" draining
    x0, x1, y0, y1 = 300, W - 300, 330, 1060
    level = 1 - ease_io(prog(t, 33.2, 2.5))
    d.rounded_rectangle((x0, y0, x1, y1), radius=40, outline=WHT + (255,), width=8)
    d.rounded_rectangle((W / 2 - 70, y0 - 34, W / 2 + 70, y0 + 4), radius=10, fill=WHT + (255,))
    inner = (x0 + 22, y0 + 22, x1 - 22, y1 - 22)
    top = inner[3] - (inner[3] - inner[1]) * level
    if level > 0.003:
        col = YEL if level > 0.3 else RED
        d.rounded_rectangle((inner[0], top, inner[2], inner[3]), radius=24, fill=col + (255,))
        # wobbling surface
        pts = [(x, top + 7 * math.sin(x / 40 + t * 9)) for x in range(int(inner[0]), int(inner[2]) + 1, 12)]
        d.polygon(pts + [(inner[2], top + 14), (inner[0], top + 14)], fill=col + (255,))
    text_center(c, f"{int(round(level * 100))}%", W / 2, (y0 + y1) / 2, 150, BG if level > 0.55 else WHT)
    # tap: drops falling out of the bottom
    if t > 33.2:
        for k in range(14):
            ph = ((t - 33.2) * 1.9 + k / 14) % 1.0
            if t - 33.2 < k / 14 / 1.9:
                continue
            yy = y1 + 10 + ph * 330
            xx = W / 2 + math.sin(k * 3.1) * 18
            s = 16 * (1 - ph * 0.4)
            d.ellipse((xx - s, yy - s * 1.3, xx + s, yy + s), fill=(YEL if level > 0.3 else RED) + (int(255 * (1 - ph)),))
    words_block(c, [[("WHILE", 33.36, WHT), ("MY", 33.52, WHT), ("DATA", 33.68, WHT)],
                    [("WAS", 34.0, WHT), ("RUNNING", 34.24, WHT)],
                    [("LIKE", 34.56, YEL), ("TAP", 34.8, YEL), ("WATER.", 35.24, YEL)]], 1520, 96, t)


def scene_comp(c, t):
    dx, dy = shake(t, [37.44], 24)
    words_block(c, [[("STUDIO", 36.16, WHT), ("TEAM,", 36.32, WHT)],
                    [("I", 36.92, WHT), ("NEED", 37.2, WHT)]], 640, 120, t)
    words_block(c, [[("COMPENSATION.", 37.44, RED)]], 930 + dy, 112, t, align_cx=W / 2 + dx)
    stamp(c, "UNA GO EXPLAIN!", W / 2, 1270, 96, YEL, t, 38.52, rot=-6)


def scene_reflect(c, t):
    words_block(c, [[("ME,", 40.44, GRY)],
                    [("I'M", 40.92, WHT), ("GOING", 41.12, WHT), ("TO", 41.28, WHT)],
                    [("SIT", 41.44, WHT), ("DOWN…", 41.68, WHT)],
                    [("AND", 42.36, GRY), ("REFLECT", 42.48, GRY)],
                    [("ON", 42.96, GRY), ("MY", 43.12, GRY), ("LIFE.", 43.4, YEL)]], 940, 112, t, path=F_XB, pop=0.3)


def scene_end(c, t):
    p = ease_out(prog(t, 44.55, 0.5))
    text_center(c, "VEX DIARIES", W / 2, 780, 150, YEL, alpha=p, scale=0.9 + 0.1 * p)
    text_center(c, "EPISODE 01  ·  WHO STOLE MY DATA?", W / 2, 920, 44, WHT, path=F_XB, alpha=ease_out(prog(t, 44.9, 0.4)))
    d = ImageDraw.Draw(c)
    q = ease_out(prog(t, 45.3, 0.5))
    if q > 0:
        d.line((W / 2 - 200 * q, 1060, W / 2 + 200 * q, 1060), fill=GRY + (255,), width=3)
        text_center(c, "SheyG Studio", W / 2, 1170, 86, WHT, path=F_BLACK, alpha=q)
        text_center(c, "Comment your own data story below", W / 2, 1300, 40, GRY, path=F_BOLD, alpha=ease_out(prog(t, 45.8, 0.4)))


SCENES = [
    (0.00, 1.78, scene_hook),
    (1.78, 4.85, scene_total),
    (4.85, 10.90, scene_sms),
    (10.90, 13.10, scene_wey),
    (13.10, 15.00, scene_bawo),
    (15.00, 21.95, scene_monitor),
    (21.95, 26.26, scene_team),
    (26.26, 29.08, scene_nofolder),
    (29.08, 32.84, scene_blink),
    (32.84, 35.80, scene_tap),
    (35.80, 39.70, scene_comp),
    (39.70, 44.50, scene_reflect),
    (44.50, DUR + 1, scene_end),
]
CUTS = [s[0] for s in SCENES[1:]]


def render_frame(i):
    t = i / FPS
    c = BG_IMG.copy()
    for a, b, fn in SCENES:
        if a <= t < b:
            fn(c, t)
            break
    if 1.78 <= t < 44.5:
        tag(c, "VEX DIARIES · EP 01", 70, 92, GRY, 26, 0.85)
        # little REC-style dot
        if int(t * 2) % 2 == 0:
            ImageDraw.Draw(c).ellipse((W - 104, 80, W - 80, 104), fill=RED + (255,))
    arr = np.asarray(c.convert("RGB")).astype(np.float32)
    # cut punch: brief flash on each scene change
    for ct in CUTS:
        if 0 <= t - ct < 0.1:
            arr = arr + (1 - (t - ct) / 0.1) * 55
    if t >= 39.7 and t < 44.5:  # reflect: dim and colder
        g = arr.mean(2, keepdims=True); arr = arr * 0.45 + g * 0.45
    if t > DUR - 0.6:
        arr *= clamp((DUR - t) / 0.6)
    arr = arr * VIG + GRAIN[i % len(GRAIN)]
    return np.clip(arr, 0, 255).astype(np.uint8).tobytes()


def main():
    init_globals()
    if len(sys.argv) > 2 and sys.argv[1] == "--still":
        os.makedirs(A("stills"), exist_ok=True)
        for s in sys.argv[2:]:
            ts = float(s)
            Image.frombytes("RGB", (W, H), render_frame(int(round(ts * FPS)))).save(A("stills", f"t{ts:05.2f}.jpg"), quality=88)
        return
    n = int(DUR * FPS)
    out = A("build", "picture.mp4")
    os.makedirs(A("build"), exist_ok=True)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                           "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    with Pool(4, initializer=init_globals) as pool:
        for k, buf in enumerate(pool.imap(render_frame, range(n), chunksize=8)):
            ff.stdin.write(buf)
            if k % 150 == 0:
                print(f"frame {k}/{n}", flush=True)
    ff.stdin.close(); ff.wait()
    print("OK", out)


if __name__ == "__main__":
    main()
