"""Step 2. Ask the public DNS, for each domain: does it exist, where does its mail go (MX),
who may send for it (SPF), and what should be done with a fake (DMARC).

Only public DNS records are read, through public resolvers. No website is opened, no mail
server is contacted, no email is sent. Every answer keeps its status, so that "no record"
and "no answer" are never mixed up. Resumable: finished domains are skipped.
"""
import asyncio, csv, json, pathlib, sys, time, random
import httpx
import dns.asyncquery, dns.message, dns.rcode, dns.flags, dns.rdatatype

D = pathlib.Path(__file__).parent / "data"
RESOLVERS = ["https://cloudflare-dns.com/dns-query", "https://dns.google/dns-query"]
PAR = 90          # questions in flight, per process
TRIES = 4         # two per resolver before a domain is recorded as "fail"
OUT = D / "dns.jsonl"
CLIENTS = {}

async def ask(name, rtype):
    """returns (status, [records]); status: ok, empty, nx, fail"""
    start = random.randrange(2)
    for i in range(TRIES):
        srv = RESOLVERS[(start + i) % 2]
        try:
            q = dns.message.make_query(name, rtype, use_edns=0, payload=1232)
            r = await dns.asyncquery.https(q, srv, timeout=7, client=CLIENTS[srv], post=True)
        except Exception:
            await asyncio.sleep(0.2 * (i + 1)); continue
        rc = r.rcode()
        if rc == dns.rcode.NXDOMAIN: return "nx", []
        if rc != dns.rcode.NOERROR:
            await asyncio.sleep(0.2 * (i + 1)); continue
        want = dns.rdatatype.from_text(rtype); recs = []
        for rr in r.answer:
            if rr.rdtype != want: continue
            for x in rr:
                if rtype == "TXT": recs.append(b"".join(x.strings).decode("utf-8", "replace"))
                elif rtype == "MX": recs.append([x.preference, str(x.exchange).rstrip(".").lower()])
                else: recs.append(str(x).rstrip(".").lower())
        return ("ok" if recs else "empty"), recs
    return "fail", []

async def one(d):
    o = {"d": d, "t": int(time.time())}
    s, mx = await ask(d, "MX"); o["mx_s"], o["mx"] = s, mx
    if s == "fail": return o
    if s == "nx":
        o["ns_s"] = (await ask(d, "NS"))[0]; return o
    (ts, txt), (ds, dm) = await asyncio.gather(ask(d, "TXT"), ask("_dmarc." + d, "TXT"))
    o["spf_s"], o["spf"] = ts, [t for t in txt if t.lower().replace('"', "").strip().startswith("v=spf1")]
    o["dm_s"], o["dm"] = ds, [t for t in dm if t.lower().strip().startswith("v=dmarc1")]
    if s != "ok": o["a_s"] = (await ask(d, "A"))[0]
    return o

async def main(domains):
    done = {json.loads(l)["d"] for l in open(OUT)} if OUT.exists() else set()
    todo = [d for d in domains if d not in done]; random.Random(7).shuffle(todo)
    print("todo", len(todo), "done", len(done), flush=True)
    lim = httpx.Limits(max_connections=6, max_keepalive_connections=6)
    for u in RESOLVERS: CLIENTS[u] = httpx.AsyncClient(http2=True, limits=lim, timeout=8)
    q = asyncio.Queue(); [q.put_nowait(d) for d in todo]; t0 = time.time(); n = 0
    with open(OUT, "a") as f:
        async def work():
            nonlocal n
            while True:
                try: d = q.get_nowait()
                except asyncio.QueueEmpty: return
                o = await one(d); f.write(json.dumps(o, ensure_ascii=False) + "\n"); n += 1
                if n % 2000 == 0: f.flush(); print(n, f"{n/(time.time()-t0):.0f}/s", flush=True)
        await asyncio.gather(*[work() for _ in range(PAR)])
    print("finished", n, f"{time.time()-t0:.0f}s", flush=True)

if __name__ == "__main__":
    ds = [l.strip() for l in open(D / "domains.txt") if l.strip()]
    if sys.argv[1] == "test":
        OUT = D / "dns_test2.jsonl"; ds = random.Random(1).sample(ds, int(sys.argv[2]))
    else:                                   # scan.py <part> <parts>
        k, n = int(sys.argv[1]), int(sys.argv[2]); OUT = D / f"dns_{k}.jsonl"; ds = ds[k::n]
    asyncio.run(main(ds))
