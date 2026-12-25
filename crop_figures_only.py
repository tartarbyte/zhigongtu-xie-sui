#!/usr/bin/env python3
"""Crop figure-only images from existing entry crops.

Source: data/npm/entries/{global_n:03d}_{scroll}_{n:02d}.jpg (caption + figure)
Output: img_figures/{global_n:03d}.jpg (figure only, without caption text)

The entry image is a composite: [figure painting] + [Manchu/Chinese caption text overlay]
Figure occupies the LEFT side up to where caption text begins.
This crops just the figure region by using caption_x0_qpx relative to pano_x0_qpx.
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
    fixed = 0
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
        
        # Scale factor from quarter-res pano coords to pixels
        scale = width_px / pano_w_qpx  # pano_w_qpx = pano_x1 - pano_x0
        
        # Caption start within entry image (entry starts at pano_x0_qpx)
        caption_x0_px = int((cap_x0_qpx - pano_x0_qpx) * scale)
        
        # Safety bounds
        if caption_x0_px <= 0:
            caption_x0_px = W // 2  # fallback: half width
        if caption_x0_px >= W:
            caption_x0_px = W - 1   # can't crop beyond edge
        
        cropped = img.crop((0, 0, caption_x0_px, H))
        out_name = f"{gn:03d}.jpg"
        dst = os.path.join(OUT, out_name)
        cropped.save(dst, quality=90)
        count += 1
        
        if gn % 50 == 0 or gn in (1, 301):
            print(f'Entry #{gn}: {W}x{H} -> {caption_x0_px}x{H} (caption starts at px {caption_x0_px}, qpx {cap_x0_qpx} vs pano start {pano_x0_qpx})')
    
    print(f'\nTotal figure-only images: {count}')

if __name__ == '__main__':
    main()