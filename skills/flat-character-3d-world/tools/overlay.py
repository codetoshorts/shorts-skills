#!/usr/bin/env python3
"""Puts your picture over the reference, same size, half see-through.

    python3 overlay.py reference.png mine.png [--out overlay.png] [--alpha 0.5] [--outline head,torso] [--box x0,y0,x1,y1]

Makes overlay.png (both, one on top of the other) and overlay_side.png (reference | mine | both).
--outline draws the outlines traced by measure.py: reference in yellow, mine in pink (run 'measure.py compare mine.png' first).
--box enlarges one part (for example the head). For your eyes only: do not publish pictures that contain somebody else's frame."""
import argparse
import json
import os
import sys

from _common import H, W, fit, font, keep_old, need, xy

need("numpy", "PIL")
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("reference"); p.add_argument("mine")
    p.add_argument("--out", default="overlay.png"); p.add_argument("--alpha", type=float, default=.5)
    p.add_argument("--outline"); p.add_argument("--box")
    a = p.parse_args()
    for f in (a.reference, a.mine):
        if not os.path.exists(f):
            sys.exit(f"no picture {f}")
    (r, c1), (m, c2) = fit(Image.open(a.reference)), fit(Image.open(a.mine))
    for n, c in (("reference", c1), ("yours", c2)):
        if c > .02:
            print(f"NOTE: the {n} picture is not 9:16, so its sides were cut {100 * c:.0f}%")
    o = Image.blend(r, m, a.alpha)
    d = ImageDraw.Draw(o)
    for n in (a.outline or "").split(","):
        for pre, col in (("", (255, 230, 0)), ("mine_", (255, 0, 160))) if n else ():
            f = f"measure/{pre}{n.strip()}_points.json"
            if not os.path.exists(f):
                print(f"NOTE: no outline {f}")
                continue
            q = [tuple(v) for v in json.load(open(f))]
            d.line(q + q[:1], fill=col, width=3)
    A, B = np.asarray(r, float), np.asarray(m, float)
    for y0, y1, n in ((0, H // 3, "top third"), (H // 3, 2 * H // 3, "middle third"), (2 * H // 3, H, "bottom third")):
        t = B[y0:y1].mean((0, 1)) - A[y0:y1].mean((0, 1))
        print(f"{n}: mine is {t.mean():+.0f} in lightness; red {t[0]:+.0f}, green {t[1]:+.0f}, blue {t[2]:+.0f}")
    P = [r, m, o]
    if a.box:
        b = tuple(int(v) for v in xy(a.box, 4))
        s = min(W / (b[2] - b[0]), H / (b[3] - b[1]))
        P = [q.crop(b).resize((round((b[2] - b[0]) * s), round((b[3] - b[1]) * s)), Image.LANCZOS) for q in P]
    base, ext = os.path.splitext(a.out)
    keep_old(a.out); P[2].save(a.out)
    w, h = P[0].width * 2 // 3, P[0].height * 2 // 3
    s = Image.new("RGB", (w * 3 + 40, h + 50), (24, 24, 28))
    f, d = font("Roboto-Variable.ttf", 28, 700), ImageDraw.Draw(s)
    for k, (q, n) in enumerate(zip(P, ("REFERENCE", "MINE", "BOTH"))):
        s.paste(q.resize((w, h), Image.LANCZOS), (k * (w + 20), 50)); d.text((k * (w + 20) + 8, 10), n, font=f, fill="white")
    keep_old(f"{base}_side{ext}"); s.save(f"{base}_side{ext}")
    print(f"-> {a.out} and {base}_side{ext}. Open both and list everything that does not line up, in pixels.")


if __name__ == "__main__":
    main()
