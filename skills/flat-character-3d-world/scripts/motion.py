"""Where everything is at every moment. state(t) is a pure function: the same second always gives the same picture, so frames can be rendered in any
order, stopped and continued. scene.py uses it inside Blender. Without Blender it also makes a quick plan of the movement:

    python3 TOOLS/run.py motion.py              renders/plan.png: 12 moments with the real drawings on a plain background (about 2 seconds)
    python3 TOOLS/run.py motion.py --count 20 --from 0 --to 2.5

What moves is written in shots.json. Times are seconds of the whole Short, or words of the voice: "w7" = when word number 7 of words.json starts
(the first one is 0), "w7.end" = when it ends, "w7+0.2" and "w7.end-0.1" also work.

A shot:    {"name", "start", "end", "camera": {"zoom": [1, 1.1], "look": [540, 1000], "slide": [0, 0.1]}, "cast": {...}, "actions": [...]}
cast:      "cow": {"drawing": "chew_0", "at": [728, 1204], "size": 0.9, "tilt": 0, "flip": false, "hidden": false, "ground": 1204}
           at = the px of the frame where its feet are. ground = the row it stands over when it is in the air (default: the row of "at").
           The same character twice: "rider" and "rider#2".
actions:   {"who", "do", "start", "end", ...}
    move   to [x, row], from [x, row] (default: where it is), ease line|in|out|both, arc (px up in the middle), spin (degrees), ground (row)
    draw   drawing                       another drawing from "start" on: the face or the pose changes in ONE frame
    loop   drawings [..], every 4        a drawing every 4 frames until "end": chewing, pedaling, walking
    hop    height 14, every 10           small paper-puppet jumps while it walks
    hit    amount 0.1                    squashes and springs back, and dies out by itself
    lean   amount 8, every 20            rocks left and right, degrees
    pop                                  grows from nothing at "start", disappears at "end"
    show, hide
    stick  to "cow", offset [x, y]       stays on another character, for example a hat that landed on it
    shake  amount 8                      of the camera; no "who" """
import json
import math
import os
import re
import sys


def clamp(x, a=0., b=1.):
    return max(a, min(b, x))


def part(t, a, b, ease="both"):
    """how much of the way from a to b, 0..1"""
    x = clamp((t - a) / max(b - a, 1e-6))
    return {"line": x, "in": x * x, "out": 1 - (1 - x) ** 2, "both": x * x * (3 - 2 * x)}[ease]


def spring(d, every=.30, dies=.20):
    """1, then smaller and smaller waves. d = seconds after the hit"""
    return 0. if d < 0 else math.exp(-d / dies) * math.cos(2 * math.pi * d / every)


def mix(a, b, k):
    return a + (b - a) * k


class Story:
    def __init__(self, file="shots.json", numbers=None, words="words.json"):
        self.J = json.load(open(file, encoding="utf-8"))
        self.fps = self.J.get("fps", 30)
        self.words = json.load(open(words, encoding="utf-8")) if os.path.exists(words) else None
        N = numbers or json.load(open("numbers.json", encoding="utf-8"))
        self.horizon, self.feet = N["horizon"]["value"], N["feet"]["value"]
        self.shots = []
        if not self.J.get("shots"):
            sys.exit("shots.json has no shots")
        for i, s in enumerate(self.J["shots"]):
            s.setdefault("name", f"shot {i + 1}")
            if "start" not in s or "end" not in s:
                sys.exit(f"shot '{s['name']}' needs \"start\" and \"end\"")
            q = dict(s, start=self.time(s["start"]), end=self.time(s["end"]))
            q["actions"] = [self.action(a, q) for a in s.get("actions", [])]
            self.shots.append(q)
        for a, b in zip(self.shots, self.shots[1:]):
            if abs(a["end"] - b["start"]) > .5 / self.fps:
                print(f"NOTE: '{a['name']}' ends at {a['end']:.2f} s and '{b['name']}' starts at {b['start']:.2f} s")
        self.frames = round(self.shots[-1]["end"] * self.fps)

    def time(self, v):
        if isinstance(v, (int, float)):
            return float(v)
        m = re.match(r"w(\d+)(\.end)?([+-][\d.]+)?$", v.replace(" ", ""))
        if not m:
            sys.exit(f"time '{v}': write seconds (1.5) or a word (\"w7\", \"w7.end\", \"w7+0.2\")")
        if not self.words:
            sys.exit(f"time '{v}' needs words.json (transcribe.py makes it). Before there is a voice, write seconds")
        if int(m[1]) >= len(self.words):
            sys.exit(f"time '{v}': words.json has {len(self.words)} words, the first one is 0")
        return self.words[int(m[1])]["t1" if m[2] else "t0"] + float(m[3] or 0)

    def action(self, a, shot):
        if a["do"] not in DO and a["do"] != "shake":
            sys.exit(f"shot '{shot['name']}': action '{a['do']}' does not exist: {', '.join(DO)}, shake")
        if a["do"] != "shake" and a.get("who") not in shot["cast"]:
            sys.exit(f"shot '{shot['name']}': '{a.get('who')}' is not in its cast")
        if a.get("ease", "both") not in ("line", "in", "out", "both"):
            sys.exit(f"shot '{shot['name']}': ease '{a['ease']}' does not exist: line, in, out, both")
        return dict(a, start=self.time(a.get("start", shot["start"])), end=self.time(a.get("end", shot["end"])))

    def state(self, t):
        """-> {"shot", "camera": {zoom, look, slide, shake}, "cards": {name: {drawing, x, y, ground, size, tilt, sx, sy, flip, hidden}}}"""
        s = next((q for q in self.shots if t < q["end"] - 1e-6), self.shots[-1])
        C = {}
        for n, c in s["cast"].items():
            C[n] = dict(drawing=c["drawing"], x=c["at"][0], y=c["at"][1], ground=c.get("ground", c["at"][1]), size=c.get("size", 1.), tilt=c.get("tilt", 0.), sx=1., sy=1.,
                        flip=c.get("flip", False), hidden=c.get("hidden", False))
        shake = [0., 0.]
        for a in s["actions"]:
            if a["do"] == "shake":
                d = t - a["start"]
                if 0 <= d < .4:
                    k = a.get("amount", 8) * (1 - d / .4)
                    shake = [shake[0] + k * math.cos(d * 72), shake[1] + .8 * k * math.sin(d * 87 + .6)]
            elif t >= a["start"] - 1e-6 or a["do"] == "pop":
                DO[a["do"]](C[a["who"]], a, t, self, C)
        k, cam = part(t, s["start"], s["end"], "both"), s.get("camera", {})
        z, sl = cam.get("zoom", [1, 1]), cam.get("slide", [0, 0])
        return dict(shot=s["name"], cards=C, camera=dict(zoom=mix(*z, k), slide=mix(*sl, k), look=cam.get("look", [540, 960]), shake=shake))


# ---------------------------------------------------------------- the actions: c = the card, a = the action, t = second
def do_move(c, a, t, S, C):
    k, e = part(t, a["start"], a["end"], a.get("ease", "both")), part(t, a["start"], a["end"], "line")
    x0, y0 = a.get("from", (c["x"], c["y"]))
    on_ground = abs(c["y"] - c["ground"]) < 1 and not a.get("arc") and "ground" not in a
    c["x"], c["y"] = mix(x0, a["to"][0], k), mix(y0, a["to"][1], k) - 4 * a.get("arc", 0) * e * (1 - e)
    c["ground"] = c["y"] if on_ground else mix(c["ground"], a.get("ground", c["ground"]), k)
    c["tilt"] += a.get("spin", 0) * e


def do_draw(c, a, t, S, C):
    c["drawing"] = a["drawing"]


def do_loop(c, a, t, S, C):
    if t < a["end"]:
        c["drawing"] = a["drawings"][int(round((t - a["start"]) * S.fps) // a.get("every", 4)) % len(a["drawings"])]


def do_hop(c, a, t, S, C):
    if t < a["end"]:
        c["y"] -= a.get("height", 14) * abs(math.sin(math.pi * (t - a["start"]) * S.fps / a.get("every", 10)))


def do_hit(c, a, t, S, C):
    k = a.get("amount", .1) * spring(t - a["start"])
    c["sx"], c["sy"] = c["sx"] * (1 + k), c["sy"] * (1 - k)


def do_lean(c, a, t, S, C):
    if t < a["end"]:
        c["tilt"] += a.get("amount", 8) * math.sin(2 * math.pi * (t - a["start"]) * S.fps / a.get("every", 20))


def do_pop(c, a, t, S, C):
    d = t - a["start"]
    c["hidden"] = not (0 <= d + 1e-6 and t < a["end"])
    c["size"] *= clamp(.55 + d / .10 * .6, 0, 1.15) - .15 * clamp((d - .1) / .1)


def do_show(c, a, t, S, C):
    c["hidden"] = False


def do_hide(c, a, t, S, C):
    c["hidden"] = True


def do_stick(c, a, t, S, C):
    o, (x, y) = C[a["to"]], a.get("offset", (0, 0))
    c["x"], c["y"], c["ground"] = o["x"] + x * o["sx"], o["y"] + y * o["sy"], o["ground"] + .5


DO = dict(move=do_move, draw=do_draw, loop=do_loop, hop=do_hop, hit=do_hit, lean=do_lean, pop=do_pop, show=do_show, hide=do_hide, stick=do_stick)


# ---------------------------------------------------------------- the plan, without Blender
def plan(count, t0, t1):
    from PIL import Image, ImageDraw
    from _common import H, W, font, keep_old, rgb
    if not os.path.exists("cards/cards.json"):
        sys.exit("no cards yet. First: python3 TOOLS/run.py draw.py")
    N = json.load(open("numbers.json", encoding="utf-8"))
    S, A, q = Story(numbers=N), json.load(open("cards/cards.json", encoding="utf-8")), 3
    t1 = S.frames / S.fps if t1 is None else t1
    w, h, cols = W // q, H // q, min(6, count)
    page, f, memo = Image.new("RGB", (cols * (w + 8), -(-count // cols) * (h + 8)), "#18181C"), font("Roboto-Variable.ttf", 22, 700), {}
    rows = N["ground_rows"]["value"]
    for i in range(count):
        fr = round(mix(t0, t1 - 1 / S.fps, i / max(1, count - 1)) * S.fps)
        st = S.state(fr / S.fps)
        im = Image.new("RGBA", (w, h), rgb(N["sky_rows"]["value"][-1][1]) + (255,))
        d = ImageDraw.Draw(im)
        for r, c in rows:
            d.rectangle((0, r / q, w, h), fill=rgb(c))
        cam = st["camera"]
        (lx, ly), z = cam["look"], cam["zoom"]
        for n, c in sorted(st["cards"].items(), key=lambda v: v[1]["ground"]):
            if c["hidden"]:
                continue
            key = f"{n.split('#')[0]}_{c['drawing']}"
            if key not in A:
                sys.exit(f"there is no card {key}: add the drawing to numbers.json and run draw.py")
            a = A[key]
            memo[key] = memo.get(key) or Image.open(f"cards/{key}.png").reduce(2)
            k = c["size"] * (c["ground"] - S.horizon) / (S.feet - S.horizon) * z / q
            p = memo[key].resize((max(1, round(a["w"] * k * c["sx"])), max(1, round(a["h"] * k * c["sy"]))), Image.BILINEAR)
            fx = a["foot"][0]
            if c["flip"]:
                p, fx = p.transpose(Image.Transpose.FLIP_LEFT_RIGHT), 1 - fx
            m = 2 * max(p.size)                                  # turned around its feet
            b = Image.new("RGBA", (m, m), (0, 0, 0, 0))
            b.paste(p, (round(m / 2 - fx * p.width), round(m / 2 - a["foot"][1] * p.height)))
            b = b.rotate(-c["tilt"], Image.BILINEAR)
            x, y = (lx + (c["x"] - lx) * z + cam["shake"][0]) / q, (ly + (c["y"] - ly) * z + cam["shake"][1]) / q
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
            lay.paste(b, (round(x - m / 2), round(y - m / 2)))
            im = Image.alpha_composite(im, lay)
        ImageDraw.Draw(im).text((8, 6), f"{fr / S.fps:.2f} s  frame {fr}  {st['shot']}", font=f, fill="black")
        page.paste(im.convert("RGB"), (i % cols * (w + 8), i // cols * (h + 8)))
    os.makedirs("renders", exist_ok=True)
    keep_old("renders/plan.png")
    page.save("renders/plan.png")
    print(f"{S.frames} frames, {S.frames / S.fps:.2f} s -> renders/plan.png")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "-h" in a or "--help" in a:
        sys.exit(__doc__)

    def get(n, d):
        return type(d or 0.)(a[a.index(n) + 1]) if n in a else d
    plan(get("--count", 12), get("--from", 0.), get("--to", None))
