"""Click covers for SheyG Scoop · Vex Diaries Ep 01 (1080x1920, text kept inside TikTok's 3:4 grid crop).

  python3 cover.py   -> output/cover_A_fire.jpg, output/cover_B_detective.jpg
"""
import io, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from render import paste_sprite, stamp_sprite, font, F_BLACK, F_MONO, YEL, RED, WHT  # noqa: E402
from render2 import cap_sprite, pill  # noqa: E402

W, H = 1080, 1920
BASE = os.path.join(HERE, "build", "base.mp4")


def frame(t):
    png = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", BASE, "-frames:v", "1", "-f", "image2pipe",
                          "-vcodec", "png", "-"], capture_output=True, check=True).stdout
    im = Image.open(io.BytesIO(png)).convert("RGB")
    im = ImageEnhance.Color(im).enhance(1.18)
    im = ImageEnhance.Contrast(im).enhance(1.08)
    return im.filter(ImageFilter.UnsharpMask(3, 60, 2))


def shade(im, top=0.0, bottom=0.62, start=0.58):
    a = np.asarray(im).astype(np.float32)
    y = np.linspace(0, 1, H)[:, None, None]
    k = 1 - bottom * np.clip((y - start) / (1 - start), 0, 1) - top * np.clip((0.2 - y) / 0.2, 0, 1)
    return Image.fromarray(np.clip(a * k, 0, 255).astype(np.uint8)).convert("RGBA")


def title(c, y, l1="WHO STOLE", l2="MY DATA?!"):
    paste_sprite(c, cap_sprite(l1, 150, WHT), W / 2, y, 1.0, 1.0)
    paste_sprite(c, cap_sprite(l2, 172, YEL), W / 2, y + 165, 1.0, 1.0)


def series(c, y=300):
    pill(c, "SHEYG SCOOP · VEX DIARIES EP 01", W / 2, y, 30, WHT, bg=(12, 10, 18, 190), path=F_MONO)


def badge(c, text, y, size=64, rot=-4, bg=(226, 36, 36), fg=(255, 255, 255)):
    f = font(F_BLACK, size); l, t, r, b = f.getbbox(text)
    w, h = r - l + 70, b - t + 44
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((24, 28, 24 + w, 28 + h), radius=18, fill=(0, 0, 0, 120))           # drop shadow
    d.rounded_rectangle((16, 16, 16 + w, 16 + h), radius=18, fill=bg + (255,), outline=(255, 255, 255, 255), width=5)
    d.text((16 + 35 - l, 16 + 22 - t), text, font=f, fill=fg)
    paste_sprite(c, im, W / 2, y, 1.0, 1.0, rot)


def cover_a():  # angry, fire background
    c = shade(frame(0.7))
    series(c)
    badge(c, "112GB FINISHED IN 10 DAYS", 440, 58, -4)
    title(c, 1390)
    c.convert("RGB").save(os.path.join(HERE, "output", "cover_A_fire.jpg"), quality=93)


def cover_b():  # detective with magnifying glass
    c = shade(frame(24.0))
    series(c)
    title(c, 1390)
    badge(c, "112GB GONE IN 10 DAYS", 440, 62, 4)
    c.convert("RGB").save(os.path.join(HERE, "output", "cover_B_detective.jpg"), quality=93)


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "output"), exist_ok=True)
    cover_a(); cover_b(); print("covers ok")
