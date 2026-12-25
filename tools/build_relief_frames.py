#!/usr/bin/env python3
"""Draws the five sculpted frames: Bintana, Mercury, Denim, Gilded and Lace.

Each one is a height map, lit like a small object on a table. The whole frame is lit
as one scene and then cut into corners and tiles, so the light always falls from the
top left, and neighbours meet exactly.

Needs: numpy, scipy and Pillow.   Run: python3 tools/build_relief_frames.py [name ...]
"""
import json
import shutil
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage, sparse
from scipy.sparse.linalg import spsolve

OUT = Path(__file__).resolve().parent.parent / "Frames"
SS = 6  # drawn at 6 pixels for each point, saved at 2
CORNERS = ("top-left", "top-right", "bottom-right", "bottom-left")


# --- Drawing with heights -------------------------------------------------------------------

def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def colour(text):
    return np.array([int(text[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def mix(a, b, t):
    return a + (b - a) * t[..., None]


def ramp(t, stops):
    """A colour for each value of t, from a list of (position, colour)."""
    xs = [s[0] for s in stops]
    cs = np.array([colour(s[1]) for s in stops])
    return np.stack([np.interp(t, xs, cs[:, i]) for i in range(3)], -1)


def tile_noise(size, period, sigma, seed):
    """Noise from 0 to 1 that repeats every `period` pixels."""
    n = np.random.default_rng(seed).normal(size=(period, period))
    n = ndimage.gaussian_filter(n, sigma, mode="wrap")
    n = (n - n.min()) / (n.max() - n.min())
    reps = -(-size // period)
    return np.tile(n, (reps, reps))[:size, :size]


class Relief:
    """The top left quarter of a frame. x and y are points from the outer corner."""

    def __init__(self, half):
        self.half = half
        self.n = round(half * SS)
        c = (np.arange(self.n) + 0.5) / SS
        self.x, self.y = np.meshgrid(c, c)
        self.h = np.zeros((self.n, self.n))

    def patch(self, x, y, r):
        a = [max(int((v - r) * SS), 0) for v in (y, x)]
        b = [min(int((v + r) * SS) + 2, self.n) for v in (y, x)]
        return np.s_[a[0]:max(b[0], a[0]), a[1]:max(b[1], a[1])]

    def bead(self, x, y, r, height, base=0.0):
        s = self.patch(x, y, r)
        d = ((self.x[s] - x) ** 2 + (self.y[s] - y) ** 2) / (r * r)
        self.h[s] = np.maximum(self.h[s], np.where(d < 1, base + height * np.sqrt(np.clip(1 - d, 0, 1)), 0))

    def stroke(self, points, radii, height, base=0.0):
        points = np.asarray(points, float)
        radii = np.broadcast_to(np.asarray(radii, float), len(points))
        for (x, y), r in zip(points, radii):
            self.bead(x, y, r, height * r / max(radii), base)

    def leaf(self, x, y, angle, length, width, height, base=0.0, veins=True, lobes=0):
        s = self.patch(x, y, length + width)
        dx, dy = self.x[s] - x, self.y[s] - y
        u = (dx * np.cos(angle) + dy * np.sin(angle)) / length
        v = -dx * np.sin(angle) + dy * np.cos(angle)
        half = width / 2 * np.sin(np.pi * np.clip(u, 0, 1) ** 0.75) ** 0.8
        if lobes:
            half = half * (0.7 + 0.3 * np.abs(np.sin(np.clip(u, 0, 1) ** 1.2 * np.pi * lobes)) ** 0.6)
        inside = (u > 0) & (u < 1) & (np.abs(v) < half)
        body = np.sqrt(np.clip(1 - (v / np.maximum(half, 1e-6)) ** 2, 0, 1))
        shape = height * body * (0.55 + 0.45 * np.sin(np.pi * np.clip(u, 0, 1)))
        if veins:
            shape = shape - height * 0.42 * np.exp(-(v / (width * 0.07)) ** 2) \
                - height * 0.12 * (0.5 + 0.5 * np.cos((u * length - np.abs(v)) * 2 * np.pi / (length * 0.17))) * body
        self.h[s] = np.maximum(self.h[s], np.where(inside, base + np.maximum(shape, 0.05), 0))

    def petal(self, x, y, angle, length, width, height, base):
        """Round at the tip, narrow at the base, with a soft dip along the middle."""
        s = self.patch(x, y, length + width)
        dx, dy = self.x[s] - x, self.y[s] - y
        u = (dx * np.cos(angle) + dy * np.sin(angle)) / length
        v = -dx * np.sin(angle) + dy * np.cos(angle)
        half = width / 2 * np.where(u > 0.6, np.sqrt(np.clip(1 - ((u - 0.6) / 0.4) ** 2, 0, 1)),
                                    0.25 + 0.75 * smooth(u, 0, 0.6))
        inside = (u > 0) & (u < 1) & (np.abs(v) < half)
        q = np.abs(v) / np.maximum(half, 1e-6)
        shape = height * (np.clip(1 - q ** 4, 0, 1) ** 0.5) * (0.35 + 0.65 * np.sin(np.pi * np.clip(u, 0, 1) * 0.72)) \
            * np.clip((1 - u) * 6, 0, 1) ** 0.5 * (1 - 0.22 * np.exp(-(v / (width * 0.12)) ** 2))
        self.h[s] = np.maximum(self.h[s], np.where(inside, base + np.maximum(shape, 0.02), 0))

    def blossom(self, x, y, r, height, base=0.0, petals=6, turn=0.0):
        for ring, (reach, lift) in enumerate(((1.0, 0.0), (0.6, 0.4))):
            for i in range(petals):
                a = turn + (i + ring * 0.5) * 2 * np.pi / petals
                self.petal(x, y, a, r * reach, r * reach * 5.6 / petals, height * 0.7, base + height * lift)
        self.bead(x, y, r * 0.2, height * 0.45, base + height * 0.75)

    def curl(self, x, y, start, turns, r0, r1, w0, w1, height, base=0.0):
        """A scroll that winds in from radius r0 to r1 while it thins from w0 to w1."""
        t = np.linspace(0, 1, int(90 * abs(turns)) + 20)
        a = start + turns * 2 * np.pi * t
        r = r0 + (r1 - r0) * t ** 0.85
        self.stroke(np.c_[x + r * np.cos(a), y + r * np.sin(a)], w0 + (w1 - w0) * t, height, base)
        self.bead(x + r[-1] * np.cos(a[-1]), y + r[-1] * np.sin(a[-1]), w1 * 1.7, height * 0.9, base)


def fold(q):
    """Mirrors the quarter across its diagonal, then into the whole frame."""
    n = q.shape[0]
    upper = np.triu(np.ones((n, n), bool))
    q = np.where(upper.reshape(n, n, *[1] * (q.ndim - 2)), q, np.swapaxes(q, 0, 1))
    top = np.concatenate([q, q[:, ::-1]], 1)
    return np.concatenate([top, top[::-1]], 0)


def normals(h, strength=1.0):
    gy, gx = np.gradient(h * strength, 1 / SS)
    z = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1)
    return -gx * z, -gy * z, z


def crevices(h, *sizes):
    """How deep each place sits below what is around it."""
    return sum(np.clip(ndimage.gaussian_filter(h, s * SS) - h, 0, None) for s in sizes) / len(sizes)


def lit(n, light=(-0.45, -0.65, 0.62)):
    l = np.array(light) / np.linalg.norm(light)
    return np.clip(n[0] * l[0] + n[1] * l[1] + n[2] * l[2], 0, 1)


def shine(n, power, light=(-0.45, -0.65, 0.62)):
    l = np.array(light) / np.linalg.norm(light)
    half = (l + [0, 0, 1]) / np.linalg.norm(l + [0, 0, 1])
    return np.clip(n[0] * half[0] + n[1] * half[1] + n[2] * half[2], 0, 1) ** power


# --- Saving -----------------------------------------------------------------------------------

def shrink(rgb, alpha):
    """Scene pixels to saved pixels, with colour weighted by alpha so edges stay clean."""
    k = SS // 2
    n = rgb.shape[0] // k
    box = lambda a: a[:n * k, :n * k].reshape(n, k, n, k, *a.shape[2:]).mean((1, 3))
    a = box(alpha)
    c = box(rgb * alpha[..., None]) / np.maximum(a, 1e-6)[..., None]
    return np.uint8(np.round(np.dstack([np.clip(c, 0, 1), np.clip(a, 0, 1)]) * 255))


def cut(name, title, category, rgb, alpha, thickness, corner, tiles, lining=None, overlays=()):
    pack = OUT / name
    shutil.rmtree(pack, ignore_errors=True)
    pack.mkdir(parents=True)
    whole = Image.fromarray(shrink(rgb, alpha), "RGBA")
    size, t, c = whole.width, round(thickness * 2), round(corner * 2)

    def save(file, box):
        whole.crop(box).save(pack / file, optimize=True)

    save("top-left.png", (0, 0, c, c))
    save("top-right.png", (size - c, 0, size, c))
    save("bottom-right.png", (size - c, size - c, size, size))
    save("bottom-left.png", (0, size - c, c, size))
    edges = {side: [] for side in ("top", "right", "bottom", "left")}
    at = c
    for i, length in enumerate(tiles):
        end = at + round(length * 2)
        for side, box in (("top", (at, 0, end, t)), ("bottom", (at, size - t, end, size)),
                          ("left", (0, at, t, end)), ("right", (size - t, at, size, end))):
            edges[side].append(f"{side}-{i + 1}.png")
            save(edges[side][-1], box)
        at = end
    assert at == size - c, (at, size - c)

    data = {"format": 1, "id": name, "name": title, "category": category, "author": "kapis", "license": "CC-BY-4.0",
            "style": "smooth", "thickness": thickness, "corners": [f"{x}.png" for x in CORNERS],
            "edges": edges, "edgeFit": "repeat"}
    if lining:
        data["lining"] = lining
    data["overlays"] = []
    for file, (o_rgb, o_alpha), anchor, x, y in overlays:
        Image.fromarray(shrink(o_rgb, o_alpha), "RGBA").crop(None).save(pack / file, optimize=True)
        data["overlays"].append({"image": file, "anchor": anchor, "x": x, "y": y})
    data["dark"] = None
    (pack / "frame.json").write_text(json.dumps(data, indent=2) + "\n")
    print(name, sum(f.stat().st_size for f in pack.iterdir()) // 1024, "KB")


# --- Mercury: poured liquid chrome ------------------------------------------------------------

def inflate(mask):
    """Blows a flat shape up like a balloon, which is how a liquid sits."""
    index = -np.ones(mask.shape, int)
    index[mask] = np.arange(mask.sum())
    ys, xs = np.nonzero(mask)
    rows, cols = [index[mask]], [index[mask]]
    vals = [np.full(len(ys), 4.0)]
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        y, x = ys + dy, xs + dx
        ok = (y >= 0) & (x >= 0) & (y < mask.shape[0]) & (x < mask.shape[1])
        other = np.full(len(ys), -1)
        other[ok] = index[y[ok], x[ok]]
        ok = other >= 0
        rows.append(index[mask][ok]); cols.append(other[ok]); vals.append(np.full(ok.sum(), -1.0))
    system = sparse.csc_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))))
    out = np.zeros(mask.shape)
    out[mask] = np.sqrt(np.maximum(spsolve(system, np.ones(len(ys))), 0))
    return out


def spline(points, count=46):
    """A smooth curve through (x, y, radius) points."""
    p = np.asarray(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        u = np.linspace(0, 1, count, endpoint=i == len(p) - 3)[:, None]
        out.append(0.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * u + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * u ** 2
                          + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * u ** 3))
    return np.vstack(out)


def match_joins(rgb, alpha, t, joins, reach=5):
    """Eases every join on a side towards their average, so that any tile can follow any other."""
    whole = np.dstack([rgb * alpha[..., None], alpha])
    s = (np.arange(whole.shape[0]) + 0.5) / SS
    weight = sum(1 - smooth(np.abs(s - j), 0.3, reach) for j in joins)
    for view in (whole, whole[::-1], np.swapaxes(whole, 0, 1), np.swapaxes(whole, 0, 1)[::-1]):
        strip = view[:t * SS]
        shared = np.mean([strip[:, j * SS - 1:j * SS + 1].mean(1) for j in joins], 0)
        strip += (shared[:, None] - strip) * weight[None, :, None]
    return whole[..., :3] / np.maximum(whole[..., 3:], 1e-6), whole[..., 3]


def mercury():
    t, c, tiles = 56, 96, [64, 72, 56]
    size = 2 * c + sum(tiles)
    res = 4  # solved at 4 pixels for each point, then enlarged
    total = size * res
    axis = (np.arange(total) + 0.5) / res
    px, py = np.meshgrid(axis, axis)
    k = 2.6  # how softly strands flow into each other
    far = 30.0
    blend = np.zeros((total, total))

    def pour(points):
        """One strand. Each point is x, y and how thick the metal is there."""
        curve = spline(points)
        lo = np.maximum(((curve[:, :2].min(0) - far) * res).astype(int), 0)
        hi = np.minimum(((curve[:, :2].max(0) + far) * res).astype(int), total)
        box = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
        gap = np.full(px[box].shape, far)
        for x, y, r in curve:
            gap = np.minimum(gap, np.hypot(px[box] - x, py[box] - y) - max(r, 0.5))
        blend[box] += np.exp(-np.maximum(gap, -20) / k)

    places = {"top": lambda s, d: (s, d), "bottom": lambda s, d: (s, size - d),
              "left": lambda s, d: (d, s), "right": lambda s, d: (size - d, s)}
    for place in places.values():
        def side(start, *points):
            pour([(*place(start + s, d), r) for s, d, r in points])
        # A steady bead runs along the window. Every join is only this bead, so tiles always meet.
        rim = t - 3.0
        side(0, (c * 0.45, rim, 8.5), (size / 2, rim, 8.5), (size - c * 0.45, rim, 8.5))
        # A long arch with an opening under it, and a drop thrown off the top.
        at = c
        side(at, (9, 49, 6), (15, 35, 5.4), (27, 23, 6.6), (42, 24, 5.6), (52, 37, 4.6), (56, 49, 5))
        side(at, (27, 23, 6), (21, 14, 3.6), (12, 9, 1.4))
        # A wave that leans over, breaks into two, and ends in slender tips.
        at += tiles[0]
        side(at, (11, 48, 6), (21, 40, 8.5), (35, 27, 8), (49, 18, 4.8), (62, 7, 1.2))
        side(at, (35, 27, 6), (50, 31, 5), (60, 40, 4.6), (62, 49, 5))
        # A low swell, with a small round opening.
        at += tiles[1]
        side(at, (10, 49, 5), (15, 37, 4.4), (26, 29, 5.2), (38, 34, 5), (44, 49, 5.5))
        side(at, (26, 29, 5), (31, 19, 3), (28, 11, 1.2))

    for n, (fx, fy) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        def corner(*points):
            # Neighbouring corners swap their two arms, so no two look alike.
            points = [(b, a, r) if n % 2 else (a, b, r) for a, b, r in points]
            pour([(size - a if fx else a, size - b if fy else b, r) for a, b, r in points])
        corner((86, 51, 7), (66, 46, 8), (52, 52, 10), (46, 66, 8), (51, 86, 7))           # hugs the window's corner
        corner((78, 48, 6), (70, 30, 6), (52, 19, 7.5), (32, 17, 9), (19, 28, 9), (17, 48, 7), (29, 64, 6), (48, 72, 6))
        corner((50, 50, 7), (38, 38, 6.5), (27, 25, 8))                                      # a bridge between two openings
        corner((52, 19, 6), (66, 14, 4.6), (80, 5, 1.2))
        corner((32, 17, 7), (20, 12, 5), (6, 5, 1.4))
        corner((17, 48, 6), (10, 62, 4.6), (12, 76, 3), (7, 89, 1.2))
        corner((70, 30, 5), (80, 27, 3.4), (89, 19, 1.2))

    field = -k * np.log(np.maximum(blend, 1e-9))
    h = inflate(field < 0) / res
    n = size * SS
    h = ndimage.zoom(h, SS / res, order=1, grid_mode=True, mode="nearest")[:n, :n]
    h = ndimage.gaussian_filter(h, 0.42 * SS)
    distance = ndimage.zoom(field, SS / res, order=1, grid_mode=True, mode="nearest")[:n, :n]
    alpha = np.clip(0.5 - distance * 1.6, 0, 1)

    # A studio for the chrome to reflect: a wide light above, a sharp dark horizon, and a pale floor.
    nx, ny, nz = normals(h, 2.1)
    rx, ry = 2 * nz * nx, 2 * nz * ny
    look = np.clip(-ry * 0.84 - rx * 0.52 + 0.10 * np.sin(rx * 5 + 0.8), -1, 1)
    tone = np.interp(look, [-1, -0.8, -0.62, -0.5, -0.34, -0.2, -0.04, 0.1, 0.2, 0.27, 0.34, 0.5, 0.68, 0.8, 0.9, 1],
                     [0.42, 0.2, 0.05, 0.1, 0.52, 0.84, 0.92, 0.74, 0.42, 0.08, 0.03, 0.55, 1.0, 1.0, 0.6, 0.82])
    # Past the point where a surface turns away, it mirrors what is behind it: dark, with a bright rim.
    tone = np.where(nz < 0.42, tone * smooth(nz, 0.05, 0.42) + 0.16, tone)
    tone = tone * (1 - 0.35 * smooth(crevices(h, 1.2, 3), 0.15, 2.2)) + 0.6 * shine((nx, ny, nz), 120)
    rgb = ramp(np.clip(tone, 0, 1), [(0, "#090B10"), (0.2, "#2E333D"), (0.5, "#848B97"), (0.78, "#CFD5DD"), (1, "#FFFFFF")])
    rgb, alpha = match_joins(rgb, alpha, t, np.cumsum([c, *tiles]))
    cut("mercury", "Mercury", "Modern", rgb, alpha, t, c, tiles)


# --- Gilded: a carved and gilded picture frame ------------------------------------------------

GOLD = [(0, "#1C0E04"), (0.18, "#4A2A0B"), (0.42, "#9A6320"), (0.62, "#D29A3C"), (0.8, "#F3CF78"), (1, "#FFF6D8")]


def gilt(h, noise, strength=1.0):
    n = normals(h, strength)
    look = -n[1] * 0.8 - n[0] * 0.5
    tone = np.interp(np.clip(look, -1, 1), [-1, -0.7, -0.4, -0.1, 0.1, 0.35, 0.55, 0.75, 1],
                     [0.16, 0.12, 0.26, 0.46, 0.54, 0.7, 0.96, 0.8, 0.6])
    tone = 0.72 * tone + 0.22 * lit(n) + 0.5 * shine(n, 50)
    tone *= 1 - 0.78 * smooth(crevices(h, 0.7, 2.2), 0.05, 1.5)
    return ramp(np.clip(tone * (0.9 + 0.2 * noise), 0, 1), GOLD)


def gilded():
    t, c, p = 64, 104, 62
    r = Relief(c + p)
    d = t - np.minimum(r.x, r.y)  # points out from the window
    d = np.maximum(d, 0)
    # The moulding: a bright inner lip, a groove, a wide sweep, and a raised outer rail.
    knots = [0, 1.2, 3.5, 5.5, 6.5, 8, 10, 12, 13.2, 17, 24, 32, 38, 40, 42, 50, 58, 61, 63, 64]
    level = [1.0, 3.2, 4.0, 2.6, 2.4, 4.8, 5.6, 4.6, 2.6, 2.4, 3.6, 6.6, 9.8, 10.2, 8.4, 9.6, 9.0, 7.4, 3.0, 0.4]
    r.h = ndimage.gaussian_filter(np.interp(d, knots, level), 0.35 * SS, mode="nearest")

    rail, base = t - 50, 8.2
    # A leafy vine on the outer rail. It is mirrored at every tile end, so it never breaks.
    s = np.linspace(c - 16, c + p, 420)
    wave = lambda at: rail + 5.0 * np.cos((at - c) / p * 2 * np.pi)
    r.stroke(np.c_[s, wave(s)], 1.7, 3.0, base)
    for u, side, turn in ((0.02, 1, 0), (0.24, -1, 0), (0.76, -1, np.pi), (0.98, 1, np.pi)):
        x = c + u * p
        r.curl(x + (6 if turn == 0 else -6), wave(x) - side * 7.4, np.pi / 2 * side, (1.1 if turn == 0 else -1.1) * -side,
               5.6, 1.1, 1.8, 1.0, 3.2, base)
    for side in (-1, 1):
        flip = np.pi if side < 0 else 0
        r.leaf(c + p / 2 + side * 5, rail + 4, 0.32 * side + flip, 19, 9, 3.8, base, lobes=4)
        r.leaf(c + p / 2 + side * 4, rail - 3, -0.30 * side + flip, 17, 8, 3.4, base, lobes=4)
    r.blossom(c + p / 2, rail + 0.5, 10.5, 5.0, base + 1, petals=6, turn=np.pi / 2)
    # A row of pearls in the groove.
    for i in range(-24, 21):
        r.bead(c + (i + 0.5) * p / 20.0, t - 15.4, 1.15, 1.5, 2.4)

    # The corner: a large flower, with leaves and scrolls spreading along both arms.
    r.curl(70, 25, np.pi * 0.9, 1.5, 15, 2.2, 3.4, 1.5, 5.4, 8.8)
    r.curl(47, 11, np.pi * 0.62, -1.35, 8.5, 1.6, 2.6, 1.3, 4.6, 8.8)
    r.leaf(60, 38, 0.10, 42, 15, 4.8, 7.6, lobes=5)
    r.leaf(82, 16, -0.10, 20, 10, 4.0, base, lobes=3)
    r.blossom(71, 25, 7.0, 4.2, 9.6, petals=6)
    for lean, reach, wide in ((-0.66, 46, 19), (-0.30, 44, 19)):
        r.leaf(26, 26, np.pi / 4 + lean, reach, wide, 5.8, 9.2, lobes=5)
    r.leaf(26, 26, np.pi / 4, 40, 20, 6.4, 9.8, lobes=5)
    r.leaf(24, 24, np.pi * 1.25, 27, 19, 5.4, 9.2, lobes=3)
    r.leaf(26, 22, -np.pi / 2 + 0.12, 20, 13, 4.8, 9.2, lobes=3)
    r.blossom(27, 27, 18.5, 8.0, 12.6, petals=7, turn=np.pi / 4)

    h = ndimage.gaussian_filter(fold(r.h), 0.16 * SS)
    n = h.shape[0]
    noise = tile_noise(n, p * SS, 5, 3)
    rgb = gilt(h + 0.22 * tile_noise(n, p * SS, 2.2, 4), noise)
    x = np.minimum(np.arange(n), n - 1 - np.arange(n)) / SS
    edge = np.minimum(*np.meshgrid(x, x))
    rgb = rgb * (0.45 + 0.55 * smooth(edge, 0, 2.2))[..., None]
    cut("gilded", "Gilded", "Classic", rgb, np.ones((n, n)), t, c, [p, p], {"color": "#7A4C16", "width": 1.5})


# --- Denim: jeans hems and brass buttons ------------------------------------------------------

def denim():
    t, c, p = 46, 82, 48
    half = c + p
    r = Relief(half)
    n = r.n * 2
    period = p * SS
    axis = (np.arange(n) + 0.5) / SS
    x, y = np.meshgrid(axis, axis)
    size = 2 * half
    mx, my = np.minimum(x, size - x), np.minimum(y, size - y)
    out, margin = np.minimum(mx, my), 7.0  # the button is wider than the cloth
    across = my < mx  # on the top and bottom strips, rather than the sides
    depth = np.where(across, my, mx) - margin
    along = np.where(across, x, y) - c
    wide = t - margin

    # Threads: a twill of blue over white, worn pale where the cloth puckers.
    fray = 0.55 * (tile_noise(n, period, 1.6, 11) - 0.5) + 0.8 * (tile_noise(n, period, 5, 12) - 0.5)
    twill = 0.5 + 0.5 * np.sin(2 * np.pi * (along * 1.5 + depth * 1.0))
    thread = 0.5 + 0.5 * np.sin(2 * np.pi * along * 1.5 + 1.1) * np.sin(2 * np.pi * depth * 1.25)
    pucker = tile_noise(n, period, 14, 13) * 0.55 + (0.5 + 0.5 * np.sin(2 * np.pi * along * 6 / p + 3 * tile_noise(n, period, 22, 14))) * 0.45
    slub = np.where(across, tile_noise(n, period, (1.0, 9), 15), tile_noise(n, period, (9, 1.0), 16))
    hem = np.exp(-((depth - 3.2) / 2.6) ** 2) + np.exp(-((depth - wide + 3.2) / 2.6) ** 2)
    sunk = np.exp(-((depth - 7.4) / 1.3) ** 2) + np.exp(-((depth - wide + 7.4) / 1.3) ** 2)
    h = 2.6 * smooth(depth + fray, 0, 2.2) + 0.9 * hem * (0.6 + 0.7 * pucker) - 1.0 * sunk + 1.3 * pucker \
        + 0.13 * twill + 0.1 * thread
    alpha = smooth(depth + fray, -0.25, 0.35)

    # The strips cross at the corners: the top and bottom ones lie over the sides.
    under = (~across) & (my < t + 1.5)
    light = lit(normals(h, 0.9))
    worn = np.clip(0.30 * twill + 0.16 * thread + 0.55 * (pucker - 0.45) + 0.4 * (slub - 0.5) + 0.34 * hem * pucker + 0.16, 0, 1)
    rgb = ramp(worn, [(0, "#16233F"), (0.35, "#2B4675"), (0.7, "#5F82B4"), (1, "#C3D3E6")])
    rgb = rgb * (0.42 + 0.82 * light)[..., None] * (1 - 0.35 * smooth(crevices(h, 1.2, 3), 0.15, 1.4))[..., None]
    rgb = rgb * np.where(under, 0.62 + 0.38 * smooth(my - t, -1.5, 3), 1)[..., None]

    # Two rows of thick thread. Eight stitches fit each tile exactly.
    step = p / 8
    for row in (7.4, wide - 7.4):
        v = depth - row
        u = (along + step / 2) % step - step / 2
        slant = v - u * 0.10
        body = np.clip(1 - (np.abs(u) / (step * 0.43)) ** 4 - (slant / 0.95) ** 2, 0, 1)
        twist = 0.5 + 0.5 * np.sin(2 * np.pi * (u * 1.1 + slant * 0.9))
        sh = np.sqrt(body)
        tone = ramp(np.clip(0.25 + 0.6 * lit(normals(sh * 1.4, 1.0)) + 0.18 * twist, 0, 1),
                    [(0, "#6B3A12"), (0.5, "#C9812F"), (1, "#FFD690")])
        shadow = np.clip(1 - (np.abs(u - 0.4) / (step * 0.5)) ** 4 - ((slant - 0.6) / 1.5) ** 2, 0, 1)
        rgb = mix(rgb, rgb * 0.45, shadow * (body <= 0))
        rgb = mix(rgb, tone, smooth(body, 0, 0.18))

    # A brass button on each corner, stamped with the kapis window.
    for bx in (23.0, size - 23.0):
        for by in (23.0, size - 23.0):
            dx, dy = x - bx, y - by
            q = np.hypot(dx, dy)
            rgb = mix(rgb, rgb * 0.3, 0.9 * np.exp(-(np.clip(np.hypot(dx - 1.2, dy - 2) - 21, 0, None) / 2.2) ** 2))
            bh = 5.2 * np.sqrt(np.clip(1 - ((q - 18.6) / 3.9) ** 2, 0, 1)) + np.where(q < 18.6, 1.9, 0) \
                + 1.1 * np.sqrt(np.clip(1 - ((q - 13.6) / 0.7) ** 2, 0, 1))
            box = np.maximum(np.abs(dx), np.abs(dy))
            rounded = np.hypot(np.clip(np.abs(dx) - 4.6, 0, None), np.clip(np.abs(dy) - 4.6, 0, None))
            window = np.where(box < 4.6, box - 4.6, rounded) - 3.0
            bars = np.minimum(np.abs(window), np.where(window < 0, np.minimum(np.abs(dx), np.abs(dy)), 9))
            bh += 1.7 * (1 - smooth(bars, 0.55, 1.35))
            bh += np.where((window < -1) & (dx > 1) & (dy > 1), 1.2, 0)
            bh = ndimage.gaussian_filter(np.maximum(bh, 0), 0.22 * SS)
            near = q < 24
            scratch = tile_noise(n, period, (0.7, 6), 17)
            tone = np.zeros((n, n, 3))
            metal = normals(bh, 1.1)
            look = -metal[1] * 0.8 - metal[0] * 0.5
            value = np.interp(look, [-1, -0.6, -0.25, 0, 0.3, 0.55, 0.8, 1], [0.2, 0.12, 0.34, 0.56, 0.72, 1, 0.75, 0.6])
            value = value * (1 - 0.6 * smooth(crevices(bh, 0.7, 1.8), 0.05, 0.9)) + 0.35 * shine(metal, 40) + 0.12 * (scratch - 0.5)
            tone[near] = ramp(np.clip(value, 0, 1)[near], [(0, "#2A1A0C"), (0.3, "#6E4A22"), (0.6, "#B98A4A"), (0.85, "#EBCB8E"), (1, "#FFF7E0")])
            cover = np.clip((22.4 - q) * 3, 0, 1)
            rgb = mix(rgb, tone, cover)
            alpha = np.maximum(alpha, cover)
            alpha = np.maximum(alpha, 0.32 * np.exp(-(np.clip(np.hypot(dx - 0.6, dy - 1.2) - 21.6, 0, None) / 1.2) ** 2) * (q > 21))
    cut("denim", "Denim", "Modern", rgb, alpha, t, c, [p, p])


# --- Lace: open lace with a satin ribbon ------------------------------------------------------

def lace():
    t, c, p = 58, 98, 56
    r = Relief(c + p)
    x, y, across = r.x, r.y, np.minimum(r.x, r.y)
    r_edge = 15.0  # two scallops fit each tile
    pitch = p / 2
    centres = [(c + (i + 0.5) * pitch, r_edge) for i in range(-3, 3)]
    centres = [(sx, sy) for sx, sy in centres if sx > 20] + [(18.5, 18.5)]
    # Only the top arm is drawn. `fold` mirrors it onto the left one.
    cloth = across - r_edge
    for sx, sy in centres:
        rad = 18.5 if sx == sy else 14.8
        cloth = np.maximum(cloth, np.maximum(rad - np.hypot(x - sx, y - sy), rad - np.hypot(x - sy, y - sx)))
    inside = cloth > 0

    # Net: round holes on a diamond grid, which looks the same along both arms.
    g = p / 14
    def holes(ox, oy):
        return np.hypot((x - c - ox + g / 2) % g - g / 2, (y - c - oy + g / 2) % g - g / 2)
    grid = np.minimum(holes(0, 0), holes(g / 2, g / 2))
    net = 1 - smooth(grid, 0.72, 1.12)
    r.h = 0.9 * smooth(grid, 0.6, 1.4)

    solid = Relief(c + p)
    # The scalloped border, with a ring of eyelets in each scallop.
    eyelets = np.zeros_like(x)
    band = smooth(cloth, 0, 0.8) * (1 - smooth(cloth, 6.6, 7.6))
    solid.h = np.maximum(solid.h, 1.5 * band)
    rim = np.exp(-((cloth - 1.1) / 0.75) ** 2) + 0.9 * np.exp(-((cloth - 7.2) / 0.7) ** 2)
    solid.h += 1.1 * rim * inside
    for sx, sy in centres:
        corner = sx == sy
        rad = (18.5 if corner else 14.8) - 4.1
        angles = np.linspace(np.pi * 0.98, np.pi * 1.52, 5) if corner else np.linspace(np.pi * 1.16, np.pi * 1.84, 5)
        for a in angles:
            ex, ey = sx + rad * np.cos(a), sy + rad * np.sin(a)
            q = np.hypot(x - ex, y - ey)
            eyelets = np.maximum(eyelets, 1 - smooth(q, 1.25, 1.65))
            solid.h += 0.9 * np.exp(-((q - 2.3) / 0.5) ** 2)

    def spray(s, d, sign):
        solid.curl(s + sign * 13, d + 3, np.pi / 2 if sign > 0 else np.pi / 2, -0.95 * sign, 6.5, 1.2, 1.5, 0.8, 2.2, 1.0)
        solid.leaf(s + sign * 4, d + 2, (0.5 if sign > 0 else np.pi - 0.5), 12, 5.6, 2.2, 1.0)
        solid.leaf(s + sign * 4, d - 2, (-0.4 if sign > 0 else np.pi + 0.4), 11, 5, 2.0, 1.0)
        solid.leaf(s + sign * 17, d - 5, (-0.15 if sign > 0 else np.pi + 0.15), 8, 4.2, 1.8, 1.0)

    # One flower in each tile, and a larger one in the corner.
    middle = 37.5
    for sign in (-1, 1):
        spray(c + p / 2, middle, sign)
    solid.blossom(c + p / 2, middle, 8.5, 3.4, 1.0, petals=6, turn=np.pi / 6)
    for s in (c, c + p):
        solid.blossom(s, middle + 3, 3.8, 2.0, 1.0, petals=5, turn=-np.pi / 2)
    for a, reach in ((0.16, 30), (0.44, 24), (0.70, 20), (-0.16, 23)):
        solid.leaf(36, 34, a, reach, 7.6, 2.4, 1.0)
    solid.curl(71, 42, np.pi, 1.15, 8, 1.4, 1.8, 0.9, 2.4, 1.0)
    solid.curl(66, 29, np.pi, -1.0, 6, 1.2, 1.5, 0.8, 2.2, 1.0)
    solid.leaf(78, 38, -0.1, 12, 5, 2, 1.0)
    solid.blossom(33, 33, 13.5, 4.6, 1.2, petals=8, turn=np.pi / 8)
    # A braid along the window.
    inner = t - across
    solid.h = np.maximum(solid.h, 1.6 * np.exp(-((inner - 2.6) / 1.8) ** 4))
    along = np.where(y < x, x, y) - c
    solid.h += 0.5 * np.exp(-((inner - 2.6) / 1.6) ** 4) * (0.5 + 0.5 * np.sin(2 * np.pi * (along / (p / 20) + inner * 0.35)))

    covered = smooth(solid.h, 0.55, 1.0)
    past = smooth(-inner, 0, 0.5)  # under the window it is plain cloth
    open_ = np.maximum(net * (1 - covered) * (1 - past), eyelets * (cloth < 7))
    alpha = fold(smooth(cloth, -0.15, 0.35) * (1 - open_ * 0.97))
    h = np.maximum(r.h * smooth(cloth, 0, 2), solid.h)
    h = ndimage.gaussian_filter(fold(h), 0.13 * SS)
    n = h.shape[0]
    weave = tile_noise(n, p * SS, 1.4, 21)
    normal = normals(h + 0.16 * weave, 0.85)
    value = 0.34 + 0.72 * lit(normal) - 0.42 * smooth(crevices(h, 0.8, 2.4), 0.05, 1.3) + 0.05 * (weave - 0.5)
    rgb = ramp(np.clip(value, 0, 1), [(0, "#7D6443"), (0.35, "#BFA67C"), (0.65, "#EADBB9"), (0.85, "#FAF1DA"), (1, "#FFFDF5")])

    cut("lace", "Lace", "Classic", rgb, alpha, t, c, [p, p], None, [("bow.png", bow(), "top", 0, -27)])


def bow():
    w, h = 84, 54
    ax, ay = (np.arange(w * SS) + 0.5) / SS - w / 2, (np.arange(h * SS) + 0.5) / SS - 19
    side = max(w, h) * SS
    x, y = np.meshgrid(ax, ay)
    sx = np.abs(x)
    height, cover = np.zeros_like(x), np.zeros_like(x)
    crease = np.zeros_like(x)

    def lay(shape, level, folds):
        nonlocal height, cover, crease
        on = shape > 0
        body = level + 2.6 * np.sqrt(np.clip(1 - (1 - np.clip(shape / 5, 0, 1)) ** 2, 0, 1)) + folds
        height = np.where(on, body, height)
        cover = np.maximum(cover, np.clip(shape * 4 + 0.5, 0, 1))

    # Tails, then loops, then the knot.
    u = np.clip((y - 1) / 31, 0, 1)
    middle = 3 + 21 * u ** 0.85 + 1.6 * np.sin(u * 5)
    half = 3 + 4.2 * u
    notch = 31 - 5.5 * (1 - np.abs(sx - middle) / np.maximum(half, 1e-6)) * 1.0
    tail = np.minimum(half - np.abs(sx - middle), np.minimum(y - 1, notch - y + 1))
    lay(tail, 0.4, 0.9 * np.sin((sx - middle) * 0.75 + u * 4) * u)
    v = np.clip(sx / 38, 0, 1)
    top = 4 + 11.5 * np.sin(np.pi * np.clip(v, 0, 1) ** 0.62 * 0.93) ** 0.9
    low = 3.6 + 8.6 * np.sin(np.pi * np.clip(v, 0, 1) ** 0.7 * 0.95) ** 0.9
    lift = -3.5 * v
    loop = np.minimum(np.minimum(y - lift + top, low - (y - lift)), (38 - sx) * 1.2)
    fan = np.arctan2(y - lift, sx + 5)
    lay(loop, 3.0, 1.15 * np.sin(fan * 15) * smooth(38 - sx, 4, 24) + 2.2 * np.sin(np.pi * v))
    opening = 1 - ((sx - 27) / 7.5) ** 2 - ((y - lift + 1.5) / 3.6) ** 2
    height -= 3.2 * smooth(opening, 0, 0.8)
    knot = 5.4 - (np.abs(x / 5.2) ** 3 + np.abs((y - 0.4) / 6.2) ** 3) ** (1 / 3) * 5.4
    lay(knot, 7.0, 0.5 * np.sin(x * 1.5))

    # Room around the ribbon for a soft shadow, on a square canvas.
    pad = np.zeros((side, side))
    put = np.s_[:x.shape[0], :x.shape[1]]
    full_h, full_c = pad.copy(), pad.copy()
    full_h[put], full_c[put] = height, cover
    full_h = ndimage.gaussian_filter(full_h, 0.28 * SS)
    n = normals(full_h, 0.95)
    value = 0.16 + 0.5 * lit(n) + 0.55 * shine(n, 10) - 0.35 * smooth(crevices(full_h, 1.2, 3.5), 0.1, 2.2)
    rgb = ramp(np.clip(value, 0, 1), [(0, "#06211F"), (0.3, "#12403E"), (0.6, "#1F6B65"), (0.85, "#6FB5AB"), (1, "#DDEFE9")])
    shadow = 0.38 * ndimage.gaussian_filter(ndimage.shift(full_c, (1.6 * SS, 0.8 * SS), order=0), 1.4 * SS)
    alpha = full_c + shadow * (1 - full_c)
    rgb = rgb * (full_c / np.maximum(alpha, 1e-6))[..., None] + colour("#2B2013") * (1 - full_c / np.maximum(alpha, 1e-6))[..., None]
    return rgb, alpha


# --- Bintana: a shell window, like the kapis icon ----------------------------------------------

def bintana():
    t, c, p = 48, 88, 44
    size = 2 * c + 2 * p
    n = size * SS
    axis = (np.arange(n) + 0.5) / SS
    x, y = np.meshgrid(axis, axis)
    mx, my = np.minimum(x, size - x), np.minimum(y, size - y)
    d = np.minimum(mx, my)
    across = my < mx
    along = np.where(across, x, y)

    # Panes: one in each corner, one beside it, then one in each tile.
    outer, inner = 6.0, 4.0
    room = t - outer - inner
    mid = outer + room / 2
    first = (outer, outer + room)                    # the corner pane
    second = (outer + room + 5, c - 2.5)             # fills the rest of the corner piece
    tiles = [(c + i * p + 2.5, c + (i + 1) * p - 2.5) for i in range(2)]
    def mirror(span): return (size - span[1], size - span[0])
    spans = [first, second, *tiles, mirror(second), mirror(first)]

    wood = 3.4 * smooth(d, -0.4, 2.6) * np.ones_like(d)
    wood += 0.8 * np.exp(-((d - 2.6) / 1.1) ** 2) + 0.8 * np.exp(-((d - t + 2.0) / 1.0) ** 2)
    pane = np.full((n, n), -99.0)
    which = np.zeros((n, n), int)
    boxes = []
    for a in spans:
        for band in (first, mirror(first)):
            boxes.append((a, band))
            if a not in (first, mirror(first)):
                boxes.append((band, a))
    boxes = list(dict.fromkeys(boxes))
    for i, ((x0, x1), (y0, y1)) in enumerate(boxes):
        hx, hy, rad = (x1 - x0) / 2, (y1 - y0) / 2, 5.5
        qx, qy = np.abs(x - (x0 + x1) / 2) - hx + rad, np.abs(y - (y0 + y1) / 2) - hy + rad
        sd = -(np.hypot(np.clip(qx, 0, None), np.clip(qy, 0, None)) + np.minimum(np.maximum(qx, qy), 0) - rad)
        which = np.where(sd > pane, i, which)
        pane = np.maximum(pane, sd)
    glass = smooth(pane, -0.15, 0.15)
    h = wood * (1 - smooth(pane, -1.2, 0.4)) + 1.0 * smooth(pane, -1.2, 0.4)

    # Narra: long grain that follows each piece of wood. Whole waves fit a tile, so it never jumps.
    period = p * SS
    long_x, long_y = tile_noise(n, period, (1.3, 34), 31), tile_noise(n, period, (34, 1.3), 32)
    bar = (np.abs(d - mid) < room / 2 + 1) & (pane < 0)  # the short bars run the other way
    grain = np.where(across ^ bar, long_x, long_y)
    ring = 0.5 + 0.5 * np.sin(grain * 26)
    tone = np.clip(0.30 + 0.42 * grain + 0.16 * ring, 0, 1)
    base = ramp(tone, [(0, "#5E3514"), (0.4, "#A3692F"), (0.7, "#C98B4E"), (1, "#E6B57C")])
    nrm = normals(h + 0.12 * ring, 0.8)
    shade = 0.34 + 0.86 * lit(nrm) - 0.5 * smooth(crevices(h, 1, 3), 0.1, 2.4)
    timber = base * shade[..., None] + 0.22 * shine(nrm, 34)[..., None]

    # Shell: milky, with growth rings from one corner and a faint pearl sheen.
    tints = ["#F7F1E6", "#E3E9F4", "#FBE7DC", "#DDEFE9"]
    shell = np.zeros((n, n, 3))
    for i, ((x0, x1), (y0, y1)) in enumerate(boxes):
        on = (which == i) & (pane > -1)
        order = (spans.index((x0, x1)) if (x0, x1) in spans else 0) + (spans.index((y0, y1)) if (y0, y1) in spans else 0)
        ox = x0 if order % 2 else x1
        q = np.hypot(x[on] - ox, y[on] - y0)
        wave = q + 2.4 * (tile_noise(n, period, 26, 33)[on] - 0.5)
        rings = 0.5 + 0.5 * np.sin(wave * 0.95 + 0.35 * np.sin(wave * 0.4))
        cloud = tile_noise(n, period, 15, 34)[on]
        a = colour(tints[order % 4]) * (0.88 + 0.10 * cloud[:, None] + 0.065 * rings[:, None])
        sheen = np.stack([np.sin(q * 0.23 + 0.5), np.sin(q * 0.23 + 2.6), np.sin(q * 0.23 + 4.7)], -1) * 0.014
        shell[on] = a + sheen
    # The glow: brighter in the middle, darker where the wood throws its shadow.
    shell *= (0.80 + 0.24 * smooth(pane, 0, 8))[..., None]
    drop = ndimage.gaussian_filter(ndimage.shift(1 - glass, (2.2 * SS, 1.4 * SS), order=0, mode="nearest"), 0.9 * SS)
    shell *= (1 - 0.42 * drop)[..., None]
    # One lit pane, like the window you are using.
    lamp = boxes.index((mirror(first), first))
    on = (which == lamp) & (pane > -1)
    cx, cy = size - mid, mid
    q = np.hypot(x - cx, y - cy)
    warm = ramp(np.clip(q / 24, 0, 1), [(0, "#FFF3C9"), (0.45, "#FFD677"), (1, "#FFB52E")])
    line = 0.95 + 0.05 * np.sin(np.hypot(x - size + first[0], y - first[0]) * 0.95)
    shell[on] = (warm * line[..., None])[on]
    spill = 0.34 * np.exp(-(np.clip(q - 18, 0, None) / 9) ** 2)
    timber = timber + spill[..., None] * colour("#FFC24B") * 0.75

    rgb = mix(timber, shell, glass)
    r = 7.0  # softly rounded outside corners
    qx, qy = np.clip(r - mx, 0, None), np.clip(r - my, 0, None)
    alpha = np.clip((r - np.hypot(qx, qy)) * 4 + 0.5, 0, 1)
    cut("bintana", "Bintana", "Filipino", rgb, alpha, t, c, [p, p], {"color": "#7A4A22", "width": 1.5})


ALL = {"bintana": bintana, "mercury": mercury, "denim": denim, "gilded": gilded, "lace": lace}


def make(name):
    ALL[name]()


if __name__ == "__main__":
    names = sys.argv[1:] or list(ALL)
    with Pool(min(3, len(names))) as pool:
        pool.map(make, names, chunksize=1)
