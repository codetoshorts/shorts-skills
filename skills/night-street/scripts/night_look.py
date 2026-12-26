"""The look of the style: camera without perspective, flat light in steps, dots in the shadows, thin ink line.
There are no lamps in Blender here: the light is worked out inside each material, so what you see is flat and quick.

Every number comes from numbers.json through N (scene.py fills it). Units: meters in the world, pixels of 1080x1920 for lines and dots.
World: x = along the street (it climbs to the right of the picture), y = across it (0 = near curb), z = up."""
import math

import bpy
import bl_kit as kit
import numpy as np
from mathutils import Vector

N = {}                                              # name -> value of numbers.json
BODY = 1.806                                        # meters, soles to top of the skull: the ruler of the whole scene
LAMPS = []                                          # (x, y, radius) of the pools of light; filled before the ground is drawn


# ---------------------------------------------------------------- camera
class View:
    """Where the camera looks. R, U, F = right, up and forward of the picture; S = pixels in one meter"""
    turn = tilt = S = 1.
    center = Vector((0, 0, 0))
    R = U = F = Vector((0, 0, 1))
    camera = None

    def set(self, turn, tilt, zoom, look_at):
        """turn and tilt in degrees; look_at = point of the street that falls in the middle of the picture"""
        a, b = math.radians(turn), math.radians(tilt)
        self.turn, self.tilt = turn, tilt
        self.F = Vector((math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), -math.sin(b)))
        self.R = Vector((math.cos(a), -math.sin(a), 0))
        self.U = self.R.cross(self.F)
        self.S = zoom * N["person_height"] / (BODY * math.cos(math.radians(HOME["tilt"])))
        self.center = Vector((*look_at, 0))
        c = self.camera
        if c is None:
            c = self.camera = kit.camera((0, 0, 60), (0, 0, 0), ortho=1.)
            c.data.clip_start, c.data.clip_end = .1, 200
        c.location = self.center - self.F * 60
        c.rotation_euler = self.F.to_track_quat("-Z", "Y").to_euler()
        c.data.ortho_scale = 1920 / self.S

    def world(self, x, y, near=0.):
        """pixel -> point in the world; near = meters towards the camera"""
        return self.center + self.R * ((x - 540) / self.S) + self.U * ((960 - y) / self.S) - self.F * near

    def pixel(self, p):
        d = Vector(p) - self.center
        return 540 + self.S * d.dot(self.R), 960 - self.S * d.dot(self.U)


view = View()
HOME = dict(turn=55., tilt=28.)                     # camera of the main shot, worked out in home_camera()


def home_camera():
    """The two angles you measure on the reference give the camera:
    street = angle of the street on screen, crossing = how much the lines that cross it fall.
    tan(street) = tan(turn) * sin(tilt)    tan(crossing) = sin(tilt) / tan(turn)"""
    a, b = (math.tan(math.radians(abs(N[k]))) for k in ("street_angle", "crossing_angle"))
    if a * b >= .95:
        raise SystemExit("street_angle and crossing_angle cannot both be that steep: measure them again")
    HOME["tilt"], HOME["turn"] = math.degrees(math.asin(math.sqrt(a * b))), math.degrees(math.atan(math.sqrt(a / b)))
    return HOME


# ---------------------------------------------------------------- materials
class Nodes:
    """short names for shader nodes"""
    def __init__(s, tree):
        s.N, s.L = tree.nodes, tree.links
        s.N.clear()

    def new(s, kind, **k):
        o = s.N.new(kind)
        for a, b in k.items():
            setattr(o, a, b)
        return o

    def math(s, op, *values):
        o = s.new("ShaderNodeMath", operation=op)
        for i, v in enumerate(values):
            if isinstance(v, (int, float)):
                o.inputs[i].default_value = v
            else:
                s.L.new(v, o.inputs[i])
        return o.outputs[0]

    def mix(s, f, a, b):
        o = s.new("ShaderNodeMix", data_type="RGBA")
        for i, v in zip([q for q in o.inputs if q.enabled], (f, a, b)):
            if isinstance(v, (int, float, tuple)):
                i.default_value = v
            else:
                s.L.new(v, i)
        return [q for q in o.outputs if q.enabled][0]

    def step(s, x, a, b):
        """0 below a, 1 above b"""
        o = s.new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        s.L.new(x, o.inputs[0])
        o.inputs[1].default_value, o.inputs[2].default_value = a, b
        return o.outputs[0]

    def facing(s, normal, direction):
        o = s.new("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        s.L.new(normal, o.inputs[0])
        o.inputs[1].default_value = direction
        return o.outputs["Value"]

    def screen(s):
        return s.new("ShaderNodeGroup", node_tree=screen_group()).outputs

    def dots(s, spacing, radius, soft=.25, squash=1.):
        """dots in rows at 45 degrees, measured on the screen: 1 inside a dot"""
        o = s.screen()
        x, y, k = o["x"], s.math("MULTIPLY", o["y"], squash), math.pi / spacing
        h = s.math("ADD", s.math("COSINE", s.math("MULTIPLY", s.math("ADD", x, y), k)), s.math("COSINE", s.math("MULTIPLY", s.math("SUBTRACT", x, y), k)))
        return s.math("MULTIPLY", h, .5), math.cos(math.pi * radius), soft

    def finish(s, color, alpha=None, blended=False, material=None):
        e, out = s.new("ShaderNodeEmission"), s.new("ShaderNodeOutputMaterial")
        if isinstance(color, tuple):
            e.inputs[0].default_value = color
        else:
            s.L.new(color, e.inputs[0])
        last = e.outputs[0]
        if alpha is not None:
            t, m = s.new("ShaderNodeBsdfTransparent"), s.new("ShaderNodeMixShader")
            if isinstance(alpha, (int, float)):
                m.inputs[0].default_value = alpha
            else:
                s.L.new(alpha, m.inputs[0])
            s.L.new(t.outputs[0], m.inputs[1])
            s.L.new(last, m.inputs[2])
            last = m.outputs[0]
            if hasattr(material, "surface_render_method"):
                material.surface_render_method = "BLENDED" if blended else "DITHERED"
                material.use_transparency_overlap = False
            else:                                   # Blender before 4.2
                material.blend_method = "BLEND" if blended else "HASHED"
        s.L.new(last, out.inputs[0])


def screen_group():
    """x, y in pixels that travel with the street when the camera moves (so the dots do not stick to the glass); row = plain pixel row"""
    g = bpy.data.node_groups.get("Screen")
    if g:
        return g
    g = bpy.data.node_groups.new("Screen", "ShaderNodeTree")
    n = Nodes(g)
    for k in ("x", "y", "row"):
        g.interface.new_socket(k, in_out="OUTPUT", socket_type="NodeSocketFloat")
    xyz = n.new("ShaderNodeSeparateXYZ")
    n.L.new(n.new("ShaderNodeTexCoord").outputs["Window"], xyz.inputs[0])
    row = n.math("MULTIPLY", n.math("SUBTRACT", 1., xyz.outputs[1]), 1920.)
    dx, dy = (n.new("ShaderNodeValue", name=k) for k in ("shift x", "shift y"))
    out = n.new("NodeGroupOutput")
    n.L.new(n.math("SUBTRACT", n.math("MULTIPLY", xyz.outputs[0], 1080.), dx.outputs[0]), out.inputs[0])
    n.L.new(n.math("SUBTRACT", row, dy.outputs[0]), out.inputs[1])
    n.L.new(row, out.inputs[2])
    return g


SUN = {"wall": Vector((-.22, -.52, .83)), "person": Vector((-.80, -.25, .55)).normalized()}      # where the drawn light comes from
STATE = dict(gloss=False, tint=None, layer="scene")
_made = {}


def paint(color, kind="wall", alpha=1., strip=False, dots=None, pools=False):
    """kind: wall (light, middle, dark) | person (the same, harder, with a small shine) | flat (the color as it is).
    strip = only below the row where the rooftops start. pools = the lamps light it. dots = strength of the dots in the shadow"""
    dots = N["dots_strength"] if dots is None else dots
    key = (color, kind, alpha, strip, dots, pools, STATE["gloss"], STATE["tint"])
    if key in _made:
        return _made[key]
    m = bpy.data.materials.new(f"{kind} {color}")
    m.use_nodes = True
    n, c = Nodes(m.node_tree), kit.linear(color)
    ink = kit.linear(N["ink_color"])
    q = c
    if kind != "flat":
        p = kind == "person"
        normal = n.new("ShaderNodeNewGeometry").outputs["Normal"]
        light = n.facing(normal, tuple(SUN[kind]))
        tone = [N[f"{kind}_{k}"] ** 2.2 for k in ("light", "middle", "dark")]
        tone = [tuple(min(1., v * t) for v in c[:3]) + (1.,) for t in tone]
        e1, e2 = (.74, .10) if p else (.70, .35)
        lit = n.step(light, e1 - .02, e1 + .02)
        q = n.mix(lit, n.mix(n.step(light, e2 - .02, e2 + .02), tone[2], tone[1]), tone[0])
        if dots:
            h, u, soft = n.dots(N["dots_spacing"], .30 if p else .50)
            d = n.math("MULTIPLY", n.step(h, u - soft, u + soft), n.math("SUBTRACT", 1., lit))
            q = n.mix(n.math("MULTIPLY", d, dots * (1.6 if p else 1.)), q, ink)
        if p and STATE["gloss"]:
            shine = (SUN["person"] * .62 - view.F * .78).normalized()
            q = n.mix(n.math("MULTIPLY", n.step(n.facing(normal, tuple(shine)), .976, .984), N["person_shine"]), q, kit.linear("#fff6e0"))
    if pools and LAMPS:
        xyz, f = n.new("ShaderNodeSeparateXYZ"), None
        n.L.new(n.new("ShaderNodeNewGeometry").outputs["Position"], xyz.inputs[0])
        for x, y, r in LAMPS:
            d = n.math("SQRT", n.math("ADD", n.math("POWER", n.math("SUBTRACT", xyz.outputs[0], x), 2.), n.math("POWER", n.math("SUBTRACT", xyz.outputs[1], y), 2.)))
            w = n.math("SUBTRACT", 1., n.step(d, r - .03, r + .015))
            f = w if f is None else n.math("MAXIMUM", f, w)
        q = n.mix(n.math("MULTIPLY", f, N["pool_strength"]), q, kit.linear(N["pool_color"]))
    if STATE["tint"]:
        q = n.mix(STATE["tint"][1], q, kit.linear(STATE["tint"][0]))
    a = None
    if alpha < 1:
        a = alpha
    if strip:
        a = n.math("MULTIPLY", n.math("GREATER_THAN", n.screen()["row"], float(N["rooftops_from"])), alpha)
    n.finish(q, a, alpha < 1, m)
    _made[key] = m
    return m


def soft_paint():
    """color and transparency written on the corners of the mesh: veil, glow of a headlight, light in a window"""
    if "soft" not in _made:
        m = _made["soft"] = bpy.data.materials.new("soft")
        m.use_nodes = True
        n = Nodes(m.node_tree)
        a = n.new("ShaderNodeAttribute", attribute_name="c")
        n.finish(a.outputs["Color"], a.outputs["Alpha"], True, m)
    return _made["soft"]


def dot_paint(color="#08080f", strength=.93, spacing=13., radius=.29):
    """a shadow made of fat dots that shrink towards its edge"""
    key = ("dots", color, strength, spacing, radius)
    if key not in _made:
        m = _made[key] = bpy.data.materials.new("dots")
        m.use_nodes = True
        n = Nodes(m.node_tree)
        h, u, _ = n.dots(spacing, radius, squash=1.6)
        edge = n.new("ShaderNodeAttribute", attribute_name="c").outputs["Alpha"]
        h = n.math("ADD", h, n.math("SUBTRACT", edge, 1.))
        n.finish(kit.linear(color), n.math("MULTIPLY", n.step(h, u - .16, u - .04), strength), True, m)
    return _made[key]


# ---------------------------------------------------------------- objects
class layer:
    """'with layer("ghost"):' puts what is drawn inside in that layer: scene, ghost or signs"""
    def __init__(s, name, tint=None):
        s.new = dict(layer=name, tint=tint)

    def __enter__(s):
        s.old = dict(STATE)
        STATE.update(s.new)

    def __exit__(s, *a):
        STATE.update(s.old)


def collection(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def add(data, parent=None, name="part"):
    o = bpy.data.objects.new(name, data)
    collection(STATE["layer"]).objects.link(o)
    o.parent = parent
    return o


def empty(name, parent=None, at=(0, 0, 0)):
    o = add(None, parent, name)
    o.location = at
    return o


def shape(points, faces, material, parent=None, name="part", colors=None, smooth=False):
    d = bpy.data.meshes.new(name)
    d.from_pydata([tuple(p) for p in points], [], faces)
    d.update()
    if colors:
        d.attributes.new("c", "FLOAT_COLOR", "POINT").data.foreach_set("color", [v for c in colors for v in c])
    if smooth:
        d.polygons.foreach_set("use_smooth", [True] * len(d.polygons))
    d.materials.append(material)
    return add(d, parent, name)


INK, SHELLS = [], []


def ink(lines, width=None, color=None, parent=None, strip=False):
    """straight lines between points of the world, always the same thickness in pixels; refresh() turns them to the camera"""
    L = [(tuple(p), tuple(q)) for p, q in lines if (Vector(p) - Vector(q)).length > 1e-6]
    n = len(L)
    o = shape([(0, 0, 0)] * (4 * n), [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(n)], paint(color or N["ink_color"], "flat", strip=strip), parent, "ink")
    if n:
        P = np.array(L, float)
        INK.append([o, P[:, 0], P[:, 1], width or N["ink_width"], None])
    return o


def in_world(o):
    """where an object is now, with all its parents (Blender updates matrix_world only for the layer in use)"""
    m = o.matrix_basis.copy()
    while o.parent:
        o = o.parent
        m = o.matrix_basis @ m
    return m


def pixels(objects):
    """x0, y0, x1, y1 of these objects in the picture, in pixels of 1080x1920"""
    P = [view.pixel(in_world(o) @ Vector(c)) for o in objects for c in o.bound_box]
    return [round(f(p[k] for p in P)) for f, k in ((min, 0), (min, 1), (max, 0), (max, 1))]


def refresh():
    """after moving the camera or an object: lines, outlines and dots follow the camera"""
    F, S = view.F, view.S
    for k in INK:
        o, P, Q, w, last = k
        f = in_world(o).to_3x3().inverted_safe() @ F
        now = (round(f.x, 4), round(f.y, 4), round(f.z, 4), round(S, 3))
        if now == last:
            continue
        f = np.array(f.normalized())
        d = Q - P
        n = np.cross(d, f)
        size = np.linalg.norm(n, axis=1, keepdims=True)
        n = np.where(size > 1e-6, n / np.maximum(size, 1e-9), np.array(view.R)) * w / 2 / S
        e = d / np.linalg.norm(d, axis=1, keepdims=True) * w / 2 / S * .6
        V = np.stack([P - n - e, P + n - e, Q + n + e, Q - n + e], 1) - f * .012
        o.data.vertices.foreach_set("co", V.reshape(-1))
        o.data.update()
        k[4] = now
    for s, w in SHELLS:
        s.thickness = w / S
    g = screen_group().nodes
    g["shift x"].outputs[0].default_value, g["shift y"].outputs[0].default_value = view.pixel((0, 0, 0))


def outline(o, width):
    """comic outline: the same shape a little bigger, inside out, in ink"""
    m = _made.get(("shell", STATE["tint"]))
    if not m:
        m = _made["shell", STATE["tint"]] = bpy.data.materials.new("shell")
        m.use_nodes = True
        c = kit.linear(N["ink_color"])
        if STATE["tint"]:                           # the outline of the see-through copy is a dark red
            t = kit.linear(STATE["tint"][0])
            c = tuple(a * .15 + b * .10 for a, b in zip(c[:3], t[:3])) + (1.,)
        Nodes(m.node_tree).finish(c)
        m.use_backface_culling = True
    o.data.materials.append(m)
    s = o.modifiers.new("outline", "SOLIDIFY")
    s.offset, s.use_flip_normals, s.material_offset, s.use_rim = 1, True, 1, False
    SHELLS.append((s, width))
    return o


def polygon(P, material, parent=None, z=None, line=0):
    """flat shape. P = points (x, y, z), or (x, y) with z"""
    P = [Vector(p) if len(p) == 3 else Vector((p[0], p[1], z)) for p in P]
    o = shape(P, [tuple(range(len(P)))], material, parent, "flat")
    if line:
        ink([(P[i - 1], P[i]) for i in range(len(P))], line, parent=parent)
    return o


def box(x0, x1, y0, y1, z0, z1, color, kind="wall", line=None, parent=None, strip=False, dots=None, drop=0., pools=False):
    """line = thickness of the ink (0 = none). drop = lowers its near edge (awnings)"""
    P = [Vector((x, y, z - (drop if y == y0 else 0))) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    o = shape(P, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], paint(color, kind, strip=strip, dots=dots, pools=pools), parent, "box")
    if line != 0:
        E = ((0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7))
        ink([(P[a], P[b]) for a, b in E], line, parent=parent, strip=strip)
    return o


def lathe(profile, material, sides=28, squash=1., parent=None, line=None, at=(0, 0, 0), name="round"):
    """round body: profile = [(radius, z)] from the bottom up. line = outline in pixels (0 = none)"""
    n, P, C = sides, [], []
    for r, z in profile:
        P += [(r * math.cos(2 * math.pi * j / n), r * squash * math.sin(2 * math.pi * j / n), z) for j in range(n)]
    for i in range(len(profile) - 1):
        C += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    C += [tuple(range(n - 1, -1, -1)), tuple(range((len(profile) - 1) * n, len(profile) * n))]
    o = shape(P, C, material, parent, name, smooth=True)
    o.location = at
    line = N["ink_person"] if line is None else line
    return outline(o, line) if line else o


def ball(rx, ry, rz, material, parent=None, line=None, at=(0, 0, 0)):
    P = [(max(1e-4, math.sin(math.pi * i / 14)) * rx, -math.cos(math.pi * i / 14) * rz) for i in range(15)]
    return lathe(P, material, 20, ry / rx, parent, line, at, "ball")


def limb(r0, r1, length, material, parent=None, line=None, belly=False):
    """bone along +z, radius r0 at the start and r1 at the end. belly = thicker in the middle, like a wooden mannequin"""
    if belly:
        q = [(r0 + (r1 - r0) * k / 12) * (.62 + .38 * math.sin(math.pi * k / 12) ** .7) for k in range(13)]
        a, b = q[0], q[-1]
        P = [(a * math.sin(t), -a * math.cos(t)) for t in (.02, .5, 1.)] + [(r, length * k / 12) for k, r in enumerate(q)]
        P += [(b * math.cos(t), length + b * math.sin(t)) for t in (.5, 1., 1.55)]
    else:
        P = [(r0 * math.sin(t), -r0 * math.cos(t)) for t in (.02, .4, .8, 1.2)] + [(r0, 0), ((r0 + r1) / 2, length / 2), (r1, length)]
        P += [(r1 * math.cos(t), length + r1 * math.sin(t)) for t in (.4, .8, 1.2, 1.55)]
    return lathe(P, material, 16, 1., parent, line, name="limb")


def stretch(o, a, b):
    """lays a limb from a to b (it does not change its length)"""
    a, b = Vector(a), Vector(b)
    o.rotation_mode = "QUATERNION"
    o.location, o.rotation_quaternion = a, Vector((0, 0, 1)).rotation_difference(b - a)


def oval(x, y, rx, ry, z=0., n=40, turn=0.):
    c, s = math.cos(turn), math.sin(turn)
    return [Vector((x + rx * math.cos(t) * c - ry * math.sin(t) * s, y + rx * math.cos(t) * s + ry * math.sin(t) * c, z)) for t in (2 * math.pi * j / n for j in range(n))]


def shadow(P, parent=None, **k):
    """dotted shadow on the ground, inside the outline P"""
    n, c = len(P), sum(P, Vector()) / len(P)
    V = [c] + [c.lerp(p, .55) for p in P] + list(P)
    F = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)] + [(1 + j, 1 + n + j, 1 + n + (j + 1) % n, 1 + (j + 1) % n) for j in range(n)]
    return shape(V, F, dot_paint(**k), parent, "shadow", [(0, 0, 0, 1.)] * (n + 1) + [(0, 0, 0, 0.)] * n)


def glow(radius, color, strength, parent=None):
    """round soft light, facing the camera (only for headlights: the street lamps of this style have none)"""
    n, M, c = 40, 14, kit.linear(color)[:3]
    P, col = [(0, 0, 0)], [c + (strength,)]
    for i in range(1, M + 1):
        P += [(radius * i / M * math.cos(2 * math.pi * j / n), radius * i / M * math.sin(2 * math.pi * j / n), 0) for j in range(n)]
        col += [c + (strength * (1 - i / M) ** 2.2,)] * n
    F = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)]
    F += [(1 + i * n + j, 1 + (i + 1) * n + j, 1 + (i + 1) * n + (j + 1) % n, 1 + i * n + (j + 1) % n) for i in range(M - 1) for j in range(n)]
    return shape(P, F, soft_paint(), parent, "glow", col)


_font = []


def letters(text, at, height, material, parent=None, rotation=(math.pi / 2, 0, 0)):
    """text in the free font Archivo Black. height = height of the capitals. at = middle of the text"""
    if not _font:
        import os
        _font.append(bpy.data.fonts.load(os.path.join(os.path.dirname(os.path.abspath(kit.__file__)), "fonts", "ArchivoBlack-Regular.ttf")))
    c = bpy.data.curves.new("text", "FONT")
    c.font, c.body, c.align_x, c.align_y, c.size = _font[0], text, "CENTER", "CENTER", height / .70
    o = add(c, parent, "text")
    o.location, o.rotation_euler = at, rotation
    c.materials.append(material)
    return o
