import asyncio, json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import cdp_fetch

MAN = os.path.join(BASE, "data", "npm")

def labels_for(cid):
    j = json.load(open(os.path.join(MAN, f"manifest_{cid}.json")))
    out = []
    for x in j["sequences"][0]["canvases"]:
        lab = x["label"]
        suf = lab[-3:]
        if len(suf) == 3 and suf[0] == "P" and suf[1:].isalpha():
            out.append(lab)
    return out

for cid in ("1616", "1618", "1619", "1617"):
    labs = labels_for(cid)
    print(f"=== {cid}: {len(labs)} labels", flush=True)
    asyncio.run(cdp_fetch.main([cid] + labs))
