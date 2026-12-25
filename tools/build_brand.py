#!/usr/bin/env python3
"""Draws the kapis icon files into Brand/ and Resources/ from Brand/icon.svg.

Needs: rsvg-convert (librsvg).   Run: python3 tools/build_brand.py
"""
import re
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICON = (ROOT / "Brand/icon.svg").read_text()
RES = ROOT / "Resources"


def png(svg, size):
    return subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size)],
                          input=svg.encode(), capture_output=True, check=True).stdout


# macOS draws icons on a 1024 grid, with the shape itself 824 wide and a soft shadow under it.
inner = re.search(r"<svg[^>]*>(.*)</svg>", ICON, re.S).group(1)
app_icon = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">
<filter id="s" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="10" stdDeviation="10" flood-color="#000" flood-opacity="0.3"/></filter>
<rect x="100" y="100" width="824" height="824" rx="189.5" fill="#12403E" filter="url(#s)"/>
<g transform="translate(100 100) scale(4.12)">{inner}</g></svg>'''

# An .icns file is a list of PNG pictures, each with a four-letter size code.
kinds = {"icp4": 16, "icp5": 32, "ic11": 32, "ic12": 64, "ic07": 128, "ic13": 256,
         "ic08": 256, "ic14": 512, "ic09": 512, "ic10": 1024}
body = b""
for code, size in kinds.items():
    data = png(app_icon, size)
    body += code.encode() + struct.pack(">I", len(data) + 8) + data
RES.mkdir(exist_ok=True)
(RES / "AppIcon.icns").write_bytes(b"icns" + struct.pack(">I", len(body) + 8) + body)
(ROOT / "Brand/icon-512.png").write_bytes(png(ICON, 512))
(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs/icon.png").write_bytes(png(ICON, 256))
subprocess.run(["rsvg-convert", "-h", "72", "-o", str(RES / "wordmark.png"), str(ROOT / "Brand/wordmark.svg")], check=True)
