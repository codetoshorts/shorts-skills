#!/usr/bin/env python3
"""Captions as see-through 1080x1920 pictures, one per frame, timed to the words. No Blender needed.

    python3 captions.py words.json    --style flat   --out captions_png [--seconds 15] [--fps 30]
    python3 captions.py captions.json --style night  --out captions_png --words words.json
    python3 captions.py styles                       prints the four styles as JSON; save one, change it, use --style my_style.json
Add --only 12,40 to make just those frames (a quick look).

words.json     [{"word": "cow", "t0": 0.51, "t1": 0.80}]  -> grouped by itself
captions.json  [{"text": "YOURS SAYS [red]THREE[/]", "t0": 9.8, "t1": 11.6}]
               instead of t0/t1: "from_word": 12, "to_word": 14 (numbers of words.json, first = 0), so a new recording moves it by itself
               "line": 1 or 2 = its row in the 'night' style; "|" in the text = new line
               [red] or any color of the style, or [#FFAA00], until [/]
Styles: flat = 1-2 words with a black edge at 70% | blocks = small capitals, up to two lines, one red word |
        map = one plain word | night = two big lines on top that rise word by word. Also writes OUT/captions.srt."""
import json
import os
import re
import sys

from _common import H, W, font, need, rgb

need("PIL")
from PIL import Image, ImageChops, ImageDraw, ImageFilter  # noqa: E402

K = 3                                                          # drawn 3 times bigger, then reduced: clean edges
COMMON = dict(weight=None, color="#FFFFFF", edge=0, edge_color="#000000", shadow=None, upper=False, strip=False, words=2, max_width=930, line_height=1.25, enter="cut", colors={})
STYLES = {
    "flat": dict(font="ArchivoBlack-Regular.ttf", size=73, edge=6, shadow=[0, 4, 3, .75], baselines=[1376], words=1),
    "blocks": dict(font="Montserrat-ExtraBold.ttf", size=43, edge=4, upper=True, baselines=[1404, 1478], max_width=832, words=4, colors={"red": "#E4040D"}),
    "map": dict(font="Roboto-Variable.ttf", weight=700, size=50, shadow=[1, 3, 2, .6], strip=True, baselines=[1399], words=1),
    "night": dict(font="ArchivoBlack-Regular.ttf", size=78, color="#EFEDEC", baselines=[300, 396], words=3, enter="rise", colors={"orange": "#FA7957", "lime": "#D6FF3A", "violet": "#8F96FF"}),
}


def style(s):
    if s in STYLES:
        return {**COMMON, **STYLES[s]}
    if not os.path.exists(s):
        sys.exit(f"--style must be {', '.join(STYLES)} or a JSON file")
    J = json.load(open(s, encoding="utf-8"))
    return {**COMMON, **STYLES[J.get("base", "flat")], **J}


def parse(text, st):
    """-> [[(word, color)]] by line"""
    L, col = [[]], st["color"]
    for p in re.split(r"(\[/?[\w#]*\]|\|)", text):
        if p == "|":
            L.append([])
        elif p == "[/]":
            col = st["color"]
        elif p.startswith("[") and p.endswith("]"):
            n = p[1:-1]
            if n not in st["colors"] and not n.startswith("#"):
                sys.exit(f"color [{n}] is not in this style: {', '.join(st['colors']) or 'none'}. Or write [#RRGGBB]")
            col = st["colors"].get(n, n)
        else:
            for w in p.split():
                w = w.strip(".,;:!?") if st["strip"] else w
                if w:
                    L[-1].append((w.upper() if st["upper"] else w, col))
    return [q for q in L if q]


class Draw:
    def __init__(self, st):
        self.st, self.memo = st, {}

    def layout(self, text):
        """wraps to max_width; if one line is still too wide the letters get smaller. -> size, [[(word, color, x)]]"""
        st, size = self.st, float(self.st["size"])
        while True:
            f = font(st["font"], size * K, st["weight"])
            gap, wide = f.getlength("n") * .5 / K, lambda w: f.getlength(w) / K
            out = []
            for L in parse(text, st):
                out.append([])
                for w, c in L:
                    if out[-1] and st["enter"] == "cut" and sum(wide(q[0]) + gap for q in out[-1]) + wide(w) > st["max_width"]:
                        out.append([])
                    out[-1].append((w, c))
            tot = [sum(wide(w) for w, _ in L) + gap * (len(L) - 1) for L in out]
            if max(tot or [0]) <= st["max_width"] or size < 20:
                break
            size *= max(.8, min(.98, st["max_width"] / max(tot)))
        res = []
        for L, t in zip(out, tot):
            x, r = W / 2 - t / 2, []
            for w, c in L:
                r.append((w, c, x)); x += wide(w) + gap
            res.append(r)
        return size, res

    def word(self, w, c, size, opacity=1.):
        key = (w, c, size, round(opacity, 3))
        if key not in self.memo:
            st = self.st
            f = font(st["font"], size * K, st["weight"])
            M = int(st["edge"] + 24)
            ww, hh = int(f.getlength(w) / K) + 2 * M + 4, int(size * 1.6) + 2 * M
            b = M + round(size * 1.1)
            ink = Image.new("L", (ww * K, hh * K), 0)
            ImageDraw.Draw(ink).text((M * K, b * K), w, font=f, fill=255, anchor="ls")
            big = ink
            if st["edge"]:
                big = Image.new("L", ink.size, 0)
                ImageDraw.Draw(big).text((M * K, b * K), w, font=f, fill=255, anchor="ls", stroke_width=round(st["edge"] * K))
            ink, big = (q.resize((ww, hh), Image.BOX) for q in (ink, big))

            def flat(mask, col, op=1.):
                o = Image.new("RGBA", mask.size, rgb(col) + (0,))
                o.putalpha(mask.point(lambda v: int(v * op * opacity)))
                return o
            back = Image.new("RGBA", (ww, hh), rgb(st["edge_color"]) + (0,))
            if st["shadow"]:
                dx, dy, bl, op = st["shadow"]
                back = Image.alpha_composite(back, flat(ImageChops.offset(big, dx, dy).filter(ImageFilter.GaussianBlur(bl)), st["edge_color"], op))
            if st["edge"]:
                back = Image.alpha_composite(back, flat(big, st["edge_color"]))
            self.memo[key] = (back, flat(ink, c), M, b)          # edges first, ink after: a letter never covers its neighbor
        return self.memo[key]

    def frame(self, caps, f):
        st, page = self.st, Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for c in caps:
            if not c["f0"] <= f < c["f1"]:
                continue
            size, L = self.layout(c["text"])
            B, first = st["baselines"], int(c.get("line", 1)) - 1
            step = B[1] - B[0] if len(B) > 1 else size * st["line_height"]
            if len(L) > 1 and len(B) == 1:
                first_y = B[0] - (len(L) - 1) * step / 2
            else:
                first_y = B[0] + first * step
            i = 0
            for n, line in enumerate(L):
                y, lay = first_y + n * step, Image.new("RGBA", (W, H), (0, 0, 0, 0))
                put = []
                for w, col, x in line:
                    dy, op = 0., 1.
                    if st["enter"] == "rise":
                        life = c["f1"] - c["f0"]
                        p = min(1., (f - c["f0"] - i * min(3., life * .4 / max(1, sum(map(len, L)))) + 1) / min(12., life * .5))
                        i += 1
                        if p <= 0:
                            continue
                        dy, op = size * .95 * (1 - p) ** 3, min(1., p * 1.25)
                    back, ink, M, b = self.word(w, col, size, op)
                    put.append((back, ink, round(x - M), round(y - b + dy)))
                for k in (0, 1):
                    for q in put:
                        lay.alpha_composite(q[k], (max(0, q[2]), max(0, q[3])), (max(0, -q[2]), max(0, -q[3])))
                if st["enter"] == "rise":                      # letters come up from behind an invisible edge
                    lay.paste((0, 0, 0, 0), (0, min(H, round(y + size * .30)), W, H))
                page = Image.alpha_composite(page, lay)
        return page


def group(words, st, fps):
    """words of the voice -> captions. Very short words travel with the next one; a full stop or a pause always cuts"""
    out, i = [], 0
    while i < len(words):
        g = [words[i]]
        while i + len(g) < len(words):
            n, last = words[i + len(g)], g[-1]
            if re.search(r"[.,;:!?]$", last["word"]) or n["t0"] - last["t1"] > .25:
                break
            if len(g) >= st["words"] and not (len(g) == 1 and len(re.sub(r"\W", "", last["word"])) <= 2):
                break
            g.append(n)
        out.append(dict(text=" ".join(w["word"] for w in g), t0=g[0]["t0"], t1=g[-1]["t1"]))
        i += len(g)
    return out


def times(caps, words, fps, total):
    for n, c in enumerate(caps):
        if "from_word" in c:
            if not words:
                sys.exit("this file uses from_word: add --words words.json")
            try:
                c["t0"], c["t1"] = words[c["from_word"]]["t0"], words[c.get("to_word", c["from_word"])]["t1"]
            except IndexError:
                sys.exit(f"caption {n + 1}: words.json has only {len(words)} words (the first is 0)")
        if "t0" not in c or "t1" not in c:
            sys.exit(f"caption {n + 1} needs t0 and t1, or from_word and to_word")
        c["f0"], c["f1"] = round(c["t0"] * fps), round(c["t1"] * fps)
    for a in caps:                                             # short holes are closed: no blinking between captions
        nx = [b["f0"] for b in caps if b["f0"] > a["f0"] and b.get("line", 1) == a.get("line", 1)]
        a["f1"] = max(a["f1"], a["f0"] + 1)
        if nx and (min(nx) - a["f1"] <= .3 * fps):
            a["f1"] = min(nx)
        if total:
            a["f1"] = min(a["f1"], total)
    return caps


def stamp(f, fps):
    t = round(1000 * f / fps)
    return f"{t // 3600000:02d}:{t // 60000 % 60:02d}:{t // 1000 % 60:02d},{t % 1000:03d}"


def main():
    a = sys.argv[1:]
    if a == ["styles"]:
        return print(json.dumps({k: {**COMMON, **v} for k, v in STYLES.items()}, indent=1))
    o = dict(style="flat", out="captions_png", fps="30", seconds=None, words=None, only=None)
    f = []
    while a:
        q = a.pop(0)
        if q.startswith("--") and q[2:] in o and a:
            o[q[2:]] = a.pop(0)
        elif q.startswith("-"):
            sys.exit(__doc__)
        else:
            f.append(q)
    if len(f) != 1 or not os.path.exists(f[0]):
        sys.exit(__doc__ if len(f) != 1 else f"no file {f[0]}")
    fps, st = float(o["fps"]), style(o["style"])
    J = json.load(open(f[0], encoding="utf-8"))
    if not J:
        sys.exit("that file has no words")
    words = json.load(open(o["words"], encoding="utf-8")) if o["words"] else None
    caps = group(J, st, fps) if "word" in J[0] else J
    total = round(float(o["seconds"]) * fps) if o["seconds"] else None
    caps = times(caps, words, fps, total)
    total = total or max(c["f1"] for c in caps)
    D = Draw(st)
    for c in caps:
        s, L = D.layout(c["text"])
        if s < .8 * st["size"]:
            print(f"NOTE: '{c['text']}' is long, its letters got {100 * s / st['size']:.0f}% of their size: use fewer words")
        if len(L) > max(2, len(st["baselines"])):
            print(f"NOTE: '{c['text']}' takes {len(L)} lines")
    os.makedirs(o["out"], exist_ok=True)
    last = None
    todo = [int(x) for x in o["only"].split(",")] if o["only"] else range(total)
    for n in todo:
        q = D.frame(caps, n)
        p, b = os.path.join(o["out"], f"cap_{n:05d}.png"), q.tobytes()
        if last and last[0] == b:
            open(p, "wb").write(last[1])
        else:
            q.save(p, compress_level=3)
            last = (b, open(p, "rb").read())
    with open(os.path.join(o["out"], "captions.srt"), "w", encoding="utf-8") as s:
        for n, c in enumerate(sorted(caps, key=lambda c: c["f0"]), 1):
            text = re.sub(r"\[/?[^\]]*\]", "", c["text"]).replace("|", " ")
            s.write(f"{n}\n{stamp(c['f0'], fps)} --> {stamp(c['f1'], fps)}\n{text}\n\n")
    print(f"{len(caps)} captions, {len(todo)} frames -> {o['out']}/cap_00000.png ... and captions.srt")


if __name__ == "__main__":
    main()
