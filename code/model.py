"""Shared rules: how a domain is judged. Kept in one place so every figure uses the same definition."""
import csv, json, pathlib, collections, re
D = pathlib.Path(__file__).parent / "data"

# Addresses given by a free service or an internet provider: the business does not own the domain.
FREE = set("""gmail.com googlemail.com orange.fr wanadoo.fr hotmail.fr hotmail.com outlook.fr outlook.com yahoo.fr yahoo.com
sfr.fr free.fr live.fr live.com laposte.net icloud.com me.com mac.com msn.com bbox.fr neuf.fr club-internet.fr numericable.fr
numericable.com aol.com aliceadsl.fr cegetel.net 9online.fr noos.fr gmx.fr gmx.com protonmail.com proton.me pm.me ymail.com
nordnet.fr ozone.net akeonet.com voila.fr tele2.fr dbmail.com hotmail.be mail.com pro.sfr.fr sfr.com orange.com wanadoo.com
free.com modulonet.fr evhr.net evc.net estvideo.fr calixo.net tv-com.net infonie.fr libertysurf.fr worldonline.fr freesbee.fr
wibox.fr vialis.net bluewin.ch skynet.be mediaserv.net canl.nc lagoon.nc mls.nc nautile.nc mail.pf only.fr outlook.com.fr
gmail.fr orange.fr.fr yahoo.co.uk hotmail.co.uk hotmail.it caramail.com caramail.fr netcourrier.com mailo.com ovh.fr""".split())

SECOND = {"asso.fr", "com.fr", "gouv.fr", "nom.fr", "tm.fr", "co.uk", "notaires.fr", "avocat.fr", "cci.fr"}
def org(d):
    p = d.split(".")
    return d if len(p) <= 2 else ".".join(p[-3:]) if ".".join(p[-2:]) in SECOND else ".".join(p[-2:])

def tags(rec):
    out = {}
    for part in rec.split(";"):
        k, _, v = part.partition("=")
        if _: out.setdefault(k.strip().lower(), v.strip().lower())
    return out

def dmarc(dns, d):
    """block: asks for fakes to be quarantined or refused; watch: p=none; none: nothing published; unknown: DNS failure"""
    r = dns.get(d)
    if not r or r.get("dm_s") in (None, "fail"): return "unknown"
    recs, key = r.get("dm") or [], "p"
    if not recs and org(d) != d:
        up = dns.get(org(d))
        if up is None or up.get("dm_s") in (None, "fail"): return "unknown"
        recs = up.get("dm") or []; key = "sp"
    if len(recs) != 1: return "none"                    # two records: receivers ignore both
    t = tags(recs[0]); p = t.get("sp", t.get("p", "")) if key == "sp" else t.get("p", "")
    if p in ("quarantine", "reject"):
        if t.get("t") == "y" or t.get("pct") == "0": return "watch"
        return "block"
    return "watch" if p == "none" else "none"

def spf(dns, d):
    r = dns.get(d)
    if not r or r.get("spf_s") in (None, "fail"): return "unknown"
    s = r.get("spf") or []
    if not s: return "none"
    if len(s) > 1: return "broken"
    m = re.findall(r"(?:^|\s)([-~?+]?)all(?=\s|$)", s[0].lower())
    if m: return {"-": "strict", "~": "soft", "?": "neutral"}.get(m[-1], "open")
    return "redirect" if "redirect=" in s[0].lower() else "neutral"

def status(dns, d):
    """gone: the domain does not exist; nomail: exists, receives no mail; live: receives mail; unknown"""
    r = dns.get(d)
    if not r or r["mx_s"] == "fail": return "unknown"
    if r["mx_s"] == "nx": return "gone"
    if r["mx_s"] == "ok": return "nomail" if all(h in ("", ".") for _, h in r["mx"]) else "live"
    return "nomail"

def load_dns():
    o = {}
    for f in sorted(D.glob("dns_[0-9]*.jsonl")) + sorted(D.glob("dns_extra*.jsonl")):
        for l in open(f): j = json.loads(l); o[j["d"]] = j
    return o
def rows(n): return list(csv.DictReader(open(D / f"{n}.csv")))
