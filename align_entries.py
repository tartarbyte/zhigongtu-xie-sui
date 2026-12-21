#!/usr/bin/env python3
"""Align the ordered entry list (entries_zh.jsonl) to caption text runs on the
stitched scroll panorama with a monotone DP.

Runs: adaptive-darkness caption-band profile -> runs (thr .01, gap 10, minw 8).
Each entry consumes 1..3 consecutive runs whose internal gaps are < MAXGAP.
Cost = |log(width / pred_width(chars))| ; skipping a run costs SKIP.
pred_width = A * chars + B  (chars = len(title)+len(text), fitted from 1616).

Output data/npm/align_entries_<cid>.json:
  [{"global_n":..,"x0":..,"x1":..,"runs":[[a,b],..],"chars":..,"pred":..,"w":..}]
"""
import json, os, sys, math
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
BASE = os.path.dirname(os.path.abspath(__file__))
NPM = os.path.join(BASE, "data", "npm")
A, B = 0.624, 34.0
MAXGAP = 46
SKIP = 0.35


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


def align(cid, entries):
    cap, W, H = cap_profile(cid)
    R = runs(cap)
    n, m = len(entries), len(R)
    INF = 1e18
    # dp[i][j] = min cost having assigned entries[:i] using runs[:j] (j = next free run)
    dp = [[INF] * (m + 1) for _ in range(n + 1)]
    par = [[None] * (m + 1) for _ in range(n + 1)]
    for j in range(m + 1):          # free prefix skip (frontispiece)
        dp[0][j] = 0
    for i in range(n + 1):
        for j in range(m + 1):
            c = dp[i][j]
            if c >= INF:
                continue
            # skip run j (tiny runs = junk/seals are cheap to skip)
            if j < m:
                wj = R[j][1] - R[j][0]
                sk = 0.06 if wj < 26 else SKIP
                if c + sk < dp[i][j + 1]:
                    dp[i][j + 1] = c + sk; par[i][j + 1] = (i, j, "skip")
            if i < n and j < m:
                chars = len(entries[i]["title"]) + len(entries[i]["text"])
                pred = max(A * chars + B, 55.0)
                # consume k=1..3 consecutive runs with gaps < MAXGAP
                for k in range(1, 4):
                    if j + k > m:
                        break
                    if k > 1 and R[j + k - 1][0] - R[j + k - 2][1] >= MAXGAP:
                        break
                    w = R[j + k - 1][1] - R[j][0]
                    cost = min(abs(math.log(max(w, 5) / pred)), 1.2) + 0.05 * (k - 1) + 0.002 * max(0, R[j + k - 1][0] - R[j + k - 2][1] if k > 1 else 0)
                    if c + cost < dp[i + 1][j + k]:
                        dp[i + 1][j + k] = c + cost; par[i + 1][j + k] = (i, j, f"take{k}")
    # best end
    best = min((dp[n][j], j) for j in range(m + 1))  # free suffix skip (closing)
    j = best[1]; i = n
    out = []
    while i > 0 and j >= 0:
        p = par[i][j]
        if p is None:
            break
        pi, pj, act = p
        if act.startswith("take"):
            k = int(act[4:])
            rr = R[pj:pj + k]
            x0, x1 = rr[0][0], rr[-1][1]
            chars = len(entries[pi]["title"]) + len(entries[pi]["text"])
            out.append({"global_n": entries[pi]["global_n"], "x0": x0, "x1": x1,
                        "runs": [[a, b] for a, b in rr], "chars": chars,
                        "pred": round(A * chars + B), "w": x1 - x0})
        i, j = pi, pj
    out.reverse()
    return out, best[0], R, W


if __name__ == "__main__":
    ent = [json.loads(l) for l in open(os.path.join(NPM, "entries_zh.jsonl"))]
    ranges = {"1616": (1, 70), "1617": (71, 131), "1618": (132, 223), "1619": (224, 301)}
    cids = sys.argv[1:] or ["1616", "1617", "1618", "1619"]
    for cid in cids:
        lo, hi = ranges[cid]
        E = [e for e in ent if lo <= e["global_n"] <= hi]
        res, cost, R, W = align(cid, E)
        json.dump(res, open(os.path.join(NPM, f"align_entries_{cid}.json"), "w"), indent=0)
        print(f"== {cid} entries={len(E)} runs={len(R)} assigned={len(res)} cost={cost:.2f} W={W}")
        for k, e in enumerate(res):
            print(f"  #{e['global_n']:3d} x {e['x0']:6d}-{e['x1']:6d} w={e['w']:4d} pred={e['pred']:4d} "
                  f"ratio={e['w']/e['pred']:.2f} parts={len(e['runs'])} {E[k]['title']}")
