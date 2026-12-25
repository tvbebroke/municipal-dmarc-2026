"""From an official website to the domain we judge. Uses the Public Suffix List, so comune.x.mi.it and x.gv.at are cut correctly."""
import json, pathlib, collections, re, urllib.parse
D = pathlib.Path(__file__).parent / "data"
RULES = {l.split()[0] for l in open(D / "psl.dat", encoding="utf8") if l.strip() and not l.startswith("//")}
RULES |= {r.encode("idna").decode() for r in list(RULES) if not r.isascii() and "*" not in r and "!" not in r}
T = json.load(open(D / "types.json")) if (D / "types.json").exists() else {}
def org(h):
    p = h.split(".")
    for i in range(len(p)):
        s = ".".join(p[i:])
        if "!" + s in RULES: return s
        if s in RULES or "*." + ".".join(p[i+1:]) in RULES: return ".".join(p[i-1:]) if i else None
    return ".".join(p[-2:]) if len(p) > 1 else None
def host(u):
    try: h = (urllib.parse.urlsplit(u if "://" in u else "http://" + u).hostname or "").rstrip(".").lower()
    except ValueError: return None
    try: h = h.encode("idna").decode() if not h.isascii() else h
    except UnicodeError: return None
    h = re.sub(r"^www\d?\.", "", h)
    return h if re.fullmatch(r"[a-z0-9.-]+\.[a-z][a-z0-9-]+", h) and org(h) else None
KEEP = {"GB": r"(district|borough|county|city|unitary|metropolitan|principal|islands?) council|council area|unitary authority|local authority in", "IE": r"(county|city) council|local authority", "LV": r"^(municipality|state city) of latvia"}
FORMER = re.compile(r"former|abolished|historical|dissolved|kirchgemeinde|dzielnica|neighbou?rhood|grietenij")
def places():
    """{country: {item: [hosts]}}. An item with any 'former' type is left out; UK, Ireland, Latvia keep first-tier councils only."""
    o = {}
    for f in sorted(D.glob("??.json")):
        m = collections.defaultdict(set); ty = collections.defaultdict(set)
        for q, w, t in json.load(open(f)):
            ty[q].add(T.get(t, "").lower()); h = host(w)
            if h: m[q].add(h)
        k = KEEP.get(f.stem)
        o[f.stem] = {q: sorted(h) for q, h in m.items() if not any(FORMER.search(x) for x in ty[q]) and (not k or any(re.search(k, x) and "parish" not in x and "town council" not in x for x in ty[q]))}
    return o
