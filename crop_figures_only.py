#!/usr/bin/env python3
"""Crop figure-only images from existing entry crops.

Source: data/npm/entries/{global_n:03d}_{scroll}_{n:02d}.jpg (caption + figure)
Output: img_figures/{global_n:03d}.jpg (figure only, without caption text or seals)

The entry image is a composite scroll panel:
- Figure (painted scene) occupies the TOP ~90%
- Caption text and seals occupy the BOTTOM ~10%

This crops both horizontally (to remove right-side caption text) and vertically (to remove bottom text band).
"""
import json
import os
from PIL import Image

BASE = '/home/aletatata/zhigongtu-progetto'
NPM = os.path.join(BASE, 'data', 'npm')
ENT = os.path.join(NPM, 'entries')
OUT = os.path.join(NPM, 'img_figures')
os.makedirs(OUT, exist_ok=True)

# Load corpus
corpus = {}
for line in open(os.path.join(NPM, 'corpus.jsonl'), encoding='utf-8'):
    r = json.loads(line)
    corpus[r['global_n']] = r

def main():
    count = 0
    for gn in sorted(corpus.keys()):
        entry = corpus[gn]
        if 'image_manifest' not in entry:
            continue
        m = entry['image_manifest']
        
        pano_x0_qpx = m.get('pano_x0_qpx')
        cap_x0_qpx = m.get('caption_x0_qpx')
        pano_w_qpx = m.get('pano_w_qpx')
        width_px = m.get('width_px')
        height_px = m.get('height_px')
        
        if pano_x0_qpx is None or cap_x0_qpx is None or width_px is None or height_px is None:
            print(f'Entry #{gn}: missing coords')
            continue
        
        # Find source image
        fname = f"{gn:03d}_{m['scroll']}_{m['n']:02d}.jpg"
        src = os.path.join(ENT, fname)
        
        if not os.path.exists(src):
            print(f'Missing source: {fname}')
            continue
        
        img = Image.open(src)
        W, H = img.size
        
        # === Horizontal crop: figure (left) to caption_x0 ===
        # Scale factor from quarter-res pano coords to pixels
        scale = width_px / pano_w_qpx
        caption_x0_px = int((cap_x0_qpx - pano_x0_qpx) * scale)
        caption_x0_px = max(100, min(caption_x0_px, W - 100))
        
        # === Vertical crop: remove bottom text/seal band ===
        # Text band is approximately the bottom 15% of the image
        # Based on analysis: text starts around y=1800 out of y=2096 (bottom 14%)
        text_band = int(H * 0.15)  # bottom 15%
        figure_height = H - text_band
        figure_height = max(1000, figure_height)  # ensure minimum reasonable height
        
        cropped = img.crop((0, 0, caption_x0_px, figure_height))
        out_name = f"{gn:03d}.jpg"
        dst = os.path.join(OUT, out_name)
        cropped.save(dst, quality=90)
        count += 1
        
        if gn % 50 == 0 or gn in (1, 301):
            print(f'Entry #{gn}: {W}x{H} -> {caption_x0_px}x{figure_height} '
                  f'(horiz: {caption_x0_px}px, vert: remove bottom {text_band}px)')
    
    print(f'\nTotal figure-only images: {count}')

if __name__ == '__main__':
    main()