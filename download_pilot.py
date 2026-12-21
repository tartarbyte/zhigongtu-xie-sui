#!/usr/bin/env python3
"""Download a bounded slice of the BnF copy of 職貢圖 (Huang Qing Zhigong Tu)
from the Wikimedia Commons mirrors, with a resumable SQLite manifest and sha256.

Usage: python download_pilot.py --start 3 --end 12 --dir data/pilot/raw
Rate: 0.5 req/s (2 s between requests), single identifiable UA.
"""
import argparse, hashlib, json, os, sqlite3, sys, time, urllib.error, urllib.parse, urllib.request

UA = "ZhigongtuCorpusResearch/0.1 (open-corpus; python-urllib)"
API = "https://commons.wikimedia.org/w/api.php"
PAGE = "File:Huang Qing Zhigong Tu - {:03d}.jpg"


def api(params):
    params = {**params, "format": "json"}
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt, delay in enumerate((0, 15, 45)):
        if delay:
            time.sleep(delay)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            return json.loads(urllib.request.urlopen(req, timeout=60).read())
        except urllib.error.HTTPError as e:
            print(f"[api retry {attempt}] HTTP {e.code}")
            if e.code not in (429, 503) or attempt == 2:
                raise


def file_info(num):
    d = api({"action": "query", "titles": PAGE.format(num), "prop": "imageinfo",
             "iiprop": "url|size|sha1|timestamp"})
    p = next(iter(d["query"]["pages"].values()))
    if "imageinfo" not in p:
        raise LookupError(f"missing on Commons: {PAGE.format(num)}")
    return p["imageinfo"][0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, required=True)
    ap.add_argument("--end", type=int, required=True)
    ap.add_argument("--dir", default="data/pilot/raw")
    ap.add_argument("--sleep", type=float, default=2.0)
    a = ap.parse_args()
    os.makedirs(a.dir, exist_ok=True)
    db = sqlite3.connect(os.path.join(a.dir, "manifest.sqlite"))
    db.execute("""CREATE TABLE IF NOT EXISTS files(
        num INTEGER PRIMARY KEY, commons_title TEXT, width INTEGER, height INTEGER,
        url TEXT, sha1 TEXT, file TEXT, bytes INTEGER, downloaded INTEGER, ts TEXT)""")
    db.commit()
    got = 0
    for num in range(a.start, a.end + 1):
        row = db.execute("SELECT downloaded, file FROM files WHERE num=?", (num,)).fetchone()
        if row and row[0] == 1 and os.path.exists(os.path.join(a.dir, row[1])):
            print(f"[skip] {num:03d}")
            continue
        ii = file_info(num)
        title = PAGE.format(num)
        fname = f"hqzt_{num:03d}.jpg"
        url = ii["url"].split("?")[0]
        part = os.path.join(a.dir, fname + ".part")
        h = hashlib.sha256()
        for attempt, delay in enumerate((0, 30, 90, 180)):
            if delay:
                time.sleep(delay)
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                h = hashlib.sha256()
                with urllib.request.urlopen(req, timeout=300) as r, open(part, "wb") as f:
                    while True:
                        chunk = r.read(1 << 20)
                        if not chunk:
                            break
                        f.write(chunk)
                        h.update(chunk)
                break
            except urllib.error.HTTPError as e:
                print(f"[retry {attempt}] {num:03d} HTTP {e.code}")
                if e.code not in (429, 503):
                    raise
        os.replace(part, os.path.join(a.dir, fname))
        db.execute("""INSERT OR REPLACE INTO files VALUES(?,?,?,?,?,?,?,?,?,datetime('now'))""",
                   (num, title, ii["width"], ii["height"], url, ii["sha1"], fname,
                    os.path.getsize(os.path.join(a.dir, fname)), 1))
        db.commit()
        got += 1
        print(f"[ok]   {num:03d} {ii['width']}x{ii['height']} "
              f"{os.path.getsize(os.path.join(a.dir, fname))/1e6:.1f} MB")
        time.sleep(a.sleep)
    print(f"downloaded {got} files into {a.dir}")


if __name__ == "__main__":
    main()
