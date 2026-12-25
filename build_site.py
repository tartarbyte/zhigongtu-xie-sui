#!/usr/bin/env python3
"""Build static reading site for Zhigongtu (Xie Sui scrolls, NPM).

Source of truth: data/npm/corpus.jsonl + data/npm/entries/*.jpg.
Generates: site/ (index.html, data/corpus.json, img/*.jpg, robots.txt, sitemap.xml).
"""
from __future__ import annotations
import json, os, shutil, html
from pathlib import Path

BASE = Path(__file__).resolve().parent
NPM = BASE / 'data' / 'npm'
OUT = BASE / 'site'
SITE_URL = os.environ.get('SITE_URL', 'https://tartarbyte.github.io/zhigongtu-xie-sui').rstrip('/')

SECTIONS = [
    (1, 13, 'Kingdoms on Qing China’s Periphery'),
    (14, 23, 'Atlantic Countries'),
    (24, 37, 'Other Countries with a Presence in Asia'),
    (38, 70, 'Central Asia / Western Regions'),
    (71, 77, 'Northeastern Borderlands'),
    (78, 92, 'Fujian / Taiwan'),
    (93, 98, 'Hunan'),
    (99, 108, 'Guangdong'),
    (109, 131, 'Guangxi'),
    (132, 165, 'Gansu'),
    (166, 223, 'Sichuan'),
    (224, 259, 'Yunnan'),
    (260, 301, 'Guizhou'),
]

def section_for(n):
    for a,b,name in SECTIONS:
        if a <= n <= b: return name
    return ''

def zh_char_flags(text):
    # Return notes for rare CJK chars / literal box in ZH text (no text modification).
    if not text:
        return []
    flags = []
    if '\u25a1' in text or '□' in text:
        flags.append('contains □ (source character)')
    rare = []
    for ch in text:
        cp = ord(ch)
        if (0x3400 <= cp <= 0x4DBF) or (0x20000 <= cp <= 0x2FA1F) or (0x2FA20 <= cp <= 0x2CEAF) or (0x2EBF0 <= cp <= 0x2EE5F) or (0x30000 <= cp <= 0x323AF):
            rare.append(ch)
    if rare:
        uniq = []
        seen = set()
        for c in rare:
            if c not in seen:
                seen.add(c)
                uniq.append(c)
        flags.append('rare CJK chars: ' + ''.join(uniq[:12]) + ('…' if len(uniq) > 12 else '') + ' (may render as tofu without CJK-Ext font)')
    return flags


def load():
    rows=[]
    for line in (NPM/'corpus.jsonl').read_text(encoding='utf-8').splitlines():
        if not line.strip(): continue
        r=json.loads(line)
        rows.append(r)
    rows.sort(key=lambda r:r['global_n'])
    return rows

def build():
    rows=load()
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT/'img').mkdir(parents=True)
    (OUT/'data').mkdir(parents=True)

    slim=[]
    for r in rows:
        fig_src = BASE / 'data' / 'npm' / 'img_figures' / f"{r['global_n']:03d}.jpg"
        src = fig_src if fig_src.exists() else BASE / r['image']
        dst_name = f"{r['global_n']:03d}.jpg"
        shutil.copy2(src, OUT/'img'/dst_name)
        zh_flags = zh_char_flags((r.get('title_zh','') or '') + '\n' + (r.get('text_zh','') or ''))
        slim.append({
            'n': r['global_n'],
            'sc': r.get('scroll'),
            'sn': r.get('scroll_n'),
            'zh_t': r.get('title_zh',''),
            'zh': r.get('text_zh',''),
            'en_t': r.get('title_en',''),
            'en': r.get('text_en',''),
            'en_src': r.get('en_source',''),
            'st_zh': r.get('stato_zh',''),
            'st_en': r.get('stato_en',''),
            'zh_flags': zh_flags,
            'img': f"img/{dst_name}",
            'sec': section_for(r['global_n']),
        })
    (OUT/'data'/'corpus.json').write_text(json.dumps(slim, ensure_ascii=False, separators=(',',':')), encoding='utf-8')

    total=len(slim)
    en_n=sum(1 for r in slim if r['en'])
    en_ver=sum(1 for r in slim if r.get('st_en')=='verificato')
    en_chk=sum(1 for r in slim if r.get('st_en') in ('da_controllare','estratto'))
    en_miss=sum(1 for r in slim if r.get('st_en')=='mancante')
    zh_miss=sum(1 for r in slim if r.get('st_zh')=='mancante')
    title = "Huang Qing zhigong tu 皇清職貢圖 — Xie Sui scrolls (reading site)"
    desc = f"Qing Imperial Illustrations of Tributary Peoples (Xie Sui edition, NPM). {total} entries: image + Chinese 圖說; English titles for all, English bodies present for {en_n}/{total} (Brill 2022 OA; {en_ver} verified, {en_chk} to review, {en_miss} missing)."
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="data:,">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{html.escape(SITE_URL)}/">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Huang Qing zhigong tu (Xie Sui)">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{html.escape(SITE_URL)}/">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{html.escape(title)}">
<meta name="twitter:description" content="{html.escape(desc)}">
<script type="application/ld+json">{json.dumps({
  "@context":"https://schema.org","@type":"Dataset",
  "name":"Huang Qing zhigong tu (Xie Sui) — aligned corpus",
  "alternateName":"皇清職貢圖 謝遂",
  "description":desc,
  "url":SITE_URL+"/",
  "inLanguage":["zh","en"],
  "license":"https://creativecommons.org/licenses/by/4.0/",
  "isBasedOn":[
    "https://digitalarchive.npm.gov.tw/Collection/Detail/1616?dep=P",
    "https://doi.org/10.1163/9789004503656"
  ],
  "creator":{"@type":"Organization","name":"Qing court (Xie Sui et al.), 18th c."}
}, ensure_ascii=False)}</script>
<style>
:root{{--bg:#fbfaf7;--ink:#1a1917;--muted:#6a665d;--line:#ddd8cc;--accent:#7a2e1f;--soft:#f2efe8;--paper:#fff;
  --serif:"Iowan Old Style","Palatino Linotype",Palatino,"Source Han Serif SC","Noto Serif CJK SC","Noto Serif CJK TC","Songti SC","SimSun-ExtB","HanaMinA","HanaMinB","BabelStone Han",Georgia,serif;
  --sans:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;--mono:ui-monospace,Menlo,Consolas,monospace}}
@media(prefers-color-scheme:dark){{:root{{--bg:#141311;--ink:#e8e4da;--muted:#a09a8d;--line:#36342f;--accent:#e0a090;--soft:#1d1c19;--paper:#191816}}}}
*{{box-sizing:border-box}}html{{-webkit-text-size-adjust:100%}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 var(--sans);padding:0 18px 72px}}
a{{color:inherit}}button{{font:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer}}
a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible,[tabindex]:focus-visible{{outline:2px solid var(--accent);outline-offset:3px}}
.wrap{{max-width:1180px;margin:0 auto}}
header{{padding:28px 0 18px;border-bottom:1px solid var(--line)}}
h1{{font:600 28px/1.2 var(--serif);margin:0 0 6px;letter-spacing:.01em}}
.sub{{color:var(--muted);max-width:78ch;margin:0}}
.sub small{{font-size:13px}}
.bar{{display:flex;flex-wrap:wrap;gap:10px 14px;align-items:end;margin:18px 0 10px;position:sticky;top:0;background:var(--bg);padding:10px 0;border-bottom:1px solid var(--line);z-index:5}}
.bar label{{display:flex;flex-direction:column;gap:4px;font-size:12px;color:var(--muted)}}
.bar input,.bar select{{font:14px var(--sans);color:var(--ink);background:var(--paper);border:1px solid var(--line);padding:8px 10px;border-radius:4px;min-width:0}}
#q{{width:min(420px,72vw)}}
#sec{{max-width:min(360px,72vw)}}
.stat{{margin-left:auto;font-size:13px;color:var(--muted);align-self:center}}
main{{margin-top:18px;display:flex;flex-direction:column;gap:18px}}
.card{{display:grid;grid-template-columns:minmax(220px,420px) 1fr;gap:18px;padding:16px 0;border-bottom:1px solid var(--line);align-items:start}}
.card figure{{margin:0;position:sticky;top:78px}}
.card img{{width:100%;height:auto;display:block;background:var(--soft);border:1px solid var(--line)}}
.meta{{font:12px var(--mono);color:var(--muted);margin-bottom:6px}}
.zh-t{{font:600 24px/1.35 var(--serif);margin:0 0 4px}}
.en-t{{font:500 16px/1.4 var(--sans);margin:0 0 10px;color:var(--muted)}}
.sec-label{{display:inline-block;font:11px var(--sans);color:var(--muted);border:1px solid var(--line);padding:2px 7px;border-radius:999px;margin-bottom:8px}}
.cols{{display:grid;grid-template-columns:1fr 1fr;gap:14px 22px}}
.block h3{{font:600 11px var(--sans);letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin:0 0 6px}}
.zh{{font:17px/1.85 var(--serif);white-space:pre-wrap;word-break:break-word}}
.en{{font:14px/1.7 var(--sans);white-space:pre-wrap}}
.missing{{color:var(--muted);font-style:italic}}
.note{{margin-top:8px;font:12px/1.5 var(--sans);color:var(--muted);border-left:2px solid var(--line);padding-left:8px}}
.badge{{display:inline-block;font:10px/1.6 var(--sans);padding:1px 6px;border-radius:999px;border:1px solid var(--line);color:var(--muted);vertical-align:middle;margin-left:6px}}
.badge.warn{{border-color:#d7b55a;color:#8a6a00;background:#fbf6e6}}
.badge.miss{{border-color:#d8a29a;color:#8a3a2f;background:#fbf0ee}}
@media(prefers-color-scheme:dark){{.badge.warn{{background:#2a2412;color:#e6d08a;border-color:#6a5a22}}.badge.miss{{background:#2a1715;color:#e8b0a8;border-color:#6a3a35}}}}
mark{{background:#f2e3a0;color:inherit;padding:0 1px}}@media(prefers-color-scheme:dark){{mark{{background:#5a4a10}}}}
.navtop{{font-size:13px}} .navtop a{{color:var(--accent);text-decoration:none}} .navtop a:hover{{text-decoration:underline}}
.more{{display:block;margin:22px auto;padding:10px 18px;border:1px solid var(--line);border-radius:4px;background:var(--paper)}}
.more:hover{{background:var(--soft)}}
footer{{margin-top:34px;padding-top:16px;border-top:1px solid var(--line);font-size:13px;color:var(--muted);max-width:90ch}}
footer p{{margin:0 0 8px}}
@media(max-width:900px){{.card{{grid-template-columns:1fr}}.card figure{{position:static;max-width:520px}}.cols{{grid-template-columns:1fr}}}}
@media(max-width:520px){{h1{{font-size:23px}}.zh-t{{font-size:21px}}body{{padding:0 14px 60px}}}}
</style>
</head>
<body>
<div class="wrap">
<header id="top">
  <h1>皇清職貢圖 <span style="font-weight:400">Huang Qing zhigong tu</span></h1>
  <p class="sub">Xie Sui (謝遂) scrolls, National Palace Museum Taipei (中畫000046–000049) — 301 entries. Image (PD / NPM) + Chinese 圖說 (NPM catalogue) + English translation (Hostetler &amp; Wu, Brill 2022, CC BY-NC-ND 4.0). <small><a href="https://github.com/tartarbyte/zhigongtu-xie-sui">Source / data / provenance</a></small></p>
</header>
<div class="bar">
  <label>Search <input id="q" type="search" placeholder="number, Chinese title, English title/text…" autocomplete="off" spellcheck="false"></label>
  <label>Section <select id="sec"><option value="">All sections (1–301)</option></select></label>
  <div class="stat" id="stat"></div>
</div>
<main id="list" aria-live="polite"></main>
<button id="more" class="more" type="button" hidden>Show more</button>
<footer>
  <p><strong>Credits / licence.</strong> Paintings: Qing court (Qianlong era), public domain; digital images © National Palace Museum, Taipei, used under NPM open-data terms (CC BY 4.0 / 700px set as distributed). Chinese text: NPM catalogue 《圖說》 excerpts. English translation: Laura Hostetler &amp; Wu Xuemei (eds.), <em>Qing Imperial Illustrations of Tributary Peoples (Huang Qing zhigong tu)</em>, Brill 2022, <a href="https://doi.org/10.1163/9789004503656">doi:10.1163/9789004503656</a> — <strong>CC BY-NC-ND 4.0</strong> (non-commercial, no derivatives, attribution). Dataset/code in this repo: see <a href="https://github.com/tartarbyte/zhigongtu-xie-sui">LICENSE &amp; DATA-LICENSE.md</a>.</p>
  <p><strong>Note.</strong> This is a working reading corpus. Entry boundaries and image crops were aligned automatically from the scroll panoramas (some seams/outliers flagged for visual check). Texts are placed by deterministic anchor segmentation (no text generation): ZH from NPM 《圖說》; EN from Brill OA djvu. Current status — EN bodies present {en_n}/{total} (verificato {en_ver}, da controllare/estratto {en_chk}, mancante {en_miss}); ZH bodies {total-zh_miss}/{total} (7 title-only in source). Rare CJK/Extension-B characters may render as tofu without a supporting font; literal □ characters are kept as in source and flagged per entry. Per-entry status and provenance are in <code>data/npm/corpus.jsonl</code> / <code>en_parse_report.json</code>. <span class="navtop"><a href="#top">↑ top</a></span></p>
</footer>
</div>
<script>
const STATE = {{q:'', sec:'', limit:40, all:[], filtered:[]}};
const $ = id => document.getElementById(id);
function esc(s){{return (s??'').replace(/[&<>"]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]));}}
function norm(s){{return (s||'').toLowerCase().normalize('NFKD');}}
function hi(text, q){{
  if(!q) return esc(text);
  const t=text||''; const i=norm(t).indexOf(norm(q));
  if(i<0) return esc(t);
  return esc(t.slice(0,i))+'<mark>'+esc(t.slice(i,i+q.length))+'</mark>'+esc(t.slice(i+q.length));
}}
function render(){{
  const list=$('list'); list.innerHTML='';
  const q=STATE.q.trim();
  const show=STATE.filtered.slice(0,STATE.limit);
  for(const r of show){{
    const card=document.createElement('article'); card.className='card'; card.id='e'+r.n;
    const enBadge = (!r.st_en || r.st_en==='verificato') ? '' : `<span class="badge ${{r.st_en==='mancante'?'miss':'warn'}}">${{esc(r.st_en)}}</span>`;
    const zhBadge = (!r.st_zh || r.st_zh==='verificato') ? '' : `<span class="badge ${{r.st_zh==='mancante'?'miss':'warn'}}">${{esc(r.st_zh)}}</span>`;
    const zhFlags = (r.zh_flags && r.zh_flags.length) ? `<div class="note">${{r.zh_flags.map(esc).join(' · ')}}</div>` : '';
    const en = r.en ? `<div class="en">${{esc(r.en)}}</div>` : `<div class="en missing">English body not recovered from source for this entry (see report). Title from Brill 2022 TOC/extraction when available.</div>`;
    const qh = q.length>=2 ? q : '';
    card.innerHTML = `
      <figure>
        <a href="${{r.img}}" target="_blank" rel="noopener"><img loading="lazy" src="${{r.img}}" alt="Zhigong tu entry ${{r.n}}: ${{esc(r.zh_t)}} / ${{esc(r.en_t)}}" width="800" height="1200"></a>
      </figure>
      <div>
        <div class="sec-label">${{esc(r.sec)}}</div>
        <div class="meta">#${{r.n}} · scroll ${{esc(r.sc)}} · ${{r.sn}}/…</div>
        <h2 class="zh-t">${{hi(r.zh_t,qh)}}${{zhBadge}}</h2>
        <p class="en-t">${{hi(r.en_t,qh)}}${{enBadge}}</p>
        <div class="cols">
          <div class="block"><h3>Chinese 圖說</h3><div class="zh">${{qh?hi(r.zh,qh):esc(r.zh) || '<span class="missing">(no text in source)</span>'}}</div>${{zhFlags}}</div>
          <div class="block"><h3>English (Brill 2022)</h3>${{en}}</div>
        </div>
      </div>`;
    list.appendChild(card);
  }}
  const total=STATE.filtered.length;
  $('stat').textContent = total===STATE.all.length ? `${{total}} entries` : `${{total}} / ${{STATE.all.length}} entries`;
  $('more').hidden = STATE.limit >= total;
  $('more').textContent = `Show more (${{Math.min(total-STATE.limit, 40)}} of ${{total-STATE.limit}} remaining)`;
}}
function apply(){{
  const q=norm(STATE.q.trim());
  const sec=STATE.sec;
  STATE.filtered = STATE.all.filter(r=>{{
    if(sec && r.sec!==sec) return false;
    if(!q) return true;
    const hay = [r.n+'', r.zh_t, r.zh, r.en_t, r.en].join('\\n').toLowerCase();
    return hay.includes(q);
  }});
  STATE.limit = 40;
  render();
  const u=new URL(location.href);
  if(STATE.q) u.searchParams.set('q',STATE.q); else u.searchParams.delete('q');
  if(sec) u.searchParams.set('sec',sec); else u.searchParams.delete('sec');
  history.replaceState(null,'',u);
}}
async function init(){{
  const res = await fetch('data/corpus.json');
  STATE.all = await res.json();
  const sel=$('sec');
  const seen=new Set();
  for(const r of STATE.all){{ if(!seen.has(r.sec)){{ seen.add(r.sec); const o=document.createElement('option'); o.value=r.sec; o.textContent=r.sec; sel.appendChild(o); }} }}
  const p=new URL(location.href).searchParams;
  STATE.q=p.get('q')||''; STATE.sec=p.get('sec')||'';
  $('q').value=STATE.q; $('sec').value=STATE.sec;
  $('q').addEventListener('input', e=>{{STATE.q=e.target.value; apply();}});
  $('sec').addEventListener('change', e=>{{STATE.sec=e.target.value; apply();}});
  $('more').addEventListener('click', ()=>{{STATE.limit+=40; render();}});
  apply();
  if(location.hash && location.hash.startsWith('#e')){{
    const el=document.querySelector(location.hash); if(el) el.scrollIntoView({{block:'start'}});
  }}
}}
init().catch(e=>{{ $('stat').textContent='Failed to load corpus.'; console.error(e); }});
</script>
</body>
</html>"""
    (OUT/'index.html').write_text(page, encoding='utf-8')
    (OUT/'robots.txt').write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding='utf-8')
    (OUT/'sitemap.xml').write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>{SITE_URL}/</loc></url>
</urlset>
""", encoding='utf-8')
    print(f"built {len(slim)} entries -> {OUT}")

if __name__ == '__main__':
    build()
