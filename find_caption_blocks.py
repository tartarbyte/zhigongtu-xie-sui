#!/usr/bin/env python3
"""Detect caption blocks (upper band text) and figure columns in a section photo.

Usage: python find_caption_blocks.py <jpg> [--save dir]
Prints x-ranges of blocks + writes crops of the upper band per block.
Pure pymupdf Pixmap (no PIL).
"""
import os, sys
import pymupdf


def load_rgb(path, max_w=1400):
    pm = pymupdf.Pixmap(path)
    if pm.n != 3:
        pm = pymupdf.Pixmap(pymupdf.csRGB, pm)
    w, h = pm.width, pm.height
    scale = max_w / w if w > max_w else 1.0
    return pm, w, h, scale


def col_profile(pm, y0f, y1f, ds=4):
    w, h = pm.width, pm.height
    s = pm.samples
    n = pm.n
    y0, y1 = int(h * y0f), int(h * y1f)
    prof = []
    for x in range(0, w, ds):
        cnt = 0; tot = 0
        for y in range(y0, y1, ds):
            i = (y * w + x) * n
            r, g, b = s[i], s[i+1], s[i+2]
            # dark ink relative to aged paper
            if (r + g + b) / 3 < 135:
                cnt += 1
            tot += 1
        prof.append(cnt / tot if tot else 0)
    return prof, ds


def runs(prof, ds, thr=0.02, gap=6):
    blocks = []
    inb = False; start = 0; g = 0
    for i, v in enumerate(prof):
        if v > thr:
            if not inb:
                inb = True; start = i
            g = 0
        else:
            if inb:
                g += 1
                if g >= gap:
                    blocks.append((start * ds, (i - g + 1) * ds))
                    inb = False
    if inb:
        blocks.append((start * ds, len(prof) * ds))
    return blocks


if __name__ == "__main__":
    path = sys.argv[1]
    outdir = None
    if "--save" in sys.argv:
        outdir = sys.argv[sys.argv.index("--save") + 1]
    pm, w, h, _ = load_rgb(path)
    prof, ds = col_profile(pm, 0.02, 0.45, ds=max(2, w // 700))
    blocks = [b for b in runs(prof, ds) if (b[1] - b[0]) > 30]
    print(f"{os.path.basename(path)}: {w}x{h} blocks={len(blocks)}")
    for (a, b) in blocks:
        print(f"  x {a}-{b}  ({a/w:.2f}-{b/w:.2f})  w={b-a}")
    if outdir:
        os.makedirs(outdir, exist_ok=True)
        doc = pymupdf.open()
        src = pymupdf.open(path)[0]
        for k, (a, b) in enumerate(blocks):
            rect = pymupdf.Rect(a - 10, 0, b + 10, h * 0.48)
            # clip via page coordinates scaled from original image pixels
            sc = src.rect.width / w
            clip = pymupdf.Rect(rect.x0 * sc, rect.y0 * sc, rect.x1 * sc, rect.y1 * sc)
            pix = src.get_pixmap(clip=clip, matrix=pymupdf.Matrix(2.5, 2.5))
            f = os.path.join(outdir, f"{os.path.splitext(os.path.basename(path))[0]}_blk{k+1}.jpg")
            pix.save(f)
            print("   saved", f, pix.width, pix.height)
