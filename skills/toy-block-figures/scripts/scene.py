"""Builds the scene of numbers.json in Blender and renders it. Start it with the tool, never by hand:

  python3 TOOLS/blender.py run scene.py -- --still renders/still_1.png              the picture that numbers.json describes
  python3 TOOLS/blender.py run scene.py -- --still renders/still_2.png --time 2.5   second 2.5 of shots.json
  python3 TOOLS/blender.py run scene.py -- --frames renders/draft_1                 all the frames of shots.json (or --from 0 --to 90)
Options: --scale 0.5 (1 = 1080x1920)   --samples 16   --engine eevee | cycles (slower, softer light)
Several stills in one go: --still renders/a.png,renders/b.png --time still,2.5     (still = the picture of numbers.json)

First draw the faces and the floating numbers: python3 TOOLS/run.py draw.py"""
import argparse
import json
import math
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.getcwd())

import bpy  # noqa: E402
import bl_kit as kit  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402

import blocks  # noqa: E402
import place  # noqa: E402
from look import H, T, W, Look  # noqa: E402
from motion import Motion  # noqa: E402


def options():
    p = argparse.ArgumentParser()
    p.add_argument("--still"); p.add_argument("--time"); p.add_argument("--frames")
    p.add_argument("--from", dest="first", type=int, default=0); p.add_argument("--to", type=int)
    p.add_argument("--scale", type=float, default=.5); p.add_argument("--samples", type=int, default=16)
    p.add_argument("--engine", default="eevee", choices=["eevee", "cycles"])
    a = p.parse_args(kit.args())
    if not a.still and not a.frames:
        raise SystemExit(__doc__)
    return a


def aim(cam, look, c, people):
    """the camera is always level, at the height of the chin or of the face. It never looks down on him"""
    view, who = c["view"], people.get(c["on"])
    x, y, z, px, row, dist = 0., 0., look.chin, look.px, look.horizon, look.dist
    if view != "set":
        if not who:
            raise SystemExit(f"shots.json: the view '{view}' needs \"on\": the name of a character")
        size = look.people[c["on"]].get("size", 1.)
        x, y, z = who["x"], who["y"], look.chin * size
        big = look.n("closeup_head_width") / look.n("head_over_torso") / look.n("torso_width")      # how much bigger a close-up is
        if view == "face":
            px, row, dist, z = px * big, H * .47, dist * .7, z + look.head_h * size * .5
        elif view == "waist":
            px, row, dist = px * (1 + big) / 2, H * .50, dist * .85
        elif view != "full":
            raise SystemExit(f"unknown view '{view}': set, full, waist or face")
    near = (look.px / px) ** .7
    px *= c["zoom"]
    d = cam.data
    cam.location = (x + c["shake"][0], y - dist, z + c["shake"][1])
    d.sensor_fit, d.lens = "VERTICAL", d.sensor_height * dist * px / H
    d.shift_y = (row - H / 2) / H                         # moves the horizon to its row without tilting the camera
    cam.rotation_euler = (math.pi / 2, 0, 0)
    return near


def on_screen(cam, objs):
    """x0, y0, x1, y1 in 1080x1920 pixels, from every point of the shapes"""
    dg = bpy.context.evaluated_depsgraph_get()
    P = []
    for o in objs:
        e = o.evaluated_get(dg)
        m = e.to_mesh()
        P += [world_to_camera_view(bpy.context.scene, cam, e.matrix_world @ v.co) for v in m.vertices]
        e.to_mesh_clear()
    return [round(min(p.x for p in P) * W, 1), round((1 - max(p.y for p in P)) * H, 1), round(max(p.x for p in P) * W, 1),
            round((1 - min(p.y for p in P)) * H, 1)]


def report(cam, people, path):
    """where the parts are in the picture, and the ratios that you can really see"""
    J = {}
    bpy.context.view_layer.update()
    for n, p in people.items():
        if p.torso.hide_render:
            continue
        b = J[n] = dict(head=on_screen(cam, [p.skull]), torso=on_screen(cam, [p.torso]), left_sleeve=on_screen(cam, p.arms["left"][:1]),
                        left_hand=on_screen(cam, list(p.hands["left"].children)[:1]), all=on_screen(cam,
                                [o for o in p.root.children_recursive if o.type == "MESH" and not o.hide_render]))
        for t, o in p.signs.items():
            if not o.hide_render:
                b["sign_card"] = on_screen(cam, [o])
        w = {k: v[2] - v[0] for k, v in b.items()}
        b["ratios"] = dict(head_over_torso=round(w["head"] / w["torso"], 3),
                head_height_over_width=round((b["head"][3] - b["head"][1]) / w["head"], 3),
                           torso_height_over_width=round((b["torso"][3] - b["torso"][1]) / w["torso"],
                                   3), gap_chin_to_torso=round(b["torso"][1] - b["head"][3], 1))
    signs = {n: b["sign_card"] for n, b in J.items() if "sign_card" in b}
    for n, (x0, y0, x1, y1) in signs.items():
        if x0 < -20 or x1 > W + 20 or y0 < -45:
            print(f"WARN {os.path.basename(path)}: the number or word over {n} is cut by the frame. Shorter word, smaller sign_height, or move x")
        for m, q in signs.items():
            if n < m and min(x1, q[2]) - max(x0, q[0]) > 16 and min(y1, q[3]) - max(y0, q[1]) > .4 * min(y1 - y0, q[3] - q[1]):
                print(f"WARN {os.path.basename(path)}: the numbers over {n} and {m} cover each other. Move x or depth of one of them")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(os.path.splitext(path)[0] + ".json", "w", encoding="utf-8") as f:
        json.dump(J, f, indent=1)


def main():
    a = options()
    kit.fresh()
    kit.render_setup(a.samples, a.scale, a.engine)
    look = Look()
    place.build(look)
    people = {n: blocks.Person(n, look) for n in look.people}
    cam = kit.camera((0, -look.dist, look.chin), (0, 0, look.chin))
    acting = Motion(look, acting=bool(a.frames or a.time and a.time.replace("still", "").strip(",")))

    def update(f):
        t = f / acting.fps
        c = acting.camera(t)
        states = {n: acting.person(n, t) for n in people}
        near = aim(cam, look, c, states)
        for n, p in people.items():
            p.pose(states[n], c["people"] is None or n in c["people"], near)

    if a.still:
        paths = a.still.split(",")
        times = a.time.split(",") if a.time else ["still"] * len(paths)
        if len(times) != len(paths):
            raise SystemExit("--still and --time need the same number of values")
        whole = acting.actions, acting.shots
        for path, t in zip(paths, times):
            if t == "still":                                   # exactly what numbers.json says, before any action
                acting.actions, acting.shots = [], [dict(start=0, end=1, view="set")]
                update(0)
            else:
                acting.actions, acting.shots = whole
                update(round(float(t) * acting.fps))
            report(cam, people, path)
            kit.still(path)
    if a.frames:
        last = a.to if a.to is not None else round(acting.seconds * acting.fps)
        kit.frames(a.frames, a.first, last, update)


main()
