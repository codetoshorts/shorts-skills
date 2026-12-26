#!/usr/bin/env python3
"""Many frames in one picture, with their time: the quick way to look at a movement before you call it finished.

    python3 sheet.py renders/draft_1 | short.mp4 [--count 12] [--from 0 --to 3.5] [--fps 30] [--cols 6] [--out sheet.png]"""
import argparse
import glob
import os
import re
import subprocess
import sys
import tempfile

from _common import ffmpeg, font, keep_old, need

need("PIL")
from PIL import Image, ImageDraw  # noqa: E402


def pictures(folder):
    """finished frames of a folder, in order"""
    L = [(int(m.group(1)), f) for f in glob.glob(os.path.join(glob.escape(folder), "*")) for m in [re.search(r"(\d+)\.(?:png|jpg|jpeg)$", f, re.I)] if m and not os.path.basename(f).startswith("part_")]
    return sorted(L)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("source"); p.add_argument("--count", type=int, default=12); p.add_argument("--fps", type=float, default=30)
    p.add_argument("--from", dest="t0", type=float, default=0); p.add_argument("--to", type=float)
    p.add_argument("--cols", type=int, default=6); p.add_argument("--out", default="sheet.png")
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        if os.path.isdir(a.source):
            L = pictures(a.source)
        elif os.path.exists(a.source):
            if subprocess.run([ffmpeg(), "-v", "error", "-i", a.source, "-vf", f"fps={a.fps},scale=-2:640", tmp + "/v_%05d.png"]).returncode:
                sys.exit("cannot read that video")
            L = [(n - 1, f) for n, f in pictures(tmp)]
        else:
            sys.exit(f"nothing at {a.source}")
        L = [(n, f) for n, f in L if n / a.fps >= a.t0 - 1e-6 and (a.to is None or n / a.fps <= a.to)]
        if not L:
            sys.exit("no frames there")
        k = min(a.count, len(L))
        L = [L[round(i * (len(L) - 1) / max(1, k - 1))] for i in range(k)]
        h, cols = 480, min(a.cols, k)
        T = []
        for n, f in L:
            q = Image.open(f)
            if q.mode == "RGBA":
                q = Image.alpha_composite(Image.new("RGBA", q.size, (90, 90, 96, 255)), q)
            T.append((n, q.convert("RGB").resize((round(q.width * h / q.height), h), Image.LANCZOS)))
        w = T[0][1].width
        s = Image.new("RGB", (cols * (w + 8), -(-k // cols) * (h + 36)), (24, 24, 28))
        d, ft = ImageDraw.Draw(s), font("Roboto-Variable.ttf", 22, 700)
        for i, (n, q) in enumerate(T):
            x, y = i % cols * (w + 8), i // cols * (h + 36)
            s.paste(q, (x, y + 32)); d.text((x + 6, y + 3), f"{n / a.fps:.2f} s  frame {n}", font=ft, fill="white")
        keep_old(a.out); s.save(a.out)
    print(f"{k} frames -> {a.out}")


if __name__ == "__main__":
    main()
