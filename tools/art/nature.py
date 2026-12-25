"""Nature: Monstera, Bamboo, Tide, Frost and Autumn."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from .kit import *


# --- A stage for things that lie on top of each other ----------------------------------------

LIGHT = np.array((-0.45, -0.65, 0.62)) / np.linalg.norm((-0.45, -0.65, 0.62))


class Stage:
    """A whole frame, painted from the back to the front. Everything drops a soft shadow on what is below."""

    def __init__(self, size, seed, shadow="#000000"):
        self.size, self.n = size, round(size * SS)
        self.shadow = colour(shadow).astype(np.float32)
        self.rgb = np.zeros((self.n, self.n, 3), np.float32)  # already multiplied by alpha
        self.a = np.zeros((self.n, self.n), np.float32)
        self.random = np.random.default_rng(seed)
        self.mottle = tile_noise(1024, 1024, 16, seed + 1).astype(np.float32)
        self.grain = tile_noise(1024, 1024, 3, seed + 2).astype(np.float32)

    def window(self, x, y, reach):
        lo = [int(np.clip((v - reach) * SS, 0, self.n)) for v in (y, x)]
        hi = [int(np.clip((v + reach) * SS, 0, self.n)) for v in (y, x)]
        return np.s_[lo[0]:hi[0], lo[1]:hi[1]]

    def lay(self, box, mask, rgb, lift, shade=0.55, spill=0.5):
        """Puts a painted shape down. `lift` is how far it floats, in points."""
        shadow = ndimage.gaussian_filter(
            ndimage.shift(mask, (lift * 0.95 * SS, lift * 0.65 * SS), order=0), lift * 0.62 * SS) * shade
        contact = ndimage.gaussian_filter(mask, 0.5 * SS) * 0.35
        shadow = 1 - (1 - shadow) * (1 - contact)
        a = self.a[box]
        dark = shadow * (a + spill * (1 - a))
        self.rgb[box] = self.rgb[box] * (1 - shadow)[..., None] + dark[..., None] * self.shadow
        self.a[box] = a + shadow * spill * (1 - a)
        self.rgb[box] = rgb * mask[..., None] + self.rgb[box] * (1 - mask[..., None])
        self.a[box] = mask + self.a[box] * (1 - mask)

    def leaf(self, shape, x, y, angle, length, palette, lift=2.4, bright=1.0, gloss=0.3, turn=1, keep=None, phase=None):
        """`shape` works in the leaf's own space: u from 0 at the stalk to 1 at the tip, v across it.
        `keep` maps an axis to (low, high): the leaf is moved, and shrunk if it must be, to stay between them."""
        phase = self.random.integers(0, 900, 2) if phase is None else phase
        limits = {"x": (0, self.size), "y": (0, self.size), **(keep or {})}
        for attempt in range(7):
            c, s = np.cos(angle), np.sin(angle)
            reach = length * 0.78 + 8
            box = self.window(x + c * length * 0.45, y + s * length * 0.45, reach)
            ys, xs = np.mgrid[box]
            px, py = (xs + 0.5) / SS - x, (ys + 0.5) / SS - y
            u, v = (px * c + py * s) / length, (-px * s + py * c) / length * turn
            # Counted from the leaf's own place, so that the same leaf looks the same at every join.
            ty, tx = ys - round(y * SS) + phase[0], xs - round(x * SS) + phase[1]
            noise = self.mottle[ty % 1024, tx % 1024]
            mask, h, tone = shape(u, v, noise)
            if not mask.any():
                break
            fits = True
            for axis, (low, high) in limits.items():
                where = (xs if axis == "x" else ys)[mask > 0.5] / SS
                under, over = low + 1.5 - where.min(), where.max() + 1.5 + lift * 2.2 - high
                if under <= 0 and over <= 0:
                    continue
                fits = False
                if under + over > 0:
                    length *= max(1 - (under + over) / (where.max() - where.min()) * 1.05, 0.4)
                move = (under - over) / 2 if under + over > 0 else (under + 0.1 if under > 0 else -over - 0.1)
                x, y = (x + move, y) if axis == "x" else (x, y + move)
            if fits:
                break
        if not mask.any():
            return
        grain = self.grain[tx % 1024, ty % 1024]
        n = normals(h * length + 0.10 * grain)
        light = 0.30 + 0.86 * lit(n)
        rgb = ramp(np.clip(tone + 0.10 * (grain - 0.5), 0, 1), palette) * (light * bright)[..., None]
        rgb = rgb + (gloss * shine(n, 14) + 0.5 * gloss * shine(n, 70))[..., None] * np.array([0.96, 1.0, 0.92])
        self.lay(box, mask.astype(np.float32), np.clip(rgb, 0, 1).astype(np.float32), lift)

    def ball(self, x, y, r, palette, lift=1.4):
        box = self.window(x, y, r + 7)
        ys, xs = np.mgrid[box]
        px, py = (xs + 0.5) / SS - x, (ys + 0.5) / SS - y
        q = np.hypot(px, py) / r
        h = r * np.sqrt(np.clip(1 - q * q, 0, 1))
        n = normals(h)
        rgb = ramp(np.clip(0.12 + 0.8 * lit(n), 0, 1), palette) + 0.85 * shine(n, 60)[..., None]
        eye = np.exp(-((px / r - 0.28) ** 2 + (py / r - 0.42) ** 2) / 0.022)
        rgb = rgb * (1 - 0.75 * eye[..., None])
        self.lay(box, (q < 1).astype(np.float32), np.clip(rgb, 0, 1).astype(np.float32), lift)

    def finish(self):
        return self.rgb / np.maximum(self.a, 1e-5)[..., None], self.a.astype(float)


class Sides:
    """Places things along each side as if it were the top: s runs along, d goes down from the outer edge."""

    def __init__(self, size, c, tiles):
        self.size, self.joins, self.tiles = size, np.cumsum([c, *tiles]), list(zip(np.cumsum([c, *tiles[:-1]]), tiles))

    def put(self, side, s, d, angle):
        if side == "top":
            return s, d, angle
        if side == "bottom":
            return s, self.size - d, -angle
        if side == "left":
            return d, s, np.pi / 2 - angle
        return self.size - d, s, np.pi / 2 + angle

    def axis(self, side):
        return "x" if side in ("top", "bottom") else "y"


def corner_at(size, k, a, b, angle):
    """Maps a place and direction drawn for the top left corner to corner k, going clockwise."""
    if k == 0:
        return a, b, angle
    if k == 1:
        return size - a, b, np.pi - angle
    if k == 2:
        return size - a, size - b, np.pi + angle
    return a, size - b, -angle


# --- Leaf shapes -----------------------------------------------------------------------------

def monstera_leaf(splits=6, seed=0):
    r = np.random.default_rng(seed)
    starts = r.uniform(0.30, 0.52, (2, splits + 2))
    drift = r.uniform(-0.012, 0.012, (2, splits + 2))

    def shape(u, v, noise):
        a = np.abs(v)
        side = (v > 0).astype(int)
        t = np.clip((u + 0.17) / 1.17, 0, 1)
        w = 0.475 * np.sin(np.pi * t ** 0.60) ** 0.72 * (1 - 0.16 * t ** 7) + 1e-4
        mask = (a < w) & (u > -0.17) & (u < 1)
        mask &= ~((u < 0.015) & (a < (0.015 - u) * 0.62))
        q = u - 0.62 * a + 0.30 * a * a  # constant along each side vein
        step = 0.86 / (splits + 0.5)
        k = np.clip(np.floor((q + 0.09) / step).astype(int), 0, splits + 1)
        cut_at = (k + 0.5) * step - 0.09 + drift[side, k]
        near = np.abs(q - cut_at)
        out = a / w
        begin = starts[side, k]
        gap = 0.036 * smooth(out, begin, begin + 0.10) * (0.75 + 0.55 * out)
        mask &= ~((near < gap) & (cut_at > -0.02) & (cut_at < 0.74))
        hole = ((q - cut_at) / 0.013) ** 2 + ((a - 0.105) / 0.045) ** 2
        mask &= ~((hole < 1) & (cut_at > 0.08) & (cut_at < 0.6))
        vein = np.abs(q - (cut_at + np.where(q > cut_at, 0.5, -0.5) * step))
        ribs = np.exp(-(vein / 0.0075) ** 2)
        rib = np.exp(-(a / 0.013) ** 2)
        h = 0.13 * (1 - out ** 2) - 0.20 * a + 0.030 * np.cos(near / step * np.pi) - 0.010 * ribs + 0.020 * rib
        h += 0.05 * np.sin(u * 4.2) * (1 - out)
        tone = 0.42 + 0.20 * (noise - 0.5) - 0.13 * out + 0.10 * np.cos(near / step * np.pi) + 0.32 * ribs + 0.5 * rib
        return mask, h, tone
    return shape


def broad_leaf(stripes=9, feather=0.0):
    """A plain pointed leaf with side veins. `feather` paints light stripes between them."""
    def shape(u, v, noise):
        a = np.abs(v)
        t = np.clip(u, 0, 1)
        w = 0.235 * np.sin(np.pi * t ** 0.78) ** 0.85 + 1e-4
        mask = (a < w) & (u > 0) & (u < 1)
        q = (u - 0.7 * a) * stripes
        wave = 0.5 + 0.5 * np.cos(2 * np.pi * q)
        rib = np.exp(-(a / 0.009) ** 2)
        out = a / w
        h = 0.07 * (1 - out ** 2) - 0.10 * a - 0.007 * wave ** 6 + 0.012 * rib + 0.03 * np.sin(u * 5)
        tone = 0.42 + 0.2 * (noise - 0.5) + 0.14 * wave ** 6 + 0.5 * rib - 0.10 * out
        tone += feather * smooth(wave, 0.35, 0.8) * smooth(out, 0.04, 0.2) * (1 - smooth(out, 0.70, 0.86))
        return mask, h, tone
    return shape


def frond(leaflets=13, lean=0.75):
    """A palm frond: many thin leaflets on one stalk."""
    def shape(u, v, noise):
        a = np.abs(v)
        side = np.where(v > 0, 0.0, 0.5)
        q = (u - lean * a) * leaflets + side
        cell = q - np.floor(q) - 0.5
        at = (np.floor(q) + 0.5 - side) / leaflets
        reach = 0.36 * np.sin(np.pi * np.clip(at * 0.9 + 0.10, 0, 1)) ** 0.75 + 1e-4
        along = a / reach
        half = 0.40 * np.clip(1 - along, 0, 1) ** 0.55 * smooth(along, -0.25, 0.16)
        mask = (np.abs(cell) < half) & (at > 0.03) & (at < 0.99) & (along < 1)
        stalk = (a < 0.011 * (1.25 - u)) & (u > 0) & (u < 0.99)
        h = 0.030 * (1 - (cell / np.maximum(half, 1e-3)) ** 2).clip(0) - 0.16 * a + stalk * 0.02
        tone = 0.45 + 0.25 * (noise - 0.5) + 0.22 * (np.abs(cell) < 0.05) + 0.12 * along + 0.3 * stalk
        return mask | stalk, h, tone
    return shape


# --- Monstera ----------------------------------------------------------------------------------

def monstera():
    t, c, tiles = 58, 98, [78, 70, 84]
    size = 2 * c + sum(tiles)
    stage, sides = Stage(size, 41), Sides(size, c, tiles)
    r = np.random.default_rng(12)
    back = [(0, "#04140E"), (0.4, "#0B3022"), (0.75, "#1A5238"), (1, "#4C8A5C")]
    deep = [(0, "#062117"), (0.4, "#0F4A32"), (0.7, "#23774B"), (1, "#8CC58A")]
    fresh = [(0, "#0A3522"), (0.35, "#1B7044"), (0.65, "#46A35A"), (1, "#D5EDA6")]
    lime = [(0, "#1D4B1F"), (0.4, "#4E9438"), (0.7, "#93C552"), (1, "#EDF7BE")]
    blue = [(0, "#06271F"), (0.35, "#125143"), (0.62, "#1F7A62"), (0.85, "#9ED8B4"), (1, "#E2F5D0")]
    up = -np.pi / 2

    # The same few leaves cross every join, so any tile can follow any other.
    for side in SIDES:
        for i, (s, d, lean, length, shape, pal, lift, bright) in enumerate((
                (-2, 64, -0.62, 56, broad_leaf(), back, 2, 0.95), (10, 66, 0.72, 56, frond(), back, 2, 1.0),
                (-9, 66, -0.16, 54, broad_leaf(10), back, 2, 1.15), (7, 66, 0.20, 60, broad_leaf(8), deep, 2.6, 0.9))):
            for join in sides.joins:
                x, y, angle = sides.put(side, join + s, d, up + lean)
                stage.leaf(shape, x, y, angle, length, pal, lift, bright, 0.2, phase=(90 * i, 40 * i + 9))

    for side in SIDES:
        for i, (start, length) in enumerate(sides.tiles):
            keep = {sides.axis(side): (start, start + length)}
            def put(f, d, lean, size_, shape, pal, lift=2.6, bright=1.0, gloss=0.3, turn=1):
                x, y, angle = sides.put(side, start + f * length, d, up + lean)
                stage.leaf(shape, x, y, angle, size_, pal, lift, bright, gloss, turn, keep)
            j = lambda k=0.14: r.uniform(-k, k)
            put(0.24, 66, -0.55 + j(), 56, frond(), back, 2)
            put(0.76, 66, 0.55 + j(), 56, broad_leaf(), back, 2)
            if i == 0:
                put(0.95, 58, 0.62 + j(), 58, broad_leaf(9, 0.42), blue)
                put(0.62, 62, -0.95 + j(), 60, frond(13), deep, 2.4, 1.1)
                put(0.40, 49, -0.34 + j(), 43, monstera_leaf(5, 1), fresh, 3.4, 1.16)
                put(0.84, 60, -0.30 + j(), 31, broad_leaf(7), lime, 2.4)
            elif i == 1:
                put(0.08, 60, -0.70 + j(), 50, broad_leaf(9), lime, 2.4, 0.86)
                put(0.60, 64, 0.95 + j(), 56, frond(12), fresh, 2.4, 0.85)
                put(0.62, 50, 0.42 + j(), 41, monstera_leaf(5, 5), deep, 3.4, 1.3)
                put(0.24, 60, 0.30 + j(), 34, broad_leaf(8, 0.42), blue, 2.4)
            else:
                put(0.10, 62, -0.55 + j(), 56, broad_leaf(9, 0.42), blue, 2.4, 0.95)
                put(0.90, 62, 0.80 + j(), 58, frond(13), deep, 2.6, 1.15)
                put(0.46, 48, 0.12 + j(), 44, monstera_leaf(5, 9), fresh, 3.6, 1.12)
                put(0.84, 58, 0.18 + j(), 30, broad_leaf(7), lime, 2.4, 0.92)

    # Corners: a fan of large leaves that spreads from the window's corner.
    inward = np.pi * 1.25
    for k in range(4):
        near, far = (0, c), (size - c, size)
        keep = {"x": near if k in (0, 3) else far, "y": near if k in (0, 1) else far}
        def fan(a, b, lean, length, shape, pal, lift=2.8, bright=1.0, gloss=0.3):
            if k % 2:
                a, b, lean = b, a, -lean
            x, y, angle = corner_at(size, k, a, b, inward + lean)
            stage.leaf(shape, x, y, angle, length, pal, lift, bright, gloss, 1, keep)
        fan(84, 62, 0.98, 58, broad_leaf(9), back, 2)
        fan(62, 84, -0.98, 58, broad_leaf(9), back, 2)
        fan(70, 70, 0.02, 72, broad_leaf(10), back, 2)
        fan(74, 66, 0.52, 68, frond(14), deep, 2.6, 1.1)
        fan(66, 74, -0.52, 68, frond(14), deep, 2.6, 1.1)
        fan(88, 58, 0.42, 48, broad_leaf(9, 0.42), blue, 2.6)
        fan(52, 84, -0.60, 44, monstera_leaf(5, 20 + k), deep, 3.0, 1.18)
        fan(78, 50, 0.50, 46, monstera_leaf(5, 30 + k), fresh, 3.2, 0.92)
        fan(56, 58, -0.08, 62, monstera_leaf(6, 40 + k), fresh, 4.0, 1.18, 0.36)
        fan(62, 76, -0.62, 33, broad_leaf(7), lime, 2.6)

    rgb, alpha = stage.finish()
    cut("monstera", "Monstera", "Nature", rgb, alpha, t, c, tiles)


# --- Autumn ------------------------------------------------------------------------------------

def outlined(half, veins, rounds=1, puff=0.05, stalk=0.24, groove=1.0):
    """A leaf from the outline of its upper half, as (u, v) points from the stalk to the tip."""
    res, u0, v0, wide, tall = 640, -0.28, -0.66, 1.36, 1.32
    full = np.array(half + [(u, -v) for u, v in reversed(half) if v > 0], float)
    for _ in range(rounds):  # each round softens the outline a little
        nxt = np.roll(full, -1, 0)
        full = np.stack([full * 0.8 + nxt * 0.2, full * 0.2 + nxt * 0.8], 1).reshape(-1, 2)
    grid = lambda p: [((u - u0) * res, (v - v0) * res) for u, v in p]
    size = (int(wide * res), int(tall * res))
    flat = Image.new("L", size)
    ImageDraw.Draw(flat).polygon(grid(full), fill=255)
    body = np.asarray(flat) > 127
    lines = Image.new("L", size)
    pen = ImageDraw.Draw(lines)
    for line in veins:
        for sign in (1, -1):
            pen.line(grid([(u, v * sign) for u, v in line]), fill=255, width=3)
    if stalk:
        stem = Image.new("L", size)
        ImageDraw.Draw(stem).line(grid([(half[0][0] + 0.02, 0), (half[0][0] - stalk * 0.5, 0.012), (half[0][0] - stalk, 0.05)]),
                                  fill=255, width=13)
        stem = np.asarray(stem) > 127
    else:
        stem = np.zeros_like(body)
    edge = ndimage.distance_transform_edt(body) / res
    vein = ndimage.distance_transform_edt(np.asarray(lines) < 128) / res
    v = np.abs((np.arange(size[1]) / res + v0))[:, None]
    h = puff * np.minimum(edge / 0.10, 1) ** 0.6 + 0.10 * groove * np.minimum(vein, 0.09) - 0.018 * groove * np.exp(-(vein / 0.008) ** 2) - 0.10 * v
    h = np.where(stem & ~body, 0.02, h)
    ribs = np.exp(-(vein / 0.006) ** 2)
    layers = [ndimage.gaussian_filter((body | stem).astype(float), 0.8), ndimage.gaussian_filter(h, 1.5), ribs, edge,
              (stem & ~body).astype(float)]

    def shape(u, v, noise):
        at = [(v - v0) * res, (u - u0) * res]
        m, h, r, e, st = (ndimage.map_coordinates(k, at, order=1) for k in layers)
        # Colour runs from the veins out to a dry, darker rim.
        tone = 0.60 + 0.75 * (noise - 0.5) + 0.26 * r - 0.42 * np.exp(-e / 0.022) - 0.16 * (1 - np.minimum(e / 0.12, 1)) - 0.45 * st
        h = h + 0.05 * np.sin(u * 5 + 0.6) * np.cos(v * 4) + 0.015 * noise
        return m > 0.5, h, tone
    return shape


def autumn():
    t, c, tiles = 54, 94, [74, 66, 80]
    size = 2 * c + sum(tiles)
    stage, sides = Stage(size, 77), Sides(size, c, tiles)
    r = np.random.default_rng(5)
    maple = outlined([(0.20, 0), (0.17, 0.10), (0.08, 0.20), (0.15, 0.27), (0.12, 0.40), (0.23, 0.42), (0.27, 0.55), (0.35, 0.44),
                      (0.41, 0.42), (0.40, 0.31), (0.50, 0.38), (0.55, 0.50), (0.61, 0.41), (0.78, 0.47), (0.71, 0.33), (0.76, 0.26),
                      (0.65, 0.23), (0.56, 0.115), (0.68, 0.10), (0.72, 0.16), (0.79, 0.085), (0.89, 0.115), (0.89, 0.045), (1.0, 0)],
                     [[(0.20, 0), (0.98, 0)], [(0.20, 0), (0.75, 0.45)], [(0.20, 0), (0.27, 0.52)], [(0.55, 0), (0.72, 0.13)],
                      [(0.42, 0.18), (0.55, 0.45)], [(0.48, 0.23), (0.72, 0.27)], [(0.22, 0.16), (0.14, 0.27)], [(0.24, 0.30), (0.38, 0.40)]], 1)
    oak = outlined([(0.02, 0), (0.09, 0.045), (0.13, 0.12), (0.20, 0.125), (0.23, 0.065), (0.27, 0.075), (0.30, 0.17), (0.38, 0.215),
                    (0.44, 0.19), (0.44, 0.085), (0.49, 0.095), (0.53, 0.21), (0.61, 0.255), (0.68, 0.215), (0.66, 0.10), (0.71, 0.105),
                    (0.76, 0.19), (0.84, 0.20), (0.87, 0.13), (0.86, 0.075), (0.92, 0.09), (0.99, 0.06), (1.0, 0)],
                   [[(0.02, 0), (0.97, 0)], [(0.10, 0), (0.19, 0.11)], [(0.26, 0), (0.39, 0.19)], [(0.46, 0), (0.62, 0.23)],
                    [(0.64, 0), (0.81, 0.18)], [(0.82, 0), (0.94, 0.07)]], 2, 0.05, 0.16)
    teeth = []
    for i in range(17):
        u = 0.03 + i * 0.057
        w = 0.255 * np.sin(np.pi * u ** 0.74) ** 0.85
        teeth += [(u, w * 0.95), (u + 0.036, w * 1.07)]
    beech = outlined([(0, 0)] + teeth + [(1.0, 0)],
                     [[(0, 0), (0.98, 0)]] + [[(0.08 + i * 0.115, 0), (0.17 + i * 0.122, 0.215 * np.sin(np.pi * (0.17 + i * 0.122) ** 0.74))]
                                               for i in range(7)], 0, 0.04, 0.18, 0.55)
    fan = [(0.10, 0), (0.17, 0.05), (0.26, 0.17), (0.36, 0.33), (0.45, 0.47)]
    fan += [(0.10 + (0.80 + 0.022 * np.sin(k * 2.6)) * np.cos(a), (0.80 + 0.022 * np.sin(k * 2.6)) * np.sin(a) * 0.78)
            for k, a in enumerate(np.linspace(0.92, 0.10, 13))] + [(0.70, 0.022), (0.62, 0)]
    ginkgo = outlined(fan, [[(0.12, 0), (0.10 + 0.72 * np.cos(a), 0.72 * np.sin(a) * 0.78)] for a in np.linspace(0.08, 0.86, 8)], 1, 0.03, 0.34, 0.5)

    red = [(0, "#3A0A0C"), (0.3, "#7E1518"), (0.55, "#C02A1E"), (0.8, "#E5532A"), (1, "#F7A457")]
    rust = [(0, "#35130A"), (0.3, "#7A2E12"), (0.55, "#B9501C"), (0.8, "#DE7E2C"), (1, "#F6BE6A")]
    amber = [(0, "#4A2208"), (0.28, "#A5560F"), (0.52, "#E08A17"), (0.78, "#F6B633"), (1, "#FFE291")]
    gold = [(0, "#5A3E08"), (0.25, "#B58410"), (0.5, "#EBB91F"), (0.78, "#FADB52"), (1, "#FFF3A8")]
    brown = [(0, "#1D0E08"), (0.35, "#43230F"), (0.65, "#74431F"), (1, "#B98648")]
    wine = [(0, "#22070E"), (0.35, "#551020"), (0.62, "#8C1F30"), (0.85, "#BE4644"), (1, "#E89A78")]
    turn = lambda: r.uniform(0, 2 * np.pi)

    # The leaves that cross the joins. Each lies the same way at all of them.
    crossing = [(-24, 51, 0.10, 48, oak, brown, 1.6, 0.95), (25, 52, 3.02, 46, beech, rust, 1.8, 0.85), (-9, 40, 2.4, 46, beech, brown, 1.6, 0.9), (14, 44, -0.5, 48, oak, brown, 1.6, 0.95), (-2, 24, 0.2, 40, beech, wine, 2.0, 1.0),
                (-18, 47, -0.35, 44, oak, rust, 2.2, 0.95), (13, 30, 2.75, 38, beech, amber, 2.4, 0.95)]
    for side in SIDES:
        for i, (s, d, a, length, shape, pal, lift, bright) in enumerate(crossing):
            for join in sides.joins:
                x, y, angle = sides.put(side, join + s, d, a)
                stage.leaf(shape, x, y, angle, length, pal, lift, bright, 0.10, phase=(120 * i + 9, 70 * i))

    for side in SIDES:
        for i, (start, length) in enumerate(sides.tiles):
            keep = {sides.axis(side): (start, start + length)}
            def put(f, d, a, size_, shape, pal, lift=2.4, bright=1.0, gloss=0.12):
                """Here f and d are the middle of the leaf, so that turning it does not move it."""
                a = a + r.uniform(-0.25, 0.25)
                s, d = start + f * length - np.cos(a) * size_ * 0.45, d - np.sin(a) * size_ * 0.45
                x, y, angle = sides.put(side, s, d, a)
                stage.leaf(shape, x, y, angle, size_, pal, lift, bright, gloss, 1, keep)
            for f in (0.25, 0.5, 0.75):
                put(f, 40, turn(), 40, (oak, beech)[i % 2], brown, 1.6)
            put(0.5, 22, turn(), 34, beech, wine, 1.8)
            if i == 0:
                put(0.72, 26, 0.5, 40, oak, rust)
                put(0.68, 47, -0.6, 32, ginkgo, gold, 2.4)
                put(0.36, 30, -1.9, 50, maple, red, 3.2, 1.05)
            elif i == 1:
                put(0.30, 27, 2.6, 38, beech, rust)
                put(0.42, 46, 0.3, 40, oak, amber, 2.4)
                put(0.62, 28, -1.1, 37, ginkgo, gold, 3.0)
            else:
                put(0.24, 27, -2.3, 36, ginkgo, gold, 2.4, 0.96)
                put(0.40, 47, 0.2, 36, beech, red, 2.4)
                put(0.62, 30, -0.9, 50, maple, amber, 3.2, 1.02)

    for k in range(4):
        near, far = (0, c), (size - c, size)
        keep = {"x": near if k in (0, 3) else far, "y": near if k in (0, 1) else far}
        def pile(a, b, angle, size_, shape, pal, lift=2.6, bright=1.0, gloss=0.12):
            if k % 2:
                a, b, angle = b, a, np.pi / 2 - angle
            a, b = a - np.cos(angle) * size_ * 0.45, b - np.sin(angle) * size_ * 0.45
            x, y, angle = corner_at(size, k, a, b, angle)
            stage.leaf(shape, x, y, angle, size_, pal, lift, bright, gloss, 1, keep)
        for a, b in ((30, 30), (52, 38), (38, 56), (72, 40), (40, 76), (62, 62), (26, 50), (50, 24)):
            pile(a, b, turn(), 44, (oak, beech)[(a + k) % 2], brown, 1.6)
        pile(70, 26, 0.35, 42, beech, wine, 2.0)
        pile(26, 68, 1.4, 44, oak, rust, 2.2)
        pile(70, 46, -0.2, 40, oak, amber, 2.4)
        pile(46, 72, 1.9, 38, beech, (red, amber, red, rust)[k], 2.4)
        pile(24, 40, 2.4, 40, ginkgo, gold, 2.6)
        pile(56, 24, -0.9, 42, maple, (amber, rust, amber, red)[k], 2.8)
        pile(38, 40, -2.3, 60, maple, (red, amber, rust, wine)[k], 4.0, 1.08)
        for a, b, size_ in ((59, 47, 4.6), (52, 53, 5.0), (61, 55, 4.2)):
            if k % 2:
                a, b = b, a
            x, y, _ = corner_at(size, k, a, b, 0)
            stage.ball(x, y, size_, [(0, "#4A0709"), (0.45, "#B5171A"), (0.8, "#E8402F"), (1, "#FF9A78")])

    rgb, alpha = stage.finish()
    cut("autumn", "Autumn", "Nature", rgb, alpha, t, c, tiles)


# --- Bamboo ------------------------------------------------------------------------------------

def blade():
    """A bamboo leaf: long and thin, with fine lines along it."""
    def shape(u, v, noise):
        a = np.abs(v)
        t = np.clip(u, 0, 1)
        w = 0.088 * np.sin(np.pi * t ** 0.62) ** 0.9 + 1e-4
        mask = (a < w) & (u > 0) & (u < 1)
        rib = np.exp(-(a / 0.007) ** 2)
        h = 0.03 * (1 - (a / w) ** 2) - 0.22 * a + 0.05 * np.sin(u * 3.2)
        tone = 0.45 + 0.25 * (noise - 0.5) + 0.35 * rib + 0.07 * np.cos(a * 330) + 0.10 * u
        return mask, h, tone
    return shape


def bamboo():
    t, c, tiles = 50, 90, [66, 58, 76]
    size = 2 * c + sum(tiles)
    stage, sides = Stage(size, 9), Sides(size, c, tiles)
    green = [(0, "#1B260B"), (0.3, "#4C661D"), (0.6, "#8AA33B"), (0.85, "#C3CE73"), (1, "#EDF0B8")]
    gold = [(0, "#38230A"), (0.3, "#876021"), (0.6, "#C99C48"), (0.85, "#E9CB82"), (1, "#FBEFC4")]
    jute = [(0, "#2E1B0B"), (0.4, "#86602F"), (0.7, "#C39C62"), (1, "#F3DEB2")]
    streak = tile_noise(stage.n, stage.n, (0.9, 60), 3)
    axis = (np.arange(stage.n) + 0.5) / SS
    away = smooth(np.min([np.abs(axis - j) for j in sides.joins], 0), 1, 14)  # 0 at every join, so poles meet

    def pole(flat, middle, r, nodes, palette, lift):
        """A pole across the whole scene. `flat` is true for the top and bottom ones."""
        lo, hi = int((middle - r - 7) * SS), int((middle + r + 7) * SS)
        lo, hi = max(lo, 0), min(hi, stage.n)
        across = axis[lo:hi, None] - middle
        gap = np.min([np.abs(axis - k) for k in nodes], 0)
        side = np.array([axis - k for k in nodes])[np.argmin([np.abs(axis - k) for k in nodes], 0), np.arange(stage.n)]
        radius = r * (1 + 0.055 * np.exp(-(gap / 1.6) ** 2) - 0.03 * smooth(gap, 3, 9))
        q = across / radius[None]
        mask = (np.abs(q) < 1) & (axis > 2.2)[None] & (axis < size - 2.2)[None]
        h = radius[None] * np.sqrt(np.clip(1 - q * q, 0, 1)) - 0.9 * np.exp(-((side - 0.9) / 0.35) ** 2)[None]
        rows = streak[lo:hi] - 0.5
        tone = 0.52 + 1.1 * rows * away[None] + 0.05 * np.sin(across * 2.3)
        tone = tone + (0.17 * np.exp(-((side + 2.6) / 1.7) ** 2) - 0.26 * np.exp(-((side - 0.9) / 0.7) ** 2)
                       - 0.13 * np.exp(-((side - 3.2) / 2.4) ** 2))[None]
        ends = np.minimum(axis, size - axis) - 2.2
        tone = tone - 0.4 * np.exp(-(ends / 0.9) ** 2)[None]
        if not flat:
            mask, h, tone = mask.T, h.T, tone.T
        n = normals(h)
        rgb = ramp(np.clip(tone, 0, 1), palette) * (0.20 + 0.92 * lit(n))[..., None] + (0.34 * shine(n, 26))[..., None]
        box = np.s_[lo:hi, :] if flat else np.s_[:, lo:hi]
        stage.lay(box, mask.astype(np.float32), np.clip(rgb, 0, 1).astype(np.float32), lift, 0.6, 0.5)

    def cord(x0, y0, x1, y1, r, bow=0.0, phase=0.0):
        """One turn of twisted cord. `bow` bends the middle sideways, as cord does over a round pole."""
        length = np.hypot(x1 - x0, y1 - y0)
        dx, dy = (x1 - x0) / length, (y1 - y0) / length
        box = stage.window((x0 + x1) / 2, (y0 + y1) / 2, length / 2 + 6)
        ys, xs = np.mgrid[box]
        px, py = (xs + 0.5) / SS - x0, (ys + 0.5) / SS - y0
        along, over = px * dx + py * dy, -px * dy + py * dx
        f = np.clip(along / length, 0, 1)
        over = over - bow * np.sin(np.pi * f)
        end = np.maximum(np.maximum(-along, along - length), 0)
        q = np.hypot(over, end) / r
        twist = 0.5 + 0.5 * np.sin(2 * np.pi * (along * 0.36 + over * 0.30) + phase)
        h = r * np.sqrt(np.clip(1 - q * q, 0, 1)) + 0.30 * twist + 7.0 * np.sin(np.pi * f) ** 0.6
        n = normals(h)
        tone = 0.34 + 0.5 * twist + 0.14 * np.sin(along * 9 + over * 7)
        rgb = ramp(np.clip(tone, 0, 1), jute) * (0.25 + 0.95 * lit(n))[..., None]
        stage.lay(box, (q < 1).astype(np.float32), np.clip(rgb, 0, 1).astype(np.float32), 1.1, 0.55, 0.3)

    # Something dark behind the poles, so that the window's round corners never show a hole.
    x, y = np.meshgrid(axis, axis)
    mx, my = np.minimum(x, size - x), np.minimum(y, size - y)
    back = ((np.minimum(mx, my) > 14) & (np.maximum(mx, my) < c - 6) & (np.minimum(mx, my) < t + 30)).astype(np.float32)
    slats = 0.5 + 0.5 * np.sin((x + y) * 1.15)
    stage.lay(np.s_[:, :], back, (ramp(0.10 + 0.22 * slats, gold)).astype(np.float32), 0.5, 0, 0)

    starts = np.cumsum([c, *tiles[:-1]])
    def nodes(places, ends):
        return [ends, size - ends, *(s + f * l for (s, l), f in zip(zip(starts, tiles), places))]
    outer, inner = 18.6, 39.6
    for flat in (False, True):
        for far in (False, True):
            at = (lambda d: size - d) if far else (lambda d: d)
            pole(flat, at(inner), 10.6, nodes((0.70, 0.36, 0.78), 71), gold, 2.4)
            pole(flat, at(outer), 10.2, nodes((0.28, 0.68, 0.42), 80), green, 2.8)

    # Binding: neat turns of cord round both poles, and a crossed lashing on each corner.
    def binding(side, s, turns=5, r=1.25):
        for i in range(turns):
            at = s + (i - (turns - 1) / 2) * r * 1.86
            x0, y0, _ = sides.put(side, at - 0.4, 7.4, 0)
            x1, y1, _ = sides.put(side, at + 0.4, t - 0.4, 0)
            cord(x0, y0, x1, y1, r, 0.0, i * 1.7)
    for side in SIDES:
        binding(side, starts[1] + tiles[1] * 0.52, 6)
    for k in range(4):
        m = (outer + inner) / 2
        for lean in (0, 1):
            for i in range(6):
                off = (i - 2.5) * 2.55
                w = 23.5 - abs(i - 2.5) * 1.1
                a0, b0, a1, b1 = m - w + off * 0.707, m - w - off * 0.707, m + w + off * 0.707, m + w - off * 0.707
                if lean:
                    b0, b1 = 2 * m - b0, 2 * m - b1
                p0, q0, _ = corner_at(size, k, a0, b0, 0)
                p1, q1, _ = corner_at(size, k, a1, b1, 0)
                cord(p0, q0, p1, q1, 1.5, 0.6 * (i - 2.5) / 2.5, i * 1.3)

    # A few leaves: a spray on two corners, and one in a tile on each side.
    leafy = [(0, "#0E2A12"), (0.35, "#2E6B2A"), (0.65, "#6FA83E"), (1, "#E4EFA6")]
    young = [(0, "#24440F"), (0.35, "#5E8F25"), (0.65, "#A3C848"), (1, "#F4F7BE")]
    for k in (0, 2):
        near, far = (0, c), (size - c, size)
        keep = {"x": near if k in (0, 3) else far, "y": near if k in (0, 1) else far}
        for a, b, angle, length, pal, lift in ((30, 34, -0.10, 54, leafy, 2.6), (34, 30, 1.72, 52, leafy, 2.6), (32, 32, 0.42, 58, young, 3.0),
                                               (32, 34, 1.16, 56, leafy, 3.2), (30, 30, 0.80, 44, young, 3.4), (30, 30, -2.2, 34, young, 2.8),
                                               (34, 27, -0.72, 34, leafy, 2.8), (26, 34, 2.45, 32, leafy, 2.8)):
            x0, y0, turned = corner_at(size, k, a, b, angle)
            stage.leaf(blade(), x0, y0, turned, length, pal, lift, 1.0, 0.25, 1, keep)
    for side in SIDES:
        start, length = starts[2], tiles[2]
        for f, d, angle, long, pal in ((0.30, 31, -0.42, 40, leafy), (0.32, 32, 0.34, 42, young), (0.30, 32, -0.02, 46, leafy), (0.28, 30, -1.15, 25, young)):
            x0, y0, turned = sides.put(side, start + f * length, d, angle)
            stage.leaf(blade(), x0, y0, turned, long, pal, 2.4, 1.0, 0.25, 1, {sides.axis(side): (start, start + length)})

    rgb, alpha = stage.finish()
    cut("bamboo", "Bamboo", "Nature", rgb, alpha, t, c, tiles)


# --- Tide --------------------------------------------------------------------------------------

def cloud(n, sigma, seed):
    """Soft noise around 0, about 1 at its strongest. Wide noise is made small and enlarged."""
    k = max(int(sigma // 6), 1)
    m = n // k + 2
    f = ndimage.gaussian_filter(np.random.default_rng(seed).normal(size=(m, m)), sigma / k)
    f = ndimage.zoom(f, k, order=1)[:n, :n] if k > 1 else f[:n, :n]
    return f / (2.6 * f.std())


def joined(field, t, joins, reach=14):
    """Changes a texture near each join to one shared patch, so that tiles meet without blurring."""
    field = field.copy()
    r = reach * SS
    weight = (1 - smooth(np.abs((np.arange(-r, r) + 0.5) / SS), 2, reach))[None]
    for view in (field, field[::-1], np.swapaxes(field, 0, 1), np.swapaxes(field, 0, 1)[::-1]):
        strip = view[:t * SS]
        shared = strip[:, joins[0] * SS - r:joins[0] * SS + r].copy()
        for j in joins:
            part = strip[:, j * SS - r:j * SS + r]
            part += (shared - part) * weight
    return field


def thin_out(name, step=4):
    """Rounds colours to steps too small to see, which makes textured pictures much smaller files."""
    for file in (OUT / name).glob("*.png"):
        a = np.asarray(Image.open(file)).astype(int)
        colours = np.minimum((a[..., :3] + step // 2) // step * step, 255) * (a[..., 3:] > 0)
        Image.fromarray(np.uint8(np.dstack([colours, a[..., 3]])), "RGBA").save(file, optimize=True)


def scallop(u, v, noise):
    """A cockle shell, seen from above, with its hinge at the start."""
    a = np.arctan2(v, u + 0.02)
    q = np.hypot(u + 0.02, v)
    edge = 0.96 - 0.10 * (a / 1.1) ** 2 + 0.022 * np.cos(a * 19)
    mask = ((q < edge) & (np.abs(a) < 1.12) & (u > 0)) | ((np.abs(v) < 0.20 - 0.6 * np.abs(u - 0.06)) & (u > -0.03) & (u < 0.24))
    s = q / edge
    rib = 0.5 + 0.5 * np.cos(a * 19)
    h = 0.34 * np.sqrt(np.clip(1 - (s * 0.98) ** 2, 0, 1)) * np.sqrt(np.clip(1 - (a / 1.22) ** 2, 0, 1)) + 0.030 * rib * s
    tone = 0.60 + 0.25 * rib - 0.16 * (0.5 + 0.5 * np.cos(s * 19)) + 0.22 * (noise - 0.5) - 0.2 * (1 - s)
    return mask, h, tone


def starfish(u, v, noise):
    u = (u - 0.5) * 2
    v = v * 2
    a, q = np.arctan2(v, u), np.hypot(u, v)
    w = (a + np.pi / 5) % (2 * np.pi / 5) - np.pi / 5
    along, over = q * np.cos(w), np.abs(q * np.sin(w))
    half = 0.27 * np.clip(1 - along / 0.98, 0, 1) ** 0.72 + 0.015
    mask = (over < half) & (along < 0.97)
    dots = np.exp(-(((along * 9) % 1 - 0.5) / 0.23) ** 2 - ((over / np.maximum(half, 1e-3) - 0.45) / 0.25) ** 2)
    mid = np.exp(-(((along * 11) % 1 - 0.5) / 0.25) ** 2 - (over / 0.025) ** 2)
    h = 0.13 * np.sqrt(np.clip(1 - (over / half) ** 2, 0, 1)) * (1.1 - 0.5 * along) + 0.03 * dots + 0.035 * mid
    return mask, h, 0.45 + 0.3 * dots + 0.35 * mid + 0.3 * (noise - 0.5)


def pebble(u, v, noise):
    q = np.hypot((u - 0.5) / 0.5, v / 0.36)
    return q < 1, 0.22 * np.sqrt(np.clip(1 - q * q, 0, 1)), 0.5 + 0.9 * (noise - 0.5)


def tide():
    t, c, tiles = 62, 100, [74, 64, 82]
    size = 2 * c + sum(tiles)
    joins = np.cumsum([c, *tiles])
    stage = Stage(size, 31)
    n = stage.n
    axis = (np.arange(n) + 0.5) / SS
    x, y = np.meshgrid(axis, axis)
    mx, my = np.minimum(x, size - x), np.minimum(y, size - y)
    out = np.hypot(np.clip(t - mx, 0, None), np.clip(t - my, 0, None))  # from the window, with round corners
    corner = smooth(np.minimum(np.clip(t + 26 - mx, 0, 60), np.clip(t + 26 - my, 0, 60)), 0, 34)
    noise = lambda sigma, seed: joined(cloud(n, sigma * SS, seed), t, joins)

    slow, mid_, fine = noise(13, 1), noise(5.5, 2), noise(1.5, 3)
    shore = 15.5 + 6.0 * slow + 2.6 * mid_ + 15 * corner         # where the water ends
    rim = t - 4.2 + 2.2 * noise(9, 4)                            # where the pool ends
    deep = np.clip((out - shore) / (t - 4 - shore), 0, 1)
    in_water = smooth(out - shore, -0.3, 0.8)

    # Sand: pale and dry by the window, dark where a wave has just drawn back.
    grain = noise(0.24, 5) + 0.6 * noise(0.6, 6)
    wet = smooth(out - shore, -8.5 + 2.5 * 0, -1.0)
    wet = np.maximum(wet, 0.55 * np.exp(-((out - shore + 9.5 + 2.2 * mid_) / 0.9) ** 2))
    sand = mix(np.broadcast_to(colour("#EBD3A2"), (n, n, 3)), np.broadcast_to(colour("#A9834F"), (n, n, 3)), wet)
    dunes = 0.35 * np.sin(out * 1.5 + 5 * slow + 3 * mid_) * (1 - wet)
    sand = sand * (0.94 + 0.13 * grain)[..., None] * (0.62 + 0.52 * lit(normals(0.35 * grain + 0.5 * dunes + 0.7 * mid_)))[..., None]

    # Water: clear at the edge and deep blue-green further out, with a net of light on the bottom.
    water = ramp(deep, [(0, "#BFEBDD"), (0.14, "#86DBD0"), (0.36, "#3FBCC4"), (0.66, "#178CAB"), (1, "#0C5F8A")])
    web = lambda f, w: np.exp(-(np.abs(f) / w) ** 1.1)
    net = web(noise(2.5, 7) + 0.4 * noise(5, 8), 0.085) + 0.8 * web(noise(1.9, 9) - 0.4 * mid_, 0.07)
    water = water + (0.30 * net * smooth(deep, 0.02, 0.2) * (1 - 0.55 * deep))[..., None] * np.array([0.8, 1.0, 0.95])
    swell = 0.9 * noise(3.2, 10) + 0.4 * noise(1.3, 11)
    bend = np.clip(rim - out, 0, 5) / 5
    h = swell + 3.2 * np.sqrt(np.clip(1 - (1 - bend) ** 2, 0, 1))  # the pool has a rounded edge, like a drop
    nrm = normals(h, 0.8)
    water = water * (0.52 + 0.60 * lit(nrm))[..., None] + (0.60 * shine(nrm, 60) + 0.12 * shine(nrm, 9))[..., None]
    # Thin water lets the sand show through.
    clear = 0.52 * np.exp(-deep / 0.10)
    water = water * (1 - clear[..., None]) + sand * clear[..., None]

    # Foam: a thick line at the shore, and broken lines behind it.
    bubbles = np.abs(noise(0.8, 12) + 0.5 * fine)
    lace = np.abs(noise(1.5, 13) + 0.35 * mid_)
    front = smooth(out - shore, -1.3, 0.1) * (1 - smooth(out - shore, 2.4, 6.2 + 2.0 * mid_)) * smooth(bubbles + 0.55 * (1 - smooth(out - shore, 1.0, 5.5)), 0.10, 0.26)
    foam = front
    for gap, wide, strength, seed in ((12.5, 2.5, 0.92, 14), (23.5, 2.2, 0.66, 15), (33, 1.6, 0.36, 16)):
        line = np.abs(out - shore - gap - 2.8 * noise(8, seed) - 1.0 * fine)
        foam = np.maximum(foam, strength * (1 - smooth(line, wide * 0.45, wide * 1.9)) * smooth(lace + 0.42 * (1 - smooth(line, 0, wide)), 0.12, 0.34))
        foam = np.maximum(foam, 0.42 * strength * (1 - smooth(np.abs(out - shore - gap - 4.5), 0, 6.5)) * web(noise(1.7, seed + 6), 0.05))
    foam = foam * smooth(rim - out, 0.5, 3)

    rgb = mix(sand, water, in_water)
    under = ndimage.shift(foam, (0.9 * SS, 0.55 * SS), order=0)
    rgb = rgb * (1 - 0.30 * ndimage.gaussian_filter(under, 0.45 * SS) * (1 - foam))[..., None]
    white = 0.86 + 0.16 * lit(normals(1.1 * ndimage.gaussian_filter(foam, 0.25 * SS) + 0.12 * grain))
    rgb = mix(rgb, np.dstack([white * 0.97, white, white]), np.clip(foam, 0, 1))
    alpha = np.clip((rim - out) * 3 + 0.5, 0, 1)
    glow = 0.34 * np.exp(-(np.clip(np.hypot(np.clip(t - mx - 1.0, 0, None), np.clip(t - my - 1.4, 0, None)) - rim + 0.5, 0, None) / 1.8) ** 2)
    total = alpha + glow * (1 - alpha)
    stage.rgb[:] = (np.clip(rgb, 0, 1) * alpha[..., None] + colour("#06283A") * (glow * (1 - alpha))[..., None])
    stage.a[:] = total

    # Shells, left on the sand.
    pink = [(0, "#7A3A34"), (0.35, "#D58F7F"), (0.65, "#F4C9B4"), (1, "#FFF4E8")]
    cream = [(0, "#6B4A2C"), (0.35, "#C9A273"), (0.65, "#F0DBB5"), (1, "#FFFBF0")]
    coral = [(0, "#7A2412"), (0.35, "#D9532C"), (0.65, "#F58A4F"), (1, "#FFD9A8")]
    grey = [(0, "#3A3E42"), (0.5, "#8D9194"), (1, "#E3E2DC")]
    slate = [(0, "#24333B"), (0.5, "#5C7680"), (1, "#C8D6D6")]
    sets = [((starfish, 40, 41, 0.4, 31, coral), (scallop, 71, 47, 0.9, 16, cream), (pebble, 45, 68, 0.3, 8, slate), (pebble, 51, 63, 1.0, 5.5, grey)),
            ((scallop, 41, 40, 0.85, 27, pink), (pebble, 68, 48, 0.2, 8, grey), (pebble, 62, 53, 0.9, 6, slate), (scallop, 47, 72, 0.3, 13, cream)),
            ((starfish, 45, 38, 1.1, 27, pink), (scallop, 70, 47, 0.4, 15, cream), (pebble, 48, 66, 0.7, 7.5, grey), (pebble, 43, 58, 0.7, 6, slate)),
            ((scallop, 40, 42, 1.1, 25, cream), (scallop, 50, 71, 0.1, 13, pink), (pebble, 64, 49, 0.5, 7.5, slate), (pebble, 72, 51, 0.1, 5, grey))]
    for k, things in enumerate(sets):
        for shape, a, b, angle, length, pal in things:
            a, b = a - np.cos(angle) * length * 0.4, b - np.sin(angle) * length * 0.4
            px, py, turned = corner_at(size, k, a, b, angle)
            stage.leaf(shape, px, py, turned, length, pal, 1.3, 1.08, 0.22)
    rgb, alpha = stage.finish()
    cut("tide", "Tide", "Nature", rgb, alpha, t, c, tiles)
    thin_out("tide")


# --- Frost -------------------------------------------------------------------------------------

ICE = [(0, "#174C7D"), (0.28, "#3F8DC2"), (0.52, "#8CC9EA"), (0.78, "#D6F0FC"), (1, "#FFFFFF")]


def frost():
    t, c, tiles = 56, 96, [62, 74, 66]
    size = 2 * c + sum(tiles)
    joins = np.cumsum([c, *tiles])
    stage, sides = Stage(size, 61, "#1C5F9A"), Sides(size, c, tiles)
    n = stage.n
    r = np.random.default_rng(8)
    sun = np.array((-0.57, -0.82))

    def crystal(x, y, angle, length, wide, keep=None, phase=None, clear=1.0):
        """A clear six-sided crystal: three long faces and a pointed end, each catching the light differently."""
        phase = r.integers(0, 900, 2) if phase is None else phase
        for _ in range(3):
            way, over = np.array((np.cos(angle), np.sin(angle))), np.array((-np.sin(angle), np.cos(angle)))
            box = stage.window(x + way[0] * length / 2, y + way[1] * length / 2, length / 2 + 7)
            ys, xs = np.mgrid[box]
            px, py = (xs + 0.5) / SS - x, (ys + 0.5) / SS - y
            u, v = px * way[0] + py * way[1], px * over[0] + py * over[1]
            tip = length - wide * 1.55
            lean = 0.34 * wide * (1 if (phase[0] % 2) else -1)  # the point sits a little to one side
            middle = lean * np.clip((u - tip) / (length - tip), 0, 1)
            half = wide / 2 * np.clip((length - u) / (length - tip), 0, 1) * (0.74 + 0.26 * smooth(u, 0, length * 0.55))
            cover = np.clip((half - np.abs(v - middle)) * SS * 0.7, 0, 1) * (u > 0) * (u < length)
            if keep is None:
                break
            axis, low, high = keep
            where = (xs if axis == "x" else ys)[cover > 0.5] / SS
            under, past = low + 2.0 - where.min(), where.max() + 5.2 - high
            if under <= 0 and past <= 0:
                break
            move = under if under > 0 else -past
            x, y = (x + move, y) if axis == "x" else (x, y + move)
        q = (v - middle) / np.maximum(half, 1e-3)
        a, b = -0.42, 0.30  # where one face meets the next
        glow = lambda d: 0.62 + 0.40 * float(np.dot(d, sun))
        shades = np.where(q < a, glow(-over), np.where(q < b, 0.80, glow(over)))
        cap = np.where(q < a, glow((way - over) / 1.41), np.where(q < b, glow(way) + 0.12, glow((way + over) / 1.41)))
        slope = u > tip + 0.36 * wide * (q - (a + b) / 2) * (1 if phase[0] % 2 else -1)
        tone = np.where(slope, cap, shades)
        streak = stage.mottle[np.abs((v * SS * 2.2).astype(int) + phase[0]) % 1024, np.abs((u * SS * 0.35).astype(int) + phase[1]) % 1024] - 0.5
        ridge = np.minimum(np.abs(q - a), np.abs(q - b)) * half
        tone = tone + 0.42 * streak + 0.40 * np.exp(-(ridge / 0.28) ** 2)
        border = half - np.abs(v - middle)
        tone = tone + 0.46 * np.exp(-(border / 0.34) ** 2) + 0.32 * np.exp(-((u - tip - 0.36 * wide * (q - (a + b) / 2) * (1 if phase[0] % 2 else -1)) / 0.30) ** 2) * (border > 0)
        tone = tone - 0.30 * (1 - smooth(u, 0, length * 0.7))
        solid = 0.78 + 0.18 * np.exp(-(border / 0.9) ** 2) + 0.12 * smooth(u, tip - 4, length)
        rgb = ramp(np.clip(tone, 0, 1), ICE)
        stage.lay(box, (cover * np.clip(solid * clear, 0, 1)).astype(np.float32), rgb.astype(np.float32), 1.7, 0.42, 0.95)

    ice = Relief(size)

    def line(x0, y0, x1, y1, w0, w1):
        m = max(int(np.hypot(x1 - x0, y1 - y0) / 0.2), 2)
        for f in np.linspace(0, 1, m):
            w = w0 + (w1 - w0) * f
            ice.bead(x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, w, w * 1.15)

    def flake(x, y, reach, turn, branches, weight=1.0):
        """A snowflake with six arms. `branches` lists where each pair of side arms sits, and its length."""
        for i in range(6):
            a = turn + i * np.pi / 3
            tip = (x + np.cos(a) * reach, y + np.sin(a) * reach)
            line(x, y, *tip, 0.085 * reach * weight, 0.045 * reach * weight)
            ice.bead(*tip, 0.075 * reach * weight, 0.09 * reach)
            for at, long in branches:
                bx, by = x + np.cos(a) * reach * at, y + np.sin(a) * reach * at
                for side in (-1, 1):
                    b = a + side * np.pi / 3
                    line(bx, by, bx + np.cos(b) * reach * long, by + np.sin(b) * reach * long, 0.058 * reach * weight, 0.034 * reach * weight)
            b, hub = a + np.pi / 6, 0.21 * reach  # a six-sided plate in the middle
            e, f = a + np.pi / 3, a
            line(x + np.cos(f) * hub, y + np.sin(f) * hub, x + np.cos(e) * hub, y + np.sin(e) * hub, 0.05 * reach * weight, 0.05 * reach * weight)

    def fern(x, y, angle, length, curl):
        """Feathery frost: a curved stem with open, curved branches."""
        s = np.arange(0, length, 0.2)
        a = angle + curl * (s / length) ** 1.4
        px, py = x + np.cumsum(np.cos(a)) * 0.2, y + np.cumsum(np.sin(a)) * 0.2
        for p, q, f in zip(px, py, s / length):
            ice.bead(p, q, 0.62 - 0.36 * f, 0.6)
        at, sign = 5.0, 1
        while at < length - 1:
            i = int(at / 0.2)
            reach = 0.34 * length * np.sin(np.pi * min(at / length * 0.88 + 0.12, 1)) ** 0.9
            m = np.arange(0, max(reach, 0.5), 0.2)
            b = a[i] + sign * (0.98 - 0.45 * m / max(reach, 0.5))
            qx, qy = px[i] + np.cumsum(np.cos(b)) * 0.2, py[i] + np.cumsum(np.sin(b)) * 0.2
            for p, q, f in zip(qx, qy, m / max(reach, 0.5)):
                ice.bead(p, q, 0.42 - 0.20 * f, 0.45)
            for j in range(9, len(m) - 5, 12):
                for turn in (-1, 1):
                    e, w = b[j] + turn * 0.85, np.arange(0, (reach - m[j]) * 0.32, 0.22)
                    for d in w:
                        ice.bead(qx[j] + np.cos(e) * d, qy[j] + np.sin(e) * d, 0.27, 0.32)
            sign, at = -sign, at + 1.9

    # Ice grows out from the window. Some crystals cross each join, the same way at all of them.
    up = -np.pi / 2
    for side in SIDES:
        for i, (s, lean, tall, wide) in enumerate(((-9, -0.30, 32, 9.0), (8, 0.22, 39, 9.6), (-1, -0.08, 25, 10.0))):
            for j in joins:
                x, y, a = sides.put(side, j + s, t + 3, up + lean)
                crystal(x, y, a, tall, wide, None, (101 * i + 7, 57 * i + 3), 0.95)
        for start, length in sides.tiles:
            along = sides.axis(side)
            for row, (tall, wide, every, lift) in enumerate((((34, 49), (7.6, 10.4), 13.5, 0.9), ((16, 31), (8.0, 12.0), 11.5, 1.0))):
                places = np.arange(start + 7 + row * 3, start + length - 5, every)
                r.shuffle(places)
                for s in places:
                    x, y, a = sides.put(side, s + r.uniform(-2, 2), t + 3, up + r.normal(0, 0.20))
                    crystal(x, y, a, r.uniform(*tall), r.uniform(*wide), (along, start, start + length), None, lift)
    inward = np.pi * 1.25
    for k in range(4):
        def grow(a, b, lean, tall, wide, clear=1.0):
            if k % 2:
                a, b, lean = b, a, -lean
            x, y, angle = corner_at(size, k, a, b, inward + lean)
            crystal(x, y, angle, tall, wide, None, None, clear)
        for lean, tall, wide in ((0.0, 70, 15), (0.32, 62, 12), (-0.32, 60, 12.6), (0.62, 52, 11), (-0.60, 53, 11.4), (0.16, 54, 12), (-0.17, 56, 11.6)):
            grow(61, 61, lean + r.uniform(-0.04, 0.04), tall, wide, 0.88)
        for a, lean, tall, wide in ((75, 0.50, 42, 10.6), (71, 0.84, 30, 11), (83, 0.90, 24, 8.6), (66, 0.30, 34, 11.5)):
            grow(a, 60, lean, tall, wide)
            grow(60, a, -lean + 0.05, tall * 0.94, wide)

    # Snowflakes, and curling frost on the corners.
    star = ((0.42, 0.30), (0.66, 0.24), (0.84, 0.12))
    plain = ((0.55, 0.32), (0.80, 0.16))
    for k in range(4):
        x, y, a = corner_at(size, k, 27.5, 27.5, 0.20)
        flake(x, y, 23, a, star if k % 2 == 0 else ((0.36, 0.20), (0.60, 0.33), (0.82, 0.15)))
        for b0, b1, lean, long, curl in ((58, 60, 0.56, 38, 0.9), (60, 58, -0.56, 38, -0.9)):
            if k % 2:
                b0, b1, lean, curl = b1, b0, -lean, -curl
            x, y, a = corner_at(size, k, b0, b1, inward + lean)
            fern(x, y, a, long, curl * (1 if k in (0, 2) else -1))
    for side in SIDES:
        for (start, length), spots in zip(sides.tiles, (((0.52, 21, 9.5, 0.2, plain),), ((0.28, 16, 6.8, 0.5, plain), (0.72, 24, 8.4, 0.1, star)), ((0.45, 17, 10.5, 0.35, star),))):
            for f, d, reach, turn, kind in spots:
                x, y, a = sides.put(side, start + f * length, d, turn)
                flake(x, y, reach, a, kind, 1.25)

    # A rim of frosted ice along the window that thins out as it spreads.
    axis = (np.arange(n) + 0.5) / SS
    x, y = np.meshgrid(axis, axis)
    mx, my = np.minimum(x, size - x), np.minimum(y, size - y)
    out = np.hypot(np.clip(t - mx, 0, None), np.clip(t - my, 0, None))
    noise = lambda sigma, seed: joined(cloud(n, sigma * SS, seed), t, joins)
    grain = 0.8 * noise(0.45, 2) + 0.6 * noise(1.1, 3)
    reach = 4.6 + 2.6 * noise(4.5, 4) + 1.8 * noise(1.6, 5)
    veil = np.clip(np.exp(-(out / np.maximum(reach, 1.4)) ** 1.8) * (0.96 + 0.25 * grain), 0, 1)
    bump = normals(1.9 * veil + 0.28 * grain * veil, 0.9)
    rim = ramp(np.clip(0.40 + 0.52 * lit(bump) + 0.10 * grain, 0, 1), ICE)
    stage.lay(np.s_[:, :], (0.94 * veil).astype(np.float32), rim.astype(np.float32), 0.8, 0.25, 0.5)

    h = ndimage.gaussian_filter(ice.h, 0.11 * SS)
    nf = normals(h, 1.25)
    white = ramp(np.clip(0.34 + 0.62 * lit(nf) + 0.40 * shine(nf, 24), 0, 1), ICE)
    stage.lay(np.s_[:, :], smooth(h, 0.03, 0.24).astype(np.float32), white.astype(np.float32), 1.3, 0.62, 0.7)

    rgb, alpha = stage.finish()
    cut("frost", "Frost", "Nature", rgb, alpha, t, c, tiles)
    thin_out("frost")


FRAMES = {"monstera": monstera, "bamboo": bamboo, "tide": tide, "frost": frost, "autumn": autumn}
