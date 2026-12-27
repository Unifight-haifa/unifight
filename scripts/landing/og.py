#!/usr/bin/env python3
"""Renders the 1200x630 share images public/og/<lang>.jpg from content/site.json.

Run by hand after changing the club name, hero headline or eyebrow; needs Pillow with libraqm (Hebrew shaping).
"""
import json, re, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, features

R = Path(__file__).resolve().parents[2]
PUB = R / "public"
C = {**json.loads((R / "content/site.json").read_text()), **{p.stem: json.loads(p.read_text()) for p in sorted((R / "content/site").glob("*.json"))}}
BG = "img-night/groundwork.jpg"
GF = "https://github.com/google/fonts/raw/main/ofl/"
# Unbounded has no Hebrew glyphs, so Hebrew is set in Rubik 900 like the site
FONTS = {"Unbounded": "unbounded/Unbounded%5Bwght%5D.ttf", "Rubik": "rubik/Rubik%5Bwght%5D.ttf"}
CACHE = Path.home() / ".cache/unifight"
W, H, PAD = 1200, 630, 64
INK, BONE, YELLOW, BLUE = (10, 10, 12), (246, 244, 238), (255, 225, 74), (47, 85, 255)
MAX_BYTES = 600_000  # WhatsApp drops previews above this

assert features.check("raqm"), "Pillow needs libraqm to shape Hebrew"
CACHE.mkdir(parents=True, exist_ok=True)
for name, path in FONTS.items():
    if not (CACHE / f"{name}.ttf").exists():
        urllib.request.urlretrieve(GF + path, CACHE / f"{name}.ttf")


def font(name, size, weight):
    f = ImageFont.truetype(str(CACHE / f"{name}.ttf"), size)
    f.set_variation_by_axes([weight])
    return f


def wrap(draw, text, f, width, kw):
    lines = [""]
    for w in text.split():
        cand = f"{lines[-1]} {w}".strip()
        if lines[-1] and draw.textlength(cand, font=f, **kw) > width:
            lines.append(w)
        else:
            lines[-1] = cand
    return lines


def snapshot():
    """The whole photo (never cropped) in a tilted bone frame over a blue offset."""
    ph = Image.open(PUB / BG).convert("RGB")
    ph.thumbnail((500, 460), Image.LANCZOS)
    card = Image.new("RGBA", (ph.width + 14, ph.height + 14), BONE)
    card.paste(ph, (7, 7))
    out = Image.new("RGBA", (card.width + 16, card.height + 16))
    out.paste(BLUE, (16, 16, out.width, out.height))
    out.paste(card, (0, 0))
    return out


def render(lang):
    rtl = lang == "he"
    kw = {"direction": "rtl", "language": "he"} if rtl else {"language": lang}
    disp = "Rubik" if rtl else "Unbounded"
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    start = W - PAD if rtl else PAD
    anchor = "r" if rtl else "l"

    ph = snapshot().rotate(2 if rtl else -2, Image.BICUBIC, expand=True)
    px = PAD - 16 if rtl else W - PAD - ph.width + 16
    im.paste(ph, (px, (H - ph.height) // 2), ph)
    column = W - 3 * PAD - ph.width + 16

    logo = Image.open(PUB / C["images"]["logo"]["src"]).convert("RGBA")
    logo.thumbnail((88, 88), Image.LANCZOS)  # downscale only: the source is 256px
    lx = start - logo.width if rtl else start
    im.paste(logo, (lx, PAD), logo)
    nx = lx - 20 if rtl else lx + logo.width + 20
    d.text((nx, PAD + logo.height // 2), C["club"]["name"][lang], font=font(disp, 28, 800), fill=BONE, anchor=anchor + "m", **kw)

    # one sentence per line; shrink until the longest word fits the column
    sentences = re.split(r"(?<=\.)\s+", C["hero"]["headline"][lang])
    words = C["hero"]["headline"][lang].upper().split()
    size = 64
    while max(d.textlength(w, font=font(disp, size, 900), **kw) for w in words) > column:
        size -= 2
    hf = font(disp, size, 900)
    lines = [(ln, i == len(sentences) - 1) for i, s in enumerate(sentences) for ln in wrap(d, s.upper(), hf, column, kw)]
    step = round(size * 1.18)
    y = H - PAD - step * len(lines)

    sf = font("Rubik", 24, 800)
    eyebrow = C["hero"]["eyebrow"][lang].upper()
    tw = d.textlength(eyebrow, font=sf, **kw)
    x0 = start - tw - 32 if rtl else start
    d.rounded_rectangle((x0, y - 76, x0 + tw + 32, y - 28), radius=10, fill=YELLOW)
    d.text((x0 + 16 + (tw if rtl else 0), y - 52), eyebrow, font=sf, fill=INK, anchor=anchor + "m", **kw)

    for ln, last in lines:
        d.text((start, y), ln, font=hf, fill=YELLOW if last else BONE, anchor=anchor + "t", **kw)
        y += step

    out = PUB / f"og/{lang}.jpg"
    out.parent.mkdir(exist_ok=True)
    im.save(out, quality=88, optimize=True, progressive=True)
    assert out.stat().st_size < MAX_BYTES, out
    print(out.relative_to(R), out.stat().st_size, "bytes")


for lang in ("he", "ru", "en"):
    render(lang)
