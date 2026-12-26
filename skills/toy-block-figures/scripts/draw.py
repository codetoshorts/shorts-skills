"""Draws the flat pictures with Pillow, without Blender:

  python3 TOOLS/run.py draw.py                                 cards/face_*.png, cards/sign_*.png, cards/faces_NAME.png (all his faces in one picture)
                                                               and caption_style.json (for captions.py --style caption_style.json)
  python3 TOOLS/run.py draw.py --caption renders/still_1.png   puts the caption of numbers.json on a still, to judge the whole picture

The expressions are in faces.json; the sizes of eyes, mouth and line, in numbers.json. Per person, in numbers.json > characters > face_extras:
  "moustache": "#3A2822"   "glasses": "#26283C"   "lashes": true   "freckles": "#BE6046"   "eye_scale": 0.9   "brow_line": 1.8 """
import json
import math
import os
import sys

from _common import H, W, fit, font, keep_old, rgb
from PIL import Image, ImageChops, ImageDraw

from look import FACE_SHARE, SIGN_SHARE, Look, read, safe

S = 1536                                                  # drawn at this size, saved at half: smooth lines
WHITE = (255, 255, 255, 255)


def dots(d, points, w, color, thin_ends=False):
    """a line of ink made of round dots: no broken corners. thin_ends = like a brush"""
    n = len(points) - 1
    for i, (a, b) in enumerate(zip(points, points[1:])):
        k = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 2.5))
        for q in range(k + 1):
            v = (i + q / k) / n
            r = w / 2 * (.42 + .58 * math.sin(math.pi * v) ** .6 if thin_ends else 1.)
            x, y = a[0] + (b[0] - a[0]) * q / k, a[1] + (b[1] - a[1]) * q / k
            d.ellipse((x - r, y - r, x + r, y + r), fill=color)


def curve(a, b, c, n=40):
    return [tuple((1 - t) ** 2 * p + 2 * (1 - t) * t * q + t * t * r for p, q, r in zip(a, b, c)) for t in (i / n for i in range(n + 1))]


def shape(draw):
    m = Image.new("L", (S, S), 0)
    draw(ImageDraw.Draw(m))
    return m


def face(look, extras, e, shut=False):
    """one expression. Unit: the width of the head = u pixels of the drawing"""
    n = look.n
    u = S / FACE_SHARE
    k = extras.get("eye_scale", 1.)
    ink, line = rgb(n("ink_color")) + (255,), n("face_line") * u
    rx, ry = (n("eye_width") * u * k - line) / 2, (n("eye_height") * u * k - line) / 2
    tall = u * look.head_h / (2 * look.head_r)
    cy, my = S / 2 + (n("eye_row") - .5) * tall, S / 2 + (n("mouth_row") - .5) * tall
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lid, low, sq = e.get("lids", 0.), e.get("low", 0.), e.get("squeeze", 0)
    for s, i in ((-1, 0), (1, 1)):
        cx = S / 2 + s * n("eye_distance") * u / 2
        y0, y1 = cy - ry + lid * 2 * ry, cy + ry - low * 2 * ry
        if extras.get("glasses"):
            d.ellipse((cx - rx * 1.35, cy - rx * 1.30, cx + rx * 1.35, cy + rx * 1.35), outline=rgb(extras["glasses"]) + (255,),
                    width=round(line * .85))
        if sq:                                             # shut tight: > <
            dots(d, [(cx + s * rx * .75, cy - ry * .5), (cx - s * rx * .6, cy + ry * .05), (cx + s * rx * .75, cy + ry * .6)], line * 1.1, ink)
        elif shut or y1 - y0 < line:
            dots(d, curve((cx - rx * .9, cy + ry * .1), (cx, cy + ry * .75), (cx + rx * .9, cy + ry * .1)), line * 1.15, ink)
        else:
            o = Image.new("RGBA", (S, S), (0, 0, 0, 0))
            q = ImageDraw.Draw(o)
            g = line / 2
            q.ellipse((cx - rx - g, cy - ry - g, cx + rx + g, cy + ry + g), fill=ink)
            q.ellipse((cx - rx + g, cy - ry + g, cx + rx - g, cy + ry - g), fill=WHITE)
            lx, ly = e.get("look", [0, 0])
            r = .165 * n("eye_width") * u * k / .25 * .205 * e.get("pupil", 1.) * 1.24
            px, py = cx + lx * rx * .42 - s * rx * .06, cy + ly * ry * .50
            pupil = shape(lambda z: z.ellipse((px - r, py - r, px + r, py + r), fill=255))
            white = shape(lambda z: z.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=255))
            o.paste(ink, (0, 0), ImageChops.multiply(pupil, white))
            for cut, y in ((lid > .02, y0), (low > .02, y1)):
                if cut:
                    q.rectangle((0, 0, S, y) if y == y0 else (0, y, S, S), fill=(0, 0, 0, 0))
            im.alpha_composite(o)
            for cut, y in ((lid > .02, y0), (low > .02, y1)):
                if cut:
                    h = rx * math.sqrt(max(0, 1 - ((y - cy) / ry) ** 2)) + g * .4
                    dots(d, [(cx - h, y), (cx + h, y)], line * 1.12, ink)
        if extras.get("lashes") and not sq:
            for a in (28, 52):
                c, z = math.cos(math.radians(a)) * s, math.sin(math.radians(a))
                y = max(cy - z * ry, y0)
                dots(d, [(cx + c * rx, y), (cx + c * rx * 1.3, y - ry * .28)], line * .8, ink)
        # brow: up = positive, tilt = inner end down
        up, tilt = e.get("brows", [0, 0])[i], e.get("tilt", [0, 0])[i]
        y = cy - ry - .055 * u - up * .034 * u
        w = line * extras.get("brow_line", 1.)
        dots(d, curve((cx - s * rx * .82, y + (.004 + .034 * tilt) * u), (cx + s * rx * .04, y - .042 * u),
                (cx + s * rx * .92, y + (.014 - .014 * tilt) * u)), w * 1.08, ink, True)
        if e.get("bags"):
            dots(d, curve((cx - s * rx * .58, cy + ry + .034 * u), (cx, cy + ry + .054 * u), (cx + s * rx * .62, cy + ry + .028 * u)),
                    line * .5 * e["bags"], ink, True)
        if extras.get("freckles"):
            for j in (-1, 0, 1):
                x, y, r = cx + s * rx * .35 + j * .034 * u, cy + ry * 1.75 - abs(j) * .012 * u, .0075 * u
                d.ellipse((x - r, y - r, x + r, y + r), fill=rgb(extras["freckles"]) + (255,))
    if extras.get("glasses"):
        dots(d, curve((S / 2 - .035 * u, cy), (S / 2, cy - .02 * u), (S / 2 + .035 * u, cy)), line * .85, rgb(extras["glasses"]) + (255,))
    # ---- mouth: one line with a bend, a zigzag, one corner up; or open
    m = e.get("mouth", {})
    half = m.get("width", 1.) * n("mouth_width") * u / 2 * (.93 if m.get("zigzag") else 1)
    bend, zig, smirk, opened = m.get("bend", 0.), m.get("zigzag", 0.), m.get("smirk", 0.), m.get("open", 0.)
    if extras.get("moustache"):
        my += .045 * u
        half *= .72
    P = []
    for i in range(49):
        v = 2 * i / 48 - 1
        saw = 4 * abs((i / 16) % 1 - .5) - 1
        y = bend * .045 * u * (.57 - v * v) - smirk * .041 * u * (.675 * v + .325 * v * v)
        P.append((S / 2 + v * half, my + y + zig * .022 * u * (-saw if 0 < i < 48 else -.55)))
    if m.get("round"):                                     # a round "oh"
        high = m["round"] * .065 * u
        d.ellipse((S / 2 - half - line / 2, my - high - line / 2, S / 2 + half + line / 2, my + high + line / 2), fill=ink)
        d.ellipse((S / 2 - half + line / 2, my - high + line / 2, S / 2 + half - line / 2, my + high - line / 2), fill=(92, 22, 30, 255))
    elif opened:
        Q = [(x, y + opened * .13 * u * math.sqrt(max(0, 1 - (2 * i / 48 - 1) ** 2))) for i, (x, y) in enumerate(P)]
        d.polygon(P + Q[::-1], fill=(92, 22, 30, 255))
        inside = shape(lambda z: z.polygon(P + Q[::-1], fill=255))
        yb = my + opened * .13 * u
        tongue = shape(lambda z: z.ellipse((S / 2 - half * .6, yb - opened * .06 * u, S / 2 + half * .6, yb + .07 * u), fill=255))
        im.paste((226, 84, 86, 255), (0, 0), ImageChops.multiply(inside, tongue))
        d = ImageDraw.Draw(im)
        dots(d, P + Q[::-1] + [P[0]], line * .9, ink)
    else:
        dots(d, P, line, ink)
    if extras.get("moustache"):
        y = my - .085 * u
        Q = []
        for a, b, c in (((-.198, .055), (-.112, -.045), (0, -.002)), ((0, -.002), (.112, -.045), (.198, .055)),
                ((.198, .055), (.096, .06), (0, .038)), ((0, .038), (-.096, .06), (-.198, .055))):
            Q += curve(*[(S / 2 + p * u, y + q * u) for p, q in (a, b, c)])
        d.polygon(Q, fill=rgb(extras["moustache"]) + (255,))
    if e.get("drops"):                                     # water that runs down the face
        for x, y, r in ((-.33, -.17, .020), (.31, -.06, .026), (-.24, .19, .024), (.22, .26, .018), (.04, -.21, .016)):
            x, y, r = S / 2 + x * u, S / 2 + y * u, r * u
            for grow, c in ((line * .42, ink), (0, rgb("#7FD4FF") + (255,))):
                q = r + grow
                d.polygon([(x, y - q * 2.3), (x + q * .87, y - q * .5), (x - q * .87, y - q * .5)], fill=c)
                d.ellipse((x - q, y - q, x + q, y + q), fill=c)
    return im.resize((S // 2, S // 2), Image.LANCZOS)


def sign(look, text):
    """a big red number or word. The card is bigger than the letter so that the edge fits"""
    h = 300                                                # height of a capital, in pixels of the card
    f = font("ArchivoBlack-Regular.ttf", 1000)
    none = bytes(f.getmask("\uffff"))
    lost = [q for q in text if not q.isspace() and bytes(f.getmask(q)) == none]
    if lost:
        raise SystemExit(f"the font of the floating words has no {' '.join(lost)} (no emojis): change the sign '{text}'")
    b = f.getbbox("H", anchor="ls")
    f = font("ArchivoBlack-Regular.ttf", 1000 * h / (b[3] - b[1]))
    e = max(1, round(look.n("sign_edge") * h / look.n("sign_height")))
    w, tall = round(f.getlength(text) + 80), round(h / SIGN_SHARE)
    im = Image.new("RGBA", (w, tall), rgb("#5A0A10") + (0,))
    d = ImageDraw.Draw(im)
    at = (w / 2, tall * (1 + SIGN_SHARE) / 2)
    d.text(at, text, font=f, anchor="ms", fill="#5A0A10", stroke_width=e, stroke_fill="#5A0A10")
    d.text(at, text, font=f, anchor="ms", fill=look.n("sign_color"))
    return im


def caption_style(look):
    n = look.n
    size = 1000 * n("caption_capital") / 700               # a capital of this font is 0.7 of its size
    st = dict(base="blocks", size=round(size, 1), edge=n("caption_edge"), baselines=[n("caption_row_1"), n("caption_row_2")],
            colors={"red": n("caption_red")})
    with open("caption_style.json", "w", encoding="utf-8") as f:
        json.dump(st, f, indent=1)


def put_caption(look, path):
    from captions import Draw, style, times
    if not os.path.exists(path):
        raise SystemExit(f"{path} is not here. Render the still first, and look at blender.log if it failed")
    im, _ = fit(Image.open(path))
    caps = times([dict(text=look.caption, t0=0, t1=1)], None, 30, None)
    im = Image.alpha_composite(im.convert("RGBA"), Draw(style("caption_style.json")).frame(caps, 0)).convert("RGB")
    out = os.path.splitext(path)[0] + "_caption.png"
    keep_old(out)
    im.save(out)
    print("->", out)


def main():
    look, faces, shots = Look(), read("faces.json"), read("shots.json")
    faces = {k: v for k, v in faces.items() if not k.startswith("_")}
    os.makedirs("cards", exist_ok=True)
    caption_style(look)
    if "--caption" in sys.argv:
        return put_caption(look, sys.argv[sys.argv.index("--caption") + 1])
    small = font("Montserrat-ExtraBold.ttf", 26)
    for who, c in look.people.items():
        cell, across = 320, 3
        sheet = Image.new("RGB", (across * cell, -(-len(faces) // across) * (cell + 40)), "white")
        for i, (name, e) in enumerate(faces.items()):
            im = face(look, c.get("face_extras", {}), e)
            im.save(f"cards/face_{who}_{name}.png")
            face(look, c.get("face_extras", {}), e, shut=True).save(f"cards/face_{who}_{name}_shut.png")
            x, y = i % across * cell, i // across * (cell + 40)
            ImageDraw.Draw(sheet).rounded_rectangle((x + 8, y + 8, x + cell - 8, y + cell - 8), look.n("head_corner") * cell, fill=c["skin"])
            q = im.resize((round((cell - 16) * FACE_SHARE),) * 2, Image.LANCZOS)
            sheet.paste(q, (x + (cell - q.width) // 2, y + (cell - q.height) // 2), q)
            ImageDraw.Draw(sheet).text((x + cell / 2, y + cell + 26), name, font=small, fill="#222222", anchor="ms")
        sheet.save(f"cards/faces_{who}.png")
    texts = {c["sign"] for c in look.people.values() if c.get("sign")} | {str(a["text"]) for a in shots.get("actions",
            []) if a.get("do") == "sign" and a.get("text") not in (None, "")}
    for t in texts:
        sign(look, str(t)).save(f"cards/sign_{safe(t)}.png")
    print(f"{len(faces)} faces for {', '.join(look.people)}; numbers: {', '.join(sorted(map(str, texts))) or 'none'}. Look at cards/faces_{next(iter(look.people))}.png")


if __name__ == "__main__":
    main()
