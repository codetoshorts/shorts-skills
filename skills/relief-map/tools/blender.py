#!/usr/bin/env python3
"""Finds Blender by itself and runs a scene script with no window.

    python3 blender.py find
    python3 blender.py run scene.py [--timeout 600] [--log blender.log] [-- anything your scene.py reads]

Looks in: BLENDER (a path you set), the command line, and the usual folders of macOS, Windows and Linux; the newest one wins.
'run' starts Blender clean (--factory-startup), shows only useful lines, saves everything in the log, and returns an
error code if the script fails."""
import glob
import os
import re
import shutil
import subprocess
import sys

import _common as c

HELP = "not found. It is free: https://www.blender.org/download/ . If it is in an unusual place, set BLENDER to the full path of the program."


def candidates():
    e = os.environ.get("BLENDER")
    if e:
        yield e
        if e.endswith(".app"):
            yield os.path.join(e, "Contents", "MacOS", "Blender")
        return
    w = shutil.which("blender")
    if w:
        yield w
    home = os.path.expanduser("~")
    own = c.home()                                                       # the copy that get_blender.py downloads
    pats = [os.path.join(own, "Blender.app", "Contents", "MacOS", "Blender"), os.path.join(own, "blender", "blender.exe" if os.name == "nt" else "blender")]
    if sys.platform == "darwin":
        for r in ("/Applications", home + "/Applications", "/Applications/*", home + "/Desktop", home + "/Downloads"):
            pats.append(r + "/Blender*.app/Contents/MacOS/Blender")
        pats.append(home + "/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender")
    elif os.name == "nt":
        for r in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), os.environ.get("LOCALAPPDATA", "") + r"\Programs"):
            pats += [r + r"\Blender Foundation\Blender*\blender.exe", r + r"\Steam\steamapps\common\Blender\blender.exe"]
    else:
        pats += ["/snap/bin/blender", "/usr/bin/blender", "/usr/local/bin/blender", "/opt/blender*/blender", home + "/blender*/blender", home + "/Applications/blender*/blender",
                 "/var/lib/flatpak/exports/bin/org.blender.Blender", home + "/.local/share/flatpak/exports/bin/org.blender.Blender", home + "/.steam/steam/steamapps/common/Blender/blender"]
    for p in pats:
        yield from sorted(glob.glob(p), reverse=True)


def version(p):
    try:
        out = subprocess.run([p, "--version"], capture_output=True, text=True, timeout=90).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"Blender (\d+(?:\.\d+)+)", out)
    return m.group(1) if m else None


def find():
    """-> (path, version) of the newest Blender, or (None, None)"""
    best, seen = (None, None), set()
    for p in candidates():
        r = os.path.realpath(p)
        if r in seen or not os.path.isfile(p):
            continue
        seen.add(r)
        v = version(p)
        if v and (best[1] is None or [int(x) for x in v.split(".")] > [int(x) for x in best[1].split(".")]):
            best = (p, v)
    return best


def run(script, args=(), timeout=None, log="blender.log"):
    p, _ = find()
    if not p:
        sys.exit("Blender " + HELP)
    if not os.path.exists(script):
        sys.exit(f"no script {script}")
    env = dict(os.environ)
    env["PYTHONPATH"] = os.path.dirname(os.path.abspath(__file__)) + os.pathsep + env.get("PYTHONPATH", "")
    cmd = [p, "-b", "--factory-startup", "--python-use-system-env", "--python-exit-code", "1", "-P", os.path.abspath(script), "--python-expr", "print('SCRIPT FINISHED', flush=True)", "--", *args]
    os.makedirs(os.path.dirname(os.path.abspath(log)), exist_ok=True)
    with open(log, "w", encoding="utf-8", errors="replace") as f:
        try:
            code = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, timeout=timeout, env=env).returncode
        except subprocess.TimeoutExpired:
            print(f"STOPPED: longer than {timeout:.0f} s. Finished frames are kept; run the same command again to go on.")
            return 124
    text = open(log, encoding="utf-8", errors="replace").read().splitlines()
    if code and "SCRIPT FINISHED" in text:           # everything was saved; some graphics drivers crash only when Blender closes
        code = 0
    if code:
        print("\n".join(text[-25:]))
        print(f"FAILED (code {code}). Whole log: {log}")
        if any(q in line for line in text for q in ("EXCEPTION_ACCESS_VIOLATION", "WGL_ARB", "Unable to initialize a Vulkan", "GPU backend", "Failed to create GPU")):
            print("Blender could not use the graphics card. Update its driver (NVIDIA, AMD or Intel, from their own site), restart the computer and try again. "
                  "Remote and virtual computers without a graphics card cannot draw these styles.")
    else:
        print("\n".join(line for line in text if line.startswith(("KIT", "OK", "NOTE", "WARN"))) or "done")
    return code


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ("find", "run"):
        sys.exit(__doc__)
    if a[0] == "find":
        p, v = find()
        if not p:
            sys.exit("Blender " + HELP)
        return print(f"Blender {v}: {p}")
    rest = a[a.index("--") + 1:] if "--" in a else []
    a = a[1:a.index("--")] if "--" in a else a[1:]
    t, log = None, "blender.log"
    if "--timeout" in a:
        i = a.index("--timeout"); t = float(a[i + 1]); del a[i:i + 2]
    if "--log" in a:
        i = a.index("--log"); log = a[i + 1]; del a[i:i + 2]
    if len(a) != 1:
        sys.exit(__doc__)
    sys.exit(run(a[0], rest, t, log))


if __name__ == "__main__":
    main()
