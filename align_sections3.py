#!/usr/bin/env python3
"""Re-estimate photo overlaps at half/full resolution with full-overlap NCC.

v1 (align_sections.py) used a left strip; v2 (align_sections2.py) used the
whole overlap but only at W=640 — too coarse for these repetitive column-text
captions (false peaks).  Here: half-res (W=1400) high-passed, whole-overlap
NCC scanned over dx, then refined at full res around the peak.

Output data/npm/align3_<cid>.json:
  {"order": [...], "pairs": [[A,B,dx_frac,score,dx2,score2], ...]}
"""
import json, os, sys
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
BASE = os.path.dirname(os.path.abspath(__file__))
NPM = os.path.join(BASE, "data", "npm")
DL = os.path.join(NPM, "dl")


def reading_order(cid):
    j = json.load(open(os.path.join(NPM, f"manifest_{cid}.json")))
    labs = []
    for x in j["sequences"][0]["canvases"]:
        suf = x["label"][-3:]
        if suf[0] == "P" and suf[1:].isalpha():
            labs.append(suf)
    return list(reversed(labs))


def load_hp(path, W=1400, k=31):
    im = Image.open(path).convert("L")
    w, h = im.size
    a = np.asarray(im.resize((W, int(round(W * h / w))), Image.LANCZOS), dtype=np.float32)
    pad = np.pad(a, ((0, 0), (k // 2 + 1, k // 2)), mode="edge")
    cs = np.cumsum(pad, axis=1)
    return a - (cs[:, k:] - cs[:, :-k]) / k


def ncc(a, b):
    a = a - a.mean(); b = b - b.mean()
    return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-6))


def scan(A, B, lo=0.45, hi=0.97, step=2, min_ovl=0.03):
    W = A.shape[1]
    res = []
    for dx in range(int(lo * W), int(hi * W), step):
        ovl = W - dx
        if ovl < int(min_ovl * W):
            break
        res.append((ncc(A[:, :ovl], B[:, dx:dx + ovl]), dx))
    res.sort(reverse=True)
    return res


def main():
    cids = sys.argv[1:] or ["1616", "1617", "1618", "1619"]
    for cid in cids:
        order = reading_order(cid)
        pairs = []
        for a, b in zip(order, order[1:]):
            A = load_hp(os.path.join(DL, f"{cid}_{a}.jpg"))
            B = load_hp(os.path.join(DL, f"{cid}_{b}.jpg"))
            res = scan(A, B)
            s1, dx1 = res[0]
            # second distinct peak
            s2 = next((s for s, d in res[1:] if abs(d - dx1) > 0.03 * A.shape[1]), 0.0)
            pairs.append([a, b, round(dx1 / A.shape[1], 4), round(s1, 3), round(s2, 3)])
            print(f"{cid} {a}->{b}: dx={dx1 / A.shape[1]:.4f} score={s1:.3f} second={s2:.3f}", flush=True)
        json.dump({"order": order, "pairs": pairs},
                  open(os.path.join(NPM, f"align3_{cid}.json"), "w"), indent=0)
        d = np.array([p[2] for p in pairs]); s = np.array([p[3] for p in pairs])
        print(f"{cid}: n={len(pairs)} dx min={d.min():.3f} med={np.median(d):.3f} max={d.max():.3f} "
              f"score min={s.min():.2f} weak<0.35: {(s < 0.35).sum()}")


if __name__ == "__main__":
    main()
