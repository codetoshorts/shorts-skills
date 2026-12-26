"""The places: light, sky, ground, houses, trees and props. Runs inside Blender. Everything comes from numbers.json > place.

x = pixel column of the 1080x1920 frame. depth 1 = where the hero stands, 2 = twice as far from the camera. So a thing goes where you point at it.
A new kind of place is one more function in PLACES; a new prop, one more in PROPS."""
import math
import random

import bpy
import bl_kit as kit
from mathutils import Vector

from blocks import block, disc, empty, paint, rounded, turned
from look import H, T

U = T / 1.823                                             # the props were drawn next to a torso of 1.823 m


# ------------------------------------------------------------------ light and sky
def light(look, indoor=False):
    n = look.n
    kit.sun(n("sun_elevation"), n("sun_azimuth"), n("sun_strength"), n("sun_color"), n("sun_softness"))
    w = bpy.context.scene.world
    w.use_nodes = True
    t = w.node_tree
    t.nodes.clear()
    new, link = t.nodes.new, t.links.new
    out, mix, path, seen, fill = (new("ShaderNode" + q) for q in ("OutputWorld", "MixShader", "LightPath", "Background", "Background"))
    # what the camera sees is the painted sky; what fills the shadows is another color
    fill.inputs[0].default_value, fill.inputs[1].default_value = kit.linear(n("shade_color")), 1.35 if indoor else 1.
    link(path.outputs["Is Camera Ray"], mix.inputs[0]); link(fill.outputs[0], mix.inputs[1]); link(seen.outputs[0],
            mix.inputs[2]); link(mix.outputs[0], out.inputs[0])
    where, xyz, ramp = (new("ShaderNode" + q) for q in ("TexCoord", "SeparateXYZ", "ValToRGB"))
    link(where.outputs["Generated"], xyz.inputs[0]); link(xyz.outputs[2], ramp.inputs[0])
    top = math.sin(math.atan(look.horizon / look.px / look.dist))            # height of the direction that ends at the top row
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = .02, kit.linear(n("sky_low"))
    e[1].position, e[1].color = top, kit.linear(n("sky_top"))
    e.new(top * .5).color = kit.linear(n("sky_middle"))
    color = ramp.outputs[0]
    if n("clouds") and not indoor:
        turn, noise, more, add, cut, blend = (new("ShaderNode" + q) for q in ("Mapping", "TexNoise", "MapRange", "Math", "MapRange", "Mix"))
        turn.inputs["Scale"].default_value, turn.inputs["Location"].default_value = (1, 1, 2.3), (3.35, 0, .2)
        noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = 2.7, 7
        link(where.outputs["Generated"], turn.inputs[0]); link(turn.outputs[0], noise.inputs["Vector"])
        for k, v in zip((1, 2, 3, 4), (.02, .26, .23, -.10)):               # more clouds near the horizon
            more.inputs[k].default_value = v
        for k, v in zip((1, 2, 4), (.50, .64, n("clouds"))):
            cut.inputs[k].default_value = v
        cut.interpolation_type = "SMOOTHSTEP"
        link(xyz.outputs[2], more.inputs[0]); link(noise.outputs[0], add.inputs[0]); link(more.outputs[0],
                add.inputs[1]); link(add.outputs[0], cut.inputs[0])
        blend.data_type = "RGBA"
        blend.inputs[7].default_value = kit.linear("#F4F8FC")
        link(cut.outputs[0], blend.inputs[0]); link(color, blend.inputs[6])
        color = blend.outputs[2]
    link(color, seen.inputs[0])


# ------------------------------------------------------------------ helpers
def sheet(name, x0, x1, y0, y1, z, mat):
    return kit.mesh(name, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], mat)


def patchy(color):
    """grass: one color with big soft patches, no blades"""
    m = kit.paint("grass " + color, color, .95)
    n, link = m.node_tree.nodes, m.node_tree.links.new
    where, noise, rng, hue = (n.new("ShaderNode" + q) for q in ("TexCoord", "TexNoise", "MapRange", "HueSaturation"))
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value, noise.inputs["Distortion"].default_value = .4, 3, .6
    for k, v in zip((1, 2, 3, 4), (.32, .68, .80, 1.08)):
        rng.inputs[k].default_value = v
    hue.inputs["Color"].default_value = kit.linear(color)
    link(where.outputs["Object"], noise.inputs["Vector"]); link(noise.outputs[0], rng.inputs[0]); link(rng.outputs[0], hue.inputs["Value"])
    link(hue.outputs[0], next(q for q in n if q.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    return m


def outside_shadows(look):
    """soft shadows on the ground of things that are out of the frame: they make an empty floor look like a real place"""
    n = look.n
    e, a = math.radians(n("sun_elevation")), math.radians(n("sun_azimuth"))
    to_sun = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    for px, row, w, d, turn in ((60, 1785, 3.8, 1.5, .6), (960, 1790, 2.5, 1.25, .5), (930, 1130, 9., 3.2, .1)):
        k = look.depth_at_row(row)
        p = Vector((look.x(px, k), look.y(k), 0)) + to_sun * (10. * U / to_sun.z)
        o = block("shadow maker", (w * U, d * U, .3), paint("#C9CEDA"), p, None, 0, (0, 0, turn))
        o.visible_camera = False


# ------------------------------------------------------------------ props: (look, options, x, y in meters)
def bush(look, q, x, y):
    s, rnd = 1.15 * U * q.get("size", 1.), random.Random(int(x * 100))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1., location=(x, y, s * .9))
    o = bpy.context.object
    for v in o.data.vertices:
        v.co *= 1 + rnd.uniform(-.1, .1)
    o.scale = (s * 1.05, s * 1.05, s)
    o.data.materials.append(paint(q.get("color", "#2F7A4A"), .8))


def tree(look, q, x, y):
    s = q.get("size", 1.) * T
    block("trunk", (.32 * s, .32 * s, 2.0 * s), paint(q.get("trunk", "#8A5B43"), .9), (x, y, s), None, .05 * s, top=.8)
    for dx, dy, z, w in ((0, 0, 2.35, 1.9), (-.35, -.2, 3.05, 1.35), (.35, .1, 3.2, 1.2), (0, 0, 3.75, .95)):
        block("leaves", (w * s, w * s * .9, .85 * s), paint(q.get("color", "#3C9A55"), .85), (x + dx * s, y + dy * s, z * s), None, .16 * s)


def lamp_post(look, q, x, y):
    """bird: true puts a block pigeon on the lamp"""
    m, h, s = paint(q.get("color", "#8FA3B5"), .6), q.get("height", 3.9) * T, U
    for name, size, at in (("post", (.42 * s, .42 * s, h), (0, h / 2)), ("post foot", (.72 * s, .72 * s, .9 * s), (0, .45 * s)),
            ("post top", (.6 * s, .6 * s, .22 * s), (0, h + .08 * s)),
                           ("post arm", (1.35 * s, .24 * s, .24 * s), (-.75 * s, h - .35 * s))):
        block(name, size, m, (x + at[0], y, at[1]), None, .04 * s)
    block("lamp", (.8 * s, .62 * s, .26 * s), m, (x - 1.32 * s, y, h - .36 * s), None, .06 * s, top=.7)
    block("bulb", (.62 * s, .48 * s, .14 * s), paint("#FFF3C4", .4), (x - 1.32 * s, y, h - .54 * s), None, .04 * s)
    if q.get("bird"):
        pigeon(look, q.get("bird_colors", {}), x - .80 * s, y, h - .23 * s, -52, .86 * s)


def pigeon(look, q, x, y, z=0., turn=-50, s=U):
    r = empty("pigeon", (x, y, z))
    r.rotation_euler.z, r.scale = math.radians(turn), (s,) * 3
    body, wing, tail, neck, beak = (paint(q.get(k, c), .65) for k, c in (("body", "#9AA3B8"), ("wing", "#7C86A0"), ("tail", "#4E566E"),
            ("neck", "#4FA08C"), ("beak", "#F0A83A")))
    block("bird body", (.62, 1.0, .58), body, (0, 0, .52), r, .12)
    block("bird tail", (.40, .55, .14), tail, (0, .66, .60), r, .04, (math.radians(14), 0, 0))
    block("bird neck", (.42, .42, .36), neck, (0, -.34, .88), r, .08)
    block("bird head", (.46, .48, .44), body, (0, -.38, 1.20), r, .11)
    block("bird beak", (.16, .26, .12), beak, (0, -.70, 1.14), r, .03, top=.8)
    for k in (-1, 1):
        block("bird wing", (.12, .78, .40), wing, (k * .35, .08, .56), r, .05)
        block("bird leg", (.09, .09, .26), beak, (k * .16, -.02, .13), r, .02)
        block("bird foot", (.18, .28, .06), beak, (k * .16, -.08, .03), r, .02)
        disc("bird eye", .115, .03, paint("#F4F4F4", .5), (k * .232, -.42, 1.25), r, (0, math.pi / 2, 0), 24)
        disc("bird pupil", .055, .04, paint("#1A1014", .5), (k * .245, -.45, 1.23), r, (0, math.pi / 2, 0), 20)


def bench(look, q, x, y):
    wood, leg = paint(q.get("color", "#C98B4E"), .7), paint(q.get("legs", "#4E566E"), .6)
    for k in range(3):
        block("bench seat", (2.4 * T, .17 * T, .07 * T), wood, (x, y + (k - 1) * .2 * T, .62 * T), None, .02 * T)
        block("bench back", (2.4 * T, .06 * T, .16 * T), wood, (x, y + .36 * T, (.85 + k * .21) * T), None, .02 * T)
    for s in (-1, 1):
        block("bench leg", (.12 * T, .6 * T, .6 * T), leg, (x + s * .95 * T, y, .3 * T), None, .02 * T)
        block("bench post", (.1 * T, .07 * T, 1.4 * T), leg, (x + s * .95 * T, y + .41 * T, .7 * T), None, .02 * T)


def mailbox(look, q, x, y):
    m, dark = paint(q.get("color", "#2F62B8"), .5), paint("#20242E", .7)
    block("mail foot", (.16 * T, .16 * T, .8 * T), paint("#8A5B43", .8), (x, y, .4 * T), None, .02 * T)
    rounded("mail box", .38 * T, .8 * T, .12 * T, m, (x, y, .75 * T), None, 40)
    block("mail slot", (.42 * T, .05 * T, .06 * T), dark, (x, y - .38 * T, 1.3 * T), None, .01 * T)


def counter(look, q, x, y):
    w = q.get("width", 3.) * T
    block("counter", (w, .8 * T, 1.0 * T), paint(q.get("color", "#46A6A0"), .7), (x, y, .5 * T), None, .03 * T)
    block("counter top", (w * 1.04, .92 * T, .1 * T), paint(q.get("top", "#F3E3C4"), .5), (x, y, 1.05 * T), None, .03 * T)


def shelf(look, q, x, y):
    """things on a wall shelf. height = where it hangs, in torsos"""
    z, w, rnd = q.get("height", 2.7) * T, q.get("width", 1.7) * T, random.Random(int(x * 100) + 5)
    block("shelf", (w, .4 * T, .07 * T), paint(q.get("color", "#A8713F"), .7), (x, y, z), None, .015 * T)
    for i in range(5):
        c = q.get("things", ["#E5533D", "#F2C230", "#4F8FD9", "#F6F6F2", "#58B07A"])
        h = rnd.uniform(.26, .44) * T
        rounded("jar", .125 * T, h, .035 * T, paint(c[i % len(c)], .5), (x + (i - 2) * w * .19, y - .02 * T, z + .035 * T), None, 32)


def window(look, q, x, y):
    z, w, h = q.get("height", 2.7) * T, q.get("width", 1.3) * T, q.get("tall", 1.3) * T
    white = paint(q.get("color", "#F6F6F2"), .7)
    block("window frame", (w + .16 * T, .1 * T, h + .16 * T), white, (x, y, z), None, .02 * T)
    block("window glass", (w, .08 * T, h), kit.glow("window light", q.get("glass", "#BFE6F7")), (x, y - .03 * T, z), None, 0)
    for size in ((.06 * T, .1 * T, h), (w, .1 * T, .06 * T)):
        block("window bar", size, white, (x, y - .05 * T, z), None, .01 * T)


def table(look, q, x, y):
    m, h = paint(q.get("color", "#C98B4E"), .6), .95 * T
    turned("table top", [(.78 * T, h - .08 * T), (.80 * T, h - .06 * T), (.80 * T, h - .02 * T), (.78 * T, h)], m, (x, y, 0))
    block("table leg", (.14 * T, .14 * T, h - .08 * T), m, (x, y, h / 2 - .04 * T), None, .02 * T)
    disc("table foot", .42 * T, .06 * T, m, (x, y, .03 * T))


def house(look, q):
    k = q["depth"]
    w, h, d, rise, over = q.get("width", 5.) * T, q.get("height", 4.1) * T, 4.4 * T, q.get("roof_height", 1.9) * T, .38 * T
    r = empty("house", (look.x(q["x"], k), look.y(k) + d / 2, 0))
    wall, roof, white, glass = paint(q["wall"], .85), paint(q["roof"], .9), paint("#F2F4F8", .7), paint(q.get("glass", "#8FB4D6"), .4)
    block("wall", (w, d, h), wall, (0, 0, h / 2), r, .04)
    a, b = w / 2 + over, d / 2 + over
    if not q.get("gable"):
        V = [(-a, -b, h), (a, -b, h), (a, b, h), (-a, b, h), (-a, 0, h + rise), (a, 0, h + rise)]
        F = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (3, 2, 1, 0)]
    else:                                                 # the pointed side looks at the camera
        t, z0 = .25 * T, h - rise * over / (w / 2)
        kit.mesh("gable", [(-w / 2, -d / 2, h - .01), (w / 2, -d / 2, h - .01), (0, -d / 2, h + rise)], [(0, 1, 2)], wall, parent=r)
        V = [(-a, -b, z0), (0, -b, h + rise), (a, -b, z0), (-a, b, z0), (0, b, h + rise), (a, b, z0)]
        V += [(x, y, z + t) for x, y, z in V]
        F = [(3, 4, 1, 0), (4, 5, 2, 1), (6, 7, 10, 9), (7, 8, 11, 10), (0, 1, 7, 6), (1, 2, 8, 7), (9, 10, 4, 3), (10, 11, 5, 4),
                (0, 6, 9, 3), (2, 5, 11, 8)]
    kit.mesh("roof", V, F, roof, parent=r)
    for s in (-1, 1):
        x, z, ww, hh, f = s * w * .22, h * .64, .95 * T, 1.15 * T, -d / 2
        block("window frame", (ww + .2 * T, .09 * T, hh + .2 * T), white, (x, f - .03 * T, z), r, .02 * T)
        block("window glass", (ww, .06 * T, hh), glass, (x, f - .07 * T, z), r, 0)
        block("window bar", (.07 * T, .07 * T, hh), white, (x, f - .09 * T, z), r, 0)


PROPS = {"bush": bush, "tree": tree, "lamp_post": lamp_post, "bench": bench, "mailbox": mailbox, "counter": counter, "shelf": shelf,
        "window": window, "table": table, "pigeon": pigeon}


# ------------------------------------------------------------------ places
def street(look, p):
    """a pale smooth slab where the hero stands, grass, a second path behind, a road far away, houses"""
    slab, road = paint(p.get("ground", "#DBDEE6"), .85), paint(p.get("road", "#8C97A8"), .9)
    back, front, tilt = look.y(look.depth_at_row(1408)), look.y(look.depth_at_row(1886)), math.radians(1.2)
    sheet("grass", -900, 900, back - .2, 2600, -.02, patchy(p.get("grass", "#6CE05E")))
    block("slab", (70, back - front, .3), slab, (0, (back + front) / 2, -.15), None, .03, (0, 0, tilt))
    block("curb", (70, .55, .28), paint(p.get("curb", "#93A3BA"), .9), (0, front - .29, -.16), None, .02, (0, 0, tilt))
    sheet("street", -70, 70, -34, back - 1, -.29, road)
    block("second path", (400, 1.86 * T, .06), slab, (0, look.y(1.86), 0), None, .02)
    block("far road", (900, 14 * T, .04), road, (0, look.y(9.6), 0), None, 0)


def park(look, p):
    """grass all around, a wide path that goes away, round hills"""
    grass = patchy(p.get("grass", "#6CE05E"))
    sheet("grass", -900, 900, -40, 2600, -.02, grass)
    w = p.get("path_width", 3.4) * T / 2
    sheet("path", -w, w, -40, look.y(9), .01, paint(p.get("ground", "#EAD9B8"), .9))
    hill = paint(p.get("hills", "#58C56A"), .95)
    for px, k, r in ((40, 13, 24), (760, 16, 34), (1150, 12, 20)):
        o = rounded("hill", r * U, r * U, r * U * .98, hill, (look.x(px, k), look.y(k), -r * U * .62), None, 48)
        o.scale.z = .8


def room(look, p):
    """a floor and one wall behind him; put windows, shelves and counters at the depth of the wall"""
    k = p.get("wall_depth", 1.9)
    y = look.y(k)
    sheet("floor", -60, 60, -40, y + 1, 0, paint(p.get("ground", "#D9B88F"), .8))
    block("wall", (120, .4, 40), paint(p.get("wall", "#F2D9B8"), .9), (0, y + .2, 20), None, 0)
    block("lower wall", (120, .1, 1.5 * T), paint(p.get("lower_wall", "#7FB7A9"), .85), (0, y - .03, .75 * T), None, 0)
    block("wall strip", (120, .2, .1 * T), paint(p.get("strip", "#FBF7EC"), .7), (0, y - .06, 1.55 * T), None, .02)


PLACES = {"street": street, "park": park, "room": room}


def build(look):
    p = look.place
    if p["kind"] not in PLACES:
        raise SystemExit(f"place '{p['kind']}' is not in place.py. There are: {', '.join(PLACES)}")
    light(look, p["kind"] == "room")
    PLACES[p["kind"]](look, p)
    if p.get("shadows_from_outside"):
        outside_shadows(look)
    for q in p.get("houses", []):
        house(look, q)
    for q in p.get("props", []):
        if q["kind"] not in PROPS:
            raise SystemExit(f"prop '{q['kind']}' is not in place.py. There are: {', '.join(PROPS)}")
        k = q.get("depth", 1.5)
        PROPS[q["kind"]](look, q, look.x(q["x"], k), look.y(k))
