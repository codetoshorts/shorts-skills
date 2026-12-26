#!/usr/bin/env python3
"""Run once per computer. Makes a private Python folder with the free packages the tools need, and downloads the official Blender (free) if it is missing.

    python3 setup.py            numpy, Pillow, imageio-ffmpeg (brings a free ffmpeg)
    python3 setup.py --voice    also faster-whisper: finds the time of every word of your recording, on this computer
    python3 setup.py --check    only say what is there; install nothing

No administrator password. It touches nothing outside one folder (printed below). Delete that folder to undo it."""
import os
import shutil
import subprocess
import sys

import _common as c
import blender
import get_blender

BASE = ["numpy", "pillow", "imageio-ffmpeg"]


def has(m):
    p = c.venv_python()
    return os.path.exists(p) and subprocess.run([p, "-c", f"import {m}"], capture_output=True).returncode == 0


def main():
    if "-h" in sys.argv or "--help" in sys.argv:
        return print(__doc__)
    check, voice = "--check" in sys.argv, "--voice" in sys.argv
    if sys.version_info < (3, 9):
        sys.exit("Python 3.9 or newer is needed (free): python.org, or on a Mac: xcode-select --install")
    bad = 0
    print("Private folder:", c.home(), flush=True)
    if not check:
        if not os.path.exists(c.venv_python()):
            os.makedirs(c.home(), exist_ok=True)
            if subprocess.run([sys.executable, "-m", "venv", os.path.join(c.home(), "venv")]).returncode:
                sys.exit("Python could not make its private folder. On Ubuntu/Debian: sudo apt install python3-venv")
        want = BASE + (["faster-whisper"] if voice else [])
        if subprocess.run([c.venv_python(), "-m", "pip", "install", "-q", "--disable-pip-version-check", *want]).returncode:
            sys.exit("The packages could not be downloaded (see above). Check the connection and run it again.")
    for m, n in (("numpy", "numpy"), ("PIL", "Pillow"), ("imageio_ffmpeg", "imageio-ffmpeg")):
        ok = has(m)
        bad += not ok
        print(" ok     " if ok else " MISSING", n)
    print(" ok     " if has("faster_whisper") else " later  ", "faster-whisper (word times of your voice)" + ("" if has("faster_whisper") else ": setup.py --voice when you have a recording"))
    if shutil.which("ffmpeg"):
        print(" ok      ffmpeg:", shutil.which("ffmpeg"))
    if not check and not blender.find()[0]:
        try:
            get_blender.main()
        except (SystemExit, OSError, subprocess.CalledProcessError) as e:
            print("         " + str(e))
    p, v = blender.find()
    bad += not p
    print(f" ok      Blender {v}: {p}" if p else " MISSING Blender: " + blender.HELP)
    if p and int(v.split(".")[0]) < 5:
        print("         note: tested on Blender 5.3; older versions may differ")
    print("Ready." if not bad else "Not ready yet: see MISSING above.")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
