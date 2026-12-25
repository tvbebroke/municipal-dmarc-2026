"""Step 3. Every figure in the study comes from here and lands in out/resultats.json."""
import collections, json, math, pathlib, datetime
from model import *
OUT = pathlib.Path(__file__).parent / "out"
dns = load_dns(); S = {r["siren"]: r for r in rows("sirene")}
SMALL = {"NN", "00", "01", "02", "03", "11", "12", ""}
TRADES = {"43.22A": "Plombiers", "43.22B": "Chauffagistes, climatisation", "43.21A": "Électriciens", "43.32A": "Menuisiers bois et PVC",
  "43.32B": "Menuisiers métal, serruriers", "43.31Z": "Plâtriers", "43.34Z": "Peintres et vitriers", "43.91A": "Charpentiers",
  "43.91B": "Couvreurs", "43.99C": "Maçons", "43.29A": "Entreprises d’isolation", "71.11Z": "Architectes", "71.12B": "Bureaux d’études"}
HOSTS = [("orange.fr", "Orange"), ("orange-business", "Orange"), ("mail.ovh", "OVH"), ("ovh.net", "OVH"), ("ionos", "IONOS"), ("kundenserver", "IONOS"),
  ("gandi.net", "Gandi"), ("infomaniak", "Infomaniak"), ("hostinger", "Hostinger"), ("outlook.com", "Microsoft 365"), ("google", "Google Workspace")]

def host(d):
    """the first (lowest number) mail server decides; filters such as Mailinblack stay 'other'"""
    h = sorted(dns[d]["mx"])[0][1]
    return next((n for k, n in HOSTS if k in h), None)
def summary(vs):
    n = len(vs); c = collections.Counter(vs)
    o = {"n": n, "none": c["none"], "watch": c["watch"], "block": c["block"]}
    o["open"] = o["none"] + o["watch"]; o["open_pct"] = round(100 * o["open"] / n, 1) if n else None
    return o
def groups(items, key):
    g = collections.defaultdict(list)
    for r in items:
        k = key(r)
        if k: g[k].append(r["v"])
    return {k: summary(v) for k, v in g.items()}
def spread(g, mn):
    """chi-square of the open share between groups, over its expected value: about 1 means chance alone"""
    x = [s for s in g.values() if s["n"] >= mn]; p = sum(s["open"] for s in x) / sum(s["n"] for s in x)
    return round(sum((s["open"] - s["n"] * p) ** 2 / (s["n"] * p * (1 - p)) for s in x) / (len(x) - 1), 2), len(x)

def judge(items, field):
    c = collections.Counter(r[field] for r in items); out = []; skip = collections.Counter()
    for r in items:
        d = r[field]
        if not d: skip["no address"] += 1; continue
        if d in FREE: skip["free"] += 1; continue
        if c[d] >= 6: skip["shared"] += 1; continue
        s = status(dns, d)
        if s != "live": skip[s] += 1; continue
        v = dmarc(dns, d)
        if v == "unknown": skip["unknown"] += 1; continue
        out.append({**r, "d": d, "v": v})
    return out, dict(skip)

rge = [r for r in rows("rge") if r["siren"] in S and S[r["siren"]]["size"] in SMALL and S[r["siren"]]["cat"] in ("PME", "")]
bat, skb = judge(rge, "mail_domain")
mai_all = rows("mairies"); mai, skm = judge(mai_all, "mail_domain")
tou_all = rows("tourism"); tou, skt = {}, {}
c_site = collections.Counter(r["site_domain"] for r in tou_all)
for k in ("hotel", "camping", "restaurant", "chambre"):
    seen, items = set(), []
    for r in tou_all:
        d = r["site_domain"]
        if r["kind"] != k or not d or d in seen or c_site[d] >= 6: continue
        seen.add(d); items.append(r)
    tou[k], skt[k] = judge(items, "site_domain")

R = {"measured": "2026-12-25", "domains_asked": len(dns), "dns_no_answer": sum(status(dns, d) == "unknown" for d in dns)}
R["batiment"] = {"list": len(rge), "skipped": skb, **summary([r["v"] for r in bat])}
R["batiment"]["trades"] = groups(bat, lambda r: TRADES.get(S[r["siren"]]["naf"]))
R["batiment"]["sizes"] = groups(bat, lambda r: {"NN": None, "00": "0", "01": "1 à 2", "02": "3 à 5", "03": "6 à 9", "11": "10 à 19", "12": "20 à 49"}.get(S[r["siren"]]["size"]))
R["batiment"]["depts"] = groups(bat, lambda r: r["dept"])
R["batiment"]["spf"] = dict(collections.Counter(spf(dns, r["d"]) for r in bat))
R["mairies"] = {"list": len(mai_all), "skipped": skm, **summary([r["v"] for r in mai]), "depts": groups(mai, lambda r: r["dept"])}
R["tourisme"] = {k: {"skipped": skt[k], **summary([r["v"] for r in v]), "depts": groups(v, lambda r: r["dept"])} for k, v in tou.items()}
hd = {}
for r in bat + mai: hd.setdefault(r["d"], r["v"])
hg = collections.defaultdict(list)
for d, v in hd.items():
    if host(d): hg[host(d)].append(v)
R["hosts"] = {k: summary(v) for k, v in hg.items()}; R["hosts_domains"] = len(hd)
R["cross"] = {}
for r in bat:
    t = TRADES.get(S[r["siren"]]["naf"])
    if t and r["dept"]: R["cross"].setdefault(r["dept"], {}).setdefault(t, []).append(r["v"])
R["cross"] = {d: {t: summary(v) for t, v in x.items() if len(v) >= 20} for d, x in R["cross"].items()}
R["spread"] = {"batiment depts (n>=30)": spread(R["batiment"]["depts"], 30), "batiment trades": spread(R["batiment"]["trades"], 30),
  "mairies depts (n>=30)": spread(R["mairies"]["depts"], 30), "hosts": spread(R["hosts"], 30)}
OUT.mkdir(exist_ok=True); (OUT / "resultats.json").write_text(json.dumps(R, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    b = R["batiment"]; print({k: b[k] for k in ("list", "skipped", "n", "none", "watch", "block", "open_pct", "spf")})
    m = R["mairies"]; print({k: m[k] for k in ("list", "skipped", "n", "none", "watch", "block", "open_pct")})
    for k, v in R["tourisme"].items(): print(k, {x: v[x] for x in ("n", "none", "watch", "block", "open_pct", "skipped")})
    for n in ("trades", "sizes"): print(n); [print("  ", k, v["n"], v["open_pct"]) for k, v in sorted(b[n].items(), key=lambda x: -x[1]["open_pct"])]
    print("hosts", R["hosts_domains"]); [print("  ", k, v) for k, v in sorted(R["hosts"].items(), key=lambda x: x[1]["open_pct"])]
    print("spread", R["spread"])
    x = sorted((v["open_pct"], v["n"], k) for k, v in m["depts"].items() if v["n"] >= 30); print("mairies low", x[:12]); print("mairies high", x[-12:], len(x))
