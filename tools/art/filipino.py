"""Filipino: Banig, Bintana, Jeepney, Parol and Inabel."""
import numpy as np
from scipy import ndimage

from .kit import *


def banig():
    p, t, size = pack_dir("banig"), 40, 80
    cream = "#FFF1D6"
    colours = [("#C81F63", "#FFC52E"), ("#FFC52E", "#C81F63"),
               ("#14865A", cream), ("#5A2A86", "#FFC52E")]

    def diamond(x, y, c):
        outer, inner = colours[c % 4]
        return (f'<path d="M{x+20} {y}L{x+40} {y+20}L{x+20} {y+40}L{x} {y+20}Z" fill="{outer}"/>'
                f'<path d="M{x+20} {y+11.6}L{x+28.4} {y+20}L{x+20} {y+28.4}L{x+11.6} {y+20}Z" fill="{inner}"/>')

    tiles = []
    for i in range(4):
        tiles.append(f"diamond-{i+1}.png")
        svg(p / tiles[-1], 40, 40, f'<rect width="40" height="40" fill="{cream}"/>' + diamond(0, 0, i))
    for n, corner in enumerate(CORNERS):
        art = (f'<clipPath id="c"><path d="M26 0H80V80H0V26A26 26 0 0 1 26 0Z"/></clipPath>'
               f'<g transform="{corner_transform(corner, size)}"><g clip-path="url(#c)">'
               f'<rect width="80" height="80" fill="{cream}"/>'
               + diamond(0, 0, n) + diamond(40, 0, 3 if n in (0, 3) else 0)
               + diamond(0, 40, 3 if n in (0, 1) else 0) + '</g></g>')
        svg(p / f"{corner}.png", size, size, art)
    manifest(p, name="Banig", category="Filipino", style="smooth", thickness=t,
             corners=[f"{c}.png" for c in CORNERS],
             edges={s: tiles for s in SIDES}, edgeFit="repeat",
             lining={"color": "#5A2A86", "width": 4}, overlays=[], dark=None)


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


# --- A stack of painted things -------------------------------------------------------------------

def polish(n, dark=0.05):
    """Polished steel under an open sky."""
    look = np.clip(-n[1] * 0.84 - n[0] * 0.5, -1, 1)
    tone = np.interp(look, [-1, -0.75, -0.5, -0.28, -0.08, 0.1, 0.26, 0.36, 0.5, 0.7, 0.88, 1],
                     [0.34, 0.16, dark, 0.34, 0.62, 0.8, 0.62, 0.36, 0.86, 1.0, 0.8, 0.7])
    return np.clip(tone + 0.4 * shine(n, 80), 0, 1)


STEEL = [(0, "#12161C"), (0.25, "#49525E"), (0.55, "#9BA5B0"), (0.8, "#DCE2E8"), (1, "#FFFFFF")]


# --- Jeepney: painted panels in polished steel trim ----------------------------------------------

def jeepney():
    t, c, p = 54, 94, 64
    half = c + p
    q = Stack(half)  # the top left quarter; `fold` makes the rest
    x, y = np.maximum(q.x, q.y), np.minimum(q.x, q.y)  # along the side, and in from the outer edge
    s, d = x - c, y
    red, blue, green = colour("#D3202E"), colour("#1546A8"), colour("#0E9A57")
    yellow, white, ink, orange = colour("#FFCB1F"), colour("#FFF8E6"), colour("#2A0E14"), colour("#F58A1C")
    edge = lambda v: smooth(v, -0.12, 0.12)

    # Two colours, parted by a ribbon that waves once in each tile.
    turn = 2 * np.pi / p
    wave = 27 + 7.4 * np.cos(s * turn)
    v = (d - wave) / np.sqrt(1 + (7.4 * turn * np.sin(s * turn)) ** 2)
    paint = np.broadcast_to(red, (*q.x.shape, 3)).copy()
    bands = [(-8.4, ink), (-7.8, white), (-6.5, yellow), (-2.0, ink), (-1.4, orange), (1.2, ink), (1.8, green),
             (5.4, white), (6.7, ink), (7.3, blue)]
    for start, tint in bands:
        paint = mix(paint, tint, edge(v - start))

    def brush(ax, ay, angle, length, width, bend, tint, line=True):
        """One loaded brush stroke: round where it starts, thin where it lifts."""
        nonlocal paint
        dx, dy = s - ax, d - ay
        u = dx * np.cos(angle) + dy * np.sin(angle)
        w = -dx * np.sin(angle) + dy * np.cos(angle) - bend * (u / length) ** 2
        k = np.clip(u / length, 0, 1)
        wide = width / 2 * np.sin(np.pi * (0.06 + 0.94 * k) ** 0.62) ** 0.9
        far = np.minimum(np.minimum(wide - np.abs(w), u), length - u)
        if line:
            paint = mix(paint, ink, edge(far + 0.65))
        paint = mix(paint, tint, edge(far))

    # A shell-shaped fan where the red is widest. It straddles each join, so both halves match.
    fold_s = np.abs((s + p / 2) % p - p / 2)
    a = np.arctan2(d - 7.0, fold_s)
    r = np.hypot(fold_s, d - 7.0)
    scallop = 11.6 + 0.9 * np.abs(np.cos(a * 4.5))
    fan = mix(np.broadcast_to(yellow, paint.shape), white, edge(np.cos(a * 9) * r * 0.35))
    paint = mix(paint, ink, edge(scallop + 0.7 - r))
    paint = mix(paint, fan, edge(scallop - r))
    paint = mix(paint, ink, edge(5.0 - r))
    paint = mix(paint, green, edge(4.3 - r))
    # Brush strokes that open like a flower where the blue is widest.
    for angle, length, wide, bend, tint in (
            (-0.16, 23, 5.0, -3.6, yellow), (np.pi + 0.16, 23, 5.0, 3.6, yellow),
            (-0.60, 16.5, 4.8, -2.4, white), (np.pi + 0.60, 16.5, 4.8, 2.4, white),
            (-1.08, 13.5, 4.8, -1.0, orange), (np.pi + 1.08, 13.5, 4.8, 1.0, orange), (-np.pi / 2, 12.5, 5.2, 0, yellow)):
        brush(p / 2, 48, angle, length, wide, bend, tint)
    for at in (p / 2 - 21.5, p / 2 + 21.5):
        spot = np.hypot(s - at, d - 41.2)
        paint = mix(paint, white, edge(1.3 - spot))

    # The corner is a sunburst around a lamp.
    m = 27.0
    dx, dy = q.x - m, q.y - m
    away, around = np.hypot(dx, dy), np.arctan2(dy, dx)
    ray = np.cos(around * 12)
    burst = mix(np.broadcast_to(red, paint.shape), yellow, edge(ray * away * 0.09))
    burst = mix(burst, white, edge(0.55 - np.abs(ray) * away * 0.09))
    reach = 33.5
    paint = mix(paint, ink, edge(reach + 2.4 - away))
    paint = mix(paint, white, edge(reach + 1.6 - away))
    paint = mix(paint, blue, edge(reach + 0.2 - away))
    paint = mix(paint, burst, edge(reach - 2.4 - away))

    # The panel swells gently, and paint sits proud of it.
    panel = np.clip(1 - ((np.minimum(d, 27 + (d - 27)) - 27) / 21) ** 2, 0, 1)
    ridge = ndimage.gaussian_filter(paint.mean(-1), 0.35 * SS)
    everywhere = np.s_[:, :]
    q.put(everywhere, np.ones_like(d), paint, 2.6 * np.sqrt(panel) + 0.28 * ridge, gloss=0.75)

    steel = np.zeros_like(d)
    # Two steel rails. The inner one turns its corner on a curve, like the window does.
    curve = 20.0
    ix, iy = np.clip(t + curve - q.x, 0, None), np.clip(t + curve - q.y, 0, None)
    inner = np.where((q.x < t + curve) & (q.y < t + curve), np.hypot(ix, iy) - curve, t - d)
    rail_in, rail_out = inner, d
    for rail, wide in ((rail_out, 8.4), (rail_in, 8.0)):
        on = edge(wide - rail)
        k = np.clip((rail - wide / 2) / (wide / 2), -1, 1)
        profile = 1.2 + 4.0 * np.sqrt(np.clip(1 - k ** 2, 0, 1)) - 0.5 * np.exp(-((np.abs(k) - 0.62) / 0.09) ** 2)
        q.rgb *= (1 - 0.5 * np.exp(-(np.clip(rail - wide, 0, None) / 1.5) ** 2) * (1 - on))[..., None]
        q.put(everywhere, on, colour("#C4CBD2"), np.where(rail < 0, 1.2, profile), gloss=1.0)
        steel = np.maximum(steel, on)

    def rivet(rx, ry, rr=1.75):
        for ax, ay in ((rx, ry), (ry, rx)):
            b = q.box(ax, ay, rr + 1)
            z = np.hypot(q.x[b] - ax, q.y[b] - ay)
            q.h[b] = np.where(z < rr, 5.0 + 1.7 * np.sqrt(np.clip(1 - (z / rr) ** 2, 0, 1)),
                              q.h[b] - 0.7 * np.exp(-((z - rr) / 0.4) ** 2))

    step = p / 5
    for i in range(-5, 5):
        rivet(c + (i + 0.5) * step, 4.2)
    for i in range(-2, 5):
        rivet(c + (i + 0.5) * step, t - 4.0, 1.5)

    # Lamps: a large amber one on the corner, and a small red one in each tile.
    def lamp(lx, ly, rr, tints, flutes):
        nonlocal steel
        b = q.box(lx, ly, rr + 6)
        dx, dy = q.x[b] - lx, q.y[b] - ly
        z, around = np.hypot(dx, dy), np.arctan2(dy, dx)
        q.rgb[b] *= (1 - 0.62 * np.exp(-(np.clip(np.hypot(dx - 0.8, dy - 1.4) - rr, 0, None) / 2) ** 2))[..., None]
        lens = rr * 0.76
        rim = (z - (rr + lens) / 2) / ((rr - lens) / 2)
        q.put(b, edge(rr - z), colour("#C4CBD2"), 4.6 + rr * 0.24 * np.sqrt(np.clip(1 - rim ** 2, 0, 1)), 1.0)
        steel[b] = np.maximum(steel[b], edge(rr - z)) * (1 - edge(lens - z))
        glass = ramp(np.clip(z / lens + 0.06 * np.cos(around * flutes) * (z / lens), 0, 1), tints)
        dome = 4.4 + rr * 0.26 * np.sqrt(np.clip(1 - (z / lens) ** 2, 0, 1)) + 0.16 * np.cos(around * flutes) * smooth(z / lens, 0.2, 0.6) \
            + 0.22 * np.cos(z * 2 * np.pi / (lens / 3.5))
        q.put(b, edge(lens - z), glass, dome, 1.0, 0.8)

    lamp(m, m, 19.0, [(0, "#FFF6CF"), (0.3, "#FFD257"), (0.68, "#FF9A17"), (1, "#C4530A")], 28)
    for ax, ay in ((c + p / 2, 9.4), (9.4, c + p / 2)):
        lamp(ax, ay, 6.2, [(0, "#FFD0BE"), (0.35, "#FF5A3D"), (0.8, "#D4131F"), (1, "#7E0914")], 12)

    h = ndimage.gaussian_filter(fold(q.h), 0.16 * SS)
    rgb, steel, glow, gloss = fold(q.rgb), fold(steel), fold(q.glow), fold(q.gloss)
    n = normals(h, 1.0)
    enamel = rgb * (0.50 + 0.66 * lit(n))[..., None] + (0.5 * shine(n, 60) * gloss)[..., None]
    enamel = mix(enamel, rgb + 0.55 * shine(n, 45)[..., None], glow)
    metal = ramp(polish(normals(h, 1.25)), STEEL)
    out = mix(enamel, metal, steel)
    out *= (1 - 0.45 * smooth(crevices(h, 0.8, 2), 0.1, 2.0))[..., None]
    size = out.shape[0]
    e = np.minimum(np.arange(size), size - 1 - np.arange(size)) / SS
    ex, ey = np.meshgrid(e, e)
    r = 9.0
    alpha = np.clip((r - np.hypot(np.clip(r - ex, 0, None), np.clip(r - ey, 0, None))) * 4 + 0.5, 0, 1)
    cut("jeepney", "Jeepney", "Filipino", np.clip(out, 0, 1), alpha, t, c, [p, p], {"color": "#4B5561", "width": 1.5})


# --- Inabel: an optical pattern, inspired by handwoven cotton ---------------------------------------

def inabel():
    t, start, p = 58, 13, 40  # the pattern starts 13 points in, and repeats every 40
    c, tiles = start + 2 * p, [p, p]
    size = 2 * c + sum(tiles)
    n = size * SS
    axis = (np.arange(n) + 0.5) / SS
    x, y = np.meshgrid(axis, axis)
    mx, my = np.minimum(x, size - x), np.minimum(y, size - y)
    d, along = np.minimum(mx, my), np.where(my < mx, x, y)
    indigo, cotton, madder, gold = colour("#1F2B5B"), colour("#F4EAD3"), colour("#B4232F"), colour("#E0A526")
    pitch = 1.25  # one thread

    # Squares inside squares, each turned a little further, so flat cloth seems to whirl. Neighbours
    # turn opposite ways and swap colours. A colour changes only from one whole thread to the next.
    def thread(v):
        u = (np.floor((v - start) / pitch) + 0.5) * pitch
        return u % p - p / 2, np.floor(u / p).astype(int)

    (ux, cell_x), (uy, cell_y) = thread(x), thread(y)
    odd = (cell_x + cell_y) % 2 == 1
    ux = np.where(odd, -ux, ux)
    step = np.radians(13)
    shrinks = 1 / (np.cos(step) + np.sin(step))  # each square just touches the one around it
    side, inside = p / 2 - pitch, np.zeros((n, n), int)
    for k in range(9):
        a = k * step
        within = np.maximum(np.abs(ux * np.cos(a) + uy * np.sin(a)), np.abs(uy * np.cos(a) - ux * np.sin(a))) < side
        inside = np.where(within, k, inside)
        side *= shrinks
    dark = (inside % 2 == 0) ^ odd
    cloth = np.where(dark[..., None], indigo, cotton)
    cloth = np.where((inside >= 6)[..., None], madder, cloth)
    cloth = np.where((inside == 8)[..., None], gold, cloth)
    # A red thread around every square, so that any two can sit side by side.
    cloth = np.where((np.maximum(np.abs(ux), np.abs(uy)) > p / 2 - pitch)[..., None], madder, cloth)

    # Bound edges: narrow stripes on both sides of the pattern.
    for a, b, tint in ((10, 13, madder), (11.1, 11.9, gold), (53, 999, madder), (54.4, 55.2, gold)):
        cloth = np.where(((d >= a) & (d < b))[..., None], tint, cloth)

    # Over and under. Every thread has its own shade, as hand-spun cotton does. The shades repeat with
    # the tiles, so that threads carry on from one to the next.
    rng = np.random.default_rng(41)
    turns = round(sum(tiles) / pitch)
    slub_x, slub_y = (ndimage.gaussian_filter1d(rng.normal(size=turns), 0.7, mode="wrap") for _ in range(2))
    i, j = np.floor((x - start) / pitch).astype(int), np.floor((y - start) / pitch).astype(int)
    fx, fy = (x - start) / pitch - i - 0.5, (y - start) / pitch - j - 0.5
    over = (i + j) % 2 == 0
    h = np.where(over, np.cos(np.pi * fx) * (0.72 + 0.28 * np.cos(np.pi * fy)),
                 np.cos(np.pi * fy) * (0.72 + 0.28 * np.cos(np.pi * fx)))
    slub = np.where(over, slub_x[i % turns], slub_y[j % turns])
    drape = np.roll(tile_noise(n, 2 * p * SS, 6 * SS, 42), (start * SS, start * SS), (0, 1))
    h = 0.42 * h + 2.0 * drape + 0.9 * np.exp(-((d - 11.5) / 1.6) ** 2) + 0.9 * np.exp(-((d - 54.8) / 1.8) ** 2)
    cloth = cloth * (1 + 0.10 * slub)[..., None]
    alpha = smooth(d, 9.7, 10.1)

    # The fringe: twisted ends, each tied with a small knot.
    gap = p / 10
    k = np.floor((along - start) / gap).astype(int)
    u = (along - start) - (k + 0.5) * gap
    tip = 0.4 + 1.5 * rng.random(20)[k % 20]
    sway = 0.5 * np.sin(k % 20 * 2.4) * (10 - d) / 10
    wide = 1.25 + 0.35 * np.exp(-((d - 7.6) / 1.1) ** 2) + 0.22 * smooth(d, 4, 0) - 0.25 * np.exp(-((d - 6.0) / 0.6) ** 2)
    w = (u - sway) / wide
    use = (np.abs(w) < 1.12) & (d < 10) & (d > tip - 0.3) & (np.maximum(mx, my) > 12)
    twist = 0.5 + 0.5 * np.sin(2 * np.pi * (d / 2.4 + w * 0.40))
    ch = 1.9 * np.sqrt(np.clip(1 - w ** 2, 0, 1)) + 0.42 * twist + 1.1 * np.exp(-((d - 7.6) / 1.0) ** 2)
    tint = np.where((k % 5 == 2)[..., None], madder, cotton)
    cloth = np.where(use[..., None], tint * (0.80 + 0.22 * twist)[..., None], cloth)
    h = np.where(use, ch, h)
    alpha = np.maximum(alpha, use * smooth(1.12 - np.abs(w), 0, 0.2) * smooth(d - tip, -0.3, 0.3))

    h = ndimage.gaussian_filter(h, 0.10 * SS)
    value = 0.44 + 0.76 * lit(normals(h, 0.85)) - 0.32 * smooth(crevices(h, 0.5, 1.6), 0.05, 0.9)
    cut("inabel", "Inabel", "Filipino", np.clip(cloth * value[..., None], 0, 1), alpha, t, c, tiles,
        {"color": "#7E1722", "width": 1.5})


# --- Parol: star lanterns, lit from inside --------------------------------------------------------

def parol():
    t, c, p = 60, 100, 58
    tiles = [p] * 4
    size = 2 * c + sum(tiles)
    q = Stack(size)
    halo, halo_rgb = np.zeros((q.n, q.n)), np.zeros((q.n, q.n, 3))
    gold, warm = colour("#D9A034"), colour("#FFF7DA")
    red, green, blue, pink = colour("#E5202F"), colour("#0FA45A"), colour("#1E6FE0"), colour("#E0278F")
    yellow, orange, teal = colour("#FFC413"), colour("#FF7D14"), colour("#0FB3B8")
    edge = lambda v, soft=0.14: smooth(v, -soft, soft)

    def lamplight(k, tint):
        """The colour of thin shell with a bulb behind it: nearly white in the middle, deep at the rim."""
        pale = tint + (1 - tint) * 0.62
        return np.where((k < 0.45)[..., None], mix(np.broadcast_to(warm, (*k.shape, 3)), pale, smooth(k, 0.02, 0.45)),
                        mix(np.broadcast_to(pale, (*k.shape, 3)), tint, smooth(k, 0.45, 0.98)))

    def shed(x, y, start, end, tint, strength):
        """Light around a lamp. It fades to nothing before the edge of its tile."""
        b = q.box(x, y, end)
        r = np.hypot(q.x[b] - x, q.y[b] - y)
        w = strength * (1 - smooth(r, start, end)) ** 1.6
        halo_rgb[b] += w[..., None] * (tint * 0.85 + warm * 0.15)
        halo[b] += w

    def tassel(x, y, length, top, bottom):
        b = q.box(x, y + length / 2, length)
        u, v = q.x[b] - x, (q.y[b] - y) / length
        wide = 1.1 + 3.9 * np.clip(v, 0, 1) ** 0.8
        strand = 0.5 + 0.5 * np.cos(u / wide * 5.2 * np.pi)
        end = 1 - 0.09 * (0.5 + 0.5 * np.cos(u / wide * 5.2 * np.pi)) - 0.10 * np.abs(u / wide)
        cover = edge(wide - np.abs(u)) * edge((v + 0.02) * length) * edge((end - v) * length)
        tint = np.where(((v * 4) % 2 < 1)[..., None], top, bottom)
        q.put(b, cover, tint * (0.72 + 0.34 * strand)[..., None], 1.5 * np.sqrt(np.clip(1 - (u / wide) ** 2, 0, 1)) + 0.6 * strand,
              gloss=0.35, glow=0.35)
        q.shade(x, y + 1, 0.4, 0.35, 1.2)

    def lantern(x, y, R, star, ring, frill, tails):
        shed(x, y, R * 0.95, min(R * 1.13 + 9, p / 2), star * 0.5 + ring * 0.5, 0.78)
        for side in (-1, 1):
            if tails[side > 0]:
                tassel(x + side * R * 0.57, y + R * 0.86, tails[side > 0], frill, star)
        b = q.box(x, y, R * 1.25)
        dx, dy = q.x[b] - x, q.y[b] - y
        r, a = np.hypot(dx, dy), np.arctan2(dx, -dy)  # from the top, clockwise
        # A paper frill, folded like a fan.
        folds = np.cos(a * 30)
        rim = R * (1.13 + 0.035 * np.abs(np.cos(a * 10)))
        q.put(b, edge(rim - r), frill * (0.80 + 0.22 * folds)[..., None] + (0.12 * smooth(rim - r, 1.0, 0.2))[..., None],
              1.0 + 0.5 * folds, 0.2, 0.45)
        # The round lantern behind the star, in panes held by gold wire.
        panes = lamplight(np.clip(r / R, 0, 1) * 0.8 + 0.2, ring)
        wire = np.maximum(edge(0.34 - np.abs(np.sin(a * 5)) * r / 5), edge(0.34 - np.abs(r - R * 0.72)))
        q.put(b, edge(R - r), mix(panes, gold * 0.8, 0.8 * wire), 1.6 + 0.3 * wire, 0.5, 0.92)
        # The star: ten flat facets, each meeting its neighbour on a ridge or in a valley.
        tip, notch = R * 0.985, R * 0.44
        sector = (a + np.pi / 5) % (2 * np.pi / 5) - np.pi / 5
        fx, fy = r * np.cos(sector), np.abs(r * np.sin(sector))
        nx, ny = notch * np.cos(np.pi / 5), notch * np.sin(np.pi / 5)
        long = np.hypot(tip - nx, ny)
        e = ((tip - fx) * ny - fy * (tip - nx)) / long       # in from the outline
        run = ((tip - fx) * (tip - nx) + fy * ny) / long     # along the outline from the tip
        on = edge(e)
        facet = np.where(np.sin(sector) > 0, 0.80, 1.10)
        k = np.clip(r / R, 0, 1)
        glass = lamplight(np.clip(0.16 + 1.0 * k ** 0.7, 0, 1), star) * facet[..., None]
        glass = glass * (0.985 + 0.03 * np.sin(e * 5.5))[..., None]  # faint growth lines, as in real shell
        pane = R / 5.2
        lines = np.maximum(edge(0.17 - np.abs((e + pane / 2) % pane - pane / 2), 0.13) * (e > pane * 0.5),
                           edge(0.17 - np.abs((run + pane) % (2 * pane) - pane), 0.13) * (e < pane * 1.02))
        ribs = np.maximum(edge(0.42 - fy), edge(0.36 - np.abs(np.sin(np.abs(sector) - np.pi / 5)) * r) * (r < notch))
        glass = mix(glass, glass * 0.72 + gold * 0.18, 0.75 * lines)
        glass = mix(glass, gold * 1.02, 0.85 * np.maximum(ribs, edge(0.55 - e) * (e > -1)))
        shade = np.exp(-(np.clip(-e - 0.1, 0, None) / 1.0) ** 2) * (e < 0) * (r < R)
        q.rgb[b] *= (1 - 0.42 * shade)[..., None]
        q.put(b, on, glass, 2.6 + 0.42 * e + 0.35 * ribs, 0.9, 0.86)
        # The gold hoop, with a ring of tiny bulbs.
        hoop = R * 0.035 + 0.45
        z = (r - R) / hoop
        q.put(b, edge(1 - np.abs(z), 0.2), gold, 2.4 + 1.5 * np.sqrt(np.clip(1 - z ** 2, 0, 1)), 1.0, 0.1)
        for i in range(10):
            w = 2 * np.pi * (i + 0.5) / 10
            bulb(x + R * np.sin(w), y - R * np.cos(w), 0.55 + R * 0.026, warm, light=0.0)

    def bulb(x, y, r, tint, light=0.55):
        if light:
            shed(x, y, r, r + 6.5, tint, light)
        b = q.box(x, y, r + 1)
        z = np.hypot(q.x[b] - x, q.y[b] - y) / r
        core = mix(np.broadcast_to(tint, (*z.shape, 3)), warm * 1.0, 1 - smooth(z, 0.12, 0.72))
        q.put(b, edge((1 - z) * r), core, 4 + r * 0.7 * np.sqrt(np.clip(1 - z ** 2, 0, 1)), 1.0, 0.95)

    places = {"top": lambda u, d: (u, d), "bottom": lambda u, d: (u, size - d),
              "left": lambda u, d: (d, u), "right": lambda u, d: (size - d, u)}
    mid = 29.5
    looks = [(red, green, yellow), (yellow, pink, teal), (blue, orange, yellow), (pink, teal, orange)]
    lights = (orange, teal, red)
    # A twisted cord runs behind the lanterns, with three bulbs across every join.
    for at in places.values():
        along = np.arange(48, size - 48, 0.35)
        phase = (along - c) / p * 2 * np.pi
        for turn, tint in ((0, "#1C5B34"), (np.pi, "#0F3D24")):
            for u, f in zip(along, phase):
                x, y = at(u, mid - 3.2 * np.cos(f) + 0.75 * np.sin((u - c) / p * 2 * np.pi * 17 + turn))
                b = q.box(x, y, 1.1)
                z = np.hypot(q.x[b] - x, q.y[b] - y) / 0.95
                q.put(b, smooth(1 - z, 0, 0.3), colour(tint), 1.4 * np.sqrt(np.clip(1 - z ** 2, 0, 1)) + 0.5 * np.cos((u - c) / p * 2 * np.pi * 17 + turn),
                      0.5, 0.0)
        for i in range(len(tiles) + 1):
            # The cord between a corner and its first lantern gets two more.
            extra = {0: ((-13, -4.6, red), (-21, 4.0, teal)), len(tiles): ((13, -4.6, red), (21, 4.0, teal))}.get(i, ())
            for du, dd, tint in (*extra, (-4.0, 4.6, lights[0]), (0, -5.4, lights[1]), (4.0, 4.6, lights[2])):
                x, y = at(c + i * p + du, mid - 3 + dd)
                sx, sy = at(c + i * p + du * 0.94, mid - 3 + dd * 0.35)
                b = q.box(sx, sy, 2.2)
                z = np.hypot(q.x[b] - sx, q.y[b] - sy) / 1.5
                q.put(b, smooth(1 - z, 0, 0.25), colour("#17492B"), 2.2 * np.sqrt(np.clip(1 - z ** 2, 0, 1)), 0.5, 0.0)
                bulb(x, y, 2.7, tint)

    for side, at in places.items():
        for i in range(len(tiles)):
            x, y = at(c + (i + 0.5) * p, mid)
            lantern(x, y, 19.0, *looks[i], (11.5, 11.5))
    for right in (0, 1):
        for low in (0, 1):
            x, y = (size - 37 if right else 37), (size - 37 if low else 37)
            tails = (10, 10) if low else (24, 24)
            lantern(x, y, 30.0, yellow, red, green, tails)

    h = ndimage.gaussian_filter(q.h, 0.12 * SS)
    n = normals(h, 0.9)
    paper = q.rgb * (0.46 + 0.72 * lit(n))[..., None]
    rgb = mix(paper, q.rgb * (0.90 + 0.16 * lit(n))[..., None], q.glow) + (0.42 * shine(n, 60) * q.gloss)[..., None]
    around = np.clip(halo, 0, 0.72)
    glow_rgb = halo_rgb / np.maximum(halo, 1e-6)[..., None]
    alpha = q.alpha + around * (1 - q.alpha)
    rgb = (rgb * q.alpha[..., None] + glow_rgb * (around * (1 - q.alpha))[..., None]) / np.maximum(alpha, 1e-6)[..., None]
    cut("parol", "Parol", "Filipino", np.clip(rgb, 0, 1), alpha, t, c, tiles,
        {"color": "#14502E", "width": 3, "stitch": "#FFE08A"})


FRAMES = {"banig": banig, "bintana": bintana, "jeepney": jeepney, "parol": parol, "inabel": inabel}
