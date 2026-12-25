"""Step 1. Read three open lists and keep only what the study needs.

Kept per row: source, category, département, domain of the email address, domain of the
website, and for the building trades the SIREN (needed once, to look up trade and size).
Never kept: names, phone numbers, postal addresses, the part of an email before the @.
"""
import csv, io, json, re, sys, time, urllib.request, urllib.parse, collections, pathlib

DATA = pathlib.Path(__file__).parent / "data"
UA = {"User-Agent": "email-domain-study/1.0"}
csv.field_size_limit(10**9)

RGE = "https://data.ademe.fr/data-fair/api/v1/datasets/liste-des-entreprises-rge-2/lines"
MAIRIES = "https://api-lannuaire.service-public.fr/api/explore/v2.1/catalog/datasets/api-lannuaire-administration/exports/json"
TOURISM = ("https://static.data.gouv.fr/resources/datatourisme-la-plateforme-nationale-des-donnees-touristiques/"
           "cf247ad9-5bcd-4c8a-8f4d-f49f0803bca1/20261224-034945/datatourisme-place.csv")

DOM = re.compile(r"^(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}$")

def clean_domain(d):
    d = (d or "").strip().strip(".").lower()
    if not d: return ""
    try: d = d.encode("idna").decode()
    except Exception: return ""
    return d if DOM.match(d) else ""

def email_domain(e):
    e = (e or "").strip().replace(" ", "")
    if e.count("@") != 1: return ""
    return clean_domain(e.split("@")[1])

def site_domain(u):
    u = (u or "").strip()
    if not u: return ""
    if "//" not in u: u = "http://" + u
    try: h = urllib.parse.urlsplit(u).hostname or ""
    except ValueError: return ""
    h = clean_domain(h)
    return h[4:] if h.startswith("www.") else h

def dept(cp):
    cp = re.sub(r"\D", "", cp or "").zfill(5)[:5]
    if len(cp) != 5 or cp == "00000": return ""
    if cp[:2] == "20": return "2A" if cp[:3] in ("200", "201") else "2B"
    return cp[:3] if cp[:2] in ("97", "98") else cp[:2]

def get(url, tries=4):
    for i in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180)
        except Exception as e:
            print("  retry", i, e, file=sys.stderr); time.sleep(4 * (i + 1))
    raise SystemExit("failed: " + url)

def rge():
    url = RGE + "?" + urllib.parse.urlencode({"size": 10000, "select": "siret,code_postal,email,site_internet,domaine,organisme"})
    seen, rows = {}, 0
    while url:
        d = json.load(get(url)); rows += len(d["results"])
        for r in d["results"]:
            siren = (r.get("siret") or "")[:9]
            if len(siren) != 9: continue
            x = seen.setdefault(siren, {"dept": "", "mail": collections.Counter(), "site": collections.Counter(), "bad": 0, "dom": set()})
            x["dept"] = x["dept"] or dept(r.get("code_postal"))
            m, s = email_domain(r.get("email")), site_domain(r.get("site_internet"))
            if m: x["mail"][m] += 1
            elif (r.get("email") or "").strip(): x["bad"] += 1
            if s: x["site"][s] += 1
            x["dom"].add(r.get("domaine") or "")
        url = d.get("next") if d["results"] else None
        print("  rge", rows, len(seen), flush=True)
    for siren, x in seen.items():
        yield ["rge", "", x["dept"], x["mail"].most_common(1)[0][0] if x["mail"] else "",
               x["site"].most_common(1)[0][0] if x["site"] else "", siren]

def mairies():
    q = {"where": 'pivot like "mairie"', "select": "adresse_courriel,site_internet,code_insee_commune,nom"}
    for r in json.load(get(MAIRIES + "?" + urllib.parse.urlencode(q))):
        if not (r.get("nom") or "").startswith("Mairie"): continue
        insee = r.get("code_insee_commune") or ""
        d = insee[:3] if insee[:2] in ("97", "98") else insee[:2]
        try: sites = [s.get("valeur") for s in json.loads(r.get("site_internet") or "[]")]
        except Exception: sites = []
        mail = (r.get("adresse_courriel") or "").replace(",", ";").split(";")[0]
        yield ["mairie", insee, d, email_domain(mail), site_domain(sites[0]) if sites else "", ""]

# first match wins
KINDS = [("camping", {"Camping", "CampingAndCaravanning"}), ("hotel", {"Hotel", "HotelTrade"}),
         ("chambre", {"Guesthouse"}), ("vin", {"Winery", "WineCellar", "Vineyard"}),
         ("restaurant", {"Restaurant", "FastFoodRestaurant", "GourmetRestaurant", "BrasserieOrTavern", "BistroOrWineBar"})]

def tourism():
    f = csv.DictReader(io.TextIOWrapper(get(TOURISM), "utf-8", newline=""))
    seen_types, n = collections.Counter(), 0
    for r in f:
        n += 1
        t = {x.rsplit("#", 1)[-1].rsplit("/", 1)[-1] for x in r["Categories_de_POI"].split("|") if "datatourisme" in x}
        for x in t: seen_types[x] += 1
        kind = next((k for k, s in KINDS if t & s), None)
        if not kind: continue
        parts = re.split(r"#|\||<>", r["Contacts_du_POI"] or "")
        mails = [email_domain(p) for p in parts if "@" in p and "//" not in p]
        sites = [site_domain(p) for p in parts if p.startswith("http")]
        yield ["tourisme", kind, dept(r["Code_postal_et_commune"].split("#")[0]),
               next((m for m in mails if m), ""), next((s for s in sites if s), ""), ""]
    (DATA / "tourism_types.json").write_text(json.dumps(seen_types.most_common(120), indent=0))
    print("  tourism rows read", n, flush=True)

if __name__ == "__main__":
    for name in sys.argv[1:] or ["rge", "mairies", "tourism"]:
        with open(DATA / f"{name}.csv", "w", newline="") as o:
            w = csv.writer(o); w.writerow("source kind dept mail_domain site_domain siren".split()); n = 0
            for row in globals()[name](): w.writerow(row); n += 1
        print(name, n, flush=True)
