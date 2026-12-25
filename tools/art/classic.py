"""Classic: Gilded, Lace, Deco, Porcelain and Stained Glass."""
import numpy as np
from scipy import ndimage

from .kit import *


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


# --- Deco: black lacquer inlaid with polished gold ----------------------------------------------

def deco():
    t, c, p = 52, 90, 54
    r = Relief(c + p)
    x, y = np.maximum(r.x, r.y), np.minimum(r.x, r.y)  # along the side, and in from the outer edge
    gold = np.zeros_like(x)

    def inlay(shape, height, slope=1.0, base=0.0):
        """Gold with a flat top and sloping sides, or a ridge where the piece is narrow."""
        nonlocal gold
        gold = np.maximum(gold, np.where(shape > 0, base + np.minimum(shape * slope, height), 0))

    def rail(at, half, height):
        q = (y - at) / half
        inlay(np.where(np.abs(q) < 1, height * np.sqrt(np.clip(1 - q * q, 0, 1)), 0), 99)

    floor = 37.0  # the line that every fan stands on
    rail(1.7, 1.7, 2.2)
    rail(5.4, 0.6, 0.9)
    rail(floor + 1.3, 1.0, 1.4)
    rail(floor + 5.0, 0.6, 0.9)
    rail(floor + 7.4, 0.6, 0.9)
    rail(t - 2.2, 2.0, 2.4)

    def fan(cx, cy, rings, count, sweep, start):
        """Ridged rays in rings around (cx, cy). Returns the distance from the middle."""
        q, a = np.hypot(r.x - cx, r.y - cy), np.arctan2(r.y - cy, r.x - cx)
        for k, (r0, r1, fill, many) in enumerate(rings):
            step = sweep / (count * many)
            off = np.abs((a - start) % step - step / 2)
            side = (step * fill / 2 - off) * q
            inlay(np.minimum(np.minimum(side, (q - r0) * 1.2), (r1 - q) * 1.2), 2.4, 1.15)
        return q

    # A fan stands on every join, so a side always starts and ends with half of one.
    small = 19.0
    standing = r.y < floor
    nearest = np.full_like(x, 99.0)
    before = gold.copy()
    for k in (0, 1):
        q = fan(c + k * p, floor, [(6.0, small - 2.4, 0.80, 1)], 8, np.pi, np.pi)
        inlay(np.minimum(q - (small - 1.4), small - q), 0.7)
        inlay(4.4 - q, 1.9, 0.9)
        nearest = np.minimum(nearest, q)
    # Three chevrons rise between each pair of fans. Above the fans the lacquer is left bare.
    u = np.abs((x - c) % p - p / 2)
    lean = 0.95
    chevron = np.max([(half - np.abs(y - tip - lean * u)) / np.hypot(1, lean)
                      for tip, half in ((9.4, 1.5), (16.0, 1.0), (21.6, 0.75))], 0)
    clear = np.minimum(np.minimum(nearest - small - 1.6, x - c), floor - 1.4 - y)

    big = 29.0
    turn = np.pi / 2
    q = fan(floor, floor, [(7.4, 16.6, 0.80, 1), (19.6, big - 2.6, 0.80, 2)], 12, 2 * np.pi, 0)
    inlay(np.minimum(q - 17.4, 18.6 - q), 0.7)
    inlay(np.minimum(q - (big - 1.5), big - q), 0.8)
    inlay(5.6 - q, 2.6, 0.8)
    inlay(np.minimum(chevron, np.minimum(clear, q - big - 1.8)), 1.2, 1.3)
    # The rays stop at the line they stand on.
    lines = np.where(y > floor, before, gold)
    gold = lines
    # A small facet fills the outer corner, beyond the big fan.
    slope = (r.x + r.y) / np.sqrt(2)
    inlay(np.minimum(np.minimum(r.x, r.y) - 8.2, 17.4 - slope), 2.0, 1.0)

    inside = smooth(gold, 0.02, 0.16)
    h = ndimage.gaussian_filter(fold(gold), 0.12 * SS)
    cover = fold(inside)
    n = h.shape[0]
    # The gold: bright and hard-edged, so each ridge has a light side and a dark side.
    g = normals(h, 1.0)
    look = np.clip(-g[1] * 0.82 - g[0] * 0.5, -1, 1)
    tone = np.interp(look, [-1, -0.7, -0.45, -0.2, 0, 0.2, 0.4, 0.6, 0.8, 1],
                     [0.30, 0.20, 0.27, 0.44, 0.66, 0.80, 0.93, 1.0, 0.8, 0.7])
    tone = tone + 0.25 * shine(g, 70)
    metal = ramp(np.clip(tone, 0, 1), [(0, "#2B1806"), (0.25, "#7A4E18"), (0.5, "#BF8B35"), (0.72, "#E9C36C"), (0.9, "#FBE9B4"), (1, "#FFFBEA")])
    # The lacquer: nearly black, gently domed, with a long soft reflection.
    axis = (np.arange(n) + 0.5) / SS
    d = np.minimum(axis, n / SS - axis)
    depth = np.minimum(*np.meshgrid(d, d))
    dome = normals(9 * np.sin(np.pi * np.clip(depth / t, 0, 1)) ** 0.9, 1.0)
    gloss = 0.5 * shine(dome, 16) + 0.16 * lit(dome)
    cast = ndimage.gaussian_filter(ndimage.shift(cover, (0.7 * SS, 0.5 * SS), order=1), 0.5 * SS)
    lacquer = ramp(np.clip(gloss * (1 - 0.7 * cast), 0, 1), [(0, "#050608"), (0.3, "#15181D"), (0.7, "#3A414B"), (1, "#7C8794")])
    rgb = mix(lacquer, metal, cover)
    rgb = rgb * (0.4 + 0.6 * smooth(depth, 0, 0.8))[..., None]
    cut("deco", "Deco", "Classic", rgb, np.ones((n, n)), t, c, [p, p], {"color": "#C9973F", "width": 1.5})


# --- Porcelain: white glazed tiles, painted by hand in cobalt -----------------------------------

class Brush:
    """Paints cobalt on one quarter of the frame. `wash` is thin colour, `line` is the dark outline."""

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.wash, self.line = np.zeros_like(x), np.zeros_like(x)

    def box(self, points, reach):
        lo, hi = np.min(points, 0) - reach, np.max(points, 0) + reach
        n = self.x.shape[0]
        a, b = np.clip((lo * SS).astype(int), 0, n), np.clip((hi * SS).astype(int) + 1, 0, n)
        return np.s_[a[1]:b[1], a[0]:b[0]]

    def stroke(self, points, ink=0.85, outline=False):
        """One pull of the brush. Points are x, y and half the width. Ink pools at the edges and runs out."""
        curve = spline(points, 26)
        s = self.box(curve[:, :2], 4)
        near, along = np.full(self.x[s].shape, 9.0), np.zeros(self.x[s].shape)
        for i, (px, py, w) in enumerate(curve):
            q = np.hypot(self.x[s] - px, self.y[s] - py) / max(w, 0.12)
            closer = q < near
            near, along = np.where(closer, q, near), np.where(closer, i / len(curve), along)
        body = 1 - smooth(near, 0.82, 1.12)
        tone = ink * (0.72 + 0.28 * np.clip(near, 0, 1) ** 3) * (1 - 0.35 * along)
        layer = self.line if outline else self.wash
        layer[s] = np.maximum(layer[s], body * tone)

    def petal(self, x, y, angle, length, width, dark=0.75, light=0.2, notch=0.0):
        """A shaded petal or leaf: dark at its base, pale at its tip, with a fine outline."""
        s = self.box([(x, y)], length + 2)
        dx, dy = self.x[s] - x, self.y[s] - y
        u = (dx * np.cos(angle) + dy * np.sin(angle)) / length
        v = np.abs(-dx * np.sin(angle) + dy * np.cos(angle))
        tip = 1 - notch * np.exp(-(v / (width * 0.16)) ** 2)
        half = width / 2 * np.where(u > 0.58, np.sqrt(np.clip(1 - ((u - 0.58) / 0.42) ** 2, 0, 1)), 0.12 + 0.88 * smooth(u, -0.02, 0.58))
        inside = np.minimum(np.minimum(half - v, (tip - u) * length), u * length + 0.2)
        fill = smooth(inside, -0.1, 0.25)
        tone = light + (dark - light) * (1 - np.clip(u, 0, 1)) ** 1.3 + 0.12 * (1 - smooth(inside, 0, 1.1))
        self.wash[s] = np.where(fill > 0.5, tone, np.maximum(self.wash[s], tone * fill))
        edge = np.exp(-((inside - 0.1) / 0.42) ** 2) * (u > -0.05)
        self.line[s] = np.maximum(self.line[s] * (1 - fill), 0.92 * edge)

    def leaf(self, x, y, angle, length, width, bend=0.0):
        """Two strokes of a loaded brush with a pale vein between them."""
        s = self.box([(x, y)], length + 2)
        dx, dy = self.x[s] - x, self.y[s] - y
        u = (dx * np.cos(angle) + dy * np.sin(angle)) / length
        v = -dx * np.sin(angle) + dy * np.cos(angle) - bend * length * u * (1 - u) * 2
        half = width / 2 * np.sin(np.pi * np.clip(u, 0, 1) ** 0.8) ** 0.85
        fill = smooth(half - np.abs(v), -0.12, 0.25) * (u > 0) * (u < 1)
        vein = np.exp(-(v / 0.34) ** 2) * smooth(u, 0.02, 0.2) * (1 - smooth(u, 0.7, 0.95))
        tone = (np.where(v < 0, 0.92, 0.62) - 0.18 * np.clip(u, 0, 1)) * (1 - 0.75 * vein)
        self.wash[s] = np.where(fill > 0.5, tone, np.maximum(self.wash[s], tone * fill))
        self.line[s] *= 1 - fill

    def dot(self, x, y, r, ink=0.95):
        s = self.box([(x, y)], r + 1)
        q = np.hypot(self.x[s] - x, self.y[s] - y)
        self.line[s] = np.maximum(self.line[s], ink * (1 - smooth(q, r - 0.2, r + 0.2)))

    def flower(self, x, y, r, petals=8, turn=0.0):
        for i in range(petals):
            self.petal(x, y, turn + (i + 0.5) * 2 * np.pi / petals, r, r * 5.0 / petals, 0.85, 0.42)
        for i in range(petals):
            self.petal(x, y, turn + i * 2 * np.pi / petals, r * 0.92, r * 5.4 / petals, 0.72, 0.12, 0.12)
        s = self.box([(x, y)], r)
        q = np.hypot(self.x[s] - x, self.y[s] - y)
        core = 1 - smooth(q, r * 0.25, r * 0.25 + 0.3)
        self.wash[s] = self.wash[s] * (1 - core) + 0.12 * core
        self.line[s] = np.maximum(self.line[s] * (1 - core), 0.95 * np.exp(-((q - r * 0.25) / 0.45) ** 2))
        for i in range(6):
            self.dot(x + r * 0.13 * np.cos(i * np.pi / 3), y + r * 0.13 * np.sin(i * np.pi / 3), 0.55)


def porcelain():
    t, c, p = 48, 88, 48
    half = c + 2 * p
    r = Relief(half)
    n = r.n * 2
    # A hand is never quite steady: everything painted wavers a little.
    wander = [ndimage.gaussian_filter(np.random.default_rng(k).normal(size=(r.n, r.n)), 5 * SS) for k in (41, 42)]
    wx, wy = [w / np.abs(w).max() * 0.75 for w in wander]
    b = Brush(r.x + wx, r.y + wy)

    # Corner tile: a large flower with four leaves.
    m = t / 2
    for k in range(4):
        a = np.pi / 4 + k * np.pi / 2
        for side in (-1, 1):
            b.leaf(m + 9 * np.cos(a), m + 9 * np.sin(a), a + side * 0.42, 15.5, 6.6, -side * 0.25)
        b.dot(m + 23.5 * np.cos(a), m + 23.5 * np.sin(a), 1.0)
    b.flower(m, m, 14.5, petals=8)

    def scroll(x, y, start, turns, r0, r1, w0, w1, ink=0.88):
        """A curl that winds in from radius r0 to r1 around (x, y)."""
        k = np.linspace(0, 1, 12)
        a, q = start + turns * 2 * np.pi * k, r0 + (r1 - r0) * k ** 0.8
        b.stroke(np.c_[x + q * np.cos(a), y + q * np.sin(a), w0 + (w1 - w0) * k], ink)
        b.dot(x + q[-1] * np.cos(a[-1]), y + q[-1] * np.sin(a[-1]), w1 * 1.7, 0.85)

    def spray(cx, s):
        """A flower on an S-shaped stem that crosses the tile, with a scroll and leaves on each side."""
        for f in (-1, 1):  # the second half is the first, turned round
            px, py = lambda a: cx + f * a, lambda d: m + s * f * d
            way = lambda a: (a if s > 0 else -a) + (0 if f > 0 else np.pi)
            b.stroke([(px(6), py(2), 0.8), (px(12), py(9), 1.0), (px(13.2), py(15.6), 0.95), (px(7), py(18.6), 0.9)], 0.9)
            scroll(px(6.2), py(13.4), way(np.pi / 2 * 0.95), 1.05 * s, 5.2, 1.3, 0.9, 0.62)
            b.stroke([(px(12), py(9), 0.8), (px(16.4), py(3), 0.85), (px(17.6), py(-3), 0.7)], 0.85)
            for a, d, turn, size, wide in ((13, 13.6, 0.72, 9.5, 5.0), (16.2, 3.4, 0.55, 6, 3.4), (17, -1.4, 2.7, 7.5, 3.6),
                                           (17.6, -3, -1.75, 7.6, 4.4), (17.2, -5, -2.65, 9, 4.6), (12.6, 9.6, 0.02, 7.6, 3.8)):
                b.leaf(px(a), py(d), way(turn), size, wide, 0.18 * s)
            for lean in (-0.45, 0.45, 0):
                b.petal(px(9), py(-10.5), way(-1.0 + lean), 8.6, 4.8, 0.85, 0.2)
            b.stroke([(px(5), py(-5), 0.7), (px(9), py(-10.5), 0.6)], 0.85)
            b.dot(px(18.4), py(18.2), 0.95)
        b.flower(cx, m, 9.6, petals=6, turn=np.pi / 6)

    def star(cx):
        """A calmer tile: four long leaves, four buds and a ring."""
        for k in range(4):
            a = np.pi / 4 + k * np.pi / 2
            b.stroke([(cx + 7 * np.cos(a), m + 7 * np.sin(a), 0.6), (cx + 17 * np.cos(a), m + 17 * np.sin(a), 0.6)], 0.8)
            for side in (-1, 1):
                b.leaf(cx + 10 * np.cos(a), m + 10 * np.sin(a), a + side * 0.75, 11, 4.8, side * 0.2)
            for lean in (-0.42, 0.42, 0):
                b.petal(cx + 17.5 * np.cos(a), m + 17.5 * np.sin(a), a + lean, 7.6, 4.2, 0.85, 0.25)
            e = k * np.pi / 2
            b.leaf(cx + 6 * np.cos(e), m + 6 * np.sin(e), e, 12.5, 6.4)
            b.dot(cx + 20.6 * np.cos(e), m + 20.6 * np.sin(e), 0.95)
        for i in range(4):
            b.petal(cx, m, np.pi / 4 + i * np.pi / 2, 8, 7.2, 0.7, 0.15, 0.14)
        b.dot(cx, m, 1.9)

    def slim(cx):
        """The narrow tile between a corner and a side."""
        for s in (-1, 1):
            for f in (-1, 1):
                b.stroke([(cx + f * 1.2, m + s * 4, 0.6), (cx + f * 9, m + s * 6.6, 0.95), (cx + f * 13.8, m + s * 11.4, 0.95),
                          (cx + f * 13.2, m + s * 15.6, 0.9)], 0.88)
                scroll(cx + f * 8.8, m + s * 14.4, (0.2 if f > 0 else np.pi - 0.2) * s, 1.0 * f * s, 4.6, 1.2, 0.9, 0.6)
                b.leaf(cx + f * 11, m + s * 8, s * f * 0.15 + (0 if f > 0 else np.pi), 6.5, 3.2)
            b.stroke([(cx, m + s * 6, 0.6), (cx, m + s * 13, 0.6)], 0.8)
            for lean in (-0.5, 0.5, 0):
                b.petal(cx, m + s * 11.5, s * np.pi / 2 + lean, 8.4, 4.8, 0.85, 0.2)
        b.flower(cx, m, 7.6, petals=6)

    slim((t + c) / 2)
    spray(c + p * 0.5, 1)
    star(c + p * 1.5)

    # The tiles. Each pillows gently to a soft edge, with grout between.
    x, y = np.maximum(r.x, r.y), np.minimum(r.x, r.y)
    cuts = [0, t, c, c + p, c + 2 * p]
    across = np.min([np.abs(x - k) for k in cuts], 0)
    down = np.minimum(y, np.abs(y - t))
    gap = 0.85
    edge = np.hypot(np.clip(2.2 - across + gap, 0, None), np.clip(2.2 - down + gap, 0, None))
    tile = 2.2 - edge
    face = smooth(tile, -0.15, 0.25)
    wet = ndimage.gaussian_filter(np.random.default_rng(43).normal(size=(r.n, r.n)), 3.2 * SS)
    h = 2.0 * np.sqrt(np.clip(1 - (1 - np.clip(np.minimum(across, down) - gap, 0, 3.2) / 3.2) ** 2, 0, 1)) * face

    # A fine double line just inside every tile.
    rim = np.minimum(across, down) + 0.5 * wx
    ruled = 0.8 * np.exp(-((rim - 3.6) / 0.42) ** 2)
    ink = np.clip(np.maximum(np.maximum(b.wash, b.line), ruled), 0, 1)

    h, ink, face, rim = fold(h), fold(ink), fold(face), fold(np.minimum(across, down))
    axis = (np.arange(n) + 0.5) / SS
    px, py = np.meshgrid(axis, axis)
    grainy = tile_noise(n, p * SS, 1.1, 44)
    cloud = tile_noise(n, p * SS, 9, 45)
    ink = np.clip(ink * (0.90 + 0.22 * (cloud - 0.5) + 0.14 * (grainy - 0.5)), 0, 1)
    ink = ndimage.gaussian_filter(ink, 0.10 * SS)
    white = ramp(cloud, [(0, "#EDF1F5"), (0.5, "#F7F9FA"), (1, "#FDFDFB")])
    cobalt = ramp(ink, [(0, "#F7F9FA"), (0.18, "#C3D3EC"), (0.42, "#7094D2"), (0.68, "#2F57A8"), (0.88, "#173A86"), (1, "#0C2460")])
    painted = mix(white, cobalt, smooth(ink, 0.02, 0.22))
    ripple = fold(wet)
    nrm = normals(h + 0.5 * ripple / np.abs(ripple).max(), 1.0)
    shade = 0.70 + 0.46 * lit(nrm)
    rgb = painted * shade[..., None]
    # The glaze: bright along the edges that face the light, and a soft window mirrored in every tile.
    rgb = rgb + (0.75 * shine(nrm, 60))[..., None]
    grout = colour("#B9B4A9") * (0.78 + 0.3 * grainy)[..., None] * (1 - 0.3 * smooth(crevices(h, 0.8), 0.1, 0.9))[..., None]
    rgb = mix(grout, rgb, face)
    d = np.minimum(axis, n / SS - axis)
    outer = np.minimum(*np.meshgrid(d, d))
    alpha = np.clip(outer * SS * 0.5 + 0.2, 0, 1)
    cut("porcelain", "Porcelain", "Classic", np.clip(rgb, 0, 1), alpha, t, c, [p] * 4, {"color": "#27509F", "width": 1.5})


# --- Stained Glass: jewel colours between raised lead lines --------------------------------------

JEWELS = {
    "ruby": ("#8E0A22", "#F2304A"), "rose": ("#C23A68", "#FF9DB8"), "amber": ("#C9700C", "#FFC744"),
    "gold": ("#D99412", "#FFE68A"), "leaf": ("#0F7042", "#46D688"), "sage": ("#5C9E48", "#CBEE98"),
    "sea": ("#0C7086", "#52D8E6"), "sky": ("#3B8CCB", "#B4E4FF"), "royal": ("#1735A0", "#5B86FF"),
    "plum": ("#5A2090", "#B673EE"), "milk": ("#DCD6C4", "#FFFDF2"),
}


def stained_glass():
    t, c, p = 50, 88, 52
    half = c + 2 * p
    r = Relief(half)
    x, y, n = r.x, r.y, r.n
    lead = np.full((n, n), 99.0)  # distance to the nearest lead line
    ends, seeds = [], []

    def line(*points, curve=True):
        nonlocal lead
        pts = np.array(points, float)
        if curve and len(pts) > 2:
            pts = spline(np.c_[pts, np.zeros(len(pts))], 22)[:, :2]
        for a, b in zip(pts[:-1], pts[1:]):
            d = b - a
            # Only as far as the glow reaches.
            lo, hi = np.minimum(a, b) - 9, np.maximum(a, b) + 9
            lo, hi = np.clip((lo * SS).astype(int), 0, n), np.clip((hi * SS).astype(int), 0, n)
            box = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
            bx, by = x[box] - a[0], y[box] - a[1]
            u = np.clip((bx * d[0] + by * d[1]) / max(d @ d, 1e-9), 0, 1)
            lead[box] = np.minimum(lead[box], np.hypot(bx - u * d[0], by - u * d[1]))
        ends.extend([pts[0], pts[-1]])

    def ring(cx, cy, q):
        nonlocal lead
        lead = np.minimum(lead, np.abs(np.hypot(x - cx, y - cy) - q))

    def lens(cx, cy, angle, length, width, colour_name, split=None):
        """A leaf or petal made of two arcs, with a line down the middle when it has two colours."""
        ca, sa = np.cos(angle), np.sin(angle)
        put = lambda u, v: (cx + u * length * ca - v * width * sa, cy + u * length * sa + v * width * ca)
        for side in (-0.5, 0.5):
            line(put(0, 0), put(0.22, side * 0.74), put(0.5, side), put(0.78, side * 0.74), put(1, 0))
        if split:
            line(put(0, 0), put(1, 0))
            seeds.append((*put(0.5, 0.26), split))
            seeds.append((*put(0.5, -0.26), colour_name))
        else:
            seeds.append((*put(0.5, 0), colour_name))

    def seed(name, *points):
        seeds.extend((px, py, name) for px, py in points)

    border, inner = 8.0, t - 6.5
    mid = (border + inner) / 2
    # Two long leads run around the frame, with short panes of light glass outside and inside.
    line((border, border), (half + 9, border))
    line((inner, inner), (half + 9, inner))
    line((0, 0), (border, border))

    def bars(start, stop, count, names):
        """The narrow strip along the outer edge."""
        step = (stop - start) / count
        for i in range(count):
            if i:
                line((start + i * step, 0), (start + i * step, border))
            seed(names[i % len(names)], (start + (i + 0.5) * step, border / 2))

    # Every join is a lead line, so each tile keeps its own colours.
    for k in (c, c + p, c + 2 * p):
        line((k, 0), (k, t))
    seed("sky", ((inner + c) / 2, inner + 3.2), (c + p / 2, inner + 3.2), (c + p * 1.5, inner + 3.2))

    # First tile: a tulip lying along the side, on blue.
    a, z = c, c + p
    bars(a, z, 3, ["amber", "milk", "amber"])
    q = c + p * 0.5
    lens(q, mid + 13.5, -np.pi / 2, 28, 13, "ruby")
    line((q - 2.5, mid + 11.6), (q - 11.5, mid + 4), (q - 13, mid - 13))
    line((q - 13, mid - 13), (q - 6.3, mid - 1.5))
    line((q + 2.5, mid + 11.6), (q + 11.5, mid + 4), (q + 13, mid - 13))
    line((q + 13, mid - 13), (q + 6.3, mid - 1.5))
    seed("rose", (q - 9, mid + 2), (q + 9, mid + 2))
    line((q, mid + 13.5), (q, inner))
    line((a, inner - 1), (a + 9, inner - 9), (q - 2.6, mid + 11.6))
    line((z, inner - 1), (z - 9, inner - 9), (q + 2.6, mid + 11.6))
    seed("leaf", (q - 9, inner - 3), (q + 9, inner - 3))
    line((q - 13, mid - 13), (q - 13, border))
    line((q + 13, mid - 13), (q + 13, border))
    line((q, mid - 14.5), (q, border))
    seed("royal", (a + 6, mid - 4), (z - 6, mid - 4))
    seed("sea", (q - 6, border + 5), (q + 6, border + 5))

    # Second tile: a round window with four leaves.
    a, z = c + p, c + 2 * p
    bars(a, z, 3, ["amber", "milk", "amber"])
    q = c + p * 1.5
    for k in range(4):
        e = np.pi / 4 + k * np.pi / 2
        lens(q + 7.4 * np.cos(e), mid + 7.4 * np.sin(e), e, 14.5, 10.5, "leaf")
        f = k * np.pi / 2
        reach = mid - border if k % 2 else p / 2
        line((q + 7.4 * np.cos(f), mid + 7.4 * np.sin(f)), (q + reach * np.cos(f), mid + reach * np.sin(f)))
    ring(q, mid, 7.4)
    seed("gold", (q, mid))
    for side in (-1, 1):
        for up in (-1, 1):
            seed("plum", (q + side * 16, mid + up * 3.6))
            seed("rose", (q + side * 3.6, mid + up * 14))
            line((q + side * (7.4 + 14.5) * np.cos(np.pi / 4), mid + up * (7.4 + 14.5) * np.sin(np.pi / 4)),
                 (q + side * p / 2, mid + up * (inner - border) / 2))

    # Corner: a wheel window.
    m = mid
    for q in (4.6, 12.0, 17.75):
        ring(m, m, q)
    seed("gold", (m, m))
    for k in range(8):
        e = k * np.pi / 4
        f = e + np.pi / 8
        line((m + 4.6 * np.cos(f), m + 4.6 * np.sin(f)), (m + 12 * np.cos(f), m + 12 * np.sin(f)))
        line((m + 12 * np.cos(e), m + 12 * np.sin(e)), (m + 17.75 * np.cos(e), m + 17.75 * np.sin(e)))
        seed("ruby" if k % 2 else "rose", (m + 8.4 * np.cos(e), m + 8.4 * np.sin(e)))
        seed("royal", (m + 15 * np.cos(f), m + 15 * np.sin(f)))
    seed("leaf", (border + 2, border + 2), (inner - 2, border + 2), (inner - 2, inner - 2))
    bars(border, c, 4, ["milk", "amber"])
    # Between the corner and the first tile: a pair of leaves.
    line((inner, border), (inner, inner))
    q = (inner + c) / 2
    lens(q, inner - 2.0, -np.pi / 2, inner - border - 4, 18, "sage", "leaf")
    line((q, border), (q, border + 2.0))
    line((q, inner - 2.0), (q, inner))
    line((inner, mid), (q - 9, mid))
    line((q + 9, mid), (c, mid))
    seed("plum", (inner + 4, mid - 9), (c - 4, mid - 9))
    seed("sea", (inner + 4, mid + 9), (c - 4, mid + 9))
    # The part under the window's corner.
    line((t, t), (t, half)); line((t, t), (half, t))

    # Each area shut in by lead is one pane.
    upper = np.triu(np.ones((n, n), bool))
    panes, count = ndimage.label(np.where(upper, lead, lead.T) > 0.35)
    names = {}
    for px, py, name in seeds:
        i, j = int(py * SS), int(px * SS)
        if 0 <= i < n and 0 <= j < n:
            names[panes[i, j]] = name
            if i > j:
                names[panes[j, i]] = name
    panes, lead = fold(panes), fold(np.minimum(lead, 99))
    size = lead.shape[0]
    # Fill the pixels under the lead with the nearest pane.
    near = ndimage.distance_transform_edt(panes == 0, return_distances=False, return_indices=True)
    panes = panes[near[0], near[1]]
    table = np.array([[colour(tone) for tone in JEWELS[names.get(i, "sky")]] for i in range(count + 1)])
    dark, bright = table[panes, 0], table[panes, 1]

    # Light through the glass: streaks and swirls inside it, and ripples on its face.
    period = p * SS
    streak = tile_noise(size, period, (22, 6), 51) * 0.6 + tile_noise(size, period, (7, 20), 52) * 0.4
    swirl = tile_noise(size, period, 15, 53)
    along = tile_noise(size, period, 5, 54)
    depth = np.clip(lead - 0.9, 0, None)
    glow = 0.52 + 0.55 * smooth(depth, 0, 5.5)
    light = np.clip(glow * (0.48 + 1.05 * (0.5 * streak + 0.5 * swirl)) + 0.24 * (along - 0.5), 0, 1.15)
    rgb = mix(dark, bright, np.clip(light, 0, 1))
    rgb = mix(rgb, np.ones(3), 0.34 * smooth(light, 0.78, 1.15))
    face = normals(2.2 * swirl + 1.5 * along + 0.8 * streak, 1.0)
    rgb = rgb * (0.88 + 0.26 * lit(face))[..., None] + (0.34 * shine(face, 70))[..., None]

    # The lead, with solder where lines meet.
    x2, y2 = np.meshgrid((np.arange(size) + 0.5) / SS, (np.arange(size) + 0.5) / SS)
    out = np.minimum(np.minimum(x2, size / SS - x2), np.minimum(y2, size / SS - y2))
    came = np.minimum(np.minimum(lead, np.clip(out - 1.0, 0, None)), np.clip(np.abs(out - t + 0.4) - 1.4, 0, None))
    came = np.where(out > t + 1, 0, came)
    # Flat along the top, like real lead strips.
    h = 1.05 * np.sqrt(np.clip(1 - (np.clip(came - 0.5, 0, None) / 0.5) ** 2, 0, 1))
    blobs = np.zeros((n, n))
    for ex, ey in np.unique(np.round(np.array(ends) * 2) / 2, axis=0):
        # On a join, solder only where every tile has it, so that any tile can follow any other.
        on_join = min(abs(ex - k) for k in (c, c + p, c + 2 * p)) < 3
        if ex >= ey - 0.1 and 0 < ey < t and (not on_join or min(abs(ey - border), abs(ey - inner)) < 0.6):
            q = np.hypot(x - ex, y - ey) / 1.75
            blobs = np.maximum(blobs, 1.5 * np.clip(1 - q ** 2, 0, 1) ** 0.6)
    h = ndimage.gaussian_filter(np.maximum(h, fold(blobs)), 0.13 * SS)
    cover = smooth(h, 0.10, 0.42)
    rough = tile_noise(size, period, 1.6, 55)
    metal = normals(h + 0.12 * rough, 1.1)
    tone = 0.10 + 0.42 * lit(metal) + 0.55 * shine(metal, 22) + 0.10 * (rough - 0.5)
    lead_rgb = ramp(np.clip(tone, 0, 1), [(0, "#0E1013"), (0.35, "#34383F"), (0.65, "#737A84"), (1, "#E3E8EE")])
    shade = ndimage.gaussian_filter(ndimage.shift(cover, (0.9 * SS, 0.6 * SS), order=1, mode="nearest"), 0.7 * SS)
    rgb = mix(rgb * (1 - 0.32 * shade)[..., None], lead_rgb, cover)
    alpha = np.where(out > t, 1, 0.86 + 0.14 * cover)
    alpha = alpha * np.clip(out * SS * 0.5 + 0.2, 0, 1)
    cut("stained-glass", "Stained Glass", "Classic", np.clip(rgb, 0, 1), alpha, t, c, [p] * 4, {"color": "#3A3F47", "width": 2})


FRAMES = {"gilded": gilded, "lace": lace, "deco": deco, "porcelain": porcelain, "stained-glass": stained_glass}
