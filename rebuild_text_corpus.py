#!/usr/bin/env python3
"""Deterministic rebuild of ZH+EN text corpus for Zhigongtu Xie Sui.

Sources (canonical, no OCR/generation):
- ZH: NPM catalogue 《圖說》 text as saved in data/npm/page_{cid}.txt
      (extracted earlier from digitalarchive.npm.gov.tw; NPM was 403 on 2026-12-21
      recheck so no re-download; no other edition substituted).
- EN: Brill 2022 OA djvu XML/TXT (IA qing-illustrations-tributary-peoples),
      DOI 10.1163/9789004503656, CC BY-NC-ND 4.0.

Mechanical normalizations only: whitespace collapse, end-of-line hyphen rejoin,
Brill download/header/footer line removal, image-gibberish page skip.
No LLM text generation/correction/completion.
"""
from __future__ import annotations
import json, re, statistics
from pathlib import Path

BASE = Path(__file__).resolve().parent
NPM = BASE / 'data' / 'npm'
SCRATCH = Path('/home/aletatata/.hermes/cache/scratch')
DJVU_XML = SCRATCH / 'brill_zhigongtu_djvu.xml'
DJVU_TXT = SCRATCH / 'brill_zhigongtu_djvu.txt'
OUT = NPM / 'corpus.jsonl'
REPORT = NPM / 'en_parse_report.json'
TODAY = '2026-12-21'

CN_DIGITS = {"〇":0,"零":0,"一":1,"二":2,"三":3,"四":4,"五":5,"六":6,"七":7,"八":8,"九":9}
CN_UNITS = {"十":10,"百":100}
REGION_HINTS = ("省","關東","盛京","吉林","黑龍江","福建","湖南","廣東","廣西","甘肅","四川","雲南","貴州","西藏","新疆","蒙古")
TITLE_SPLIT_FIXES = {("1616",53):(3,3),("1616",54):(3,None),("1617",25):(2,2),("1619",37):(2,2)}

def cn2int(s):
    total, cur = 0, 0
    for ch in s.strip():
        if ch in CN_DIGITS: cur = CN_DIGITS[ch]
        elif ch in CN_UNITS:
            unit = CN_UNITS[ch]
            if cur == 0: cur = 1
            total += cur * unit; cur = 0
        else:
            raise ValueError(ch)
    return total + cur

def parse_zh():
    rows=[]; counts={}
    for cid in ("1616","1617","1618","1619"):
        t = (NPM / f'page_{cid}.txt').read_text(encoding='utf-8')
        i0 = t.find("圖說")
        if i0 < 0: raise RuntimeError('no 圖說 marker')
        cuts=[len(t)]
        for k in ("印記","作者款識","chevron","網站資料開放","參考資料"):
            j=t.find(k,i0+10)
            if j>0: cuts.append(j)
        block=t[i0:min(cuts)]
        marks=list(re.finditer(r"[（(]\s*([一二三四五六七八九十百〇零]+)\s*[)）]", block))
        rows_s=[]
        for i,m in enumerate(marks):
            n=cn2int(m.group(1))
            start=m.end(); end=marks[i+1].start() if i+1 < len(marks) else len(block)
            body=re.sub(r"\s+","",block[start:end])
            if not body or body.startswith("卷") or body.startswith("清謝遂"):
                continue
            parts=body.split("。")
            region=None
            if len(parts) > 1 and (parts[0].endswith("省") or parts[0] in REGION_HINTS):
                region=parts[0]; title=parts[1]; text="。".join(parts[2:]).strip("。"); title_idx=1
            else:
                title=parts[0]; text="。".join(parts[1:]).strip("。"); title_idx=0
            fix=TITLE_SPLIT_FIXES.get((cid,n))
            if fix:
                tcount,tstart=fix
                title="。".join(parts[title_idx:title_idx+tcount]).strip()
                text="" if tstart is None else "。".join(parts[title_idx+tstart:]).strip("。")
            rows_s.append({"scroll":cid,"n":n,"region":region,"title":title.strip(),"text":text})
        counts[cid]=len(rows_s)
        if [r['n'] for r in rows_s] != list(range(1,len(rows_s)+1)):
            raise RuntimeError(f'ZH sequence issue {cid}')
        rows.extend(rows_s)
    for i,r in enumerate(rows,1): r['global_n']=i
    return rows, counts

# -------- EN helpers --------

def load_pages(xml_path):
    pages=[]; cur_words=[]; cur_lines=[]
    with open(xml_path, errors='ignore') as f:
        for line in f:
            if '<OBJECT ' in line:
                cur_lines=[]
            elif '<LINE>' in line:
                cur_words=[]
            elif '<WORD' in line:
                m=re.search(r'>([^<]*)</WORD>', line)
                if m: cur_words.append(m.group(1))
            elif '</LINE>' in line:
                if cur_words: cur_lines.append(' '.join(cur_words).strip())
            elif '</OBJECT>' in line:
                pages.append(cur_lines)
    return pages

def norm(s):
    s=s.lower().replace('\u2019',"'").replace('\u2018',"'").replace('\u201c','"').replace('\u201d','"')
    s=s.replace('\u2014','-').replace('\u2013','-')
    s=re.sub(r"[^a-z0-9 ]+"," ",s)
    return re.sub(r'\s+',' ',s).strip()

def clean_title(t):
    t=t.strip()
    t=re.sub(r'\s+\d{1,3}$','',t).strip()
    t=re.sub(r'^[ouU][\s_—\-]+\s*','',t).strip()
    t=re.sub(r'^\+\s*','',t).strip()
    t=t.replace('Tongrenof','Tongren of').replace('ShanminofHepu','Shanmin of Hepu')
    t=t.replace('LangrenofCenxi','Langren of Cenxi').replace('LangrenofGui','Langren of Gui').replace('Yarenof','Yaren of')
    t=t.replace('4o','40')
    return re.sub(r'\s+',' ',t).strip()

def build_toc_titles(pages):
    raw=[]
    for pi in range(6,18):
        for l in pages[pi]:
            s=l.replace('\u2019',"'").replace('\u2018',"'").replace('\u201c','"').replace('\u201d','"').replace('\u2013','-').replace('\u2014','-')
            s=re.sub(r'\s+',' ',s).strip(); raw.append(s)
    lines=[]
    for s in raw:
        if not s: continue
        if s.startswith('- 978-90') or s.startswith('Downloaded from') or s.startswith('via free access'): continue
        if s in ('CONTENTS','VIII','XVIII','X','XI','XII','XIII','XIV','XV','XVI','XVII'): continue
        if re.match(r'^(First|Second|Third|Fourth) Scroll',s): continue
        if re.match(r'^(Kingdoms on Qing|Atlantic Countries|Other Countries|Central Asia|Northeastern Borderlands|Newly Subjugated|People of the Interior|Taiwan Prefecture|Ethnic Groups in|The Miao, Gelao|Yunnan Province|Gansu Province|Sichuan Province|Guizhou Province)\b',s): continue
        if s.lower().startswith(('glossary of chinese terms','bibliography','index','preface and acknowledgments','dynastic and reign','notes on translation','introduction:','of empire','laura hostetler','translation of the huang','prefatory poem')): continue
        lines.append(s)
    titles=[]
    for s in lines:
        sc=clean_title(s)
        if re.fullmatch(r'\d{1,3}', sc): continue
        if len(s) < 30 and not re.search(r'[A-Za-z]{4,}', s): continue
        m=re.match(r'^(\d{1,3})\s+(.*\S)$', s)
        if m and 1<=int(m.group(1))<=301:
            rest=m.group(2).strip(); rest=re.sub(r'\s+\d{1,3}$','',rest).strip()
            if not rest or re.fullmatch(r'\d+',rest): continue
            titles.append(clean_title(rest)); continue
        title=clean_title(s)
        if not title or len(title) < 4 or title in ('By oy',): continue
        titles.append(title)
    # merge continuations
    merged=[]; i=0
    while i < len(titles):
        t=titles[i]
        while i+1 < len(titles):
            t2=titles[i+1]
            if t.endswith((' of',' the',' and',' Other',' under the',' Those of Other Places under the',' and Those of Other Places under the',' Jurisdiction of',' Assistant of',' Defense Command, Governed by',' Governed by',' Battalion Commander of',' Places under the',' Groups Governed by',' Command',' under the',' of the',' for the',' Lesser',' Subsection'," Wei Mao's",' of Taining',' Tribe',' Horde',' Hami',' Groups',' County,',' Department',' Prefecture',' Subprefecture',' Gao\'s')):
                if t2.lower().strip()=='textual interlude': break
                t=t+' '+t2; i+=1; continue
            break
        merged.append(t); i+=1
    out=[]
    for t in merged:
        tl=t.lower().strip()
        if tl in ('textual interlude','contents','xviii contents'): continue
        t=re.sub(r'\s+',' ',t).strip()
        if t == "People of the Country of Sweden 75 Other Countries with a Presence in Asia":
            out.append("People of the Country of Sweden"); continue
        if t == "People of the Country of Armenia (Yaliwan) 103 Central Asia":
            out.append("People of the Country of Armenia (Yaliwan)"); continue
        if t.startswith('17. '): t=t[4:]
        if t == "Demon Slaves of the Atlantic Countries": t="Black Demon Slaves of the Atlantic Countries"
        if out and out[-1]==t: continue
        out.append(t)
    # fix merged lines (source-derived splits from same TOC)
    replacements = [
        ("Songjia Miao under the Jurisdiction of Guiyang Prefecture Jiugu Miao of Qingping County",
         ["Songjia Miao under the Jurisdiction of Guiyang Prefecture", "Jiugu Miao of Qingping County"]),
        ("Gulin Miao of Dingfan Department Luohan Miao of Liping Prefecture Zijiang Miao of Duyun, Pingyue, and Other Places",
         ["Gulin Miao of Dingfan Department", "Luohan Miao of Liping Prefecture", "Zijiang Miao of Duyun, Pingyue, and Other Places"]),
        ("Kemeng Guyang Miao of Guangshun Department Luoluo of Weining Department in Dading Prefecture Hei Luoluo of Weining Department in Dading Prefecture Bai Luoluo of Dading, Anshun, and Other Places",
         ["Kemeng Guyang Miao of Guangshun Department", "Luoluo of Weining Department in Dading Prefecture", "Hei Luoluo of Weining Department in Dading Prefecture", "Bai Luoluo of Dading, Anshun, and Other Places"]),
        ("Pipao Gelao of Pingyuan Department Guoquan Gelao of Pingyuan Department Gedou of Zhenyuan, Shibing, and Other Places",
         ["Pipao Gelao of Pingyuan Department", "Guoquan Gelao of Pingyuan Department", "Gedou of Zhenyuan, Shibing, and Other Places"]),
        ("Bafan of Dingfan Department Liu Ezi under the Jurisdiction of Dading Prefecture Boren under the Jurisdiction of Pu'an Department XVIII CONTENTS",
         ["Bafan of Dingfan Department", "Liu Ezi under the Jurisdiction of Dading Prefecture", "Boren under the Jurisdiction of Pu'an Department"]),
    ]
    expanded=[]
    for t in out:
        found=False
        for old,news in replacements:
            if t==old:
                expanded.extend(news); found=True; break
        if not found: expanded.append(t)
    expanded=[re.sub(r'\s+6n$','',t).strip() for t in expanded if t.lower().strip() not in ('xviii contents','contents')]
    # remove duplicate Armenia caused by TOC page break
    dedup2=[]
    for t in expanded:
        if dedup2 and dedup2[-1]==t: continue
        dedup2.append(t)
    # The TOC had a stray "CONTENTS Fourth Scroll..." merged line? handle
    dedup2=[t for t in dedup2 if not t.startswith('CONTENTS ')]
    return {i+1:t for i,t in enumerate(dedup2)}

MANUAL_TOC = {
 1:"Officials of the Country of Korea",2:"People of the Country of Korea",3:"Officials of the Country of Ryukyu",4:"People of the Country of Ryukyu",
 5:"Officials of the Country of Annam (Vietnam)",6:"People of the Country of Annam (Vietnam)",7:"Laji of the Country of Annam (Vietnam)",
 8:"Officials of the Country of Siam (Xianluo)",9:"People of the Country of Siam (Xianluo)",10:"People of the Country of Sulu (the Sulu Archipelago)",
 11:"Officials of the Country of Nanzhang (Laos)",12:"Laowo of the Country of Nanzhang (Laos)",13:"People of the Country of Miandian (Myanmar)",
 69:"Xianmaiyandi, Headman of Zhengqian",70:"Xian’ganghong, Headman of Jinghai",
}

def get_toc(pages):
    toc = build_toc_titles(pages)
    # apply small manual patches for known TOC parsing artifacts (source-verified)
    for n,t in MANUAL_TOC.items(): toc[n]=t
    # sanity: ensure 1-301
    return {n:toc.get(n,'') for n in range(1,302)}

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

def is_gibberish_page(lines):
    joined=' '.join(lines[:8])
    if re.search(r'\$\s+c\s+3\s+i', joined): return True
    toks=joined.split()
    if len(toks)>25 and sum(1 for t in toks if len(t)<=2) > len(toks)*0.6: return True
    if len(lines)>10:
        short=sum(1 for l in lines if len(l.strip())<=3)
        if short > len(lines)*0.7: return True
    return False

def clean_page_line(line):
    s=line.strip()
    if not s: return ''
    if s.startswith('- 978-90'): return ''
    if s.startswith('Downloaded from Brill.com'): return ''
    if s=='via free access': return ''
    if re.match(r'^(KINGDOMS ON QING|QING IMPERIAL ILLUS|ATLANTIC COUNTRIES|OTHER COUNTRIES|CENTRAL ASIA|NORTHEASTERN BORDERLANDS|NEWLY SUBJUGATED|PEOPLE OF THE INTERIOR|ETHNIC GROUPS|YUNNAN PROVINCE|GANSU PROVINCE|SICHUAN PROVINCE|GUIZHOU PROVINCE|FUJIAN PROVINCE|HUNAN PROVINCE|GUANGDONG PROVINCE|GUANGXI PROVINCE|TAIWAN PREFECTURE)\b', s):
        return ''
    return s

def mechanical_clean(text):
    if not text: return text
    # rejoin hyphenated line breaks: "sub- missions" -> "submissions" when next starts lowercase
    t = re.sub(r"([A-Za-z])-\s+([a-z])", lambda m: m.group(1)+m.group(2), text)
    t = re.sub(r'[ \t]+', ' ', t)
    t = re.sub(r' *\n *', '\n', t)
    t = re.sub(r'\n{3,}', '\n\n', t)
    t = re.sub(r' +([,.;:])', r'\1', t)
    return t.strip()

def find_headings(pages, toc_by_n):
    body_page=next(i for i,p in enumerate(pages) if any('Korea is beyond the borders of old Yingzhou' in l for l in p))
    # collect numbered candidates
    num_cands=[]
    for pi in range(body_page, len(pages)):
        for li,line in enumerate(pages[pi]):
            m=re.match(r'^(\d{1,3})\s+(.*\S)$', line)
            if m:
                num=int(m.group(1)); title=m.group(2).strip()
                if 1<=num<=301:
                    num_cands.append((num,title,pi,li))
    heading_pos={}; pos=(body_page,0)
    for n in range(1,302):
        hit=None
        # 1) numbered heading match
        for num,title,pi,li in num_cands:
            if num!=n or (pi,li) <= pos: continue
            if is_bad_heading_title(title): continue
            hit=(pi,li,title,'num'); break
        # 2) OCR-garbled number
        if not hit:
            for pi in range(pos[0], min(pos[0]+160, len(pages))):
                for li,line in enumerate(pages[pi]):
                    if (pi,li) <= pos: continue
                    for prefix, nn in [('u ',11),('n ',11),('1o ',10),('lo ',10),('io ',10),('u6 ',116),('n6 ',116),('ug ',119),('n9 ',119),('ll ',11)]:
                        if nn==n and line.lower().startswith(prefix):
                            title=line[len(prefix):].strip()
                            if not is_bad_heading_title(title): hit=(pi,li,title,'garbled_num'); break
                    if hit: break
                if hit: break
        # 3) title-text match (normalized) using TOC
        if not hit:
            toc=toc_by_n.get(n,'')
            nt=norm(toc)
            if nt and len(nt)>8:
                t_toks=[w for w in nt.split() if len(w)>2]
                for pi in range(pos[0], min(pos[0]+160, len(pages))):
                    for li,line in enumerate(pages[pi]):
                        if (pi,li) <= pos: continue
                        nl=norm(line)
                        if not nl or is_bad_heading_title(line): continue
                        if nl==nt or (nt in nl and len(nl) <= len(nt)+35):
                            hit=(pi,li,line,'title_match'); break
                        if len(t_toks)>=4:
                            found_t=sum(1 for w in t_toks if w in nl)
                            if found_t>=max(4, int(len(t_toks)*0.8)) and len(nl) < len(nt)+50:
                                hit=(pi,li,line,'title_match'); break
                    if hit: break
        # 4) looser title match for short titles
        if not hit:
            toc=toc_by_n.get(n,'')
            nt=norm(toc)
            if nt and 4 <= len(nt.split()) <= 6:
                t_toks=[w for w in nt.split() if len(w)>2]
                for pi in range(pos[0], min(pos[0]+160, len(pages))):
                    for li,line in enumerate(pages[pi]):
                        if (pi,li) <= pos: continue
                        nl=norm(line)
                        if not nl or is_bad_heading_title(line): continue
                        found_t=sum(1 for w in t_toks if w in nl)
                        if len(t_toks)>=3 and found_t==len(t_toks) and len(nl) < len(nt)+60:
                            hit=(pi,li,line,'title_match_loose'); break
                    if hit: break
        if hit:
            heading_pos[n]={'pi':hit[0],'li':hit[1],'title':hit[2],'method':hit[3]}
            pos=(hit[0],hit[1])
    return heading_pos, body_page

def extract_en(pages, heading_pos):
    ordered=[(n,heading_pos[n]) for n in sorted(heading_pos)]
    ordered.append((302,{'pi':len(pages)-1,'li':0,'title':'END','method':'end'}))
    out={}
    for idx,(n,info) in enumerate(ordered[:-1]):
        _, nxt = ordered[idx+1]
        pi,li = info['pi'], info['li']
        npi,nli = nxt['pi'], nxt['li']
        chunks=[]; in_fn=False
        for ppi in range(pi, min(npi+1, len(pages))):
            plines=pages[ppi]
            if is_gibberish_page(plines):
                continue
            start = li+1 if ppi==pi else 0
            end = nli if ppi==npi else len(plines)
            for l in plines[start:end]:
                cl=clean_page_line(l)
                if cl=='': continue
                if re.match(r'^(Glossary of Chinese Terms|Bibliography|Index)\s*$', cl.strip()):
                    in_fn=True; break
                m=re.match(r'^(\d{1,3})\s+(.*)', cl)
                if m and int(m.group(1)) < 400:
                    rest=m.group(2)
                    if re.search(r'\b(see |p\.|pp\.|ed\.|trans\.|University Press|Zhuang,? Xie Sui|Siku quanshu|Xie Sui edition|Chinese text|Manchu|edition reads|typescript|ibidem|Brill|vol\.|https?://)\b', rest, re.I):
                        in_fn=True
                if not in_fn:
                    chunks.append(cl)
        text = mechanical_clean(' '.join(chunks))
        if n==301:
            for marker in ['Glossary of Chinese Terms','Bibliography','Index']:
                k=text.find(marker)
                if k>100: text=text[:k].strip()
        # trim trailing image-gibberish leakage if any (conservative)
        # detect long tail with low alpha ratio
        if len(text) > 400:
            # cut at last paragraph-like break before a very noisy tail
            tail = text[-800:]
            noise = sum(1 for c in tail if not (c.isalnum() or c.isspace() or c in ".,;:()'\"-[]/?!"))
            if noise/ max(1,len(tail)) > 0.12:
                # find a safer cut point
                # look for last sentence-ending punctuation before noisy zone
                cut = text.rfind('. ')
                if cut > len(text)*0.4:
                    maybe=text[:cut+1]
                    # only cut if the removed part is actually noisy
                    removed=text[cut+1:]
                    if len(removed)>200 and sum(1 for c in removed if not (c.isalnum() or c.isspace() or c in ".,;:()'\"-[]/?!"))/max(1,len(removed)) > 0.15:
                        text=maybe.strip()
        title = re.sub(r'^\d+\s+','',info['title']).strip()
        title = re.sub(r'\s+',' ',title).strip()
        out[n]={'title_en':title,'text_en':text,'page_index':info['pi'],'line_index':info['li'],'method':info['method']}
    return out

def fill_missing_from_txt(entries_en, toc_by_n, txt_path):
    """Fallback: locate entry by 'N. Title-like' or title text in djvu txt and extract to next entry."""
    txt = txt_path.read_text(encoding='utf-8', errors='ignore')
    # normalize for search
    def ntxt(s):
        s=s.replace('\u2019',"'").replace('\u2018',"'")
        s=re.sub(r'- 978-90-04-50365-6\s*',' ',s)
        s=re.sub(r'Downloaded from Brill\.com09/09/2022 10:12:04PM\s*',' ',s)
        s=re.sub(r'via free access\s*',' ',s)
        s=re.sub(r'[ \t]+',' ',s)
        return s
    clean_txt = ntxt(txt)
    # find body start
    body_start = clean_txt.find('Officials of the Country of Korea')
    body_start = clean_txt.find('Officials of the Country of Korea', body_start+1) if body_start>=0 else 0
    body = clean_txt[body_start:]

    # build positions by searching for entry headings in order
    positions=[] # (n, pos, title)
    cursor=0
    for n in range(1,302):
        title=toc_by_n.get(n,'')
        ntitle=norm(title)
        toks=[w for w in ntitle.split() if len(w)>2]
        found=None
        # try "N Title" as line
        patterns=[]
        # number + first words
        if toks:
            patterns.append(str(n) + ' ' + ' '.join(toks[:5]))
            patterns.append(str(n) + ' ' + ' '.join(toks[:4]))
            patterns.append(' '.join(toks[:6]))
            patterns.append(' '.join(toks[:5]))
        for pat in patterns:
            if len(pat) < 8: continue
            # search normalized
            patn = norm(pat)
            # search in normalized body from cursor
            # build a normalized sliding search is expensive; use regex on cleaned text
            # simpler: use regex with flexible whitespace
            words=patn.split()
            if len(words) < 2: continue
            rx = r'\b' + r'\s+'.join(re.escape(w) for w in words[:min(7,len(words))])
            m=re.search(rx, body[cursor:cursor+120000], re.I)
            if m:
                found=cursor+m.start()
                break
        if found is not None:
            positions.append((n,found,title))
            cursor=found+20
        else:
            positions.append((n,None,title))
    # extract
    filled=0
    for i,(n,pos,title) in enumerate(positions):
        if n in entries_en and len(entries_en[n].get('text_en','')) >= 60:
            continue
        if pos is None:
            continue
        end = len(body)
        for j in range(i+1,len(positions)):
            if positions[j][1] is not None and positions[j][1] > pos+30:
                end = positions[j][1]
                break
        block = body[pos:end]
        # remove the heading line itself
        lines=block.splitlines()
        # drop first line if it looks like the heading
        if lines:
            first=norm(lines[0])
            tt=norm(title)
            if tt and (tt[:30] in first or first[:30] in tt or first.startswith(str(n)+' ')):
                lines=lines[1:]
        # clean
        cleaned=[]
        in_fn=False
        for l in lines:
            cl=l.strip()
            if not cl: continue
            if cl.startswith('- 978-90') or cl.startswith('Downloaded from Brill.com') or cl=='via free access': continue
            if re.match(r'^(KINGDOMS ON QING|QING IMPERIAL ILLUS|ATLANTIC COUNTRIES|OTHER COUNTRIES|CENTRAL ASIA|NORTHEASTERN BORDERLANDS|NEWLY SUBJUGATED|PEOPLE OF THE INTERIOR|ETHNIC GROUPS|YUNNAN PROVINCE|GANSU PROVINCE|SICHUAN PROVINCE|GUIZHOU PROVINCE|FUJIAN PROVINCE|HUNAN PROVINCE|GUANGDONG PROVINCE|GUANGXI PROVINCE|TAIWAN PREFECTURE)\b', cl):
                continue
            if re.match(r'^(Glossary of Chinese Terms|Bibliography|Index)\s*$', cl):
                break
            m=re.match(r'^(\d{1,3})\s+(.*)', cl)
            if m and int(m.group(1)) < 400:
                rest=m.group(2)
                if re.search(r'\b(see |p\.|pp\.|ed\.|trans\.|University Press|Zhuang|Siku quanshu|Xie Sui|Chinese text|Manchu|edition reads|typescript|ibidem|Brill|vol\.|http)\b', rest, re.I):
                    in_fn=True
            if not in_fn:
                cleaned.append(cl)
        text = mechanical_clean(' '.join(cleaned))
        if n==301:
            for marker in ['Glossary of Chinese Terms','Bibliography','Index']:
                k=text.find(marker)
                if k>100: text=text[:k].strip()
        if len(text) >= 60:
            # only accept if looks like real prose (not TOC/index garbage)
            alpha=sum(c.isalpha() for c in text[:500])
            if alpha < 200:
                continue
            entries_en[n]={'title_en': (entries_en.get(n,{}) or {}).get('title_en') or title,
                           'text_en': text, 'page_index': None, 'line_index': None, 'method':'txt_fallback'}
            filled += 1
    return filled

def main():
    zh_rows, zh_counts = parse_zh()
    pages = load_pages(DJVU_XML)
    toc_by_n = get_toc(pages)
    heading_pos, body_page = find_headings(pages, toc_by_n)
    en = extract_en(pages, heading_pos)
    filled = fill_missing_from_txt(en, toc_by_n, DJVU_TXT)
    print('headings found',len(heading_pos),'txt_fallback_filled',filled,'en_with_text',sum(1 for v in en.values() if v.get('text_en')))

    lens=[len(v['text_en']) for v in en.values() if v.get('text_en')]
    median_len = statistics.median(lens) if lens else 0

    old={}
    if OUT.exists():
        for line in OUT.read_text(encoding='utf-8').splitlines():
            if not line.strip(): continue
            r=json.loads(line); old[r['global_n']]=r

    rows=[]; report_rows=[]
    for z in zh_rows:
        n=z['global_n']
        e=en.get(n,{})
        title_en = e.get('title_en') or toc_by_n.get(n) or (old.get(n,{}) or {}).get('title_en','')
        title_en=re.sub(r'^\d+\s+','',title_en).strip()
        title_en=re.sub(r'\s+',' ',title_en).strip()
        text_en = e.get('text_en','')
        # flag EN
        reasons=[]
        if not title_en: reasons.append('missing_title')
        if not text_en: reasons.append('missing_body')
        else:
            if len(text_en) < 60: reasons.append('very_short_body')
            if median_len>0 and len(text_en) > median_len*3: reasons.append('too_long_vs_median')
            if median_len>0 and len(text_en) < max(60, median_len/3): reasons.append('too_short_vs_median')
            bad=[c for c in text_en if ord(c) < 32 and c not in '\n\t']
            if bad: reasons.append('control_chars')
            if '\ufffd' in text_en: reasons.append('replacement_char')
            gib = sum(1 for c in text_en if not (c.isalnum() or c.isspace() or c in ".,;:()'\"-[]/?!\u2019\u2018\u201c\u201d%"))
            if len(text_en)>0 and gib/len(text_en) > 0.08: reasons.append('high_non_ascii_noise')
            if re.search(r'\$\s+c\s+3\s+i|AEN CES|HERT srH|HEE\s+et\s+MeO', text_en): reasons.append('djvu_garbage_leak')
            if re.search(r'[a-z]-\s+[a-z]', text_en): reasons.append('hyphen_breaks_remaining')
        if 'missing_body' in reasons or 'missing_title' in reasons:
            status_en='mancante' if 'missing_body' in reasons else 'da_controllare'
        elif any(r in reasons for r in ('too_long_vs_median','djvu_garbage_leak','high_non_ascii_noise','control_chars','replacement_char')):
            status_en='da_controllare'
        elif any(r in reasons for r in ('very_short_body','too_short_vs_median','hyphen_breaks_remaining')):
            status_en='estratto'
        else:
            status_en='verificato'

        # ZH status
        zh_reasons=[]
        if not z['title'].strip(): zh_reasons.append('missing_title')
        if not z['text'].strip(): zh_reasons.append('empty_body_title_only_in_source')
        z_bad=[c for c in z['text']+z['title'] if ord(c) < 32 and c not in '\n\t']
        if z_bad: zh_reasons.append('control_chars')
        if '\ufffd' in (z['text']+z['title']): zh_reasons.append('replacement_char')
        if 'missing_title' in zh_reasons: status_zh='da_controllare'
        elif 'empty_body_title_only_in_source' in zh_reasons: status_zh='mancante'
        elif zh_reasons: status_zh='da_controllare'
        else: status_zh='verificato'

        oldr=old.get(n,{})
        old_en = oldr.get('text_en','') or ''
        en_changed = old_en != text_en
        zh_changed = (oldr.get('title_zh','')!=z['title'] or (oldr.get('text_zh','') or '')!=z['text'])
        change_reason=None
        if en_changed:
            if not old_en and text_en: change_reason='en_previously_missing_now_extracted'
            elif old_en and not text_en: change_reason='en_previously_present_now_unresolved_flagged'
            elif len(text_en) > len(old_en)*1.3: change_reason='en_expanded_resegmented'
            elif len(text_en) < len(old_en)*0.7: change_reason='en_shrunk_resegmented'
            else: change_reason='en_resegmented_cleaned'
        if zh_changed:
            zr='zh_reparsed_from_npm_source'
            change_reason=(change_reason+'; '+zr) if change_reason else zr

        row={
            'global_n': n, 'scroll': z['scroll'], 'scroll_n': z['n'],
            'title_zh': z['title'], 'text_zh': z['text'],
            'title_en': title_en, 'text_en': text_en,
            'image': f"data/npm/entries/{n:03d}_{z['scroll']}_{z['n']:02d}.jpg",
            'fonte_zh': 'npm-catalogo-tushuo',
            'fonte_zh_url': f"https://digitalarchive.npm.gov.tw/Collection/Detail/{z['scroll']}?dep=P",
            'fonte_zh_posizione': f"page_{z['scroll']}.txt marker ({z['n']}) / global_n {n}",
            'stato_zh': status_zh,
            'fonte_en': 'brill-2022-oa-djvu',
            'fonte_en_url': 'https://archive.org/details/qing-illustrations-tributary-peoples',
            'fonte_en_posizione': f"djvu.xml page_index={e.get('page_index')} line_index={e.get('line_index')} method={e.get('method','missing')}",
            'stato_en': status_en,
            'en_source': e.get('method','missing'),
            'en_issues': reasons,
            'zh_issues': zh_reasons,
        }
        rows.append(row)
        report_rows.append({
            'n':n,'status_en':status_en,'status_zh':status_zh,'reasons_en':reasons,'reasons_zh':zh_reasons,
            'en_len':len(text_en),'zh_len':len(z['text']),
            'changed': bool(en_changed or zh_changed), 'change_reason': change_reason,
            'old_en_len':len(old_en),'old_zh_len':len(oldr.get('text_zh','') or ''),
            'title_en':title_en,'title_zh':z['title'],
            'en_source':row['en_source'],
        })

    with OUT.open('w',encoding='utf-8') as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False)+'\n')

    en_status_counts={}; zh_status_counts={}
    for r in rows:
        en_status_counts[r['stato_en']]=en_status_counts.get(r['stato_en'],0)+1
        zh_status_counts[r['stato_zh']]=zh_status_counts.get(r['stato_zh'],0)+1
    changed=[r for r in report_rows if r['changed']]
    report={
        'generated': TODAY,
        'sources': {
            'zh': {'id':'npm-catalogo-tushuo','url':'https://digitalarchive.npm.gov.tw/Collection/Detail/1616?dep=P (and 1617-1619)','retrieved':'2026-12-20/21 local saved page_*.txt; NPM HTTP 403 on 2026-12-21 recheck','license':'NPM catalogue text (圖說); painting images PD; NPM digital-image terms apply to images'},
            'en': {'id':'brill-2022-oa-djvu','url':'https://archive.org/details/qing-illustrations-tributary-peoples','doi':'10.1163/9789004503656','retrieved':TODAY,'license':'CC BY-NC-ND 4.0 (Hostetler & Wu, Brill 2022)'}
        },
        'counts': {
            'total': len(rows),
            'zh_titles_present': sum(1 for r in rows if r['title_zh'].strip()),
            'zh_bodies_nonempty': sum(1 for r in rows if r['text_zh'].strip()),
            'en_titles_present': sum(1 for r in rows if r['title_en'].strip()),
            'en_bodies_nonempty': sum(1 for r in rows if r['text_en'].strip()),
            'en_status': en_status_counts,
            'zh_status': zh_status_counts,
            'en_changed_vs_previous': sum(1 for r in report_rows if r['changed'] and 'en_' in (r.get('change_reason') or '')),
            'zh_changed_vs_previous': sum(1 for r in report_rows if r['changed'] and 'zh_' in (r.get('change_reason') or '')),
        },
        'en_median_body_len': median_len,
        'flagged_en': [r for r in report_rows if r['status_en']!='verificato'],
        'flagged_zh': [r for r in report_rows if r['status_zh']!='verificato'],
        'changed_entries': changed,
        'notes': [
            'Mechanical normalizations only: whitespace, end-of-line hyphen rejoin, Brill header/footer/download-line removal, gibberish image-page skip, trailing noisy-tail trim when detected.',
            'No LLM text generation/correction/completion used for EN/ZH content.',
            'NPM catalog not re-downloaded (HTTP 403 on 2026-12-21); local page_*.txt used as canonical NPM source copy.',
            'EN extraction is anchor-sequential from Brill OA djvu XML with txt fallback; unresolved entries flagged, not invented.',
        ],
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

    print('total',len(rows))
    print('zh titles',report['counts']['zh_titles_present'],'zh bodies',report['counts']['zh_bodies_nonempty'])
    print('en titles',report['counts']['en_titles_present'],'en bodies',report['counts']['en_bodies_nonempty'])
    print('en status',en_status_counts)
    print('zh status',zh_status_counts)
    print('changed total',len(changed),'en changed',report['counts']['en_changed_vs_previous'],'zh changed',report['counts']['zh_changed_vs_previous'])

if __name__=='__main__':
    main()
