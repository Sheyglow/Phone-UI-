"""Vex Diaries Ep 01 v2: the Google Flow clips (build/base.mp4) with synced captions and the
real evidence (SMS + data monitor) laid over them. Timings follow assets/vo_v2.mp3.
Usage: python3 render2.py            -> build/picture_v2.mp4
       python3 render2.py --still 1.0 12.6 ...   -> stills_v2/
"""
import math, os, subprocess, sys
from functools import lru_cache
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from render import (font, paste_sprite, stamp, ellipse_draw, sms_bubbles, monitor_img, prog, ease_out,
                    ease_io, back_out, clamp, F_BLACK, F_XB, F_BOLD, F_MONO, YEL, RED, WHT, GRY, GRN)

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
BASE = os.path.join(HERE, "build", "base.mp4")
DUR = 60.0                  # exactly one minute; output length (voiceover gets a 1.2 s pause after "gone in ten days")
EXH_IN, EXH_OUT = 7.62, 10.60  # the data-exhausted shot is held ~3 s
HOLD = 1.2                    # everything after the shot plays 1.2 s later than in the voiceover


def vo_time(t):
    """Output time -> voiceover time (None while the exhausted shot holds)."""
    if t < EXH_IN: return t
    if t < EXH_OUT: return None
    return t - HOLD
XMAS = (60, 210, 110)


# ---------- caption sprites: white with heavy black outline ----------
@lru_cache(None)
def cap_sprite(text, size, color, path=F_BLACK, stroke=None):
    f = font(path, size)
    sw = stroke if stroke is not None else max(6, size // 9)
    l, t, r, b = f.getbbox(text, stroke_width=sw)
    pad = 30
    w, h = r - l + pad * 2, b - t + pad * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((pad - l + 6, pad - t + 9), text, font=f, fill=(0, 0, 0, 170), stroke_width=sw, stroke_fill=(0, 0, 0, 170))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    ImageDraw.Draw(im).text((pad - l, pad - t), text, font=f, fill=color, stroke_width=sw, stroke_fill=(10, 8, 14))
    return im


def caption(c, lines, cy, size, t, pop=0.14, path=F_BLACK, cx=W / 2, gap=1.1):
    f = font(path, size)
    widest = max(sum(f.getlength(w) for w, _, _ in ln) + f.getlength(" ") * (len(ln) - 1) for ln in lines)
    if widest > 960:  # auto-fit so no line runs off screen
        size = int(size * 960 / widest); f = font(path, size)
    space = f.getlength(" ")
    lh = size * gap
    y0 = cy - lh * (len(lines) - 1) / 2
    for li, line in enumerate(lines):
        ws = [f.getlength(w) for w, _, _ in line]
        x = cx - (sum(ws) + space * (len(line) - 1)) / 2
        for (w, ta, col), ww in zip(line, ws):
            p = prog(t, ta, pop)
            if p > 0:
                paste_sprite(c, cap_sprite(w, size, col, path), x + ww / 2, y0 + li * lh, 0.6 + 0.4 * back_out(p), ease_out(p * 1.7))
            x += ww + space


def pill(c, text, cx, cy, size, fg, bg=(12, 10, 18, 215), path=F_XB, alpha=1.0, padx=28, pady=14):
    if alpha <= 0:
        return
    f = font(path, size)
    l, t, r, b = f.getbbox(text)
    w, h = r - l + padx * 2, b - t + pady * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=h // 2, fill=bg)
    d.text((padx - l, pady - t), text, font=f, fill=fg)
    paste_sprite(c, im, cx, cy, 1.0, alpha)


TAG = "SHEYG SCOOP · VEX DIARIES EP 01"


def series_tag(c):
    f = font(F_MONO, 26); l, _, r, _ = f.getbbox(TAG)
    pill(c, TAG, 46 + (r - l + 56) / 2, 110, 26, WHT, bg=(12, 10, 18, 160), path=F_MONO)


def card(c, box, alpha=1.0, fill=(14, 12, 20), a=225, outline=(255, 255, 255, 40)):
    d = ImageDraw.Draw(c)
    d.rounded_rectangle(box, radius=34, fill=fill + (int(a * alpha),), outline=outline[:3] + (int(outline[3] * alpha),), width=3)


def shake(t, hits, amp=18, dur=0.35):
    dx = dy = 0.0
    for h in hits:
        if 0 <= t - h < dur:
            k = (1 - (t - h) / dur) ** 2 * amp
            dx += k * math.sin((t - h) * 95); dy += k * math.cos((t - h) * 77)
    return dx, dy


# ---------- scenes (times are the voiceover's) ----------
def s_hook(c, t):
    caption(c, [[("WHO", 0.08, WHT), ("STOLE", 0.32, WHT)], [("MY", 0.64, WHT), ("DATA?", 1.08, YEL)]], 1420, 150, t)


LEDGER = [(2.84, "112GB", "BOUGHT · LAST WEEK MONDAY", WHT),
          (5.36, "−15GB", "SHARED", GRY),
          (6.40, "97GB", "FOR ME", YEL)]

def s_ledger(c, t):
    a = ease_out(prog(t, 1.76, 0.25)) * (1 - ease_out(prog(t, 7.62, 0.2)))
    x0, x1, y0 = 90, W - 90, 1010
    if a > 0:
        card(c, (x0, y0, x1, y0 + 470), a)
    for i, (ta, big, small, col) in enumerate(LEDGER):
        p = prog(t, ta, 0.22) * a
        if p <= 0:
            continue
        y = y0 + 80 + i * 135
        spr = cap_sprite(big, 84, col, F_BLACK, 0)
        paste_sprite(c, spr, x0 + 40 + spr.width / 2, y - 6, 0.7 + 0.3 * back_out(p), ease_out(p * 1.6))
        lab = cap_sprite(small, 30, col if col != WHT else GRY, F_XB, 0)
        paste_sprite(c, lab, x1 - 40 - lab.width / 2, y, 1.0, ease_out(p * 1.6))
        if i == 1:
            ImageDraw.Draw(c).line((x0 + 50, y + 66, x1 - 50, y + 66), fill=(255, 255, 255, int(70 * p)), width=3)


def s_exhausted(c, t):
    """Its own full-screen shot: the 'data bundle exhausted' message."""
    c.alpha_composite(exhausted_bg())
    p = prog(t, 7.62, 0.25)
    push = 1.0 + 0.06 * prog(t, 7.62, 2.98)
    dx, dy = shake(t, [7.62], 20)
    paste_sprite(c, exhausted_card(), W / 2 + dx, 860 + dy, (0.75 + 0.25 * back_out(p)) * push, 1.0, -1.5)
    stamp(c, "GONE IN 10 DAYS", W / 2, 1420, 104, RED, t, 8.36, rot=-6)


@lru_cache(None)
def exhausted_bg():
    im = Image.open(os.path.join(HERE, "assets", "exhausted.png")).convert("RGB")
    k = H / im.height
    im = im.resize((int(im.width * k), H), Image.BICUBIC)
    x = (im.width - W) // 2
    im = im.crop((x, 0, x + W, H)).filter(ImageFilter.GaussianBlur(40))
    im = Image.eval(im, lambda v: int(v * 0.55))
    return im.convert("RGBA")


@lru_cache(None)
def exhausted_card():
    im = Image.open(os.path.join(HERE, "assets", "exhausted.png")).convert("RGB")
    w = 940
    im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 80, 2))
    b = 10
    out = Image.new("RGBA", (im.width + b * 2, im.height + b * 2), (0, 0, 0, 0))
    m = Image.new("L", out.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, out.width - 1, out.height - 1), radius=40, fill=255)
    frame = Image.new("RGBA", out.size, YEL + (255,))
    out.paste(frame, (0, 0), m)
    m2 = Image.new("L", im.size, 0)
    ImageDraw.Draw(m2).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=32, fill=255)
    out.paste(im, (b, b), m2)
    return out


GB = [11.65, 7.49, 11.99, 8.83, 15.22, 10.69, 11.88]
BUB_T = [9.44, 10.40, 11.12, 11.92, 12.547, 13.68, 14.40]

def s_sms(c, t):
    bubbles = sms_bubbles()
    n_in = sum(1 for bt in BUB_T if t >= bt)
    total = sum(GB[:n_in])
    pill(c, f"DAILY DATA SMS  ·  TOTAL {total:.2f} GB", W / 2, 905, 40, RED if n_in >= 5 else YEL)
    sc = 0.80
    bh = int(bubbles[0].height * sc); gap = 16; step = bh + gap
    # newest bubble at the bottom slot; older ones scroll up and fade out
    base_y = 1530
    for i in range(n_in):
        p = prog(t, BUB_T[i], 0.25)
        age = (n_in - 1 - i) + (1 - ease_out(prog(t, BUB_T[n_in - 1], 0.25)))  # 0 for newest (after slide)
        if i == n_in - 1:
            age = 0
        y = base_y - (n_in - 1 - i) * step + (1 - ease_out(prog(t, BUB_T[n_in - 1], 0.25))) * step * (i != n_in - 1)
        if y < 960:
            continue
        fade = clamp((y - 960) / 140)
        spr = bubbles[i].resize((int(bubbles[i].width * sc), bh), Image.BICUBIC)
        if i != n_in - 1 or fade < 1:
            a = spr.getchannel("A").point(lambda v, k=(0.6 if i != n_in - 1 else 1) * fade: int(v * k)); spr.putalpha(a)
        x = 40 + (1 - ease_out(p)) * 900
        dx, dy = shake(t, [BUB_T[4]], 22) if i == 4 else (0, 0)
        c.alpha_composite(spr, (int(x + dx), int(y - bh / 2 + dy)))
        if i == n_in - 1:
            ImageDraw.Draw(c).rounded_rectangle((x + dx + 2, y - bh / 2 + dy, x + dx + spr.width - 2, y + bh / 2 + dy),
                                                radius=64, outline=(RED if i == 4 else YEL) + (255,), width=6)
        if i == 4:
            bx, by = x + dx, y - bh / 2 + dy
            ellipse_draw(c, (bx + 2 * sc, by + 60 * sc, bx + 350 * sc, by + 142 * sc), prog(t, 12.7, 0.35))
        col = RED if GB[i] > 12 else YEL
        paste_sprite(c, cap_sprite(f"{GB[i]:.2f}GB", 50, col, F_BLACK), W - 130 + dx, y + dy,
                     0.7 + 0.3 * back_out(prog(t, BUB_T[i] + 0.1, 0.2)), fade * ease_out(prog(t, BUB_T[i] + 0.1, 0.2)))


def s_wey(c, t):
    if t < 17.36:
        caption(c, [[("DATA", 15.28, WHT), ("WEY", 15.6, WHT), ("I", 15.787, WHT), ("BUY", 15.92, WHT)],
                    [("LAST", 16.12, YEL), ("WEEK", 16.32, YEL), ("MONDAY", 16.56, YEL)], [("KEH!", 16.8, RED)]], 1400, 104, t)
    elif t < 19.72:
        caption(c, [[("DATA", 17.44, WHT), ("WEY", 17.72, WHT), ("I", 17.813, WHT), ("DEY", 17.88, WHT), ("MANAGE", 18.12, WHT)],
                    [("MAKE", 18.32, WHT), ("E", 18.56, WHT), ("REACH", 18.72, WHT)], [("CHRISTMAS!", 18.88, XMAS)]], 1400, 100, t)
    elif t < 22.22:
        caption(c, [[("FOR", 19.817, WHT), ("THIS", 19.92, WHT)], [("ECONOMY?!", 20.08, YEL)],
                    [("NA", 21.013, WHT), ("SO", 21.12, WHT), ("E", 21.28, WHT), ("DEY", 21.4, WHT), ("WASTE.", 21.6, RED)]], 1400, 104, t)
    else:
        dx, dy = shake(t, [22.24, 22.853], 26)
        caption(c, [[("BAWO?", 22.24, YEL)]], 1330 + dy, 190, t, cx=W / 2 + dx)
        caption(c, [[("KILODE?!", 22.853, RED)]], 1560 - dy, 175, t, cx=W / 2 - dx)


def s_detective(c, t):
    caption(c, [[("SO", 24.0, WHT), ("I", 24.48, WHT), ("OPENED", 24.8, WHT), ("MY", 25.04, WHT)],
                [("DATA", 25.28, YEL), ("MONITOR.", 25.68, YEL)]], 1450, 104, t)


MON_FULL = (0, 0, 1419, 1221)
MON_CARD = (690, 640, 1360, 1220)
CLAUDE_BOX = (760, 925, 1080, 1035)

def s_monitor(c, t):
    pill(c, "EVIDENCE  ·  DATA MONITOR", W / 2, 200, 38, YEL)
    u = ease_io(prog(t, 26.48, 1.6))
    box = tuple(MON_FULL[i] + (MON_CARD[i] - MON_FULL[i]) * u for i in range(4))
    dw = 960
    dh = int(dw * (box[3] - box[1]) / (box[2] - box[0]))
    view = monitor_img().crop(tuple(int(v) for v in box)).resize((dw, dh), Image.BICUBIC)
    m = Image.new("L", view.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, dw - 1, dh - 1), radius=36, fill=255)
    view.putalpha(m)
    dx, dy = shake(t, [28.37], 18)
    x0, y0 = int((W - dw) / 2 + dx), int(290 + (1 - u) * 120 + dy)
    p_in = ease_out(prog(t, 26.4, 0.25))
    paste_sprite(c, view, x0 + dw / 2, y0 + dh / 2 + (1 - p_in) * 200, 1.0, p_in)
    k = dw / (box[2] - box[0]); cb = CLAUDE_BOX
    ellipse_draw(c, (x0 + (cb[0] - box[0]) * k, y0 + (cb[1] - box[1]) * k,
                     x0 + (cb[2] - box[0]) * k, y0 + (cb[3] - box[1]) * k), prog(t, 28.4, 0.35), RED, 11)
    stamp(c, "BIGGEST DATA USER", W / 2, y0 + dh + 120, 80, RED, t, 28.45, rot=-5)
    p = prog(t, 29.04, 0.2)
    if p > 0:
        paste_sprite(c, cap_sprite("24%", 220, YEL), W / 2 - 150, y0 + dh + 360, 0.6 + 0.4 * back_out(p), ease_out(p * 1.5))
        caption(c, [[("OF", 29.76, WHT), ("MY", 29.76, WHT)], [("TOTAL", 29.9, WHT)]], y0 + dh + 360, 62, t, path=F_BLACK, cx=W / 2 + 255)
    if t < 28.3:
        caption(c, [[("BIGGEST", 26.48, WHT), ("DATA", 26.88, WHT), ("USER…", 27.2, RED)]], 1560, 92, t)


SESS_T = [35.72, 35.92, 36.16, 36.40]

def folder_panel(c, t, top, blink_from=None):
    d = ImageDraw.Draw(c)
    x0, x1 = 110, W - 110
    rh = 84
    p0 = ease_out(prog(t, 35.4, 0.3))
    if p0 <= 0:
        return
    bottom = top + 120 + len(SESS_T) * rh + 10
    d.rounded_rectangle((x0, top, x1, bottom), radius=34, fill=(18, 17, 25, int(235 * p0)), outline=(90, 88, 104, int(255 * p0)), width=3)
    fx, fy = x0 + 50, top + 58
    d.rounded_rectangle((fx, fy - 18, fx + 54, fy + 22), radius=6, outline=GRY + (255,), width=5)
    d.rectangle((fx, fy - 26, fx + 22, fy - 16), fill=GRY + (255,))
    d.line((fx + 8, fy - 22, fx + 48, fy + 18), fill=RED + (255,), width=6)
    f = font(F_MONO, 42)
    d.text((fx + 80, fy - 26), '"NO FOLDER"', font=f, fill=WHT + (int(255 * p0),))
    for i, st in enumerate(SESS_T):
        p = prog(t, st, 0.22)
        if p <= 0:
            continue
        ry = top + 120 + i * rh
        off = (1 - ease_out(p)) * 50; a = int(255 * ease_out(p))
        d.rounded_rectangle((x0 + 28, ry + off, x1 - 28, ry + rh - 14 + off), radius=20, fill=(38, 36, 48, a))
        d.text((x0 + 64, ry + 18 + off), f"Session {i + 1}", font=font(F_BOLD, 36), fill=(200, 198, 210, a))
        on = 1.0
        if blink_from is not None and t >= blink_from:
            on = 0.25 + 0.75 * (0.5 + 0.5 * math.sin((t - blink_from) * 9 + i * 1.7))
        gx, gy, r = x1 - 85, ry + 35 + off, 16
        d.ellipse((gx - r * 2.2, gy - r * 2.2, gx + r * 2.2, gy + r * 2.2), fill=GRN + (int(90 * on * a / 255),))
        d.ellipse((gx - r, gy - r, gx + r, gy + r), fill=tuple(int(v * (0.3 + 0.7 * on)) for v in GRN) + (a,))


def s_team(c, t):
    if t < 32.5:
        caption(c, [[("THEN", 30.88, WHT), ("I", 31.44, WHT), ("REMEMBERED…", 31.76, WHT)]], 1450, 92, t)
    elif t < 35.14:
        caption(c, [[("MY", 32.64, WHT), ("STUDIO", 32.8, WHT), ("TEAM…", 33.28, WHT)],
                    [("SHARES", 34.0, RED), ("MY", 34.24, RED), ("ACCOUNT.", 34.56, RED)]], 1450, 104, t)
    else:
        folder_panel(c, t, 1240)
        caption(c, [[("RUNNING", 35.72, WHT), ("SESSIONS", 35.92, WHT), ("UNDER", 36.4, WHT)],
                    [('"NO', 36.72, YEL), ('FOLDER"', 37.04, YEL)]], 900, 80, t)


def s_blink(c, t):
    folder_panel(c, t, 1240, blink_from=38.0)
    if t < 39.5:
        caption(c, [[("EVERY", 38.0, WHT), ("SESSION,", 38.32, WHT)]], 940, 86, t)
    else:
        caption(c, [[("A", 39.04, WHT), ("LITTLE", 39.2, WHT), ("GREEN", 39.52, GRN), ("LIGHT", 39.76, GRN)],
                    [("BLINKING", 40.04, WHT), ("ON", 40.4, WHT), ("MY", 40.56, WHT), ("SIDE…", 40.88, WHT)]], 900, 78, t)


def s_tap(c, t):
    caption(c, [[("WHILE", 42.16, WHT), ("MY", 42.32, WHT), ("DATA", 42.64, WHT)], [("WAS", 42.88, WHT), ("RUNNING", 43.12, WHT)]], 1300, 96, t)
    caption(c, [[("LIKE", 43.48, YEL), ("TAP", 43.72, YEL), ("WATER.", 43.92, YEL)]], 1530, 120, t)


def s_comp(c, t):
    dx, dy = shake(t, [46.16], 20)
    caption(c, [[("STUDIO", 44.976, WHT), ("TEAM,", 45.12, WHT)], [("I", 45.72, WHT), ("NEED", 45.92, WHT)]], 1260, 100, t)
    caption(c, [[("COMPENSATION.", 46.16, RED)]], 1470 + dy, 110, t, cx=W / 2 + dx)
    stamp(c, "UNA GO EXPLAIN!", W / 2, 1660, 92, YEL, t, 47.2, rot=-6)


def s_reflect(c, t):
    if t < 53.2:
        caption(c, [[("ME,", 49.48, WHT), ("I'M", 49.96, WHT), ("GOING", 50.08, WHT), ("TO", 50.28, WHT)],
                    [("SIT", 50.4, WHT), ("DOWN…", 50.64, WHT)],
                    [("AND", 51.32, WHT), ("REFLECT", 51.44, WHT), ("ON", 51.92, WHT), ("MY", 52.08, WHT), ("LIFE.", 52.36, YEL)]],
                1450, 92, t, path=F_BLACK, pop=0.25)
    else:
        grow = 1.0 + 0.04 * prog(t, 53.3, 5.5)  # slow push while the card holds
        p = ease_out(prog(t, 53.3, 0.6))
        paste_sprite(c, cap_sprite("SHEYG SCOOP", 128, WHT), W / 2, 930, (0.9 + 0.1 * p) * grow, p)
        r = ease_out(prog(t, 53.8, 0.5))
        pill(c, "VEX DIARIES · EP 01", W / 2, 1060, 50, (20, 16, 10), bg=YEL + (255,), path=F_BLACK, alpha=r)
        paste_sprite(c, cap_sprite("WHO STOLE MY DATA?", 50, WHT, F_XB), W / 2, 1160, grow, ease_out(prog(t, 54.3, 0.5)))
        q = ease_out(prog(t, 55.0, 0.6))
        paste_sprite(c, logo_s(200), W / 2, 1370, grow * (0.85 + 0.15 * q), q)
        paste_sprite(c, logo_word(500), W / 2, 1520, grow, q)
        paste_sprite(c, cap_sprite("Has your data ever vanished like this? Comment below", 34, GRY, F_BOLD, 4), W / 2, 1600, grow,
                     ease_out(prog(t, 56.0, 0.5)))


SCENES = [(0.0, 1.74, s_hook), (1.74, 7.62, s_ledger), (9.40, 15.24, s_sms), (15.24, 23.80, s_wey),
          (23.80, 26.40, s_detective), (26.40, 30.80, s_monitor), (30.80, 37.96, s_team),
          (37.96, 41.90, s_blink), (41.90, 44.60, s_tap), (44.60, 48.68, s_comp), (48.68, 99, s_reflect)]
CUTS = [3.01, 9.40, 15.90, 23.80, 26.40, 30.80, 32.32, 38.08, 41.90, 44.60, 47.12, 48.68]
HITS = [12.547, 22.24, 22.853, 28.37, 46.16]

# bottom gradient so captions read on bright frames
GRAD = None

def init():
    global GRAD
    y = np.linspace(0, 1, H)[:, None, None]
    GRAD = (1 - 0.42 * np.clip((y - 0.55) / 0.45, 0, 1)).astype(np.float32)


# ---------- SheyG Studio watermark ----------
def _shadowed(im, blur=10, k=0.75):
    pad = blur * 3
    out = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    a = im.getchannel("A").point(lambda v: min(255, int(v * 1.6 * k)))
    sh.paste(Image.new("RGBA", im.size, (0, 0, 0, 255)), (pad, pad), a)
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    out.alpha_composite(im, (pad, pad))
    return out

@lru_cache(None)
def logo_s(h):
    im = Image.open(os.path.join(HERE, "assets", "sheyg_s.png")).convert("RGBA")
    return _shadowed(im.resize((int(im.width * h / im.height), h), Image.LANCZOS), max(4, h // 18))

@lru_cache(None)
def logo_word(w):
    im = Image.open(os.path.join(HERE, "assets", "sheyg_wordmark.png")).convert("RGBA")
    return _shadowed(im.resize((w, int(im.height * w / im.width)), Image.LANCZOS), 5)

@lru_cache(None)
def wm_block():
    s, t = logo_s(104), logo_word(280)
    b = Image.new("RGBA", (s.width + t.width - 30, s.height), (0, 0, 0, 0))
    b.alpha_composite(s, (0, 0)); b.alpha_composite(t, (s.width - 30, (s.height - t.height) // 2))
    return b

# moves corner every 10 s so it can't be cropped or blurred out in one place
WM_POS = [(W - 240, 225), (240, 700), (240, 225), (240, 700), (W - 240, 225), (240, 700)]

def watermark(c, to, opacity=0.72):
    k = int(to // 10); local = to - k * 10
    fade = clamp(local / 0.4) * clamp((10 - local) / 0.4) if to > 0.5 else 1.0
    x, y = WM_POS[k % len(WM_POS)]
    paste_sprite(c, wm_block(), x, y, 1.0, opacity * fade)


def overlay(i):
    to = i / FPS
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    t = vo_time(to)
    if t is None:  # held exhausted shot, timed in output seconds
        s_exhausted(c, to)
        watermark(c, to)
        series_tag(c)
        dx, dy = shake(to, [EXH_IN], 16, 0.3)
        flash = max(0, 1 - (to - EXH_IN) / 0.1) if to - EXH_IN < 0.1 else 0
        return np.asarray(c).tobytes(), dx, dy, flash, 0.0
    for a, b, fn in SCENES:
        if a <= t < b:
            fn(c, t); break
    if t < 53.2:
        watermark(c, to)
    if 1.74 <= t < 53.2:
        series_tag(c)
    dx, dy = shake(t, HITS, 16, 0.3)
    flash = max([1 - (t - ct) / 0.1 for ct in CUTS if 0 <= t - ct < 0.1] + [0])
    dim = 0.0
    if 26.4 <= t < 30.8: dim = 0.0  # backdrop already blurred/darkened
    if t >= 53.2: dim = 0.55 * ease_out(prog(t, 53.2, 0.6))
    return np.asarray(c).tobytes(), dx, dy, flash, dim


def composite(base, ov, dx, dy, flash, dim, t):
    f = base.astype(np.float32)
    if dx or dy:
        f = np.roll(f, (int(dy), int(dx)), axis=(0, 1))
    f *= GRAD
    if dim: f *= (1 - dim)
    if flash: f += flash * 60
    o = np.frombuffer(ov, np.uint8).reshape(H, W, 4).astype(np.float32)
    a = o[..., 3:4] / 255.0
    f = f * (1 - a) + o[..., :3] * a
    if t > DUR - 0.5: f *= clamp((DUR - t) / 0.5)
    return np.clip(f, 0, 255).astype(np.uint8)


def read_frames(start=0):
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", BASE, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)


def main():
    init()
    if len(sys.argv) > 2 and sys.argv[1] == "--still":
        os.makedirs(os.path.join(HERE, "stills_v2"), exist_ok=True)
        for s in sys.argv[2:]:
            ts = float(s); i = int(round(ts * FPS)); tb = vo_time(ts) or 7.0
            png = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(tb), "-i", BASE, "-frames:v", "1",
                                  "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
            import io
            base = np.asarray(Image.open(io.BytesIO(png)).convert("RGB"))
            ov, dx, dy, fl, dim = overlay(i)
            Image.fromarray(composite(base, ov, dx, dy, fl, dim, ts)).save(os.path.join(HERE, "stills_v2", f"t{ts:05.2f}.jpg"), quality=88)
        return
    n = int(round(DUR * FPS))
    out = os.path.join(HERE, "build", "picture_v2.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    frames = read_frames(); cur = -1; base = None
    with Pool(4, initializer=init) as pool:
        for k, (ov, dx, dy, fl, dim) in enumerate(pool.imap(overlay, range(n), chunksize=6)):
            tv = vo_time(k / FPS)
            want = int(round(tv * FPS)) if tv is not None else cur  # hidden during the hold
            while cur < want or base is None:
                nxt = next(frames, None)
                if nxt is None: break
                base = nxt; cur += 1
            ff.stdin.write(composite(base, ov, dx, dy, fl, dim, k / FPS).tobytes())
            if k % 200 == 0: print("frame", k, "/", n, flush=True)
    ff.stdin.close(); ff.wait()
    print("OK", out)


if __name__ == "__main__":
    main()
