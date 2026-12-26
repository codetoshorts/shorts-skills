"""The place: street, houses, shops, street furniture, cars and the strip of rooftops. What there is comes from "place" in numbers.json.

Across the street (y): 0 = near curb, 5 = far curb, 8.5 = front of the houses. Along the street (x): the middle of the picture is about x = 3."""
import math

from mathutils import Vector

import night_look as L
from night_look import LAMPS, N, ball, box, dot_paint, empty, glow, ink, lathe, letters, limb, oval, paint, polygon, shadow, shape, soft_paint, stretch
import bl_kit as kit

NEAR, FAR, FRONT = 0., 5., 8.5
LEFT, RIGHT = -45., 55.                             # the street goes on outside the picture, for other cameras
WALK = .13                                          # height of the sidewalk


# ---------------------------------------------------------------- ground
def street(crossing):
    """crossing = [x0, x1] of the zebra, or None"""
    flat = lambda x0, x1, y0, y1, z, c, line=0: polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], paint(c, "flat", pools=True), z=z, line=line)
    slab, joint = N["sidewalk"], N["sidewalk_joint"]
    flat(LEFT, RIGHT, NEAR, FAR, 0, N["asphalt"])
    shape([(LEFT, NEAR, .002), (RIGHT, NEAR, .002), (RIGHT, FAR, .002), (LEFT, FAR, .002)], [(0, 1, 2, 3)], dot_paint(N["asphalt_dots"], .40, N["asphalt_dots_spacing"], .22), colors=[(0, 0, 0, 1)] * 4)
    for y0, y1, b0, b1, rows in ((-14., NEAR, NEAR - .16, NEAR, [NEAR - .16 - 1.15 * k for k in range(1, 12)]), (FAR, FRONT, FAR, FAR + .16, [FAR + 1.41])):
        flat(LEFT, RIGHT, y0, y1, WALK, slab)
        box(LEFT, RIGHT, b0, b1, 0, WALK + .005, N["curb"], line=1.6, dots=0, pools=True)
        a, b = (y0, b0) if y0 < 0 else (b1, y1)
        joints = [((LEFT, y, WALK + .004), (RIGHT, y, WALK + .004)) for y in rows]
        joints += [((1.3 * k + .4, a, WALK + .004), (1.3 * k + .4, b, WALK + .004)) for k in range(int(LEFT / 1.3), int(RIGHT / 1.3))]
        ink(joints, 2.4, joint)
    skip = (-99., -99.)
    if crossing:
        x0, x1 = skip = crossing
        for y0, y1 in ((NEAR - 1.31, NEAR), (FAR, FAR + 1.41)):                     # lowered curb
            flat(x0, x1, y0, y1, WALK + .007, N["ramp"], 1.5)
        for k in range(5):
            y = NEAR + .30 + k * .96
            flat(x0, x1, y, y + .52, .006, N["crossing"])
    for k in range(int(LEFT / 2.6), int(RIGHT / 2.6)):                              # broken line in the middle, not near the crossing
        x = 2.6 * k + 1.2
        if x + 1.5 < skip[0] - 1.2 or x > skip[1] + 1.2:
            polygon([(x, 2.44), (x + 1.5, 2.44), (x + 1.5, 2.54), (x, 2.54)], paint("#d9d6cc", "flat"), z=.006)


# ---------------------------------------------------------------- houses
def window(x, z, w=1.25, h=1.85, lit=False, y=FRONT):
    box(x, x + w, y - .03, y + .01, z, z + h, N["lit_window"] if lit else "#191d2f", "flat" if lit else "wall", 1.6, dots=0)
    if lit:
        a, b = kit.linear(N["lit_window_top"]), kit.linear(N["lit_window_bottom"])
        shape([(x, y - .035, z), (x + w, y - .035, z), (x + w, y - .035, z + h), (x, y - .035, z + h)], [(0, 1, 2, 3)], soft_paint(), colors=[a, a, b, b])
    else:
        ink([((x + w / 2, y - .04, z), (x + w / 2, y - .04, z + h))], 4, "#2c3046")
    box(x - .1, x + w + .1, y - .17, y, z - .13, z, "#8c889c")
    box(x - .08, x + w + .08, y - .10, y, z + h, z + h + .10, "#7a768a")


def sign(x, text, color="#1f2236", letter="#f4ecca", z=3.27):
    w = .22 * len(text) + .55
    box(x - w / 2, x + w / 2, FRONT - .22, FRONT - .05, z - .25, z + .25, color, dots=0)
    letters(text, (x, FRONT - .235, z), .26, paint(letter, "flat"))


def awning(x0, x1, colors, z=2.62):
    n = max(3, round((x1 - x0 + .5) / .57) // 2 * 2 + 1)
    w = (x1 - x0 + .5) / n
    for k in range(n):
        box(x0 - .25 + k * w, x0 - .25 + (k + 1) * w, FRONT - 1.25, FRONT, z, z + .14, colors[k % 2], line=1.5, drop=.38, dots=.12)


def door(x, color="#4b3a2e", w=1.05):
    box(x, x + w, FRONT - .04, FRONT, WALK, 2.55, color)
    box(x - .15, x + w + .15, FRONT - .20, FRONT, 2.55, 2.76, "#8c889c")
    box(x - .20, x + w + .20, FRONT - .75, FRONT, WALK, .24, "#9a94a8")
    ball(.035, .035, .035, paint("#d9b65a", "person"), None, 1.2, (x + w - .15, FRONT - .08, 1.3))


def shop_window(x0, x1):
    box(x0, x1, FRONT - .05, FRONT, .62, 2.95, N["lit_window"], "flat", 1.8)
    n = max(1, round((x1 - x0) / 1.5))
    for k in range(1, n):
        x = x0 + (x1 - x0) * k / n
        box(x - .04, x + .04, FRONT - .09, FRONT - .05, .62, 2.95, "#6d6a78", line=1.2, dots=0)
    return [x0 + (x1 - x0) * (k + .5) / n for k in range(n)]


def laundromat(x0, x1, h):
    for x in shop_window(x0, x1):
        y = FRONT - .085
        box(x - .46, x + .46, FRONT - .075, FRONT - .05, .62, 1.72, "#b9bccb", line=1.5, dots=0)
        c = [Vector((x + .30 * math.cos(t), y, 1.08 + .30 * math.sin(t))) for t in (2 * math.pi * k / 28 for k in range(28))]
        polygon(c, paint("#2f4a6d", "flat"), line=2.6)
        polygon([Vector((x - .05, y - .004, 1.13)) + (p - Vector((x, y, 1.08))) * .6 for p in c], paint("#86b7d8", "flat"))
        polygon([(x - .34, y, 1.5), (x + .34, y, 1.5), (x + .34, y, 1.62), (x - .34, y, 1.62)], paint("#474a63", "flat"))


def shop(x0, x1, h):
    """a lit window with shelves; the goods are plain shapes in the colors you give"""
    goods = h.get("goods") or ["#8a4650", "#3f6f8c", "#b98a3e", "#5d7a55"]
    n = 0
    for x in shop_window(x0, x1):
        for z in (.78, 1.42):
            box(x - .58, x + .58, FRONT - .10, FRONT - .05, z - .05, z, "#7a5538", line=1.2, dots=0)
            for k in range(4):
                a, tall, c = x - .47 + .27 * k, (.40, .27, .46, .33)[(k + n) % 4], goods[(k + n) % len(goods)]
                if h.get("goods_shape") == "round":
                    P = [(a + .10 + .11 * math.cos(t), FRONT - .10, z + .12 + .12 * math.sin(t)) for t in (2 * math.pi * j / 20 for j in range(20))]
                    polygon(P, paint(c, "flat"), line=1.4)
                else:
                    box(a, a + .19, FRONT - .10, FRONT - .06, z, z + tall, c, "flat", 1.4)
            n += 1


def closed(x0, x1, h):
    box(x0, x1, FRONT - .05, FRONT, .62, 2.62, "#41414e", dots=.1)
    for k in range(8):
        box(x0, x1, FRONT - .085, FRONT - .05, .84 + .24 * k, .885 + .24 * k, "#8d8a9d", line=0, dots=0)
    box(x0, x1, FRONT - .10, FRONT, .60, .72, "#6b687c", dots=0)


GROUND = dict(laundromat=laundromat, shop=shop, closed=closed)


def house(h):
    """one building: x = [from, to], wall, what is on the ground floor, windows above"""
    x0, x1 = h["x"]
    box(x0, x1, FRONT, FRONT + 4, 0, 13, h["wall"])
    box(x0, x1, FRONT - .09, FRONT, WALK, .56, "#77738a", dots=.04)
    box(x0, x1, FRONT - .16, FRONT, 3.75, 4.02, "#76728a")
    kind = h.get("ground", "plain")
    if kind != "plain":
        if kind not in GROUND:
            raise SystemExit(f"ground '{kind}' does not exist. Choose: plain, {', '.join(GROUND)}")
        a, b = h.get("shop", [x0 + .5, x1 - .5])
        GROUND[kind](a, b, h)
        if h.get("awning"):
            awning(a, b, h["awning"])
    if h.get("sign"):
        sign(h.get("sign_x", (x0 + x1) / 2), h["sign"], h.get("sign_color", "#1f2236"), h.get("sign_letters", "#f4ecca"))
    if "door" in h:
        door(h["door"], h.get("door_color", "#4b3a2e"))
    for x in h.get("low_windows", []):
        window(x, 1.35, h=1.45)
    n = max(0, int((x1 - x0 - .4) / 2.45))
    lit = h.get("lit", "0")                         # "1010": which upper windows have light, from left to right, first floor first
    for k in range(2 * n):
        window(x0 + (x1 - x0) * (k % n + .5) / n - .62, 4.9 if k < n else 8.1, lit=lit[k % len(lit)] == "1")


def houses(L_):
    L_ = sorted(L_, key=lambda h: h["x"][0])
    for h in L_:
        house(h)
    walls = ("#342b46", "#30435d", "#3a3140")       # the street goes on with plain houses, for shots that look further
    x, k = L_[0]["x"][0], 0
    while x > LEFT:
        house(dict(x=[x - 7.5, x], wall=walls[k % 3], lit="0100100", low_windows=[x - 5.8]))
        x, k = x - 7.5, k + 1
    x = L_[-1]["x"][1]
    while x < RIGHT:
        house(dict(x=[x, x + 7.5], wall=walls[k % 3], lit="0010001", low_windows=[x + 3.]))
        x, k = x + 7.5, k + 1


# ---------------------------------------------------------------- things on the sidewalk
def lamp(x, y, o):
    """street lamp: a post, a six-sided glass, no glow around it. Its pool of light is painted on the ground"""
    total = N["lamp_low" if o.get("low") else "lamp_tall"] * L.BODY
    h, m = total - .74, lambda c: paint(c, "person", dots=0)

    def part(P, c, line=2., n=20):
        lathe(P, m(c), n, line=line, at=(x, y, WALK))
    part([(.13, 0), (.13, .30), (.09, .34)], "#22222d")
    part([(.045, .3), (.04, h)], "#2b2c3b", 1.6, 12)
    part([(.14, h - .02), (.28, h + .04)], "#22222d", 1.6, 6)
    lathe([(.27, h + .04), (.28, h + .44)], paint(N["lamp_glass"], "flat"), 6, line=1.6, at=(x, y, WALK))
    for k in range(6):
        a, z = math.pi / 3 * k, WALK + h
        ink([((x + .272 * math.cos(a), y + .272 * math.sin(a), z + .04), (x + .282 * math.cos(a), y + .282 * math.sin(a), z + .44))], 4.2, "#1a1a24")
    part([(.335, h + .43), (.335, h + .52), (.05, h + .72), (.02, h + .74)], "#1a1b23", 1.8, 8)


def bench(x, y, o):
    c = o.get("color", "#8f6442")
    for a in (x + .12, x + 1.45):
        box(a, a + .12, y - .42, y, WALK, .55, "#2c2c3a", dots=.1)
    box(x, x + 1.7, y - .46, y + .02, .55, .63, c)
    box(x, x + 1.7, y + .02, y + .09, .72, 1.18, c)
    ink([((x, y + .018, .95), (x + 1.7, y + .018, .95)), ((x, y - .22, .632), (x + 1.7, y - .22, .632))], 1.5)


def mailbox(x, y, o):
    c = o.get("color", "#5b4a86")
    for a in (x + .05, x + .42):
        for b in (y + .05, y + .38):
            box(a, a + .07, b, b + .07, WALK, .32, "#22222d", dots=0)
    box(x, x + .55, y, y + .5, .32, 1.05, c, dots=.2)
    n = 10
    P = [(y + .25 - .25 * math.cos(math.pi * k / n), 1.05 + .25 * math.sin(math.pi * k / n)) for k in range(n + 1)]
    shape([(a, *p) for a in (x, x + .55) for p in P], [(k, k + 1, n + 2 + k, n + 1 + k) for k in range(n)] + [tuple(range(n + 1))], paint(c), None, "mailbox")
    ink([((a, *P[k]), (a, *P[k + 1])) for a in (x, x + .55) for k in range(n)], 1.7)
    box(x + .08, x + .47, y - .03, y, .98, 1.10, "#1c1c28", line=1.3, dots=0)


def hydrant(x, y, o):
    c = o.get("color", "#8a7436")
    for P in ([(.17, 0), (.17, .07)], [(.115, .07), (.115, .50)], [(.155, .50), (.155, .56), (.12, .66), (.05, .73), (.04, .80)]):
        lathe(P, paint(c, "person", dots=0), 16, line=1.8, at=(x, y, WALK))
    for dx, dy in ((0, -1), (-1, 0)):
        stretch(limb(.055, .055, .19, paint(c, "person", dots=.3), None, 1.6), (x, y, .52), (x + dx * .2, y + dy * .2, .52))


def bin_(x, y, o):
    c = o.get("color", "#3f5a50")
    lathe([(.20, 0), (.235, .02), (.26, .74), (.24, .75)], paint(c, "person", dots=.2), 20, line=1.8, at=(x, y, WALK))
    lathe([(.285, .75), (.285, .80), (.20, .90), (.03, .94)], paint(c, "person", dots=0), 20, line=1.8, at=(x, y, WALK))
    ink([((x + .245 * math.cos(a), y + .245 * math.sin(a), WALK + .10), (x + .262 * math.cos(a), y + .262 * math.sin(a), WALK + .70)) for a in (2 * math.pi * k / 14 for k in range(14))], 1.4)


def tree(x, y, o):
    box(x - .45, x + .45, y - .45, y + .45, WALK, WALK + .03, "#2a2733", line=1.6, dots=0)
    lathe([(.11, 0), (.075, .4), (.06, 1.9)], paint("#4a3a3a", "person", dots=.2), 12, line=1.8, at=(x, y, WALK))
    c = o.get("color", "#2f5550")
    for dx, dy, z, r in ((0, 0, 2.55, .80), (.45, -.15, 2.25, .52), (-.48, .10, 2.30, .55), (.10, -.30, 3.10, .55)):
        ball(r, r, r * .9, paint(c, "person", dots=.25), None, 2., (x + dx, y + dy, z))


def stop(x, y, o):
    """bus stop: glass shelter with a bench"""
    for a in (x, x + 2.5):
        for b in (y - .05, y - 1.05):
            box(a - .04, a + .04, b - .04, b + .04, WALK, 2.35, "#33343f", dots=0)
    polygon([(x, y, .45), (x + 2.5, y, .45), (x + 2.5, y, 2.2), (x, y, 2.2)], paint("#8fb6cc", "flat", .22), line=1.6)
    box(x + .2, x + 1.9, y - .42, y - .10, .52, .60, "#6d6a78")
    box(x - .15, x + 2.65, y - 1.2, y + .08, 2.35, 2.47, o.get("color", "#3b4a6a"))
    box(x + 2.02, x + 2.42, y - .035, y - .02, .75, 1.9, N["lit_window"], "flat", 1.6)



THINGS = dict(lamp=lamp, bench=bench, mailbox=mailbox, hydrant=hydrant, bin=bin_, tree=tree, bus_stop=stop)


def things(L_):
    for o in L_:
        k = o["what"]
        if k == "parked_car":
            v = vehicle("parked car", "car", o.get("color", "#4e3249"), False)
            set_vehicle(v, o["at"], math.radians(o.get("facing", 0)), 0.)
        elif k in THINGS:
            THINGS[k](*o["at"], o)
        else:
            raise SystemExit(f"'{k}' does not exist. Choose: parked_car, {', '.join(THINGS)}")


# ---------------------------------------------------------------- cars. Their nose is at x = 0 and they look along +x
def side_body(profile, w, color, parent):
    """a side view (x, z) with width w"""
    n = len(profile)
    V = [(x, -w / 2, z) for x, z in profile] + [(x, w / 2, z) for x, z in profile]
    turn = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(profile, profile[1:] + profile[:1])) > 0
    F = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    shape(V, F if turn else [tuple(reversed(f)) for f in F], paint(color, dots=.12), parent, "body")
    ink([(V[i], V[(i + 1) % n]) for i in range(n)] + [(V[n + i], V[n + (i + 1) % n]) for i in range(n)] + [(V[i], V[n + i]) for i in range(n)], 2.2, parent=parent)


def wheel(parent, x, y, side, r):
    """side = -1 or 1: which side of the car it is on. Returns the part that turns"""
    axle = empty("axle", parent, (x, y, r))
    n, w = 28, .24
    for k, c, out in ((1., "#15151d", 0.), (.60, "#8f8fa0", .012), (.16, "#3d3d4b", .024)):
        P = [Vector((k * r * math.cos(t), side * (w / 2 + out), k * r * math.sin(t))) for t in (2 * math.pi * j / n for j in range(n))]
        polygon(P, paint(c, "flat"), axle, line=2.2)
        if not out:
            Q = [Vector((p.x, -p.y, p.z)) for p in P]
            shape(P + Q, [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)], paint("#101017", "flat"), axle, "tire")
    a = side * (w / 2 + .018)
    ink([((.55 * r * math.cos(t), a, .55 * r * math.sin(t)), (-.55 * r * math.cos(t), a, -.55 * r * math.sin(t))) for t in (.5, .5 + math.pi / 2)], 4, "#5d5d6d", axle)
    return axle


DARK = "#0e0f18"


def van_body(b, color, lit):
    long, w, wide = 4.7, 1.9, .95
    side_body([(0, .42), (0, 1.02), (-.42, 1.16), (-.78, 2.0), (-1.05, 2.12), (-long, 2.12), (-long, .42)], w, color, b)
    dark, shine = paint(DARK, "flat"), paint("#343a55", "flat")
    for s in (-1, 1):
        y = s * (wide + .012)
        polygon([(-.62, y, 1.20), (-.98, y, 1.90), (-1.62, y, 1.90), (-1.62, y, 1.20)], dark, b, line=2)
        polygon([(-.95, y + s * .002, 1.30), (-1.18, y + s * .002, 1.84), (-1.28, y + s * .002, 1.84), (-1.05, y + s * .002, 1.30)], shine, b)
        polygon([(-1.95, y, 1.25), (-1.95, y, 1.86), (-4.4, y, 1.86), (-4.4, y, 1.25)], dark, b, line=2)
        ink([((-1.72, y, .48), (-1.72, y, 2.06)), ((-.60, y, .48), (-.60, y, 1.20)), ((-.2, y, 1.06), (-4.65, y, 1.06)), ((-3.0, y, .48), (-3.0, y, 1.06))], 1.6, parent=b)
        a, c = sorted((y, y + s * .03))
        box(-1.62, -1.42, a, c, .92, .98, "#9a9aac", line=1.4, parent=b, dots=0)
        a, c = sorted((y, y + s * .20))
        box(-.72, -.55, a, c, 1.22, 1.50, "#33343f", parent=b, dots=0)              # mirror
        a, c = sorted((s * (wide - .30), s * (wide + .03)))
        box(-.24, .03, a, c, .62, .92, N["headlight"] if lit else "#8d8a80", "flat", 2, b)
    box(-.18, .10, -wide - .05, wide + .05, .30, .52, "#2a2a35", line=2, parent=b, dots=.1)
    polygon([(-.752, -.75, 2.004), (-.752, .75, 2.004), (-.42, .78, 1.20), (-.42, -.78, 1.20)], dark, b, line=2)
    ink([((.012, -.5, z), (.012, .5, z)) for z in (.67, .74, .81, .88)], 2., "#6d7088", b)
    x = -long - .012
    for y in (-.475, .475):
        polygon([(x, y - .36, 1.22), (x, y + .36, 1.22), (x, y + .36, 1.88), (x, y - .36, 1.88)], dark, b, line=2)
    ink([((x, 0, .48), (x, 0, 2.06))], 1.8, parent=b)
    for y in (-wide + .03, wide - .17):
        box(x - .03, x, y, y + .14, .74, 1.10, N["tail_light"], "flat", 1.6, b)
    box(x - .12, x + .02, -wide, wide, .30, .50, "#2a2a35", line=2, parent=b, dots=.1)
    return dict(axles=(-.85, -3.75), wide=wide, r=.36, long=long, lights=(.78, .69))


def car_body(b, color, lit):
    wide = .825
    side_body([(0, .38), (.02, .72), (-.95, .88), (-3.75, .90), (-3.8, .38)], 1.65, color, b)
    side_body([(-1.0, .88), (-1.55, 1.38), (-3.0, 1.40), (-3.55, .90)], 1.45, color, b)
    dark = paint("#12131d", "flat")
    for s in (-1, 1):
        y = s * .737
        polygon([(-1.28, y, .93), (-1.66, y, 1.31), (-2.2, y, 1.31), (-2.2, y, .93)], dark, b, line=1.8)
        polygon([(-2.32, y, .93), (-2.32, y, 1.31), (-2.94, y, 1.32), (-3.3, y, .93)], dark, b, line=1.8)
        y = s * .837
        ink([((-1.25, y, .42), (-1.25, y, .86)), ((-2.26, y, .42), (-2.26, y, .87)), ((-3.2, y, .42), (-3.2, y, .88))], 1.5, parent=b)
        a, c = sorted((s * .42, s * .72))
        box(-3.86, -3.76, a, c, .60, .74, N["tail_light"], "flat", 1.5, b)
        a, c = sorted((s * .44, s * .80))
        box(-.10, .05, a, c, .54, .69, N["headlight"] if lit else "#8d8a80", "flat", 1.6, b)
    e = .012                                        # windshield and rear window, just outside the body
    polygon([(-1.06 + e, -.62, .935 + e), (-1.06 + e, .62, .935 + e), (-1.50 + e, .60, 1.335 + e), (-1.50 + e, -.60, 1.335 + e)], dark, b, line=1.8)
    polygon([(-3.50 - e, -.62, .945 + e), (-3.05 - e, -.60, 1.355 + e), (-3.05 - e, .60, 1.355 + e), (-3.50 - e, .62, .945 + e)], dark, b, line=1.8)
    return dict(axles=(-.75, -3.0), wide=wide, r=.31, long=3.8, lights=(.62, .62))


def vehicle(name, kind, color, lit=True):
    """kind: van or car. No make, no plate"""
    if kind not in ("van", "car"):
        raise SystemExit(f"follower kind '{kind}' does not exist. Choose: van, car, person, none")
    root = empty(name)
    b = empty("body", root)
    k = (van_body if kind == "van" else car_body)(b, color, lit)
    shadow(oval(-k["long"] / 2, -.3, k["long"] * .64, 1.40 if kind == "van" else 1.15, .010), root)
    k.update(root=root, body=b, wheels=[wheel(root, x, s * (k["wide"] - .08), s, k["r"]) for x in k["axles"] for s in (-1, 1)], glows=[])
    if lit:
        k["glows"] = [(s, glow(.54, "#ffeaa0", N["headlight_glow"])) for s in (-1, 1)]
    return k


def set_vehicle(v, at, heading, meters):
    """at = where the nose is. meters = distance driven: it turns the wheels"""
    d = Vector((math.cos(heading), math.sin(heading), 0))
    side = Vector((-d.y, d.x, 0))
    v["root"].location, v["root"].rotation_euler = (*at, 0), (0, 0, heading)
    for w in v["wheels"]:
        w.rotation_euler = (0, meters / v["r"], 0)
    z, out = v["lights"]
    for s, g in v["glows"]:
        seen = max(0., -L.view.F.dot(side * s), -L.view.F.dot(d))                   # a light on the hidden side does not glow
        g.location = Vector((*at, z)) + side * s * (out + .2) - d * .05 - L.view.F * .8
        g.rotation_euler, g.scale = L.view.camera.rotation_euler, (min(1., 2.2 * seen) + .001,) * 3


# ---------------------------------------------------------------- rooftops at the bottom of the frame
def rooftops(L_):
    """dark houses close to the camera. They stay on the glass: corner = pixel of the near corner of the roof, depth = meters towards you"""
    out = []
    back = empty("rooftops back")
    polygon([(-600, -1000, 0), (600, -1000, 0), (600, 960 - N["rooftops_from"] + 40, 0), (-600, 960 - N["rooftops_from"] + 40, 0)], paint("#1b1a29", "flat", strip=True), back)
    for r in L_:
        e, (w, d) = empty("rooftop"), r["size"]
        box(0, w, 0, d, -9, 0, r["wall"], line=.8, parent=e, strip=True, dots=.05)
        shape([(0, 0, .004), (w, 0, .004), (w, d, .004), (0, d, .004)], [(0, 1, 2, 3)], paint(r["roof"], "flat", strip=True), e, "roof")
        ink([((0, 0, .01), (w, 0, .01)), ((0, 0, 0), (0, 0, -9))], .9, parent=e, strip=True)
        for x, down, lit in r.get("windows", []):
            box(x, x + 1.3, -.05, 0, -down - 1.65, -down, N["rooftop_lit"] if lit else "#1a1e32", line=0, parent=e, strip=True, dots=0)
        out.append((e, r["corner"], r["depth"]))
    return dict(houses=out, back=back)


def set_rooftops(R, S0):
    v = L.view
    near = 960 / v.S / math.tan(math.radians(v.tilt)) + .5                          # just in front of the street at the bottom of the frame
    push = max(0., near - 16.2)
    for e, (x, y), depth in R["houses"]:
        e.location, e.scale = v.world(x, y, depth + push), (S0 / v.S,) * 3
    R["back"].location, R["back"].rotation_euler, R["back"].scale = v.world(540, 960, near), v.camera.rotation_euler, (1 / v.S,) * 3
