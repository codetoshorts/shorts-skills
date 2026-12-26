#!/usr/bin/env python3
"""Copies what measure.py found (measurements.json) into numbers.json, and says what is still a starting value. No Blender, no extra packages.

    python3 take_numbers.py           copy
    python3 take_numbers.py --look    only show

It understands these names: street, crossline (angle) | person, lamp, disc, x (box) | x_bar, outline (strokes: --part N if it is not part 2)
title1, title2 (text) | asphalt, sidewalk, zebra, window (zone) | rooftops (box: its top)."""
import json
import os
import re
import shutil
import sys

TABLE = [                                           # numbers.json, name in measurements.json, value, how to use it
    ("street_angle", "street", "climbs", None), ("crossing_angle", "crossline", "falls", None),
    ("person_height", "person", "height", None), ("x_size", "x", "width", None),
    ("x_stroke", "x_bar", "part", None), ("ink_width", "outline", "part", None),
    ("text_row_1", "title1", "line1_baseline", None), ("text_row_2", "title2", "line1_baseline", None),
    ("text_size", "title2", "line1_capital", lambda v: round(v / .78)),             # .78 = height of a "b" or a "k" divided by the size of the letters
    ("asphalt", "asphalt", "color", None), ("sidewalk", "sidewalk", "color", None), ("crossing", "zebra", "color", None), ("lit_window", "window", "color", None),
    ("rooftops_from", "rooftops", "top", None)]
RATIOS = [("lamp_tall", "lamp", "height"), ("disc_width", "disc", "width")]      # divided by the height of the person


def pick(values, what, part):
    """one value of a measurement"""
    if what in ("climbs", "falls"):                 # the strongest angle that goes up to the right, or down to the right
        L = [values[k] for k in ("angle1", "angle2", "angle3") if values.get(k) is not None]
        return next((abs(v) for v in L if abs(v) > 3 and (v > 0) == (what == "climbs")), None)
    return values.get(what + part if what == "part" else what)


def main():
    if "-h" in sys.argv or "--help" in sys.argv:
        sys.exit(__doc__)
    part = sys.argv[sys.argv.index("--part") + 1] if "--part" in sys.argv else "2"
    for f in ("measurements.json", "numbers.json"):
        if not os.path.exists(f):
            sys.exit(f"{f} is not in this folder. Run this inside your project folder, after measuring with measure.py")
    M = {i["name"]: i["values"] for i in json.load(open("measurements.json", encoding="utf-8"))["items"]}
    text = open("numbers.json", encoding="utf-8").read()
    J, new = json.loads(text), {}
    for key, name, what, change in TABLE:
        v = pick(M.get(name, {}), what, part)
        if v is None:
            continue
        if what == "part":                          # "14.2 px #FF481C" -> 14.2
            v = float(v.split()[0])
        new[key] = (change(v) if change else v, f"{name}.{what}")
    for key, name, what in RATIOS:
        if name in M and "person" in M:
            new[key] = (round(M[name][what] / M["person"]["height"], 2), f"{name}.{what} / person.height")
    for key, (v, where) in new.items():
        old = J[key]
        print(f"{key}: {old['value']} -> {v}   ({where})")
        line = json.dumps(dict(old, value=v, **{"from": "measurements: " + where}), ensure_ascii=False)
        text = re.sub(r'(?m)^ "' + key + r'": \{.*?\}(,?)$', lambda m: f' "{key}": {line}{m[1]}', text)
    json.loads(text)
    if "--look" not in sys.argv and new:
        shutil.copyfile("numbers.json", "numbers_before.json")
        open("numbers.json", "w", encoding="utf-8").write(text)
        print(f"{len(new)} numbers copied. The old file is numbers_before.json")
    left = [k for k, v in json.loads(text).items() if k != "mine" and v["from"] == "starting value"]
    print("still starting values:", ", ".join(left))


if __name__ == "__main__":
    main()
