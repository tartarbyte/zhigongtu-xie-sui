# zhigongtu-progetto (Chinese Project)

Use when working with the *Huang Qing zhigong tu* (職貢圖) corpus - Qing-era tributary illustrations with Chinese captions and English translations.

## Project Overview

**zhigongtu-progetto** - Digital humanities project creating a reading corpus and site for the 18th-century Qing court painting "Illustrations of Tributary Peoples" (皇清職貢圖, Xie Sui 謝遂 edition).

### Data Sources

1. **Primary**: National Palace Museum, Taipei (NPM)
   - Scrolls 中畫000046–000049 (1616–1619)
   - 301 entries (70/61/92/78 by scroll)
   - **BLOCKER**: digitalarchive.npm.gov.tw returns HTTP 403 Akamai
   - Access achieved via Surfshark Taiwan VPN + CDP Chrome with UA override

2. **Secondary**: Bibliothèque nationale de France (BnF) on Wikimedia Commons
   - 175 PD images (landscape + portrait covers)
   - Mismatch: 163 entries vs 301 NPM edition

3. **English Translation**: Brill OA (CC BY-NC-ND 4.0)
   - Hostetler & Wu (eds./transl.), *Qing Imperial Illustrations of Tributary Peoples* (2022)
   - Automated extraction from IA djvu (incomplete/noisy for some entries)

### Data Structure

```
data/
├── npm/
│   ├── corpus.jsonl          # 301 entries: global_n, scroll, scroll_n, title_zh, text_zh, title_en, text_en, en_source, image
│   ├── entries/*.jpg         # per-entry full-res crops (caption+figure)
│   ├── entries_zh.jsonl      # Chinese 圖說 text parsed from NPM catalogue
│   ├── align_*.json          # scroll-photo overlap/alignment mappings
│   ├── dl/                   # raw downloads (gitignored)
│   ├── manifest_*.json       # IIIF manifests (4 scrolls)
│   └── checks/              # visual check flags
├── thumbs/                   # 175 thumbnails (526 MB)
└── pilot/                    # initial pilot data
```

### Key Scripts

- `build_site.py` - Generate static site
- `cdp_fetch.py`, `run_cdp_all.py` - Download via Chrome DevTools Protocol
- `parse_npm_text.py` - Extract Chinese captions from NPM records
- `align_*.py` - Entry-to-caption alignment
- `fix_en_corpus.py` - Clean English translation extraction

### Build & Deployment

```bash
python build_site.py
# or just `git push` → GitHub Actions auto-builds → GitHub Pages
```

Live site: https://tartarbyte.github.io/zhigongtu-xie-sui/

### Licensing

- **Paintings**: Qing court, Qianlong era (public domain) - NPM CC BY 4.0
- **Chinese text**: NPM catalogue records - CC BY 4.0  
- **English translation**: Brill - CC BY-NC-ND 4.0 (non-commercial, no derivatives)
- **Code**: MIT

### Current Status

- [x] NPM scroll photos downloaded (121 MB via CDP)
- [x] Chinese captions parsed (301 entries)
- [ ] Entry alignment/cropping complete
- [ ] Site built and deployed (GitHub Pages)
- [ ] English translation alignment (partial, needs cleanup)

### Blockers & Notes

- NPM direct HTTP access blocked (Akamai 403) - requires Taiwan VPN
- English translation body text is noisy/incomplete per `data/npm/en_parse_report.json`
- Entry boundaries need visual verification (`data/npm/visual_check_needed.md`)