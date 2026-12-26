"""The 3D world with the flat cards in it. Runs inside Blender; never start it alone:

    python3 TOOLS/blender.py run scene.py -- --still renders/still_1.png                 the still described in numbers.json ("mine" > "still")
    python3 TOOLS/blender.py run scene.py -- --still renders/look.png --time 1.2         one moment of shots.json
    python3 TOOLS/blender.py run scene.py -- --frames renders/draft_1 [--from 0 --to 75] the movement of shots.json
    More: --scale 0.5 (540x960)  --samples 16  --engine eevee|cycles

How it works: the camera looks straight ahead, so the horizon is a flat line, and only the picture is shifted until that line falls on the measured
row. That way every row of the frame under the horizon is ONE distance on the ground: distance = focal x camera height / (row - horizon).
Positions are therefore written in px of the 1080x1920 frame, exactly as they are measured.
Next to a still it writes a .json with the place of every character, to use with measure.py compare --at."""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

import bl_kit as kit

sys.path.insert(0, os.getcwd())
from motion import Story  # noqa: E402

N = json.load(open("numbers.json", encoding="utf-8"))
MINE = N["mine"]
PLACE = MINE["place"]


def num(key):
    return N[key]["value"]


HORIZON, CAM_H, FOCAL, FEET = num("horizon"), num("camera_height"), num("camera_focal"), num("feet")
SKY_AT = 600.                                                         # meters: the painted sky stands there


def dist(row):
    return FOCAL * CAM_H / (row - HORIZON)


def ground(x, row):
    """point of the ground that is seen at that px"""
    d = dist(row)
    return (x - 540) / FOCAL * d, d


METER = dist(FEET) / FOCAL                                            # meters of 1 px of drawing, for size 1
GROW = num("chin") / 413                                              # how much bigger than the starting character (as in draw.py)


def lin(h):
    return np.array(kit.linear(h)[:3])


def ramp(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def waves(x, y, size, seed=0):
    """cheap soft noise, -1..1"""
    q, z = np.random.RandomState(seed), 0
    for _ in range(5):
        a, k = q.uniform(0, 6.28), size * q.uniform(.7, 1.7)
        z = z + np.sin(k * (x * math.cos(a) + y * math.sin(a)) + q.uniform(0, 6.28))
    return z / 5


ROWS = sorted((dist(max(r, HORIZON + 1)), c) for r, c in num("ground_rows"))


def ground_color(d):
    X, C = [r for r, _ in ROWS], np.array([lin(c) for _, c in ROWS])
    return np.stack([np.interp(np.asarray(d, float), X, C[:, k]) for k in range(3)], -1)


# ---------------------------------------------------------------- meshes with a color in every corner
def painted(name, lit=True):
    """material that shows those colors: lit = it receives light and shadow; not lit = the color is final"""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    a, s, o = t.nodes.new("ShaderNodeAttribute"), t.nodes.new("ShaderNodeBsdfDiffuse" if lit else "ShaderNodeEmission"), t.nodes.new("ShaderNodeOutputMaterial")
    a.attribute_name = "Col"
    t.links.new(a.outputs["Color"], s.inputs[0])
    t.links.new(s.outputs[0], o.inputs[0])
    return m


def big_mesh(name, V, F, C, mat, up=False):
    """like kit.mesh but fast for hundreds of thousands of points. up = lit as if it were flat ground"""
    F = np.asarray(F, np.int32)
    me, k = bpy.data.meshes.new(name), F.shape[1]
    me.vertices.add(len(V)); me.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, k, dtype=np.int32))
    me.update(calc_edges=True)
    me.validate(clean_customdata=False)
    a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.c_[np.clip(C, 0, 1), np.ones(len(V))].astype(np.float32).ravel())
    if up:
        me.normals_split_custom_set_from_vertices(np.tile(np.array([0, 0, 1.], np.float32), (len(V), 1)))
    me.materials.append(mat)
    return kit.link(bpy.data.objects.new(name, me))


def make_ground():
    x = np.r_[np.linspace(-190, -6, 50), np.linspace(-5.9, 5.9, 300), np.linspace(6, 190, 50)]
    y = np.r_[np.linspace(.8, 7, 260), np.linspace(7.05, 40, 160), np.geomspace(40.5, 520, 60)]
    X, Y = np.meshgrid(x, y)
    C = ground_color(Y) * (1 + .10 * waves(X, Y, 1.3, 1) + .03 * waves(X, Y, 5, 2) * (Y < 9) + .08 * waves(X * .25, Y, .35, 7) * ramp(16, 30, Y))[..., None]
    if PLACE.get("patch"):                                            # a worn patch: [x, row, half width m, half depth m, color]
        px, row, a, b, c = PLACE["patch"]
        cx, cy = ground(px, row)
        r = np.hypot((X - cx) / a, (Y - cy) / b) + .16 * waves(X, Y, 4, 3) + .07 * waves(X, Y, 13, 4)
        k = (1 - ramp(.45, 1.15, r))[..., None] * .85
        C = C * (1 - k) + lin(c) * (1 + .14 * waves(X, Y, 7, 8))[..., None] * k
    nx, ny = len(x), len(y)
    i, j = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1))
    a = (j * nx + i).ravel()
    big_mesh("ground", np.stack([X, Y, 0 * X], -1).reshape(-1, 3), np.stack([a, a + 1, a + nx + 1, a + nx], 1), C.reshape(-1, 3), painted("ground"), up=True)


GRASS = []                                                            # the grass that moves with the wind


def blades(name, P, h, w, base, middle, tip, seed, curve=.4, open_=None, wind=0.):
    """grass: each blade is a thin bent triangle. P = where it grows, h = height, w = width; colors are final (no shading)"""
    q, n = np.random.RandomState(seed), len(P)
    if not n:
        return
    a, lean = q.uniform(0, 6.283, n), q.uniform(.05, 1, n) ** 1.3 * curve * h
    dx, dy = np.cos(a) * lean, np.sin(a) * lean
    if open_ is not None:
        dx, dy = open_[:, 0] * h + dx * .25, open_[:, 1] * h + dy * .25
    g = q.normal(0, .5, n)
    sx, sy = np.cos(g), np.sin(g)
    V, C, T = [], [], []
    for t, k in ((0, 1.), (.36, .84), (.70, .48), (1, 0)):
        cx, cy, cz = P[:, 0] + dx * t ** 1.6, P[:, 1] + dy * t ** 1.6, h * t * (1 - .10 * t)
        c = base + (middle - base) * t / .5 if t < .5 else middle + (tip - middle) * (t - .5) / .5
        for s in ((-1, 1) if k else (0,)):
            V.append(np.stack([cx + s * sx * w * k / 2, cy + s * sy * w * k / 2, cz - .004], 1))
            C.append(c * (1 + .10 * s))
            T.append(np.full(n, t ** 1.6))
    V, C, T = np.stack(V, 1).reshape(-1, 3), np.stack(C, 1).reshape(-1, 3), np.stack(T, 1).ravel()
    b = np.arange(n)[:, None] * 7
    o = big_mesh(name, V, np.concatenate([b + f for f in ([0, 1, 3], [0, 3, 2], [2, 3, 5], [2, 5, 4], [4, 5, 6])]), C, painted(name, lit=False))
    o.visible_shadow = False
    if wind:                                                          # two shapes that, added with sine and cosine, make a wave that travels
        o.shape_key_add(name="still")
        phase = np.repeat(P[:, 0] * 2.2 + P[:, 1] * 1.3, 7)
        for f in (np.sin, np.cos):
            k = o.shape_key_add(name=f.__name__)
            k.slider_min, k.slider_max = -1, 1
            U = V.copy()
            U[:, 0] += wind * np.repeat(h, 7) * T * f(phase)
            k.data.foreach_set("co", U.astype(np.float32).ravel())
        GRASS.append(o)


def make_grass():
    q, more, wind = np.random.RandomState(4), PLACE.get("grass", 1.), PLACE.get("wind", 1.)
    lawn, base = dist(num("lawn_from")), lin(num("blade_base"))
    middle, tip = lin(num("blade_middle")), lin(num("blade_tip"))

    def border(x):
        return lawn + .22 * waves(x, x * 0, 3.4, 2) + .20 * waves(x, x * 0, 9, 5)
    if more:
        P = []                                                        # 1. the tall field behind: thick near the lawn, thinner far away
        for y in np.arange(lawn - .4, 34, .15):
            X = y * 560 / FOCAL + .8
            n = q.poisson(more * 620 * (7 / max(7, y)) ** 1.45 * (1 - .8 * float(ramp(18, 34, y))) * 2 * X * .15)
            P.append(np.stack([q.uniform(-X, X, n), q.uniform(y, y + .15, n)], 1))
        P = np.concatenate(P)
        P = P[P[:, 1] > border(P[:, 0])]
        n, y = len(P), P[:, 1]
        v = (q.uniform(.62, 1.34, n) * (1 + .26 * waves(P[:, 0], y, 1.6, 9) + .16 * waves(P[:, 0], y * .5, 5, 14)))[:, None]
        m, far = ground_color(np.maximum(y, dist(num("lawn_from") - 4))), ramp(6, 17, y)[:, None]
        blades("field", P, q.uniform(.09, .25, n) * (1 - .75 * ramp(12, 32, y)), q.uniform(.011, .019, n) * np.maximum(1, y / 7) ** .9,
               m * (.58 + .38 * far) * v, m * 1.06 * v, m * (2.25 - 1.10 * far) * v * [1.10, 1, .92], 1)
        x = q.uniform(-2.5, 2.5, 130)                                 # 2. sunlit tufts on the edge
        M = np.stack([x, border(x) + np.where(q.uniform(0, 1, 130) < .55, q.uniform(-.16, .06, 130), q.uniform(.1, .7, 130))], 1)
        P, h = [], []
        for a, b in M:
            n = q.randint(9, 18)
            P.append(np.stack([a + q.normal(0, .042, n), b + q.normal(0, .030, n)], 1)); h.append(q.uniform(.14, .35) * q.uniform(.4, 1, n))
        P, h = np.concatenate(P), np.concatenate(h)
        v = q.uniform(.85, 1.15, len(P))[:, None]
        blades("edge", P, h, q.uniform(.012, .021, len(P)), base * 1.7 * v, lin(num("edge_middle")) * v, lin(num("edge_tip")) * v, 6, .55, wind=.09 * wind)
    front = PLACE.get("front_grass", more)
    if front:                                                         # 3. tufts right in front of the camera, open like a fan
        q, last = np.random.RandomState(21), FOCAL * (CAM_H - .35) / (num("front_grass_top") - HORIZON)
        P, h, fan, tufts = [], [], [], 0
        while tufts < 74 * front:
            a, b = q.uniform(-1.05, 1.05), 1.55 + 1.30 * q.uniform(0, 1) ** .85
            if abs(a) > b * .40 + .12 or b > last + .06 + .50 * abs(a):
                continue
            tufts += 1
            n, u, tall = q.randint(4, 15), None, q.uniform(.16, .50)
            u = q.uniform(-1, 1, n)
            P.append(np.stack([a + u * tall * .24, b + q.normal(0, .025, n)], 1))
            h.append(tall * (1 - .35 * np.abs(u) ** 1.3) * q.uniform(.38, 1.10, n))
            fan.append(np.stack([u * .20 + q.normal(0, .17, n), q.normal(0, .12, n)], 1))
        P, h, fan = np.concatenate(P), np.concatenate(h), np.concatenate(fan)
        v = (q.uniform(.66, 1.32, len(P)) * (1 + .26 * ramp(-.4, .7, P[:, 0])))[:, None]
        blades("front", P, h, q.uniform(.007, .018, len(P)), base * v, middle * v, tip * v, 5, .5, fan, wind=.06 * wind)


def make_flowers():
    k = PLACE.get("flowers", 0)
    if not k:
        return
    q, V, F, C, c = np.random.RandomState(12), [], [], [], lin(PLACE.get("flower_color", "#ECD640"))
    near = [(x * (.34 * y), y, q.uniform(.12, .20)) for x, y in ((-.5, 1.62), (-.3, 1.7), (.25, 1.95), (.62, 1.75), (.8, 2.1), (-.85, 2.15))]
    D = [(*p, .031) for p in near] + [(x, y, q.uniform(.16, .24), .016 * (1 + .05 * y)) for x, y in zip(q.uniform(-3.2, 3.2, int(46 * k)), q.uniform(5.6, 12, int(46 * k)))]
    for x, y, z, r in D:
        b, a = len(V), q.uniform(0, 6)
        V += [(x, y, z)] + [(x + r * math.cos(a + i * .8976), y + .5 * r * math.sin(a + i * .8976), z + .15 * r * math.sin(a + i * 2)) for i in range(7)]
        F += [(b, b + 1 + i, b + 1 + (i + 1) % 7) for i in range(7)]
        C += [c * .8] + [c] * 7
    big_mesh("flowers", np.array(V), F, np.array(C), painted("flowers", lit=False)).visible_shadow = False


# ---------------------------------------------------------------- 3D things of the place. at = [x, row] in px of the frame, size in meters
def block(name, x0, x1, y0, y1, z0, z1, mat, at=(0, 0, 0)):
    V = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return kit.mesh(name, V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], mat, at)


def board(a, b, wide, thick, mat):
    """a plank from a to b"""
    a, b = Vector(a), Vector(b)
    d = b - a
    o = block("board", -d.length / 2, d.length / 2, -thick / 2, thick / 2, -wide / 2, wide / 2, mat, (a + b) / 2)
    o.rotation_euler = d.to_track_quat("X", "Z").to_euler()
    return o


def cone(x, y, z0, z1, r0, r1, mat, sides=20):
    V = [(r * math.cos(6.2832 * i / sides), r * math.sin(6.2832 * i / sides), z) for r, z in ((r0, z0), (r1, z1)) for i in range(sides)]
    F = [(i, (i + 1) % sides, sides + (i + 1) % sides, sides + i) for i in range(sides)] + [tuple(range(sides))[::-1], tuple(range(sides, 2 * sides))]
    return kit.mesh("cone", V, F, mat, (x, y, 0))


def lump(x, y, z, r, mat, flat=1., seed=0, rough=.12):
    """an uneven ball: tree tops, rocks, bushes"""
    u, v = np.meshgrid(np.linspace(0, 2 * math.pi, 28, endpoint=False), np.linspace(.02, math.pi - .02, 16))
    p = np.stack([np.cos(u) * np.sin(v), np.sin(u) * np.sin(v), np.cos(v)], -1).reshape(-1, 3)
    p = p * (1 + rough * waves(p[:, 0] * 3 + p[:, 2] * 2, p[:, 1] * 3, 1.3, seed))[:, None] * r * [1, 1, flat]
    o = kit.mesh("lump", p, [(j * 28 + i, (j + 1) * 28 + i, (j + 1) * 28 + (i + 1) % 28, j * 28 + (i + 1) % 28) for j in range(15) for i in range(28)], mat, (x, y, z))
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    return o


def fence(o):
    """from = [x, row] of its nearest visible post; vanish = x on the horizon it runs to; size = height"""
    q, m, (x0, y0), h = np.random.RandomState(7), kit.paint("wood", o.get("color", "#A98C66")), ground(*o["from"]), o.get("size", 1.12)
    k = (o["vanish"] - 540) / FOCAL
    P = [(x0 + k * (y - y0), y) for y in np.arange(y0 - 4.2, 75, 2.1)]
    for x, y in P:
        board((x, y, -.2), (x + q.normal(0, .015), y, h + q.uniform(-.03, .05)), .105, .105, m)
    for a, b in zip(P, P[1:]):
        for z in (.30, .59, .87):
            board((a[0] - .065, a[1], h * z + q.normal(0, .012)), (b[0] - .065, b[1], h * z + q.normal(0, .012)), .095, .03, m)


def tree(o):
    (x, y), s = ground(*o["at"]), o.get("size", 5)
    cone(x, y, 0, s * .45, s * .045, s * .03, kit.paint("trunk", o.get("trunk", "#6B4A32")))
    m = kit.paint("leaves", o.get("color", "#4F8A3C"))
    for i, (a, z, r) in enumerate(((0, .72, .27), (-.17, .58, .20), (.18, .60, .21), (.03, .52, .20))):
        lump(x + a * s, y - .05 * i, z * s, r * s, m, .85, i)


def pine(o):
    (x, y), s = ground(*o["at"]), o.get("size", 5)
    cone(x, y, 0, s * .25, s * .035, s * .03, kit.paint("trunk", o.get("trunk", "#6B4A32")))
    m, top = kit.paint("needles", o.get("color", "#3E6B52")), kit.paint("pine top", o.get("top", o.get("color", "#3E6B52")))
    for z0, z1, r in ((.15, .55, .23), (.38, .78, .18), (.60, 1., .13)):
        cone(x, y, z0 * s, z1 * s, r * s, .01, m)
        cone(x, y, (z0 + .55 * (z1 - z0)) * s, (z1 + .01) * s, r * s * .47, .01, top)


def rock(o):
    (x, y), s = ground(*o["at"]), o.get("size", .6)
    lump(x, y, s * .2, s, kit.paint("rock", o.get("color", "#8C8A86")), .62, o.get("seed", 3), .2)


def house(o):
    (x, y), s = ground(*o["at"]), o.get("size", 3)
    wall, roof, dark, light = kit.paint("wall", o.get("color", "#B4523C")), kit.paint("roof", o.get("roof", "#4A3A3E")), kit.paint("door", "#33262B"), kit.glow("window", o.get("window", "#FFE2A0"))
    w, h = .62 * s, .55 * s
    kit.mesh("walls", [(-w, 0, 0), (w, 0, 0), (w, 0, h), (0, 0, s), (-w, 0, h), (-w, s, 0), (w, s, 0), (w, s, h), (0, s, s), (-w, s, h)], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5), (0, 4, 9, 5), (1, 6, 7, 2)], wall, (x, y, 0))
    for k in (-1, 1):
        a, b = Vector((k * w * 1.15, 0, h - .15 * (s - h))), Vector((0, 0, s + .02 * s))
        kit.mesh("roof", [(*p, z) for p, z in (((a.x, -.12 * s), a.z), ((b.x, -.12 * s), b.z), ((b.x, 1.1 * s), b.z), ((a.x, 1.1 * s), a.z), ((a.x, -.12 * s), a.z + .07 * s), ((b.x, -.12 * s), b.z + .07 * s), ((b.x, 1.1 * s), b.z + .07 * s), ((a.x, 1.1 * s), a.z + .07 * s))],
                 [(0, 1, 5, 4), (4, 5, 6, 7), (0, 3, 2, 1), (0, 4, 7, 3), (2, 3, 7, 6)], roof, (x, y, 0))
    block("door", -.13 * s, .13 * s, -.03 * s, 0, 0, .36 * s, dark, (x, y, 0))
    for k in (-1, 1):
        block("window", k * .38 * s - .08 * s, k * .38 * s + .08 * s, -.02 * s, 0, .22 * s, .38 * s, light, (x, y, 0))


def sign(o):
    """a post with an empty board; write on it with a flat card if you need words"""
    (x, y), s, m = ground(*o["at"]), o.get("size", 1.6), kit.paint("sign", o.get("color", "#A98C66"))
    block("post", -.05, .05, 0, .08, 0, s, m, (x, y, 0))
    block("plate", -.42 * s, .42 * s, -.05, 0, .62 * s, .95 * s, m, (x, y, 0))


THINGS = dict(fence=fence, tree=tree, pine=pine, rock=rock, house=house, sign=sign)


# ---------------------------------------------------------------- light, sky, horizon
def light():
    el, az, amb = num("sun_elevation"), num("sun_azimuth"), num("ambient")
    # flat ground in full sun receives exactly 1: that is why its colors come out as they were measured
    # Eevee breaks a long soft shadow into lighter and darker steps: there the edge is hard, as in a drawing. Cycles keeps it a little soft
    kit.sun(el, az, (1 - amb) * math.pi / math.sin(math.radians(el)), "#FFFFFB", 1.2 if bpy.context.scene.render.engine == "CYCLES" else 0)
    kit.sky(num("ambient_color"), amb)
    for x, row, w in PLACE.get("unseen_posts", []):                   # posts behind the scene that only throw their long shadow on the lawn
        a = math.radians(az)
        gx, gy = ground(x, row)
        o = block("unseen post", -w / 2, w / 2, -w / 2, w / 2, 0, 1.45, kit.paint("unseen", "#444444"), (gx + 1.2 * math.sin(a), gy - 1.2 * math.cos(a), 0))
        o.visible_camera = False


def horizon_line():
    q = np.linspace(-230, 230, 400)
    top = 2.9 + .5 * waves(q, q * 0, .05, 4) + .35 * waves(q, q * 0, .35, 5)
    i = np.arange(399)
    V = np.concatenate([np.stack([q, 0 * q + 430, 0 * q - 1], 1), np.stack([q, 0 * q + 430, top], 1)])
    big_mesh("far line", V, np.stack([i, i + 1, i + 401, i + 400], 1), np.tile(lin(num("far_line")), (800, 1)), painted("far line", lit=False)).visible_shadow = False


def make_sky():
    k, m = SKY_AT / FOCAL, kit.picture("sky", "cards/sky.png")
    im = m.node_tree.nodes["picture"].image
    x, z0, z1 = im.size[0] / 2 * k, CAM_H - 50 * k, CAM_H + (im.size[1] - 50) * k
    o = kit.mesh("sky", [(-x, SKY_AT, z0), (x, SKY_AT, z0), (x, SKY_AT, z1), (-x, SKY_AT, z1)], [(0, 1, 2, 3)], m)
    u = o.data.uv_layers.new(name="uv")
    for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        u.data[i].uv = q
    o.visible_shadow = False
    return o


# ---------------------------------------------------------------- the flat cards
if not os.path.exists("cards/cards.json") or not os.path.exists("cards/sky.png"):
    sys.exit("no cards yet. First: python3 TOOLS/run.py draw.py")
ANCHORS = json.load(open("cards/cards.json", encoding="utf-8"))
UNDER = dict(person=[(20, 75, .6)], cow=[(0, 250, .5)], rider=[(-85, 75, .7), (-347, 80, .5)], picture=[(0, 90, .5)])      # soft shadow: x, half width in px, strength


def shadow_material(name, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    c, le, mr, em, tr, mx, o = (t.nodes.new("ShaderNode" + k) for k in ("TexCoord", "VectorMath", "MapRange", "Emission", "BsdfTransparent", "MixShader", "OutputMaterial"))
    le.operation = "LENGTH"
    for i, v in enumerate((.15, 1., strength, 0.)):
        mr.inputs[i + 1].default_value = v
    mr.name = "strength"
    em.inputs[0].default_value = kit.linear(num("shadow_tint"))
    L = t.links.new
    L(c.outputs["Object"], le.inputs[0]); L(le.outputs["Value"], mr.inputs[0]); L(mr.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    return m


class Player:
    """one character on the stage: a card for each of its drawings, only one visible, and its soft shadow"""

    def __init__(self, name):
        self.name, who = name, name.split("#")[0]
        if who not in MINE["cast"]:
            sys.exit(f"'{who}' is not in the cast of numbers.json")
        self.cards, self.under = {}, []
        for d in MINE["cast"][who]["drawings"]:
            key = f"{who}_{d}"
            if key not in ANCHORS:
                sys.exit(f"there is no card {key}: run draw.py first")
            a = ANCHORS[key]
            o = kit.card(f"{name} {d}", f"cards/{key}.png", a["h"] * METER, foot=1 - a["foot"][1])
            for v in o.data.vertices:                                 # its point (0, 0) goes to the origin, to stand and turn on it
                v.co.x += (.5 - a["foot"][0]) * a["w"] * METER
            o.visible_shadow = PLACE.get("cast_shadow", "contact") == "long"
            self.cards[d] = o
        for i, (x, w, s) in enumerate(UNDER.get(MINE["cast"][who]["draw"], [])):
            m = shadow_material(f"under {name} {i}", s)
            o = kit.mesh(f"under {name} {i}", [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], m)
            o.visible_shadow = False
            self.under.append((o, m, x, w, s))

    def put(self, c, order):
        if c and c["drawing"] not in self.cards:
            sys.exit(f"{self.name} has no drawing '{c['drawing']}': {', '.join(self.cards)}")
        for d, o in self.cards.items():
            o.hide_render = not c or c["hidden"] or d != c["drawing"]
        for o, *_ in self.under:
            o.hide_render = not c or c["hidden"]
        if not c:
            return
        d = dist(max(c["ground"], HORIZON + 3)) - .004 * order         # the later in the list, the nearer: no flicker between two cards on one row
        x, z = (c["x"] - 540) / FOCAL * d, CAM_H + (HORIZON - c["y"]) / FOCAL * d
        side = -1 if c["flip"] else 1
        o = self.cards[c["drawing"]]
        o.location = (x, d, z)
        o.rotation_euler = (0, math.radians(c["tilt"]), 0)             # the camera never turns: a card that looks straight at it keeps its measured shape
        o.scale = (c["size"] * c["sx"] * side, 1, c["size"] * c["sy"])
        up = max(0., z) / METER                                       # in the air: the shadow gets weaker
        for u, m, ux, w, s in self.under:
            u.location = (x + ux * side * METER * GROW * c["size"], d + .01, .006)
            u.scale = (w * METER * GROW * c["size"], .07 + .0004 * w, 1)
            m.node_tree.nodes["strength"].inputs[3].default_value = s / (1 + up / 90)

    def box(self, c):
        """the drawn part in px of the frame: left, top, right, bottom"""
        w = c["drawing"]
        a, o, cam = ANCHORS[f"{self.name.split('#')[0]}_{w}"], self.cards[w], bpy.context.scene.camera
        x0, y0, x1, y1 = a["ink"]
        fx, fy, f = a["foot"][0] * a["w"], a["foot"][1] * a["h"], cam.data.lens / 36 * kit.H
        P = [o.matrix_world @ Vector(((x - fx) * METER, 0, (fy - y) * METER)) for x in (x0, x1) for y in (y0, y1)]
        X = [540 + f * (p.x - cam.location.x) / p.y - cam.data.shift_x * kit.H for p in P]
        Y = [960 + f * (CAM_H - p.z) / p.y + cam.data.shift_y * kit.H for p in P]
        return [round(v) for v in (min(X), min(Y), max(X), max(Y))]


# ---------------------------------------------------------------- one moment of the Short
class Stage:
    def __init__(self, names):
        make_ground(); make_grass(); make_flowers(); light(); horizon_line()
        for t in PLACE.get("things", []):
            if t["kind"] not in THINGS:
                sys.exit(f"thing '{t['kind']}' does not exist: {', '.join(THINGS)}")
            THINGS[t["kind"]](t)
        self.sky, self.cam = make_sky(), kit.camera((0, 0, CAM_H), (0, 100, CAM_H), FOCAL / kit.H * 36)
        self.players = {n: Player(n) for n in names}

    def show(self, st, t):
        c, cam = st["camera"], self.cam
        z, (lx, ly) = c["zoom"], c["look"]
        cam.data.lens = FOCAL * z / kit.H * 36
        # the px "look" stays where it is while the lens closes in; the unit of the shift is the height of the frame
        sx, sy = c["shake"]
        cam.data.shift_x = ((540 - lx) * (1 - z) - sx) / kit.H if z != 1 or sx else 0
        cam.data.shift_y = ((ly + (HORIZON - ly) * z + sy) - 960) / kit.H
        cam.location.x = c["slide"]
        self.sky.location.x = PLACE.get("cloud_drift", 0) * t * SKY_AT / FOCAL + c["slide"]
        for o in GRASS:
            k = o.data.shape_keys.key_blocks
            k["sin"].value, k["cos"].value = math.cos(2 * math.pi * t / 2.6), math.sin(2 * math.pi * t / 2.6)
        for i, (n, p) in enumerate(self.players.items()):
            p.put(st["cards"].get(n), i)
        bpy.context.view_layer.update()


def still_state():
    S = dict(shots=[dict(name="still", start=0, end=1, cast=MINE["still"])])
    q = Story.__new__(Story)
    q.J, q.fps, q.words, q.horizon, q.feet = S, 30, None, HORIZON, FEET
    q.shots = [dict(S["shots"][0], actions=[])]
    return q.state(0)


def main():
    a = kit.args()

    def get(n, d=None):
        return a[a.index(n) + 1] if n in a else d
    if ("--still" in a) == ("--frames" in a):
        sys.exit(__doc__)
    kit.fresh()
    kit.render_setup(int(get("--samples", 16)), float(get("--scale", .5)), get("--engine", "eevee"))
    if "--still" in a and "--time" not in a:
        st, t = still_state(), 0.
        stage = Stage(st["cards"])
        stage.show(st, t)
    else:
        S = Story(numbers=N)
        stage = Stage(dict.fromkeys(n for s in S.shots for n in s["cast"]))
        if "--frames" in a:
            return kit.frames(get("--frames"), int(get("--from", 0)), min(S.frames, int(get("--to", S.frames))), lambda f: stage.show(S.state(f / S.fps), f / S.fps))
        t = float(get("--time"))
        st = S.state(t)
        stage.show(st, t)
    path = get("--still")
    kit.still(path)
    where = {n: dict(box=p.box(st["cards"][n]), feet=[round(st["cards"][n]["x"]), round(st["cards"][n]["y"])]) for n, p in stage.players.items() if n in st["cards"] and not st["cards"][n]["hidden"]}
    json.dump(where, open(os.path.splitext(path)[0] + ".json", "w"), indent=1)
    for n, w in where.items():
        print("KIT", n, "left, top, right, bottom:", w["box"])


main()
