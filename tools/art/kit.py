"""Shared tools for drawing frames.

There are two ways to draw one:
- Flat art, from SVG. Use `svg`, the transforms and `manifest`.
- Sculpted art, from a height map lit as one scene. Use `Relief`, `normals`, `lit` and `cut`.

Every picture is saved at double size (2 pixels per point), as the frame pack format asks.
"""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage, sparse
from scipy.sparse.linalg import spsolve

OUT = Path(__file__).resolve().parent.parent.parent / "Frames"
SIDES = ("top", "right", "bottom", "left")
CORNERS = ("top-left", "top-right", "bottom-right", "bottom-left")
SS = 6  # sculpted scenes are drawn at 6 pixels for each point


# --- Flat art -----------------------------------------------------------------------------------

def svg(path, w, h, body):
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
           f'viewBox="0 0 {w} {h}">{body}</svg>')
    subprocess.run(["rsvg-convert", "-z", "2", "-o", str(path)],
                   input=doc.encode(), check=True)


def corner_transform(corner, size):
    """Maps art drawn for the top-left corner onto another corner."""
    return {
        "top-left": "",
        "top-right": f"translate({size} 0) scale(-1 1)",
        "bottom-right": f"translate({size} {size}) scale(-1 -1)",
        "bottom-left": f"translate(0 {size}) scale(1 -1)",
    }[corner]


def side_transform(side, length, thickness):
    """Maps art drawn for the top edge onto another edge (along = reading order)."""
    return {
        "top": "",
        "bottom": f"translate(0 {thickness}) scale(1 -1)",
        "left": "matrix(0 1 1 0 0 0)",
        "right": f"matrix(0 1 -1 0 {thickness} 0)",
    }[side]


def side_size(side, length, thickness):
    return (length, thickness) if side in ("top", "bottom") else (thickness, length)


def manifest(pack, **fields):
    base = {"format": 1, "id": pack.name, "author": "kapis", "license": "CC-BY-4.0", "category": "Playful"}
    order = ["format", "id", "name", "category", "author", "license", "style", "thickness", "corners",
             "edges", "edgeFit", "lining", "overlays", "dark"]
    merged = {**base, **fields}
    data = {k: merged[k] for k in order if k in merged}
    (pack / "frame.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def pack_dir(name):
    d = OUT / name
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    return d


# --- Sculpted art -------------------------------------------------------------------------------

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


class Stack:
    """Things laid on top of each other: each brings a colour, a height and how glossy it is."""

    def __init__(self, size):
        self.n = round(size * SS)
        axis = (np.arange(self.n) + 0.5) / SS
        self.x, self.y = np.meshgrid(axis, axis)
        self.rgb = np.zeros((self.n, self.n, 3))
        self.h, self.alpha, self.gloss, self.glow = (np.zeros((self.n, self.n)) for _ in range(4))

    def box(self, x, y, r):
        a = [min(max(int((v - r) * SS), 0), self.n) for v in (y, x)]
        b = [min(max(int((v + r) * SS) + 2, 0), self.n) for v in (y, x)]
        return np.s_[a[0]:b[0], a[1]:b[1]]

    def put(self, where, cover, rgb, h, gloss=0.5, glow=0.0):
        """`cover` runs from 0 to 1. `glow` is how far a colour shines by itself, whatever the light does."""
        cover = np.clip(cover, 0, 1)
        self.rgb[where] = mix(self.rgb[where], np.broadcast_to(rgb, self.rgb[where].shape), cover)
        for layer, value in ((self.h, h), (self.gloss, gloss), (self.glow, glow)):
            layer[where] += (value - layer[where]) * cover
        self.alpha[where] = np.maximum(self.alpha[where], cover)

    def shade(self, x, y, r, strength, soft, drop=(1.0, 1.6)):
        """A soft round shadow on whatever is already there."""
        s = self.box(x, y, r + soft * 3 + 3)
        q = np.hypot(self.x[s] - x - drop[0], self.y[s] - y - drop[1])
        self.rgb[s] *= (1 - strength * np.exp(-(np.clip(q - r, 0, None) / soft) ** 2))[..., None]
