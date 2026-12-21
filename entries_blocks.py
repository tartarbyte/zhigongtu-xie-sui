#!/usr/bin/env python3
"""Extract caption-block groups (candidate entries) from a scroll panorama.

Model (validated on 1616): each entry's caption = 1-2 adjacent text runs
(Manchu block + Chinese block, internal gap < ~40 qpx); seals are small red
blocks in between.  Between entries the gap is >= ~48 qpx.

Output: data/npm/blocks3_<cid>.json  [{"x0":..,"x1":..,"w":..,"parts":[[a,b],..]}]
Usage: python3 entries_blocks.py [cid ...]
"""
import json, os, sys
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
BASE = os.path.dirname(os.path.abspath(__file__))
NPM = os.path.join(BASE, "data", "npm")


def cap_profile(cid, thr_close=28):
    a = np.asarray(Image.open(os.path.join(NPM, f"pano_{cid}.jpg")), dtype=np.float32)
    H, W, _ = a.shape
    g = a.mean(axis=2)
    k = 101
    pad = np.pad(g, ((0, 0), (k // 2 + 1, k // 2)), mode="edge")
    cs = np.cumsum(pad, axis=1)
    bg = (cs[:, k:] - cs[:, :-k]) / k
    dark = (bg - g) > thr_close
    return dark[int(0.04 * H):int(0.42 * H)].mean(axis=0), W, H


def runs(prof, thr=0.01, gap=10, minw=8):
    out = []; inb = False; st = 0; gg = 0
    for i, v in enumerate(prof):
        if v > thr:
            if not inb:
                inb = True; st = i
            gg = 0
        else:
            if inb:
                gg += 1
                if gg >= gap:
                    out.append((st, i - gg + 1)); inb = False
    if inb:
        out.append((st, len(prof)))
    return [(a, b) for a, b in out if b - a >= minw]


def groups(r, maxgap=40, minw=25):
    g = []
    cur = list(r[0])
    parts = [list(r[0])]
    for a, b in r[1:]:
        if a - cur[1] < maxgap:
            cur[1] = b
            parts.append([a, b])
        else:
            g.append((cur[0], cur[1], parts)); cur = [a, b]; parts = [[a, b]]
    g.append((cur[0], cur[1], parts))
    return [x for x in g if x[1] - x[0] >= minw]


if __name__ == "__main__":
    cids = sys.argv[1:] or ["1616", "1617", "1618", "1619"]
    for cid in cids:
        cap, W, H = cap_profile(cid)
        r = runs(cap)
        g = groups(r)
        out = [{"x0": a, "x1": b, "w": b - a, "parts": p} for a, b, p in g]
        json.dump(out, open(os.path.join(NPM, f"blocks3_{cid}.json"), "w"), indent=0)
        print(f"== {cid} W={W} runs={len(r)} groups={len(g)}")
        print("  " + " ".join(f"{x['x0']}-{x['x1']}({x['w']})" for x in out))
