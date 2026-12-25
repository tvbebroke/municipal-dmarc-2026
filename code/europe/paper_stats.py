"""Extra figures for the paper: three classes, partial settings, size bands, and share against what the size mix alone would give. Writes out/paper.json (figures only)."""
import json, csv, pathlib, collections
from analyse_eu import *
DROP = {"EE", "MT", "CY"}; BANDS = [(0, 2000), (2000, 10000), (10000, 50000), (50000, 1e12)]
eu, per = run(); P = places()
out = {"countries": {}, "bands": {}}
pops = {k: json.load(open(D / f"popall_{k}.jsn")) for k in eu if (D / f"popall_{k}.jsn").exists()}
band = lambda p: next(i for i, (a, b) in enumerate(BANDS) if a <= p < b)
cells = collections.defaultdict(collections.Counter)
for k, v in per.items():
    if k in DROP: continue
    n = len(v); c = collections.Counter(x[0] for x in v.values()); part = own = 0
    for d in v:
        r = dns[d]; rec = r.get("dm") or []
        if rec: own += 1
        src = rec or dns.get(org(d), {}).get("dm") or [""]
        if v[d][0] == "block" and model.tags(src[0]).get("pct", "100") != "100": part += 1
    out["countries"][k] = dict(n=n, listed=eu[k]["listed"], none=c["none"], watch=c["watch"], block=c["block"], partial=part, ci=eu[k]["ci"], skipped=eu[k]["skipped"])
    if k in pops:
        for q, h in P[k].items():
            d, _ = pick(h); p = pops[k].get(q)
            if d in v and p: cells[k, band(p)][v[d][0] == "block"] += 1
tot = collections.defaultdict(collections.Counter)
for (k, b), c in cells.items(): tot[b].update(c)
rate = {b: c[True] / sum(c.values()) for b, c in tot.items()}
out["band_rate"] = {b: [round(100*rate[b], 1), sum(tot[b].values())] for b in sorted(rate)}
for k in out["countries"]:
    cs = {b: cells[k, b] for b in range(4) if (k, b) in cells and sum(cells[k, b].values())}
    if not cs: continue
    n = sum(sum(c.values()) for c in cs.values()); ob = sum(c[True] for c in cs.values()); ex = sum(sum(c.values()) * rate[b] for b, c in cs.items())
    out["bands"][k] = dict(n=n, observed=round(100*ob/n, 1), expected=round(100*ex/n, 1), **{f"b{b}": [round(100*c[True]/sum(c.values()), 1), sum(c.values())] for b, c in cs.items()})
json.dump(out, open(pathlib.Path(__file__).parent / "out/paper.json", "w"), indent=1)
T = collections.Counter(); [T.update({x: r[x] for x in ("n", "listed", "none", "watch", "block", "partial")}) for r in out["countries"].values()]; print(dict(T)); print("pooled by band", out["band_rate"])
for k, r in sorted(out["countries"].items(), key=lambda x: -x[1]["block"]/x[1]["n"]): print(k, r["n"], round(100*r["none"]/r["n"], 1), round(100*r["watch"]/r["n"], 1), round(100*r["block"]/r["n"], 1), "partial", r["partial"], r["skipped"], out["bands"].get(k))
