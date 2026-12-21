#!/usr/bin/env python3
"""Compose left-edge strips (or arbitrary x-fractions) of several section photos
into one sheet, for vision reading of caption headings.

Usage: python strip_sheet.py <cid> <frac> <out.png> <suf> [<suf> ...]
frac = fraction of width taken from the left edge of each section.
"""
import os, sys
import pymupdf

BASE = os.path.dirname(os.path.abspath(__file__))
DL = os.path.join(BASE, "data", "npm", "dl")


def strip(path, frac=0.22, thick=900):
    doc = pymupdf.open(path); pg = doc[0]
    r = pg.rect
    clip = pymupdf.Rect(0, 0, r.width * frac, r.height)
    zoom = thick / clip.height
    pm = pg.get_pixmap(clip=clip, matrix=pymupdf.Matrix(zoom, zoom))
    return pm


if __name__ == "__main__":
    cid, frac, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
    sufs = sys.argv[4:]
    pms = [(s, strip(os.path.join(DL, f"{cid}_{s}.jpg"), frac)) for s in sufs]
    W = sum(p.width for _, p in pms) + 10 * len(pms)
    H = max(p.height for _, p in pms) + 30
    doc = pymupdf.open(); page = doc.new_page(width=W, height=H)
    x = 5
    for s, p in pms:
        tmp = os.path.join(BASE, "data", "npm", "sheets", f"_tmp_{cid}_{s}.png")
        os.makedirs(os.path.dirname(tmp), exist_ok=True)
        p.save(tmp)
        page.insert_image(pymupdf.Rect(x, 24, x + p.width, 24 + p.height), filename=tmp)
        page.insert_text((x, 16), s, fontsize=16, color=(1, 0, 0))
        x += p.width + 10
    page.get_pixmap(dpi=72).save(out)
    print(out, W, H)
