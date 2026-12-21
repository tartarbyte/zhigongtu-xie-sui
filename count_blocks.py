#!/usr/bin/env python3
"""Count caption blocks per section (upper-band dark-text column runs, merged)."""
import json, os, sys
import pymupdf

BASE = os.path.dirname(os.path.abspath(__file__))
DL = os.path.join(BASE, "data", "npm", "dl")


def reading_order(cid):
    j = json.load(open(os.path.join(BASE, "data", "npm", f"manifest_{cid}.json")))
    labs = []
    for x in j["sequences"][0]["canvases"]:
        suf = x["label"][-3:]
        if len(suf) == 3 and suf[0] == "P" and suf[1:].isalpha():
            labs.append(suf)
    return list(reversed(labs))


def blocks_for(path, band=(0.02, 0.45), dark=135, thr=0.02, merge_frac=0.06, min_w=0.03):
    pm = pymupdf.Pixmap(path)
    if pm.n != 3:
        pm = pymupdf.Pixmap(pymupdf.csRGB, pm)
    w, h = pm.width, pm.height
    s = pm.samples
    ds = max(2, w // 700)
    y0, y1 = int(h * band[0]), int(h * band[1])
    prof = []
    for x in range(0, w, ds):
        cnt = tot = 0
        for y in range(y0, y1, ds):
            i = (y * w + x) * 3
            if (s[i] + s[i + 1] + s[i + 2]) / 3 < dark:
                cnt += 1
            tot += 1
        prof.append(cnt / tot if tot else 0)
    # runs
    runs = []
    inb = False; st = 0; g = 0; gap_n = max(2, int(0.008 * w / ds))
    for i, v in enumerate(prof):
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
        runs.append((st * ds, len(prof) * ds))
    # merge runs
    merged = []
    for (a, b) in runs:
        if merged and a - merged[-1][1] < merge_frac * w:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    return w, [(a, b) for a, b in merged if (b - a) > min_w * w]


if __name__ == "__main__":
    cid = sys.argv[1]
    order = reading_order(cid)
    out = {}
    for suf in order:
        p = os.path.join(DL, f"{cid}_{suf}.jpg")
        w, bl = blocks_for(p)
        out[suf] = bl
        print(f"{suf}: {len(bl)} blocks  " + " ".join(f"[{a/w:.2f}-{b/w:.2f}]" for a, b in bl))
    json.dump({k: [list(x) for x in v] for k, v in out.items()},
              open(os.path.join(BASE, "data", "npm", f"blocks_{cid}.json"), "w"))
