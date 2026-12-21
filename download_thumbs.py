#!/usr/bin/env python3
"""Gentle harvest of 職貢圖 (BnF copy) reading-size thumbnails from Wikimedia Commons.

- width 3840 px (IIIF-style thumb via Commons API iiurlwidth), ~2-3 MB each
- one request every --sleep seconds (default 10), sequential
- on 429/503: long backoff (60/180/600 s); 3 consecutive failures -> abort
- resumable: skips files already present with the right size
"""
import argparse, json, os, sqlite3, sys, time, urllib.error, urllib.parse, urllib.request

UA = "ZhigongtuCorpusResearch/0.1 (open-corpus; python-urllib)"
API = "https://commons.wikimedia.org/w/api.php"
PAGE = "File:Huang Qing Zhigong Tu - {:03d}.jpg"


def api(params):
    params = {**params, "format": "json"}
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt, delay in enumerate((0, 30, 90)):
        if delay:
            time.sleep(delay)
        try:
            return json.loads(urllib.request.urlopen(
                urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60).read())
        except urllib.error.HTTPError as e:
            print(f"[api retry {attempt}] HTTP {e.code}", flush=True)
            if e.code not in (429, 503) or attempt == 2:
                raise


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=175)
    ap.add_argument("--dir", default="data/thumbs")
    ap.add_argument("--width", type=int, default=3840)
    ap.add_argument("--sleep", type=float, default=10.0)
    a = ap.parse_args()
    os.makedirs(a.dir, exist_ok=True)
    db = sqlite3.connect(os.path.join(a.dir, "manifest.sqlite"))
    db.execute("""CREATE TABLE IF NOT EXISTS files(
        num INTEGER PRIMARY KEY, thumburl TEXT, width INTEGER, height INTEGER,
        bytes INTEGER, state TEXT, ts TEXT)""")
    db.commit()
    fails = 0
    for num in range(a.start, a.end + 1):
        fname = f"hqzt_{num:03d}_{a.width}.jpg"
        out = os.path.join(a.dir, fname)
        row = db.execute("SELECT state, bytes FROM files WHERE num=?", (num,)).fetchone()
        if row and row[0] == "ok" and os.path.exists(out) and os.path.getsize(out) == row[1]:
            print(f"[skip] {num:03d}", flush=True)
            continue
        try:
            d = api({"action": "query", "titles": PAGE.format(num), "prop": "imageinfo",
                     "iiprop": "url|size", "iiurlwidth": str(a.width)})
            p = next(iter(d["query"]["pages"].values()))
            if "imageinfo" not in p:
                print(f"[missing] {num:03d}", flush=True); continue
            info = p["imageinfo"][0]
            url = info.get("thumburl")
            if not url:
                print(f"[no thumb] {num:03d}", flush=True); continue
            url = url.split("?")[0]
            part = out + ".part"
            ok = False
            for attempt, delay in enumerate((0, 60, 180, 600)):
                if delay:
                    time.sleep(delay)
                try:
                    with urllib.request.urlopen(
                            urllib.request.Request(url, headers={"User-Agent": UA}),
                            timeout=300) as r, open(part, "wb") as f:
                        while True:
                            chunk = r.read(1 << 20)
                            if not chunk:
                                break
                            f.write(chunk)
                    ok = True
                    break
                except urllib.error.HTTPError as e:
                    print(f"[retry {attempt}] {num:03d} HTTP {e.code}", flush=True)
                    if e.code not in (429, 503):
                        raise
            if not ok:
                fails += 1
                db.execute("INSERT OR REPLACE INTO files VALUES(?,?,?,?,?,?,datetime('now'))",
                           (num, url, None, None, None, "failed"))
                db.commit()
                print(f"[FAILED] {num:03d} (fails={fails})", flush=True)
                if fails >= 3:
                    print("abort: 3 consecutive failures", flush=True); return 2
                continue
            fails = 0
            os.replace(part, out)
            sz = os.path.getsize(out)
            db.execute("INSERT OR REPLACE INTO files VALUES(?,?,?,?,?,?,datetime('now'))",
                       (num, url, info.get("thumbwidth"), info.get("thumbheight"), sz, "ok"))
            db.commit()
            print(f"[ok] {num:03d} {info.get('thumbwidth')}x{info.get('thumbheight')} {sz/1e6:.1f} MB", flush=True)
            time.sleep(a.sleep)
        except Exception as e:
            print(f"[error] {num:03d} {e}", flush=True)
            fails += 1
            if fails >= 3:
                print("abort: 3 consecutive errors", flush=True); return 2
            continue
    print("done", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
