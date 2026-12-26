#!/usr/bin/env python3
"""The signs of numbers.json -> see-through pictures in signs/. No Blender needed. Run it again after changing a text.

    python3 TOOLS/run.py make_signs.py

look "country" = white italic capitals, no edge, a short soft shadow | look "number" = yellow with a dark edge
icon "anchor" or "pin" = our own white drawing to the left of the text. All sizes in px of the 1080x1920 frame."""
import json
import math
import os
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from _common import font, rgb

K = 4                                        # drawn 4 times bigger, then reduced: clean edges
CAPITAL = .711                               # height of a Roboto capital divided by the font size


def anchor(size):
    """white anchor, 'size' px high"""
    im = Image.new("L", (size, size), 0)
    d, s = ImageDraw.Draw(im), size / 100
    d.ellipse([39 * s, 2 * s, 61 * s, 24 * s], outline=255, width=round(7 * s))
    d.line([50 * s, 22 * s, 50 * s, 92 * s], fill=255, width=round(9 * s))
    d.line([30 * s, 37 * s, 70 * s, 37 * s], fill=255, width=round(8 * s))
    d.arc([12 * s, 18 * s, 88 * s, 95 * s], 20, 160, fill=255, width=round(10 * s))
    for x, side in ((14, -1), (86, 1)):
        d.polygon([(x * s + side * q * s, y * s) for q, y in ((-14, 70), (6, 52), (10, 78))], fill=255)
    return im


def pin(size):
    im = Image.new("L", (size, size), 0)
    d, s = ImageDraw.Draw(im), size / 100
    d.ellipse([20 * s, 2 * s, 80 * s, 62 * s], fill=255)
    d.polygon([(25 * s, 48 * s), (75 * s, 48 * s), (50 * s, 98 * s)], fill=255)
    d.ellipse([39 * s, 21 * s, 61 * s, 43 * s], fill=0)
    return im


ICONS = dict(anchor=anchor, pin=pin)


def sign(q, N):
    country = q.get("look", "number") == "country"
    n = "label" if country else "number"
    cap, turn, edge = q.get("capital", N[n + "_capital"]), q.get("turn", N[n + "_turn"]), N[n + "_edge"]
    size = round(cap / CAPITAL * K)
    f = font("Roboto-Italic-Variable.ttf" if country else "Roboto-Variable.ttf", size, 800)
    gap, text = N[n + "_spacing"] * size, q.get("text", "")
    lines = text.split("|")
    wide = max(sum(f.getlength(c) + gap for c in s) - gap for s in lines) if text else 0
    icon = ICONS[q["icon"]](round(cap * 1.9 * K)) if q.get("icon") else None
    left = (icon.width + 12 * K) if icon else 0
    M, row = round((cap + 30) * K), cap * 1.5 * K
    w, h = int(left + wide + 2 * M), int(max(row * len(lines), icon.height if icon else 0) + 2 * M)
    ink, big, mark = (Image.new("L", (w, h), 0) for _ in range(3))
    for i, s in enumerate(lines):
        x = M + left + (wide - sum(f.getlength(c) + gap for c in s) + gap) / 2
        y = h / 2 + cap * K / 2 + (i - (len(lines) - 1) / 2) * row
        for c in s:
            ImageDraw.Draw(ink).text((x, y), c, font=f, fill=255, anchor="ls")
            ImageDraw.Draw(big).text((x, y), c, font=f, fill=255, anchor="ls", stroke_width=round(edge * K))
            x += f.getlength(c) + gap
    if icon:
        mark.paste(icon, (M, (h - icon.height) // 2))
        big = ImageChops.lighter(big, mark.filter(ImageFilter.MaxFilter(2 * round(2.5 * K) + 1)))
    small = lambda m: m.rotate(turn, Image.BICUBIC, expand=True).resize([math.ceil(v / K) for v in m.rotate(turn, expand=True).size], Image.LANCZOS)
    ink, big, mark = small(ink), small(big), small(mark)

    def flat(m, color, opacity=1.):
        o = Image.new("RGBA", m.size, rgb(color) + (0,))
        o.putalpha(m.point(lambda v: int(v * opacity)))
        return o
    dx, dy, soft, op = N[n + "_shadow"]
    out = flat(ImageChops.offset(big, dx, dy).filter(ImageFilter.GaussianBlur(soft)), "#0C0D18", op)
    if edge or icon:
        out = Image.alpha_composite(out, flat(big, N[n + "_edge_color"]))
    out = Image.alpha_composite(out, flat(ink, N[n + "_color"]))
    return Image.alpha_composite(out, flat(mark, "#FFFFFF"))


def check(q, text, N):
    """the two mistakes that nobody sees until the video is out: letters the font does not have, and numbers of another place"""
    f = font("Roboto-Variable.ttf", 60)
    draws = lambda c: f.getmask(c).getbbox() and bytes(f.getmask(c))
    lost = sorted({c for c in text if c not in "| " and draws(c) == draws("\uffff")})
    if lost:
        print(f"WARN: the font has no letter for {' '.join(lost)}: the sign '{q['id']}' would show empty boxes. Write it with Latin, Greek or Cyrillic letters")
    codes = {c.upper() for k in "ab" for c in N["place_" + k]["countries"]}
    if codes != {"GBR", "FRA"} and text in ("~21 mi", "~220 ft"):
        return print(f"WARN: the sign '{q['id']}' still says {text}, a number of the Strait of Dover. Write the number of YOUR place, with its source, or take the sign out")
    m = re.search(r"(\d[\d,]*(?:\.\d+)?)\s*(mi|miles|km)\b", text)
    if m and q.get("at") == "crossing" and os.path.exists("map/map.json"):
        said = float(m[1].replace(",", "")) * (1 if m[2] == "km" else 1.609344)
        km = json.load(open("map/map.json", encoding="utf-8"))["km"]
        if abs(said / km - 1) > .15:
            print(f"WARN: the sign '{q['id']}' says {text}, but the line on the map is {km:.0f} km = {km / 1.609344:.0f} mi. Check the source, or where the line starts and ends")


def main():
    N = {k: v["value"] for k, v in json.load(open("numbers.json", encoding="utf-8")).items() if isinstance(v, dict)}
    os.makedirs("signs", exist_ok=True)
    sizes = {}
    for q in N["signs"]:
        q = dict(q)
        if q.get("text") in ("place_a", "place_b"):
            q["text"] = N[q["text"]]["label"]
        if not q.get("text", "").strip() and not q.get("icon"):
            sys.exit(f"the sign '{q['id']}' has no text. Write its 'text' (for a country, the 'label' of the place), or take the sign out of 'signs'")
        check(q, q.get("text", ""), N)
        im = sign(q, N)
        im.save(f"signs/{q['id']}.png")
        x0, y0, x1, y1 = im.getchannel("A").point(lambda v: 255 * (v > 200)).getbbox()
        sizes[q["id"]] = [x1 - x0, y1 - y0]                    # the letters, without shadow: scene.py keeps them inside the frame
        print(f"signs/{q['id']}.png  {im.width}x{im.height}  {q.get('text', '')}")
    json.dump(sizes, open("signs/sizes.json", "w"))


if __name__ == "__main__":
    main()
