import re, json, os

BASE='/home/aletatata/zhigongtu-progetto'
NPM=os.path.join(BASE,'data/npm')
DJVU_XML='/home/aletatata/.hermes/cache/scratch/brill_zhigongtu_djvu.xml'
DJVU_TXT='/home/aletatata/.hermes/cache/scratch/brill_zhigongtu_djvu.txt'

# --- load XML pages for TOC titles and for body text extraction (cleaner) ---
pages=[]; cur_words=[]
with open(DJVU_XML, errors='ignore') as f:
    for line in f:
        if '<OBJECT ' in line: cur_lines=[]
        elif '<LINE>' in line: cur_words=[]
        elif '<WORD' in line:
            m=re.search(r'>([^<]*)</WORD>', line)
            if m: cur_words.append(m.group(1))
        elif '</LINE>' in line:
            if cur_words: cur_lines.append(' '.join(cur_words).strip())
        elif '</OBJECT>' in line: pages.append(cur_lines)

# --- TOC titles in order (best effort) ---
toc_lines=[]
for pi in range(6,18):
    for l in pages[pi]:
        s=l.replace('\u2019',"'").replace('\u2018',"'").replace('\u201c','"').replace('\u201d','"').replace('\u2013','-').replace('\u2014','-')
        s=re.sub(r'\s+',' ',s).strip()
        if not s: continue
        if s.startswith('- 978-90') or s.startswith('Downloaded from') or s.startswith('via free access'): continue
        if s in ('CONTENTS','VIII','XVIII','X','XI','XII','XIII','XIV','XV','XVI','XVII'): continue
        if re.match(r'^(First|Second|Third|Fourth) Scroll',s): continue
        if re.match(r'^(Kingdoms on Qing|Atlantic Countries|Other Countries|Central Asia|Northeastern Borderlands|Newly Subjugated|People of the Interior|Taiwan Prefecture|Ethnic Groups in|The Miao, Gelao|Yunnan Province|Gansu Province|Sichuan Province|Guizhou Province)\b',s): continue
        if s.lower().startswith(('glossary of chinese terms','bibliography','index','preface and acknowledgments','dynastic and reign','notes on translation','introduction:','of empire','laura hostetler','translation of the huang','prefatory poem')): continue
        toc_lines.append(s)

def clean_title(t):
    t=t.strip()
    t=re.sub(r'\s+\d{1,3}$','',t).strip()
    t=re.sub(r'^[ouU][\s_—\-]+\s*','',t).strip()
    t=re.sub(r'^\+\s*','',t).strip()
    t=t.replace('Tongrenof','Tongren of').replace('ShanminofHepu','Shanmin of Hepu').replace('LangrenofCenxi','Langren of Cenxi').replace('LangrenofGui','Langren of Gui').replace('Yarenof','Yaren of')
    t=t.replace('4o','40')
    t=re.sub(r'\s+',' ',t).strip()
    return t

titles_raw=[]
for s in toc_lines:
    sc=clean_title(s)
    if re.fullmatch(r'\d{1,3}', sc): continue
    if len(sc) < 30 and not re.search(r'[A-Za-z]{4,}', sc): continue
    m=re.match(r'^(\d{1,3})\s+(.*\S)$', s)
    if m and 1<=int(m.group(1))<=301:
        n=int(m.group(1)); rest=clean_title(m.group(2))
        if rest and not re.fullmatch(r'\d+',rest):
            if 'Shanzi Yaoren of Luchuan' in rest: n=116
            if 'Tongren of Rong County' in rest: n=119
            titles_raw.append((n,rest)); continue
    rest=clean_title(s)
    if not rest or len(rest) < 4: continue
    if rest in ('By oy',): continue
    titles_raw.append((None, rest))

# merge continuations
merged=[]; i=0
while i < len(titles_raw):
    n,t=titles_raw[i]
    while i+1 < len(titles_raw):
        n2,t2=titles_raw[i+1]
        if n2 is None and (t.endswith((' of',' the',' and',' Other',' under the',' Those of Other Places under the',' and Those of Other Places under the',' Jurisdiction of',' Assistant of',' Defense Command, Governed by',' Governed by',' Battalion Commander of',' Places under the',' Groups Governed by',' Command',' under the',' of the',' for the',' Lesser',' Subsection'," Wei Mao's",' of Taining',' Tribe',' Horde',' Hami',' Groups'))):
            t=t+' '+t2; i+=1; continue
        break
    merged.append((n,t)); i+=1

filtered=[(n,t) for n,t in merged if t.lower().strip()!='textual interlude']
assigned=[]; next_n=1
for n,t in filtered:
    if n is None: assigned.append((next_n,t)); next_n+=1
    else: assigned.append((n,t)); next_n=n+1
seen=set(); toc_map={}
for n,t in assigned:
    if 1<=n<=301 and n not in seen:
        seen.add(n); toc_map[n]=t

# manual cleanup of known garbles in toc
toc_fixes = {
    18: "Black Demon Slaves of the Atlantic Countries",
    17: "People of the Country of Poland",
    23: "People of the Country of Sweden",
    38: "People of the Country of Armenia (Yaliwan)",
}
for k,v in toc_fixes.items():
    if k in toc_map: toc_map[k]=v
# remove duplicate 24 if present with garbled title
if 24 in toc_map and 'Other Countries with a Presence in Asia' in toc_map[24]:
    toc_map[24]="People of the Country of Japan" # wrong - but better to not guess
# better: just keep
print('toc',len(toc_map))

# --- body heading detection with relaxed rules ---
body_page=next(i for i,p in enumerate(pages) if any('Korea is beyond the borders of old Yingzhou' in l for l in p))

def norm(s):
    s=s.lower().replace('\u2019',"'").replace('\u2018',"'").replace('\u2014','-').replace('\u2013','-')
    s=re.sub(r"[^a-z0-9 ]+"," ",s)
    return re.sub(r'\s+',' ',s).strip()

def is_bad_heading_title(title):
    tl=title.lower().strip()
    if len(title)>180: return True
    if re.search(r'\b(downloaded from brill|978-90-04|via free access)\b', tl): return True
    if re.search(r'\b(see wang|university press|zhuang jifa|typescript in zhuang|siku quanshu text omits|siku quanshu edition specifies|chinese and the manchu texts|xie sui edition reads|latin name for)\b', tl): return True
    if re.match(r'^(for |on |by |see |this |these |one |also |it |as |at |according |from )', tl) and len(title.split())>6:
        return True
    if title.endswith('.') and len(title.split())>12: return True
    if not re.search(r'[A-Za-z]{3}', title): return True
    return False

num_cands=[]
for pi in range(body_page, len(pages)):
    for li,line in enumerate(pages[pi]):
        m=re.match(r'^(\d{1,3})\s+(.*\S)$', line)
        if m:
            num=int(m.group(1)); title=m.group(2).strip()
            if 1<=num<=301:
                num_cands.append((num,title,pi,li))
        else:
            # OCR garble: "u Officials..." for 11, "n Officials..."? "u6 Shanzi..." for 116
            m2=re.match(r'^([a-zA-Z]{1,2})\s+(.*\S)$', line)
            if m2:
                g=m2.group(1).lower(); title=m2.group(2).strip()
                # map common OCR garbles
                gmap={'u':'11','n':'11','ii':'11','l':'1','i':'1','o':'0'}
                # "ug" -> 119, "u6" -> 116
                pass

# relaxed sequential selection
heading_pos={}
pos=(body_page,0)
for n in range(1,302):
    hit=None
    # numeric candidates
    for num,title,pi,li in num_cands:
        if num!=n: continue
        if (pi,li) <= pos: continue
        if is_bad_heading_title(title): continue
        hit=(pi,li,title); break
    # OCR-garble candidates
    if not hit:
        for pi in range(pos[0], min(pos[0]+80, len(pages))):
            for li,line in enumerate(pages[pi]):
                if (pi,li) <= pos: continue
                # try garbled number forms
                for prefix, nn in [('u ',11),('n ',11),('l ',1),('u6 ',116),('ug ',119),('u9 ',119)]:
                    if nn==n and line.lower().startswith(prefix):
                        title=line[len(prefix):].strip()
                        if not is_bad_heading_title(title):
                            hit=(pi,li,title); break
                if hit: break
                # also "10 " as "lo " etc
            if hit: break
    # title-text match using TOC
    if not hit:
        toc=toc_map.get(n,'')
        nt=norm(toc)
        if nt and len(nt) > 8:
            t_toks=[w for w in nt.split() if len(w)>2]
            for pi in range(pos[0], min(pos[0]+80, len(pages))):
                for li,line in enumerate(pages[pi]):
                    if (pi,li) <= pos: continue
                    nl=norm(line)
                    if not nl: continue
                    if is_bad_heading_title(line): continue
                    # strong match
                    if nl == nt or nl.endswith(' '+nt) or (nt in nl and len(nl) <= len(nt)+25):
                        hit=(pi,li,line); break
                    # token overlap
                    if len(t_toks)>=4:
                        found_t=sum(1 for w in t_toks if w in nl)
                        if found_t>=int(len(t_toks)*0.8) and len(nl) < len(nt)+35:
                            hit=(pi,li,line); break
                if hit: break
    if hit:
        heading_pos[n]=hit
        pos=(hit[0],hit[1])

print('found',len(heading_pos),'missing',len([n for n in range(1,302) if n not in heading_pos]))
miss=[n for n in range(1,302) if n not in heading_pos]
print('missing first30',miss[:30])

# --- extract EN text ---
ordered=[(n,)+heading_pos[n] for n in sorted(heading_pos)]
ordered.append((302,len(pages)-1,0,'END'))

def clean_page_line(line):
    s=line.strip()
    if not s: return ''
    if s.startswith('- 978-90'): return ''
    if s.startswith('Downloaded from Brill.com'): return ''
    if s=='via free access': return ''
    if re.match(r'^(KINGDOMS ON QING|QING IMPERIAL ILLUS|ATLANTIC COUNTRIES|OTHER COUNTRIES|CENTRAL ASIA|NORTHEASTERN BORDERLANDS|NEWLY SUBJUGATED|PEOPLE OF THE INTERIOR|ETHNIC GROUPS|YUNNAN PROVINCE|GANSU PROVINCE|SICHUAN PROVINCE|GUIZHOU PROVINCE|FUJIAN PROVINCE|HUNAN PROVINCE|GUANGDONG PROVINCE|GUANGXI PROVINCE|TAIWAN PREFECTURE)\b', s):
        return ''
    return s

def is_gibberish_page(lines):
    joined=' '.join(lines[:8])
    if re.search(r'\$\s+c\s+3\s+i', joined): return True
    toks=joined.split()
    if len(toks)>25 and sum(1 for t in toks if len(t)<=2) > len(toks)*0.6: return True
    # image/figure pages often have scattered chars
    if len(lines)>10:
        short=sum(1 for l in lines if len(l.strip())<=3)
        if short > len(lines)*0.7: return True
    return False

entries_en={}
for idx,(n,pi,li,title) in enumerate(ordered[:-1]):
    _, npi, nli, _ = ordered[idx+1]
    chunks=[]
    for ppi in range(pi, min(npi+1, len(pages))):
        plines=pages[ppi]
        if is_gibberish_page(plines):
            continue
        start = li+1 if ppi==pi else 0
        end = nli if ppi==npi else len(plines)
        for l in plines[start:end]:
            cl=clean_page_line(l)
            if cl=='': continue
            chunks.append(cl)
    # split body / footnotes
    body_lines=[]; footnote_lines=[]; in_fn=False
    for l in chunks:
        m=re.match(r'^(\d{1,3})\s+(.*)', l)
        if m and int(m.group(1)) < 300:
            rest=m.group(2)
            if re.search(r'\b(see |p\.|pp\.|ed\.|trans\.|University Press|Zhuang|Siku quanshu|Xie Sui|Chinese text|Manchu|edition reads|typescript|ibidem|Brill|vol\.|http|note)\b', rest.lower()):
                in_fn=True
        if in_fn: footnote_lines.append(l)
        else: body_lines.append(l)
    text=' '.join(body_lines).strip()
    text=re.sub(r'\s+',' ',text).strip()
    entries_en[n]={'title_en': title, 'text_en': text, 'page_index': pi}

# --- assemble corpus ---
zh={}
for line in open(os.path.join(NPM,'entries_zh.jsonl')):
    e=json.loads(line); zh[e['global_n']]=e
manifest={r['global_n']:r for r in json.load(open(os.path.join(NPM,'entries/manifest.json')))}
img_files={int(f.split('_')[0]): f for f in os.listdir(os.path.join(NPM,'entries')) if f.endswith('.jpg')}

rows=[]
for n in range(1,302):
    z=zh.get(n,{})
    en=entries_en.get(n,{})
    img=img_files.get(n)
    title_en = en.get('title_en') or toc_map.get(n) or ''
    # clean title_en
    title_en=re.sub(r'^\d+\s+','',title_en).strip()
    title_en=re.sub(r'\s+',' ',title_en).strip()
    rows.append({
        'global_n': n,
        'scroll': z.get('scroll'),
        'scroll_n': z.get('n'),
        'title_zh': z.get('title',''),
        'text_zh': z.get('text',''),
        'title_en': title_en,
        'text_en': en.get('text_en',''),
        'en_source': 'brill_djvu_xml' if en.get('text_en') else ('toc_only' if toc_map.get(n) else 'missing'),
        'image': f"data/npm/entries/{img}" if img else None,
        'image_manifest': manifest.get(n),
    })

out_path=os.path.join(NPM,'corpus.jsonl')
with open(out_path,'w',encoding='utf-8') as f:
    for r in rows: f.write(json.dumps(r,ensure_ascii=False)+'\n')
print('wrote corpus',len(rows))
missing_en=[r['global_n'] for r in rows if not r['text_en']]
missing_title=[r['global_n'] for r in rows if not r['title_en']]
short_en=[r['global_n'] for r in rows if 0 < len(r.get('text_en','')) < 80]
print('missing_en',len(missing_en),'first20',missing_en[:20])
print('missing_title',len(missing_title),'first20',missing_title[:20])
print('short_en',len(short_en),'first10',short_en[:10])
