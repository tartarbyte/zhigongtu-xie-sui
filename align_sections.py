#!/usr/bin/env python3
"""Estimate the horizontal overlap (dx) between consecutive section photos.

Reading order = manifest P-canvases reversed (PAA .. last). Photos of the NPM
謝遂 scrolls are cut from one master with a constant stride, so A's left edge
is found inside B at dx ~ 0.68 W (overlap ~ 0.31 W).

Output: data/npm/align_<cid>.json
  {"order": [...], "pairs": [[A,B,dx_frac,score,p95,dx2,score2], ...]}

Run with system python3 (numpy + PIL).
"""
import json, os, sys
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
BASE = os.path.dirname(os.path.abspath(__file__))
DL = os.path.join(BASE, "data", "npm", "dl")
W = 700
DS = 1.0 / 4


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


def ncc(t, win):
    t = t - t.mean(); w = win - win.mean()
    return float((t * w).sum() / (np.sqrt((t * t).sum() * (w * w).sum()) + 1.6))


def find_dx(A, B, strip=0.12, lo=0.30):
    W = A.shape[1]
    s = int(strip * W)
    t = A[:, :s]
    hi = W - s
    xs = range(int(lo * W), hi + 1)
    res = np.array([ncc(t, B[:, dx:dx + s]) for dx in xs])
    i = int(res.argmax())
    return (xs[i] / W, float(res[i]), float(np.median(res)), float(np.percentile(res, 95)))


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
            dx, sc, med, p95 = find_dx(A, B)
            # second opinion on the upper text band only
            At, Bt = get(a, (0.0, 0.5)), get(b, (0.0, 0.5))
            dx2, sc2, _, _ = find_dx(At, Bt)
            pairs.append([a, b, round(dx, 3), round(sc, 3), round(p95, 3),
                          round(dx2, 3), round(sc2, 3)])
            print(f"{cid} {a}->{b}: dx={dx:.3f} score={sc:.3f} p95={p95:.3f} | band dx={dx2:.3f} score={sc2:.3f}", flush=True)
            cache.pop((a, None), None); cache.pop((a, (0.0, 0.5)), None)
        out = os.path.join(BASE, "data", "npm", f"align_{cid}.json")
        json.dump({"order": order, "pairs": pairs}, open(out, "w"), indent=0)
        d = np.array([p[2] for p in pairs]); s = np.array([p[3] for p in pairs])
        print(f"{cid}: n={len(pairs)} dx median={np.median(d):.3f} min={d.min():.3f} max={d.max():.3f} "
              f"weak(score<0.15)={(s < 0.15).sum()}")


if __name__ == "__main__":
    main()
