"""Is it one decision per town, or one decision for many towns? For each département: the most common mail service and the most common address receiving DMARC reports.
Writes out/partage.json (figures only; Charente-Maritime left out, see README)."""
import collections, json, re, model, analyse
g = collections.defaultdict(list)
mxo = lambda d: ".".join(sorted(analyse.dns[d]["mx"])[0][1].split(".")[-2:])
def rec(d): r = analyse.dns[d].get("dm") or analyse.dns.get(model.org(d), {}).get("dm") or []; return r[0] if len(r) == 1 else ""
def rua(d): m = re.search(r"rua\s*=\s*mailto:[^@;,\s]+@([^;,!\s]+)", rec(d), re.I); return m[1].lower() if m else None
for r in analyse.mai: g[r["dept"]].append((r["d"], r["v"], mxo(r["d"]), rua(r["d"])))
o = {}
for d, l in g.items():
    if len(l) < 30: continue
    h, c = collections.Counter(x[2] for x in l).most_common(1)[0]; hb = [x[1] for x in l if x[2] == h]
    own = [x for x in l if x[3] and x[3] != x[0] and x[3] != model.org(x[0])]; top = collections.Counter(x[3] for x in own).most_common(1); t, tc = top[0] if top else (None, 0); tb = [x[1] for x in l if x[3] == t] if t else []
    blk = [x for x in l if x[1] == "block"]
    o[d] = dict(n=len(l), block=len(blk), mx_top=c, mx_top_block=hb.count("block"), rua_top=tc, rua_top_block=tb.count("block"), _h=h, _t=t)
sh = lambda x: x["block"] / x["n"]
R = sorted(o.items(), key=lambda x: -sh(x[1]))
for d, x in R[:8] + R[-6:]: print(d, x["n"], f"{100*sh(x):.0f}%", "| mail service", x["_h"], x["mx_top"], "block", x["mx_top_block"], "| reports to", x["_t"], x["rua_top"], "block", x["rua_top_block"])
T = sum(x["block"] for x in o.values()); five = [x for _, x in R[:5]]
print("top 5: towns", sum(x["n"] for x in five), "blocking", sum(x["block"] for x in five), "of all", T, "| without them", round(100*(4490-sum(x["block"] for x in five))/(16614-sum(x["n"] for x in five)), 1))
json.dump({d: {k: v for k, v in x.items() if k[0] != "_"} for d, x in o.items() if d != "17"}, open("out/partage.json", "w"), indent=1)
