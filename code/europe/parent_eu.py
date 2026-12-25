"""Step 3b. Last pass for lookups that failed: data/need.txt, asked through OpenDNS, added to what the second machine found (data/remote_out.jsonl).
A name still without an answer stays 'fail' and is left out of the figures. Writes data/dns_extra_9.jsonl."""
import asyncio, json, pathlib, sys, time, collections
import dns.asyncquery, dns.message, dns.rcode, dns.rdatatype as rt
D = pathlib.Path(__file__).parent / "data"
got = {j["d"]: j for j in map(json.loads, open(D / "remote_out.jsonl"))}
need = [d for d in open(D / "need.txt").read().split() if d not in got or "fail" in (got[d]["mx_s"], got[d]["spf_s"], got[d]["dm_s"])]
lim = asyncio.Semaphore(40)
async def ask(n, t):
    for a in range(4):
        try:
            async with lim: r, _ = await dns.asyncquery.udp_with_fallback(dns.message.make_query(n, t), "208.67.222.222", timeout=4)
            if r.rcode() == dns.rcode.NXDOMAIN: return "nx", []
            if r.rcode() != dns.rcode.NOERROR: await asyncio.sleep(.5); continue
            o = [x for rr in r.answer if rr.rdtype == rt.from_text(t) for x in rr]
            o = [b"".join(x.strings).decode("utf8", "replace") if t == "TXT" else [x.preference, str(x.exchange).rstrip(".").lower()] for x in o]
            return ("ok" if o else "empty"), o
        except Exception: await asyncio.sleep(.3)
    return "fail", []
async def one(d):
    (a, m), (b, s), (c, k) = await asyncio.gather(ask(d, "MX"), ask(d, "TXT"), ask("_dmarc." + d, "TXT")); f = lambda l, v: [x for x in l if x.lower().strip().startswith(v)]
    return {"d": d, "t": int(time.time()), "mx_s": a, "mx": m, "spf_s": b, "spf": f(s, "v=spf1"), "dm_s": c, "dm": f(k, "v=dmarc1")}
async def go(): return await asyncio.gather(*[one(d) for d in need])
for j in asyncio.run(go()):
    o = got.get(j["d"])
    if o:                               # keep whichever machine got an answer, record by record
        for s, v in (("mx_s", "mx"), ("spf_s", "spf"), ("dm_s", "dm")):
            if j[s] == "fail": j[s], j[v] = o[s], o[v]
    got[j["d"]] = j
with open(D / "dns_extra_9.jsonl", "w") as f: [f.write(json.dumps(x) + "\n") for x in got.values()]
print("asked", len(need), "| all", len(got), collections.Counter(x["dm_s"] for x in got.values()), collections.Counter(x["mx_s"] for x in got.values()))
