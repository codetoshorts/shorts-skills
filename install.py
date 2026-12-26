#!/usr/bin/env python3
"""Installs the four skills for Claude Code. macOS, Windows and Linux; only needs Python 3.9 or newer.

    python3 install.py                      all four, for every project of this user
    python3 install.py --only relief-map    one skill (repeat --only for more)
    python3 install.py --project FOLDER     only inside that project
    python3 install.py --voice              also the free tool that finds the time of every word of your recording
    python3 install.py --check              say what is there and what is missing; install nothing

An older copy of a skill is moved to .claude/skills-backup, never deleted. Blender (free) is downloaded if it is missing. No administrator password."""
import argparse
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--only", action="append")
    p.add_argument("--project")
    p.add_argument("--voice", action="store_true")
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    if sys.version_info < (3, 9):
        sys.exit("Python 3.9 or newer is needed")
    src = os.path.join(HERE, "skills")
    names = sorted(n for n in os.listdir(src) if os.path.isfile(os.path.join(src, n, "SKILL.md")))
    for n in a.only or []:
        if n not in names:
            sys.exit(f"there is no skill '{n}'. They are: {', '.join(names)}")
    names = a.only or names
    if not names:
        sys.exit("no skills in this folder: download it again")
    if a.project and not os.path.isdir(a.project):
        sys.exit(f"no folder {a.project}")
    root = os.path.join(os.path.abspath(a.project) if a.project else os.path.expanduser("~"), ".claude")
    dest = os.path.join(root, "skills")
    for n in names:
        to = os.path.join(dest, n)
        if a.check:
            print(" ok     " if os.path.isfile(os.path.join(to, "SKILL.md")) else " MISSING", f"/{n}")
            continue
        new = os.path.join(root, "skills-new-" + n)              # copied whole first, so a failed copy never replaces a good skill
        if os.path.exists(new):
            shutil.rmtree(new)
        shutil.copytree(os.path.join(src, n), new, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
        if os.path.lexists(to):
            b = os.path.join(root, "skills-backup")
            os.makedirs(b, exist_ok=True)
            old = os.path.join(b, f"{n}-{time.strftime('%Y%m%d-%H%M%S')}")
            shutil.move(to, old)
            print("  older copy moved to", old)
        os.makedirs(dest, exist_ok=True)
        os.rename(new, to)
        print(f" ok      /{n} -> {to}")
    sys.stdout.flush()
    r = subprocess.run([sys.executable, os.path.join(src, names[0], "tools", "setup.py")] + (["--check"] if a.check else []) + (["--voice"] if a.voice else [])).returncode
    if not a.check:
        print("\nOpen Claude Code in a new empty folder and type /" + names[0])
    sys.exit(r)


if __name__ == "__main__":
    main()
