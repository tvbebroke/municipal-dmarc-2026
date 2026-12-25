"""Step 3. DMARC policy of each municipality's own mail domain, by country. Writes out/europe.json (figures only, no names, no domains)."""
import sys, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import model
from names import *
model.org = org; model.D = D                       # same definitions as the French study, with the Public Suffix List
dns = model.load_dns()
def pick(hs):
    """the domain that receives mail: the website name itself, else the registered domain above it"""
    for h in hs:
        for d in (h, org(h)):
            if model.status(dns, d) == "live": return d, "live"
    st = [model.status(dns, d) for h in hs for d in (h, org(h))]
    return None, "unknown" if "unknown" in st else "gone" if set(st) == {"gone"} else "nomail"
def ci(k, n, z=1.96):
    p = k / n; a = p + z*z/(2*n); b = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)); c = 1 + z*z/n
    return [round(100*(a-b)/c, 1), round(100*(a+b)/c, 1)]
def run():
    out = {}; per = {}
    for k, items in places().items():
        got = {q: pick(h) for q, h in items.items()}
        use = collections.Counter(d for d, _ in got.values() if d); skip = collections.Counter(); v = {}
        for q, (d, s) in got.items():
            if not d: skip[s] += 1
            elif use[d] >= 3 or d in model.FREE: skip["shared"] += 1
            else:
                r = model.dmarc(dns, d)
                if r == "unknown": skip["unknown"] += 1
                else: v[d] = (r, model.spf(dns, d))
        n = len(v); c = collections.Counter(x[0] for x in v.values()); sp = collections.Counter(x[1] for x in v.values()); per[k] = v
        if n: out[k] = dict(listed=len(items), n=n, none=c["none"], watch=c["watch"], block=c["block"], block_pct=round(100*c["block"]/n, 1), ci=ci(c["block"], n), spf_none=sp["none"], skipped=dict(skip))
    return out, per
if __name__ == "__main__":
    out, _ = run(); o = pathlib.Path(__file__).parent / "out"; o.mkdir(exist_ok=True)
    tot = {x: sum(r[x] for r in out.values()) for x in ("listed", "n", "none", "watch", "block")}
    json.dump({"measured": "2026-12-25", "total": tot, "countries": out}, open(o / "europe.json", "w"), indent=1)
    print(tot)
    for k, r in sorted(out.items(), key=lambda x: -x[1]["block_pct"]): print(k, r["block_pct"], r["ci"], "n", r["n"], "of", r["listed"], "none", r["none"], "watch", r["watch"], r["skipped"])
