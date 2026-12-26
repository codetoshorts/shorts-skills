"""Reads numbers.json before anything is drawn, so a slip in it gives one clear sentence and not a Python error."""
import re

NUMBER = (int, float)


def stop(text):
    raise SystemExit("numbers.json: " + text)


def clean_color(c, where):
    """-> #RRGGBB. Also takes #RGB and a missing #"""
    h = c.strip().lstrip("#") if isinstance(c, str) else ""
    if re.fullmatch(r"[0-9a-fA-F]{3}", h):
        h = "".join(2 * q for q in h)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        stop(f"{where}: {c!r} is not a color. Write it like \"#8A5A3C\"")
    return "#" + h.upper()


def point(v, where):
    if not (isinstance(v, list) and len(v) == 2 and all(isinstance(q, NUMBER) for q in v)):
        stop(f"{where} must be two numbers in meters, like [1.3, 0.5]")


def need(d, keys, where):
    for k in keys:
        if d.get(k) is None:
            stop(f"{where} needs \"{k}\"")


def part(d, k, where, required=True):
    """a piece of clothing or hair: {"style": .., "color": ..}"""
    v = d.get(k)
    if v is None:
        if required:
            stop(f"{where} needs \"{k}\"")
        return
    if not isinstance(v, dict):
        stop(f"{where}.{k} must look like {{\"style\": \"...\", \"color\": \"#8A5A3C\"}}")
    for q in ("color", "trim", "light", "tie", "buttons"):
        if v.get(q) is None:
            v.pop(q, None)                          # null = not there
        else:
            v[q] = clean_color(v[q], f"{where}.{k}.{q}")
    if (v.get("style") or v.get("what") or "none") != "none":
        need(v, ["color"], f"{where}.{k}")


def person(d, where):
    need(d, ["skin", "legs"], where)
    for k in ("skin", "legs", "nose", "glasses", "beard"):
        if d.get(k) is not None:
            d[k] = clean_color(d[k], f"{where}.{k}")
        else:
            d.pop(k, None)
    for k in ("top", "shoes"):
        part(d, k, where)
        need(d[k], ["style"], f"{where}.{k}")
    for k in ("hair", "hat", "carry"):
        part(d, k, where, False)
    for k, name in (("hair", "style"), ("hat", "style"), ("carry", "what")):
        if d.get(k):
            need(d[k], [name], f"{where}.{k}")
    if not isinstance(d.get("size", 1.), NUMBER) or d.get("size", 1.) <= 0:
        stop(f"{where}.size must be a number: 1 = adult, .72 = child")


def look(J):
    """the measured numbers -> {name: value}"""
    N = {}
    for k, d in J.items():
        if k == "mine" or not isinstance(d, dict) or "value" not in d:
            continue
        v = d["value"]
        if d.get("unit") == "color":
            v = clean_color(v, k)
        elif not isinstance(v, NUMBER) or isinstance(v, bool):
            stop(f"{k}: the value must be a number without quotes, not {v!r}")
        N[k] = v
    for k in ("street_angle", "crossing_angle"):
        if not 3 <= abs(N[k]) <= 80:
            stop(f"{k} is {N[k]}: it must be between 3 and 80 degrees. Measure it again")
    if N["person_height"] <= 0:
        stop("person_height must be more than 0")
    return N


def mine(m):
    """fixes what can be fixed, stops at what cannot, warns about what will look wrong"""
    need(m, ["hero", "place"], "mine")
    need(m["hero"], ["at"], "hero")
    point(m["hero"]["at"], "hero.at")
    person(m["hero"], "hero")
    for i, d in enumerate(m.get("others") or []):
        w = d.get("name") or f"others, number {i + 1}"
        need(d, ["at"], w)
        point(d["at"], w + ".at")
        person(d, w)
    f = m.get("follower") or {"kind": "none"}
    if f.get("kind", "none") != "none":
        need(f, ["at"], "follower")
        point(f["at"], "follower.at")
        if f["kind"] == "person":
            person(f, "follower")
        else:
            need(f, ["color"], "follower")
            f["color"] = clean_color(f["color"], "follower.color")
    m["follower"] = dict(f, kind=f.get("kind", "none"))
    if m.get("ghost"):
        need(m["ghost"], ["at"], "ghost")
        point(m["ghost"]["at"], "ghost.at")
    m["others"], m["trails"] = m.get("others") or [], m.get("trails") or {}
    for k, t in m["trails"].items():
        need(t, ["color", "points"], f"trail {k}")
        for q in t["points"]:
            point(q, f"trail {k}: every one of its points")
    P = m["place"]
    P["houses"], P["things"] = P.get("houses") or [], P.get("things") or []
    if not P["houses"]:
        stop("place.houses needs one house or more")
    for i, h in enumerate(P["houses"]):
        w = f"house {i + 1}"
        need(h, ["x", "wall"], w)
        point(h["x"], w + ".x")
        h["x"] = sorted(h["x"])
        h["wall"] = clean_color(h["wall"], w + ".wall")
        h["lit"] = re.sub("[^01]", "", str(h.get("lit", "0"))) or "0"      # 0 without quotes is fine too
        h["low_windows"] = h.get("low_windows") or []
        for k in ("shop", "awning", "sign", "door", "goods"):
            if h.get(k) is None:
                h.pop(k, None)
        for k in ("awning", "goods"):
            if k in h:
                h[k] = [clean_color(c, f"{w}.{k}") for c in ([h[k]] if isinstance(h[k], str) else h[k])]
        if len(h.get("awning", [0, 0])) == 1:
            h["awning"] *= 2
        if "sign" in h:
            h["sign"] = str(h["sign"])
        if "shop" in h:
            point(h["shop"], w + ".shop")
            h["shop"] = sorted(h["shop"])
            if h["shop"][0] < h["x"][0] or h["shop"][1] > h["x"][1]:
                print(f"WARN {w}: its shop {h['shop']} is wider than the house {h['x']}")
    L = sorted(P["houses"], key=lambda h: h["x"][0])
    for a, b in zip(L, L[1:]):
        if abs(a["x"][1] - b["x"][0]) > .01:
            print(f"WARN houses: {'a black hole' if a['x'][1] < b['x'][0] else 'two houses on top of each other'} between {a['x'][1]} and {b['x'][0]} m. "
                  "Each house must start where the one before ends")
    for o in P["things"]:
        need(o, ["what", "at"], "one of place.things")
        point(o["at"], f"{o['what']}.at")
        if o.get("color") is None:
            o.pop("color", None)
        else:
            o["color"] = clean_color(o["color"], f"{o['what']}.color")
    return m
