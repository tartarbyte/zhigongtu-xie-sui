import pymupdf, sys

def profile(path, ds=6):
    pm = pymupdf.Pixmap(path)
    w, h = pm.width, pm.height
    n = pm.n
    s = pm.samples
    W = w // ds; H = h // ds
    col = []
    for x in range(W):
        ink = 0
        for yy in range(0, H, 2):
            y = yy * ds
            i = (y * w + x * ds) * n
            r, g, b = s[i], s[i+1], s[i+2]
            mx, mn = max(r, g, b), min(r, g, b)
            dark = (r + g + b) / 3 < 120
            sat = mx - mn > 45
            if dark or sat:
                ink += 1
        col.append(ink / (H / 2))
    return col

def runs(col, thr=0.05, min_gap=8):
    # return segments (start,end) of content blocks separated by gaps
    seg = []
    inb = False; start = 0; gap = 0
    for i, v in enumerate(col):
        if v > thr:
            if not inb:
                inb = True; start = i
            gap = 0
        else:
            if inb:
                gap += 1
                if gap >= min_gap:
                    seg.append((start, i - gap + 1)); inb = False
    if inb:
        seg.append((start, len(col)))
    return seg

if __name__ == "__main__":
    p = sys.argv[1]
    col = profile(p)
    print("len", len(col), "max", max(col), "mean", sum(col)/len(col))
    print("segments:", runs(col))
    # print coarse sparkline
    step = 8
    print(" ".join(f"{int(100*max(col[i:i+step])):02d}" for i in range(0, len(col), step)))
