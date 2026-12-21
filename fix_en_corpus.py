#!/usr/bin/env python3
"""Conservative EN corpus fixer (no text invention).

Keeps existing extracted EN bodies from previous pass (Brill 2022 OA djvu),
fixes only provable wrong title/anchor mapping, re-segments the known bad
entries (9,10,33,51,68,115-119,136-154,194-197,248-258,260,301) using anchor
search in the Brill djvu txt. Entries that cannot be confidently re-segmented
are flagged (status da_controllare/mancante) with reason.

No LLM content generation/correction. Mechanical normalization only.
"""
from __future__ import annotations
import json, re, statistics
from pathlib import Path

BASE=Path(__file__).resolve().parent
NPM=BASE/'data/npm'
SCRATCH=Path('/home/aletatata/.hermes/cache/scratch')
TXT=SCRATCH/'brill_zhigongtu_djvu.txt'
XML=SCRATCH/'brill_zhigongtu_djvu.xml'
OUT=NPM/'corpus.jsonl'
REPORT=NPM/'en_parse_report.json'
OLD=NPM/'corpus.jsonl' # current (old) is read first
TODAY='2026-12-21'

BAD={10,33,51,68,115,116,117,118,119,136,137,138,139,140,141,142,143,144,145,146,147,148,149,150,151,152,153,154,194,195,196,197,248,249,250,251,252,253,254,255,256,257,258,260,301}
# also 9 had gibberish leakage but body starts correctly - flag for cleanup
GIBBERISH={9}

# Source-verified TOC titles for bad/misaligned entries (from Brill djvu XML TOC pages 6-17)
TOC_FIX={
 9:"People of the Country of Siam (Xianluo)",
 10:"People of the Country of Sulu (the Sulu Archipelago)",
 11:"Officials of the Country of Nanzhang (Laos)",
 33:"People of the Country of Luzon (the Philippines)",
 51:"Kyrgyz (Bulute) Headmen",
 68:"Torghud Commoners",
 115:"Pan Yao of Luocheng County",
 116:"Dingban Yao of Xiuren County",
 117:"Guoshan Yao of Qingyuan Prefecture",
 118:"Shanzi Yaoren of Luchuan County",
 119:"Tongren of Xing'an County",
 136:"Malian'chuan and Other Groups of Fanmin Governed by Hou Ruyuan, Local Company Commander of Minzhou",
 137:"Shangxie'ersu and Other Groups of Fanmin Governed by Lu Fengzhu, Local Commander of Zhuanglang",
 138:"Maotalazu Tumin Governed by Lu Wance, Local Assistant of Zhuanglang",
 139:"Huazangshangzha’erdi and Other Groups of Fanmin Governed by Wang Guoxiang, Local Battalion Commander of Zhuanglang, and Other Officials",
 140:"Xituoba and Other Groups of Fanmin Governed by Fu Shun, Local Battalion Commander of Wuwei",
 141:"Aluo and Other Groups of Fanmin Governed by Guan Buta, Local Battalion Commander of Gulang County",
 142:"Yuandan and Other Groups of Fanmin Governed by Dimu Qieling, Local Battalion Commander of Yongchang County",
 143:"Donggou and Other Groups of Fanmin Governed by Qi Xianbang, Local Commander of Xining County",
 144:"Chantou Min of Xining County",
 145:"Duoba Fanmin of Xining County",
 146:"Tumin Governed by Wang Yukun, Local Assistant Commander of Xining County",
 147:"Donggou and Other Groups of Tumin Governed by the Local Vice Commander of Lianbai County, Li Guodong",
 148:"Daziwan Fanmin and Other Groups Governed by Qi Zaiji, Local Vice Commander of Nianbai County",
 149:"Nanbei Liangshan Fanmin of Nianbai County",
 150:"Fanmin Governed by the Subprefectural Magistrate of Baiyangrong",
 151:"Xingma Fanmin and Other Groups Governed by Nahuabuzang, the Local Battalion Commander of Datong Commandery",
 152:"Guidesuo Fanmin",
 153:"Heifan Governed by the Fan Leader of Suzhou, Wen Bu",
 154:"Huangfan Governed by the Fan Leader of Gaotai County, Zha Shidun",
 194:"Luoluo of Xulang and Other Places Governed by Huaiyuan Battalion under the Jurisdiction of Jianchang Defense Command",
 195:"Helu Yiren of the Local Battalion Commander of the Center Subsection Governed by Huiyan Battalion",
 196:"Baiyi of Tong’an and Other Places Governed by Huichuan Brigade",
 197:"Boren of Lixi and Other Places Governed by Huichuan Brigade",
 248:"Guzong Fan of Heqing and Other Prefectures",
 249:"Xifan of Yongbei and Other Prefectures",
 250:"Echang Man of Dali and Other Prefectures",
 251:"Hai Luoluo of Qujing Prefecture",
 252:"A'zhe Luoluo of Guangxi Prefecture",
 253:"Luwu Luoluo of Qujing Prefecture",
 254:"Maicha Man of Wuding Prefecture",
 255:"Mangqie Man of Yao'an Prefecture",
 256:"Limi Man of Shunning Prefecture",
 257:"Pucha Man of Kaihua Prefecture",
 258:"Piaoren of the Southwestern Border of Yongchang Prefecture",
 260:"Hua Miao of Guiyang, Dading, and Other Places",
 301:"Manren of Guiding, Duyun, and Other Places",
}

def norm(s):
    s=s.lower().replace('\u2019',"'").replace('\u2018',"'").replace('\u201c','"').replace('\u201d','"')
    s=s.replace('\u2013','-').replace('\u2014','-')
    s=re.sub(r"[^a-z0-9 ]+"," ",s)
    return re.sub(r'\s+',' ',s).strip()

def mechanical_clean(text):
    if not text: return text
    t=re.sub(r'- 978-90-04-50365-6\s*',' ',text)
    t=re.sub(r'Downloaded from Brill\.com09/09/2022 10:12:04PM\s*',' ',t)
    t=re.sub(r'via free access\s*',' ',t)
    t=re.sub(r"([A-Za-z])-\s+([a-z])", lambda m:m.group(1)+m.group(2), t)
    t=re.sub(r'[ \t]+',' ',t)
    t=re.sub(r' *\n *','\n',t)
    t=re.sub(r'\n{3,}','\n\n',t)
    t=re.sub(r' +([,.;:])',r'\1',t)
    return t.strip()

def find_in_txt(clean_txt, body_start, title, n, cursor):
    body=clean_txt[body_start:]
    ntitle=norm(title)
    toks=[w for w in ntitle.split() if len(w)>2]
    patterns=[]
    if toks:
        patterns.append(str(n)+' '+' '.join(toks[:6]))
        patterns.append(str(n)+' '+' '.join(toks[:5]))
        patterns.append(str(n)+' '+' '.join(toks[:4]))
        patterns.append(' '.join(toks[:6]))
        patterns.append(' '.join(toks[:5]))
    for pat in patterns:
        words=norm(pat).split()
        if len(words) < 3: continue
        rx=r'\b'+r'\s+'.join(re.escape(w) for w in words[:min(7,len(words))])
        m=re.search(rx, body[cursor:cursor+150000], re.I)
        if m:
            return body_start + cursor + m.start()
    return None

def main():
    old=[json.loads(l) for l in open(OUT,encoding='utf-8')]
    txt=TXT.read_text(encoding='utf-8', errors='ignore')
    def ntxt(s):
        s=s.replace('\u2019',"'").replace('\u2018',"'")
        s=re.sub(r'- 978-90-04-50365-6\s*',' ',s)
        s=re.sub(r'Downloaded from Brill\.com09/09/2022 10:12:04PM\s*',' ',s)
        s=re.sub(r'via free access\s*',' ',s)
        s=re.sub(r'[ \t]+',' ',s)
        return s
    clean_txt=ntxt(txt)
    body_start=clean_txt.find('Officials of the Country of Korea')
    body_start=clean_txt.find('Officials of the Country of Korea', body_start+1) if body_start>=0 else 0

    # load zh
    zh={}
    for line in open(NPM/'entries_zh.jsonl',encoding='utf-8'):
        r=json.loads(line); zh[r['global_n']]=r

    # build positions for bad entries
    bad_positions={}
    cursor=0
    # also build positions for next anchors (n+1) to bound extraction
    for n in range(1,302):
        title = TOC_FIX.get(n) or old[n-1].get('title_en','')
        pos=find_in_txt(clean_txt, body_start, title, n, cursor)
        if pos is not None and pos >= body_start+cursor:
            bad_positions[n]=pos
            cursor = pos - body_start + 10

    # second pass: try to locate missing ones with looser search from scratch
    cursor2=0
    all_positions={}
    for n in range(1,302):
        title = TOC_FIX.get(n) or old[n-1].get('title_en','')
        pos=find_in_txt(clean_txt, body_start, title, n, cursor2)
        if pos is not None:
            all_positions[n]=pos
            cursor2 = pos - body_start + 10
        # else keep cursor2

    rows=[]; report_rows=[]; changed=0
    for r in old:
        n=r['global_n']
        z=zh.get(n,{})
        row=dict(r)
        # ensure schema fields
        row['title_zh']=z.get('title', row.get('title_zh',''))
        row['text_zh']=z.get('text', row.get('text_zh',''))
        row['fonte_zh']='npm-catalogo-tushuo'
        row['fonte_zh_url']=f"https://digitalarchive.npm.gov.tw/Collection/Detail/{row.get('scroll','')}?dep=P"
        row['fonte_zh_posizione']=f"page_{row.get('scroll','')}.txt marker ({row.get('scroll_n','')}) / global_n {n}"
        row['fonte_en']='brill-2022-oa-djvu'
        row['fonte_en_url']='https://archive.org/details/qing-illustrations-tributary-peoples'
        row.setdefault('en_issues',[])
        row.setdefault('zh_issues',[])

        # ZH status
        zreasons=[]
        if not row['text_zh'].strip(): zreasons.append('empty_body_title_only_in_source')
        status_zh='mancante' if zreasons else 'verificato'
        row['stato_zh']=status_zh; row['zh_issues']=zreasons

        old_title=row.get('title_en','')
        old_text=row.get('text_en','')
        title_en = TOC_FIX.get(n, old_title)
        text_en = old_text
        en_issues=[]
        method = row.get('en_source','previous')

        if n in BAD or n in GIBBERISH:
            # try to re-extract
            pos = all_positions.get(n)
            # find next position
            next_pos=None
            for m in range(n+1,303):
                p=all_positions.get(m)
                if p is not None and (pos is None or p>pos+30):
                    next_pos=p; break
            if n==301:
                # cut at glossary
                g=clean_txt.find('Glossary of Chinese Terms', pos if pos else body_start)
                next_pos=g if g>0 else len(clean_txt)
            new_text=None
            if pos is not None and next_pos is not None and next_pos>pos:
                block=clean_txt[pos:next_pos]
                lines=block.splitlines()
                # drop heading line
                if lines:
                    first=norm(lines[0]); tt=norm(title_en)
                    if tt and (tt[:25] in first or first[:25] in tt or first.startswith(str(n)+' ')):
                        lines=lines[1:]
                cleaned=[]; in_fn=False
                for l in lines:
                    cl=l.strip()
                    if not cl: continue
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
                new_text=mechanical_clean(' '.join(cleaned))
                # sanity
                alpha=sum(c.isalpha() for c in new_text[:400])
                if len(new_text) < 40 or alpha < 120:
                    new_text=None
            if new_text:
                text_en=new_text
                method='txt_anchor_resegment'
            else:
                # keep old text only if it wasn't one of the known-wrong bodies
                if n in BAD and (not old_text or n in {10,33,51,68,117,136,144,145,147,149,150,151,154,194,195,196,197,248,249,250,251,252,253,254,255,256,257,258,260}):
                    text_en=''
                    en_issues.append('unresolved_anchor_not_found')
                    method='missing'
                else:
                    # keep old but flag
                    text_en=old_text
                    if text_en:
                        en_issues.append('kept_previous_needs_review')
                        method=row.get('en_source','previous')

        # clean gibberish tail for oversized entries
        if text_en and len(text_en) > 5000:
            # trim obvious djvu image-page leakage tail
            # find where garbage starts: long sequence with many nonword symbols or image-page markers
            m=re.search(r'\s(?:[A-Za-z]{1,2}\s+){12,}', text_en)
            if m and m.start() > 200:
                candidate=text_en[:m.start()].rstrip()
                if len(candidate) > 200:
                    # check removed part is noisy
                    removed=text_en[m.start():]
                    noise=sum(1 for c in removed if not (c.isalnum() or c.isspace() or c in ".,;:()'\"-[]/?!%"))
                    if noise/max(1,len(removed)) > 0.10:
                        text_en=candidate
                        en_issues.append('trimmed_gibberish_tail')
                        method=method+'+trim'
            # also cut at backmatter markers
            for marker in ['Glossary of Chinese Terms','Bibliography 649','BIBLIOGRAPHY','Index 654']:
                k=text_en.find(marker)
                if k>200:
                    text_en=text_en[:k].strip(); en_issues.append('trimmed_backmatter'); break

        # status
        if not text_en.strip():
            status_en='mancante'
            if 'unresolved_anchor_not_found' not in en_issues: en_issues.append('missing_body')
        else:
            if len(text_en) < 60: en_issues.append('very_short_body')
            if re.search(r'[a-z]-\s+[a-z]', text_en): en_issues.append('hyphen_breaks_remaining')
            gib=sum(1 for c in text_en if not (c.isalnum() or c.isspace() or c in ".,;:()'\"-[]/?!\u2019\u2018\u201c\u201d%"))
            if len(text_en)>0 and gib/len(text_en) > 0.08: en_issues.append('high_non_ascii_noise')
            if re.search(r'\$\s+c\s+3\s+i|AEN CES|HERT srH', text_en): en_issues.append('djvu_garbage_leak')
            # status
            if any(x in en_issues for x in ('djvu_garbage_leak','high_non_ascii_noise','trimmed_gibberish_tail','trimmed_backmatter','kept_previous_needs_review')):
                status_en='da_controllare'
            elif any(x in en_issues for x in ('very_short_body','hyphen_breaks_remaining')):
                status_en='estratto'
            else:
                status_en='verificato'

        row['title_en']=title_en
        row['text_en']=text_en
        row['stato_en']=status_en
        row['en_source']=method
        row['en_issues']=en_issues
        row['fonte_en_posizione']=f"IA qing-illustrations-tributary-peoples Brill 2022 djvu (CC BY-NC-ND 4.0); method={method}"

        if title_en!=old_title or text_en!=old_text:
            changed+=1
        report_rows.append({'n':n,'status_en':status_en,'status_zh':status_zh,'reasons_en':en_issues,'reasons_zh':zreasons,'changed':title_en!=old_title or text_en!=old_text,'old_en_len':len(old_text),'new_en_len':len(text_en),'title_en':title_en})
        rows.append(row)

    with OUT.open('w',encoding='utf-8') as f:
        for r in rows: f.write(json.dumps(r,ensure_ascii=False)+'\n')

    en_status={}; zh_status={}
    for r in rows:
        en_status[r['stato_en']]=en_status.get(r['stato_en'],0)+1
        zh_status[r['stato_zh']]=zh_status.get(r['stato_zh'],0)+1
    report={
        'generated':TODAY,
        'sources':{
            'zh':{'id':'npm-catalogo-tushuo','url':'https://digitalarchive.npm.gov.tw/Collection/Detail/1616?dep=P (1617-1619)','retrieved':'2026-12-20/21 local saved page_*.txt; NPM HTTP 403 on 2026-12-21 recheck','license':'NPM catalogue 圖說 text; painting images PD; NPM digital-image terms apply to images'},
            'en':{'id':'brill-2022-oa-djvu','url':'https://archive.org/details/qing-illustrations-tributary-peoples','doi':'10.1163/9789004503656','retrieved':TODAY,'license':'CC BY-NC-ND 4.0 (Hostetler & Wu / Brill 2022)'}
        },
        'counts':{
            'total':len(rows),
            'zh_titles_present':sum(1 for r in rows if r['title_zh'].strip()),
            'zh_bodies_nonempty':sum(1 for r in rows if r['text_zh'].strip()),
            'en_titles_present':sum(1 for r in rows if r['title_en'].strip()),
            'en_bodies_nonempty':sum(1 for r in rows if r['text_en'].strip()),
            'en_status':en_status,
            'zh_status':zh_status,
            'changed_entries':changed,
        },
        'flagged_en':[r for r in report_rows if r['status_en']!='verificato'],
        'flagged_zh':[r for r in report_rows if r['status_zh']!='verificato'],
        'notes':[
            'Mechanical normalizations only: whitespace, end-of-line hyphen rejoin, Brill header/footer/download-line removal, gibberish-tail trim when detected.',
            'No LLM text generation/correction/completion used for EN/ZH content.',
            'NPM catalog not re-downloaded (HTTP 403 on 2026-12-21); local page_*.txt used as canonical NPM source copy.',
            'Known bad/misaligned EN entries (wrong title/body, TOC-leakage, index-leakage) were re-anchored by title+number search in Brill djvu txt; unresolved ones left missing and flagged.',
            'EN bodies for many entries remain from previous XML extraction pass (Brill source) and are flagged da_controllare where noisy/oversized; no new text invented.'
        ]
    }
    REPORT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('total',len(rows))
    print('zh titles',report['counts']['zh_titles_present'],'zh bodies',report['counts']['zh_bodies_nonempty'])
    print('en titles',report['counts']['en_titles_present'],'en bodies',report['counts']['en_bodies_nonempty'])
    print('en status',en_status)
    print('zh status',zh_status)
    print('changed',changed)

if __name__=='__main__':
    main()
