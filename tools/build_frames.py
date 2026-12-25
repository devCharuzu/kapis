#!/usr/bin/env python3
"""Draws the five flat frames into Frames/<id>/: Banig, Bloom, Postcard, Nightlight and Picnic.

tools/build_relief_frames.py draws the sculpted ones.

The art comes from the kapis brand and frame board. Every picture is written at
double size (2 image pixels per point), as the frame pack format asks.

Needs: rsvg-convert (librsvg) and Pillow.   Run: python3 tools/build_frames.py
"""
import json
import shutil
import subprocess
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "Frames"
SIDES = ("top", "right", "bottom", "left")
CORNERS = ("top-left", "top-right", "bottom-right", "bottom-left")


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


# --- Banig: one woven diamond repeats, colours cycle -------------------------------------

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


# --- Postcard: stamp perforations and airmail stripes -------------------------------------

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


# --- Picnic: gingham with a scalloped edge -------------------------------------------------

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


# --- Nightlight: stars on every side, a moon and a cloud on top ----------------------------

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


# --- Bloom: 5-point pixel art --------------------------------------------------------------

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


if __name__ == "__main__":
    for draw in (bloom, banig, postcard, nightlight, picnic):
        draw()
    for d in sorted(OUT.iterdir()):
        if d.name in ("bloom", "banig", "postcard", "nightlight", "picnic"):
            print(d.name, sum(f.stat().st_size for f in d.iterdir()) // 1024, "KB", len(list(d.iterdir())), "files")
