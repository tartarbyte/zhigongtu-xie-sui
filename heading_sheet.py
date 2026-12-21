#!/usr/bin/env python3
"""Heading-column sheet at full resolution.

Crop the heading column (rightmost Chinese column) of caption blocks from the
ORIGINAL section photos (2800 px wide) — not the quarter-res panorama — and
compose side by side for vision reading.

Usage: python3 heading_sheet.py out.png "label,cid,x0-x1" [...]
  x0-x1 in panorama quarter-res units (same as align_entries outputs)
Options via env: TOP/BOT rows as fractions of image height (default 0.045-0.20),
W = output width per tile (default 150).
"""
import os, sys, json
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None
BASE = os.path.dirname(os.path.abspath(__file__))
NPM = os.path.join(BASE, "data", "npm")
DL = os.path.join(NPM, "dl")
idx_cache = {}


def load_idx(cid):
    if cid not in idx_cache:
        j = json.load(open(os.path.join(NPM, f"pano_{cid}.json")))
        idx_cache[cid] = (j["order"], j["offsets"], j["scale"])
    return idx_cache[cid]


def full_crop(cid, px0, px1, y_top_f, y_bot_f, out_w):
    """Crop pano-x range [px0,px1] (quarter px) at full resolution from photos.

    Photos are mirrored on the panorama (scroll reads right-to-left): pano_x =
    offsets[i] + (2800 - photo_x).  Ranges spanning several photos are stitched;
    the photo that starts earliest in reading order wins in overlaps.
    """
    order, offsets, scale = load_idx(cid)
    fx0, fx1 = px0 / scale, px1 / scale
    slices = []
    cur = fx0
    for i, off in enumerate(offsets):
        if off + 2800 <= cur:
            continue
        if off >= fx1:
            break
        im = Image.open(os.path.join(DL, f"{cid}_{order[i]}.jpg")).transpose(Image.FLIP_LEFT_RIGHT)
        W, H = im.size
        end = min(fx1, off + W)
        x0 = max(0, int(cur - off))
        x1 = min(W, int(end - off))
        if x1 - x0 < 2:
            cur = max(cur, end)
            continue
        slices.append(im.crop((x0, int(y_top_f * H), x1, int(y_bot_f * H))))
        cur = end
        if cur >= fx1:
            break
    if not slices:
        return None
    Hm = max(s.height for s in slices)
    canvas = Image.new("RGB", (sum(s.width for s in slices), Hm), (240, 240, 240))
    x = 0
    for s in slices:
        canvas.paste(s, (x, 0))
        x += s.width
    sc = out_w / canvas.width
    return canvas.resize((out_w, int(canvas.height * sc)), Image.LANCZOS)


if __name__ == "__main__":
    out = sys.argv[1]
    specs = sys.argv[2:]
    top = float(os.environ.get("TOP", 0.045))
    bot = float(os.environ.get("BOT", 0.20))
    width = int(os.environ.get("W", 150))
    col = int(os.environ.get("COL", 0))
    tiles = []
    for s in specs:
        lab, cid, rng = s.split(",")
        a, b = [int(v) for v in rng.split("-")]
        if col:
            a = max(0, b - col)
            b = b + 2
        t = full_crop(cid, a, b, top, bot, width)
        if t is not None:
            tiles.append((lab, t))
    W = sum(t.width for _, t in tiles) + 12 * (len(tiles) + 1)
    H = max(t.height for _, t in tiles) + 40
    sheet = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(sheet)
    x = 12
    for lab, t in tiles:
        d.text((x, 6), lab, fill="red")
        sheet.paste(t, (x, 30))
        x += t.width + 12
    sheet.save(out)
    print(out, sheet.size)
