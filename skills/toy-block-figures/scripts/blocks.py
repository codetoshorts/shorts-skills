"""The toy-block person, made of simple shapes in code. Runs inside Blender. Sizes come from look.py (numbers.json), never from here.

    p = Person("hero", look)      builds him from numbers.json > characters > hero
    p.pose(state)                 puts him as motion.py says for one frame

To invent something new to wear or to hold: write a small function and add it to HATS, OUTFITS or HELD at the end of this file."""
import math
import os

import bpy
import bl_kit as kit
from mathutils import Matrix, Vector

from look import FACE_SHARE, SIGN_SHARE, T, pick, safe

PI = math.pi
_paints = {}


# ------------------------------------------------------------------ colors
def paint(color, rough=.7):
    k = (color, rough)
    if k not in _paints:
        _paints[k] = kit.paint(f"paint {color}", color, rough)
    return _paints[k]


def cloth(color, stripe, height, along):
    """plain cloth, or flat stripes. along='z': level stripes on the torso. along='u': stripes that follow the sleeve"""
    if not stripe:
        return paint(color, .8)
    k = (color, stripe, along)
    if k in _paints:
        return _paints[k]
    m = _paints[k] = kit.paint(f"cloth {color} {along}", color, .8)
    n, link = m.node_tree.nodes, m.node_tree.links.new
    where, xyz, scale, saw, step, pick = (n.new("ShaderNode" + q) for q in ("TexCoord", "SeparateXYZ", "Math", "Math", "Math", "Mix"))
    link(where.outputs["UV" if along == "u" else "Object"], xyz.inputs[0])
    scale.operation, saw.operation, step.operation = "MULTIPLY_ADD", "FRACT", "GREATER_THAN"
    scale.inputs[1].default_value, scale.inputs[2].default_value, step.inputs[1].default_value = 1 / (2 * height), 50.25, .5
    link(xyz.outputs[0 if along == "u" else 2], scale.inputs[0]); link(scale.outputs[0], saw.inputs[0]); link(saw.outputs[0], step.inputs[0])
    pick.data_type = "RGBA"
    pick.inputs[6].default_value, pick.inputs[7].default_value = kit.linear(color), kit.linear(stripe)
    link(step.outputs[0], pick.inputs[0])
    link(pick.outputs[2], next(q for q in n if q.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    return m


def lit(color, amount):
    """skin: gives back a little of its own color, like light that bounces between the parts. Without it, faces look muddy in the fast engine"""
    k = (color, "skin")
    if k not in _paints:
        m = _paints[k] = kit.paint(f"skin {color}", color, .55)
        b = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = kit.linear(color), amount
    return _paints[k]


def clean_edges(m):
    """smooth see-through edges in the fast engine, instead of dots"""
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    return m


def ink(png):
    """the drawn face: a picture with transparency that takes the light of the scene. kit.swap() can change its picture"""
    m = kit.paint("face", "#FFFFFF", .6)
    n, link = m.node_tree.nodes, m.node_tree.links.new
    i, b = n.new("ShaderNodeTexImage"), next(q for q in n if q.type == "BSDF_PRINCIPLED")
    i.name, i.extension = "picture", "CLIP"
    i.image = bpy.data.images.load(os.path.abspath(png), check_existing=True)
    link(i.outputs["Color"], b.inputs["Base Color"]); link(i.outputs["Alpha"], b.inputs["Alpha"])
    return clean_edges(m)


# ------------------------------------------------------------------ shapes
def empty(name, at=(0, 0, 0), parent=None):
    o = kit.link(bpy.data.objects.new(name, None), parent)
    o.location = at
    return o


def soft(o):
    for p in o.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return o


def block(name, size, mat, at=(0, 0, 0), parent=None, edge=.05, rot=(0, 0, 0), top=1.):
    """a box with rounded edges. top = how wide its top is, 1 = straight"""
    x, y, z = size[0] / 2, size[1] / 2, size[2] / 2
    V = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x * top, -y * top, z), (x * top, -y * top, z), (x * top, y * top, z),
            (-x * top, y * top, z)]
    F = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = kit.mesh(name, V, F, mat, at, parent)
    o.rotation_euler = rot
    if edge:
        for p in o.data.polygons:
            p.use_smooth = True
        b = o.modifiers.new("edge", "BEVEL")
        b.width, b.segments, b.limit_method, b.angle_limit = min(edge, .49 * min(size)), 4, "ANGLE", .6
        o.modifiers.new("light", "WEIGHTED_NORMAL")
    return o


def turned(name, profile, mat, at=(0, 0, 0), parent=None, n=64, square=1.):
    """turns a list of (radius, height) around the vertical axis. square < 1 makes the round shape boxier"""
    def p(v):
        return math.copysign(abs(v) ** square, v)
    V = [(r * p(math.cos(2 * PI * i / n)), r * p(math.sin(2 * PI * i / n)), z) for r, z in profile for i in range(n)]
    k = len(profile)
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(k - 1) for i in range(n)]
    F += [tuple(range(n))[::-1], tuple(range((k - 1) * n, k * n))]
    return soft(kit.mesh(name, V, F, mat, at, parent))


def rounded(name, r, h, corner, mat, at=(0, 0, 0), parent=None, n=64):
    """the head shape: round from above, straight sides, rounded corners"""
    q = [PI / 2 * i / 8 for i in range(9)]
    P = [(r - corner + corner * math.sin(a), corner - corner * math.cos(a)) for a in q]
    P += [(r - corner + corner * math.cos(a), h - corner + corner * math.sin(a)) for a in q]
    return turned(name, P, mat, at, parent, n)


def disc(name, r, h, mat, at=(0, 0, 0), parent=None, rot=(0, 0, 0), n=48):
    o = turned(name, [(r * .97, -h / 2), (r, -h * .4), (r, h * .4), (r * .97, h / 2)], mat, at, parent, n)
    o.rotation_euler = rot
    return o


def dome(name, r, h, wall, mat, at=(0, 0, 0), parent=None):
    P = [(r, -.02 * r), (r, wall)] + [(max(.004, r * math.cos(PI / 2 * i / 14) ** .8),
            wall + (h - wall) * math.sin(PI / 2 * i / 14)) for i in range(1, 15)]
    return turned(name, P, mat, at, parent)


def flat(name, points, mat, parent, y):
    """a flat piece on the chest: points (x, z) seen from the front, counterclockwise"""
    return kit.mesh(name, [(x, y, z) for x, z in points], [tuple(range(len(points)))], mat, parent=parent)


def tube(name, C, B, U, half, corner, mat, parent, end):
    """a square bar with rounded edges along the points C. B = its side direction at each point, U = length so far (for the stripes)"""
    sec = [(sx * (half - corner) + corner * math.cos(q), sy * (half - corner) + corner * math.sin(q))
           for sx, sy, a in ((1, 1, 0), (-1, 1, PI / 2), (-1, -1, PI), (1, -1, 1.5 * PI)) for q in (a + PI / 8 * i for i in range(5))]
    n, D = len(sec), [(C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]).normalized() for i in range(len(C))]
    cap = (0, .5, 1.)
    R = [(C[0] + D[0] * end * (1 - math.cos(q)), D[0], B[0], U[0], 1 - end / half * (1 - math.sin(q))) for q in cap]
    R += [(C[i], D[i], B[i], U[i], 1.) for i in range(1, len(C) - 1)]
    R += [(C[-1] - D[-1] * end * (1 - math.cos(q)), D[-1], B[-1], U[-1], 1 - end / half * (1 - math.sin(q))) for q in cap[::-1]]
    V, uu = [], []
    for p, d, b, u, k in R:
        b = (b - d * b.dot(d)).normalized()
        a = b.cross(d)
        for x, y in sec:
            V.append(p + a * x * k + b * y * k)
            uu.append(u)
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(R) - 1) for i in range(n)]
    F += [tuple(range(n))[::-1], tuple(range((len(R) - 1) * n, len(R) * n))]
    o = soft(kit.mesh(name, V, F, mat, parent=parent))
    uv = o.data.uv_layers.new()
    for q in o.data.loops:
        uv.data[q.index].uv = (uu[q.vertex_index], .5)
    o.modifiers.new("light", "WEIGHTED_NORMAL")
    o.visible_shadow = False                                  # no loose arm shape on the ground behind him
    return o


# ------------------------------------------------------------------ the person
class Person:
    def __init__(self, name, look, cards="cards"):
        c = self.c = look.people[name]
        L = self.L = look
        self.name, self.cards, self.size = name, cards, c.get("size", 1.)
        self.skin = lit(c["skin"], L.n("skin_lift"))
        st = L.n("stripe_height") * T
        self.shirt, self.sleeve = (cloth(c["shirt"], c.get("stripes"), st, q) for q in "zu")
        self.root = empty(name)
        self.root.scale = (self.size,) * 3
        self._legs()
        self.upper = empty(name + " upper", (0, 0, L.leg_h), self.root)                 # everything over the hip leans from here
        self.torso = block(name + " torso", (T, L.depth, L.torso_h), self.shirt, (0, 0, L.torso_h / 2), self.upper, L.edge)
        self.front = -L.depth / 2                                                       # the plane of the chest
        self.head = empty(name + " head", (0, 0, L.chin - L.leg_h - .005 * T), self.upper)       # its pivot is the chin
        r, h = L.head_r, L.head_h
        self.skull = rounded(name + " skull", r, h, L.n("head_corner") * 2 * r, self.skin, parent=self.head)
        if L.n("neck_gap") > 0:                           # this style has no neck; it is only here for a reference that does
            rounded(name + " neck", .5 * r, L.n("neck_gap") * T + .2 * r, .03 * r, self.skin, (0, 0, -L.n("neck_gap") * T - .05 * r), self.head)
        self._face()
        self.top = h
        if c.get("hair"):
            hair(self, c["hair"])
        if c.get("hat"):
            pick(HATS, c["hat"]["kind"], "hat")(self, c["hat"])
        self.hands, self.arms, self.last, self.level = {}, {}, {}, []
        w = L.hand_w
        for side in ("left", "right"):
            o = self.hands[side] = empty(f"{name} {side} hand", parent=self.upper)
            block(f"{name} {side} palm", (w, w * 1.03, w * 1.03), self.skin, parent=o, edge=w * .11).visible_shadow = False
        if c.get("outfit"):
            pick(OUTFITS, c["outfit"]["kind"], "outfit")(self, c["outfit"])
        if c.get("holds"):
            q = c["holds"]
            for o in pick(HELD, q["kind"], "held object")(self, q, self.hands[q.get("side", "right")]):
                o.visible_shadow = False
        self.signs, self.lump, self.splat, self.wet = {}, None, None, []

    # ---- body
    def _legs(self):
        L, c, w = self.L, self.c, self.L.leg_w
        pants, shoe, sole = paint(c["trousers"], .85), paint(c["shoes"], .5), paint("#2A2E3C", .8)
        foot = .165 * T
        self.legs, self.ankles = {}, {}
        for s, side in ((-1, "left"), (1, "right")):
            hip = self.legs[side] = empty(f"{self.name} {side} leg", (s * (T - w) / 2 * .93, 0, L.leg_h), self.root)
            block(f"{self.name} leg", (w, L.depth * .93, L.leg_h - foot), pants, (0, 0, (foot - L.leg_h) / 2), hip, L.edge)
            a = self.ankles[side] = empty(f"{self.name} {side} ankle", (0, 0, foot - L.leg_h), hip)
            q = [PI / 2 * i / 14 for i in range(15)]
            P = [(w / 2 * max(.02, math.cos(v)) ** .55, .305 * T * math.sin(v) ** .92) for v in q]
            for n, m, k, back, z in (("shoe", shoe, 1., 0., .02), ("line", c.get("shoe_line") and paint(c["shoe_line"], .6), 1.02, .018, .02)):
                if m:
                    o = turned(f"{self.name} {n}", [(p * k, v * (1.09 if n == "line" else 1)) for p, v in P], m,
                            (0, (-.085 + back) * T, z * T - foot), a, 48, .72)
                    o.scale.y = 1.40 if n == "shoe" else 1.22
            rounded(f"{self.name} sole", w * .485, .03 * T, .006 * T, sole, (0, -.085 * T, -foot), a, 48).scale.y = 1.38
        block(self.name + " hip", (T * .77, L.depth * .5, .15 * T), pants, (0, 0, L.leg_h - .078 * T), self.root, .02)

    def _face(self):
        """the drawing follows the curve of the head, projected from the front like a slide"""
        L, n = self.L, 32
        r, h = L.head_r, L.head_h
        c, w, mid = L.n("head_corner") * 2 * r, FACE_SHARE * 2 * r, h / 2
        V = []
        for j in range(n + 1):
            for i in range(n + 1):
                x, z = w * (i / n - .5), mid + min(w, h * FACE_SHARE) * (j / n - .5)
                d = max(c - z, z - (h - c), 0.)
                q = r - c + math.sqrt(max(c * c - d * d, 0.)) + .004
                V.append((x, -math.sqrt(max(q * q - x * x, 0.)), z))
        F = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
        o = self.face = soft(kit.mesh(self.name + " face", V, F, ink(self._png(self.c.get("face", "neutral"))), parent=self.head))
        uv = o.data.uv_layers.new()
        for q in o.data.loops:
            uv.data[q.index].uv = (q.vertex_index % (n + 1) / n, q.vertex_index // (n + 1) / n)
        o.visible_shadow = False

    def _png(self, expression, shut=False):
        p = f"{self.cards}/face_{self.name}_{expression}{'_shut' if shut else ''}.png"
        if not os.path.exists(p):
            raise SystemExit(f"{p} is missing. Is '{expression}' in faces.json? Then draw the cards again: run.py draw.py")
        return p

    def _arm(self, side, elbow, hand):
        """one sleeve in a single piece with a round elbow, so the stripes never break. Built again when the pose changes"""
        now = tuple(round(v, 4) for v in (*elbow, *hand))
        if self.last.get(side) == now:
            return
        self.last[side] = now
        L, s = self.L, -1 if side == "left" else 1
        half = L.arm_w / 2
        S = Vector((s * (T / 2 + half + .012 * T), 0, L.chin - L.leg_h - .05 * T))
        E, H = (S + Vector((s * v[0] * T, v[1] * T, v[2] * T)) for v in (elbow, hand))
        a, b = (E - S).normalized(), (H - E).normalized()
        bend = a.angle(b)
        side_dir = a.cross(b).normalized() if bend > .26 else Vector((0, 1, 0))
        first = max((Vector(v) for v in ((0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0))), key=lambda v: v.dot(side_dir))
        r = half * 1.19
        d = min(r * math.tan(bend / 2), (E - S).length * .8, (H - E).length * .6)
        r = d / math.tan(bend / 2) if bend > .01 else 0.
        p, q = E - a * d, E + b * d                                    # where the elbow starts and ends
        cuff = H - b * L.hand_w * .62
        C = [S + (p - S) * i / 12 for i in range(13)]
        B = [first.lerp(side_dir, (i / 12) ** 2 * (3 - i / 6)) for i in range(13)]
        if bend > .02:
            mid = p + (b - a * a.dot(b)).normalized() * r
            for i in range(1, 17):
                C.append(mid + Matrix.Rotation(bend * i / 16, 3, a.cross(b).normalized()) @ (p - mid))
                B.append(side_dir)
        C += [q + (cuff - q) * i / 6 for i in range(1, 7)]
        B += [side_dir] * 6
        U = [S.z - L.torso_h / 2]                                      # the stripes start level with the ones of the torso
        for i in range(1, len(C)):
            U.append(U[-1] - (C[i] - C[i - 1]).length)
        for o in self.arms.pop(side, []):
            m = o.data
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(m)
        self.arms[side] = [tube(f"{self.name} {side} arm", C, B, U, half, .03 * T, self.sleeve, self.upper, .025 * T),
                           tube(f"{self.name} {side} wrist", [cuff - b * .03 * T, cuff + b * .05 * T, H], [side_dir] * 3, [0, 0, 0],
                                   L.hand_w * .45, .025 * T, self.skin, self.upper, .02 * T)]
        z = -b
        y = (side_dir - z * side_dir.dot(z)).normalized()
        if y.y < 0 and bend <= .26:
            y = -y
        self.hands[side].location = H
        self.hands[side].rotation_euler = Matrix((y.cross(z), y, z)).transposed().to_euler()

    # ---- one frame
    def pose(self, s, visible=True, near=1.):
        L, R = self.L, math.radians
        k = 1 / math.sqrt(s["squash"])
        # legs: a leg that leans makes the hip lower
        drop = max((L.leg_h * (1 - math.sqrt(max(.3, 1 - (d / L.leg_h) ** 2))) for d, up in s["feet"].values() if up < .02), default=0.)
        for side, (d, up) in s["feet"].items():
            q = math.asin(max(-.7, min(.7, d / L.leg_h)))
            self.legs[side].rotation_euler.x = -q
            self.legs[side].location.z = L.leg_h * math.cos(q) + up if q or up else L.leg_h
            self.ankles[side].rotation_euler.x = q
        self.root.location = (s["x"], s["y"], s["up"])
        self.root.rotation_euler.z = R(s["turn"])
        self.upper.location.z = L.leg_h - drop
        self.upper.rotation_euler = [R(v) for v in s["lean"]]
        self.upper.scale = (k, k, s["squash"])
        self.head.rotation_euler = [R(v) for v in s["head"]]
        self.head.location.z = L.chin - L.leg_h - .005 * T + s["head_up"]
        for side in ("left", "right"):
            self._arm(side, *s[side])
        for o in self.level:
            o.rotation_euler = o.parent.rotation_euler.to_matrix().inverted().to_euler()
        kit.swap(self.face, self._png(s["face"], s["shut"]))
        self._sign(s, visible, near)
        self._drop(s, visible)
        for o in self.root.children_recursive:
            if o not in self.wet:
                o.hide_render = not visible

    def _sign(self, s, visible, near):
        """the number that floats over the head: a flat picture, always in front of the camera. near < 1 = smaller, for close-ups"""
        L, text = self.L, s["sign"] and str(s["sign"])
        if text and text not in self.signs:
            p = f"{self.cards}/sign_{safe(text)}.png"
            if not os.path.exists(p):
                raise SystemExit(f"{p} is missing. Draw the cards again: run.py draw.py")
            o = self.signs[text] = kit.card(f"{self.name} sign {text}", p, L.n("sign_height") / L.px / SIGN_SHARE, foot=(1 - SIGN_SHARE) / 2)
            o.visible_shadow = False
            clean_edges(o.data.materials[0])
        for t, o in self.signs.items():
            o.hide_render = t != text or not visible
        if text:
            o = self.signs[text]
            z = (L.chin + self.top) * self.size + s["up"] + L.n("sign_gap") / L.px * near + s["sign_up"]
            if s["landed"] is not None:
                z += .45 * L.head_r * self.size                       # over the thing that he has on his head
            q = math.radians(s["head"][0])
            o.location = (s["x"], s["y"] + math.sin(q) * self.top * self.size, z)
            o.scale = (s["sign_scale"] * near,) * 3

    def _drop(self, s, visible):
        """something soft that falls on the head and runs down a little"""
        r = self.L.head_r
        if (s["falling"] is None and s["landed"] is None) or not visible:
            for o in self.wet:
                o.hide_render = True
            return
        if not self.lump:
            m = paint(s["drop_color"], .45)
            self.lump = empty(self.name + " lump")
            self.wet += [block("lump", (.72 * r, .72 * r, .64 * r), m, parent=self.lump, edge=.16 * r),
                    block("lump tail", (.36 * r, .36 * r, .5 * r), m, (.05 * r, 0, .45 * r), self.lump, .1 * r)]
            self.splat = empty(self.name + " splat", (0, 0, self.top), self.head)
            self.wet += [block("splat", (1.38 * r, 1.36 * r, .24 * r), m, (0, 0, .05 * r), self.splat, .11 * r),
                    block("splat top", (.72 * r, .78 * r, .24 * r), m, (.22 * r, -.08 * r, .22 * r), self.splat, .11 * r)]
            self.runs = []
            for x, n in ((-.47, .35), (-.03, .30), (.41, .85)):
                self.wet.append(block("splat edge", (.30 * r, .60 * r, .24 * r), m, (x * r, -.72 * r, .03 * r), self.splat, .09 * r))
                o = block("splat run", (.30 * r, .25 * r, n * r), m, (x * r, -.98 * r, 0), self.splat, .1 * r)
                self.runs.append((o, n * r))
                self.wet.append(o)
        down = s["landed"]
        for o in self.wet:
            o.hide_render = (down is None) != (o.parent == self.lump)
        if down is None:
            self.lump.location = (s["x"], s["y"], (self.L.chin + self.top) * self.size + .3 * r + s["falling"] * 2.2 * T)
            self.lump.scale = (self.size,) * 3
        else:
            self.splat.scale.z = .6 + .4 * down
            for o, n in self.runs:
                v = .3 + .7 * down
                o.scale.z, o.location.z = v, .1 * r - n * v / 2


# ------------------------------------------------------------------ hair, hats, clothes, things in the hand. r = half a head
def hair(p, q):
    """kind: short, long (to the chin), bald, bun"""
    r, h, m, kind = p.L.head_r, p.L.head_h, paint(q["color"], .75), q.get("kind", "short")
    pick(dict.fromkeys(("short", "long", "bald", "bun")), kind, "hair")
    hat, edge = bool(p.c.get("hat")), p.L.n("head_corner") * 2 * p.L.head_r
    low = {"bald": .33, "long": .02}.get(kind, .24) * h
    rounded(p.name + " hair back", r * 1.05, (.78 if kind != "bald" or hat else .74) * h - low, min(edge, .2 * r), m, (0, .16 * r, low), p.head)
    if kind == "long":
        for s in (-1, 1):
            block(p.name + " hair side", (.24 * r, 1.0 * r, .76 * h), m, (s * 1.02 * r, -.12 * r, .40 * h), p.head, .1 * r)
    if kind == "bald" or hat:
        return
    dome(p.name + " hair top", r * 1.09, .42 * h, .14 * h, m, (0, .02 * r, .70 * h), p.head)
    for x, w, n in ((-.62, .50, .34), (-.14, .56, .24), (.38, .56, .36), (.74, .30, .52)):
        block(p.name + " fringe", (w * r, .3 * r, n * r), m, (x * r, -math.sqrt(max(.1, 1.02 - x * x)) * r, .79 * h - n * r * .2), p.head, .09 * r)
    p.top = 1.12 * h
    if kind == "bun":
        rounded(p.name + " bun", .52 * r, .72 * r, .24 * r, m, (0, .1 * r, 1.06 * h), p.head)
        p.top = 1.06 * h + .72 * r


def _hat(p, q, z):
    """an empty on the head for the hat. Hats throw no shadow: it would cut the forehead with a hard line"""
    return empty(p.name + " hat", (0, 0, z * p.L.head_h), p.head), p.L.head_r, paint(q["color"], .7), paint(q.get("color2", q["color"]), .7)


def _no_shadow(o):
    for c in o.children_recursive:
        c.visible_shadow = False


def brim(name, r, out, drop, half, mat, at, parent, thick):
    """thin curved visor: a half moon that falls at the sides"""
    V, n = [], 28
    for i in range(n + 1):
        a = math.radians(half * (2 * i / n - 1))
        e = max(math.cos(a * 90 / half), 0.) ** .55
        for t in (0., .5, 1.):
            q = r * .96 + (out * e + r * .04) * t
            V.append((q * math.sin(a), -q * math.cos(a), -drop * math.sin(a) ** 2 * (.75 + .25 * t) - .22 * out * t * e))
    o = soft(kit.mesh(name, V, [(i * 3 + k, i * 3 + k + 1, i * 3 + k + 4, i * 3 + k + 3) for i in range(n) for k in range(2)], mat, at, parent))
    d = o.modifiers.new("thick", "SOLIDIFY")
    d.thickness, d.offset = thick, 0
    return o


def cap(p, q):
    o, r, m, dark = _hat(p, q, .752)
    dome(p.name + " cap", 1.12 * r, 1.04 * r, .25 * r, m, parent=o)
    disc(p.name + " cap band", 1.135 * r, .11 * r, dark, (0, 0, .055 * r), o)
    brim(p.name + " cap brim", 1.087 * r, .72 * r, .25 * r, 66, dark, (0, 0, .08 * r), o, .095 * r)
    disc(p.name + " cap button", .134 * r, .11 * r, dark, (0, 0, 1.07 * r), o)
    _no_shadow(o)
    p.top = .752 * p.L.head_h + 1.12 * r


def hard_hat(p, q):
    o, r, m, dark = _hat(p, q, .76)
    dome(p.name + " helmet", 1.14 * r, .98 * r, .16 * r, m, parent=o)
    disc(p.name + " helmet rim", 1.32 * r, .11 * r, m, (0, 0, .05 * r), o)
    block(p.name + " helmet ridge", (.30 * r, 1.9 * r, .22 * r), dark, (0, 0, .93 * r), o, .08 * r)
    _no_shadow(o)
    p.top = .76 * p.L.head_h + 1.06 * r


def chef(p, q):
    o, r, m, dark = _hat(p, q, .80)
    disc(p.name + " toque band", 1.09 * r, .56 * r, dark, (0, 0, .24 * r), o)
    for x, y, w, z in ((0, .1, 1.12, .44), (-.58, -.2, .66, .5), (.58, -.22, .66, .47), (0, -.5, .68, .54)):
        rounded(p.name + " toque", w * r, 1.02 * r, .42 * r, m, (x * r, y * r, z * r), o, 40)
    _no_shadow(o)
    p.top = .80 * p.L.head_h + 1.56 * r


def beanie(p, q):
    o, r, m, dark = _hat(p, q, .70)
    dome(p.name + " beanie", 1.09 * r, 1.12 * r, .45 * r, m, parent=o)
    rounded(p.name + " beanie cuff", 1.16 * r, .40 * r, .12 * r, dark, (0, 0, -.02 * r), o)
    rounded(p.name + " beanie ball", .24 * r, .44 * r, .2 * r, dark, (0, 0, 1.04 * r), o, 32)
    _no_shadow(o)
    p.top = .70 * p.L.head_h + 1.48 * r


def suit(p, q):
    """white shirt, tie and lapels, drawn as thin flat pieces on the chest"""
    y, u, z = p.front, T / 2, p.L.torso_h / 2
    flat("shirt front", [(-.41 * u, z * .985), (0, -.15 * z), (.41 * u, z * .985)], paint(q.get("shirt", "#F6F6F2"), .8), p.torso, y - .006 * T)
    tie = paint(q.get("tie", "#D9A21B"), .7)
    flat("tie", [(-.10 * u, .72 * z), (-.17 * u, -.30 * z), (0, -.52 * z), (.17 * u, -.30 * z), (.10 * u, .72 * z)], tie, p.torso, y - .018 * T)
    block("tie knot", (.27 * u, .04 * T, .24 * u), tie, (0, y - .018 * T, .84 * z), p.torso, .014 * T)
    lapel = paint(q.get("lapels", "#5A6172"), .8)
    flat("lapel", [(-.41 * u, .985 * z), (-.65 * u, .985 * z), (-.61 * u, .42 * z), (-.02 * u, -.16 * z)], lapel, p.torso, y - .012 * T)
    flat("lapel", [(.41 * u, .985 * z), (.02 * u, -.16 * z), (.61 * u, .42 * z), (.65 * u, .985 * z)], lapel, p.torso, y - .012 * T)


def apron(p, q):
    m, dark, h = paint(q["color"], .85), paint(q.get("color2", q["color"]), .85), p.L.torso_h
    block("apron", (.69 * T, .025 * T, .86 * h), m, (0, p.front - .006 * T, -.07 * h), p.torso, .012 * T)
    block("apron pocket", (.36 * T, .02 * T, .21 * h), dark, (0, p.front - .022 * T, -.24 * h), p.torso, .009 * T)
    for s in (-1, 1):
        block("apron strap", (.09 * T, .02 * T, .16 * h), m, (s * .25 * T, p.front - .005 * T, .42 * h), p.torso, .009 * T)


def overalls(p, q):
    m, gold, h = paint(q["color"], .85), paint(q.get("color2", "#F2C230"), .5), p.L.torso_h
    block("bib", (.66 * T, .025 * T, .40 * h), m, (0, p.front - .006 * T, .06 * h), p.torso, .012 * T)
    block("waist", (1.012 * T, p.L.depth * 1.03, .34 * h), m, (0, 0, -.335 * h), p.torso, .02 * T)
    for s in (-1, 1):
        block("strap", (.11 * T, .025 * T, .30 * h), m, (s * .26 * T, p.front - .004 * T, .355 * h), p.torso, .01 * T)
        disc("button", .035 * T, .02 * T, gold, (s * .26 * T, p.front - .024 * T, .20 * h), p.torso, (PI / 2, 0, 0), 24)


def briefcase(p, q, hand):
    m, w = paint(q.get("color", "#8A5130"), .6), p.L.hand_w
    hand = empty("case turn", parent=hand)
    hand.rotation_euler.z = math.radians(-48)                 # turned, so that the camera sees its side
    return [block("case", (.21 * T, .76 * T, .5 * T), m, (0, 0, -w * .5 - .21 * T), hand, .035 * T),
            block("case handle", (.06 * T, .3 * T, .05 * T), paint(q.get("color2", "#5C3420"), .6), (0, 0, -w * .5 + .06 * T), hand, .015 * T)]


def mug(p, q, hand):
    m, w = paint(q.get("color", "#F6F6F2"), .4), p.L.hand_w
    o = empty("mug", (0, 0, 0), hand)
    p.level.append(o)                                         # stays upright however the arm moves
    y, z = -w * .5 - .09 * T, -.10 * T                        # in front of the hand
    return [rounded("mug", .13 * T, .27 * T, .03 * T, m, (0, y, z), o, 40), disc("coffee", .108 * T, .012 * T, paint("#4A2C1C", .4), (0, y, z + .27 * T), o),
            block("mug handle", (.10 * T, .05 * T, .15 * T), m, (.15 * T, y, z + .135 * T), o, .02 * T)]


def phone(p, q, hand):
    w = p.L.hand_w
    return [block("phone", (.21 * T, .05 * T, .42 * T), paint(q.get("color", "#20242E"), .3), (0, -w * .56, -.03 * T), hand, .025 * T)]


HATS = {"cap": cap, "hard_hat": hard_hat, "chef": chef, "beanie": beanie}
OUTFITS = {"suit": suit, "apron": apron, "overalls": overalls}
HELD = {"briefcase": briefcase, "mug": mug, "phone": phone}
