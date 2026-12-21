#!/usr/bin/env python3
"""Rough figure-cluster detection in a section photo.

Non-paper pixel = |pixel - paper_color| > thresh (paper estimated from a clean
top-right patch). Column profile over the lower 55% of the image; smooth; find
runs separated by gaps; print cluster extents and count.
"""
import os, sys
import pymupdf

BASE = os.path.dirname(os.path.abspath(__file__))
DL = os.path.join(BASE, "data", "npm", "dl")


def analyse(path, ds=4):
    pm = pymupdf.Pixmap(path)
    if pm.n != 3:
        pm = pymupdf.Pixmap(pymupdf.csRGB, pm)
    w, h = pm.width, pm.height
    s = pm.samples
    # paper colour: median-ish sample from a horizontal line in the top margin
    pts = []
    y = int(0.01 * h)
    for x in range(0, w, max(1, w // 200)):
        i = (y * w + x) * 3
        pts.append((s[i], s[i + 1], s[i + 2]))
    pts.sort(key=lambda t: t[0] + t[1] + t[2])
    pr, pg_, pb = pts[len(pts) // 2]
    y0, y1 = int(0.45 * h), int(0.985 * h)
    prof = []
    for x in range(0, w, ds):
        cnt = tot = 0
        for yy in range(y0, y1, ds):
            i = (yy * w + x) * 3
            r, g, b = s[i], s[i + 1], s[i + 2]
            if abs(r - pr) + abs(g - pg_) + abs(b - pb) > 90:
                cnt += 1
            tot += 1
        prof.append(cnt / tot if tot else 0)
    # smooth (moving avg ~0.02w)
    k = max(1, int(0.015 * w / ds))
    sm = []
    for i in range(len(prof)):
        a = max(0, i - k); b = min(len(prof), i + k + 1)
        sm.append(sum(prof[a:b]) / (b - a))
    thr = 0.02
    runs = []
    inb = False; st = 0; g = 0; gap_n = max(2, int(0.02 * w / ds))
    for i, v in enumerate(sm):
        if v > thr:
            if not inb:
                inb = True; st = i
            g = 0
        else:
            if inb:
                g += 1
                if g >= gap_n:
                    runs.append((st * ds, (i - g + 1) * ds)); inb = False
    if inb:
        runs.append((st * ds, len(sm) * ds))
    return w, h, runs, sm, ds


if __name__ == "__main__":
    for p in sys.argv[1:]:
        w, h, runs, sm, ds = analyse(p)
        print(os.path.basename(p), f"{w}x{h}", "clusters:", len(runs))
        for a, b in runs:
            print(f"   x {a}-{b} ({a/w:.2f}-{b/w:.2f})")
