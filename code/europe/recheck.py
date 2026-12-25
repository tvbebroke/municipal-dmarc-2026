"""How stable is the reading? Asks another DNS service (OpenDNS, plain UDP/TCP) again for 1,500 domains drawn at random and compares the verdicts. Prints only."""
import asyncio, random, collections, time
import dns.asyncquery, dns.message, dns.rcode, dns.rdatatype
from analyse_eu import *
import analyse_eu
_, per = run(); al = [(d, v[0]) for k, x in per.items() if k not in ("EE", "MT", "CY") for d, v in x.items()]
s = random.Random(2026).sample(sorted(al), 1500); names = sorted({x for d, _ in s for x in (d, org(d))})
import dns as dnslib
async def go():
    lim = asyncio.Semaphore(40)
    async def one(d):
        async with lim:
            for a in range(4):
                try:
                    r, _ = await dnslib.asyncquery.udp_with_fallback(dnslib.message.make_query("_dmarc." + d, "TXT"), "208.67.222.222", timeout=3)
                    rc = r.rcode()
                    if rc not in (dnslib.rcode.NOERROR, dnslib.rcode.NXDOMAIN): raise ValueError
                    t = [b"".join(x.strings).decode("utf8", "replace") for rr in r.answer if rr.rdtype == dnslib.rdatatype.TXT for x in rr]
                    t = [x for x in t if x.lower().strip().startswith("v=dmarc1")]
                    return d, {"d": d, "dm": t, "dm_s": "ok" if t else "empty"}
                except Exception: await asyncio.sleep(.4 * (a + 1))
            return d, {"d": d, "dm_s": "fail"}
    return dict(await asyncio.gather(*[one(d) for d in names]))
t0 = time.time(); new = asyncio.run(go()); c = collections.Counter((a, model.dmarc(new, d)) for d, a in s)
print("seconds", round(time.time() - t0), "same", sum(v for (a, b), v in c.items() if a == b), "no answer", sum(v for (a, b), v in c.items() if b == "unknown"), "of", len(s)); print({k: v for k, v in c.items() if k[0] != k[1]})
