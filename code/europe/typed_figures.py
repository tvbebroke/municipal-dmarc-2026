"""Recomputes the figures the paper used to carry by hand: free mailbox + own site, shared municipalities counted once each, Italy's range. Writes out/typed.json."""
import csv, json, collections
from analyse_eu import *
fdns = {}
import importlib.util
sp = importlib.util.spec_from_file_location("frmodel", pathlib.Path(__file__).parent.parent / "model.py"); fm = importlib.util.module_from_spec(sp); sp.loader.exec_module(fm); fdns = fm.load_dns()
free = own = b = 0
for r in csv.DictReader(open(fm.D / "mairies.csv")):
    if r["mail_domain"] in fm.FREE and r["site_domain"]:
        free += 1
eu, _ = run(); P = places(); shared = {}
for k in eu:
    n = bl = 0
    for h in P[k].values():
        d, _x = pick(h)
        if not d or d in model.FREE: continue
        v = model.dmarc(dns, d)
        if v != "unknown": n += 1; bl += v == "block"
    shared[k] = [round(100*bl/n, 1), eu[k]["block_pct"]]
it = eu["IT"]; u = it["skipped"]["unknown"]
o = {"shared_counted": shared, "italy": [round(100*it["block"]/(it["n"]+u), 1), round(100*(it["block"]+u)/(it["n"]+u), 1)], "free_mailbox_with_site_in_directory": free}
json.dump(o, open(pathlib.Path(__file__).parent / "out/typed.json", "w"), indent=1)
print({k: v for k, v in shared.items() if abs(v[0]-v[1]) > 2}, o["italy"], free)
