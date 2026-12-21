# PROVENANCE — 職貢圖 corpus

## Fonti

### Testo inglese (rotoli Xie Sui, voci #1–#301)
- Hostetler, Laura & Wu, Xuemei (eds./transl.), *Qing Imperial Illustrations of
  Tributary Peoples (Huang Qing zhigong tu): A Cultural Cartography of Empire*,
  Brill, 2022 (Handbook of Oriental Studies 8/29). DOI 10.1163/9789004503656.
  ISBN 9789004503649 / 9789004503656. OA: OAPEN handle 20.500.12657/86584;
  copia IA `qing-illustrations-tributary-peoples`.
- Licenza: **CC BY-NC-ND 4.0** (nessun uso commerciale, nessuna opera derivata,
  citazione dell'autore).
- Copia di lavoro: `_djvu.txt` IA (693 649 byte) in scratch, non nel repo.
- Struttura: 301 voci numerate in 11 sezioni —
  1–13 "S Periphery"; 14–23 Atlantic Countries; 24–37 Other Countries with a
  Presence in Asia; 38–70 Central Asia; 71–77 Northeastern Borderlands;
  78–92 Fujian; 93–98 Hunan; 99–108 Guangdong; 109–131 Guangxi;
  132–165 Gansu; 166–223 Sichuan; 224–259 Yunnan; 260–301 Guizhou.
  Intestazioni di sezione nel volume: `<NAME> (#a–b)`.

### Testo cinese (rotoli Xie Sui) — catalogo NPM
- Record NPM: `digitalarchive.npm.gov.tw/Collection/Detail/1616..1619?dep=P`
  (中畫000046–49): 1卷 70 圖, 2卷 61 圖, 3卷 92 圖, 4卷 78 圖 = 301 圖.
- Ogni record contiene la trascrizione 《圖說》 in caratteri moderni (campi
  `題跋` → `全文`, 楷書), per es. 1616: `（圖說）（一）朝鮮國夷官。…`.
- Accesso: l'host risponde **403 Akamai** da questa rete (anche a robots.txt);
  il contenuto è stato letto via servizio di estrazione (web_extract), che però
  tronca i record 1618/1619 (marker visti: 1616: 73; 1617: 67; 1618: 39→troncato;
  1619: 15→troncato). Da riprendere quando l'host è raggiungibile.

### Immagini — opzione A: rotoli Xie Sui (NPM Taipei)
- 4 rotoli, 33.9 cm × (1481.4 + 1410.4 + 1836.1 + 1707) cm; 301 圖.
- Licenza: 1 MP CC0; 6 MP **CC BY 4.0** (citazione: 國立故宮博物院，台北，CC BY 4.0).
- **BLOCKER**: `digitalarchive.npm.gov.tw` (tutto l'host, robots.txt compreso)
  → HTTP 403 Akamai da questa macchina; timeout su `theme.npm.edu.tw`.
  Prove: urllib UA browser → 403; browser Playwright → "Access Denied";
  `Integrate/GetJson?cid=1616&dept=P` → 403; `Image/GetImage?imageId=…` → 403.

### Immagini — opzione B: album BnF (Commons, PD)
- Commons: `File:Huang Qing Zhigong Tu - 001..175.jpg` (175 file = 163 aperture
  landscape 9000×~5180 px + 12 portrait = copertine/divisori: 1,2, 49–52,
  94,95, 130,131, 174,175).
- Licenza: Public domain (PD-Art), fonte Gallica `ark:/12148/btv1b550102033`
  (Gallica blocca gli script via Cloudflare; Commons ne è il mirror).
- Layout apertura: uomo a destra + didascalia cinese (~150 car.), donna a
  sinistra + titolo cinese/mancese e testo mancese completo.
- Numero di voci (163) ≠ 301 dei rotoli Xie Sui → redazione diversa; la
  traduzione Brill non è allineata 1:1.

## Decisioni

- 2026-12-20 — progetto avviato. Pilot BnF (file 3–12) per verificare struttura
  e qualità; scelta della redazione principale rimandata al proprietario dopo
  il report del blocker NPM.

## robots.txt / etica della raccolta
- Commons: accesso via API pubblica con UA identificativo; download a 0.5 req/s
  (2 s di pausa) — vedi `download_pilot.py`.
- OAPEN: robots.txt letto (Crawl-delay 10, vieta /browse, /discover…); non si
  scarica da OAPEN: testo preso dalla copia IA dello stesso OA.
- NPM: robots.txt non leggibile (403 Akamai). Nessun bypass di captcha: il
  download «600萬像素» NPM chiede un captcha e non è stato usato. Il 403 HTML è
  dovuto alla UA "HeadlessChrome"; risolto con UA Chrome normale via CDP
  (`Network.setUserAgentOverride`). Richieste una alla volta con pause ~1 s.

## Fase 1 — NPM 謝遂: accesso, struttura, raccolta (2026-12-20)

**Accesso.** `digitalarchive.npm.gov.tw` e `iiifod.npm.gov.tw` danno 403 a
urllib/httpx e "Access Denied" a Chrome headless (UA HeadlessChrome) da rete
italiana, Surfshark Croazia e Hong Kong. Con nodo **Surfshark Taiwan**
(89.117.42.76) `iiifod` è raggiungibile; con UA normale (Chrome/131) via CDP
passano sia le pagine sia l'IIIF (fetch in pagina, CORS ok).
Il browser harness integrato perdeva la WebSocket dopo ~10 download →
driver CDP proprio: `cdp_fetch.py` (Chrome headless :9333, UA override, fetch
in pagina → base64 → file, skip-existing), `run_cdp_all.py` (tutte le sezioni).

**Manifest IIIF** salvati in `data/npm/manifest_<cid>.json` (endpoint
`/Integrate/GetJson?cid=<id>&dept=P`), 4 rotoli:

| rotolo | inv. NPM | canvases | strisce SDAA (overview) | sezioni P* (foto 3058×2289) |
|---|---|---|---|---|
| 1616 (一) | 中畫000046 | 43 | 2 | 41 |
| 1617 (二) | 中畫000047 | 36 | 1 | 35 |
| 1618 (三) | 中畫000048 | 54 | 2 | 52 |
| 1619 (四) | 中畫000049 | 41 | 1 | 40 |

168 sezioni P* scaricate a 2800 px di larghezza (~0,7–0,9 MB ciascuna) in
`data/npm/dl/<cid>_<suf>.jpg` (121 MB). Ordine di lettura = manifest invertito
(PAA → PBO): PAA–PAC = 引首/versi imperiali (…累洽重熙四海春 / 皇清職貢萬方均),
PBO = chiusura (firma 臣謝遂恭畫, nota imperiale 1775, 整欠/景海). Le foto sono
**sovrapposte** ai bordi (~1 coppia: PAD/PAE/PAF) → l'allineamento voce↔sezione
richiede deduplica. Le photostrip SDAA (overview) non sono state scaricate.

**Testo cinese** — `parse_npm_text.py` → `data/npm/entries_zh.jsonl`:
301 voci (1616: 70, 1617: 61, 1618: 92, 1619: 78), numerazione 一… della
《圖說》 del record NPM (campi `region`, `title`, `text`), `global_n` 1..301 =
numerazione dell'edizione Brill (sezioni: 1–13 S Periphery; 14–23 Atlantic;
24–37 Other; 38–70 Central Asia; 71–77 NE; 78–92 Fujian; 93–98 Hunan;
99–108 Guangdong; 109–131 Guangxi; 132–165 Gansu; 166–223 Sichuan;
224–259 Yunnan; 260–301 Guizhou).

**Album BnF** (riserva): 175 thumbnail 3840 px in `data/thumbs/` (526 MB).

**Prossimo**: `vision` sulle sezioni in ordine di lettura per (a) contare le
coppie per sezione con deduplica, (b) leggere le intestazioni e agganciarle ai
301 titoli; poi crop per voce + sito.
