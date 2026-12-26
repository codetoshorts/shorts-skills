"""When things happen. Plain Python, no Blender: shots.json + a time in seconds -> the state of everything at that time.

It is a pure function: the picture of second 1.4 is the same whether you render the whole Short or only that frame.
Times in shots.json are seconds, or words of the voice once words.json exists: "word 12" = when word 12 starts, "word 12 end" = when it ends
(the first word is 0). You can add seconds: "word 12 + 0.2"."""
import json
import math
import os
import re


def clamp(u, a=0., b=1.):
    return max(a, min(b, u))


def smooth(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)


def glide(u, edge=.18):
    """even speed with a short start and a short stop"""
    u, v = clamp(u), 1 / (1 - edge)
    if u < edge:
        return v * u * u / (2 * edge)
    if u > 1 - edge:
        return 1 - v * (1 - u) ** 2 / (2 * edge)
    return v * (u - edge / 2)


def spring(frames, speed=.55, calm=.20):
    """0 -> 1, goes a little too far and settles. frames = since it started"""
    return 0. if frames <= 0 else 1 - math.exp(-calm * frames) * (math.cos(speed * frames) + calm / speed * math.sin(speed * frames))


class Path:
    """smooth line through points (x, y) of the street, measured in meters"""
    def __init__(self, points, n=24):
        P = [tuple(map(float, p)) for p in points]
        if len(P) < 2:
            raise SystemExit("a trail needs two points or more")
        self.P = []
        for i in range(len(P) - 1):
            a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
            for k in range(n):
                t = k / n
                self.P.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
        self.P.append(P[-1])
        self.M = [0.]
        for a, b in zip(self.P, self.P[1:]):
            self.M.append(self.M[-1] + math.dist(a, b))
        self.length = self.M[-1]

    def at(self, m):
        """-> x, y, heading after m meters"""
        m = clamp(m, 0., self.length)
        i = next((k for k in range(1, len(self.M)) if self.M[k] >= m), len(self.M) - 1)
        a, b = self.P[i - 1], self.P[i]
        u = (m - self.M[i - 1]) / max(1e-9, self.M[i] - self.M[i - 1])
        p, q = self.P[max(0, i - 3)], self.P[min(len(self.P) - 1, i + 2)]
        return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, math.atan2(q[1] - p[1], q[0] - p[0])

    def meters(self, where):
        """a number is already meters; a point [x, y] is the place of the trail closest to it"""
        if isinstance(where, (int, float)):
            return float(where)
        return self.M[min(range(len(self.P)), key=lambda k: math.dist(self.P[k], where))]


class Timeline:
    MOVES = ("walk", "run", "drive")
    KNOWN = MOVES + ("draw", "stamp", "show", "hide", "place", "look")

    def __init__(self, file, trails, words="words.json"):
        J = json.load(open(file, encoding="utf-8"))
        self.words = json.load(open(words, encoding="utf-8")) if os.path.exists(words) else None
        self.fps, self.still = J.get("fps", 30), J.get("still_time")
        self.paths = {k: Path(t["points"]) for k, t in trails.items()}
        self.shots, self.actions = J["shots"], []
        for s in self.shots:
            s["start"], s["end"] = self.time(s["start"]), self.time(s["end"])
            if s["end"] <= s["start"]:
                raise SystemExit(f"shot '{s.get('name')}': it ends before it starts")
            for a in s.get("actions", []):
                if a.get("do") not in self.KNOWN:
                    raise SystemExit(f"shot '{s.get('name')}': \"do\" must be one of {', '.join(self.KNOWN)}, not {a.get('do')}")
                if a["do"] in self.MOVES + ("place", "look") and not a.get("who"):
                    raise SystemExit(f"shot '{s.get('name')}': {a['do']} needs \"who\"")
                if a["do"] in ("draw", "stamp") and not a.get("what"):
                    raise SystemExit(f"shot '{s.get('name')}': {a['do']} needs \"what\": \"x\", \"alert\" or \"trail NAME\"")
                a["start"] = self.time(a.get("start", s["start"]))
                a["end"] = self.time(a.get("end", a["start"]))
                if a["do"] in self.MOVES:
                    self.route(a)
                self.actions.append(a)
        self.actions.sort(key=lambda a: a["start"])
        self.seconds = self.shots[-1]["end"]
        self.frames = round(self.seconds * self.fps)

    def time(self, v):
        if isinstance(v, (int, float)):
            return float(v)
        m = re.fullmatch(r"\s*word (\d+)( end)?\s*(?:([+-])\s*([\d.]+))?\s*", v)
        if not m:
            raise SystemExit(f'time "{v}": write seconds (1.5) or "word 12", "word 12 end", "word 12 + 0.2"')
        if not self.words:
            raise SystemExit(f'"{v}" needs words.json (transcribe.py makes it from your voice). Until then write seconds.')
        if int(m[1]) >= len(self.words):
            raise SystemExit(f'"{v}": the voice has only {len(self.words)} words, from 0 to {len(self.words) - 1}')
        return self.words[int(m[1])]["t1" if m[2] else "t0"] + (float(m[4]) * (-1 if m[3] == "-" else 1) if m[3] else 0.)

    def route(self, a):
        if a["end"] <= a["start"]:
            raise SystemExit(f"{a['do']} {a.get('who')}: needs an 'end' after its 'start'")
        if "along" in a:
            if a["along"] not in self.paths:
                raise SystemExit(f"there is no trail called '{a['along']}': {', '.join(self.paths) or 'numbers.json has no trails'}")
            p = self.paths[a["along"]]
            a["path"], a["m0"], a["m1"] = p, p.meters(a.get("from", 0.)), p.meters(a.get("to", p.length))
        else:
            if not all(isinstance(a.get(k), (list, tuple)) for k in ("from", "to")):
                raise SystemExit(f"{a['do']} {a.get('who')}: write 'from' and 'to' as points, like [1.3, 0], or 'along' with the name of a trail")
            a["path"] = p = Path([a["from"], a["to"]])
            a["m0"], a["m1"] = 0., p.length

    def shot(self, t):
        return next((s for s in self.shots if s["start"] <= t < s["end"]), self.shots[-1] if t >= self.shots[0]["start"] else self.shots[0])

    def camera(self, t, home):
        """camera of this moment: the values of the shot, moving smoothly from "from" to "to" if it has them"""
        s = self.shot(t)
        c = s.get("camera", {})
        a, b = {**home, **c.get("from", c)}, {**home, **c.get("to", c.get("from", c))}
        u = smooth((t - s["start"]) / (s["end"] - s["start"]))
        mix = lambda p, q: [mix(x, y) for x, y in zip(p, q)] if isinstance(p, (list, tuple)) else p + (q - p) * u
        return {k: mix(a[k], b[k]) for k in home}

    def actor(self, who, start, t):
        """start = dict(at, facing). -> dict(at, heading, mode, meters, since, visible, look). mode: stand, walk, run or drive"""
        x, y = start["at"]
        S = dict(at=(x, y), heading=math.radians(start.get("facing", 0)), mode="stand", meters=0., since=99., visible=start.get("visible", True), look=start.get("look", "camera"), moving=False)
        for a in self.actions:
            if a["start"] > t + 1e-9 or a.get("who") != who:
                continue
            k = a["do"]
            if k in self.MOVES:
                u = glide((t - a["start"]) / (a["end"] - a["start"]), a.get("edge", .12))
                m = a["m0"] + (a["m1"] - a["m0"]) * u
                x, y, h = a["path"].at(m)
                if a["m1"] < a["m0"] and k != "drive":
                    h += math.pi
                S.update(at=(x, y), heading=h, mode=k, meters=abs(m - a["m0"]) + a.get("step", 0.), since=t - a["end"], moving=t < a["end"], hold=a.get("hold", k == "run"), visible=True)
            elif k == "place":
                S.update(at=tuple(a["at"]), heading=math.radians(a.get("facing", 0)), mode="stand", since=99., visible=True, moving=False)
            elif k in ("show", "hide"):
                S["visible"] = k == "show"
            if "look" in a:
                S["look"] = a["look"]
        return S

    def trail(self, name, t):
        """-> meters drawn, and a function that says how many frames ago the tip passed a given meter. 0 = not drawn yet"""
        p, done, born = self.paths[name], 0., lambda m: 99.
        for a in self.actions:
            if a["start"] > t + 1e-9 or a.get("what") != "trail " + name:
                continue
            if a["do"] == "show":
                done, born = p.length, lambda m: 99.
            elif a["do"] == "hide":
                done = 0.
            elif a["do"] == "draw":
                m0, m1 = p.meters(a.get("from", 0.)), p.meters(a.get("to", p.length))
                T = max(1e-6, a["end"] - a["start"])
                done = m0 + (m1 - m0) * glide((t - a["start"]) / T, .1)
                born = lambda m, a=a, m0=m0, m1=m1, T=T: 99. if m <= m0 else (t - a["start"] - T * (m - m0) / max(1e-6, m1 - m0)) * self.fps + 1
        return done, born

    def sign(self, what, t):
        """x, alert: frames since it was stamped, or -1 when it is not there"""
        since = -1
        for a in self.actions:
            if a["start"] <= t + 1e-9 and a.get("what") == what:
                since = -1 if a["do"] == "hide" else (t - a["start"]) * self.fps + 1 if a["do"] == "stamp" else 99
        return since
