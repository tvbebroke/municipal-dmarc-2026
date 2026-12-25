"""Second reading of the French study through another DNS service (OpenDNS), 1,500 domains at random. Prints only."""
import asyncio, random, collections, dns.asyncquery, dns.message, dns.rcode, dns.rdatatype
import model, analyse
al = sorted({r["d"]: r["v"] for r in analyse.bat + analyse.mai}.items()); s = random.Random(2026).sample(al, 1500); L = asyncio.Semaphore(40)
async def one(d):
    for a in range(4):
        try:
            async with L: r, _ = await dns.asyncquery.udp_with_fallback(dns.message.make_query("_dmarc." + d, "TXT"), "208.67.222.222", timeout=3)
            if r.rcode() not in (0, 3): raise ValueError
            return d, {"dm_s": "ok", "dm": [t for rr in r.answer if rr.rdtype == 16 for x in rr for t in [b"".join(x.strings).decode("utf8", "replace")] if t.lower().strip().startswith("v=dmarc1")]}
        except Exception: await asyncio.sleep(.3)
    return d, {"dm_s": "fail"}
async def go(): return dict(await asyncio.gather(*[one(d) for d in sorted({x for d, _ in s for x in (d, model.org(d))})]))
n = asyncio.run(go()); c = collections.Counter((v, model.dmarc(n, d)) for d, v in s); print("same", sum(x for (a, b), x in c.items() if a == b), {k: v for k, v in c.items() if k[0] != k[1]})
