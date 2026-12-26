"""The map in Blender. Every size and color comes from numbers.json, every moment from shots.json.

python3 TOOLS/blender.py run scene.py -- --still renders/still_1.png              the key picture ("still" in shots.json)
python3 TOOLS/blender.py run scene.py -- --still renders/t.png --time 7,8,9       those moments of the video: t_07.00.png ...
python3 TOOLS/blender.py run scene.py -- --frames renders/draft_1 [--from 0 --to 90] [--step 1]
Options for all: --scale .5  --samples 16  --engine eevee|cycles  --caption captions_png/cap_00030.png (only for stills)

Next to every still there is a .json with the place of each thing in px of 1080x1920."""
import argparse
import json
import math
import os

import bpy
import numpy as np
from mathutils import Vector

import sys
sys.path.insert(0, os.getcwd())
import bl_kit as kit  # noqa: E402
import motion  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("--still"); p.add_argument("--time"); p.add_argument("--caption")
p.add_argument("--frames"); p.add_argument("--from", type=int, default=0, dest="first"); p.add_argument("--to", type=int); p.add_argument("--step", type=int, default=1)
p.add_argument("--scale", type=float, default=.5); p.add_argument("--samples", type=int, default=16); p.add_argument("--engine", default="eevee")
o = p.parse_args(kit.args())
if not (o.still or o.frames):
    raise SystemExit("say what to make: --still renders/still_1.png or --frames renders/draft_1")

N, U = motion.NUMBERS, motion.UNIT
for need, maker in (("map/map.json", "make_map.py"), *((f"signs/{q['id']}.png", "make_signs.py") for q in N["signs"])):
    if not os.path.exists(need):
        raise SystemExit(f"{need} is missing. First: python3 TOOLS/run.py {maker}")
    if os.path.getmtime(need) < os.path.getmtime("numbers.json"):
        print(f"WARN numbers.json is newer than {need}: run {maker} again if you changed the place, a color or a text")
MAP = json.load(open("map/map.json"))
SIZES = json.load(open("signs/sizes.json"))
kit.fresh()
kit.render_setup(o.samples, o.scale, o.engine)


def world(px):
    return (px[0] - 540) / U, (960 - px[1]) / U


# ---------------------------------------------------------------- materials
def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, m.node_tree.nodes.new, m.node_tree.links.new


def ground():
    """the plain map and the tinted map, mixed for each land by two numbers that move in time"""
    m, new, link = material("ground")
    pos, move = new("ShaderNodeNewGeometry"), new("ShaderNodeMapping")
    x0, x1, y0, y1 = MAP["box_px"]
    w, h = (x1 - x0) / U, (y1 - y0) / U
    move.inputs["Scale"].default_value = (1 / w, 1 / h, 1)
    move.inputs["Location"].default_value = (-(x0 - 540) / U / w, -(960 - y1) / U / h, 0)
    link(pos.outputs["Position"], move.inputs[0])

    def image(name, data=False):
        i = new("ShaderNodeTexImage")
        i.image = bpy.data.images.load(os.path.abspath(f"map/{name}.png"))
        i.extension = "EXTEND"
        if data:
            i.image.colorspace_settings.name = "Non-Color"
        link(move.outputs[0], i.inputs[0])
        return i.outputs[0]
    split = new("ShaderNodeSeparateColor")
    link(image("sides", True), split.inputs[0])
    total, knobs = None, {}
    for k, q in enumerate("ab"):
        mul = new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        link(split.outputs[k], mul.inputs[0])
        knobs[q] = mul.inputs[1]
        if total:
            add = new("ShaderNodeMath")
            link(total, add.inputs[0]); link(mul.outputs[0], add.inputs[1])
            total = add.outputs[0]
        else:
            total = mul.outputs[0]
    mix, soft, out = new("ShaderNodeMixRGB"), new("ShaderNodeBsdfDiffuse"), new("ShaderNodeOutputMaterial")
    link(total, mix.inputs[0]); link(image("plain"), mix.inputs[1]); link(image("tinted"), mix.inputs[2])
    link(mix.outputs[0], soft.inputs[0]); link(soft.outputs[0], out.inputs[0])
    return m, knobs


def water():
    """flat color with big soft stains: no waves, no shine"""
    m, new, link = material("water")
    pos, noise, ramp, glow, out = (new(q) for q in ("ShaderNodeNewGeometry", "ShaderNodeTexNoise", "ShaderNodeValToRGB", "ShaderNodeEmission", "ShaderNodeOutputMaterial"))
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = .42, 2.
    for e, at, c in zip(ramp.color_ramp.elements, (.33, .66), N["sea_colors"]):
        e.position, e.color = at, kit.linear(c)
    link(pos.outputs["Position"], noise.inputs["Vector"]); link(noise.outputs[0], ramp.inputs[0])
    link(ramp.outputs[0], glow.inputs[0]); link(glow.outputs[0], out.inputs[0])
    return m


# ---------------------------------------------------------------- shapes
def grid(name, x, y, z, mat):
    """sheet of squares with a height at every point"""
    h, w = z.shape
    v = np.empty((h * w, 3), np.float32)
    v[:, 0], v[:, 1], v[:, 2] = np.tile(x, h), np.repeat(y, w), z.ravel()
    a = (np.arange(h - 1)[:, None] * w + np.arange(w - 1)[None]).ravel()
    f = np.stack([a, a + w, a + w + 1, a + 1], 1).astype(np.int32)              # y goes down, so this order looks up
    d = bpy.data.meshes.new(name)
    d.vertices.add(len(v)); d.vertices.foreach_set("co", v.ravel())
    d.loops.add(f.size); d.loops.foreach_set("vertex_index", f.ravel())
    d.polygons.add(len(f)); d.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32))
    d.update(calc_edges=True)
    d.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    d.materials.append(mat)
    q = kit.link(bpy.data.objects.new(name, d))
    q.visible_shadow = False                                                    # no long hard shadows on the seabed
    return q


H = np.load("map/heights.npz")
LIFT = N["relief"]
paint, KNOBS = ground()
grid("ground", H["x"], H["y"], H["z"] * LIFT, paint)
sx, sy = np.linspace(H["x"][0], H["x"][-1], 90, dtype=np.float32), np.linspace(H["y"][0], H["y"][-1], 120, dtype=np.float32)
SEA = grid("sea", sx, sy, np.zeros((120, 90), np.float32), water())
gx, gy = np.tile(sx, 120), np.repeat(sy, 90)
far = np.array(N["sea_leaves_to"], float) / math.hypot(*N["sea_leaves_to"])
TOWARD = gx * far[0] + gy * far[1]
FULL = -.012


def set_sea(k):
    """k = 0: full. k = 1: a slanted sheet that only reaches the corner 'sea_leaves_to'. The slant is a drawing trick, not real water"""
    left, slant = N["sea_left"]
    dry = (left + slant * (TOWARD - 5.2)) * LIFT
    z = np.minimum(FULL + (dry - FULL) * k, FULL)
    v = np.empty(len(gx) * 3, np.float32)
    v[0::3], v[1::3], v[2::3] = gx, gy, z
    SEA.data.vertices.foreach_set("co", v)
    SEA.data.update()


# ---- light: soft sun from the upper left, plus the sky
light = kit.sun(N["sun_height"], N["sun_side"], N["sun_strength"], "#FFF7EB", 12)
light.data.use_shadow = False
kit.sky("#DBEBFF", N["sky_strength"])

# ---- camera. Signs and lines hang from it, so a px is always a px
cam = kit.camera((0, 0, 9), (0, .1, 0), lens=18 / math.tan(math.radians(N["lens_degrees"] / 2)))
cam.data.clip_start = .05


def px_size(depth):
    return 2 * depth * math.tan(math.radians(N["lens_degrees"] / 2)) / 1920


def stuck(name, png, depth, keep=False):
    """a picture glued to the glass of the camera"""
    m = kit.picture(name, png)
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"                                     # clean soft shadows instead of grain
    w, h = m.node_tree.nodes["picture"].image.size
    s = px_size(depth)
    c = kit.mesh(name, [(-w / 2 * s, -h / 2 * s, 0), (w / 2 * s, -h / 2 * s, 0), (w / 2 * s, h / 2 * s, 0), (-w / 2 * s, h / 2 * s, 0)], [(0, 1, 2, 3)], m, (0, 0, -depth), cam)
    uv = c.data.uv_layers.new(name="uv")
    for k, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[k].uv = q
    return c


SIGNS = {q["id"]: (stuck(q["id"], f"signs/{q['id']}.png", .50 + .002 * i), q) for i, q in enumerate(N["signs"])}
LINES = {}
for i, q in enumerate(N["lines"]):
    parts = []
    for name, extra, color, depth in (("edge", N["line_edge"], N["line_edge_color"], .64), ("core", 0, N["line_color"], .62)):
        parts.append((kit.mesh(f"{q['id']} {name}", [(0, 0, 0)] * 34, [tuple(range(34))], kit.glow(f"{q['id']} {name}", color), (0, 0, 0), cam), N["line_width"] / 2 + extra, depth + .004 * i))
    LINES[q["id"]] = (parts, q)


def set_line(parts, a, b):
    """thick line with round ends from px a to px b; always the same thickness on the screen"""
    t = math.atan2(-(b[1] - a[1]), b[0] - a[0])
    for ob, r, depth in parts:
        s, v = px_size(depth), []
        for (x, y), start in ((b, -90), (a, 90)):
            for k in range(17):
                w = t + math.radians(start + 180 * k / 16)
                v += [(x - 540 + r * math.cos(w)) * s, (960 - y + r * math.sin(w)) * s, -depth]
        ob.data.vertices.foreach_set("co", v)
        ob.data.update()


# ---- floating ice: flat plates that drift with the current
FLOES = []
if any(q["do"] == "ice" for q in motion.SHOTS["actions"]) or motion.SHOTS["still"].get("ice"):
    rng = np.random.default_rng(N["seed"] + 6)
    for x, y, r in MAP["floes"]:
        n = int(rng.integers(6, 10))
        w = np.sort(np.linspace(0, 2 * np.pi, n, endpoint=False) + rng.uniform(-.25, .25, n))
        k = r * rng.uniform(.78, 1.08, n)
        FLOES.append((x, y, np.c_[k * np.cos(w), k * np.sin(w)], rng.uniform(-.1, .1), rng.uniform(.75, 1.25), rng.uniform(0, .5)))
    faces, n = [], 0
    for q in FLOES:
        faces.append(tuple(range(n, n + len(q[2]))))
        n += len(q[2])
    ICE = [kit.mesh(f"ice {c}", [(0, 0, 0)] * n, faces, kit.glow(f"ice {c}", c)) for c in N["ice_colors"]]


def set_ice(amount, t):
    for i, ob in enumerate(ICE):
        ob.hide_render = amount <= 0
        v = []
        for x, y, shape, spin, speed, late in FLOES:
            s = motion.clamp((amount - late) / .5)
            c, d = math.cos(spin * t), math.sin(spin * t)
            q = shape @ np.array([[c, d], [-d, c]]) * s
            q = q + [x + N["ice_drift"][0] * speed * t, y + N["ice_drift"][1] * speed * t] + (np.array([.018, -.022]) if i == 0 else 0)
            v.append(np.c_[q, np.full(len(q), -.010 + .004 * i)])
        ob.data.vertices.foreach_set("co", np.concatenate(v).astype(np.float32).ravel())
        ob.data.update()


# ---------------------------------------------------------------- one moment
def where(q, s):
    """a point of a sign or line -> px of the map seen from the top camera"""
    a, b = MAP["crossing_px"]
    if isinstance(q, list):
        return MAP["points_px"][json.dumps(q)]
    if q == "crossing":
        return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
    return dict(a=a, b=b, land_a=MAP["label_px"]["a"], land_b=MAP["label_px"]["b"])[q]


BOXES = {}
WARNED = set()


def show(s):
    at, look = motion.place_camera(s["camera"])
    cam.location = at
    kit.aim(cam, look)
    for q in "ab":
        KNOBS[q].default_value = s["tint"][q]
    set_sea(s["drained"])
    if FLOES:
        set_ice(s["ice"], s["drift"])
    on = lambda px: motion.project(at, look, (*world(px), .02))
    BOXES.clear()
    for i, (parts, q) in LINES.items():
        k = s["lines"].get(i, 0.)
        for part in parts:
            part[0].hide_render = k <= .001
        if k > .001:
            a, b = on(where(q["from"], s)), on(where(q["to"], s))
            e = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
            set_line(parts, a, e)
            BOXES[i] = dict(line_from=[round(v) for v in a], line_to=[round(v) for v in e], angle=round(math.degrees(math.atan2(a[1] - b[1], b[0] - a[0])), 1))
    for i, (ob, q) in SIGNS.items():
        k = s["signs"].get(i, 0.)
        ob.hide_render = k <= .01
        if k > .01:
            x, y = on(where(q["at"], s))
            x, y, d = x + q.get("move", [0, 0])[0], y + q.get("move", [0, 0])[1], -ob.location.z
            w, h = SIZES[i]
            if 0 < x < 1080 and 0 < y < 1920:                                   # a sign near the border moves in, so that it can be read
                x, y = min(max(x, 40 + w / 2), 1040 - w / 2), min(max(y, 60 + h / 2), 1860 - h / 2)
            ob.location = ((x - 540) * px_size(d), (960 - y) * px_size(d), -d)
            ob.scale = (k, k, 1)
            BOXES[i] = dict(center=[round(x), round(y)], box=[round(x - w / 2), round(y - h / 2), round(x + w / 2), round(y + h / 2)])
            if k == 1 and not (30 < x < 1050 and 40 < y < 1880) and i not in WARNED:
                WARNED.add(i)
                print(f"WARN the sign '{i}' leaves the frame: {x:.0f},{y:.0f}")
    # does the camera see beyond the edge of the map?
    r, u, f = motion.axes(at, look)
    g = math.tan(math.radians(N["lens_degrees"] / 2))
    x0, x1, y0, y1 = MAP["box_px"]
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        d = [f[k] + r[k] * a * g * 9 / 16 + u[k] * b * g for k in range(3)]
        k = -at[2] / d[2] if d[2] < 0 else 1e9
        x, y = 540 + (at[0] + d[0] * k) * U, 960 - (at[1] + d[1] * k) * U
        if not (x0 <= x <= x1 and y0 <= y <= y1) and "map" not in WARNED:
            WARNED.add("map")
            print("WARN this camera sees beyond the edge of the map: use a smaller distance, an angle closer to 90, or another 'look'")


def one(path, s):
    show(s)
    kit.still(path)
    info = dict(things=BOXES, land_a_pct=MAP["land_a_pct"], land_b_pct=MAP["land_b_pct"], camera=dict(zip(("look_x", "look_y", "distance", "angle", "turn"), s["camera"])))
    json.dump(info, open(os.path.splitext(path)[0] + ".json", "w"), indent=1)


if o.still:
    if o.caption:
        stuck("caption", o.caption, .45)
    if o.time:
        T = [float(t) for t in o.time.split(",")]
        a, b = os.path.splitext(o.still)
        for t in T:
            one(o.still if len(T) == 1 else f"{a}_{t:05.2f}{b}", motion.state(t * motion.FPS))
    else:
        one(o.still, motion.key_still())
if o.frames:
    kit.frames(o.frames, o.first, o.to or motion.last_frame(), lambda f: show(motion.state(f)), o.step)
