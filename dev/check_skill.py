#!/usr/bin/env python3
"""Checks that the skills follow the common shape and that nothing private is inside. No Blender needed.
    python3 dev/check_skill.py [skill-name ...] [--words FILE]      FILE: one private word per line that must not appear (keep it out of the repository)"""
import ast
import filecmp
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = ["flat-character-3d-world", "toy-block-figures", "relief-map", "night-street"]
SECTIONS = ["## What it makes", "## Rules", "## Step 0", "## Step 1", "## Step 2", "## Step 3", "## Step 4", "## Step 5", "## Step 6", "## Step 7", "## Checks", "## Commands", "## Example", "## Files"]
FILES = ["SKILL.md", "THIRD_PARTY.md", "LICENSE", "scripts/scene.py", "scripts/numbers.json", "example/README.md", "example/still.png", "example/numbers.json", "example/story.md"]
TEXT = (".md", ".py", ".json", ".txt", ".svg", ".geojson", ".csv")
BAD = {"a local path": r"/Users/|/home/\w|/private/tmp|[A-Z]:\\Users\\", "an email": r"[\w.+-]+@[\w-]+\.[a-z]{2,}", "a key": r"sk-[\w-]{16,}|AIza[\w-]{20,}|gh[pous]_\w{20,}|xi-api-key",
       "a real brand": r"\b(lego|duplo|playmobil|minecraft|roblox|minifig\w*)\b", "a promise of views or income": r"\b(guaranteed views|go viral|get rich|make money)\b",
       "Spanish left over": r"\b(fotograma|escena|vaca|noche|mapa|bloques|rótulo)\b", "@account": r"(?<![\w/])@(?!types|param|property|staticmethod|classmethod|lru_cache|functools|dataclass|import|media)[A-Za-z]\w{3,}"}


def check(n, words):
    d, E = os.path.join(ROOT, "skills", n), []
    if not os.path.isdir(d):
        return ["the folder does not exist"]
    for f in FILES:
        if not os.path.isfile(os.path.join(d, f)):
            E.append(f"missing {f}")
    s = open(os.path.join(d, "SKILL.md"), encoding="utf-8").read() if os.path.exists(os.path.join(d, "SKILL.md")) else ""
    m = re.match(r"---\n(.*?)\n---\n", s, re.S)
    if s and not m:
        E.append("SKILL.md must start with --- name/description ---")
    if m:
        h = dict(q.split(":", 1) for q in m[1].splitlines() if ":" in q and not q.startswith(" "))
        if h.get("name", "").strip() != n:
            E.append("name must be the name of the folder")
        t = h.get("description", "").strip()
        if not 200 <= len(t) <= 1000 or "Use when" not in t or f"/{n}" not in t:
            E.append(f"description: 200-1000 characters (now {len(t)}), with 'Use when' and '/{n}'")
        if ": " in t and t[0] not in "\"'":
            E.append("description has ': ' inside: put it between quotes")
        at = [next((i for i, q in enumerate(s.splitlines()) if q.startswith(x)), -1) for x in SECTIONS]
        E += [f"section '{x}' is missing" for x, i in zip(SECTIONS, at) if i < 0]
        if [i for i in at if i >= 0] != sorted(i for i in at if i >= 0):
            E.append("sections are not in the common order")
        if s.count("\n") > 300:
            E.append(f"SKILL.md has {s.count(chr(10))} lines (maximum 300)")
        for f in re.findall(r"\$\{CLAUDE_SKILL_DIR\}/([\w./-]+\w)", s):
            if not os.path.exists(os.path.join(d, f)):
                E.append(f"SKILL.md names {f}, which does not exist")
    total = 0
    for r, ds, fs in os.walk(d):
        ds[:] = [x for x in ds if x != "__pycache__"]
        for f in fs:
            p = os.path.join(r, f)
            q = os.path.relpath(p, d).replace(os.sep, "/")
            total += os.path.getsize(p)
            if f.endswith((".blend", ".blend1", ".mp4", ".wav", ".mp3", ".m4a", ".log", ".pyc")) or re.match(r"(reference|overlay).*\.(png|jpe?g)$", f):
                E.append(f"{q} must not be published")
            if f.endswith((".ttf", ".otf", ".ttc", ".woff2")) and not q.startswith("tools/fonts/"):
                E.append(f"{q}: only the shared fonts")
            if f.endswith(".py"):
                try:
                    ast.parse(open(p, encoding="utf-8").read(), feature_version=(3, 9))
                except SyntaxError as e:
                    E.append(f"{q}: {e}")
            if f.endswith((".png", ".jpg", ".jpeg")):
                raw = open(p, "rb").read()
                for w in (b"/Users/", b"Screenshot", b"Exif\0"):
                    if w in raw:
                        E.append(f"{q} carries private metadata ({w!r}): save it again without it")
            if f.endswith(TEXT) and not q.endswith("-OFL.txt"):
                t = open(p, encoding="utf-8").read()
                for why, x in BAD.items():
                    for hit in re.finditer(x, t, 0 if why in ("a key", "a local path") else re.I):
                        E.append(f"{q}:{t[:hit.start()].count(chr(10)) + 1}: {why}: {hit[0]}")
                E += [f"{q}: private word '{w}'" for w in words if re.search(r"\b" + re.escape(w) + r"\b", t, re.I)]
    if total > 15e6:
        E.append(f"{total / 1e6:.0f} MB: too heavy (maximum 15)")
    src = os.path.join(ROOT, "shared", "tools")
    for r, ds, fs in os.walk(src):
        ds[:] = [x for x in ds if x != "__pycache__"]
        for f in fs:
            if f == ".DS_Store" or f.endswith(".pyc"):
                continue
            q = os.path.relpath(os.path.join(r, f), src)
            p = os.path.join(d, "tools", q)
            if not os.path.exists(p) or not filecmp.cmp(os.path.join(r, f), p, False):
                E.append(f"tools/{q} is not the shared one: python3 dev/sync_tools.py {n}")
    return E


a = sys.argv[1:]
W = []
if "--words" in a:
    i = a.index("--words")
    W = [q.strip() for q in open(a[i + 1], encoding="utf-8") if q.strip()]
    del a[i:i + 2]
bad = 0
for n in a or NAMES:
    E = check(n, W)
    bad += len(E)
    print(f"{n}: " + ("ok" if not E else f"{len(E)} to fix"))
    for e in E:
        print("  -", e)
sys.exit(1 if bad else 0)
