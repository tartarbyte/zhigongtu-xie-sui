"""Minimal CDP driver over websockets: fetch NPM IIIF images via a headless Chrome
session with a normal Chrome UA override, returning bytes as base64 through
Runtime.evaluate (awaitPromise). Saves to data/npm/dl/<name>.

Usage: python cdp_fetch.py <cid> <label> [<label> ...]
"""
import asyncio, base64, json, os, sys, time, urllib.request
import websockets

PORT = 9333
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36")
BASE = os.path.dirname(os.path.abspath(__file__))
DL = os.path.join(BASE, "data", "npm", "dl")
RECORD = "https://digitalarchive.npm.gov.tw/Collection/Detail/1616?dep=P"


class CDP:
    def __init__(self, ws):
        self.ws = ws
        self.next_id = 1
        self.pending = {}
        self.reader = None

    def send(self, method, params=None, session=None):
        mid = self.next_id; self.next_id += 1
        msg = {"id": mid, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        fut = asyncio.get_event_loop().create_future()
        self.pending[mid] = fut
        asyncio.ensure_future(self.ws.send(json.dumps(msg)))
        return fut

    async def recv_loop(self):
        async for raw in self.ws:
            try:
                d = json.loads(raw)
            except Exception:
                continue
            if "id" in d and d["id"] in self.pending:
                f = self.pending.pop(d["id"])
                if not f.done():
                    if "error" in d:
                        f.set_exception(RuntimeError(str(d["error"])))
                    else:
                        f.set_result(d.get("result", {}))


async def main(args):
    os.makedirs(DL, exist_ok=True)
    ver = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=10).read())
    ws = await websockets.connect(ver["webSocketDebuggerUrl"], max_size=None)
    c = CDP(ws)
    asyncio.ensure_future(c.recv_loop())
    t = await c.send("Target.createTarget", {"url": "about:blank"})
    sid = (await c.send("Target.attachToTarget", {"targetId": t["targetId"], "flatten": True}))["sessionId"]
    await c.send("Network.enable", session=sid)
    await c.send("Network.setUserAgentOverride",
                 {"userAgent": UA, "acceptLanguage": "zh-TW,zh;q=0.9,en;q=0.8",
                  "platform": "Linux x86_64"}, session=sid)
    await c.send("Page.enable", session=sid)
    await c.send("Page.navigate", {"url": RECORD}, session=sid)
    # wait for load
    for _ in range(60):
        await asyncio.sleep(0.5)
        r = await c.send("Runtime.evaluate", {"expression": "document.readyState + '|' + document.title",
                                              "returnByValue": True}, session=sid)
        v = r.get("result", {}).get("value", "")
        if v.startswith("complete|"):
            print("page:", v)
            break
        if "Access Denied" in v:
            print("ACCESS DENIED"); await c.send("Page.navigate", {"url": RECORD}, session=sid)
    cid, labels = args[0], args[1:]
    ok = 0
    for label in labels:
        name = f"{cid}_{label[-3:]}.jpg"
        out = os.path.join(DL, name)
        if os.path.exists(out) and os.path.getsize(out) > 50_000:
            print("skip", name); continue
        url = f"https://iiifod.npm.gov.tw/iiif/2/C2A%2F{label}/full/2800,/0/default.jpg"
        expr = ("(async () => { const r = await fetch(" + json.dumps(url) + "); if (!r.ok) return 'HTTP '+r.status;"
                " const b = await r.blob(); const fr = new FileReader();"
                " return await new Promise(res => { fr.onload = () => res(fr.result); fr.readAsDataURL(b); }); })()")
        t0 = time.time()
        try:
            r = await c.send("Runtime.evaluate", {"expression": expr, "awaitPromise": True,
                                                   "returnByValue": True}, session=sid)
            val = r.get("result", {}).get("value")
            if not isinstance(val, str) or not val.startswith("data:image"):
                print("FAIL", name, str(val)[:150]); continue
            raw = base64.b64decode(val.split(",", 1)[1])
            open(out, "wb").write(raw)
            ok += 1
            print("ok", name, len(raw), f"{time.time()-t0:.1f}s", flush=True)
        except Exception as e:
            print("ERR", name, repr(e)[:200])
        await asyncio.sleep(1.0)
    print("done ok", ok)
    await c.send("Target.closeTarget", {"targetId": t["targetId"]})
    await ws.close()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
