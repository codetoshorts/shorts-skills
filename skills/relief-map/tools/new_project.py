#!/usr/bin/env python3
"""Starts a Short: copies the scene, the starting numbers and the drawing scripts of this skill into a folder of yours.

    python3 new_project.py my_short              the starting files
    python3 new_project.py my_short --example    the finished example, to see it work first

You change the copies, never the skill. It does not write over files that are already there."""
import os
import shutil
import sys

from _common import HERE


def main():
    a = [q for q in sys.argv[1:] if not q.startswith("-")]
    if len(a) != 1 or "-h" in sys.argv or "--help" in sys.argv:
        sys.exit(__doc__)
    skill, n = os.path.dirname(HERE), 0
    for src in ["scripts"] + (["example"] if "--example" in sys.argv else []):       # the example goes on top of the starting files
        base = os.path.join(skill, src)
        for r, ds, fs in os.walk(base):
            ds[:] = [d for d in ds if d != "__pycache__"]
            for f in fs:
                p = os.path.join(r, f)
                q = os.path.relpath(p, base)
                if f == ".DS_Store" or f.endswith(".pyc") or (src == "scripts" and "--example" in sys.argv and os.path.exists(os.path.join(skill, "example", q))):
                    continue
                to = os.path.join(a[0], q)
                if os.path.exists(to):
                    print("kept, it was already there:", to)
                    continue
                os.makedirs(os.path.dirname(os.path.abspath(to)), exist_ok=True)
                shutil.copyfile(p, to)
                n += 1
    print(f"{n} files -> {a[0]}. Work inside that folder.")


if __name__ == "__main__":
    main()
