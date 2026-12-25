"""Step 4. Is it only a matter of town size? Same figures for places above 20,000 people (population from Wikidata, France from the INSEE list)."""
import concurrent.futures as cf, sys, time
from collect_eu import ask, C, Q, D
import json
def pop(k):
    f = D / f"pop_{k}.jsn"
    if f.exists(): return k, json.load(open(f))
    w = Q[k].split("WHERE {",1)[1].replace("wdt:P856 ?w;", "wdt:P1082 ?p;").replace("wdt:P856 ?w.", "wdt:P1082 ?p. FILTER(?p>=20000)")
    s = "SELECT DISTINCT ?m ?p WHERE {" + w
    if "FILTER(?p>=20000)" not in s: s = s.replace("FILTER NOT EXISTS", "FILTER(?p>=20000) FILTER NOT EXISTS", 1)
    for a in range(3):
        try:
            r = sorted({x["m"]["value"].rsplit("/",1)[1] for x in ask(s)}); json.dump(r, open(f, "w")); return k, r
        except Exception as e: err = str(e)[:60]; time.sleep(2)
    return k, err
if __name__ == "__main__":
    from analyse_eu import *
    P = places(); ks = [k for k in P if k not in ("GB", "IE", "MT")]
    with cf.ThreadPoolExecutor(5) as p: B = dict(p.map(pop, ks))
    res = {}
    for k in ks:
        if isinstance(B[k], str): print(k, "FAILED", B[k]); continue
        ds = {d for q in B[k] if q in P[k] for d in [pick(P[k][q])[0]] if d}; v = [model.dmarc(dns, d) for d in ds]; v = [x for x in v if x != "unknown"]
        if v: res[k] = (round(100*v.count("block")/len(v), 1), len(v))
    print("above 20,000 people"); [print(k, *r, ci(round(r[0]*r[1]/100), r[1])) for k, r in sorted(res.items(), key=lambda x: -x[1][0])]
    json.dump(res, open(pathlib.Path(__file__).parent / "out/europe_20000.json", "w"))
