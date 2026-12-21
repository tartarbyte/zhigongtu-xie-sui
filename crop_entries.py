#!/usr/bin/env python3
"""Crop per-entry full-res images from NPM scroll photos.

Uses align_entries_*.json for caption x ranges (quarter-res pano px) and
slices mirrored full-res photos (same mapping as heading_sheet.full_crop).
One image per entry: caption + figure (full height).

Output: data/npm/entries/{global_n:03d}_{scroll}_{n}.jpg
        data/npm/entries/manifest.json
"""
import json, os
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

BASE = os.path.dirname(os.path.abspath(__file__))
NPM = os.path.join(BASE, 'data', 'npm')
DL = os.path.join(NPM, 'dl')
OUT = os.path.join(NPM, 'entries')
os.makedirs(OUT, exist_ok=True)

RANGES = {"1616": (1, 70), "1617": (71, 131), "1618": (132, 223), "1619": (224, 301)}
PAD = 12  # quarter-res px padding around midpoint bounds


def load_pano(cid):
    return json.load(open(os.path.join(NPM, f'pano_{cid}.json')))


def full_crop_rect(pano, cid, px0, px1, y0f=0.0, y1f=1.0):
    """Full-res crop for pano x range [px0,px1] (quarter px), y fraction [y0f,y1f]."""
    order, offsets, scale = pano['order'], pano['offsets'], pano['scale']
    fx0, fx1 = px0 / scale, px1 / scale
    slices = []
    cur = fx0
    for i, off in enumerate(offsets):
        if off + 2800 <= cur:
            continue
        if off >= fx1:
            break
        im = Image.open(os.path.join(DL, f"{cid}_{order[i]}.jpg")).transpose(Image.FLIP_LEFT_RIGHT)
        W, H = im.size
        end = min(fx1, off + W)
        x0 = max(0, int(cur - off))
        x1 = min(W, int(end - off))
        if x1 - x0 < 2:
            cur = max(cur, end)
            continue
        ya, yb = int(y0f * H), int(y1f * H)
        slices.append(im.crop((x0, ya, x1, yb)))
        cur = end
        if cur >= fx1:
            break
    if not slices:
        return None
    Hm = max(s.height for s in slices)
    canvas = Image.new('RGB', (sum(s.width for s in slices), Hm), (245, 245, 240))
    x = 0
    for s in slices:
        canvas.paste(s, (x, 0))
        x += s.width
    return canvas


def main():
    manifest = []
    for cid, (lo, hi) in RANGES.items():
        pano = load_pano(cid)
        entries = json.load(open(os.path.join(NPM, f'align_entries_{cid}.json')))
        pano_w_qpx = int(pano['width_full'] * pano['scale'])
        for i, e in enumerate(entries):
            prev_x1 = entries[i - 1]['x1'] if i > 0 else 0
            next_x0 = entries[i + 1]['x0'] if i + 1 < len(entries) else e['x1'] + 200
            left = max(0, (prev_x1 + e['x0']) // 2 - PAD)
            right = min(pano_w_qpx, (e['x1'] + next_x0) // 2 + PAD)
            im = full_crop_rect(pano, cid, left, right, 0.0, 1.0)
            if im is None:
                print('MISS', cid, e['global_n'])
                continue
            name = f"{e['global_n']:03d}_{cid}_{e.get('n', e['global_n'] - lo + 1):02d}.jpg"
            out = os.path.join(OUT, name)
            im.save(out, quality=90)
            rec = {
                'global_n': e['global_n'], 'scroll': cid, 'n': e.get('n', e['global_n'] - lo + 1),
                'file': f"data/npm/entries/{name}",
                'pano_x0_qpx': left, 'pano_x1_qpx': right, 'pano_w_qpx': right - left,
                'caption_x0_qpx': e['x0'], 'caption_x1_qpx': e['x1'],
                'width_px': im.width, 'height_px': im.height,
            }
            manifest.append(rec)
            if e['global_n'] % 50 == 0 or e['global_n'] in (1, 301):
                print('ok', e['global_n'], name, im.size)
    with open(os.path.join(OUT, 'manifest.json'), 'w') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print('total', len(manifest))


if __name__ == '__main__':
    main()
