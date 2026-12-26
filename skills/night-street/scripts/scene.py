"""One picture or many frames of a night street. Runs inside Blender:

    python3 TOOLS/blender.py run scene.py -- --still renders/still_1.png [--time 2.2] [--scale 0.5] [--samples 16] [--no-text]
    python3 TOOLS/blender.py run scene.py -- --frames renders/draft_1 [--from 0 --to 78]

numbers.json   the look (measured) and, inside "mine", your character, place and signs
shots.json     when things move            captions.json   the text on top
You rarely need to change this file. The parts are in night_look, night_people, night_place, night_signs and night_time."""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True

import bpy  # noqa: E402
import bl_kit as kit  # noqa: E402

import night_check as check  # noqa: E402
import night_look as L  # noqa: E402
import night_people as people  # noqa: E402
import night_place as place  # noqa: E402
import night_signs as signs  # noqa: E402
import night_time as time_  # noqa: E402

p = argparse.ArgumentParser(prog="scene.py")
p.add_argument("--still"); p.add_argument("--frames"); p.add_argument("--time", type=float)
p.add_argument("--scale", type=float, default=.5); p.add_argument("--samples", type=int, default=16)
p.add_argument("--from", dest="first", type=int, default=0); p.add_argument("--to", dest="last", type=int)
p.add_argument("--every", type=int, default=1, help="only one frame of every N: a quick look at the movement")
p.add_argument("--no-text", action="store_true", help="still without the text on top")
A = p.parse_args(kit.args())
if not (A.still or A.frames):
    p.error("say --still picture.png or --frames folder")


def read(name, default=None):
    if default is not None and not os.path.exists(name):
        return default
    try:
        return json.load(open(name, encoding="utf-8"))
    except FileNotFoundError:
        raise SystemExit(f"{name} is not in this folder: run the command inside your project folder")
    except json.JSONDecodeError as e:
        raise SystemExit(f"{name} is not well written: line {e.lineno}, {e.msg}")


# ---------------------------------------------------------------- read the numbers
J = read("numbers.json")
MINE, N, view = check.mine(J["mine"]), L.N, L.view
N.update(check.look(J))
kit.fresh()
HOME = L.home_camera()
cam = MINE.get("camera", {})
home = dict(look_at=cam.get("look_at", [3.3, 4.2]), zoom=cam.get("zoom", 1.), turn=HOME["turn"], tilt=HOME["tilt"])
T = time_.Timeline("shots.json", MINE.get("trails", {}))
t0 = A.time if A.time is not None else (T.time(T.still) if T.still is not None else T.seconds / 2)
view.set(home["turn"], home["tilt"], home["zoom"], home["look_at"])
S0 = view.S / home["zoom"]
json.dump(dict(base="night", font="ArchivoBlack-Regular.ttf", size=N["text_size"], baselines=[N["text_row_1"], N["text_row_2"]], color=N["sign_white"],
               colors={k: signs.color(k, True) for k in ("orange", "lime", "violet", "red")}), open("caption_style.json", "w"), indent=1)      # captions.py --style caption_style.json

# ---------------------------------------------------------------- build everything once
P, W = MINE["place"], {}
for o in P.get("things", []):
    if o["what"] == "lamp":
        L.LAMPS.append((*o["at"], o.get("pool", 1.75)))
place.street(P.get("crossing"))
place.houses(P["houses"])
place.things(P.get("things", []))
roofs = place.rooftops(P["rooftops"]) if P.get("rooftops") else None
veil = signs.veil()

ACTORS = {}                                         # name -> (what to move, starting place, disc)


def add_person(name, d, disc=None, ring=False):
    ACTORS[name] = dict(kind="person", parts=people.person(name, d), start=d, disc=signs.Disc(disc, ring) if disc else None)


add_person("hero", MINE["hero"], MINE["hero"].get("disc"))
for k, d in enumerate(MINE.get("others", [])):
    add_person(d.get("name", f"other {k + 1}"), d, d.get("disc"))
F = MINE.get("follower", {"kind": "none"})
if F["kind"] == "person":
    add_person("follower", F, F.get("disc", "orange"), True)
elif F["kind"] != "none":
    ACTORS["follower"] = dict(kind="car", parts=place.vehicle("follower", F["kind"], F["color"], F.get("lights", True)), start=F, disc=None)
G = MINE.get("ghost")
if G:                                               # the see-through copy that does the wrong thing
    with L.layer("ghost", (signs.color(G.get("color", N["ghost_color"])), N["ghost_tint"])):
        ACTORS["ghost"] = dict(kind="person", parts=people.person("ghost", MINE["hero"]), start=G, disc=None)
trails = {k: signs.Trail(T.paths[k], d["color"], d.get("feet", True)) for k, d in MINE.get("trails", {}).items()}
with L.layer("signs"):
    x_sign, alert = signs.cross(), signs.alert()
known = {f"trail {k}" for k in trails} | {"x", "alert"}
for a in T.actions:                                 # a typing mistake in shots.json must not go unnoticed
    if "who" in a and a["who"] not in ACTORS:
        raise SystemExit(f"shots.json: nobody is called '{a['who']}'. There are: {', '.join(ACTORS)}")
    if "what" in a and a["what"] not in known:
        raise SystemExit(f"shots.json: there is no sign '{a['what']}'. There are: {', '.join(sorted(known))}")


def family(o):
    return [o] + [q for c in o.children for q in family(c)]


for a in ACTORS.values():
    a["root"] = a["parts"]["root"]
    a["objects"] = [o for o in family(a["root"]) if o.type == "MESH"] + ([g for _, g in a["parts"]["glows"]] if a["kind"] == "car" else [])
    a["objects_disc"] = [o for o in family(a["disc"].e) if o.type == "MESH"] if a["disc"] else []


# ---------------------------------------------------------------- one moment. It looks only at t, never at the frame before
def pose(s, t):
    if s["mode"] == "walk":
        q = people.walk(s["meters"])
    elif s["mode"] == "run":
        q = people.run(s["meters"])
    else:
        return people.stand(t)
    if s.get("hold") or s["since"] <= 0:            # "hold": the last step stays frozen
        return q
    return people.blend(q, people.stand(t), time_.smooth(s["since"] / .3))


def look(s, q):
    """turns the head: "camera", "ahead", or degrees (+ = to their left)"""
    goal, limit = s["look"], math.radians(40 if s["mode"] == "run" else 74)
    yaw, nod = q["head"]
    if goal == "camera":
        d = math.atan2(-view.F.y, -view.F.x) - s["heading"]
        yaw, nod = yaw + max(-limit, min(limit, (d + math.pi) % (2 * math.pi) - math.pi)), nod - .10
    elif goal != "ahead":
        yaw += max(-1.3, min(1.3, math.radians(goal)))
    return dict(q, head=(yaw, nod))


def moment(t):
    now = {}
    for k, a in ACTORS.items():
        s = now[k] = T.actor(k, a["start"], t)
        for o in a["objects"] + a["objects_disc"]:
            o.hide_render = not s["visible"]
    c = T.camera(t, home)
    follow = T.shot(t).get("camera", {}).get("follow")
    if follow:                                      # the camera goes with somebody; look_at is then the distance to them
        x, y = now[follow]["at"]
        c["look_at"] = [x + c["look_at"][0], y + c["look_at"][1]]
    view.set(c["turn"], c["tilt"], c["zoom"], c["look_at"])
    for k, a in ACTORS.items():
        s, m = now[k], a["parts"]
        if a["kind"] == "car":
            place.set_vehicle(m, s["at"], s["heading"], s["meters"])
        else:
            people.place(m, (*s["at"], signs.ground(s["at"][1]) + .015), s["heading"], look(s, pose(s, t)))
            if a["disc"]:
                a["disc"].put(s["at"])
    for k, q in trails.items():
        q.draw(*T.trail(k, t), time_.spring)
    for e, name, who, size in ((x_sign, "x", MINE.get("x_on", "ghost"), 1.), (alert, "alert", "hero", 1.)):
        n = T.sign(name, t)
        for o in e.children:
            o.hide_render = n < 0
        if n >= 0:
            if who not in now:
                raise SystemExit(f"x_on: nobody is called '{who}'")
            x, y = view.pixel((*now[who]["at"], .95 if name == "x" else 2.35))
            grow = view.S / S0 * (1 + 1.1 * (1 - time_.spring(n, .60, .30)) if name == "x" else time_.spring(n))
            signs.set_glass(e, x, y, grow)
    signs.set_glass(veil)
    if roofs:
        place.set_rooftops(roofs, S0)
    L.refresh()
    return now


# ---------------------------------------------------------------- three layers: street, see-through copy, signs
def layers():
    s = bpy.context.scene
    s.view_layers[0].name = "scene"
    for n in ("ghost", "signs"):
        L.collection(n)
        s.view_layers.new(n)
    for v in s.view_layers:
        for c in v.layer_collection.children:
            c.exclude = c.name != v.name
    s.render.film_transparent = True
    if hasattr(s, "compositing_node_group"):        # Blender 5
        g = bpy.data.node_groups.new("Layers", "CompositorNodeTree")
        g.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        s.compositing_node_group, out = g, g.nodes.new("NodeGroupOutput")
    else:
        s.use_nodes = True
        g = s.node_tree
        g.nodes.clear()
        out = g.nodes.new("CompositorNodeComposite")
    last = None
    for n, f in (("scene", 1.), ("ghost", N["ghost_opacity"]), ("signs", 1.)):
        r = g.nodes.new("CompositorNodeRLayers")
        r.layer = n
        if last is None:
            last = r.outputs["Image"]
            continue
        a = g.nodes.new("CompositorNodeAlphaOver")
        pictures = [i for i in a.inputs if i.type == "RGBA"]
        g.links.new(last, pictures[0])              # below, then above
        g.links.new(r.outputs["Image"], pictures[1])
        next(i for i in a.inputs if i.name.startswith("Fac")).default_value = f
        last = a.outputs[0]
    g.links.new(last, out.inputs[0])
    s.render.use_compositing = True


kit.render_setup(A.samples, A.scale, "eevee")            # only Eevee: in Cycles the outlines cover the people
bpy.context.scene.render.filter_size = 1.1
kit.sky("#000000")
if A.still:
    captions = [] if A.no_text else read("captions.json", [])
    for c in captions:
        if "from_word" in c and T.words:
            if max(c["from_word"], c.get("to_word", 0)) >= len(T.words):
                raise SystemExit(f"captions.json: '{c['text']}' asks for a word after the last one. The voice has words 0 to {len(T.words) - 1}")
            c["t0"], c["t1"] = T.words[c["from_word"]]["t0"], T.words[c.get("to_word", c["from_word"])]["t1"]
    with L.layer("signs"):
        text = signs.title([c for c in captions if "t0" in c], t0)
layers()

if A.still:
    now = moment(t0)
    signs.set_glass(text)
    L.refresh()
    kit.still(A.still)
    for o in text.children:                         # text wider than the picture
        b = L.pixels([o])
        if b and (b[0] < 30 or b[2] > 1050):
            print(f"WARN the line '{o.data.body}' is wider than the picture: shorten it or split it in two lines")
    street = math.degrees(math.atan(math.tan(math.radians(view.turn)) * math.sin(math.radians(view.tilt))))
    out = dict(time=round(t0, 3), camera_turn=round(view.turn, 1), camera_tilt=round(view.tilt, 1), street_angle=round(street, 1), pixels_per_meter=round(view.S, 1),
               feet={k: [round(v) for v in view.pixel((*s["at"], signs.ground(s["at"][1])))] for k, s in now.items() if s["visible"]},
               boxes={k: L.pixels(a["objects"]) for k, a in ACTORS.items() if now[k]["visible"] and a["kind"] == "person"})
    if T.sign("x", t0) >= 0:
        out["boxes"]["x"] = L.pixels(x_sign.children)
    json.dump(out, open(os.path.splitext(A.still)[0] + ".json", "w"), indent=1)
    print(f"KIT camera: turned {view.turn:.1f} degrees, {view.tilt:.1f} from above -> the street climbs at {street:.1f} degrees")
    for k, b in out["boxes"].items():
        print(f"KIT {k}: {b}, {b[3] - b[1]} px tall")
if A.frames:
    kit.frames(A.frames, A.first, min(A.last or T.frames, T.frames), lambda f: moment(f / T.fps), A.every)
