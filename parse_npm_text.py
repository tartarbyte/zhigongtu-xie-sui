#!/usr/bin/env python3
"""Parse the NPM 題跋《圖說》 texts (data/npm/page_<cid>.txt) into numbered entries.

Output: data/npm/entries_zh.jsonl — one JSON per entry:
  {scroll: "1616", n: 1, global_n: 1, region: "甘肅省"|null, title: "...", text: "..."}

The 圖說 block is sliced from the first 「圖說」 marker to the next section junk
(印記 / 作者款識 / chevron / 網站資料開放). Numbers are Chinese numerals in
ideographic or ASCII parentheses, converted to ints. global_n counts 1..301 in
scroll order (matches the Brill 2022 OA translation numbering, #1–#301).
"""
import json, os, re

BASE = os.path.dirname(os.path.abspath(__file__))
NPM = os.path.join(BASE, "data", "npm")

CN_DIGITS = {"〇": 0, "零": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
             "六": 6, "七": 7, "八": 8, "九": 9}
CN_UNITS = {"十": 10, "百": 100}

REGION_HINTS = ("省", "關東", "盛京", "吉林", "黑龍江", "福建", "湖南", "廣東",
                "廣西", "甘肅", "四川", "雲南", "貴州", "西藏", "新疆", "蒙古")


def cn2int(s):
    s = s.strip()
    total, cur = 0, 0
    for ch in s:
        if ch in CN_DIGITS:
            cur = CN_DIGITS[ch]
        elif ch in CN_UNITS:
            unit = CN_UNITS[ch]
            if cur == 0:
                cur = 1
            total += cur * unit
            cur = 0
        else:
            raise ValueError(f"unexpected char {ch!r} in {s!r}")
    return total + cur


def slice_block(t):
    i0 = t.find("圖說")
    if i0 < 0:
        raise SystemExit("no 圖說 marker")
    cuts = [len(t)]
    for k in ("印記", "作者款識", "chevron", "網站資料開放", "參考資料"):
        j = t.find(k, i0 + 10)
        if j > 0:
            cuts.append(j)
    i1 = min(cuts)
    return t[i0:i1]


def parse(t, scroll):
    block = slice_block(t)
    marks = list(re.finditer(r"[（(]\s*([一二三四五六七八九十百]+)\s*[)）]", block))
    out = []
    for i, m in enumerate(marks):
        n = cn2int(m.group(1))
        start = m.end()
        end = marks[i + 1].start() if i + 1 < len(marks) else len(block)
        body = block[start:end]
        body = re.sub(r"\s+", "", body)
        if not body or body.startswith("卷") or body.startswith("清謝遂"):
            continue  # footer junk
        parts = body.split("。")
        region = None
        if len(parts) > 1 and (parts[0].endswith("省") or parts[0] in REGION_HINTS):
            region = parts[0]
            title = parts[1]
            text = "。".join(parts[2:]).strip("。")
            title_idx = 1  # index in parts where title starts
        else:
            title = parts[0]
            text = "。".join(parts[1:]).strip("。")
            title_idx = 0

        # Targeted fixes for headings containing internal 。 (place-list titles).
        # Source-verified against page_*.txt; broad heuristic over-merged body into title.
        # Format: (scroll, n): (title_seg_count, text_seg_start) relative to title_idx.
        TITLE_SPLIT_FIXES = {
            ("1616", 53): (3, 3),  # title=烏什。庫車。阿克蘇等城回目 ; text starts at 烏什。庫車。阿克蘇等城回人…
            ("1616", 54): (3, None),  # title-only: 烏什。庫車。阿克蘇等處回人
            ("1617", 25): (2, 2),  # (global 95) title=安化。寧鄉等處猺人 ; text starts at 猺人裔出于苗…
            ("1619", 37): (2, 2),  # (global 260) title=貴陽。大定等處花苗 ; text starts at 花苗本西南夷…
        }
        fix = TITLE_SPLIT_FIXES.get((scroll, n))
        if fix:
            tcount, tstart = fix
            title = "。".join(parts[title_idx:title_idx + tcount]).strip()
            if tstart is None:
                text = ""
            else:
                text = "。".join(parts[title_idx + tstart:]).strip("。")
        out.append({"scroll": scroll, "n": n, "region": region,
                    "title": title.strip(), "text": text})
    return out


def main():
    rows = []
    counts = {}
    for cid in ("1616", "1617", "1618", "1619"):
        t = open(os.path.join(NPM, f"page_{cid}.txt"), encoding="utf-8").read()
        rows_s = parse(t, cid)
        counts[cid] = len(rows_s)
        exp = list(range(1, len(rows_s) + 1))
        ns = [r["n"] for r in rows_s]
        if ns != exp:
            bad = [(i, a, b) for i, (a, b) in enumerate(zip(ns, exp)) if a != b][:5]
            print("SEQUENCE ISSUE", cid, "len", len(ns), "mismatch", bad)
        rows.extend(rows_s)
    g = 0
    for r in rows:
        g += 1
        r["global_n"] = g
    with open(os.path.join(NPM, "entries_zh.jsonl"), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("counts per scroll:", counts, "total", len(rows))


if __name__ == "__main__":
    main()
