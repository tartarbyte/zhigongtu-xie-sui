#!/usr/bin/env python3
"""Build a downscaled panorama per scroll from the section photos + align2 offsets.

Usage: python3 stitch.py <cid> [--dx-source full|band]
Outputs:
  data/npm/pano_<cid>.jpg      (quarter-res panorama, blending overlaps)
  data/npm/pano_<cid>.json     {"order": [...], "scale": 0.25, "offsets": [...]}  offsets in full-res px
Overrides for ambiguous pairs live in OVERRIDES below.
"""
import json, os, sys
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
BASE = os.path.dirname(os.path.abspath(__file__))
NPM = os.path.join(BASE, "data", "npm")
DL = os.path.join(NPM, "dl")
SCALE = 0.25

# manual dx overrides (pair A->B) settled by re-matching / visual seam check
OVERRIDES = {
    "1618:PBB->PBC": 0.6431,  # band-NCC best (0.345); current 0.9671 was near-zero-overlap false peak
    "1619:PAN->PAO": 0.8714,  # band-NCC best (0.678); current 0.9643 tiny-overlap false peak
}


def build(cid, dx_source="auto"):
    a3 = os.path.join(NPM, f"align3_{cid}.json")
    if dx_source in ("auto", "align3") and os.path.exists(a3):
        d = json.load(open(a3))
        order = d["order"]
        dxs = []
        for p in d["pairs"]:
            a, b, dx, sc, s2 = p[:5]
            v = OVERRIDES.get(f"{cid}:{a}->{b}")
            dxs.append(dx if v is None else v)
        src = "align3"
    else:
        d = json.load(open(os.path.join(NPM, f"align2_{cid}.json")))
        order = d["order"]
        dxs = []
        for p in d["pairs"]:
            a, b, dx, sc, dxb, scb = p[:6]
            v = OVERRIDES.get(f"{cid}:{a}->{b}")
            if v is None:
                v = dxb if (dx_source == "band" and abs(dx - dxb) > 0.04) else dx
            dxs.append(v)
        src = "align2"
    dx_source = src
    W0 = 2800
    offsets = [0]
    for dx in dxs:
        offsets.append(offsets[-1] + int(round(dx * W0)))
    total = offsets[-1] + W0
    w = int(total * SCALE)
    tiles = []
    for suf in order:
        im = Image.open(os.path.join(DL, f"{cid}_{suf}.jpg")).convert("RGB")
        # scroll reading = right-to-left in the photo; mirror so that the pano
        # runs left-to-right in reading order
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        h = int(round(im.height * SCALE * (W0 / im.width)))
        im = im.resize((int(round(W0 * SCALE)), h), Image.LANCZOS)
        tiles.append(np.asarray(im, dtype=np.float32))
    H = max(t.shape[0] for t in tiles)
    acc = np.zeros((H, w, 3), dtype=np.float32)
    wsum = np.zeros((H, w), dtype=np.float32)
    tw = tiles[0].shape[1]
    for t, off in zip(tiles, offsets):
        x0 = int(round(off * SCALE))
        x1 = min(x0 + t.shape[1], w)
        wt = np.ones((t.shape[0], x1 - x0), dtype=np.float32)
        acc[:t.shape[0], x0:x1] += t[:, :x1 - x0] * wt[..., None]
        wsum[:t.shape[0], x0:x1] += wt
    wsum[wsum == 0] = 1
    pano = (acc / wsum[..., None]).clip(0, 255).astype(np.uint8)
    out_jpg = os.path.join(NPM, f"pano_{cid}.jpg")
    Image.fromarray(pano).save(out_jpg, quality=88)
    json.dump({"order": order, "scale": SCALE, "offsets": offsets, "dx": dxs,
               "width_full": total, "height_full": H / SCALE,
               "source": dx_source}, open(os.path.join(NPM, f"pano_{cid}.json"), "w"))
    return w, H, total


if __name__ == "__main__":
    cid = sys.argv[1]
    src = "full"
    if "--dx-source" in sys.argv:
        src = sys.argv[sys.argv.index("--dx-source") + 1]
    w, H, total = build(cid, src)
    print(cid, "pano", w, "x", H, "full-res width", total)
