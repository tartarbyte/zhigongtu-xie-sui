# Visual checks needed (zhigongtu-progetto)

Generated 2026-12-21 (after step 2 seam fixes). These are the spots where automated alignment is uncertain and a human/vision-model check on the original full-res photos is recommended.

## Seam dx (settled numerically, no visual confirmation this session)
- 1618 `PBB->PBC`: set to dx=0.6431 (band-NCC 0.345, full 0.581). Previous 0.9671 was a near-zero-overlap false peak (ov 92px). Seam crops: `data/npm/sheets/seam_1618_PBB_PBC_current_0_9671.jpg`, `..._band-best_0_6431.jpg`, `..._full-best_0_9576.jpg`. **Check:** blend at 0.6431 should show continuous figure/caption band; 0.9671 should look misaligned.
- 1619 `PAN->PAO`: set to dx=0.8714 (band-NCC 0.678). Previous 0.9643 tiny-overlap false peak (ov 100px). Crops: `data/npm/sheets/seam_1619_PAN_PAO_current_0_9643.jpg`, `..._band-best_0_8714.jpg`, `..._band2_0_9188.jpg`. **Check:** confirm 0.8714 vs 0.9188 plateau (both plausible).
- 1617 `PAE->PAF`: kept dx=0.5214 (band-NCC 0.707, clear match). Crop: `data/npm/sheets/seam_1617_PAE_PAF_current_0_5214.jpg`. Low-risk, optional confirm.

## Entry alignment outliers (width ratio w/pred far from 1)
Source: `align_entries_*.json` after mirror fix. Bad = ratio <0.55 or >1.7.
- 1616: 9 outliers (all title-only / known mis-split cluster) — #50 w102/pred37 (2.76), #52 w74/pred37 (2.0), #54 w104/pred41 (2.54), #56 w148/pred37 (4.0), #58 w74/pred37 (2.0) plus 4 others (see align_entries_1616.json). **Root cause:** parse_npm_text.py mis-splits titles containing `。` (#53/#54) and 7 entries are title-only (#50,#52,#56,#58,#67,#68, +1). Needs step 3 fix then re-align.
- 1617/1618/1619: 0 outliers after seam fix.

## Heading-anchor spot-check (generated, not OCR/vision-verified this session)
Full-res heading-column sheets (rightmost column, mirrored mapping) for 6 anchors per scroll:
- `data/npm/sheets/anchor_1616.png` — #1,#15,#29,#43,#57,#70
- `data/npm/sheets/anchor_1617.png` — #71,#83,#95,#107,#119,#131
- `data/npm/sheets/anchor_1618.png` — #132,#150,#168,#187,#205,#223
- `data/npm/sheets/anchor_1619.png` — #224,#239,#255,#270,#286,#301
**Check:** read the heading column on each tile and confirm it matches the expected title in `data/npm/entries_zh.jsonl` for that global_n (labels are printed red on the sheet).

## Also worth a glance
- 1618 `PBB->PBC` was the nastiest case (dx jumped 0.967 -> 0.643, pano width delta -26 full px but content order changes locally). Confirm entries around the PBB/PBC boundary (scroll 1618, global_n around the boundary) map to the right figures.
- 1619 `PAN->PAO` (dx 0.964 -> 0.871, -260 full px). Confirm boundary entries near that seam.
