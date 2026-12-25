"""How far do the country figures move under other reasonable choices? Prints only."""
import csv
from analyse_eu import *
P = places(); eu, per = run()
print("country | main | each shared domain counted once | every municipality counted | failed lookups all 'no' .. all 'yes'")
for k, items in P.items():
    if k not in eu: continue
    ds = [pick(h) for h in items.values()]; j = {d: model.dmarc(dns, d) for d, _ in ds if d}
    dist = [v for d, v in j.items() if v != "unknown" and d not in model.FREE]; allm = [j[d] for d, _ in ds if d and j[d] != "unknown"]
    u = eu[k]["skipped"].get("unknown", 0); n, b = eu[k]["n"], eu[k]["block"]
    f = lambda l: round(100*l.count("block")/len(l), 1)
    print(k, eu[k]["block_pct"], "|", f(dist), "|", f(allm), "|", round(100*b/(n+u), 1), "..", round(100*(b+u)/(n+u), 1))
# France: website domain against the email domain the town itself declares
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent)); R = pathlib.Path(__file__).parent.parent
fr = {}
for f in (R/"data").glob("dns_[0-9]*.jsonl"):
    for l in open(f): j = json.loads(l); fr[j["d"]] = j
al = {**dns, **fr}; c = collections.Counter(); same = collections.Counter(); diff = collections.Counter()
for r in csv.DictReader(open(R/"data/mairies.csv")):
    s, m = r["site_domain"], r["mail_domain"]
    if not s: c["no site"] += 1; continue
    if m in model.FREE: c["site, but free mailbox"] += 1; diff[model.dmarc(al, s)] += 1 if s in al else 0; continue
    if not m: c["site, no mail given"] += 1; continue
    if org(s) == org(m): c["site and mail share a domain"] += 1; same[model.dmarc(al, m)] += 1
    else: c["site and mail differ"] += 1
print(c); print("same domain:", same); print("free mailbox, site domain:", diff)
