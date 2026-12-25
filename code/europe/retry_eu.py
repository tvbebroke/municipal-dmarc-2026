"""Step 2b. Ask again, more slowly, for every domain whose answer was a DNS failure. Writes data/dns_extra_<part>.jsonl. retry_eu.py <part> <parts>"""
import asyncio, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import scan, model
from names import *
model.D = D; dns = model.load_dns(); k, n = int(sys.argv[1]), int(sys.argv[2])
bad = sorted(d for d, r in dns.items() if "fail" in (r.get("mx_s"), r.get("spf_s"), r.get("dm_s")))
scan.PAR = 25; scan.TRIES = 6; scan.OUT = D / f"dns_extra_{k}.jsonl"
print("retry", len(bad)); asyncio.run(scan.main(bad[k::n]))
