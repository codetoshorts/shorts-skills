"""Where everything is at second t. A pure function: the same t always gives the same answer, so any frame can be rendered alone and in any order.
It reads shots.json. No Blender here. The acting is the FACE: the body only breathes, turns its head, moves an arm.

Every action has "at" (seconds) or "at_word" (number of a word in words.json, the first is 0), and "who":
  face   to: a name of faces.json. It changes on that very frame
  head   to: [nod, tilt, turn] in degrees (nod < 0 looks up, turn > 0 looks to the right of the picture), over: seconds
  arm    side: left | right (of the picture), to: a name of POSES, over
  turn   to: degrees, the whole body, over
  sign   text: "3", a word, or null to take it away
  walk   to_x: pixel column where he stops, over
  hop    height: 0.1 (of the torso width)
  drop   color: something lands on his head at this moment (it starts to fall 0.35 s before)
  shake  the camera, no "who" """
import math
import os

from look import T, pick, read

# elbow and hand, measured from the shoulder in torso widths: [sideways (+ = away from the body), forward (- = to the camera), up]
POSES = {
    "rest": ((.02, -.02, -.485), (.046, -.07, -.827)),
    "think": ((.03, -.09, -.57), (-.505, -.47, -.51)),
    "hold": ((.046, -.22, -.536), (-.12, -.70, -.49)),
    "head": ((.24, -.20, -.36), (-.02, -.36, .22)),
    "shrug": ((.107, -.05, -.536), (.378, -.38, -.383)),
    "raise": ((.27, -.13, -.20), (.30, -.21, .43)),
    "point": ((.27, -.05, -.33), (.633, -.13, -.45)),
}
NEEDS = {"face": ["who", "to"], "head": ["who", "to"], "arm": ["who", "side", "to"], "turn": ["who", "to"], "sign": ["who", "text"], "walk": ["who", "to_x"],
         "hop": ["who"], "drop": ["who"], "shake": []}
FALL = .35                                                # seconds that a falling thing needs


def clamp(v):
    return max(0., min(1., v))


def smooth(v):
    v = clamp(v)
    return v * v * (3 - 2 * v)


def spring(v, s=1.9):
    """0 to 1, goes a little too far and comes back"""
    v = clamp(v) - 1
    return 1 + (s + 1) * v ** 3 + s * v * v


def ring(age, seconds=.45, waves=2.5):
    """wobble after a hit: 1 at the start, dies away"""
    return 0. if age < 0 or age > seconds * 2 else math.cos(2 * math.pi * waves * age / (seconds * 2)) * math.exp(-4 * age / seconds)


def mix(a, b, v):
    return tuple(mix(p, q, v) for p, q in zip(a, b)) if isinstance(a, (tuple, list)) else a + (b - a) * v


def track(start, moves, t, default_over):
    """a value that goes from one action to the next"""
    v = start
    for k, (a, to) in enumerate(moves):
        if t < a["t"]:
            break
        until = min(t, moves[k + 1][0]["t"]) if k + 1 < len(moves) else t
        over = a.get("over", default_over)
        v = mix(v, to, smooth((until - a["t"]) / over) if over else 1.)
    return v


class Motion:
    def __init__(self, look, shots="shots.json", words="words.json", acting=True):
        self.look, self.j = look, read(shots)
        for who, c in look.people.items():
            for side in ("left_arm", "right_arm"):
                pick(POSES, c.get(side, "rest"), f"{who}, {side}: pose")
        if not acting:                                     # only the picture of numbers.json: whatever shots.json says can wait
            self.j = {"fps": self.j.get("fps", 30), "shots": [dict(start=0, end=1, view="set")]}
        self.fps = self.j.get("fps", 30)
        w = read(words) if os.path.exists(words) else []

        def word(n, side):
            if n >= len(w):
                raise SystemExit(f"shots.json uses word {n}, but words.json has {len(w)} words" + ("" if w else " (there is no words.json yet: use start, end and at)"))
            return w[n][side]
        self.shots = self.j["shots"]
        if not self.shots:
            raise SystemExit("shots.json has no shots: it needs at least one")
        faces = {k: 1 for k in read("faces.json") if not k.startswith("_")}
        for who, c in look.people.items():
            pick(faces, c.get("face", "neutral"), f"{who}: face")
        for n, s in enumerate(self.shots):
            if "from_word" in s:
                s["start"] = 0. if n == 0 else word(s["from_word"], "t0")
                s["end"] = word(s["to_word"], "t1")
        for a, b in zip(self.shots, self.shots[1:]):       # no holes between shots
            a["end"] = b["start"]
        self.actions = self.j.get("actions", [])
        for a in self.actions:
            lost = [k for k in pick(NEEDS, a.get("do"), "shots.json: action") if k not in a]
            if lost or not ("at" in a or "at_word" in a):
                raise SystemExit(f"shots.json: the action {a} needs {', '.join(lost or ['at or at_word'])}")
            a["t"] = word(a["at_word"], "t0") if "at_word" in a else a["at"]
            self._known(a.get("who"))
            if a["do"] == "sign" and a["text"] is not None:
                a["text"] = str(a["text"])
            if a["do"] == "face":                          # said now, not in the middle of a long render
                pick(faces, a["to"], "shots.json: face")
            if a["do"] == "arm":
                pick(POSES, a["to"], "shots.json: arm pose")
        for s in self.shots:
            self._known(s.get("on"))
        self.actions.sort(key=lambda a: a["t"])
        self.seconds = max(self.j.get("seconds", 0), self.shots[-1]["end"])

    def _known(self, who):
        if who is not None and who not in self.look.people:
            raise SystemExit(f"shots.json says '{who}', but in numbers.json there are only: {', '.join(self.look.people)}. Put the new name in shots.json too")

    def shot(self, t):
        return [s for s in self.shots if s["start"] <= t + 1e-6 or s is self.shots[0]][-1]

    def _of(self, who, do, **k):
        return [a for a in self.actions if a["do"] == do and a.get("who") == who and all(a.get(p) == q for p, q in k.items())]

    def person(self, who, t):
        """everything about one character at second t. Lengths in meters, angles in degrees"""
        c, L = self.look.people[who], self.look
        k = c.get("depth", 1.)
        name = sum(ord(q) * (i + 3) for i, q in enumerate(who))
        s = dict(x=L.x(c["x"], k), y=L.y(k), turn=track(c.get("turn", 0), [(a, a["to"]) for a in self._of(who, "turn")], t, .3))
        # ---- face, with a very small jump of the head each time it changes
        s["face"], age = c.get("face", "neutral"), 9.
        for a in self._of(who, "face"):
            if a["t"] <= t + 1e-6:
                s["face"], age = a["to"], t - a["t"]
        pop = math.sin(math.pi * clamp(age / .2))
        # ---- blinking: about every 3 seconds, 3 frames, never on a new face
        n = int(max(0, t) / 3.1)
        at = n * 3.1 + 1.2 + 1.5 * abs(math.sin(name + n * 7.7))
        s["shut"] = at <= t < at + 3 / self.fps and age > .4
        # ---- arms and head
        for side in ("left", "right"):
            s[side] = track(POSES[c.get(side + "_arm", "rest")], [(a, POSES[a["to"]]) for a in self._of(who, "arm", side=side)], t, .25)
        s["head"] = track(tuple(c.get("head", (0, 0, 0))), [(a, tuple(a["to"])) for a in self._of(who, "head")], t, .2)
        # ---- breathing: the only thing that never stops
        b = math.sin(2 * math.pi * (t / 3.2 + name * .13))
        s["squash"] = 1 + .006 * b - .015 * pop
        s["lean"] = (.4 * b, .8 * math.sin(2 * math.pi * (t / 4.3 + name * .37)), 0.)
        s["head_up"], s["up"] = .015 * T * pop, 0.
        # ---- number over the head
        s["sign"], age = c.get("sign"), 9.
        for a in self._of(who, "sign"):
            if a["t"] <= t + 1e-6:
                s["sign"], age = a["text"], t - a["t"]
        s["sign_scale"] = .55 + .45 * spring((age + 1 / self.fps) / .2)
        s["sign_up"] = .012 * T * math.sin(2 * math.pi * t / 2.4 + name)
        # ---- hops
        for a in self._of(who, "hop"):
            v = (t - a["t"]) / .3
            if 0 <= v < 1:
                s["up"] = a.get("height", .1) * T * 4 * v * (1 - v)
            s["squash"] -= .05 * ring(t - a["t"] - .3, .2)
        # ---- something that falls on the head
        drops = self._of(who, "drop")
        s["falling"], s["landed"], s["drop_color"] = None, 1. if c.get("on_head") and not drops else None, c.get("on_head") or "#FBFBF7"
        for a in drops:
            age = t - a["t"]
            s["drop_color"] = a.get("color", s["drop_color"])
            if -FALL <= age < 0:
                s["falling"] = 1 - (1 + age / FALL) ** 2             # 1 = high up, 0 = on the head
            if age >= 0:
                s["landed"] = smooth((age + 1 / self.fps) / .4)     # how far it has run down
                s["squash"] -= .07 * ring(age)
                s["lean"] = (s["lean"][0] + 3 * ring(age, .5), s["lean"][1], 0.)
        self._walk(who, t, s, c.get("size", 1.), k)
        return s

    def _walk(self, who, t, s, size, k):
        """feet stay where they step: a foot on the ground moves back exactly as fast as the body moves forward"""
        s["feet"] = {"left": (0., 0.), "right": (0., 0.)}
        for a in self._of(who, "walk"):
            if t < a["t"]:
                break
            x0, x1, over = s["x"], self.look.x(a["to_x"], k), a.get("over", 1.)
            total, way = abs(x1 - x0), 1 if x1 > x0 else -1
            v = clamp((t - a["t"]) / over)
            v = .75 * v + .25 * smooth(v)                          # nearly constant speed, softer at both ends
            s["x"] = x0 + (x1 - x0) * v
            if total < .01 or t > a["t"] + over + .25:
                continue
            steps = max(1, round(total / (.55 * T * size)))
            L = total / steps
            done = total * v
            i = min(int(done / L), steps - 1)                       # step number now
            u = done / L - i
            land = [0., 0.] + [min((j + 1.5) * L, total) for j in range(steps)]      # where each foot lands, one foot after the other
            swing, stay = i % 2, 1 - i % 2
            f = {swing: (land[i] + (land[i + 2] - land[i]) * smooth(u), .14 * T * math.sin(math.pi * u)), stay: (land[i + 1], 0.)}
            if v >= 1:                                             # last small step: feet together
                q = smooth((t - a["t"] - over) / .25)
                f = {swing: (land[-1] + (total - land[-1]) * q, 0.), stay: (land[-2] + (total - land[-2]) * q, .08 * T * math.sin(math.pi * q))}
            for n, side in enumerate(("left", "right")):
                s["feet"][side] = ((f[n][0] - done) / size, f[n][1] / size)
            on = smooth((t - a["t"] + .1) / .2) * (1 - smooth((t - a["t"] - over) / .25))
            s["turn"] += (way * 90 - s["turn"]) * on
            s["lean"] = (s["lean"][0], s["lean"][1], s["lean"][2] - way * 28 * on)          # chest and head stay open to the camera
            s["head"] = (s["head"][0], s["head"][1], s["head"][2] - way * 26 * on)
            g = math.sin(math.pi * (done / L)) * on
            for n, side in ((1, "left"), (-1, "right")):
                e, h = s[side]
                s[side] = ((e[0], e[1] + .09 * n * g, e[2]), (h[0], h[1] + .20 * n * g, h[2]))

    def camera(self, t):
        """which view, how much it has moved in, and the shake"""
        s = self.shot(t)
        v = clamp((t - s["start"]) / max(.01, s["end"] - s["start"]))
        c = dict(view=s.get("view", "set"), on=s.get("on"), zoom=1 + (s.get("zoom_to", 1.) - 1) * smooth(v), people=s.get("people"), shake=(0., 0.))
        for a in self.actions:
            if a["do"] in ("drop", "shake"):
                q = .02 * T * a.get("strength", 1.) * ring(t - a["t"], .25, 3)
                c["shake"] = (c["shake"][0] + q * .6, c["shake"][1] + q)
        return c
