"""Where everything is at any moment. Only numbers: no Blender here.

state(frame) always gives the same answer for the same frame, whatever was drawn before. That is why a render can stop,
go on later, or make one frame alone. scene.py asks for the state of a frame and puts things there.

What each action of shots.json does ("start" and "end" in seconds or in words, see when()):
  tint    a land (a, b) gets its color                         sea_drains   the sea goes down and leaves the seabed
  grow    a line is drawn from its first point to its last     sea_returns  the sea comes back up
  show    a sign pops in at start and leaves at end            ice          white plates float on the sea and drift
Without "end", tint and grow take 0.5 s, and a sign stays until the video ends. "gone" = when a color or a line goes away again."""
import json
import math
import os
import re

UNIT = 162.


def load(path):
    return json.load(open(path, encoding="utf-8"))


NUMBERS = {k: v["value"] for k, v in load("numbers.json").items() if isinstance(v, dict)}
SHOTS = load("shots.json")
FPS = SHOTS["fps"]
WORDS = load("words.json") if os.path.exists("words.json") else []


def when(v):
    """2.4 = seconds | "w12" = when word 12 of words.json starts (the first is w0) | "w12e" = when it ends | "w12-0.2" = a bit before"""
    if isinstance(v, (int, float)):
        return float(v)
    m = re.fullmatch(r"w(\d+)(e?)([+-][\d.]+)?", v)
    if not m:
        raise SystemExit(f"shots.json: '{v}' is not a time. Write seconds (2.4) or a word (w12, w12e, w12-0.2)")
    if int(m[1]) >= len(WORDS):
        raise SystemExit(f"shots.json uses word {m[1]}, but words.json has {len(WORDS)} words. Run transcribe.py first")
    return WORDS[int(m[1])]["t1" if m[2] else "t0"] + float(m[3] or 0)


# ---------------------------------------------------------------- curves: 0 before a, 1 after b
def clamp(x):
    return min(max(x, 0.), 1.)


def ease(t, a, b):
    """starts slowly, ends slowly"""
    s = clamp((t - a) / max(b - a, 1e-6))
    return s * s * (3 - 2 * s)


def brake(t, a, b):
    """starts fast, slows down to stop"""
    return 1 - (1 - clamp((t - a) / max(b - a, 1e-6))) ** 3


def pop(t, a, b):
    """0 -> a bit too big -> 1; shrinks at b"""
    if t < a or t >= b + .2:
        return 0.
    s = clamp((t - a) / .33 + .1)
    v = 1 + 2.9 * (s - 1) ** 3 + 1.9 * (s - 1) ** 2
    if t >= b:
        q = (t - b) / .2
        v *= 1 + .35 * q - 1.35 * q * q
    return max(v, 0.)


# ---------------------------------------------------------------- camera
def camera_named(name):
    if name not in NUMBERS["cameras"]:
        raise SystemExit(f"shots.json: no camera '{name}' in numbers.json. There are: {', '.join(NUMBERS['cameras'])}")
    c = NUMBERS["cameras"][name]
    return [*c["look"], math.log(c["distance"]), c["angle"], c["turn"]]


def camera_at(t):
    """each shot goes from its first camera to its second one. If the next shot starts with another camera, that is a cut"""
    S = SHOTS["shots"]
    s = next((q for q in S if when(q["start"]) <= t < when(q["end"])), S[-1] if t >= when(S[-1]["start"]) else S[0])
    a, b = (camera_named(q) for q in s["camera"])
    k = ease(t, when(s["start"]), when(s.get("camera_done", s["end"])))
    v = [x + (y - x) * k for x, y in zip(a, b)]
    v[2] = math.exp(v[2])
    return v


def place_camera(c):
    """camera of numbers.json -> position and the point it looks at, in units of the map"""
    x, y, distance, angle, turn = c
    lens = NUMBERS["lens_degrees"]
    far = distance * 960 / UNIT / math.tan(math.radians(lens / 2))
    p, g = math.radians(angle), math.radians(turn)
    look = ((x - 540) / UNIT, (960 - y) / UNIT, 0.)
    return (look[0] + math.sin(g) * math.cos(p) * far, look[1] - math.cos(g) * math.cos(p) * far, math.sin(p) * far), look


def axes(at, look):
    """right, up and forward of the camera"""
    f = [b - a for a, b in zip(at, look)]
    n = math.sqrt(sum(q * q for q in f))
    f = [q / n for q in f]
    r = [f[1], -f[0], 0.]
    n = math.hypot(*r[:2])
    r = [q / n for q in r]
    return r, [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]], f


def project(at, look, p):
    """point of the map -> px of the 1080x1920 frame"""
    r, u, f = axes(at, look)
    d = [a - b for a, b in zip(p, at)]
    dot = lambda q: sum(a * b for a, b in zip(q, d))
    z, k = max(dot(f), 1e-3), 960 / math.tan(math.radians(NUMBERS["lens_degrees"] / 2))
    return 540 + k * dot(r) / z, 960 - k * dot(u) / z


# ---------------------------------------------------------------- everything at one moment
def stay(a, t):
    """1 while a color or a line stays; back to 0 from the second "gone", if the action has it"""
    return 1 - ease(t, when(a["gone"]), when(a["gone"]) + .3) if "gone" in a else 1.


def state(frame):
    t = frame / FPS
    s = dict(camera=camera_at(t), tint=dict(a=0., b=0.), lines={}, signs={}, drained=0., ice=0., drift=0.)
    end = when(SHOTS["shots"][-1]["end"]) + 9
    for a in SHOTS["actions"]:
        t0, what = when(a["start"]), a.get("what")
        t1 = when(a["end"]) if "end" in a else end if a["do"] in ("show", "ice") else t0 + .5
        if a["do"] == "tint":
            s["tint"][what] = max(s["tint"][what], ease(t, t0, t1) * stay(a, t))
        elif a["do"] == "grow":
            s["lines"][what] = max(s["lines"].get(what, 0.), brake(t, t0, t1) * stay(a, t))
        elif a["do"] == "show":
            s["signs"][what] = max(s["signs"].get(what, 0.), pop(t, t0, t1))
        elif a["do"] == "sea_drains" and t >= t0:
            s["drained"] = ease(t, t0, t1)
        elif a["do"] == "sea_returns" and t >= t0:
            s["drained"] = 1 - ease(t, t0, t1)
        elif a["do"] == "ice" and t >= t0:
            s["ice"] = brake(t, t0, t0 + .8) * (1 - ease(t, t1, t1 + .3))
            s["drift"] = t - t0
        elif a["do"] not in ("sea_drains", "sea_returns", "ice"):
            raise SystemExit(f"shots.json: motion.py does not know the action '{a['do']}'")
    return s


def key_still():
    """the picture described in shots.json under "still": the one to compare with the reference"""
    k = SHOTS["still"]
    c = camera_named(k["camera"])
    c[2] = math.exp(c[2])
    return dict(camera=c, tint={q: float(q in k["tint"]) for q in "ab"}, lines={q: 1. for q in k["lines"]}, signs={q: 1. for q in k["signs"]},
                drained=float(k["drained"]), ice=float(k.get("ice", 0)), drift=0.)


def last_frame():
    return round(when(SHOTS["shots"][-1]["end"]) * FPS)
