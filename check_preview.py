import os, pymupdf
BASE = "/home/aletatata/zhigongtu-progetto/data/pilot"
RAW = os.path.join(BASE, "raw")
PV = os.path.join(BASE, "preview"); os.makedirs(PV, exist_ok=True)
nums = list(range(1, 9))

# small views (max 2000 px wide)
for n in nums:
    src = os.path.join(RAW, f"hqzt_{n:03d}.jpg")
    pm = pymupdf.Pixmap(src)
    W = 2000; H = int(W * pm.height / pm.width)
    doc = pymupdf.open(); page = doc.new_page(width=W, height=H)
    page.insert_image(pymupdf.Rect(0, 0, W, H), filename=src)
    out = os.path.join(PV, f"view_{n:03d}.jpg")
    page.get_pixmap(dpi=72).save(out)
    print(out, os.path.getsize(out))

# contact sheet 2 cols x 4 rows
cols, rows, tw = 2, 4, 600
th = 430
doc = pymupdf.open(); page = doc.new_page(width=cols*(tw+10), height=rows*(th+24))
for i, n in enumerate(nums):
    c, r = i % cols, i // cols
    x0, y0 = c*(tw+10)+6, r*(th+24)+18
    f = os.path.join(PV, f"view_{n:03d}.jpg")
    pm = pymupdf.Pixmap(f)
    h = tw * pm.height / pm.width
    page.insert_image(pymupdf.Rect(x0, y0, x0+tw, y0+h), filename=f)
    page.insert_text((x0, y0-6), f"{n:03d}", fontsize=14, color=(1,0,0))
sheet = os.path.join(PV, "contact_001_008.png")
page.get_pixmap(dpi=72).save(sheet)
print(sheet)
