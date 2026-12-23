"""Render the app icon (a flash card carrying あ, stamped with a vermilion seal) to PNGs.

Usage:  python -X utf8 -I scripts/make_icons.py [path/to/ZenMaruGothic-Black.ttf]
The font defaults to Yu Gothic Bold on Windows if no path is given (Zen Maru Gothic Black matches the design;
download it from the google/fonts repo, ofl/zenmarugothic).
Writes icons/icon-192.png, icon-512.png, icon-maskable-512.png, apple-touch-icon.png, favicon-32.png.
Requires: Pillow.
"""
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "icons")
FONT = sys.argv[1] if len(sys.argv) > 1 else "C:/Windows/Fonts/YuGothB.ttc"
S = 2048 / 1024  # work at 2x the 1024 design grid, then downsample


def lerp(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient(size, c1=(0xE4, 0x54, 0x3B), c2=(0xB9, 0x2E, 0x1B)):
    g = Image.new("RGB", (size, size))
    px = g.load()
    for y in range(size):
        for x in range(size):
            px[x, y] = lerp(c1, c2, (x + y) / (2 * (size - 1)))
    return g


def master(rounded=True, content_scale=1.0):
    n = int(1024 * S)
    tile = gradient(n).convert("RGBA")
    # soft sun glow behind the cards (composited: drawing RGBA onto RGBA would replace, not blend)
    glow = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([(512 - 400) * S, (512 - 400) * S, (512 + 400) * S, (512 + 400) * S], fill=(255, 255, 255, 18))
    tile.alpha_composite(glow)

    def layer(draw_fn, angle):
        im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        draw_fn(ImageDraw.Draw(im, "RGBA"))
        return im.rotate(angle, center=(512 * S, 520 * S), resample=Image.BICUBIC)

    # back card (rotated clockwise 9 deg), translucent white
    back = layer(lambda dr: dr.rounded_rectangle([268 * S, 196 * S, 756 * S, 828 * S], radius=74 * S, fill=(255, 255, 255, 87)), -9)

    def front_draw(dr):
        dr.rounded_rectangle([268 * S, 196 * S, 756 * S, 828 * S], radius=74 * S, fill=(0xFB, 0xF7, 0xF0, 255))
        f = ImageFont.truetype(FONT, int(430 * S))
        dr.text((512 * S, 624 * S), "あ", font=f, fill=(0x1C, 0x1B, 0x22, 255), anchor="ms")
        dr.rounded_rectangle([590 * S, 262 * S, 666 * S, 338 * S], radius=16 * S, fill=(0xCF, 0x3B, 0x25, 255))
        dr.rounded_rectangle([612 * S, 284 * S, 644 * S, 316 * S], radius=6 * S, outline=(0xFB, 0xF7, 0xF0, 255), width=int(7 * S))
        dr.rounded_rectangle([396 * S, 722 * S, 628 * S, 736 * S], radius=7 * S, fill=(0xCF, 0x3B, 0x25, 255))

    front = layer(front_draw, 5)
    shadow = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    shadow.putalpha(front.getchannel("A").point(lambda a: int(a * 0.4)))
    shadow = shadow.filter(ImageFilter.GaussianBlur(24 * S))
    sh_col = Image.new("RGBA", (n, n), (90, 14, 0, 0)); sh_col.putalpha(shadow.getchannel("A"))
    content = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    content.alpha_composite(back)
    content.alpha_composite(sh_col, (0, int(22 * S)))
    content.alpha_composite(front)
    if content_scale != 1.0:
        k = int(n * content_scale)
        content = content.resize((k, k), Image.LANCZOS)
        framed = Image.new("RGBA", (n, n), (0, 0, 0, 0)); framed.paste(content, ((n - k) // 2, (n - k) // 2))
        content = framed
    tile.alpha_composite(content)
    if rounded:
        mask = Image.new("L", (n, n), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, n - 1, n - 1], radius=232 * S, fill=255)
        tile.putalpha(mask)
    return tile


def save(img, name, px):
    os.makedirs(OUT, exist_ok=True)
    img.resize((px, px), Image.LANCZOS).save(os.path.join(OUT, name), optimize=True)
    print("wrote", name, px)


if __name__ == "__main__":
    std = master(rounded=True)
    save(std, "icon-512.png", 512)
    save(std, "icon-192.png", 192)
    save(std, "favicon-32.png", 32)
    save(master(rounded=False, content_scale=0.92), "apple-touch-icon.png", 180)
    save(master(rounded=False, content_scale=0.74), "icon-maskable-512.png", 512)
