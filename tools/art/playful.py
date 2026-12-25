"""Playful: Bloom, Postcard, Nightlight, Picnic and Candy."""
import numpy as np
from PIL import Image
from scipy import ndimage

from .kit import *


def bloom():
    p, cell = pack_dir("bloom"), 10  # 5 points = 10 image pixels
    pal = {"a": "#235F3C", "b": "#4DA866", "c": "#2F7D4F", "d": "#8BD69B", "Y": "#FFD34D"}
    pink = {"R": "#D93A78", "P": "#FF7FAE", "L": "#FFC4D9"}
    purple = {"R": "#6A48D7", "P": "#9C82F5", "L": "#D6CBFF"}
    orange = {"R": "#E0861A", "P": "#FFB648", "L": "#FFE2A6"}

    def paint(grid, x, y, rows):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != ".":
                    grid[(x + i, y + j)] = ch

    def save(name, grid, w, h, colours, flip_x=False, flip_y=False):
        table = {**pal, **colours}
        im = Image.new("RGBA", (w, h))
        for (x, y), ch in grid.items():
            if 0 <= x < w and 0 <= y < h:
                im.putpixel((w - 1 - x if flip_x else x, h - 1 - y if flip_y else y),
                            tuple(bytes.fromhex(table[ch][1:])) + (255,))
        im.resize((w * cell, h * cell), Image.NEAREST).save(p / name, optimize=True)

    flower = ["..RR.RR..", ".RPPRPPR.", "RPPPLPPPR", "RPPLLLPPR", ".RLLYLLR.",
              "RPPLLLPPR", "RPPPLPPPR", ".RPPRPPR.", "..RR.RR.."]
    leaf = ["bb..", "bdb.", ".bdb", "..bb"]
    leaf_flipped = [r[::-1] for r in leaf]
    bud = [".RR.", "RLPR", "RPLR", ".RR."]
    small_leaf = [".bb", "bdb", "bb."]

    corner = {}
    paint(corner, 11, 7, ["cccc", "aaaa"])
    paint(corner, 7, 11, ["ba"] * 4)
    paint(corner, 0, 0, leaf)
    paint(corner, 11, 0, leaf_flipped)
    paint(corner, 0, 11, leaf_flipped)
    paint(corner, 3, 3, flower)
    for name, fx, fy, colours in (("top-left", 0, 0, pink), ("top-right", 1, 0, purple),
                                  ("bottom-right", 1, 1, pink), ("bottom-left", 0, 1, purple)):
        save(f"{name}.png", corner, 15, 15, colours, fx, fy)

    # The vine leaves each tile level, so the app can lengthen the join by a few pixels.
    across, down = {}, {}
    paint(across, 0, 6, ["ccc.......", "aaabb...cc", "...aabbbaa", ".....aaa.."])
    paint(down, 6, 0, ["ca.", "ca.", "ca.", ".ca", ".ca", "..ba", "..ba", "..ba", ".ba", ".ba"])
    edges = {s: [] for s in SIDES}
    kinds = [("vine", None), ("purple", purple), ("vine", None), ("pink", pink), ("vine", None), ("orange", orange)]
    for side in SIDES:
        vertical = side in ("left", "right")
        for kind, colours in kinds:
            name = f"{side}-{kind}.png"
            edges[side].append(name)
            grid = dict(down if vertical else across)
            if colours:
                x, y = (5, 3) if vertical else (2, 5)
                paint(grid, x - 2, y - 2, small_leaf)
                paint(grid, x + 3, y + 3, small_leaf)
                paint(grid, x, y, bud)
            w, h = (11, 10) if vertical else (10, 11)
            save(name, grid, w, h, colours or {}, side == "right", side == "bottom")
    manifest(p, name="Bloom", style="pixel", thickness=55,
             corners=[f"{c}.png" for c in CORNERS], edges=edges, edgeFit="repeat",
             overlays=[], dark=None)


def postcard():
    p, t, size, tile = pack_dir("postcard"), 42, 82, 60
    themes = {"": ("#FFFDF7", "#D7352F", "#1F5FA8", "#C9D3DC"),
              "dark-": ("#22303C", "#E2625B", "#6BA3E0", "#40525F")}

    def stripe(centre, colour, vertical, far, extent):
        """One airmail stripe. `far` puts it on the right or bottom side."""
        a, b = (13, 27) if not far else (extent - 27, extent - 13)
        if vertical:
            return (f'<path d="M{a} {centre-5}L{a} {centre+11}L{b} {centre+5}L{b} {centre-11}Z" fill="{colour}"/>')
        return (f'<path d="M{centre-5} {a}L{centre+11} {a}L{centre+5} {b}L{centre-11} {b}Z" fill="{colour}"/>')

    for prefix, (paper, red, blue, _) in themes.items():
        for side in SIDES:
            w, h = side_size(side, tile, t)
            holes = "".join(f'<circle cx="{i*20}" cy="0" r="6" fill="#000"/>' for i in range(4))
            vertical = side in ("left", "right")
            far = side in ("right", "bottom")
            svg(p / f"{prefix}{side}.png", w, h,
                f'<mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}">'
                f'<rect width="{w}" height="{h}" fill="#fff"/>'
                f'<g transform="{side_transform(side, tile, t)}">{holes}</g></mask>'
                f'<rect width="{w}" height="{h}" fill="{paper}" mask="url(#m)"/>'
                + stripe(15, red, vertical, far, t) + stripe(45, blue, vertical, far, t))
        for corner in CORNERS:
            holes = "".join(f'<circle cx="{i*20.5}" cy="0" r="6" fill="#000"/>'
                            f'<circle cx="0" cy="{i*20.5}" r="6" fill="#000"/>' for i in range(5))
            right, bottom = "right" in corner, "bottom" in corner
            across = [(15, red), (45, blue)] if right else [(37, red), (67, blue)]
            down = [(15, red)] if bottom else [(67, blue)]
            svg(p / f"{prefix}{corner}.png", size, size,
                f'<mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="{size}" height="{size}">'
                f'<rect width="{size}" height="{size}" fill="#fff"/>'
                f'<g transform="{corner_transform(corner, size)}">{holes}</g></mask>'
                f'<rect width="{size}" height="{size}" fill="{paper}" mask="url(#m)"/>'
                + "".join(stripe(c, col, False, bottom, size) for c, col in across)
                + "".join(stripe(c, col, True, right, size) for c, col in down))
    manifest(p, name="Postcard", style="smooth", thickness=t,
             corners=[f"{c}.png" for c in CORNERS],
             edges={s: f"{s}.png" for s in SIDES}, edgeFit="repeat",
             lining={"color": themes[""][3], "width": 1.5}, overlays=[],
             dark={"corners": [f"dark-{c}.png" for c in CORNERS],
                   "edges": {s: f"dark-{s}.png" for s in SIDES},
                   "lining": {"color": themes["dark-"][3], "width": 1.5}})


def nightlight():
    p, t, size, tile = pack_dir("nightlight"), 36, 76, 33
    navy, rule, gold, white, blue = "#1A2152", "#5160B8", "#FFE59A", "#FFFFFF", "#AEB9FF"

    def star(x, y):
        return (f'<path d="M{x} {y-8}Q{x} {y} {x+8} {y}Q{x} {y} {x} {y+8}Q{x} {y} {x-8} {y}Q{x} {y} {x} {y-8}Z" fill="{gold}"/>')

    def dot(x, y, r, c):
        return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'

    items = [star(16.5, 21), dot(16.5, 18, 2.4, white), dot(16.5, 23, 2.8, blue), dot(16.5, 17, 1.8, white)]
    edges = {s: [] for s in SIDES}
    for side in SIDES:
        w, h = side_size(side, tile, t)
        for i, item in enumerate(items):
            name = f"{side}-{i+1}.png"
            edges[side].append(name)
            svg(p / name, w, h, f'<rect width="{w}" height="{h}" fill="{navy}"/>'
                f'<g transform="{side_transform(side, tile, t)}"><rect y="4" width="{tile}" height="2" fill="{rule}"/>{item}</g>')
    sky = star(23, 25) + dot(47, 17, 2.4, white) + dot(66, 20, 1.8, blue) + dot(18, 50, 2.8, white) + dot(22, 68, 1.8, blue)
    for corner in CORNERS:
        svg(p / f"{corner}.png", size, size,
            f'<g transform="{corner_transform(corner, size)}">'
            f'<path d="M46 0H{size}V{size}H0V46A46 46 0 0 1 46 0Z" fill="{navy}"/>'
            f'<path d="M{size} 5H46A41 41 0 0 0 5 46V{size}" fill="none" stroke="{rule}" stroke-width="2"/>{sky}</g>')
    svg(p / "moon.png", 68, 68,
        f'<circle cx="34" cy="34" r="34" fill="{gold}"/><circle cx="47" cy="46" r="5" fill="#F0C766"/>'
        f'<circle cx="30" cy="53" r="3.5" fill="#F0C766"/><g fill="none" stroke="#7A5A1E" stroke-width="3" stroke-linecap="round">'
        f'<path d="M16 31q5 5 10 0M37 31q5 5 10 0M28 41q3.5 3 7 0"/></g>')
    svg(p / "cloud.png", 92, 54,
        '<g fill="#C9D1FF" transform="translate(-94.5 -409.5)"><circle cx="114" cy="444" r="19"/><circle cx="140" cy="435" r="25"/>'
        '<circle cx="168" cy="444" r="18"/><rect x="100" y="444" width="80" height="19" rx="9.5"/></g>')
    manifest(p, name="Nightlight", style="smooth", thickness=t,
             corners=[f"{c}.png" for c in CORNERS], edges=edges, edgeFit="repeat",
             overlays=[{"image": "moon.png", "anchor": "top-right", "x": 2, "y": -4},
                       {"image": "cloud.png", "anchor": "bottom-left", "x": 20, "y": 6}],
             dark=None)


def picnic():
    p, t, size, tile = pack_dir("picnic"), 45, 82, 20
    themes = {"": ("#FFFFFF", "#D92B3A", 0.52, "#A81B28"),
              "dark-": ("#3A1418", "#F0606C", 0.45, "#F08A92")}

    def cloth(w, h, white, red, opacity, columns):
        rows = "".join(f'<rect x="0" y="{y}" width="{w}" height="10"/>' for y in range(7, h, 20))
        cols = "".join(f'<rect x="{x}" y="0" width="10" height="{h}"/>' for x in columns)
        return (f'<rect width="{w}" height="{h}" fill="{white}"/>'
                f'<g fill="{red}" fill-opacity="{opacity}">{rows}{cols}</g>')

    for prefix, (white, red, opacity, line) in themes.items():
        for side in SIDES:
            w, h = side_size(side, tile, t)
            svg(p / f"{prefix}{side}.png", w, h,
                f'<clipPath id="c"><rect y="12" width="{tile}" height="{t}"/>'
                f'<circle cx="-10" cy="12" r="10.6"/><circle cx="10" cy="12" r="10.6"/><circle cx="30" cy="12" r="10.6"/></clipPath>'
                f'<g transform="{side_transform(side, tile, t)}">'
                f'<g fill="{line}"><circle cx="-10" cy="12" r="12"/><circle cx="10" cy="12" r="12"/><circle cx="30" cy="12" r="12"/></g>'
                f'<g clip-path="url(#c)">{cloth(tile, t, white, red, opacity, [5])}</g></g>')
        spots = [12, 32, 52, 72, 92]
        both = [(x, 12) for x in spots] + [(12, y) for y in spots[1:]]
        clip = "".join(f'<circle cx="{x}" cy="{y}" r="10.6"/>' for x, y in both)
        rim = "".join(f'<circle cx="{x}" cy="{y}" r="12"/>' for x, y in both)
        for corner in CORNERS:
            svg(p / f"{prefix}{corner}.png", size, size,
                f'<clipPath id="c"><rect x="12" y="12" width="{size}" height="{size}"/>{clip}</clipPath>'
                f'<g transform="{corner_transform(corner, size)}"><g fill="{line}">{rim}</g>'
                f'<g clip-path="url(#c)">{cloth(size, size, white, red, opacity, range(7, size, 20))}</g></g>')
    manifest(p, name="Picnic", style="smooth", thickness=t,
             corners=[f"{c}.png" for c in CORNERS],
             edges={s: f"{s}.png" for s in SIDES}, edgeFit="repeat",
             lining={"color": "#FFFFFF", "width": 6, "stitch": "#D92B3A"}, overlays=[],
             dark={"corners": [f"dark-{c}.png" for c in CORNERS],
                   "edges": {s: f"dark-{s}.png" for s in SIDES},
                   "lining": {"color": "#3A1418", "width": 6, "stitch": "#F0606C"}})


# --- Candy: a twisted cane, gumdrops, sprinkles and lollipops ----------------------------------------

def candy():
    t, c, tiles = 54, 94, [36] * 6
    size = 2 * c + sum(tiles)
    q = Stack(size)
    sugar = np.zeros((q.n, q.n))  # where grains of sugar catch the light
    mx, my = np.minimum(q.x, size - q.x), np.minimum(q.y, size - q.y)
    d, s = np.minimum(mx, my), np.where(my < mx, q.x, q.y) - c
    edge = lambda v, soft=0.14: smooth(v, -soft, soft)
    everywhere = np.s_[:, :]
    red, white, pink, mint = colour("#E8243C"), colour("#FFFDF8"), colour("#FF9CC8"), colour("#3CCB97")
    lemon, sky, grape, tangerine = colour("#FFD02E"), colour("#38A8F5"), colour("#9A5BE8"), colour("#FF8A2A")

    # Frosting, piped in soft waves that meet at every join.
    lip = 14.5 + 2.4 * np.cos(s / 18 * 2 * np.pi) + 1.0 * np.cos(s / 36 * 2 * np.pi)
    corner = np.hypot(np.clip(34 - mx, 0, None), np.clip(34 - my, 0, None))
    lip = np.where((mx < 34) & (my < 34), 0, lip)
    e = np.where((mx < 34) & (my < 34), 22 - corner, d - lip)
    puff = 5.5 * np.sqrt(np.clip(1 - (1 - np.clip(e / 6.5, 0, 1)) ** 2, 0, 1))
    swirl = 0.35 * np.sin((s + 1.6 * np.minimum(d, 60)) / 12 * 2 * np.pi)
    q.put(everywhere, edge(e), mix(np.broadcast_to(pink, (*d.shape, 3)), colour("#FFC6E0"), 0.5 + 0.5 * np.sin((s + d * 1.6) / 12 * 2 * np.pi)),
          puff + swirl, 0.7)

    sides = {"top": lambda u, w: (u, w), "bottom": lambda u, w: (u, size - w),
             "left": lambda u, w: (w, u), "right": lambda u, w: (size - w, u)}

    def local(side, u, w, r):
        """A patch around a place on a side: along it, and out from the window."""
        x, y = sides[side](u, w)
        b = q.box(x, y, r)
        dx, dy = q.x[b] - x, q.y[b] - y
        return b, x, y, *{"top": (dx, -dy), "bottom": (dx, dy), "left": (dy, -dx), "right": (dy, dx)}[side]

    def sprinkle(x, y, angle, tint, r=1.05, half=2.1):
        b = q.box(x, y, half + r + 1)
        dx, dy = q.x[b] - x, q.y[b] - y
        along = np.clip(dx * np.cos(angle) + dy * np.sin(angle), -half, half)
        z = np.hypot(dx - along * np.cos(angle), dy - along * np.sin(angle)) / r
        q.rgb[b] *= (1 - 0.30 * np.exp(-(np.clip(np.hypot(dx - 0.4 - along * np.cos(angle), dy - 0.7 - along * np.sin(angle)) - r, 0, None) / 0.7) ** 2))[..., None]
        q.put(b, edge((1 - z) * r), tint, 5.6 + 1.5 * np.sqrt(np.clip(1 - z ** 2, 0, 1)), 0.9)

    def gumdrop(side, u, tint, width=10.2, height=25.0, foot=37.5):
        b, x, y, a, w = local(side, u, foot - height / 2, height)
        w = (w + height / 2) / height
        half = width * (1 - 0.20 * np.clip(w, 0, 1)) * np.sqrt(np.clip(1 - np.clip((w - 0.52) / 0.48, 0, 1) ** 2.2, 0, 1))
        far = np.minimum(np.minimum(half - np.abs(a), (w + 0.05) * height), (1 - w) * height)
        q.shade(x, y, width * 0.85, 0.34, 2.4)
        inside = np.clip(np.abs(a) / np.maximum(half, 1e-3), 0, 1)
        dome = np.sqrt(np.clip(1 - inside ** 2.4, 0, 1)) * np.clip((1.02 - w) * 3.2, 0, 1) ** 0.5
        pale = tint + (1 - tint) * 0.42
        body = mix(np.broadcast_to(tint, (*a.shape, 3)), pale, np.clip(0.10 + 0.62 * inside ** 3 + 0.30 * smooth(w, 0.55, 1), 0, 1))
        cover = edge(far)
        q.put(b, cover, body, 5 + 7.5 * dome, 0.22)
        sugar[b] = np.maximum(sugar[b] * (1 - cover), cover)

    def ball(side, u, w, r, tint):
        b, x, y, a, o = local(side, u, w, r + 1)
        q.shade(x, y, r * 0.9, 0.36, 1.9)
        z = np.hypot(a, o) / r
        pale = tint + (1 - tint) * 0.35
        q.put(b, edge((1 - z) * r), mix(np.broadcast_to(tint, (*z.shape, 3)), pale, 0.7 * smooth(z, 0.55, 1)),
              5.5 + r * 0.95 * np.sqrt(np.clip(1 - z ** 2, 0, 1)), 1.0)
        sugar[b] *= 1 - edge((1 - z) * r)

    def wheel(x, y, r, tints, twist, thick):
        """A flat round sweet with a swirl in it."""
        b = q.box(x, y, r + 1)
        dx, dy = q.x[b] - x, q.y[b] - y
        z = np.hypot(dx, dy) / r
        q.shade(x, y, r * 0.94, 0.42, 2.6)
        turn = (np.arctan2(dy, dx) / (2 * np.pi) + twist * z ** 0.8) * len(tints)
        i = np.floor(turn).astype(int) % len(tints)
        f = turn - np.floor(turn)
        soft = np.clip(z * r * 2 * np.pi / len(tints) * np.minimum(f, 1 - f) * 3 + 0.5, 0, 1)
        tint = np.array(tints)
        near = np.where(f < 0.5, (i - 1) % len(tints), (i + 1) % len(tints))
        face = mix(tint[near], tint[i], soft)
        rope = np.abs(np.sin(np.pi * turn)) ** 0.6
        rim = np.sqrt(np.clip(1 - np.clip((z - 0.72) / 0.28, 0, 1) ** 2, 0, 1))
        q.put(b, edge((1 - z) * r), face, 6.5 + thick * rim + 0.85 * rope * smooth(z, 0.05, 0.3), 1.0)
        sugar[b] *= 1 - edge((1 - z) * r)

    # Sprinkles fall anywhere that nothing else sits. Each side gets the same ones, so tiles match.
    rng = np.random.default_rng(7)
    stops = np.cumsum([c, *tiles])
    sweets = [("drop", 18, mint), ("ball", 36 + 11, lemon), ("ball", 36 + 25, sky), ("drop", 72 + 18, tangerine),
              ("wheel", 108 + 18, None), ("drop", 144 + 18, grape), ("ball", 180 + 11, red), ("ball", 180 + 25, mint)]
    tones = [red, white, lemon, sky, mint, grape]
    taken = []
    for _ in range(900):
        u, w = rng.uniform(-36, sum(tiles) + 36), rng.uniform(19, 35)
        if min((abs((c + u) - stop) for stop in stops)) < 4.2:
            continue  # nothing may lie across a join
        if any(abs(u - at) < (13.0 if kind != "ball" else 8.4) for kind, at, _ in sweets):
            continue
        if any(np.hypot(u - a, w - b) < 5.0 for a, b in taken):
            continue
        taken.append((u, w))
        angle, tint = rng.uniform(0, np.pi), tones[rng.integers(len(tones))]
        for side, at in sides.items():
            sprinkle(*at(c + u, w), angle, tint)

    for side in sides:
        for kind, at, tint in sweets:
            if kind == "drop":
                gumdrop(side, c + at, tint)
            elif kind == "ball":
                ball(side, c + at, 27.0, 6.1, tint)
            else:
                x, y = sides[side](c + at, 24.0)
                wheel(x, y, 11.6, [red, white] * 4, 0.34, 2.6)

    # The cane lies over the feet of the gumdrops and along the window.
    r, v = 9.2, d - (t - 9.0)
    on = edge(r - np.abs(v))
    q.rgb *= (1 - 0.40 * np.exp(-(np.clip(np.abs(v + 1.2) - r, 0, None) / 1.8) ** 2) * (v < 0) * (d > 20))[..., None]
    lean = r * np.arcsin(np.clip(v / r, -1, 1)) * 0.92
    phase = ((s + lean) / 12) % 1
    stripe = lambda a, b: edge((np.minimum(phase - a, b - phase)) * 12 * 0.75)
    cane = mix(np.broadcast_to(white, (*d.shape, 3)), red, stripe(0.08, 0.50))
    cane = mix(cane, mint, stripe(0.68, 0.76))
    cane = mix(cane, mint, stripe(0.84, 0.92))
    dent = -0.55 * np.abs(np.cos(np.pi * phase)) ** 6
    q.put(everywhere, on, cane, 4 + r * 0.92 * np.sqrt(np.clip(1 - (v / r) ** 2, 0, 1)) + dent, 1.0)
    sugar *= 1 - on

    # A lollipop on every corner.
    swirl = [colour("#FF4F93"), white, sky, white, lemon, white, mint, white]
    for x in (28.5, size - 28.5):
        for y in (28.5, size - 28.5):
            wheel(x, y, 26.5, swirl, 0.95, 5.0)

    grain = np.random.default_rng(8)
    period = sum(tiles) * SS  # the grains repeat with the tiles
    crystals = ndimage.zoom(grain.random((period // 3, period // 3)), 3, order=0)
    reps = -(-q.n // period)
    crystals = np.roll(np.tile(crystals, (reps, reps)), (c * SS, c * SS), (0, 1))[:q.n, :q.n]
    h = ndimage.gaussian_filter(q.h, 0.14 * SS)
    n = normals(h, 0.85)
    light = lit(n)
    # Candy lets light through, so its shadows stay warm and bright.
    shade = 0.72 + 0.42 * light
    deep = q.rgb ** (1 + 0.55 * (1 - light))[..., None]
    rgb = deep * shade[..., None]
    rgb *= (1 - 0.26 * smooth(crevices(h, 1.0, 2.6), 0.15, 2.4))[..., None]
    rgb += (q.gloss * (0.85 * smooth(shine(n, 70), 0.30, 0.85) + 0.20 * shine(n, 9)))[..., None]
    rgb += (0.14 * q.gloss * smooth(shine(n, 10, (0.5, 0.75, 0.35)), 0.55, 1))[..., None]  # light bouncing back up
    spark = smooth(crystals, 0.70, 0.95) * sugar
    rgb = mix(rgb, np.ones(3) * 1.0, (0.16 + 0.34 * light) * spark)
    rgb = mix(rgb, rgb * 0.88, 0.8 * smooth(crystals, 0.35, 0.05) * sugar)
    cut("candy", "Candy", "Playful", np.clip(rgb, 0, 1), q.alpha, t, c, tiles, {"color": "#FFFDF8", "width": 1.5})


FRAMES = {"bloom": bloom, "postcard": postcard, "nightlight": nightlight, "picnic": picnic, "candy": candy}
