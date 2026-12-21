import os, sys, json, pymupdf

BASE = "/home/aletatata/zhigongtu-progetto"
DL = os.path.join(BASE, "data", "npm", "dl")
SHEETS = os.path.join(BASE, "data", "npm", "sheets")
os.makedirs(SHEETS, exist_ok=True)


def reading_order(cid):
    j = json.load(open(os.path.join(BASE, "data", "npm", f"manifest_{cid}.json")))
    labs = []
    for x in j["sequences"][0]["canvases"]:
        lab = x["label"]; suf = lab[-3:]
        if len(suf) == 3 and suf[0] == "P" and suf[1:].isalpha():
            labs.append(suf)
    return list(reversed(labs))  # PAA .. PBO


def make_sheet(tiles, out, tw=620, cols=2):
    """tiles: list of (label, path). Compose into one sheet."""
    imgs = []
    for lab, p in tiles:
        pm = pymupdf.Pixmap(p)
        W = tw; H = int(tw * pm.height / pm.width)
        imgs.append((lab, p, W, H))
    rows = (len(imgs) + cols - 1) // cols
    th = max(i[3] for i in imgs)
    doc = pymupdf.open()
    page = doc.new_page(width=cols * (tw + 10), height=rows * (th + 26))
    for k, (lab, p, W, H) in enumerate(imgs):
        c, r = k % cols, k // cols
        x0, y0 = c * (tw + 10) + 5, r * (th + 26) + 20
        page.insert_image(pymupdf.Rect(x0, y0, x0 + W, y0 + H), filename=p)
        page.insert_text((x0, y0 - 6), lab, fontsize=14, color=(1, 0, 0))
    page.get_pixmap(dpi=72).save(out)
    return out


if __name__ == "__main__":
    cid = sys.argv[1]
    start = int(sys.argv[2]); n = int(sys.argv[3])
    order = reading_order(cid)
    for i in range(start, min(start + n, len(order)), 6):
        batch = order[i:i + 6]
        tiles = [(lab, os.path.join(DL, f"{cid}_{lab}.jpg")) for lab in batch]
        out = os.path.join(SHEETS, f"sheet_{cid}_{batch[0]}.png")
        print(make_sheet(tiles, out), batch)
