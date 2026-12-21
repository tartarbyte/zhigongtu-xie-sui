# Zhigongtu (Xie Sui scrolls) — reading corpus & site

Static reading site for the Qing-era *Huang Qing zhigong tu* (皇清職貢圖, “Illustrations of Tributary Peoples”), **Xie Sui 謝遂 edition** held by the National Palace Museum, Taipei (scrolls 故畫000046–000049 / 1616–1619). 301 entries (70/61/92/78): figure image + Chinese 圖說 caption + English translation (where extracted).

Live site: https://tartarbyte.github.io/zhigongtu-xie-sui/

## What’s in here

- `data/npm/corpus.jsonl` — 301-entry aligned corpus (one JSON object per line): `global_n, scroll, scroll_n, title_zh, text_zh, title_en, text_en, en_source, image`.
- `data/npm/entries/*.jpg` — per-entry full-res crops (caption+figure) sliced from the NPM scroll photos (mirrored to reading order).
- `data/npm/entries_zh.jsonl` — Chinese 圖說 text parsed from NPM catalogue records.
- `data/npm/align_*.json` / `data/npm/align3_*.json` — scroll-photo overlap/alignment and entry-to-caption-block mapping.
- `parse_*.py`, `align_*.py`, `stitch.py`, `crop_entries.py`, `build_site.py` — reproducible scripts.
- `site/` — generated static site (not committed; built by CI / `python build_site.py`).

## Build the site

```bash
python build_site.py
# then open site/index.html or serve site/
```

Set `SITE_URL` to emit the correct canonical/sitemap for a non-default host:

```bash
SITE_URL=https://example.com python build_site.py
```

## Provenance & licences

- **Paintings:** Qing court, Qianlong era (18th c.), public domain. Digital images © National Palace Museum, Taipei — used under NPM open-data terms (the 700px open-data set). Source: https://digitalarchive.npm.gov.tw/ (records 1616–1619).
- **Chinese text:** 圖說 excerpts from the NPM catalogue records (same source).
- **English translation:** Laura Hostetler & Wu Xuemei (eds./transl.), *Qing Imperial Illustrations of Tributary Peoples (Huang Qing zhigong tu)*, Brill, 2022. OA copy (Internet Archive / OAPEN): https://archive.org/details/qing-illustrations-tributary-peoples — DOI https://doi.org/10.1163/9789004503656. **Licence: CC BY-NC-ND 4.0** (attribution, non-commercial, no derivatives). The English body text in `corpus.jsonl` is an automatic extraction from the Brill OA djvu and is **incomplete/noisy** for some entries (see `data/npm/en_parse_report.json`); titles are present for all 301.
- **Code in this repo:** MIT (see `LICENSE`).
- **Compiled data/alignment in this repo:** CC BY 4.0 (see `DATA-LICENSE.md`), except the English translation field which remains under the Brill CC BY-NC-ND 4.0 terms above.

This is a working research/reading corpus, not a scholarly critical edition. Entry boundaries/crops were aligned automatically from scroll panoramas; a few seams/outliers are flagged for visual check (`data/npm/visual_check_needed.md`).
