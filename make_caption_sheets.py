#!/usr/bin/env python3
"""Build readable caption-band strips of a scroll panorama, 4 chunks per sheet,
with an x ruler (panorama quarter-res px) for visual block counting.

Usage: python3 make_caption_sheets.py <cid> [chunk=3000] [per_sheet=4]
Output: data/npm/sheets/cap_<cid>_<k>.png
"""
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None
BASE = os.path.dirname(os.path.abspath(__file__))
NPM = os.path.join(BASE, "data", "npm")
OUT = os.path.join(NPM, "sheets")
os.makedirs(OUT, exist_ok=True)


def main():
    cid = sys.argv[1]
    chunk = int(sys.argv[2]) if len(sys.argv) > 2 else 3000
    per = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    im = Image.open(os.path.join(NPM, f"pano_{cid}.jpg"))
    W, H = im.size
    band = int(0.45 * H)
    tw = 1500
    th = int(tw * band / chunk)
    rows = []
    k = 0
    for x0 in range(0, W, chunk):
        x1 = min(W, x0 + chunk)
        c = im.crop((x0, 0, x1, band)).resize((tw, th), Image.LANCZOS)
        canvas = Image.new("RGB", (tw + 10, th + 34), "white")
        canvas.paste(c, (5, 28))
        d = ImageDraw.Draw(canvas)
        d.text((6, 4), f"{cid}  x0={x0}  x1={x1}", fill="black")
        for x in range((x0 // 50) * 50, x1 + 1, 50):
            if x < x0:
                continue
            X = int(5 + (x - x0) * tw / (x1 - x0))
            d.line([(X, 20), (X, 28)], fill="red", width=1)
            if x % 100 == 0:
                d.text((X + 2, 6), str(x), fill="red")
        rows.append(canvas)
    for s in range(0, len(rows), per):
        batch = rows[s:s + per]
        sheet = Image.new("RGB", (tw + 10, sum(b.height for b in batch) + 4 * len(batch)), "white")
        y = 0
        for b in batch:
            sheet.paste(b, (0, y))
            y += b.height + 4
        out = os.path.join(OUT, f"cap_{cid}_{s // per + 1}.png")
        sheet.save(out)
        print(out, sheet.size)
        k += 1


if __name__ == "__main__":
    main()
