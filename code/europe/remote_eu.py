"""Second machine: reads domains on standard input, asks Google and Cloudflare over HTTPS, prints one JSON line per domain. Standard library only, leaves no file.
Run over ssh with the script on standard input; the list is given as the first argument, comma separated."""
import concurrent.futures as cf, http.client, json, random, re, sys, threading, time, urllib.parse
H = [("dns.google", "/resolve"), ("cloudflare-dns.com", "/dns-query")]; L = threading.local()
def ask(name, t):
    s = random.randrange(2)
    for a in range(5):
        h, p = H[(s + a) % 2]
        try:
            c = L.__dict__.setdefault(h, None) or http.client.HTTPSConnection(h, timeout=6); setattr(L, h, c)
            c.request("GET", f"{p}?name={urllib.parse.quote(name)}&type={t}", headers={"accept": "application/dns-json"}); j = json.loads(c.getresponse().read())
        except Exception: setattr(L, h, None); time.sleep(.3 * (a + 1)); continue
        if j["Status"] == 3: return "nx", []
        if j["Status"] != 0: time.sleep(.3 * (a + 1)); continue
        o = [x["data"] for x in j.get("Answer", []) if x["type"] == {"MX": 15, "TXT": 16}[t]]
        if t == "TXT": o = ["".join(re.findall(r'"((?:[^"\\]|\\.)*)"', x)) or x for x in o]
        else: o = [[int(x.split()[0]), x.split()[1].rstrip(".").lower()] for x in o]
        return ("ok" if o else "empty"), o
    return "fail", []
def one(d):
    o = {"d": d, "t": int(time.time())}; o["mx_s"], o["mx"] = ask(d, "MX")
    s, t = ask(d, "TXT"); o["spf_s"], o["spf"] = s, [x for x in t if x.lower().strip().startswith("v=spf1")]
    s, t = ask("_dmarc." + d, "TXT"); o["dm_s"], o["dm"] = s, [x for x in t if x.lower().strip().startswith("v=dmarc1")]
    return o
def main(ds):
    with cf.ThreadPoolExecutor(16) as p:
        for o in p.map(one, ds): print(json.dumps(o), flush=True)
