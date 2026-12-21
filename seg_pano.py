#!/usr/bin/env python3
"""Segment a scroll panorama into caption blocks (one per entry) via the
upper-band ink profile. Prints block runs and count. Read-only experiment.

Usage: python3 seg_pano.py <cid> [thr] [gap] [minw]
"""
import sys, json, os
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
BASE = os.path.dirname(os.path.abspath(__file__))
NPM = os.path.join(BASE, "data", "npm")


def profile(cid, thr=145):
    a = np.asarray(Image.open(os.path.join(NPM, f"pano_{cid}.jpg")), dtype=np.int16)
    H, W, _ = a.shape
    gray = a.mean(axis=2)
    cap = (gray[int(0.04 * H):int(0.42 * H)] < thr).mean(axis=0)
    fig = (gray[int(0.44 * H):int(0.85 * H)] < thr).mean(axis=0)
    return cap, fig, W, H


def runs(prof, thr, gap, minw):
    out = []; inb = False; st = 0; g = 0
    for i, v in enumerate(prof):
        if v > thr:
            if not inb:
                inb = True; st = i
            g = 0
        else:
            if inb:
                g += 1
                if g >= gap:
                    out.append((st, i - g + 1)); inb = False
    if inb:
        out.append((st, len(prof)))
    return [(a, b) for a, b in out if b - a >= minw]


if __name__ == "__main__":
    cid = sys.argv[1]
    thr = float(sys.argv[2]) if len(sys.argv) > 2 else 0.02
    gap = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    minw = int(sys.argv[4]) if len(sys.argv) > 4 else 30
    cap, fig, W, H = profile(cid)
    r = runs(cap, thr, gap, minw)
    print(f"{cid}: W={W} blocks={len(r)}")
    prev = 0
    for a, b in r:
        print(f"  {a:6d}-{b:6d} w={b-a:4d} gap_before={a-prev:5d}")
        prev = b
    print("tail gap", W - prev)
