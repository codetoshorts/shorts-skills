"""The signs that explain the story: trail of footprints, disc under the feet, red X, exclamation mark, text on top.
In this style the signs move and the people hardly do."""
import math
import re

import bl_kit as kit
import night_look as L
from night_look import N, empty, letters, oval, paint, polygon, shadow, shape, soft_paint, view
from night_place import FAR, NEAR, WALK


def color(c, text=False):
    """a sign color by name (lime, orange, red, violet, white) or #RRGGBB. The orange of the text is softer than the one on the ground"""
    if c.startswith("#"):
        return c
    if text and "text_" + c in N:
        return N["text_" + c]
    if "sign_" + c not in N:
        raise SystemExit(f"color '{c}' does not exist. Choose lime, orange, red, violet, white or write #RRGGBB")
    return N["sign_" + c]


def meters(px):
    """size in pixels of the main shot -> meters"""
    return px / (N["person_height"] / (L.BODY * math.cos(math.radians(L.HOME["tilt"]))))


def ground(y):
    """height of the ground at y: the asphalt, or the sidewalk, with a short ramp"""
    return .02 + WALK * max(0., min(1., max((NEAR + .7 - y) / .7, (y - FAR + .7) / .7)))


class Trail:
    """see-through ribbon + oval footprints. draw(meters, born) shows it up to that point"""
    def __init__(self, path, c, feet=True):
        self.p, n = path, len(path.P)
        self.w, c = meters(N["trail_width"]) / 2, color(c)
        self.ribbon = shape([(0, 0, 0)] * (2 * n), [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(n - 1)], paint(c, "flat", N["trail_opacity"]), None, "trail")
        self.feet, side, m = [], 1, .16
        a = meters(N["footprint_length"]) / 2
        while feet and m < path.length:
            x, y, h = path.at(m)
            q = side * self.w * 1.05
            x, y = x + math.sin(h) * q, y - math.cos(h) * q
            e = empty("footprint", None, (x, y, ground(y) + .006))
            polygon(oval(0, 0, a, a * .36, 0, 24, h), paint(c, "flat"), e, line=3.)
            self.feet.append((e, m))
            m, side = m + a * 1.75, -side

    def draw(self, done, born, spring):
        p, V = self.p, []
        tip = p.at(done)
        for q, m in zip(p.P, p.M):
            x, y, h = p.at(m) if m <= done else tip
            dx, dy, z = math.sin(h) * self.w, -math.cos(h) * self.w, ground(y)
            V += [x - dx, y - dy, z, x + dx, y + dy, z]
        self.ribbon.data.vertices.foreach_set("co", V)
        self.ribbon.data.update()
        self.ribbon.hide_render = done <= 0
        for e, m in self.feet:
            e.scale = (max(.001, spring(born(m), .75, .34)) if m <= done else .001,) * 3


class Disc:
    """flat circle under somebody's feet, with a small dotted shadow"""
    def __init__(self, c, ring=False):
        self.e, r = empty("disc"), meters(N["disc_width"] * N["person_height"]) / 2
        shadow(oval(-.16, .05, r * 2, r * 1.15, -.002, turn=-.6), self.e, spacing=8.6, radius=.42)
        if ring:
            P, Q = oval(0, 0, r * 1.5, r * 1.5, 0, 60), oval(0, 0, r * 1.18, r * 1.18, 0, 60)
            shape(P + Q, [(j, (j + 1) % 60, 60 + (j + 1) % 60, 60 + j) for j in range(60)], paint(color(c), "flat"), self.e, "ring")
        else:
            polygon(oval(0, 0, r, r, 0, 60), paint(color(c), "flat"), self.e)

    def put(self, at):
        self.e.location = (*at, ground(at[1]) + .036)


# ---------------------------------------------------------------- things on the glass, in pixels
def glass(name, near):
    """parent for flat things in pixels: x to the right and y up from the middle of the picture"""
    e = empty(name)
    e["near"] = near
    return e


def set_glass(e, x=540., y=960., scale=1.):
    e.location, e.rotation_euler, e.scale = view.world(x, y, e["near"]), view.camera.rotation_euler, (max(.001, scale) / view.S,) * 3


def cross():
    e, r, w, m = glass("x", 39.), N["x_size"] / 2 - N["x_stroke"] / 2, N["x_stroke"] / 2, paint(color("red"), "flat")
    for s in (-1, 1):
        t = math.atan2(1, s)                        # a bar with round ends, turned 45 degrees
        P = [(r * math.sqrt(2) + w * math.cos(a), w * math.sin(a)) for a in (-math.pi / 2 + math.pi * k / 12 for k in range(13))]
        P += [(-x, -y) for x, y in P]
        polygon([(x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t), 0) for x, y in P], m, e)
    return e


def alert():
    e = glass("alert", 39.)
    letters("!", (0, 0, 0), 74, paint(color("orange"), "flat"), e, (0, 0, 0))
    return e


def veil():
    """darkens the top, so the text can be read over any house"""
    e, n, c, end = glass("veil", 42.), 24, kit.linear(N["veil_color"])[:3], N["veil_until"]
    V, col, F = [], [], []
    for i in range(n + 1):
        t = i / n
        y = 970 - (end + 10) * t
        V += [(-560, y, 0), (560, y, 0)]
        col += [c + (min(N["veil_strength"], 1.23 * N["veil_strength"] * (1 - t) ** 1.05),)] * 2
        if i:
            F.append((2 * i - 1, 2 * i - 2, 2 * i, 2 * i + 1))
    shape(V, F, soft_paint(), e, "veil", col)
    return e


def title(captions, t):
    """the text of captions.json that is on screen at second t, only for stills (in the video captions.py draws it, word by word)"""
    e = glass("title", 45.)
    for c in captions:
        if not c.get("t0", 0) <= t < c.get("t1", 1e9):
            continue
        for k, text in enumerate(c["text"].split("|")):
            row = int(c.get("line", 1)) - 1 + k
            parts, now = [], "white"
            for p in re.split(r"(\[/?[\w#]*\])", text):
                if p.startswith("["):
                    now = "white" if p == "[/]" else p[1:-1]
                elif p.strip():
                    parts += [(w, now) for w in p.split()]
            line = " ".join(w for w, _ in parts)
            o = letters(line, (0, 960 - (N["text_row_1"] if row == 0 else N["text_row_2"]), 0), 1, paint(color("white", True), "flat"), e, (0, 0, 0))
            d, mats, i = o.data, ["white"], 0
            d.align_y, d.size = "BOTTOM_BASELINE", N["text_size"] * 1.30        # Blender measures letters in another way: 1.30 gives the same height
            for w, q in parts:
                if q not in mats:
                    mats.append(q)
                    d.materials.append(paint(color(q, True), "flat"))
                for _ in w:
                    d.body_format[i].material_index = mats.index(q)
                    i += 1
                i += 1
    return e
