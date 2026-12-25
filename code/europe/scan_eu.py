"""Step 2. Same DNS questions as ../scan.py, for every website name and the registered domain above it. scan_eu.py <part> <parts>"""
import asyncio, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import scan
from names import *
ds = sorted({d for c in places().values() for hs in c.values() for h in hs for d in (h, org(h))})
k, n = int(sys.argv[1]), int(sys.argv[2])
scan.OUT = D / f"dns_{k}.jsonl"
print("domains", len(ds)); asyncio.run(scan.main(ds[k::n]))
