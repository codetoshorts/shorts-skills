"""Reads numbers.json and turns the ratios into sizes. No Blender here, so draw.py, motion.py and scene.py can all use it.

The torso is 2 meters wide and everything else is a ratio of it. The ratios are the ones you SEE in a picture: the front of the torso is a little
closer to the camera than the middle of the head, so head, arms and legs are corrected for that. That way 0.61 in numbers.json is 0.61 on screen."""
import json
import os
import re

W, H = 1080, 1920
T = 2.0                                                   # width of the torso, in meters
FACE_SHARE = .87                                          # the drawn face covers this part of the head
SIGN_SHARE = .6                                           # height of the letter inside its card


def safe(text):
    """a word as part of a file name"""
    return "".join(q if q.isalnum() else "_%x_" % ord(q) for q in str(text))


def read(name):
    if not os.path.exists(name):
        raise SystemExit(f"{name} is not here: run this inside your project folder")
    with open(name, encoding="utf-8") as f:
        try:
            return json.load(f)
        except ValueError as e:
            raise SystemExit(f"{name} is not valid JSON (a comma or a quote is missing or left over): {e}")


COLORS = {"skin", "shirt", "stripes", "trousers", "shoes", "shoe_line", "color", "color2", "on_head", "ground", "grass", "road", "wall", "roof", "moustache", "freckles",
          "curb", "hills", "lower_wall", "strip", "glass", "trunk", "legs", "top", "body", "wing", "tail", "neck", "beak"}


def check_colors(j, where):
    """a color that is not #RRGGBB is said now, with its place, and not deep inside Blender"""
    for k, v in (j.items() if isinstance(j, dict) else enumerate(j) if isinstance(j, list) else ()):
        at = f"{where} > {k}"
        color = k in COLORS or (k == "value" and isinstance(j, dict) and j.get("unit") == "color") or (k == "glasses")
        if color and isinstance(v, str) and not re.fullmatch("#[0-9A-Fa-f]{6}", str(v)):
            raise SystemExit(f"{at}: '{v}' is not a color. Write it like \"#3C6FD1\"")
        check_colors(v, at)


def pick(table, kind, what):
    """one entry of a table of shapes, or a clear message with the names that exist"""
    if kind not in table:
        raise SystemExit(f"{what} '{kind}' does not exist. There are: {', '.join(table)}")
    return table[kind]


class Look:
    def __init__(self, path="numbers.json"):
        self.j = j = read(path)
        check_colors(j, path)
        if not j["characters"]:
            raise SystemExit(f"{path} > characters is empty: at least one person is needed")
        for who, c in j["characters"].items():
            lost = [k for k in ("x", "skin", "shirt", "trousers", "shoes") if c.get(k) is None]
            if not re.fullmatch(r"[\w -]+", who):
                raise SystemExit(f"{path} > characters > '{who}': only letters, digits, spaces, _ and - in a name")
            for k in ("hair", "hat", "outfit", "holds"):
                if c.get(k) and not (isinstance(c[k], dict) and "kind" in c[k]):
                    raise SystemExit(f'{path} > characters > {who} > {k}: write it like {{"kind": "...", "color": "#3A2F33"}}, or null')
            if c.get("sign") is not None:                 # 0 is a number like any other: it must be seen
                c["sign"] = str(c["sign"])
            if lost:
                raise SystemExit(f"{path} > characters > {who}: missing {', '.join(lost)}")
        n = self.n
        self.dist = D = n("camera_distance") * T
        self.depth = n("torso_depth") * T
        front = D / (D - self.depth / 2)                  # how much bigger the front of the torso looks

        def seen(ratio):
            """width of a square bar that looks 'ratio' torsos wide: its own front is also closer"""
            w = ratio * T
            for _ in range(4):
                w = ratio * T * front * (D - w / 2) / D
            return w
        self.head_r = n("head_over_torso") * T * front / 2
        self.head_h = n("head_height_over_width") * self.head_r * 2
        self.torso_h = n("torso_height_over_width") * T
        self.leg_h = n("leg_height_over_torso") * T
        self.leg_w, self.arm_w, self.hand_w = seen(n("leg_width_over_torso")), seen(n("arm_over_torso")), seen(n("hand_over_torso"))
        self.chin = self.leg_h + self.torso_h + n("neck_gap") * T
        self.edge = n("edge_round") * T
        # the camera of the normal shot
        self.px = n("torso_width") / (T * front)          # pixels per meter at depth 1
        self.horizon = n("horizon_row")
        self.people, self.place, self.caption = j["characters"], j["place"], j.get("caption", "")

    def n(self, name):
        try:
            return self.j[name]["value"]
        except KeyError:
            raise SystemExit(f"numbers.json has no '{name}'")

    # ---- from the picture to the world. depth 1 = where the hero stands, 2 = twice as far from the camera
    def x(self, px, depth=1.0):
        return (px - W / 2) / self.px * depth

    def y(self, depth):
        return self.dist * (depth - 1)

    def depth_at_row(self, row):
        """depth of the ground that is seen in this row (it must be under the horizon)"""
        return self.chin * self.px / (row - self.horizon)
