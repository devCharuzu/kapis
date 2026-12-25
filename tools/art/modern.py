"""Modern: Mercury, Denim, Neon, Glass, Aura and Blocks."""
import numpy as np
from scipy import ndimage

from .kit import *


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


# --- Neon: two glass tubes and a soft spill of light ----------------------------------------

def add_dark(name, rgb, alpha, thickness, corner, tiles):
    """Adds dark-mode pictures to a pack that `cut` has just written."""
    pack = OUT / name
    whole = Image.fromarray(shrink(rgb, alpha), "RGBA")
    size, t, c = whole.width, round(thickness * 2), round(corner * 2)
    boxes = {"top-left": (0, 0, c, c), "top-right": (size - c, 0, size, c),
             "bottom-right": (size - c, size - c, size, size), "bottom-left": (0, size - c, c, size)}
    at = c
    for i, length in enumerate(tiles):
        end = at + round(length * 2)
        boxes.update({f"top-{i + 1}": (at, 0, end, t), f"bottom-{i + 1}": (at, size - t, end, size),
                      f"left-{i + 1}": (0, at, t, end), f"right-{i + 1}": (size - t, at, size, end)})
        at = end
    for file, box in boxes.items():
        whole.crop(box).save(pack / f"dark-{file}.png", optimize=True)
    data = json.loads((pack / "frame.json").read_text())
    data["dark"] = {"corners": [f"dark-{x}.png" for x in CORNERS],
                    "edges": {side: [f"dark-{side}-{i + 1}.png" for i in range(len(tiles))] for side in SIDES}}
    (pack / "frame.json").write_text(json.dumps(data, indent=2) + "\n")


def over(rgb, alpha, top, cover):
    """Lays one picture over another, where both can be see-through."""
    out = cover + alpha * (1 - cover)
    mixed = (top * cover[..., None] + rgb * (alpha * (1 - cover))[..., None]) / np.maximum(out, 1e-6)[..., None]
    return mixed, out


def neon():
    t, c, tiles = 50, 88, [46, 46, 46, 46]
    size = 2 * c + sum(tiles)
    axis = (np.arange(size * SS) + 0.5) / SS
    x, y = np.meshgrid(axis, axis)
    mx, my = np.minimum(x, size - x), np.minimum(y, size - y)
    across = my < mx
    depth, along = np.where(across, my, mx), np.where(across, x, y) - c

    # The outer tube turns inwards at each corner, and a small ring hangs in the space it leaves.
    far, near, notch = 13.0, 33.0, 17.0
    corner = np.hypot(mx - far, my - far)
    arc = np.where((mx > far - 1) & (my > far - 1), np.abs(corner - notch), 99)
    line = np.where(np.maximum(mx, my) > far + notch, np.abs(depth - far), 99)
    end = np.hypot(np.maximum(mx, my) - far - notch, depth - far)
    pink = np.minimum(np.minimum(line, end), arc)
    r = 20.0
    qx, qy = np.clip(near + r - mx, 0, None), np.clip(near + r - my, 0, None)
    blue = np.where((qx > 0) & (qy > 0), np.abs(r - np.hypot(qx, qy)), np.abs(depth - near))
    ring = np.abs(np.hypot(mx - far + 1, my - far + 1) - 5.2)

    # In the last tile the outer tube ends and starts again, with a dark cap on each end.
    middle = tiles[0] * 3.5
    s = along - middle
    gap = np.hypot(np.clip(5 - np.abs(s), 0, None), depth - far)
    on_side = (along > 0) & (along < sum(tiles))
    pink = np.where(on_side & (np.abs(s) < 5), np.maximum(pink, gap), pink)

    tubes = [(pink, 2.9, "#FF2E7E", "#FFE3EE", "#C4004F"), (blue, 2.9, "#12C8FF", "#E4FBFF", "#0077B8"),
             (ring, 1.9, "#FFB21E", "#FFF6D8", "#D07A00")]

    def scene(dark):
        rgb, alpha = np.zeros((*x.shape, 3)), np.zeros(x.shape)
        # Light first. It fades out before the frame ends, so no edge shows.
        fade = smooth(depth, 0, 10)
        total, weight = np.zeros((*x.shape, 3)), np.zeros(x.shape)
        clear = np.ones(x.shape)
        for d, radius, main, _, _ in tubes:
            past = np.clip(d - radius, 0, None)
            small = 0.6 if radius < 2.5 else 1.0
            glow = small * ((0.62 if dark else 0.40) * np.exp(-past / 2.6) + (0.42 if dark else 0.24) * np.exp(-(past / 11) ** 2 * 1.2))
            total += colour(main) * glow[..., None]
            weight += glow
            clear *= 1 - np.clip(glow, 0, 0.95)
        rgb, alpha = total / np.maximum(weight, 1e-6)[..., None], (1 - clear) * fade

        # Clips hold both tubes, in the second tile. They sit behind the glass.
        s2 = along - tiles[0] * 1.5
        clip = np.maximum(np.abs(s2) - 2.6, np.abs(depth - (far + near) / 2) - (near - far) / 2)
        cover = np.clip(0.5 - clip * 3, 0, 1) * on_side
        metal = ramp(0.5 + 0.5 * np.cos((s2 + 0.9) * 1.0), [(0, "#4A4F5C"), (0.6, "#8D94A3"), (1, "#E8ECF3")])
        rgb, alpha = over(rgb, alpha, metal, cover)

        for d, radius, main, hot, deep in tubes:
            q = d / radius
            body = mix(np.broadcast_to(colour(main), rgb.shape), colour(hot), np.exp(-(q / 0.52) ** 4))
            body = mix(body, colour(deep), smooth(q, 0.72, 1.02) * (0.35 if dark else 0.75))
            rgb, alpha = over(rgb, alpha, body, np.clip((radius - d) * 3 + 0.5, 0, 1))
        # Bands of the clips, over the glass, and the dark caps at the break.
        for centre in (far, near):
            band = np.maximum(np.abs(s2) - 3.0, np.abs(depth - centre) - 4.0)
            round_ = np.hypot(np.clip(np.abs(s2) - 1.8, 0, None), np.clip(np.abs(depth - centre) - 2.8, 0, None)) - 1.2
            band = np.where(band > -1.2, round_, band)
            shade = ramp(np.clip(0.55 - (depth - centre) / 8, 0, 1), [(0, "#3D424F"), (0.5, "#9AA1B0"), (1, "#FFFFFF")])
            rgb, alpha = over(rgb, alpha, shade, np.clip(0.5 - band * 3, 0, 1) * on_side)
        cap = np.maximum(np.abs(np.abs(s) - 6.6) - 4.4, np.abs(depth - far) - 3.5)
        cap = np.where(cap > -1.2, np.hypot(np.clip(np.abs(np.abs(s) - 6.6) - 3.2, 0, None), np.clip(np.abs(depth - far) - 2.3, 0, None)) - 1.2, cap)
        shade = ramp(np.clip(0.42 - (depth - far) / 9, 0, 1), [(0, "#171921"), (0.55, "#3B3F4C"), (0.8, "#8A90A0"), (1, "#C9CED9")])
        rgb, alpha = over(rgb, alpha, shade, np.clip(0.5 - cap * 3, 0, 1) * on_side)
        return rgb, alpha

    cut("neon", "Neon", "Modern", *scene(False), t, c, tiles)
    add_dark("neon", *scene(True), t, c, tiles)


# --- Glass: one thick, clear, bevelled slab -----------------------------------------------------

def glass():
    t, c, tiles = 40, 80, [40]
    size = 2 * c + sum(tiles)
    axis = (np.arange(size * SS) + 0.5) / SS
    x, y = np.meshgrid(axis, axis)
    half = size / 2

    def inside(inset, r):
        """Points in from a rounded square, and which way is out."""
        qx, qy = np.abs(x - half) - (half - inset - r), np.abs(y - half) - (half - inset - r)
        d = r - np.hypot(np.clip(qx, 0, None), np.clip(qy, 0, None)) - np.minimum(np.maximum(qx, qy), 0)
        ox = np.where((qx > 0) & (qy > 0), qx, np.where(qx > qy, 1.0, 0.0)) * np.sign(x - half)
        oy = np.where((qx > 0) & (qy > 0), qy, np.where(qx > qy, 0.0, 1.0)) * np.sign(y - half)
        length = np.maximum(np.hypot(ox, oy), 1e-6)
        return d, ox / length, oy / length

    d, ox, oy = inside(0, 38)
    e, wx, wy = inside(t, 19)
    e = -e  # points out from the window
    facing = -(ox * 0.5 + oy * 0.866)   # 1 where the rounded edge looks at the light, -1 where it looks away
    both = np.abs(facing) ** 1.5         # glass is bright on the near side, and again where the light leaves
    # Two corners catch the light. The gleam is gone before the corner piece ends, so sides stay even.
    gleam = np.exp(-((x + y) / 62) ** 4) + 0.8 * np.exp(-((2 * size - x - y) / 62) ** 4)

    line = lambda v, at, w: np.exp(-((v - at) / w) ** 2)
    rgb = np.broadcast_to(colour("#E2F1F8"), (*x.shape, 3)).copy()
    alpha = np.full(x.shape, 0.15)
    white, slate, aqua = colour("#FFFFFF"), colour("#1F4B63"), colour("#6CCBE8")

    def lay(top, cover):
        nonlocal rgb, alpha
        rgb, alpha = over(rgb, alpha, np.broadcast_to(top, rgb.shape), np.clip(cover, 0, 1))

    # The edge is a lens: it gathers colour, then light, towards the outside.
    lay(aqua, 0.26 * line(d, 6.0, 6.0) + 0.10 * np.exp(-e / 7))
    lay(slate, 0.34 * np.exp(-d / 5.5) * np.clip(-facing, 0, 1) + 0.16 * np.exp(-e / 2.4))
    lay(white, np.exp(-d / 4.6) * (0.22 + 0.42 * np.clip(facing, 0, 1)) + 0.30 * gleam * np.exp(-((d - 5) / 7) ** 2))
    # It also splits light a little, most of all where it gleams.
    split = 0.16 + 0.16 * both + 0.5 * gleam
    lay(colour("#FF86B0"), split * line(d, 12.6, 1.1))
    lay(colour("#FFD98A"), split * 0.8 * line(d, 14.6, 1.0))
    lay(colour("#5FE3FF"), split * line(d, 10.4, 1.2))
    # Two fine lines: one inside the lens, and the bright rim itself with a thin shadow behind it.
    lay(white, (0.16 + 0.44 * both + 0.35 * gleam) * line(d, 8.6, 0.55))
    lay(slate, 0.34 * line(d, 0.2, 0.55))
    lay(white, (0.50 + 0.38 * both + 0.3 * gleam) * line(d, 1.3, 0.62))
    lay(white, (0.40 + 0.25 * both) * line(e, 3.4, 0.5))
    alpha = alpha * np.clip(d * 3 + 0.3, 0, 1)
    cut("glass", "Glass", "Modern", rgb, alpha, t, c, tiles)


# --- Aura: a slow ring of colour that melts into the desktop -------------------------------------

def oklab(rgb):
    c = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    lms = np.cbrt(c @ np.array([[0.4122214708, 0.2119034982, 0.0883024619], [0.5363325363, 0.6806995451, 0.2817188376],
                                [0.0514459929, 0.1073969566, 0.6299787005]]))
    return lms @ np.array([[0.2104542553, 1.9779984951, 0.0259040371], [0.7936177850, -2.4285922050, 0.7827717662],
                           [-0.0040720468, 0.4505937099, -0.8086757660]])


def from_oklab(lab):
    lms = (lab @ np.array([[1, 1, 1], [0.3963377774, -0.1055613458, -0.0894841775], [0.2158037573, -0.0638541728, -1.2914855480]])) ** 3
    c = lms @ np.array([[4.0767416621, -1.2684380046, -0.0041960863], [-3.3077115913, 2.6097574011, -0.7034186147],
                        [0.2309699292, -0.3413193965, 1.7076147010]])
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def aura():
    t, c, length = 56, 96, 128
    p = pack_dir("aura")
    # Colours in order, clockwise from the middle of the top left corner. Each side holds a quarter of the ring.
    ring = ["#FF7E9D", "#F27BD0", "#A986FF", "#6E9BFF", "#4FC3F7", "#5FDDC0", "#FFD36B", "#FF9F6E"]
    stops = oklab(np.array([colour(v) for v in ring]))
    # How far the light reaches at each of the same places, so the ring breathes a little.
    reach = np.array([1.0, 0.86, 0.98, 0.84, 1.0, 0.86, 0.97, 0.85])

    def around(u, values):
        """A smooth closed curve through the values. u goes from 0 to 1, once around."""
        n = len(values)
        v = (u % 1) * n
        i = np.floor(v).astype(int)
        f = (v - i).reshape(v.shape + (1,) * (values.ndim - 1))
        a, b, d, e = (values[(i + k) % n] for k in (-1, 0, 1, 2))
        return (a * (1 - f) ** 3 + b * (3 * f ** 3 - 6 * f ** 2 + 4)
                + d * (-3 * f ** 3 + 3 * f ** 2 + 3 * f + 1) + e * f ** 3) / 6

    share = 0.055  # how much of the ring one corner takes
    rng = np.random.default_rng(5)

    def paint(u, s):
        """u is the place around the ring, s is points out from the window."""
        far = around(u, reach) * t
        v = np.clip(s / far, 0, 1)
        alpha = 0.96 * (1 - smooth(v, 0, 1)) ** 1.25
        lab = around(u + 0.05 * v, stops)
        # Brightest right beside the window.
        lab = lab + np.array([1.0, 0, 0]) * (0.05 * np.exp(-(np.clip(s, 0, None) / 7) ** 1.5) + 0.07 * v)[..., None]
        out = np.dstack([from_oklab(lab), alpha]) * 255
        noise = rng.random(out.shape) - rng.random(out.shape)
        out = np.where(out > 0.4, out + noise * 0.5, 0)
        return np.uint8(np.clip(np.round(out), 0, 255))

    def save(name, picture):
        Image.fromarray(picture, "RGBA").save(p / name, optimize=True)

    axis = (np.arange(c * 2) + 0.5) / 2
    x, y = np.meshgrid(axis, axis)
    r = 20.0
    centre = t + r
    for i, corner in enumerate(CORNERS):
        dx, dy = centre - x, centre - y
        s = np.where((dx > 0) & (dy > 0), np.hypot(np.clip(dx, 0, None), np.clip(dy, 0, None)) - r, np.maximum(dx, dy) - r)
        # Runs evenly from the end of one side to the start of the next.
        turn = np.arctan2(np.clip(c - y, 0, None) + 1e-9, np.clip(c - x, 0, None) + 1e-9) / (np.pi / 2)
        u = (turn - 0.5) * share if corner in ("top-left", "bottom-right") else (0.5 - turn) * share
        flip = {"top-left": lambda a: a, "top-right": lambda a: a[:, ::-1], "bottom-right": lambda a: a[::-1, ::-1],
                "bottom-left": lambda a: a[::-1]}[corner]
        save(f"{corner}.png", flip(paint(i / 4 + u, s)))
    along = (np.arange(length * 2) + 0.5) / (length * 2)
    out = (np.arange(t * 2) + 0.5) / 2
    for i, side in enumerate(("top", "right", "bottom", "left")):
        u, s = np.meshgrid(i / 4 + share / 2 + along * (0.25 - share), t - out)
        picture = paint(u, s)
        save(f"{side}.png", {"top": lambda a: a, "right": lambda a: np.swapaxes(a[::-1], 0, 1),
                             "bottom": lambda a: a[::-1, ::-1], "left": lambda a: np.swapaxes(a, 0, 1)[::-1]}[side](picture))
    manifest(p, name="Aura", category="Modern", style="smooth", thickness=t, corners=[f"{v}.png" for v in CORNERS],
             edges={v: f"{v}.png" for v in SIDES}, edgeFit="stretch", overlays=[], dark=None)


# --- Blocks: flat shapes on a square grid --------------------------------------------------------

def blocks():
    p, t = pack_dir("blocks"), 40
    ink, paper, coral, lilac, lime = "#1B1C30", "#F7F4EC", "#FF5B4A", "#B7A3FF", "#D8F05C"
    box = lambda c: f'<rect width="40" height="40" fill="{c}"/>'
    pie = lambda x, y, r, c: f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'
    tiles = {
        "quarter": box(coral) + pie(0, 40, 40, ink),
        "rings": box(paper) + pie(40, 40, 40, ink) + pie(40, 40, 30, paper) + pie(40, 40, 20, ink) + pie(40, 40, 10, paper),
        "halves": box(lilac) + f'<path d="M0 0H40A20 20 0 0 1 0 0ZM0 20H40A20 20 0 0 1 0 20Z" fill="{ink}"/>',
        "dots": box(ink) + "".join(pie(x, y, 3.6, lime) for x in (8, 20, 32) for y in (8, 20, 32)),
        "leaf": box(lime) + f'<path d="M0 0A40 40 0 0 1 40 40A40 40 0 0 1 0 0Z" fill="{ink}"/>',
        "stripes": box(coral) + "".join(f'<rect x="{x}" width="5" height="40" fill="{paper}"/>' for x in (5, 15, 25, 35)),
        "moon": box(ink) + pie(20, 20, 15, paper) + pie(26, 20, 11, ink),
        "corners": box(lilac) + f'<path d="M0 0H20V20H0ZM20 20H40V40H20Z" fill="{coral}"/>',
        "sun": box(paper) + pie(20, 20, 13, coral),
        "slope": box(ink) + f'<path d="M0 40L40 0V40Z" fill="{lilac}"/>',
        "petals": box(lime) + "".join(f'<path d="M20 20A20 20 0 0 1 {a} {b}A20 20 0 0 1 20 20Z" fill="{coral}"/>' for a, b in ((0, 0), (40, 0), (40, 40), (0, 40))),
        "bars": box(paper) + "".join(f'<rect y="{y}" width="40" height="5" fill="{ink}"/>' for y in (5, 15, 25, 35)),
    }
    tiles = {name: f'<svg width="40" height="40" viewBox="0 0 40 40">{body}</svg>' for name, body in tiles.items()}
    for name, body in tiles.items():
        svg(p / f"{name}.png", 40, 40, body)
    # These four appear only next to the corners, so no shape ever sits beside its twin.
    tiles = {
        "arch": box(coral) + f'<path d="M5 40V20A15 15 0 0 1 35 20V40Z" fill="{paper}"/><path d="M14 40V21A6 6 0 0 1 26 21V40Z" fill="{ink}"/>',
        "eye": box(paper) + pie(20, 20, 15, ink) + pie(20, 20, 6, lilac),
        "steps": box(paper) + f'<path d="M0 40V30H10V20H20V10H30V0H40V40Z" fill="{lilac}"/>',
        "plus": box(ink) + f'<path d="M14 5H26V14H35V26H26V35H14V26H5V14H14Z" fill="{lime}"/>',
    }
    # A quarter circle rounds each outside corner. Its two neighbours are part of the picture.
    sets = [(lime, ink, coral, "arch", "eye", lilac), (coral, paper, ink, "steps", "plus", lime),
            (lilac, lime, ink, "eye", "arch", ink), (coral, lime, ink, "plus", "steps", lilac)]
    for corner, (a, b, d, beside, below, under) in zip(CORNERS, sets):
        right, bottom = "right" in corner, "bottom" in corner
        ox, oy = 40 if right else 0, 40 if bottom else 0
        centre = 'cx="40" cy="40"'
        svg(p / f"{corner}.png", 80, 80,
            f'<clipPath id="q"><rect x="{ox}" y="{oy}" width="40" height="40"/></clipPath>'
            f'<rect x="{40 - ox}" y="{40 - oy}" width="40" height="40" fill="{under}"/>'
            f'<g clip-path="url(#q)"><circle {centre} r="40" fill="{a}"/><circle {centre} r="27" fill="{b}"/><circle {centre} r="14" fill="{d}"/></g>'
            f'<g transform="translate({40 - ox} {oy})">{tiles[beside]}</g><g transform="translate({ox} {40 - oy})">{tiles[below]}</g>')
    # In these orders, no two neighbours meet in the same colour.
    order = {"top": ["halves", "stripes", "corners", "slope", "quarter", "sun", "petals", "moon", "rings", "leaf", "dots"],
             "right": ["quarter", "bars", "petals", "slope", "halves", "sun", "moon", "rings", "corners", "leaf", "dots"],
             "bottom": ["stripes", "corners", "moon", "halves", "petals", "slope", "sun", "quarter", "dots", "leaf", "rings"],
             "left": ["dots", "bars", "corners", "moon", "sun", "quarter", "leaf", "slope", "rings", "petals", "halves"]}
    manifest(p, name="Blocks", category="Modern", style="smooth", thickness=t, corners=[f"{v}.png" for v in CORNERS],
             edges={side: [f"{n}.png" for n in names] for side, names in order.items()}, edgeFit="repeat", overlays=[], dark=None)


FRAMES = {"mercury": mercury, "denim": denim, "neon": neon, "glass": glass, "aura": aura, "blocks": blocks}
