#!/usr/bin/env python3
"""Measures one frame of a Short with numbers, not by eye. Everything is in pixels of a 1080x1920 frame.
Run it inside the project folder. Each command adds to measurements.json and writes measurements.md again.

  measure.py start reference.png [--crop x0,y0,x1,y1]     scales it, saves measure/reference.png and measure/grid.png (open the grid to read positions)
  measure.py region  NAME --at x,y [--tol 28] [--box ..]  one flat-colored shape: size, center, outline as points, line thickness around it
  measure.py share   NAME --color #RRGGBB [--tol 28] [--box ..]   % of the frame with that color, its biggest pieces, which edges they touch
  measure.py zone    NAME --box x0,y0,x1,y1               middle color, lightness and its spread, saturation, fine detail (texture)
  measure.py palette [--box ..] [--n 8]                   main colors and how much of the frame each fills
  measure.py strokes NAME --from x,y --to x,y             colors and lengths along a straight line: thickness of a limb, an X, a border
  measure.py angle   NAME --box x0,y0,x1,y1               angles of the strongest straight edges. 0 = flat, + climbs to the right, - falls
  measure.py text    NAME --box x0,y0,x1,y1 --color #FFFFFF [--tol 60]   lines of a caption: capital height, baseline, center, edge
  measure.py box     NAME x0,y0,x1,y1                     a size you read on the grid yourself (marked "by hand")
  measure.py ratio   NAME a.width b.width                 divides two values already measured
  measure.py missing NAME "why it could not be measured"
  measure.py compare still.png [--at NAME=x,y ...] [--only a,b]  the same measurements on YOUR picture: reference | mine | difference -> compare.md

Names: small letters, no spaces (head, torso, sky_top). Repeating a name replaces it. After region/share/text open measure/NAME.png:
the colored part must be the thing you wanted. If not, change --at, --tol or --box."""
import argparse
import json
import math
import os
import sys

from _common import H, W, fit, font, hexa, need, rgb, xy

need("numpy", "PIL")
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

FILE, DIR = "measurements.json", "measure"


# ---------------------------------------------------------------- picture tools
def label(m):
    """connected pieces of a True/False picture (4 neighbors) -> (number of the piece for every pixel, 0 = none; [area] by number)"""
    h, w = m.shape
    d = np.diff(np.pad(m.astype(np.int8), ((0, 0), (1, 1))), axis=1)
    r0, a = np.nonzero(d == 1)
    _, b = np.nonzero(d == -1)
    n = len(a)
    par = list(range(n))

    def root(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    first = np.searchsorted(r0, np.arange(h + 1))
    A, B = a.tolist(), b.tolist()
    for y in range(1, h):
        i, i1, j, j1 = first[y - 1], first[y], first[y], first[y + 1]
        while i < i1 and j < j1:
            if A[i] < B[j] and A[j] < B[i]:
                p, q = root(i), root(j)
                if p != q:
                    par[max(p, q)] = min(p, q)
            if B[i] < B[j]:
                i += 1
            else:
                j += 1
    roots = np.array([root(i) for i in range(n)], int)
    u, num = np.unique(roots, return_inverse=True) if n else (np.array([]), np.array([], int))
    out, area = np.zeros((h, w), np.int32), np.zeros(len(u) + 1, int)
    for y, p, q, k in zip(r0.tolist(), A, B, num.tolist()):
        out[y, p:q] = k + 1
        area[k + 1] += q - p
    return out, area


def filled(m):
    """without holes: eyes, a mouth or a logo inside do not count as outside"""
    lab, _ = label(np.pad(~m, 1, constant_values=True))
    return ~(lab == lab[0, 0])[1:-1, 1:-1]


def contour(m):
    """outer edge of a shape as ordered points (Moore walk)"""
    p = np.pad(m, 1)
    ys, xs = np.nonzero(p)
    y, x = int(ys[0]), int(xs[ys == ys[0]].min())
    N = [(0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1)]
    s, back, out = (y, x), 0, [(y, x)]
    for _ in range(4 * int(m.sum()) + 8):
        for k in range(1, 9):
            j = (back + k) % 8
            q = (y + N[j][0], x + N[j][1])
            if p[q]:
                pr = N[(j - 1) % 8]
                back = N.index((y + pr[0] - q[0], x + pr[1] - q[1]))
                y, x = q
                break
        else:
            break
        if (y, x) == s:
            break
        out.append((y, x))
    return np.array([(q[1] - 1, q[0] - 1) for q in out], float)


def resample(P, n):
    Q = np.vstack([P, P[:1]])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]
    t = np.linspace(0, s[-1], n, endpoint=False)
    return np.c_[np.interp(t, s, Q[:, 0]), np.interp(t, s, Q[:, 1])]


def luma(a):
    return a[..., 0] * .299 + a[..., 1] * .587 + a[..., 2] * .114


def sample(L, x, y):
    x, y = np.clip(x, 0, L.shape[1] - 1.001), np.clip(y, 0, L.shape[0] - 1.001)
    i, j = x.astype(int), y.astype(int)
    u, v = x - i, y - j
    return L[j, i] * (1 - u) * (1 - v) + L[j, i + 1] * u * (1 - v) + L[j + 1, i] * (1 - u) * v + L[j + 1, i + 1] * u * v


def edge_line(L, m, P, reach=36):
    """thickness of a dark line that follows the shape on the outside. -> (px, % of the shape that has it) or (None, %)"""
    fill = float(np.median(L[m]))
    Q = resample(P, 180)
    t = np.roll(Q, -2, 0) - np.roll(Q, 2, 0)
    n = np.c_[t[:, 1], -t[:, 0]] / np.maximum(np.hypot(*t.T), 1e-6)[:, None]
    c = Q + n * 4
    ins = m[np.clip(c[:, 1], 0, H - 1).astype(int), np.clip(c[:, 0], 0, W - 1).astype(int)]
    if ins.mean() > .5:
        n = -n
    r = np.arange(-3, reach, .25)
    V = np.stack([sample(L, Q[:, 0] + n[:, 0] * k, Q[:, 1] + n[:, 1] * k) for k in r], 1)
    got = []
    for v in V:
        near = v[: int((3 + 12) / .25)]
        dark = near.min()
        if fill - dark < 45:
            continue
        i0 = int(np.argmax(v < (fill + dark) / 2))
        k = i0 + int(np.argmin(v[i0:]))
        peak = v[k:].max()
        if peak - dark < 25:
            continue
        up = np.nonzero(v[k:] > (min(peak, fill) + dark) / 2)[0]
        if len(up):
            got.append((k + up[0] - i0) * .25)
    share = 100 * len(got) / len(V)
    return (round(float(np.median(got)), 1), round(share)) if share >= 40 else (None, round(share))


def near(a, color, tol):
    return np.abs(a - np.array(color, float)).max(2) <= tol


def cutbox(b):
    x0, y0, x1, y1 = [int(round(v)) for v in b]
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1 - x0 < 2 or y1 - y0 < 2:
        sys.exit("that --box is empty: it must be x0,y0,x1,y1 inside 1080x1920")
    return x0, y0, x1, y1


def bbox(m):
    ys, xs = np.nonzero(m)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def show(im, m, path, pts=None):
    a = np.asarray(im, float)
    g = (a * .35 + 40)
    g[m] = a[m] * .55 + np.array([255, 40, 200]) * .45
    o = Image.fromarray(g.clip(0, 255).astype(np.uint8))
    if pts is not None:
        ImageDraw.Draw(o).line([tuple(p) for p in pts] + [tuple(pts[0])], fill=(255, 255, 0), width=3)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    o.save(path)


# ---------------------------------------------------------------- one function per kind: (picture, options, name, prefix) -> values
def m_region(im, o, name, pre=""):
    a = np.asarray(im, float)
    x, y = [int(v) for v in o["at"]]
    if not (0 <= x < W and 0 <= y < H):
        sys.exit("--at must be inside 1080x1920")
    c = np.median(a[max(0, y - 2):y + 3, max(0, x - 2):x + 3].reshape(-1, 3), 0)
    m = near(a, c, o["tol"])
    if o.get("box"):
        b = cutbox(o["box"])
        k = np.zeros_like(m)
        k[b[1]:b[3], b[0]:b[2]] = True
        m &= k
    lab, _ = label(m)
    if not lab[y, x]:
        sys.exit(f"{name}: there is no even color at {x},{y}; try a point more to the middle")
    m = filled(lab == lab[y, x])
    P = contour(m)
    b = bbox(m)
    ln, cov = edge_line(luma(a), m, P)
    p0 = resample(P, 120)
    json.dump([[round(float(u), 1), round(float(v), 1)] for u, v in p0], open(f"{DIR}/{pre}{name}_points.json", "w"))
    show(im, m, f"{DIR}/{pre}{name}.png", p0)
    w, h = b[2] - b[0], b[3] - b[1]
    rows = {}
    for q in (10, 25, 50, 75, 90):
        xs = np.nonzero(m[min(b[3] - 1, b[1] + round(h * q / 100))])[0]
        rows[f"width_at_{q}%"] = int(xs[-1] - xs[0] + 1)
    v = dict(width=w, height=h, center_x=round((b[0] + b[2]) / 2, 1), center_y=round((b[1] + b[3]) / 2, 1), top=b[1], bottom=b[3], left=b[0], right=b[2],
             height_over_width=round(h / w, 3), area_pct=round(100 * float(m.mean()), 2), color=hexa(c), line=ln, line_seen_pct=cov, **rows)
    v["edges"] = "+".join(n for n, t in (("left", b[0] == 0), ("top", b[1] == 0), ("right", b[2] == W), ("bottom", b[3] == H)) if t) or "none"
    return v


def m_share(im, o, name, pre=""):
    a = np.asarray(im, float)
    m = near(a, rgb(o["color"]), o["tol"])
    if o.get("box"):
        b = cutbox(o["box"])
        k = np.zeros_like(m)
        k[b[1]:b[3], b[0]:b[2]] = True
        m &= k
    show(im, m, f"{DIR}/{pre}{name}.png")
    lab, area = label(m)
    v = dict(area_pct=round(100 * float(m.mean()), 2))
    for n, i in enumerate(np.argsort(-area[1:])[:3] + 1, 1):
        if len(area) <= i or area[i] < 200:
            break
        q = lab == i
        b = bbox(q)
        v[f"piece{n}_pct"] = round(100 * float(q.mean()), 2)
        v[f"piece{n}_box"] = "%d,%d,%d,%d" % b
        v[f"piece{n}_edges"] = "+".join(t for t, s in (("left", b[0] == 0), ("top", b[1] == 0), ("right", b[2] == W), ("bottom", b[3] == H)) if s) or "none"
    return v


def m_zone(im, o, name, pre=""):
    b = cutbox(o["box"])
    a = np.asarray(im.crop(b), float)
    L = im.crop(b).convert("L")
    q = a.reshape(-1, 3)
    mx, mn = q.max(1), q.min(1)
    fine = np.asarray(L, float) - np.asarray(L.filter(ImageFilter.GaussianBlur(2)), float)
    return dict(color=hexa(np.median(q, 0)), lightness=round(float(luma(q).mean()), 1), spread=round(float(luma(q).std()), 1),
                saturation=round(float(np.mean((mx - mn) / np.maximum(mx, 1))), 3), fine_detail=round(float(np.sqrt((fine ** 2).mean())), 1))


def m_palette(im, o, name, pre=""):
    q = im.crop(cutbox(o["box"])) if o.get("box") else im
    s = q.resize((max(1, q.width // 4), max(1, q.height // 4)), Image.BOX)
    k = s.quantize(o["n"], Image.Quantize.MEDIANCUT, kmeans=4)
    p = k.getpalette()
    n = sorted(k.getcolors(), reverse=True)
    return {f"color{i}": f"{hexa(p[c * 3:c * 3 + 3])} {100 * u / (s.width * s.height):.0f}%" for i, (u, c) in enumerate(n, 1)}


def m_strokes(im, o, name, pre=""):
    a = np.asarray(im, float)
    (x0, y0), (x1, y1) = o["from"], o["to"]
    D = math.hypot(x1 - x0, y1 - y0)
    n = int(D * 4) + 1
    if D < 3:
        sys.exit("--from and --to are the same point")
    t = np.linspace(0, 1, n)
    C = np.stack([sample(a[..., i], x0 + (x1 - x0) * t, y0 + (y1 - y0) * t) for i in range(3)], 1)
    # a border between two colors sits where the change is strongest
    g = np.abs(C[8:] - C[:-8]).max(1)
    cuts, i = [0], 0
    while i < len(g):
        if g[i] > 22:
            j = i
            while j < len(g) and g[j] > 22:
                j += 1
            seg = g[i:j]
            top = [k for k in range(len(seg)) if seg[k] >= .5 * seg.max() and seg[k] == seg[max(0, k - 5):k + 6].max()]
            last = -99
            for k in top:
                if k - last > 6:
                    e = k + int(np.sum(seg[k:k + 6] == seg[k])) // 2
                    cuts.append(i + e + 4)
                last = k
            i = j
        i += 1
    cuts.append(n - 1)
    v = {}
    for k, (p, q) in enumerate(zip(cuts, cuts[1:]), 1):
        if q > p:
            v[f"part{k}"] = f"{(q - p) * D / (n - 1):.1f} px {hexa(np.median(C[p:q + 1], 0))}"
    return v


def m_angle(im, o, name, pre=""):
    b = cutbox(o["box"])
    L = np.asarray(im.crop(b).convert("L").filter(ImageFilter.GaussianBlur(2.5)), float)
    gy, gx = np.gradient(L)
    m = np.hypot(gx, gy)[2:-2, 2:-2]
    d = -np.degrees(np.arctan2(gx, -gy))[2:-2, 2:-2]            # direction of the edge itself; screen y points down
    d = (d + 90) % 180 - 90
    ok = m > max(6., float(np.percentile(m, 85)))
    h, _ = np.histogram(d[ok], 180, (-90, 90), weights=m[ok])
    s = sum(np.roll(h, k) for k in range(-2, 3))
    v, left = {}, s.copy()
    if not h.sum():
        return dict(angle1=None)
    for i in range(1, 4):
        k = int(left.argmax())
        if left[k] < .04 * h.sum():
            break
        near_ = np.abs((d - (k - 89.5) + 90) % 180 - 90) < 4
        w = ok & near_
        q = (k - 89.5) + float((((d[w] - (k - 89.5) + 90) % 180 - 90) * m[w]).sum() / m[w].sum())
        v[f"angle{i}"], v[f"angle{i}_strength_pct"] = round((q + 90) % 180 - 90, 1), round(100 * float(m[w].sum() / m[ok].sum()))
        left[np.arange(k - 12, k + 13) % 180] = 0
    return v or dict(angle1=None)


def m_text(im, o, name, pre=""):
    b = cutbox(o["box"])
    a = np.asarray(im, float)
    m = np.zeros((H, W), bool)
    m[b[1]:b[3], b[0]:b[2]] = near(a[b[1]:b[3], b[0]:b[2]], rgb(o["color"]), o["tol"])
    lab, area = label(m)
    ys, xs = np.nonzero(lab)
    k = lab[ys, xs]
    n = len(area)
    y0, y1, x0, x1 = np.full(n, 9999), np.zeros(n, int), np.full(n, 9999), np.zeros(n, int)
    np.minimum.at(y0, k, ys); np.maximum.at(y1, k, ys + 1); np.minimum.at(x0, k, xs); np.maximum.at(x1, k, xs + 1)
    L = [i for i in range(1, n) if area[i] > 25 and 8 <= y1[i] - y0[i] <= 260 and x1[i] - x0[i] < .5 * W]
    if not L:
        sys.exit(f"{name}: no letters of that color there; check --color, --tol and --box")
    show(im, np.isin(lab, L), f"{DIR}/{pre}{name}.png")
    L.sort(key=lambda i: y1[i])
    rows = []
    for i in L:                                                # letters whose bottoms are close share a line
        t = max(6, .3 * (y1[i] - y0[i]))
        r = next((r for r in rows if abs(np.median([y1[j] for j in r]) - y1[i]) <= t), None)
        r.append(i) if r else rows.append([i])
    tall = max(y1[i] - y0[i] for i in L)
    rows = [r for r in rows if max(y1[i] - y0[i] for i in r) > .45 * tall]
    v = dict(lines=len(rows))
    for q, r in enumerate(rows, 1):
        base = float(np.median([y1[i] for i in r]))
        cap = max(y1[i] - y0[i] for i in r if abs(y1[i] - base) <= 4)
        l, rr = min(x0[i] for i in r), max(x1[i] for i in r)
        v.update({f"line{q}_capital": int(cap), f"line{q}_baseline": round(base), f"line{q}_center_pct": round(100 * (base - cap / 2) / H, 1),
                  f"line{q}_width": int(rr - l), f"line{q}_center_x": round((l + rr) / 2)})
    big = filled(lab == max(L, key=lambda i: area[i]))
    v["edge"] = edge_line(luma(a), big, contour(big), 20)[0]
    return v


KINDS = dict(region=m_region, share=m_share, zone=m_zone, palette=m_palette, strokes=m_strokes, angle=m_angle, text=m_text)


# ---------------------------------------------------------------- file
def load():
    if not os.path.exists(FILE):
        sys.exit("no measurements.json here. First: measure.py start reference.png")
    return json.load(open(FILE, encoding="utf-8"))


def value(J, ref):
    n, _, k = ref.partition(".")
    it = next((i for i in J["items"] if i["name"] == n), None)
    if not it or k not in it["values"]:
        sys.exit(f"'{ref}' is not measured. Known: " + ", ".join(f"{i['name']}.{q}" for i in J["items"] for q, v in i["values"].items() if isinstance(v, (int, float))))
    v = it["values"][k]
    if not isinstance(v, (int, float)):
        sys.exit(f"'{ref}' is not a number")
    return v


def save(J):
    json.dump(J, open(FILE, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    T = ["# Measurements", "", f"Reference: `{J['source']}`, read as 1080x1920. Sizes in pixels, measured by script; \"by hand\" = read on the grid.", ""]
    T += [f"Note: {J['note']}", ""] if J.get("note") else []
    for i in J["items"]:
        T += [f"## {i['name']} ({'by hand' if i['kind'] == 'box' else i['kind']})", "", "| what | value |", "|---|---|"] + [f"| {k} | {'not found' if v is None else v} |" for k, v in i["values"].items()] + [""]
    if J["missing"]:
        T += ["## Could not be measured", ""] + [f"- **{k}**: {v}" for k, v in J["missing"].items()] + [""]
    open("measurements.md", "w", encoding="utf-8").write("\n".join(T))


def put(J, name, kind, opts, vals):
    it = dict(name=name, kind=kind, options=opts, values=vals)
    k = next((n for n, i in enumerate(J["items"]) if i["name"] == name), None)
    if k is None:
        J["items"].append(it)
    else:
        J["items"][k] = it
    J["missing"].pop(name, None)
    save(J)
    print(f"{name}: " + "  ".join(f"{k}={'not found' if v is None else v}" for k, v in vals.items()))


def start(a):
    if not os.path.exists(a.picture):
        sys.exit(f"no picture {a.picture}")
    im = Image.open(a.picture).convert("RGB")
    size = im.size
    if a.crop:
        im = im.crop(tuple(int(v) for v in xy(a.crop, 4)))
    im, cut = fit(im)
    os.makedirs(DIR, exist_ok=True)
    im.save(f"{DIR}/reference.png")
    g = im.copy()
    d = ImageDraw.Draw(g, "RGBA")
    f = font("Roboto-Variable.ttf", 22, 700)
    for v in range(0, H, 60):
        big = v % 120 == 0
        d.line([(0, v), (W, v)], fill=(255, 255, 255, 150 if big else 70)); d.line([(0, v + 1), (W, v + 1)], fill=(0, 0, 0, 110 if big else 50))
        if v < W:
            d.line([(v, 0), (v, H)], fill=(255, 255, 255, 150 if big else 70)); d.line([(v + 1, 0), (v + 1, H)], fill=(0, 0, 0, 110 if big else 50))
        if big:
            d.text((4, v + 2), str(v), font=f, fill="white", stroke_width=2, stroke_fill="black")
            if 0 < v < W:
                d.text((v + 4, 2), str(v), font=f, fill="yellow", stroke_width=2, stroke_fill="black")
    g.save(f"{DIR}/grid.png")
    J = dict(source=os.path.basename(a.picture), size=[W, H], items=[], missing={})
    if cut > .02:
        J["note"] = f"the picture was {size[0]}x{size[1]}, not 9:16, so its sides were cut {100 * cut:.0f}%. If the screenshot has black bars or phone buttons, start again with --crop."
        print("NOTE:", J["note"])
    if os.path.exists(FILE):
        from _common import keep_old
        keep_old(FILE)
    save(J)
    print(f"{size[0]}x{size[1]} -> {DIR}/reference.png and {DIR}/grid.png. Open the grid, then measure region by region.")


def compare(a):
    from _common import keep_old
    J = load()
    im, cut = fit(Image.open(a.picture))
    if cut > .02:
        print("NOTE: your picture is not 9:16; it was cut")
    at = dict(q.split("=") for q in a.at or [])
    only = set(a.only.split(",")) if a.only else None
    T = ["# Compare", "", f"Reference `{J['source']}` against `{os.path.basename(a.picture)}`, both 1080x1920. **fix** = outside the margin.", "", "| what | reference | mine | difference | |", "|---|---|---|---|---|"]
    bad, mine = 0, {}
    for i in J["items"]:
        if i["kind"] in ("box", "palette", "strokes", "ratio") or (only and i["name"] not in only):
            continue
        o = dict(i["options"])
        if i["name"] in at:
            o["at"] = xy(at[i["name"]])
        try:
            v = KINDS[i["kind"]](im, o, i["name"], "mine_")
        except SystemExit as e:
            T.append(f"| {i['name']} | | not found | {e} | **fix** |"); bad += 1
            continue
        mine[i["name"]] = v
        for k, r in i["values"].items():
            q = v.get(k)
            if k in ("line_seen_pct", "edges") or k.endswith(("_box", "_edges", "_strength_pct")) or (k.startswith("width_at") and i["kind"] == "region"):
                if k == "edges" and r != q:
                    T.append(f"| {i['name']} touches | {r} | {q} | | **fix** |"); bad += 1
                continue
            if isinstance(r, str) and r.startswith("#"):
                d = max(abs(x - y) for x, y in zip(rgb(r), rgb(q))) if q else 999
                off, t = d > 14, str(d)
            elif isinstance(r, (int, float)) and isinstance(q, (int, float)):
                d = q - r
                t = f"{d:+.3g}"
                off = abs(d) > (2 if k.startswith("angle") else .03 if k in ("height_over_width", "saturation") else 1.5 if k in ("line", "edge", "area_pct") or k.endswith("_pct") else 6 if k in ("lightness", "spread") else 2.5 if k == "fine_detail" else 0 if k == "lines" else max(4, .03 * abs(r)))
            elif r == q:
                continue
            else:
                t, off = "", True
            bad += off
            T.append(f"| {i['name']} {k.replace('_', ' ')} | {'not found' if r is None else r} | {'not found' if q is None else q} | {t} | {'**fix**' if off else ''} |")
        if i["kind"] == "region":
            p, q = (np.array(json.load(open(f"{DIR}/{x}{i['name']}_points.json"))) for x in ("", "mine_"))
            p, q = resample(p, 400), resample(q, 400)
            D = np.hypot(p[:, None, 0] - q[None, :, 0], p[:, None, 1] - q[None, :, 1])
            e = np.r_[D.min(1), D.min(0)]
            off = e.mean() > 4 or e.max() > 14
            bad += off
            T.append(f"| {i['name']} outline, distance between both | 0 | {e.mean():.1f} on average | {e.max():.0f} at worst | {'**fix**' if off else ''} |")
    for i in J["items"]:
        if i["kind"] == "ratio":
            v = []
            for ref in i["options"]["of"]:
                n, _, k = ref.partition(".")
                v.append(mine.get(n, {}).get(k))
            if all(isinstance(x, (int, float)) for x in v) and v[1]:
                r, q = i["values"]["ratio"], round(v[0] / v[1], 3)
                off = abs(q - r) > .03
                bad += off
                T.append(f"| {i['name']} | {r} | {q} | {q - r:+.3f} | {'**fix**' if off else ''} |")
    keep_old("compare.md")
    open("compare.md", "w", encoding="utf-8").write("\n".join(T + ["", f"{bad} to fix." if bad else "Everything is inside the margins."]) + "\n")
    print("\n".join(T[4:]))
    print(f"\n{bad} to fix -> compare.md. A 'not found' can also mean that my shape is somewhere else: use --at NAME=x,y")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("start"); q.add_argument("picture"); q.add_argument("--crop")
    for k in KINDS:
        q = s.add_parser(k)
        q.add_argument("name", nargs="?" if k == "palette" else None, default="palette")
        q.add_argument("--box", required=k in ("zone", "angle", "text"))
        if k == "region": q.add_argument("--at", required=True)
        if k in ("share", "text"): q.add_argument("--color", required=True)
        if k in ("region", "share", "text"): q.add_argument("--tol", type=float, default=60 if k == "text" else 28)
        if k == "palette": q.add_argument("--n", type=int, default=8)
        if k == "strokes": q.add_argument("--from", dest="frm", required=True); q.add_argument("--to", required=True)
    q = s.add_parser("box"); q.add_argument("name"); q.add_argument("corners")
    q = s.add_parser("ratio"); q.add_argument("name"); q.add_argument("a"); q.add_argument("b")
    q = s.add_parser("missing"); q.add_argument("name"); q.add_argument("why")
    q = s.add_parser("compare"); q.add_argument("picture"); q.add_argument("--at", action="append"); q.add_argument("--only")
    # "--from -5,10" or "--box -1,.." would look like an option: glue the value to its option
    av, i = [], 1
    while i < len(sys.argv):
        if sys.argv[i] in ("--at", "--box", "--from", "--to", "--crop") and i + 1 < len(sys.argv):
            av.append(f"{sys.argv[i]}={sys.argv[i + 1]}"); i += 1
        else:
            av.append(sys.argv[i])
        i += 1
    a = p.parse_args(av)
    if a.cmd == "start":
        return start(a)
    if a.cmd == "compare":
        return compare(a)
    J = load()
    if a.cmd == "missing":
        J["missing"][a.name] = a.why
        J["items"] = [i for i in J["items"] if i["name"] != a.name]
        save(J)
        return print(f"{a.name}: written down as not measured")
    if a.cmd == "ratio":
        x, y = value(J, a.a), value(J, a.b)
        return put(J, a.name, "ratio", dict(of=[a.a, a.b]), dict(ratio=round(x / y, 3), of=f"{a.a} / {a.b}")) if y else sys.exit(f"{a.b} is zero")
    if a.cmd == "box":
        x0, y0, x1, y1 = xy(a.corners, 4)
        return put(J, a.name, "box", dict(corners=a.corners), dict(width=x1 - x0, height=y1 - y0, center_x=(x0 + x1) / 2, center_y=(y0 + y1) / 2, top=y0, bottom=y1, left=x0, right=x1, center_pct=round(100 * (y0 + y1) / 2 / H, 1)))
    o = {}
    if a.box: o["box"] = xy(a.box, 4)
    if a.cmd == "region": o["at"] = xy(a.at)
    if a.cmd == "strokes": o["from"], o["to"] = xy(a.frm), xy(a.to)
    for k in ("color", "tol", "n"):
        if getattr(a, k, None) is not None: o[k] = getattr(a, k)
    im = Image.open(f"{DIR}/reference.png").convert("RGB")
    put(J, a.name, a.cmd, o, KINDS[a.cmd](im, o, a.name))


if __name__ == "__main__":
    main()
