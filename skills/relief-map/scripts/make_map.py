#!/usr/bin/env python3
"""numbers.json + coastlines -> the map: pictures and heights that scene.py reads. No Blender needed.

    python3 TOOLS/run.py make_map.py                 makes the folder map/
    python3 TOOLS/run.py make_map.py --find denmark  the code of a land, for place_a / place_b
    python3 TOOLS/run.py make_map.py --quick         rough pictures, to try a place in a few seconds

Look at map/preview.png first: it is the map from above, before Blender.

THE COASTS ARE REAL (Natural Earth 1:50m, public domain). THE SEABED IS AN INVENTED ILLUSTRATION, not depth data:
a channel is placed halfway between both lands and rough ground is added by chance. Never call it a depth chart.
Land colors are invented too: they are not a satellite picture.

How the map is stored: 1 unit = 162 px of the frame seen from the top camera. X goes right, Y goes up, and the
middle of the frame (540, 960) is 0,0. So the look has the same size whatever the place is."""
import json
import math
import os
import re
import sys
import unicodedata

import numpy as np
from PIL import Image, ImageDraw

from _common import font, rgb
from measure import contour, label

UNIT = 162.                                  # px of the frame in one unit
X0, X1, Y0, Y1 = -480, 1560, -640, 2200      # the map is wider than the frame (0..1080, 0..1920), for tilted cameras
STEP = 3                                     # px between two height points
EARTH = 6371.0088                            # km


def load():
    try:
        N = {k: v["value"] for k, v in json.load(open("numbers.json", encoding="utf-8")).items() if isinstance(v, dict)}
    except json.JSONDecodeError as e:
        sys.exit(f"numbers.json is not written correctly: line {e.lineno}, column {e.colno}: {e.msg}. Often a comma or a quote is missing just before")
    for k in ("place_a", "place_b"):
        c = N[k].get("countries")
        N[k]["countries"] = c = [c] if isinstance(c, str) else c
        if not c:
            sys.exit(f"{k}: 'countries' is empty. Write at least one code, for example [\"DNK\"]. Look for it: make_map.py --find NAME")
    for k, v in N.items():                   # before the slow part, and with the name of the wrong line
        for c in v if isinstance(v, list) else [v]:
            if "color" in k and not re.fullmatch(r"#?[0-9a-fA-F]{6}", str(c)):
                sys.exit(f"{k}: the color '{c}' must look like #RRGGBB")
    if not any(N["sea_leaves_to"]):
        sys.exit("sea_leaves_to: [0, 0] is no direction. Write right, up: for example [-0.62, 0.78]")
    return N


def simple(s):
    """no accents and no capitals: 'Côte' = 'cote'"""
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()


def lands():
    return json.load(open("data/lands_50m.json", encoding="utf-8"))["lands"]


# ------------------------------------------------------------------------------------------------ places
def km_between(a, b):
    """shortest way over the globe between two lon,lat points"""
    lo1, la1, lo2, la2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * EARTH * math.asin(math.sqrt(min(1, h)))


class View:
    """lon,lat -> px of the frame (equal areas, turned and scaled). 'at' = where the center falls in the frame"""
    def __init__(self, center, turn, km_wide, at):
        self.center, self.turn, self.km_wide, self.at = center, turn, km_wide, at

    def __call__(self, lon, lat):
        dl = np.radians(np.asarray(lon, float) - self.center[0])
        p, q = np.radians(np.asarray(lat, float)), math.radians(self.center[1])
        k = np.sqrt(2 / np.maximum(1 + math.sin(q) * np.sin(p) + math.cos(q) * np.cos(p) * np.cos(dl), 1e-3)) * EARTH
        x, y = k * np.cos(p) * np.sin(dl), k * (math.cos(q) * np.sin(p) - math.sin(q) * np.cos(p) * np.cos(dl))
        t, s = math.radians(self.turn), 1080 / self.km_wide
        return self.at[0] + s * (x * math.cos(t) - y * math.sin(t)), self.at[1] - s * (x * math.sin(t) + y * math.cos(t))


def points(ring):
    return np.array(ring, float).reshape(-1, 2)


def inside(ring, p):
    x, y = ring[:, 0], ring[:, 1]
    x2, y2 = np.roll(x, 1), np.roll(y, 1)
    with np.errstate(divide="ignore", invalid="ignore"):
        cross = (y > p[1]) != (y2 > p[1])
        return bool((cross & (p[0] < (x2 - x) * (p[1] - y) / (y2 - y) + x)).sum() % 2)


def pieces(place, world, key):
    """the polygons of one side. 'countries' tints whole lands; 'main' (a lon,lat point on it) keeps only that piece"""
    out = []
    for code in place["countries"]:
        land = next((q for q in world if q["code"] == code.upper()), None)
        if not land:
            sys.exit(f"{key}: there is no land with the code {code}. Look for it: make_map.py --find NAME")
        out += [[points(r) for r in pol] for pol in land["polygons"]]
    if place.get("main"):
        main = [p for p in out if inside(p[0], place["main"])]
        if not main:
            sys.exit(f"{key}: the point 'main' {place['main']} (lon, lat) is not on that land. West and south are negative")
        return out, main
    big = max(area(p[0]) for p in out)       # without 'main' the line never ends on a tiny island
    return out, [p for p in out if area(p[0]) > .02 * big]


def dense(ring, step=.02):
    """more points along the coast, so that the shortest crossing does not depend on where the corners are"""
    d = np.hypot(*np.diff(ring, axis=0).T)
    n = np.clip(np.ceil(d / step), 1, 60).astype(int)
    return np.concatenate([a + (b - a) * np.linspace(0, 1, k, endpoint=False)[:, None] for a, b, k in zip(ring, ring[1:], n)])


def crossing(A, B):
    """the two closest points of both coasts, as lon,lat"""
    def ball(P):
        lo, la = np.radians(P[:, 0]), np.radians(P[:, 1])
        return np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)].astype(np.float32)
    a0, b0 = [np.concatenate([r[0] for r in S]) for S in (A, B)]

    def best(P, Q):
        p, q, top = ball(P), ball(Q), (-2, 0, 0)
        for i in range(0, len(p), 1500):
            with np.errstate(all="ignore"):              # some computers give false warnings here
                m = p[i:i + 1500] @ q.T
            k = int(m.argmax())
            r, c = divmod(k, m.shape[1])
            top = max(top, (float(m[r, c]), i + r, c))
        return P[top[1]], Q[top[2]]
    a, b = best(a0, b0)                      # first the corners, then every bit of the coast near them
    near = [np.concatenate([dense(r[0]) for r in S]) for S in (A, B)]
    reach = max(2., km_between(a, b) / 60)
    near = [P[(np.abs((P[:, 0] - m[0] + 180) % 360 - 180) * math.cos(math.radians(m[1])) < reach) & (np.abs(P[:, 1] - m[1]) < reach)] for P, m in zip(near, (a, b))]
    a, b = best(*near)
    return [float(v) for v in a], [float(v) for v in b]


def middle(a, b):
    lon = a[0] + ((b[0] - a[0] + 180) % 360 - 180) / 2
    return [(lon + 180) % 360 - 180, (a[1] + b[1]) / 2]


# ------------------------------------------------------------------------------------------------ drawing the coasts
def clip(P, box):
    """cuts a polygon with a rectangle, so that a whole continent does not have to be drawn"""
    for axis, limit, sign in ((0, box[0], 1), (0, box[1], -1), (1, box[2], 1), (1, box[3], -1)):
        if len(P) < 3:
            return P[:0]
        d = (P[:, axis] - limit) * sign
        Q, e = np.roll(P, -1, 0), np.roll(d, -1)
        out = []
        for p, q, u, v in zip(P, Q, d, e):
            if u >= 0:
                out.append(p)
            if (u >= 0) != (v >= 0):
                out.append(p + (q - p) * u / (u - v))
        P = np.array(out).reshape(-1, 2)
    return P


def simpler(P, e):
    """fewer corners: no coast point moves more than e px (Douglas-Peucker)"""
    if len(P) < 5 or e <= 0:
        return P
    k = int(np.hypot(*(P - P[0]).T).argmax())
    P = np.vstack([P, P[:1]])
    keep = np.zeros(len(P), bool)
    keep[[0, k, len(P) - 1]] = True
    todo = [(0, k), (k, len(P) - 1)]
    while todo:
        i, j = todo.pop()
        if j - i < 2:
            continue
        a, d = P[i], P[j] - P[i]
        h = math.hypot(*d)
        q = P[i + 1:j] - a
        t = np.hypot(*q.T) if h < 1e-6 else np.abs(d[0] * q[:, 1] - d[1] * q[:, 0]) / h
        m = int(t.argmax())
        if t[m] > e:
            m += i + 1
            keep[m] = True
            todo += [(i, m), (m, j)]
    return P[keep][:-1]


def area(P):
    return abs((P[:, 0] * np.roll(P[:, 1], 1) - P[:, 1] * np.roll(P[:, 0], 1)).sum()) / 2


def outlines(polys, view, detail, smallest, box=(X0 - 60, X1 + 60, Y0 - 60, Y1 + 60)):
    """polygons in px of the frame: [(outer, [holes])]"""
    out = []
    for pol in polys:
        rings = []
        for i, r in enumerate(pol):
            far = np.abs((r[:, 0] - view.center[0] + 180) % 360 - 180) * math.cos(math.radians(view.center[1]))
            if i == 0 and min(far.min(), 180) > 60:
                break
            P = clip(np.stack(view(r[:, 0], r[:, 1]), 1), box)
            if len(P) < 3 or area(P) < smallest:
                if i == 0:
                    break
                continue
            P = simpler(P, detail)
            if len(P) >= 3:
                rings.append(P)
        if rings:
            out.append((rings[0], rings[1:]))
    return out


def fill(shapes, scale, box):
    """True/False picture, 'scale' pixels for each px of the frame"""
    im = Image.new("L", (round((box[1] - box[0]) * scale), round((box[3] - box[2]) * scale)), 0)
    d = ImageDraw.Draw(im)
    for outer, holes in shapes:
        for P, v in [(outer, 255)] + [(h, 0) for h in holes]:
            d.polygon([((x - box[0]) * scale, (y - box[2]) * scale) for x, y in P], fill=v)
    return im


def tidy(shapes, corner, close, smallest):
    """a simpler coast: narrow inlets are filled, thin spikes are cut, and the outline is made of straight pieces.
    It also heals the 180 degree cut that every world map has. Capes do not move more than 'corner' px"""
    pad = 60
    box = (X0 - pad, X1 + pad, Y0 - pad, Y1 + pad)
    m = np.asarray(fill(shapes, 1 / STEP, box)) > 0
    if not m.any():
        return []
    q = np.pad(m, 40, mode="edge")
    q = distance(~(distance(q, STEP) <= max(close, 6)), STEP) > max(close, 6)       # grow and shrink back: fills inlets
    q = distance(distance(~q, STEP) > 6, STEP) <= 6.5                                # shrink and grow back: cuts spikes
    q = np.pad(q[40:-40, 40:-40], 1)                                                 # the 1 px frame closes the outlines at the border
    lab, size = label(q)
    out = []
    for k in np.nonzero(size[1:] * STEP ** 2 >= smallest)[0] + 1:
        P = simpler((contour(lab == k) - .5) * STEP + [box[0], box[2]], corner)
        if len(P) > 2:
            out.append((P, []))
    return out


def shares(groups, view):
    """% of the frame that each side covers, and which edges it touches"""
    out = []
    for g in groups:
        m = np.asarray(fill(outlines(g, view, 0, 0, (-60, 1140, -60, 1980)), .25, (0, 1080, 0, 1920))) > 0
        e = [n for n, s in (("left", m[:, 0]), ("right", m[:, -1]), ("top", m[0]), ("bottom", m[-1])) if s.any()]
        out.append((100 * float(m.mean()), "+".join(e) or "none"))
    return out


# ------------------------------------------------------------------------------------------------ tools for the ground
def blur(a, sx, sy=None):
    """soft blur in points of the grid (with Fourier, so any size costs the same)"""
    sy = sx if sy is None else sy
    p = int(3 * max(sx, sy)) + 1
    b = np.pad(a, p, mode="edge")
    fy, fx = np.fft.fftfreq(b.shape[0])[:, None], np.fft.rfftfreq(b.shape[1])[None]
    g = np.exp(-2 * np.pi ** 2 * ((fx * sx) ** 2 + (fy * sy) ** 2))
    return np.fft.irfft2(np.fft.rfft2(b) * g, b.shape)[p:-p, p:-p].astype(np.float32)


def resize(a, size):
    return np.asarray(Image.fromarray(a.astype(np.float32)).resize(size, Image.BICUBIC))


def cloud(size, unit, seed, stretch=1.):
    """soft random hills, about -2..2. size = (wide, high) in px of the picture, unit = size of a hill in those px"""
    w, h = size
    f = max(1., unit / 4)
    m, n = int(w / f) + 4, int(h / f) + 4
    a = np.random.default_rng(seed).standard_normal((n, m)).astype(np.float32)
    a = blur(a, unit * stretch / f, unit / f)
    return resize(a / a.std(), size)


def distance(mask, step):
    """px of the frame from every point to the nearest True (jump flooding: close to exact, no extra packages)"""
    h, w = mask.shape
    if not mask.any():
        return np.full(mask.shape, 1e4, np.float32)
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    sy, sx = np.where(mask, Y, -1e5), np.where(mask, X, -1e5)
    best = (sy - Y) ** 2 + (sx - X) ** 2
    k = 2 ** math.ceil(math.log2(max(h, w) / 2))
    while k:
        for a in (-k, 0, k):
            for b in (-k, 0, k):
                if a or b:
                    cy, cx = np.roll(sy, (a, b), (0, 1)), np.roll(sx, (a, b), (0, 1))
                    d = (cy - Y) ** 2 + (cx - X) ** 2
                    m = d < best
                    best[m], sy[m], sx[m] = d[m], cy[m], cx[m]
        k //= 2
    return np.sqrt(best) * step


def ramp(v, at, colors):
    return np.stack([np.interp(v, at, [rgb(c)[i] for c in colors]) for i in range(3)], -1).astype(np.float32)


def smooth(v, a, b):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------------ the seabed (INVENTED)
def seabed(dA, dB, dAll, size, seed, leaves):
    """heights in units (0 = the coast, negative = down). dA, dB, dAll: distance to each side and to any land, in units"""
    U = UNIT / STEP
    n = lambda unit, k: cloud(size, unit * U, seed + k)
    ridge = lambda unit, k, p=1.5: (1 - np.minimum(np.abs(n(unit, k)) / 1.5, 1)) ** p
    gap = (dA + dB) / 2                                         # half of the width of the sea here
    off = np.abs((dA - dB) / 2 + .15 * n(.55, 3) + .06 * n(.2, 4))      # how far from the line halfway between both lands
    wide = np.clip(.52 * gap, .22, .8) * (1 + .18 * np.clip(n(.9, 5), -2, 2))
    channel = .95 / (1 + np.exp(np.minimum((off - wide) / (.2 * wide + .06), 40)))
    shore = 1 - np.exp(-(dAll / .30) ** 1.25)
    flat = np.clip(.24 + .10 * n(1.1, 11) + .055 * n(.42, 12) + .03 * n(.17, 13), .03, 1)
    sides = np.exp(-((off - .8 * wide) / (.5 * wide + .12)) ** 2)       # rough ground only on the sides of the channel
    some = blur((n(.5, 31) > .35).astype(np.float32), .18 * U)
    Z = -(flat * shore + channel * (1 - np.exp(-(dAll / .16) ** 1.5)))
    Z -= (.17 * ridge(.17, 21) * sides + .10 * ridge(.085, 22, 2) * sides * some + .035 * n(.07, 23) * some * sides) * shore
    Z += (.13 * n(.30, 33) + .08 * n(.13, 34) + .03 * n(.05, 35)) * shore * leaves      # bays for the last bit of sea
    return blur(np.minimum(Z, -.05 * np.clip(dAll / .05, 0, 1)), 1.1)


def main():
    a = sys.argv[1:]
    world = lands()
    if "--find" in a:
        q = simple(" ".join(a[a.index("--find") + 1:]).strip())
        return print("\n".join(f"{w['code']}  {w['name']}" for w in world if q in simple(w["name"]) or q == w["code"].lower()) or "nothing with that name")
    N, D = load(), 1. if "--quick" in a else 1.5
    A_all, A_main = pieces(N["place_a"], world, "place_a")
    B_all, B_main = pieces(N["place_b"], world, "place_b")
    names = {q.upper() for k in ("place_a", "place_b") for q in N[k]["countries"]}
    rest = [[points(r) for r in p] for w in world if w["code"] not in names for p in w["polygons"]]
    if {q.upper() for q in N["place_a"]["countries"]} & {q.upper() for q in N["place_b"]["countries"]}:
        # two islands or coasts of the same country: only the two pieces with a 'main' point get a color
        if not (N["place_a"].get("main") and N["place_b"].get("main")) or np.array_equal(A_main[0][0], B_main[0][0]):
            sys.exit("place_a and place_b are in the same country: give each one a 'main' point on a different piece of land")
        rest += [q for q in A_all if not any(np.array_equal(q[0], m[0]) for m in A_main + B_main)]
        A_all, B_all = A_main, B_main
    if N["crossing"] == "auto":
        a_, b_ = crossing(A_main, B_main)
    else:
        a_, b_ = N["crossing"]
    km = km_between(a_, b_)
    print(f"crossing: {a_[0]:.2f},{a_[1]:.2f} -> {b_[0]:.2f},{b_[1]:.2f} (lon,lat) = {km:.1f} km = {km / 1.609344:.1f} mi on this simplified coast")
    if km < 1:
        sys.exit("STOPPED: these lands touch, so there is no sea to measure between them. Choose two lands with water in the middle, or give 'main' in both places or two 'crossing' points")
    mid, at = middle(a_, b_), N["crossing_at"]

    # ---- turn: the crossing line climbs line_angle, but north never leaves the top half
    turn = N["turn"]
    if turn == "auto":
        v = View(mid, 0, 1080, (0, 0))
        (xa, ya), (xb, yb) = v(*a_), v(*b_)
        now = math.degrees(math.atan2(-(yb - ya), xb - xa))
        turn = (N["line_angle"] - now + 180) % 360 - 180
        if abs(turn) > 90 and abs(turn) - 90 > 15:
            print("NOTE: place_a is to the right of place_b. Swapping them in numbers.json gives a more natural frame")
        turn = max(-N["most_turn"], min(N["most_turn"], turn))
    # ---- zoom: both lands run off the frame and cover what was measured
    wide = N["km_wide"]
    if wide == "auto":
        best = None
        for w in km * np.geomspace(1.7, 12, 26):
            (s1, e1), (s2, e2) = shares((A_all, B_all), View(mid, turn, w, at))
            miss = abs(s1 - N["land_a_share"]) + abs(s2 - N["land_b_share"]) + 15 * (e1 == "none") + 15 * (e2 == "none") + 4 * abs(math.log(1080 * km / w / 285))
            if best is None or miss < best[0]:
                best = (miss, w)
        wide = float(best[1])
    view = View(mid, turn, wide, at)
    (sa, ea), (sb, eb) = shares((A_all, B_all), view)
    print(f"frame: {wide:.0f} km wide, turned {turn:.0f} degrees. place_a {sa:.1f}% (edges {ea}), place_b {sb:.1f}% (edges {eb})")
    for n, s, e in (("place_a", sa, ea), ("place_b", sb, eb)):
        if e == "none" or s < 8:
            print(f"WARN: {n} is only {s:.0f}% of the frame{' and floats in open sea' if e == 'none' else ''}. Make km_wide smaller (closer) or move crossing_at")

    # ---- shapes
    box, det, small = (X0, X1, Y0, Y1), N["coast_corner"], N["smallest_island"]
    extra = {s: [[np.array(q["points"], float)] for q in N.get("extra_islands", []) if q["side"] == s] for s in "ab"}
    S = {}
    for k, g in (("a", A_all), ("b", B_all), ("other", rest)):
        coast, own = outlines(g, view, 0, 0), outlines(extra.get(k, []), view, 0, 0)
        S[k] = tidy(coast, det, N["coast_smooth"], small)
        there = np.asarray(fill(S[k], 1 / STEP, box)) > 0
        over = [q for q in own if (there & (np.asarray(fill([q], 1 / STEP, box)) > 0)).any()]
        if over:                             # drawn by hand on top of real land: one single coast, no line inside
            S[k] = tidy(coast + over, det, N["coast_smooth"], small)
        S[k] += [q for q in own if not any(q is w for w in over)]
    size = (round((X1 - X0) * D), round((Y1 - Y0) * D))
    full = {k: np.asarray(fill(v, D, box)) > 0 for k, v in S.items()}
    low = {k: np.asarray(fill(v, 1 / STEP, box)) > 0 for k, v in S.items()}
    for M in (full, low):
        M["b"] = M["b"] & ~M["a"]
        M["other"] = M["other"] & ~M["a"] & ~M["b"]
    land, land_low = (M["a"] | M["b"] | M["other"] for M in (full, low))
    gs = land_low.shape[::-1]
    gx, gy = X0 + (np.arange(gs[0]) + .5) * STEP, Y0 + (np.arange(gs[1]) + .5) * STEP       # px of the frame
    shown = ((gx > 0) & (gx < 1080))[None] & ((gy > 0) & (gy < 1920))[:, None]
    far = np.array(N["sea_leaves_to"], float) / np.hypot(*N["sea_leaves_to"])
    toward = ((gx[None] - 540) * far[0] + (960 - gy[:, None]) * far[1]) / UNIT                     # how far to that corner, in units

    for n, q, p in (("place_a", low["a"], view(*a_)), ("place_b", low["b"], view(*b_))):
        near = q & (np.hypot(gx[None] - p[0], gy[:, None] - p[1]) < 24)
        if not near.any():
            print(f"WARN: the line ends in open sea next to {n}: that bit of land is too small to be drawn. Give {n} a 'main' point, or make smallest_island smaller")

    # ---- heights
    dA, dB, dAll = (distance(m, STEP) / UNIT for m in (low["a"], low["b"], land_low))
    Z = seabed(dA, dB, dAll, gs, N["seed"], np.exp(-((toward - 4.4) / 1.6) ** 2))
    sea_seen = shown & ~land_low & (dAll > .06)
    marks = np.percentile(Z[sea_seen], N["seabed_spread"])
    Zs = resize(blur(Z, 2.4), size)

    # ---- color of the seabed: by share, so that it has the same mix of light and dark as the measured frame
    col = ramp(Zs, marks, N["seabed_colors"]) * (1 + .018 * cloud(size, .24 * UNIT * D, 8) + .006 * cloud(size, .02 * UNIT * D, 9))[..., None]
    fine = Zs + .003 * cloud(size, .06 * UNIT * D, 71)
    hy, hx = np.gradient(fine)
    slope = np.hypot(hx, hy) + 1e-7
    out = resize(dAll, size)
    P = N["contour_step"]

    def contours(p, px):
        t = fine / p
        return np.clip(px * D / 2 + .5 - np.abs(t - np.round(t)) * p / slope, 0, 1) * np.clip((out - .05) / .04, 0, 1) * np.clip(slope * D / .0004, 0, 1)
    k = np.maximum(contours(P, N["contour_width"]) * np.clip(.44 + .17 * cloud(size, .7 * UNIT * D, 14), .12, .6), contours(P * 3, N["contour_width"] * 1.15) * .55)[..., None]
    col = col * (1 - k) + np.array(rgb(N["contour_color"]), np.float32) * k
    del hx, hy, slope, fine, k

    # ---- color of the lands (INVENTED): blotches + thin rivers, once natural and once tinted with light stripes
    u = UNIT * D
    many = lambda k, L, s=1.6: sum(w * cloud(size, e * u, k + i, s) for i, (e, w) in enumerate(L))
    blot = many(50, ((.42, .8), (.2, .5), (.09, .42), (.04, .3), (.018, .2)))
    blot /= blot.std()
    river = np.clip(1 - np.abs(cloud(size, .45 * u, 56) + .25 * cloud(size, .12 * u, 57)) / .022, 0, 1)
    L = np.clip(.45 - 1.25 * smooth(blot, .1, 1.1) + .5 * smooth(-blot, .2, 1.6) + .3 * many(100, ((.03, .6), (.012, .45))) - .6 * river, -1.7, 1.7)
    X = (X0 + (np.arange(size[0]) + .5) / D)[None].astype(np.float32)
    Yp = (Y0 + (np.arange(size[1]) + .5) / D)[:, None].astype(np.float32)
    t = math.radians(N["stripe_angle"])
    s = (X * math.sin(t) - Yp * math.cos(t)) / N["stripe_every"]
    stripe = np.clip(N["stripe_width"] * D / 2 + .5 - np.abs(s % 1 - .5) * N["stripe_every"] * D, 0, 1)[..., None] * N["stripe_opacity"]
    plain, tinted = ramp(L, (-1.7, 0, 1.7), N["land_plain"]), {}
    for q in "ab":
        c = ramp(L, (-1.7, 0, 1.7), N[f"land_{q}_colors"])
        tinted[q] = c * (1 - stripe) + 255 * stripe
    first, second = col.copy(), col
    first[land] = plain[land]
    second[land] = plain[land]
    for q in "ab":
        second[full[q]] = tinted[q][full[q]]
    del plain, tinted, stripe, L, blot

    # ---- the white line of the coast, drawn twice as big and reduced: no stairs
    im = Image.new("L", (size[0] * 2, size[1] * 2), 0)
    d = ImageDraw.Draw(im)
    for key, shapes in S.items():
        for outer, holes in shapes:
            for ring in [outer] + holes:
                Q = [((x - X0) * D * 2, (y - Y0) * D * 2) for x, y in ring]
                for i in range(len(Q)):
                    j = (i + 1) % len(Q)
                    r = max(1, round(N["coast_width"] * D * 2)) / 2
                    d.line([Q[i], Q[j]], fill=255 if key != "other" else 150, width=round(2 * r))
                    d.ellipse([Q[i][0] - r, Q[i][1] - r, Q[i][0] + r, Q[i][1] + r], fill=255 if key != "other" else 150)
    line = (np.asarray(im.resize(size, Image.BOX), np.float32) / 255)[..., None]
    white = np.array(rgb(N["coast_color"]), np.float32)
    os.makedirs("map", exist_ok=True)
    save = lambda v, n: Image.fromarray(np.uint8(np.clip(v, 0, 255))).save(f"map/{n}.png", compress_level=2)
    first, second = first * (1 - line) + white * line, second * (1 - line) + white * line
    save(first, "plain")
    save(second, "tinted")
    who = np.zeros((*land.shape, 3), np.uint8)                  # red = place_a, green = place_b: scene.py tints each one when it is named
    who[full["a"], 0] = who[full["b"], 1] = 255
    save(who, "sides")

    # ---- heights for the mesh: the lands are flat raised plates
    z = np.where(land_low, N["land_height"], Z)
    np.savez_compressed("map/heights.npz", x=((gx - 540) / UNIT).astype(np.float32), y=((960 - gy) / UNIT).astype(np.float32), z=blur(z, .7).astype(np.float32))
    pa, pb = ([float(v) for v in view(*q)] for q in (a_, b_))
    info = dict(crossing_lonlat=[a_, b_], crossing_px=[pa, pb], km=round(km, 2), miles=round(km / 1.609344, 2), center=mid, turn=round(float(turn), 2), km_wide=round(wide, 2), at=at,
                land_a_pct=round(sa, 1), land_b_pct=round(sb, 1), land_a_edges=ea, land_b_edges=eb, unit_px=UNIT, box_px=[X0, X1, Y0, Y1],
                note="Coasts: Natural Earth 1:50m. Seabed and land colors: invented illustration, not data")
    info["points_px"] = {json.dumps(q): [float(v) for v in view(*q)] for q in lonlats(N)}
    info["label_px"] = {q: spot(low[q], shown, gx, gy, N, N[f"place_{q}"]["label"], [pa, pb]) for q in "ab"}
    rng, floes = np.random.default_rng(N["seed"] + 5), []       # places for floating ice (only used if shots.json asks for it)
    for _ in range(9000):
        i, j, r = rng.integers(gs[0]), rng.integers(gs[1]), float(rng.uniform(.09, .42) ** 1.3)
        c = ((gx[i] - 540) / UNIT, (960 - gy[j]) / UNIT)
        if dAll[j, i] > r * .9 and all(math.hypot(c[0] - x, c[1] - y) > (r + q) * .97 for x, y, q in floes):
            floes.append((float(c[0]), float(c[1]), r))
    info["floes"] = [[round(v, 3) for v in f] for f in floes[:900]]
    json.dump(info, open("map/map.json", "w"), indent=1)
    pre = second[round(-Y0 * D):round((1920 - Y0) * D), round(-X0 * D):round((1080 - X0) * D)]
    im = Image.fromarray(np.uint8(np.clip(pre, 0, 255))).resize((540, 960), Image.LANCZOS)
    ImageDraw.Draw(im).line([tuple(v / 2 for v in pa), tuple(v / 2 for v in pb)], fill="#FCE150", width=6)
    im.save("map/preview.png")
    print("map/ is ready. Look at map/preview.png, then: make_signs.py")


def lonlats(N):
    """every lon,lat point that signs and lines use"""
    out = []
    for q in N["lines"]:
        out += [q["from"], q["to"]]
    out += [q["at"] for q in N["signs"]]
    return [q for q in out if isinstance(q, list)]


def spot(mask, shown, gx, gy, N, text, cross):
    """a good place for the name of a land: inside it, away from the edges, the captions and the measuring line"""
    f = font("Roboto-Italic-Variable.ttf", N["label_capital"] / .711, 800)
    w = f.getlength(text) + len(text) * N["label_spacing"] * f.size + 24
    h = N["label_capital"] * 1.2 + w * math.sin(math.radians(abs(N["label_turn"])))
    I = np.pad((mask & shown).astype(np.float64), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    a, b = max(1, round(w / 2 / STEP)), max(1, round(h / 2 / STEP))
    best, where, on = -9, [540, 960], 0
    for j in range(b, mask.shape[0] - b, 6):
        for i in range(a, mask.shape[1] - a, 6):
            x, y = gx[i], gy[j]
            if not (w / 2 + 24 < x < 1056 - w / 2 and 190 < y < 1560) or 1290 < y < 1480:
                continue
            c = (I[j + b, i + a] - I[j - b, i + a] - I[j + b, i - a] + I[j - b, i - a]) / (4 * a * b)
            near = min(math.hypot(x - q[0], y - q[1]) for q in cross + [[(cross[0][0] + cross[1][0]) / 2, (cross[0][1] + cross[1][1]) / 2]])
            v = c - .35 * max(0, 1 - near / (w / 2 + 130)) - .00012 * abs(y - 900)
            if v > best:
                best, where, on = v, [round(float(x)), round(float(y))], c
    if on < .97:
        print(f"NOTE: the name {text} does not fit inside its land ({100 * on:.0f}% of it does). Use a shorter name, a smaller km_wide, or your own 'at'")
    return where


if __name__ == "__main__":
    main()
