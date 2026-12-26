"""The people of the night street: slim wooden-mannequin bodies made of balls and spindles. Clothes, hair, hats and what they carry are chosen in numbers.json.

A person looks along +x, their right hand is on -y, z is up. A pose is a small dictionary; walk(), run() and stand() return one,
and the same meters walked always give the same pose: nothing depends on the frame before."""
import math

from mathutils import Matrix, Vector

import night_look as L
from night_look import N, ball, box, empty, lathe, limb, paint, stretch

THIGH, SHIN, UPPER, FORE = .39, .37, .25, .24       # lengths of the bones
SCALE = 1.05

HAIR = ("bun", "short", "bob", "curls", "none")
HATS = ("cap", "beanie")
CARRY = ("bread_bag", "bag", "backpack", "case", "none")


def choice(value, options, what):
    if value not in options:
        raise SystemExit(f"{what} '{value}' does not exist. Choose: {', '.join(options)}")
    return value


# ---------------------------------------------------------------- the body
def person(name, look):
    """builds one person and returns its parts by name; place() puts it in a pose"""
    old, L.STATE["gloss"] = L.STATE["gloss"], True
    cloth = lambda c: paint(c, "person")
    skin = paint(look["skin"], "person", dots=.08)
    top, legs, shoes = look["top"], look["legs"], look["shoes"]
    choice(top["style"], ("coat", "jacket"), "top style")
    choice(shoes["style"], ("boots", "shoes"), "shoes style")
    coat, w = top["style"] == "coat", N["ink_person"]
    H = {"root": empty(name)}
    root = H["root"]
    root.scale = (SCALE * look.get("size", 1.),) * 3
    body = H["body"] = empty("body", root)
    head = H["head"] = empty("head", body)

    # chest, belly and hips are three separate balls: that is what makes it read as a mannequin
    for rx, ry, rz, z, c in ((.12, .143, .080, .005, top["color"] if coat else legs), (.112, .138, .088, .152, top["color"]), (.13, .163, .122, .352, top["color"])):
        ball(rx, ry, rz, cloth(c), body, w, (0, 0, z))
    if coat:                                        # skirt of the coat, down to the knee
        lathe([(.205, -.36), (.208, -.355), (.184, -.20), (.148, -.036), (.138, -.030)], cloth(top["color"]), 30, 1., body, w)
    else:                                           # hem of the jacket
        lathe([(.124, .035), (.132, .04), (.130, .085), (.118, .09)], cloth(top.get("trim", top["color"])), 26, 1.16, body, w * .8)
    if top.get("buttons"):
        for z, x in ((.38, .128), (.17, .114), (.025, .120)) + (((-.12, .172), (-.26, .186)) if coat else ()):
            ball(.012, .017, .017, cloth(top["buttons"]), body, 1., (x, 0, z))
    lathe([(.060, .435), (.088, .445), (.084, .475), (.050, .485)], cloth(top.get("trim", top["color"])), 24, .95, body, w * .8)
    limb(.034, .033, .20, skin, body, w * .7).location = (0, 0, .42)

    make_head(head, H, look, skin, cloth, w)
    for s, k in ((-1, "r"), (1, "l")):
        H["upper" + k] = limb(.042, .040, UPPER, cloth(top["color"]), root, w, True)
        H["fore" + k] = limb(.038, .036, FORE, cloth(top["color"]), root, w, True)
        H["hand" + k] = ball(.036, .030, .044, skin, root, w * .8)
        H["thigh" + k] = limb(.057, .055, THIGH, cloth(legs), root, w, True)
        H["shin" + k] = limb(.050, .046, SHIN, cloth(legs), root, w, True)
        H["shoulder" + k] = ball(.049, .049, .049, cloth(top["color"]), root, w)
        H["elbow" + k] = ball(.030, .030, .030, cloth(top["color"]), root, w)
        H["knee" + k] = ball(.045, .045, .045, cloth(legs), root, w)
        if shoes["style"] == "boots":
            H["leg" + k] = lathe([(.050, 0), (.054, .02), (.060, .165), (.065, .17), (.065, .195), (.045, .20)], cloth(shoes["color"]), 18, 1, root, w)
        else:
            H["leg" + k] = lathe([(.044, .01), (.052, .02), (.052, .055), (.042, .06)], cloth(shoes["color"]), 18, 1, root, w * .8)
        H["foot" + k] = ball(.115, .056, .054, cloth(shoes["color"]), root, w)
    L.STATE["gloss"] = False                        # cloth bags and bread do not shine
    make_carry(H, body, look.get("carry") or {"what": "none"}, w)
    L.STATE["gloss"] = old
    return H


def make_head(head, H, look, skin, cloth, w):
    hair, hat = look.get("hair") or {"style": "none"}, look.get("hat")
    style = choice(hair["style"], HAIR, "hair style")
    c = cloth(hair.get("color", "#333333"))
    ball(.108, .098, .132, skin, head, w, (0, 0, .13))
    for s in (-1, 1):
        ball(.022, .014, .027, skin, head, 1.2, (-.005, s * .10, .125))
        p = H["eye%+d" % s] = ball(.006, .012, .020, paint("#120e18", "flat"), head, 0, (.104, s * .041, .142))
        ball(.003, .0035, .0035, paint("#ffffff", "flat"), p, 0, (.006, .004, .008))
        b = limb(.007, .005, .045, c if style != "none" else cloth("#4a3428"), head, 0)      # eyebrows, a little worried
        stretch(b, (.104, s * .0636, .180), (.110, s * .0226, .196))
    ball(.022, .014, .016, cloth(look.get("nose", look["skin"])), head, 1.2, (.112, 0, .108))
    ball(.004, .015, .004, paint("#3a1a20", "flat"), head, 0, (.094, 0, .062))
    if look.get("glasses"):
        for s in (-1, 1):
            L.ink([((.114, s * .041 + .027 * math.cos(t), .142 + .027 * math.sin(t)), (.114, s * .041 + .027 * math.cos(t + .45), .142 + .027 * math.sin(t + .45))) for t in (.45 * k for k in range(14))], 1.8, look["glasses"], head)
    if look.get("beard"):
        ball(.088, .080, .062, cloth(look["beard"]), head, w * .8, (.022, 0, .040))
    if style != "none":
        ball(.116, .112, .118, c, head, w, (-.034, 0, .172))
    if style in ("bun", "short", "bob") and not hat:
        for y, s in ((-.055, 1), (.055, .9)):       # fringe
            ball(.04 * s, .055 * s, .034 * s, c, head, 0, (.066, y, .232)).rotation_euler = (.5 if y < 0 else -.5, .7, 0)
    if style == "bun":
        c2 = cloth(hair.get("light", hair["color"]))
        for x, y, z, r, m in ((-.045, 0, .325, .072, c), (-.085, -.045, .345, .046, c2), (0, .035, .35, .045, c), (-.03, -.02, .385, .045, c2), (-.09, .04, .37, .035, c)):
            ball(r, r, r * .88, m, head, w * .9, (x, y, z))
        for a, b in (((-.10, -.02, .39), (-.16, -.05, .43)), ((.02, .03, .39), (.07, .02, .44)), ((-.03, -.06, .37), (-.01, -.11, .41)), ((-.10, -.07, .10), (-.11, -.09, .02))):
            stretch(limb(.013, .004, (Vector(b) - Vector(a)).length, c, head, w * .6), a, b)        # loose locks
        lathe([(.062, 0), (.066, .012), (.062, .024)], cloth(hair.get("tie", hair["color"])), 18, 1, head, 1.2, (-.045, 0, .272))
    elif style == "bob":
        ball(.092, .122, .135, c, head, w, (-.052, 0, .095))
    elif style == "curls":
        for k in range(9):
            a = .75 + k * (2 * math.pi - 1.5) / 8
            ball(.046, .046, .046, c, head, w * .8, (-.018 + .098 * math.cos(a), .098 * math.sin(a), .20))
        for a, r, z in ((0, 0, .275), (.6, .058, .262), (2.2, .058, .262), (3.8, .058, .262), (5.4, .058, .262)):
            ball(.052, .052, .046, c, head, w * .8, (-.02 + r * math.cos(a), r * math.sin(a), z))
    if hat:
        m, m2 = cloth(hat["color"]), cloth(hat.get("trim", hat["color"]))
        if choice(hat["style"], HATS, "hat style") == "cap":
            lathe([(.122, 0), (.128, .03), (.114, .085), (.065, .120), (.01, .128)], m, 22, .95, head, w, (-.024, 0, .185))
            ball(.080, .088, .012, m2, head, w * .8, (.115, 0, .196))
        else:
            lathe([(.126, 0), (.132, .008), (.132, .050), (.126, .058)], m2, 22, .95, head, w, (-.022, 0, .180))
            lathe([(.124, .05), (.122, .10), (.085, .155), (.03, .178), (.005, .18)], m, 22, .95, head, w, (-.022, 0, .180))
            ball(.036, .036, .034, m2, head, w * .8, (-.022, 0, .385))


def make_carry(H, body, carry, w):
    what = choice(carry.get("what", "none"), CARRY, "carry")
    H["carry"], cloth = what, lambda c: paint(c, "person")
    if what in ("bread_bag", "bag"):                # cloth bag that hangs on the right side and swings
        b = H["bag"] = empty("bag", body)
        flat = empty("bag_flat", b)
        flat.scale = (1.28, .56, 1)
        lathe([(.135, 0), (.150, .02), (.158, .30), (.150, .31)], cloth(carry["color"]), 4, 1., flat, w).rotation_euler = (0, 0, math.pi / 4)
        if what == "bread_bag":
            for x, y, z, tilt, c in ((-.062, -.002, .20, -.20, "#c0803c"), (.012, .004, .21, .03, "#c57d30")):
                p = limb(.036, .030, .36, cloth(c), b, w)
                p.location, p.rotation_euler = (x, y, z), (0, tilt, 0)
                for k in range(3):
                    stretch(limb(.007, .007, .045, paint("#f7dca0", "flat"), p, 0), (-.020, -.030, .20 + .06 * k), (.018, -.032, .222 + .06 * k))
        H["strap"] = [limb(.012, .012, 1., cloth(carry.get("trim", carry["color"])), body, 1.2) for _ in range(2)]
    elif what == "backpack":
        m, m2 = cloth(carry["color"]), cloth(carry.get("trim", carry["color"]))
        ball(.115, .155, .195, m, body, w, (-.205, 0, .235))
        ball(.050, .105, .085, m2, body, w, (-.300, 0, .165))
        for s in (-1, 1):
            for a, b in (((-.10, s * .085, .455), (.085, s * .088, .435)), ((.085, s * .088, .435), (.118, s * .095, .26))):
                stretch(limb(.014, .014, (Vector(b) - Vector(a)).length, m2, body, 1.), a, b)
    elif what == "case":                            # case of an instrument, on the back
        m, m2 = cloth(carry["color"]), cloth(carry.get("trim", carry["color"]))
        c = empty("case", body, (-.215, 0, .20))
        c.rotation_euler = (.38, 0, 0)
        ball(.060, .165, .175, m, c, w, (0, 0, -.13))
        ball(.056, .125, .135, m, c, w, (0, 0, .085))
        stretch(limb(.050, .044, .36, m, c, w), (0, 0, .16), (0, 0, .52))
        a, b = Vector((.10, -.13, .43)), Vector((.13, .10, .16))
        stretch(limb(.013, .013, (b - a).length, m2, body, 1.), a, b)


# ---------------------------------------------------------------- poses
def bend(a, b, l1, l2, towards):
    """elbow or knee between a and b, bending 'towards'. Returns the joint and the reachable end"""
    d = b - a
    n = min(max(d.length, 1e-5), l1 + l2 - 1e-4)
    d = d.normalized()
    x = (l1 * l1 - l2 * l2 + n * n) / (2 * n)
    side = (towards - d * towards.dot(d)).normalized()
    return a + d * x + side * math.sqrt(max(0, l1 * l1 - x * x)), a + d * n


def place(H, at, heading, P):
    """moves the parts to the pose P. heading in radians: 0 = along +x"""
    H["root"].location, H["root"].rotation_euler = at, (0, 0, heading)
    hip = P["hip"]
    T = Matrix.Translation((0, 0, hip)) @ Matrix.Rotation(P["lean"], 4, "Y") @ Matrix.Rotation(P["twist"], 4, "Z")
    H["body"].matrix_basis = T
    yaw, nod = P["head"]
    H["head"].location, H["head"].rotation_euler = (0, 0, .56), (0, nod, yaw)
    for s, k in ((-1, "r"), (1, "l")):
        shoulder, hand = T @ Vector((0, s * .175, .432)), T @ Vector(P["hands"][k])
        elbow, hand = bend(shoulder, hand, UPPER, FORE, Vector((-.8, s * .42, -.35)))
        stretch(H["upper" + k], shoulder, elbow)
        stretch(H["fore" + k], elbow, hand)
        H["shoulder" + k].location, H["elbow" + k].location, H["hand" + k].location = shoulder, elbow, hand + (hand - elbow).normalized() * .03
        x, z, tip = P["feet"][k]
        joint, ankle = Vector((0, s * .058, hip - .04)), Vector((x, s * .085, z + .10))
        knee, ankle = bend(joint, ankle, THIGH, SHIN, Vector((1, 0, 0)))
        stretch(H["thigh" + k], joint, knee)
        stretch(H["shin" + k], knee, ankle)
        H["knee" + k].location = knee
        stretch(H["leg" + k], ankle - (knee - ankle).normalized() * .05, knee)
        H["foot" + k].rotation_euler = (0, tip, 0)
        H["foot" + k].location = ankle + Matrix.Rotation(tip, 3, "Y") @ Vector((.055, 0, -.052))
    if "bag" in H:
        b = P.get("bag", (-.19, -.285, -.24))
        H["bag"].location, H["bag"].rotation_euler = b, (0, P.get("swing", 0.), 0)
        for k, o in enumerate(H["strap"]):
            a, e = Vector((b[0] + (-.11, .11)[k], b[1], b[2] + .29)), Vector((-.01, -.165, .488))
            stretch(o, a, e)
            o.scale = (1, 1, (e - a).length)


smooth = lambda t: (lambda u: u * u * (3 - 2 * u))(max(0., min(1., t)))


def foot(phase, ground, front, back, lift, heel=.75, toe=-.32):
    """(x, z, tilt) of one foot. While phase < ground it stays nailed to the street; then it swings forward through the air"""
    TOE, HEEL, turn = Vector((.135, 0, -.085)), Vector((-.045, 0, -.085)), lambda a: Matrix.Rotation(a, 3, "Y")
    phase %= 1.

    def nailed(s):
        x, a = front + (back - front) * s, 0.
        p = Vector((x, 0, .10))
        if s < .16:
            a = toe * (1 - smooth(s / .16))
            p = p + HEEL - turn(a) @ HEEL
        elif s > .55:
            a = heel * ((s - .55) / .45) ** 1.6
            p = p + TOE - turn(a) @ TOE
        return p.x, p.z - .10, a

    def curve(u, a, b, ma, mb):
        return a * (2 * u ** 3 - 3 * u * u + 1) + ma * (u ** 3 - 2 * u * u + u) + b * (3 * u * u - 2 * u ** 3) + mb * (u ** 3 - u * u)
    if phase < ground:
        return nailed(phase / ground)
    u, a, b = (phase - ground) / (1 - ground), nailed(1.), nailed(0.)
    m = (back - front) / ground * (1 - ground) * .6
    return curve(u, a[0], b[0], m, m), a[1] + (b[1] - a[1]) * smooth(u) + lift * math.sin(math.pi * u) ** 1.2 * (1 - .35 * u), curve(u, a[2], b[2], 1.6, -.5)


def walk(meters):
    """pose after walking some meters: one full cycle (two steps) is 1.155 m"""
    p = meters / (1.10 * SCALE)
    c, c2 = math.cos(2 * math.pi * p), lambda d: math.cos(4 * math.pi * (p - d))
    return dict(hip=.850 - .015 * c2(.05), lean=.055 + .012 * c2(0), twist=.10 * c, head=(-.08 * c, .02 * c2(.1)),
                feet=dict(r=foot(p, .6, .30, -.36, .085), l=foot(p + .5, .6, .30, -.36, .085)),
                hands=dict(r=(.15 - .07 * c, -.235, .07 + .012 * c), l=(.09 + .20 * c, .255, .02 + .05 * abs(c) + .03 * c)),
                bag=(-.19 - .015 * c, -.285, -.24 + .008 * c2(.2)), swing=.07 * math.cos(2 * math.pi * (p - .12)))


def run(meters):
    """the same, running: one cycle is 2.15 m"""
    p = meters / (2.05 * SCALE)
    c = math.cos(2 * math.pi * p)
    return dict(hip=.86 + .045 * math.cos(4 * math.pi * (p - .42)), lean=.24, twist=.20 * c, head=(-.1 * c, -.16),
                feet=dict(r=foot(p, .34, .30, -.40, .30, 1., -.1), l=foot(p + .5, .34, .30, -.40, .30, 1., -.1)),
                hands=dict(r=(.06 - .30 * c, -.24, .22 - .02 * c), l=(.06 + .30 * c, .22, .24 + .05 * c)),
                bag=(-.19, -.26, -.14 + .03 * c), swing=.38 + .12 * math.cos(2 * math.pi * (p - .2)))


def stand(seconds):
    """standing and breathing"""
    r = math.sin(5.1 * seconds)
    return dict(hip=.858 + .004 * r, lean=.03, twist=-.10, head=(0., 0.), feet=dict(r=(.10, 0., 0.), l=(-.06, 0., 0.)),
                hands=dict(r=(.13, -.235, .02 + .004 * r), l=(.10, .245, -.01 + .004 * r)), bag=(-.17, -.285, -.24 + .003 * r), swing=0.)


def blend(P, Q, t):
    """between two poses: t = 0 is P, t = 1 is Q"""
    if isinstance(P, dict):
        return {k: blend(P[k], Q[k], t) for k in P}
    if isinstance(P, (tuple, list)):
        return tuple(blend(a, b, t) for a, b in zip(P, Q))
    return P + (Q - P) * t
