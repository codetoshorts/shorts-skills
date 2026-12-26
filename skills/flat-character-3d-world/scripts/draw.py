"""Draws the flat characters, the props and the sky as PNG pictures in cards/. No Blender: only Pillow and numpy.

    python3 TOOLS/run.py draw.py                      everything in numbers.json, plus cards/sheet.png to look at
    python3 TOOLS/run.py draw.py --only farmer,sky    only these
    python3 TOOLS/run.py draw.py caption renders/still_1.png "one cow"     -> renders/still_1_caption.png
    python3 TOOLS/run.py draw.py sun 390,1085 0,1480 [HEIGHT]   -> sun_azimuth (and sun_elevation) from one long shadow on the ground
    python3 TOOLS/run.py draw.py style                -> caption_style.json, for captions.py --style caption_style.json

Units: 1 unit = 1 px of the 1080x1920 frame. The point (0, 0) is the ground under the feet; x grows to the right, y grows DOWN (the head is negative).
Sizes and line weights come from numbers.json; who is who (hat, colors, faces, poses) comes from its "mine" part."""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from _common import H, W, font, keep_old, rgb

SS, OUT = 6, 2                                   # drawn 6 times bigger, saved 2 times bigger: clean edges and room to zoom in
try:
    N = json.load(open("numbers.json", encoding="utf-8"))
except FileNotFoundError:
    sys.exit("there is no numbers.json here: work inside the folder that new_project.py made")
except json.JSONDecodeError as e:
    sys.exit(f"numbers.json, line {e.lineno}: {e.msg}. Usually a comma or a quote that is missing or left over")
MINE = N["mine"]


def num(key):
    if key not in N:
        sys.exit(f"numbers.json has no '{key}'")
    v = N[key]["value"]
    return v / GROW if key in BODY else v


# the drawings are written for a character whose chin is 413 px above the sole. Another chin = everything grows with it (arms, bicycle, cow, objects);
# the measured sizes keep their own value, because they are divided here and multiplied again when the picture is made
BODY, GROW = (), 1.
KEYS = ("figure_height", "chin", "head_width", "head_height", "hat_brim", "body_low", "body_height", "body_width_top", "body_width_bottom", "limb_width", "leg_gap",
        "hand_width", "foot_width", "line_width", "line_left", "line_right", "line_top", "line_bottom")
for _k in KEYS:
    if not isinstance(N.get(_k, {}).get("value"), (int, float)) or N[_k]["value"] <= 0:
        sys.exit(f"numbers.json: '{_k}' must be a number bigger than 0, without quotes")
GROW, BODY = num("chin") / 413, KEYS
if not num("hat_brim") > num("chin") > num("body_low") or not num("figure_height") > num("hat_brim"):
    sys.exit("numbers.json: from the sole up it must be body_low < chin < hat_brim < figure_height")
INK = num("line_color")


# ---------------------------------------------------------------- shapes as lists of points
def smooth(P, closed=True, n=10):
    """a soft curve that goes THROUGH the points"""
    P = np.asarray(P, float)
    m, out = len(P), []
    for i in range(m if closed else m - 1):
        a, b, c, d = [P[(i + j) % m] if closed else P[max(0, min(m - 1, i + j))] for j in (-1, 0, 1, 2)]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(P[-1])
    return np.array(out)


def oval(x, y, rx, ry=None, a0=0, a1=360, power=2., n=72):
    """power 2 = ellipse, more = squarer. a0..a1 = only a piece (0 right, 90 down)"""
    t = np.radians(np.linspace(a0, a1, n))
    c, s = np.cos(t), np.sin(t)
    ry = rx if ry is None else ry
    return np.stack([x + rx * np.sign(c) * abs(c) ** (2 / power), y + ry * np.sign(s) * abs(s) ** (2 / power)], 1)


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


class Card:
    """a transparent picture with a few drawing verbs. (left, top) = how much room there is around the point (0, 0)"""

    def __init__(self, left, top, right, bottom=30):
        self.o, self.size = (left, top), (left + right, top + bottom)
        self.k = SS * GROW                                     # px of the big drawing for 1 unit
        px = (round(self.size[0] * self.k), round(self.size[1] * self.k))
        self.color, self.alpha = Image.new("RGB", px, rgb(INK)), Image.new("L", px, 0)
        self.turns, self.clips = [np.eye(3)], []

    def turn(self, x, y, degrees):
        """everything after this is turned around (x, y); + = clockwise. End it with back()"""
        g = math.radians(degrees)
        c, s = math.cos(g), math.sin(g)
        self.turns.append(self.turns[-1] @ np.array([[c, -s, x - c * x + s * y], [s, c, y - s * x - c * y], [0, 0, 1.]]))

    def stretch(self, x, y, kx, ky):
        """everything after this is kx times wider and ky times taller, seen from (x, y). End it with back()"""
        self.turns.append(self.turns[-1] @ np.array([[kx, 0, x - kx * x], [0, ky, y - ky * y], [0, 0, 1.]]))

    def back(self):
        self.turns.pop()

    def px(self, P):
        P = np.asarray(P, float)
        q = (np.c_[P, np.ones(len(P))] @ self.turns[-1].T)[:, :2]
        return (q + self.o) * self.k

    def _put(self, q, paint, color, a, blur, extra):
        """paint(ImageDraw, points, value) on both layers; through a mask when it is soft, see-through or clipped"""
        if a >= 1 and not blur and not self.clips:
            paint(ImageDraw.Draw(self.color), q, rgb(color))
            paint(ImageDraw.Draw(self.alpha), q, 255)
            return
        m = extra + 3 * blur * self.k + 4
        x0, y0 = np.floor(np.maximum(q.min(0) - m, 0)).astype(int)
        x1, y1 = np.ceil(np.minimum(q.max(0) + m, self.color.size)).astype(int)
        if x1 <= x0 or y1 <= y0:
            return
        b = (int(x0), int(y0), int(x1), int(y1))
        k = Image.new("L", (b[2] - b[0], b[3] - b[1]), 0)
        paint(ImageDraw.Draw(k), q - (x0, y0), 255)
        k = k.filter(ImageFilter.GaussianBlur(blur * self.k)) if blur else k
        for c in self.clips:
            k = ImageChops.multiply(k, c.crop(b))
        k = k.point(lambda v: int(v * a)) if a < 1 else k
        self.color.paste(rgb(color), b, k)
        self.alpha.paste(ImageChops.screen(self.alpha.crop(b), k), b)

    def fill(self, P, color, a=1., blur=0):
        self._put(self.px(P), lambda d, q, v: d.polygon([tuple(p) for p in q], fill=v), color, a, blur, 0)

    def line(self, P, width=None, color=None, a=1., closed=False):
        w = (num("line_width") if width is None else width * math.sqrt(abs(np.linalg.det(self.turns[-1])))) * self.k

        def paint(d, q, v):
            L = [tuple(p) for p in (np.vstack([q, q[:1]]) if closed else q)]
            r = w / 2 - .5
            d.line(L, fill=v, width=max(1, round(w)))
            for x, y in L:                                     # round ends and corners
                d.ellipse((x - r, y - r, x + r, y + r), fill=v)
        self._put(self.px(P), paint, color or INK, a, 0, w)

    def inside(self, P, draw):
        """draw() only shows inside the shape P"""
        k = Image.new("L", self.color.size, 0)
        ImageDraw.Draw(k).polygon([tuple(p) for p in self.px(P)], fill=255)
        self.clips.append(k)
        draw()
        self.clips.pop()

    def part(self, P, color, draw=None, width=None):
        """a small piece with an even outline"""
        self.fill(P, color)
        if draw:
            self.inside(P, draw)
        self.line(P, width, closed=True)

    def mass(self, P, color, draw=None, edge=None):
        """a big piece (head, body, hat): the dark line is thin on the light side and thick on the shadow side. P = the COLORED part"""
        P = np.asarray(P, float)
        l, r, t, b = edge or [num("line_" + k) for k in ("left", "right", "top", "bottom")]
        lo, hi = P.min(0), P.max(0)
        big = lo - (l, t) + (P - lo) / np.maximum(hi - lo, 1e-6) * (hi - lo + (l + r, t + b))
        self.fill(big, INK)
        self.fill(P, color)
        if draw:
            self.inside(P, draw)

    def save(self, name, foot=(0, 0)):
        im = Image.merge("RGBA", (*self.color.split(), self.alpha)).reduce(SS // OUT)
        os.makedirs("cards", exist_ok=True)
        im.save(f"cards/{name}.png")
        b = im.getchannel("A").point(lambda v: 255 * (v > 128)).getbbox() or (0, 0, *im.size)
        ANCHORS[name] = dict(w=self.size[0] * GROW, h=self.size[1] * GROW, ink=[round(v / OUT, 1) for v in b], foot=[(foot[0] + self.o[0]) / self.size[0], (foot[1] + self.o[1]) / self.size[1]])


ANCHORS = json.load(open("cards/cards.json", encoding="utf-8")) if os.path.exists("cards/cards.json") else {}


# ---------------------------------------------------------------- the face. Everything small, dark and simple: it has to read on a phone
def face(c, x, y, kind="calm", look=1):
    """(x, y) = middle of the face; look = 1 to the right, -1 to the left"""
    e = x + 14 * look

    def eyes(rx, ry, dx=0, dy=0):
        for s in (-1, 1):
            c.fill(oval(e + 27 * s + dx, y + dy, rx, ry), INK)

    def lids(drop, dx=5):
        for s in (-1, 1):                                      # half an eye under a straight lid
            q = e + 27 * s
            c.fill(oval(q + dx * look, y + drop, 8.5, 12, 0, 180), INK)
            c.line([(q - 15, y + drop), (q + 16, y + drop)], 5.4)

    def brows(a, b, w=7):
        for s, (i, m, o) in ((-1, a), (1, b)):                 # height at the inner end, the middle and the outer end
            q = e + 28 * s
            c.line(smooth([(q - 16 * s, y + i), (q, y + m), (q + 15 * s, y + o)], False), w)

    def mouth(*P):
        c.line(smooth([(e + a, y + b) for a, b in P], False), 6)

    if kind == "calm":
        lids(-1); brows((-22, -27, -22), (-34, -44, -38)); mouth((-14, 45), (4, 50), (20, 44), (27, 37))
    elif kind == "happy":
        for s in (-1, 1):
            c.line(smooth([(e + 27 * s - 13, y + 4), (e + 27 * s, y - 9), (e + 27 * s + 13, y + 4)], False), 6.5)
        brows((-34, -40, -34), (-34, -40, -34))
        c.part(smooth([(e - 24, y + 32), (e + 4, y + 36), (e + 32, y + 32), (e + 20, y + 54), (e + 4, y + 60), (e - 12, y + 54)]), "#7C2130",
               lambda: c.fill(oval(e + 6, y + 62, 17, 13), "#F07C86"), 5.5)
    elif kind == "puzzled":
        eyes(8, 12.5, 4 * look, 2); brows((-20, -26, -24), (-38, -48, -40)); mouth((-16, 42), (-2, 37), (12, 41), (26, 47))
    elif kind == "angry":
        lids(1); brows((-12, -20, -30), (-12, -20, -30), 8); mouth((-18, 48), (4, 40), (26, 48))
    elif kind == "sleepy":
        for s in (-1, 1):
            c.line(smooth([(e + 27 * s - 14, y), (e + 27 * s, y + 7), (e + 27 * s + 14, y)], False), 6)
        brows((-22, -26, -22), (-22, -26, -22), 6); c.part(oval(e + 4, y + 46, 7, 8), "#7C2130", None, 5)
    elif kind == "shock":
        for s in (-1, 1):
            c.part(oval(e + 28 * s, y + 2, 19, 23), "#FFFFFF", None, 6)
            c.fill(oval(e + 28 * s + 5 * look, y + 3, 6.5, 8.5), INK)
        brows((-42, -46, -34), (-44, -47, -36)); c.part(oval(e + 4, y + 50, 12, 15), "#7C2130", None, 6)
    else:
        sys.exit(f"face '{kind}' does not exist: calm, happy, puzzled, angry, sleepy, shock. To add one: a new 'elif' in face()")


# ---------------------------------------------------------------- head, hair and hats
def head_shape():
    """the COLORED part of the head around x = 0, chin at y = 0. Uses the traced points if numbers.json names their file"""
    w, h, f = num("head_width"), num("head_height"), num("head_outline")
    plain = oval(0, -h / 2, w / 2, h / 2, power=2.3)
    if f and not os.path.exists(f):
        print(f"NOTE: no file {f}; the starting shape of the head is used")
    if not f or not os.path.exists(f):
        return plain
    P = np.array(json.load(open(f, encoding="utf-8")), float)
    z = np.fft.fft(P[:, 0] + 1j * P[:, 1])                             # the trace follows pixels: keep the shape, drop the little steps
    z[12:-11] = 0
    z = np.fft.ifft(z)
    P = np.c_[z.real, z.imag]
    P = (P - ((P[:, 0].min() + P[:, 0].max()) / 2, P[:, 1].max())) * (w / np.ptp(P[:, 0]))
    if np.ptp(P[:, 1]) > .9 * h:
        return P
    # a hat or hair cut the top of the traced shape: its sides and chin are used, and the top is completed with the plain head
    left, right = P[P[:, 0].argmin()], P[P[:, 0].argmax()]
    row = max(left[1], right[1])
    low = P[P[:, 1] >= row]
    low = low[np.argsort(-np.arctan2(low[:, 1] - row, low[:, 0]))]       # from the left side, around the chin, to the right side
    top = plain[plain[:, 1] < min(row, -h / 2) - 6]
    top = top[np.argsort(-top[:, 0])]
    return smooth(np.vstack([low[::3], top[::3]]), n=5)


def head(c, x, chin, who, kind, tilt=0):
    """(x, chin) = where the chin rests"""
    look, w = who.get("look", 1), num("head_width")
    c.turn(x, chin, tilt)
    P = head_shape() + (x, chin)
    top, hat = P[:, 1].min(), who.get("hat", "none")
    hair, cut = who.get("hair", "#3A2A33"), chin - 105

    def details():
        c.fill(rect(x + w * .30, top - 20, x + w, chin + 20), num("skin_shade"), .85, 12)                            # soft shadow on one side
        if hair and hat == "none":
            c.fill(smooth([(x - w, chin - 95), (x - w * .43, chin - 112), (x - w * .28, chin - 146), (x + w * .05, chin - 138), (x + w * .33, chin - 148),
                           (x + w * .44, chin - 108), (x + w, chin - 90), (x + w, top - 40), (x - w, top - 40)]), hair)
        elif hair:
            for s in (-1, 1):                                  # two locks that come out under the hat
                c.fill(smooth([(x + s * w * .62, cut + 26), (x + s * w * .455, cut + 20), (x + s * w * .40, cut - 12), (x + s * w * .30, cut - 60), (x + s * w * .7, cut - 70)]), hair)
    c.mass(P, who.get("skin", num("skin")), details)
    big = min(w / 196, num("head_height") / 188)               # the face grows with the head
    c.stretch(x, chin, big, big); face(c, x, chin - 68, kind, look); c.back()
    if hat != "none":
        if hat not in HATS:
            sys.exit(f"hat '{hat}' does not exist: none, {', '.join(HATS)}")
        c.stretch(x, chin, w / 196, 1)                         # and so does the width of the hat
        HATS[hat](c, x, chin - (num("hat_brim") - num("chin")), who.get("hat_color", "#59BDF5"), who.get("hat_shade", "#2474B4"), num("figure_height") - num("hat_brim"))
        c.back()
    c.back()


def shade(c, x, y0, y1, color, x0=40):
    """shadow on the right side of a piece"""
    c.fill([(x + x0, y0), (x + 160, y0), (x + 160, y1), (x + x0 + 14, y1)], color, .75, 10)


# every hat: x = middle of the head, y = the brim, h = how tall the measured hat is
def bucket(c, x, y, col, dark, h):
    P = smooth([(x - 75, y + 4), (x - 74, y - .45 * h), (x - 62, y - .8 * h), (x - 32, y - .97 * h), (x + 4, y - h), (x + 40, y - .95 * h), (x + 68, y - .78 * h), (x + 76, y - .4 * h), (x + 77, y + 4)])
    c.mass(P, col, lambda: (shade(c, x, y - h - 20, y + 20, dark), c.line(smooth([(x - 90, y - 13), (x, y - 23), (x + 95, y - 13)], False), 15, INK),
                            c.line(smooth([(x - 90, y - 13), (x, y - 23), (x + 95, y - 13)], False), 10, "#FFF3D6"), c.line(smooth([(x - 62, y - .4 * h), (x - 56, y - .68 * h), (x - 42, y - .84 * h)], False), 7, "#FFFFFF", .7)))
    P = smooth([(x - 82, y - 9), (x, y - 17), (x + 84, y - 9), (x + 108, y + 11), (x + 100, y + 16), (x + 58, y + 10), (x, y + 7), (x - 58, y + 10), (x - 98, y + 16), (x - 106, y + 11)])
    c.mass(P, col, lambda: shade(c, x, y - 40, y + 40, dark, 30))


def cap(c, x, y, col, dark, h):
    c.mass(smooth([(x - 94, y + 4), (x - 90, y - .5 * h), (x - 56, y - .9 * h), (x, y - h), (x + 58, y - .88 * h), (x + 90, y - .45 * h), (x + 94, y + 4), (x, y - 3)]), col,
           lambda: (shade(c, x, y - h - 20, y + 20, dark), c.line(smooth([(x - 8, y - h), (x + 20, y - .5 * h), (x + 24, y + 6)], False), 3, dark)))
    c.mass(smooth([(x + 10, y - 12), (x + 80, y - 14), (x + 142, y + 4), (x + 146, y + 13), (x + 90, y + 7), (x + 14, y + 7)]), dark, None, (4, 7, 4, 6))
    c.fill(oval(x, y - h - 2, 9, 6), INK)


def beanie(c, x, y, col, dark, h):
    c.mass(smooth([(x - 92, y), (x - 88, y - .6 * h), (x - 50, y - 1.05 * h), (x, y - 1.15 * h), (x + 50, y - 1.05 * h), (x + 88, y - .6 * h), (x + 92, y)]), col,
           lambda: [shade(c, x, y - 2 * h, y + 20, dark)] + [c.line(smooth([(x + k, y), (x + .8 * k, y - .6 * h), (x + .3 * k, y - 1.2 * h)], False), 3, dark, .7) for k in (-60, -30, 0, 30, 60)])
    c.mass(smooth([(x - 101, y + 10), (x - 100, y - 14), (x, y - 21), (x + 100, y - 14), (x + 101, y + 10), (x, y + 6)]), col,
           lambda: [shade(c, x, y - 40, y + 30, dark)] + [c.line([(x + k, y - 24), (x + k, y + 14)], 3, dark, .7) for k in range(-90, 100, 18)])
    c.mass(oval(x, y - 1.15 * h - 13, 20, 18), "#FFF6E6", None, (4, 6, 4, 6))


def chef(c, x, y, col, dark, h):
    top = y - 2.1 * h
    c.mass(smooth([(x - 74, y - .7 * h), (x - 104, y - 1.2 * h), (x - 84, top + 26), (x - 40, top + 12), (x, top - 6), (x + 44, top + 10), (x + 88, top + 28), (x + 106, y - 1.2 * h), (x + 76, y - .7 * h)]), col,
           lambda: [shade(c, x, top - 30, y, dark)] + [c.line(smooth([(x + k, y - .8 * h), (x + 1.2 * k, y - 1.2 * h), (x + 1.1 * k, y - 1.55 * h)], False), 3.5, dark) for k in (-46, 4, 50)])
    c.mass(smooth([(x - 82, y + 8), (x - 80, y - .85 * h), (x, y - .92 * h), (x + 80, y - .85 * h), (x + 82, y + 8), (x, y + 3)], n=6), col, lambda: shade(c, x, y - 2 * h, y + 20, dark))


def helmet(c, x, y, col, dark, h):
    def holes():
        shade(c, x, y - h - 30, y + 30, dark)
        for a, w in ((-34, 11), (8, 12), (50, 10)):
            c.fill(smooth([(x + a - w, y - 12), (x + a - .7 * w, y - .7 * h), (x + a + 3, y - .82 * h), (x + a + .9 * w, y - .68 * h), (x + a + w, y - 12)]), INK)
        c.line(smooth([(x - 82, y - .15 * h), (x - 72, y - .5 * h), (x - 50, y - .78 * h)], False), 7, "#FFF6C0")
    c.mass(smooth([(x - 94, y + 12), (x - 92, y - .3 * h), (x - 70, y - .78 * h), (x - 28, y - .98 * h), (x + 24, y - h), (x + 68, y - .78 * h), (x + 94, y - .28 * h), (x + 99, y + 10), (x + 50, y + 6), (x, y + 3), (x - 50, y + 6)]), col, holes)


HATS = dict(bucket=bucket, cap=cap, beanie=beanie, chef=chef, helmet=helmet)


# ---------------------------------------------------------------- body, clothes, limbs
def body_shape():
    """the COLORED part of the body around x = 0, its lower end at y = 0"""
    a, b, h = num("body_width_top") / 2, num("body_width_bottom") / 2, num("body_height")
    R = [(1., .30, b), (.965, .68, b), (.88, .92, b), (.70, 1., b), (.40, 1., a), (.20, .92, a), (.07, .76, a), (0., .45, a)]
    return smooth([(k * w, -h * (1 - v)) for v, k, w in R] + [(-k * w, -h * (1 - v)) for v, k, w in R[::-1]])


TOPS = ("shirt", "vest", "stripes", "coat", "apron")


def body(c, x, low, who):
    """clothes: vest, stripes, shirt, coat, apron. low = lower end of the colored body"""
    if who.get("top", "shirt") not in TOPS:
        sys.exit(f"top '{who['top']}' does not exist: {', '.join(TOPS)}")
    kind, col, dark, h = who.get("top", "shirt"), who.get("top_color", "#F4513F"), who.get("top_shade", "#A8252F"), 196
    waist, up = low - h * .26, low - h

    def across(y, w, color, a=1., sag=8):
        c.line(smooth([(x - 100, y), (x, y + sag), (x + 100, y)], False), w, color, a)

    def clothes():
        if kind == "coat":
            waist_ = low + 40
        else:
            waist_ = waist
            c.fill(rect(x - 120, waist, x + 120, low + 20), who.get("bottom_color", "#3E6FB0")); across(waist - 4, 6, INK)
        if kind == "vest":
            for i in range(4):
                y = up + 26 + i * h * .16
                across(y - 7, 9, "#FFFFFF", .35); across(y, 3.6, dark)
            c.line([(x + 12, up - 10), (x + 16, waist_ + 3)], 8); c.line([(x + 12, up - 10), (x + 16, waist_)], 3, "#FFD24A")
        elif kind == "stripes":
            for i in range(3):
                across(up + 48 + i * h * .20, 15, who.get("detail", "#FFF6E6"))
        elif kind == "coat":
            c.line([(x + 14, up - 10), (x + 18, low + 20)], 4)
            for i in range(3):
                c.fill(oval(x + 30, up + 62 + i * 42, 6), who.get("detail", "#FFD24A")); c.line(oval(x + 30, up + 62 + i * 42, 6), 3, closed=True)
            across(low - 24, 4, dark)
        elif kind == "apron":
            q = who.get("detail", "#FFF6E6")
            c.line([(x - 30, up - 10), (x - 26, up + 70)], 9, q); c.line([(x + 46, up - 10), (x + 40, up + 70)], 9, q)
            c.part(smooth([(x - 38, up + 66), (x + 50, up + 66), (x + 58, waist - 10), (x + 64, low + 30), (x - 52, low + 30), (x - 46, waist - 10)], n=6), q, None, 5)
            c.line([(x - 18, waist - 6), (x + 30, waist - 6)], 4)
        shade(c, x, up - 20, low + 20, dark, 32)
        c.line(smooth([(x - 50, up + 34), (x - 55, up + 86), (x - 54, low - 46)], False), 5, "#FFFFFF", .75)
    def fitted():                                              # the clothes are written for the starting body and stretched to the measured one
        c.stretch(x, low, max(num("body_width_top"), num("body_width_bottom")) / 118, num("body_height") / 196)
        clothes()
        c.back()
    c.mass(body_shape() + (x, low), col, fitted)


def limb(c, *P):
    c.line(smooth(P, False), num("limb_width"))


def shoe(c, x, y, who, turn=0):
    """(x, y) = on the ground, under the heel"""
    col, w = who.get("shoe_color", "#FFCB2E"), num("foot_width")
    c.turn(x, y, turn)
    tall = 26 if who.get("shoes", "boots") == "boots" else 10
    c.part(smooth([(x - 9, y - tall), (x + 9, y - tall), (x + 10, y - 16), (x + w * .6, y - 13), (x + w * .77, y - 5), (x + w * .72, y), (x - 9, y), (x - 10, y - 12)], n=6), col,
           lambda: c.fill(rect(x + 8, y - 40, x + 60, y + 4), INK, .22, 4), 6)
    c.back()


# things in the hand: (x, y) = the hand
def bell(c, x, y):
    c.line(oval(x, y - 2, 11, 12), 7, closed=True)
    c.fill(oval(x + 2, y + 70, 9, 10), INK)
    c.mass(smooth([(x - 15, y + 12), (x + 15, y + 12), (x + 21, y + 42), (x + 29, y + 62), (x - 29, y + 62), (x - 21, y + 42)], n=6), "#E0A63A",
           lambda: (c.fill(rect(x + 7, y, x + 40, y + 80), "#9A621C", .7, 6), c.line([(x - 12, y + 20), (x - 18, y + 48)], 5, "#FFF0B0")), (4, 8, 4, 6))


def bread(c, x, y):
    c.turn(x, y, -34)
    c.mass(oval(x, y, 21, 112, power=2.5), "#E5A85A", lambda: (c.fill(rect(x + 5, y - 130, x + 40, y + 130), "#A9682B", .7, 6), [c.line([(x - 13, y + k + 8), (x + 13, y + k - 8)], 7, "#FFE2AC") for k in (-78, -46, 46, 78)]), (4, 7, 4, 6))
    c.back()


def lantern(c, x, y):
    c.line(oval(x, y + 12, 15, 15), 5, closed=True)
    c.part(rect(x - 22, y + 32, x + 22, y + 82), "#FFE58A", lambda: c.fill(oval(x, y + 60, 11, 17), "#FFFFFF", .9, 4), 7)
    c.part(smooth([(x - 28, y + 34), (x - 14, y + 20), (x + 14, y + 20), (x + 28, y + 34)], n=5), "#C8453A", None, 6)
    c.part(rect(x - 27, y + 80, x + 27, y + 92), "#C8453A", None, 6)


def flag(c, x, y):
    c.line([(x, y + 40), (x, y - 150)], 9)
    c.part(smooth([(x + 3, y - 146), (x + 50, y - 156), (x + 96, y - 140), (x + 92, y - 88), (x + 48, y - 100), (x + 3, y - 90)], n=6), "#FF7A3C", None, 6)


HELD = dict(bell=bell, bread=bread, lantern=lantern, flag=flag)

# arms and legs, in units from the point between the feet. arm = shoulder, elbow, hand | leg = hip, knee, ankle | shoe = heel, turn
POSES = {
    "stand": dict(back_arm=[(70, -380), (112, -352), (160, -318)], front_arm=[(-40, -372), (-88, -340), (-138, -366), (-150, -426)], back_leg=[(41, -231), (63, -130), (54, -34)], back_shoe=(54, -27, 0),
                  front_leg=[(10, -250), (26, -150), (20, -20)], front_shoe=(20, 0, 0)),
    "point": dict(back_arm=[(70, -384), (128, -404), (204, -432)], front_arm=[(-40, -376), (-66, -350), (-58, -300)], back_leg=[(41, -231), (63, -130), (54, -34)], back_shoe=(54, -27, 0),
                  front_leg=[(10, -250), (26, -150), (20, -20)], front_shoe=(20, 0, 0)),
    "arms_up": dict(back_arm=[(70, -384), (146, -420), (158, -520)], front_arm=[(-40, -376), (-138, -410), (-168, -512)], back_leg=[(41, -231), (76, -130), (62, -34)], back_shoe=(62, -27, 0),
                    front_leg=[(0, -250), (-10, -150), (-20, -20)], front_shoe=(-20, 0, 0)),
    "walk_a": dict(lean=4, back_arm=[(64, -384), (110, -330), (150, -296)], front_arm=[(-38, -376), (-70, -340), (-96, -290)], back_leg=[(30, -231), (-8, -130), (-62, -46)], back_shoe=(-66, -30, 24),
                   front_leg=[(14, -250), (52, -140), (74, -20)], front_shoe=(74, 0, -6)),
    "walk_b": dict(lean=2, back_arm=[(64, -384), (84, -324), (104, -274)], front_arm=[(-38, -376), (-54, -330), (-40, -276)], back_leg=[(34, -231), (58, -140), (24, -56)], back_shoe=(20, -40, 18),
                   front_leg=[(8, -250), (22, -140), (18, -20)], front_shoe=(18, 0, 0)),
    "sit": dict(down=-205, lean=-7, back_arm=[(70, -384), (110, -330), (132, -270)], front_arm=[(-40, -376), (-84, -330), (-112, -226)], back_leg=[(34, -240), (100, -262), (170, -228)], back_shoe=(170, -214, -62),
                front_leg=[(14, -240), (92, -236), (196, -212)], front_shoe=(196, -196, -62)),
}


def person(who, pose="stand", face_="calm"):
    if pose not in POSES:
        sys.exit(f"pose '{pose}' does not exist: {', '.join(POSES)}. To add one: a new line in POSES")
    p, c = POSES[pose], Card(330, 760, 330, 60)
    legs = num("body_low") / 233                                                        # longer legs: the drawing of the leg grows with them
    down = p.get("down", 0) * legs
    gap = num("leg_gap") - 42

    def leg(q, s):
        return [(x + s * gap / 2, y * legs - down) for x, y in q]

    def arm(q):
        return [(x, y - (num("chin") - 413) - down) for x, y in q]
    c.turn(0, -230 - down, p.get("lean", 0))
    limb(c, *arm(p["back_arm"])); c.fill(oval(*arm(p["back_arm"])[-1], num("hand_width") / 2), INK)
    c.back()
    limb(c, *leg(p["back_leg"], 1)); x, y, t = p["back_shoe"]; shoe(c, x + gap / 2, y * legs - down, who, t)
    c.turn(0, -230 - down, p.get("lean", 0))
    body(c, 8, -num("body_low") - down, who)
    c.back()
    limb(c, *leg(p["front_leg"], -1)); x, y, t = p["front_shoe"]; shoe(c, x - gap / 2, y * legs - down, who, t)
    c.turn(0, -230 - down, p.get("lean", 0))
    hand = arm(p["front_arm"])
    limb(c, *hand)
    if who.get("holds") and pose != "sit":
        if who["holds"] not in HELD:
            sys.exit(f"holds '{who['holds']}' does not exist: {', '.join(HELD)}")
        HELD[who["holds"]](c, *hand[-1])
    c.fill(oval(*hand[-1], num("hand_width") / 2), INK)
    head(c, 0, -num("chin") - down, who, face_, -p.get("lean", 0) * .6)
    c.back()
    return c, (20, 0), 1


# ---------------------------------------------------------------- somebody on a bicycle, looking to the right. (0, 0) = ground under the BACK wheel
R, D = 80, 262                                  # wheel radius, distance between wheels


def wheel(c, x, turn):
    y = -R - 5
    c.line(oval(x, y, R), 11, closed=True); c.line(oval(x, y, R - 8), 4.5, "#D9DFE6", closed=True); c.line(oval(x, y, R - 11), 2, closed=True)
    for i in range(14):
        a = math.radians(turn + i * 360 / 14)
        b = a + (.5 if i % 2 else -.5)
        c.line([(x + 7 * math.cos(b), y + 7 * math.sin(b)), (x + (R - 11) * math.cos(a), y + (R - 11) * math.sin(a))], 2.4)
    c.fill(oval(x, y, 9.5), INK); c.fill(oval(x, y, 4), "#E6EBF0")


def tube(c, P, color, w=9):
    c.line(P, w + 7); c.line(P, w, color); c.line([(x - 1, y - 2) for x, y in P], 2, "#FFFFFF", .7)


def rider(who, step=0, face_="calm", nose=0):
    """step 0 or 1 = pedals up or down and wheels turned; nose = degrees the bicycle tips over its front wheel"""
    c, col = Card(170, 700, 460), who.get("bike_color", "#28A9E0")
    c.turn(D, 0, nose)
    P, T, F, S = (110, -84), (212, -246), (220, -206), (66, -232)      # pedals, handlebar post, fork, seat
    a = math.radians(-60 + 180 * step)
    near, far = (P[0] + 38 * math.cos(a + math.pi), P[1] - 38 * math.sin(a + math.pi)), (P[0] + 38 * math.cos(a), P[1] - 38 * math.sin(a))

    def foot(p, color):
        c.part(smooth([(p[0] - 18, p[1] - 14), (p[0] + 4, p[1] - 14), (p[0] + 26, p[1] - 2), (p[0] + 28, p[1] + 9), (p[0] - 18, p[1] + 9)], n=6), color, None, 6)
    c.line([P, far], 8); limb(c, (96, -262), ((96 + far[0]) / 2 + 58, (262 - far[1]) / -2 - 22), (far[0] - 8, far[1] - 16)); foot(far, "#CFD3E0")
    wheel(c, 0, 5 + 13 * step); wheel(c, D, 12 + 13 * step)
    c.line([(66, -190), (-34, -190), (0, -R)], 6)                      # rack and basket
    c.part([(-52, -262), (30, -262), (20, -196), (-42, -196)], "#D79A52", lambda: [c.line([(-60, y), (40, y)], 2.6, "#8A5524") for y in (-212, -228, -244)] + [c.line([(x, -262), (x * .85, -196)], 2.6, "#8A5524") for x in (-36, -20, -4, 12)], 6.5)
    for L in ([(66, -206), (0, -R)], [P, (0, -R)]):
        tube(c, L, col, 6)
    tube(c, [F, (232, -170), (D, -R)], "#E6EBF0", 7)
    for L in ([(72, -208), T], [P, F], [P, S], [F, T]):
        tube(c, L, col)
    c.line(oval(*P, 19), 6, closed=True); c.line(oval(*P, 19), 2, "#E6EBF0", closed=True)
    c.part(smooth([(24, -250), (64, -252), (108, -242), (106, -234), (70, -230), (34, -232)]), "#4A3440", None, 6)
    c.line([T, (206, -276)], 9); c.line(smooth([(206, -276), (220, -288), (238, -297), (254, -295)], False), 9); c.line([(236, -298), (258, -294)], 8, "#FF7A3C")
    c.turn(74, -244, 14)                                               # the rider leans forward
    limb(c, (140, -394), (190, -356), (216, -330))
    body(c, 74, -248, who)
    head(c, 68, -248 - (num("chin") - num("body_low")), who, face_, -9)
    c.back()
    c.line([P, near], 8)
    limb(c, (92, -266), ((92 + near[0]) / 2 + 60, (266 - near[1]) / -2 - 22), (near[0] - 8, near[1] - 16)); foot(near, who.get("shoe_color", "#FFFFFF"))
    c.line(smooth([(206, -276), (214, -272), (228, -274), (252, -269)], False), 10); c.line([(218, -273), (254, -268)], 9, "#FF7A3C")
    limb(c, (118, -396), (158, -336), (196, -296), (232, -274)); c.fill(oval(233, -273, num("hand_width") / 2), INK)
    c.back()
    return c, (D + R + 5, 0), 1                                        # its point is the FRONT of the front wheel: easy to make it touch something


# ---------------------------------------------------------------- a cow from the side, head turned to us. (0, 0) = under her back legs
def cow(who, mouth=0, eyes="sleepy"):
    c = Card(80, 530, 580)
    white, spot, hoof, ear = who.get("coat", "#FFFDF9"), who.get("spots", "#9A5026"), who.get("hoof", "#4B3840"), who.get("nose", "#FFB3AE")

    def P(L):
        return [(x, -y) for x, y in L]

    def leg(x, far):
        up = 9 if far else 0
        c.mass(smooth([(x - 20, -175), (x + 17, -175), (x + 10, -95 - up), (x + 10, -18 - up), (x - 10, -18 - up), (x - 10, -95 - up)], n=6), "#D3C8DA" if far else white,
               None if far else lambda: c.fill(rect(x + 3, -190, x + 30, 0), "#CDBFE6", .7, 5), (5, 8, 0, 0))
        c.mass([(x - 13, -25 - up), (x + 12, -25 - up), (x + 16, -5 - up), (x - 18, -5 - up)], hoof, None, (4, 7, 4, 5))
    for x, far in ((98, 1), (338, 1), (54, 0), (384, 0)):
        leg(x, far)
    c.line(smooth(P([(24, 318), (-4, 338), (-8, 368), (12, 392)]), False), 11)                                      # tail
    c.part(smooth(P([(2, 386), (18, 378), (44, 392), (58, 414), (34, 416), (10, 406)]), n=6), who.get("tail", "#6B3216"), None, 5)
    c.part(smooth(P([(104, 140), (118, 108), (150, 98), (180, 110), (190, 140)])), ear, None, 7)
    for x in (132, 162):
        c.part(smooth(P([(x - 6, 108), (x + 6, 108), (x + 5, 88), (x - 5, 88)]), n=5), "#FF948F", None, 5)

    def coat():
        for M in ([(-20, 360), (96, 360), (104, 300), (74, 262), (52, 214), (-20, 200)], [(168, 360), (290, 365), (300, 300), (262, 250), (212, 232), (176, 262), (156, 300)],
                  [(300, 120), (330, 190), (384, 210), (430, 200), (430, 120)], [(110, 120), (120, 160), (150, 176), (184, 164), (200, 120)]):
            c.fill(smooth(P(M)), spot)
        c.fill(rect(-20, -174, 430, -100), "#B9A6D6", .55, 14); c.fill(rect(380, -370, 440, -100), "#A08CC4", .5, 14)
        c.line(smooth(P([(30, 312), (62, 328), (150, 329)]), False), 7, "#FFFFFF", .6)
    c.mass(smooth(P([(15, 298), (42, 333), (110, 340), (210, 333), (300, 345), (368, 346), (400, 316), (404, 250), (386, 186), (344, 153), (250, 139), (130, 143), (50, 156), (14, 198), (6, 250)])), white, coat, (5, 12, 5, 11))
    hx, hy = 446, -330

    def Q(L):
        return [(hx + x, hy - y) for x, y in L]
    for s, col in ((-1, spot), (1, white)):                                                                          # horns and ears
        c.part(smooth(Q([(s * 30, 66), (s * 46, 92), (s * 44, 114), (s * 28, 100), (s * 14, 74)])), "#F3E2B8", None, 6.5)
        c.part(smooth(Q([(s * 46, 58), (s * 84, 70), (s * 104, 52), (s * 82, 32), (s * 50, 32)])), col, lambda s=s: c.fill(smooth(Q([(s * 56, 48), (s * 82, 58), (s * 92, 50), (s * 76, 40)]), n=6), "#F0A9A4"), 7)
    c.mass(smooth(Q([(-49, 42), (-32, 69), (0, 77), (28, 69), (45, 42), (40, 0), (34, -46), (0, -60), (-37, -46), (-43, 0)])), white,
           lambda: (c.fill(smooth(Q([(-80, 90), (-8, 90), (-14, 30), (-26, -8), (-80, -14)])), spot), c.fill(smooth(Q([(80, 90), (16, 90), (20, 36), (34, 6), (80, 0)])), spot), c.fill(rect(hx + 32, hy - 90, hx + 70, hy + 70), "#8F7AB8", .45, 8)), (5, 11, 5, 6))
    dx, dy = ((0, 0), (9, -5), (-7, -2), (2, -9))[mouth % 4]                                                         # the jaw goes around: chewing
    c.mass(smooth(Q([(-49 + dx * .5, -38), (dx * .5, -23), (47 + dx * .5, -38), (50 + dx, -64 + dy), (22 + dx, -85 + dy), (-22 + dx, -85 + dy), (-53 + dx, -64 + dy)])), ear, lambda: c.fill(rect(hx + 24, hy, hx + 80, hy + 110), "#D9707A", .5, 9), (5, 10, 5, 7))
    for s in (-1, 1):
        c.fill(oval(hx + dx * .5 + s * 24, hy + 45, 7, 8.5), "#7C2F3C")
        ex, ey = hx + s * 25, hy - 14
        if eyes == "shock":
            c.part(oval(ex, ey - 6, 15, 18), "#FFFFFF", None, 5); c.fill(oval(ex, ey - 4, 6, 8), INK)
        elif eyes == "closed":
            c.line(smooth([(ex - 15, ey - 4), (ex, ey + 3), (ex + 15, ey - 4)], False), 6)
        else:
            c.fill(oval(ex, ey - 4, 11, 16, 0, 180), INK); c.line([(ex - 17, ey - 5), (ex + 17, ey - 5)], 6)
    c.line(smooth(Q([(-30 + dx, -68 + dy), (-4 + dx, -73 + dy), (22 + dx, -70 + dy), (36 + dx, -63 + dy)]), False), 5.5)
    for a, b, k in ((60, -64, 0), (72, -86, 1), (56, -96, 2)):                                                       # grass in her mouth
        G = smooth(Q([(30 + dx, -69 + dy), ((30 + a) / 2 + dx, -68 + dy - k * 4), (a + dx, b + dy)]), False)
        c.line(G, 7.5); c.line(G, 3.4, "#8FD83C")
    return c, (210, 0), 1


# ---------------------------------------------------------------- loose things. (0, 0) = their middle
def sandwich(who):
    c = Card(95, 85, 95, 85)
    c.part(smooth([(-74, 16), (-54, 26), (-26, 18), (0, 29), (26, 19), (52, 27), (74, 14), (68, -2), (-66, -2)], n=6), "#6CC832", None, 6)
    c.part([(-62, 36), (64, 36), (68, 18), (-66, 18)], "#F0C98A", lambda: c.line([(-70, 34), (70, 34)], 7, "#B5722E"), 6.5)
    c.part([(-64, 14), (66, 14), (60, 24), (20, 22), (4, 32), (-12, 22), (-60, 24)], "#FFCF3A", None, 4.5)
    c.part([(-60, 6), (62, 6), (62, 14), (-60, 14)], "#EF4B3C", None, 4.5)
    c.part([(-68, 2), (-4, -58), (2, -61), (8, -58), (70, 0), (66, 8), (-64, 8)], "#FFE9C2",
           lambda: (c.fill([(10, -70), (80, -70), (80, 10), (34, 10)], "#DBA765", .55, 9), c.line([(-66, 0), (2, -64), (70, 0)], 9, "#C5823A"), [c.fill(oval(x, y, 2.4), "#D9A864") for x, y in ((-10, -24), (8, -12), (-24, -8), (2, -36), (24, -6))]), 7)
    return c, (0, 0), 1


def star(who):
    """the flash of a hit: three or four frames, then gone"""
    c = Card(110, 110, 110, 110)
    P = np.array([(r * math.cos(i * math.pi / 9 + .1), r * math.sin(i * math.pi / 9 + .1)) for i in range(18) for r in [((92 if i % 4 == 0 else 74) if i % 2 == 0 else 42)]])
    c.fill(P, "#FFFFFF"); c.fill(P * .62, who.get("color", "#FFE14A")); c.line(P, 7, closed=True)
    return c, (0, 0), 1


def dust(who):
    c, q = Card(150, 130, 150, 20), np.random.RandomState(3)
    for i in range(16):
        x = q.uniform(-1, 1)
        r = q.uniform(20, 42) * (1 - .4 * abs(x))
        c.fill(oval(x * 95, -r - q.uniform(0, 60) * (1 - abs(x)), r), who.get("color", "#E9DDB9"), .55, 6)
    return c, (0, 0), 1


def flipbook(who, file):
    """your own PNG, for example something drawn elsewhere: {"draw": "picture", "height": 400, "drawings": {"one": {"file": "my_dog.png"}}}"""
    if not file or not os.path.exists(file):
        sys.exit(f"draw 'picture': there is no file '{file}'. Write its name in \"file\", seen from the project folder")
    im = Image.open(file).convert("RGBA")
    h = who.get("height", 400) / GROW
    w = round(h * im.width / im.height)
    c = Card(w / 2, h, w / 2, 0)
    im = im.resize(c.color.size, Image.LANCZOS)
    c.color, c.alpha = im.convert("RGB"), im.getchannel("A")
    return c, (0, 0), 1


KINDS = dict(person=lambda w, d: person(w, d.get("pose", "stand"), d.get("face", "calm")), rider=lambda w, d: rider(w, d.get("step", 0), d.get("face", "calm"), d.get("nose", 0)),
             cow=lambda w, d: cow(w, d.get("mouth", 0), d.get("eyes", "sleepy")), sandwich=lambda w, d: sandwich(w), star=lambda w, d: star(w), dust=lambda w, d: dust(w), picture=lambda w, d: flipbook(w, d.get("file")))


# ---------------------------------------------------------------- the sky, painted: measured colors from top to horizon + our own clouds
def noise(w, h, ex, ey, octaves, seed):
    q, z, a = np.random.RandomState(seed), np.zeros((h, w)), 1.
    for _ in range(octaves):
        n = q.normal(0, 1, (int(h / ey) + 4, int(w / ex) + 4)).astype(np.float32)
        k = np.asarray(Image.fromarray(n).resize((int(n.shape[1] * ex), int(n.shape[0] * ey)), Image.BICUBIC))[:h, :w]
        z += a * k / k.std()
        a, ex, ey = a * .52, max(2, ex / 2), max(2, ey / 2)
    return z / z.std()


def soft(a, r):
    lo, hi = a.min(), max(a.max(), a.min() + 1e-6)
    q = Image.fromarray(((a - lo) / (hi - lo) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))
    return np.asarray(q, float) / 255 * (hi - lo) + lo


def sky():
    """1620 px wide: x from -270 to 1350 of the frame, y from -300 to 50 px under the horizon"""
    hz, place = int(num("horizon")), MINE["place"]
    w, h = 1620, 300 + hz + 50
    Y, X = np.mgrid[0:h, 0:w].astype(float)
    X, Y = X - 270, Y - 300
    rows = [(r, rgb(c)) for r, c in num("sky_rows")]
    C = np.stack([np.interp(Y, [r for r, _ in rows], [c[k] for _, c in rows]) for k in range(3)], -1)
    s = place.get("cloud_seed", 21)
    f1, f2, f3 = noise(w, h, 190, 62, 6, s), noise(w, h, 150, 34, 4, s + 1), noise(w, h, 300, 60, 3, s + 2)
    lit, dark = np.array(rgb(num("cloud_light")), float), np.array(rgb(num("cloud_shadow")), float)
    for cx, low, half, tall, belly in place.get("clouds", []):         # middle x, flat lower edge y, half width, height, how gray underneath (0..1)
        u = (X - cx) / half
        top = low - tall * np.clip(1 - np.abs(u) ** 2.2, 0, 1) ** .75 * (.80 + .16 * f3)
        S = np.minimum((Y - top) / 26, (low + tall * .05 * f3 + 6 * f1 - tall * .16 * u - Y) / 16)
        S = np.minimum(S, (1 - np.abs(u)) * 14) + .85 * f1 + .35 * f2
        m = soft(np.clip(S * 7 + .1, 0, 1), .7)
        v = np.clip((Y - top) / (low - top + 1), 0, 1)
        under = soft(np.clip((v - .36 + .05 * f1) * 3.4, 0, 1) * np.clip((1.10 - v) * 5, 0, 1), 9) * belly * np.clip(1.05 - np.abs(u) ** 4, 0, 1)
        C += (lit + (dark - lit) * under[..., None] + 2.5 * f2[..., None] - C) * (m * .96)[..., None]
    C += np.random.RandomState(1).uniform(0, 1, (h, w, 1))             # a little grain: no stripes in the gradient
    os.makedirs("cards", exist_ok=True)
    Image.fromarray(np.clip(C, 0, 255).astype(np.uint8)).save("cards/sky.png")


# ---------------------------------------------------------------- caption and sheet
def caption_style():
    return dict(base="flat", size=num("caption_size"), edge=num("caption_edge"), baselines=[num("caption_baseline")])


def caption(still, text):
    import captions
    im = Image.open(still).convert("RGB").resize((W, H), Image.LANCZOS).convert("RGBA")
    st = {**captions.COMMON, **captions.STYLES["flat"], **caption_style()}
    im.alpha_composite(captions.Draw(st).frame([dict(text=text, f0=0, f1=1)], 0))
    out = os.path.splitext(still)[0] + "_caption.png"
    keep_old(out)
    im.convert("RGB").save(out)
    print("->", out)


def sun(far, near, tall=None):
    """two px of the SAME shadow on the ground: first where it starts (at the foot of the thing), then its end. tall = height of the thing in px"""
    F, h, hz = num("camera_focal"), num("camera_height"), num("horizon")
    P = []
    for x, y in (map(float, q.split(",")) for q in (far, near)):
        if y <= hz + 3:
            sys.exit("both points must be on the ground, under the horizon")
        d = F * h / (y - hz)
        P.append(((x - 540) / F * d, d))
    dx, dy = P[1][0] - P[0][0], P[1][1] - P[0][1]
    print(f"sun_azimuth {math.degrees(math.atan2(-dx, dy)) % 360:.0f}")
    if tall:
        print(f"sun_elevation {math.degrees(math.atan2(float(tall) / F * P[0][1], math.hypot(dx, dy))):.0f}")


def sheet(names):
    """all the cards on one picture, on the color of the grass"""
    cell, cols = 330, 4
    rows = -(-len(names) // cols)
    s = Image.new("RGBA", (cell * cols, (cell + 34) * rows), rgb(num("lawn")) + (255,))
    d, f = ImageDraw.Draw(s), font("Roboto-Variable.ttf", 22, 700)
    for i, n in enumerate(names):
        im = Image.open(f"cards/{n}.png")
        im.thumbnail((cell - 16, cell - 16), Image.LANCZOS)
        x, y = i % cols * cell, i // cols * (cell + 34)
        s.alpha_composite(im, (x + (cell - im.width) // 2, y + cell - im.height - 4))
        d.text((x + 10, y + cell), n, font=f, fill="white")
    s.convert("RGB").save("cards/sheet.png")


def main():
    a = sys.argv[1:]
    if a[:1] == ["caption"] and len(a) == 3:
        return caption(*a[1:])
    if a[:1] == ["sun"] and len(a) in (3, 4):
        return sun(*a[1:])
    if a == ["style"]:
        json.dump(caption_style(), open("caption_style.json", "w"), indent=1)
        return print("-> caption_style.json")
    only = a[1].split(",") if len(a) == 2 and a[0] == "--only" else None
    if a and not only:
        sys.exit(__doc__)
    for q in only or []:
        if q != "sky" and q not in MINE["cast"]:
            sys.exit(f"--only {q}: not in the cast. It has: {', '.join(MINE['cast'])}")
    done = []
    for who, w in MINE["cast"].items():
        if "draw" not in w or not w.get("drawings"):
            sys.exit(f"{who}: needs \"draw\" ({', '.join(KINDS)}) and at least one drawing in \"drawings\"")
        for d, how in w["drawings"].items():
            n = f"{who}_{d}"
            if not only or who in only:
                if w["draw"] not in KINDS:
                    sys.exit(f"{who}: draw '{w['draw']}' does not exist: {', '.join(KINDS)}")
                c, foot, _ = KINDS[w["draw"]](w, how)
                c.save(n, foot)
            if n in ANCHORS and os.path.exists(f"cards/{n}.png"):
                done.append(n)
    if not only or "sky" in only:
        sky()
    os.makedirs("cards", exist_ok=True)
    json.dump({n: ANCHORS[n] for n in done}, open("cards/cards.json", "w", encoding="utf-8"), indent=1)
    if done:
        sheet(done)
    print(f"{len(done)} cards -> cards/. Open cards/sheet.png and cards/sky.png")


if __name__ == "__main__":
    main()
