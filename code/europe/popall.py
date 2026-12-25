"""Population of every municipality (Wikidata P1082, latest value), to compare towns of the same size. France from the INSEE list, by INSEE code (P374)."""
import json, sys, time, concurrent.futures as cf
from collect_eu import ask, C, Q, D
def pop(k):
    f = D / f"popall_{k}.jsn"
    if f.exists(): return k, len(json.load(open(f)))
    w = Q[k].split("WHERE {", 1)[1].replace("wdt:P856 ?w;", "wdt:P1082 ?p;").replace("wdt:P856 ?w.", "wdt:P1082 ?p.")
    for a in range(3):
        try:
            o = {}
            for x in ask("SELECT DISTINCT ?m ?p WHERE {" + w):
                if not x["p"]["value"].replace(".", "").isdigit(): continue
                q = x["m"]["value"].rsplit("/", 1)[1]; o[q] = max(o.get(q, 0), float(x["p"]["value"]))
            json.dump(o, open(f, "w")); return k, len(o)
        except Exception as e: err = str(e)[:80]; time.sleep(3)
    return k, "FAILED " + err
if __name__ == "__main__":
    ks = sys.argv[1:] or [k for k in Q if k not in ("GB", "IE", "MT", "EE", "CY")]
    with cf.ThreadPoolExecutor(5) as p:
        for r in p.map(pop, ks): print(*r, flush=True)
