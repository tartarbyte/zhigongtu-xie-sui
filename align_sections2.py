#!/usr/bin/env python3
"""Estimate horizontal overlap (dx) between consecutive section photos — v2.

Full-overlap normalized cross-correlation on a high-passed grayscale at width W:
for each candidate shift dx, compare A[:, 0:W-dx] with B[:, dx:W] (the whole
overlapping area, not just an edge strip).  A's left edge sits inside B at dx
(dx = step between photos; overlap = W - dx).

Output data/npm/align2_<cid>.json: {"order": [...], "pairs": [[A,B,dx,score,dx_band,score_band]]}
"""
import json, os, sys
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
BASE = os.path.dirname(os.path.abspath(__file__))
DL = os.path.join(BASE, "data", "npm", "dl")
W = 640


def reading_order(cid):
    j = json.load(open(os.path.join(BASE, "data", "npm", f"manifest_{cid}.json")))
    labs = []
    for x in j["sequences"][0]["canvases"]:
        suf = x["label"][-3:]
        if suf[0] == "P" and suf[1:].isalpha():
            labs.append(suf)
    return list(reversed(labs))


def hp(path, band=None):
    im = Image.open(path).convert("L")
    w, h = im.size
    im = im.resize((W, int(round(W * h / w))), Image.LANCZOS)
    a = np.asarray(im, dtype=np.float32)
    if band:
        a = a[int(band[0] * a.shape[0]):int(band[1] * a.shape[0])]
    k = 21
    cs = np.cumsum(np.pad(a, ((0, 0), (k // 2 + 1, k // 2)), mode="edge"), axis=1)
    blur = (cs[:, k:] - cs[:, :-k]) / k
    return a - blur


def curve(A, B, lo=0.45, hi=0.95):
    Wd = A.shape[1]
    out = []
    for dx in range(int(lo * Wd), int(hi * Wd)):
        ovl = Wd - dx
        if ovl < int(0.06 * Wd):
            break
        a = A[:, :ovl]; b = B[:, dx:dx + ovl]
        a = a - a.mean(); b = b - b.mean()
        out.append((dx / Wd, float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1.6)),
                    ovl / Wd))
    return out


def peaks(c, min_sep=0.03):
    best = []
    for i, (dx, s, ovl) in enumerate(c):
        lo = max(0, i - 8); hi = min(len(c), i + 9)
        if s == max(x[1] for x in c[lo:hi]) and s > 0.05:
            best.append((s, dx, ovl))
    best.sort(reverse=True)
    out = []
    for s, dx, ovl in best:
        if all(abs(dx - d) > min_sep for _, d, _ in out):
            out.append((s, dx, ovl))
    return out[:3]


def main():
    cids = sys.argv[1:] or ["1616", "1617", "1618", "1619"]
    for cid in cids:
        order = reading_order(cid)
        cache = {}
        def get(suf, band=None):
            key = (suf, band)
            if key not in cache:
                cache[key] = hp(os.path.join(DL, f"{cid}_{suf}.jpg"), band)
            return cache[key]
        pairs = []
        for a, b in zip(order, order[1:]):
            A, B = get(a), get(b)
            pk = peaks(curve(A, B))
            At, Bt = get(a, (0.0, 0.5)), get(b, (0.0, 0.5))
            pkt = peaks(curve(At, Bt)) or [(0, 0, 0)]
            dx, sc = pk[0][1], pk[0][0]
            pairs.append([a, b, round(dx, 3), round(sc, 3), round(pkt[0][1], 3), round(pkt[0][0], 3),
                          [round(x[1], 3) for x in pk[1:]], [round(x[1], 3) for x in pkt[1:]]])
            print(f"{cid} {a}->{b}: dx={dx:.3f} score={sc:.3f} alt={[round(x[1],3) for x in pk[1:]]} "
                  f"| band dx={pkt[0][1]:.3f} score={pkt[0][0]:.3f}", flush=True)
            cache.pop((a, None), None); cache.pop((a, (0.0, 0.5)), None)
        json.dump({"order": order, "pairs": pairs},
                  open(os.path.join(BASE, "data", "npm", f"align2_{cid}.json"), "w"), indent=0)
        d = np.array([p[2] for p in pairs])
        print(f"{cid}: n={len(pairs)} dx median={np.median(d):.3f} p10={np.percentile(d,10):.3f} "
              f"p90={np.percentile(d,90):.3f}")


if __name__ == "__main__":
    main()
