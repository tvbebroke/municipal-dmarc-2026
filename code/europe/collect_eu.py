"""Step 1. Municipalities and their official website, per country, from Wikidata (CC0). Keeps ids, websites and types only."""
import concurrent.futures as cf, json, pathlib, sys, time, urllib.parse, urllib.request
D = pathlib.Path(__file__).parent / "data"; D.mkdir(exist_ok=True)
C = dict(DE="Q183",IT="Q38",ES="Q29",PT="Q45",BE="Q31",NL="Q55",AT="Q40",CH="Q39",PL="Q36",CZ="Q213",SK="Q214",SE="Q34",NO="Q20",DK="Q35",FI="Q33",LU="Q32",HU="Q28",RO="Q218",BG="Q219",GR="Q41",HR="Q224",SI="Q215",EE="Q191",LT="Q37",IS="Q189",MT="Q233",CY="Q229")
LIVE = "FILTER NOT EXISTS {?m wdt:P576 ?x}"
Q = {k: f"SELECT DISTINCT ?m ?w ?t WHERE {{ ?m wdt:P17 wd:{v}; wdt:P856 ?w; wdt:P31 ?t. ?t wdt:P279* wd:Q15284. {LIVE} }}" for k, v in C.items()}
# France: communes only. UK and Ireland: the council is its own item, so take councils by type label. Latvia: by type label.
Q["FR"] = f"SELECT DISTINCT ?m ?w ?t WHERE {{ VALUES ?t {{wd:Q484170}} ?m wdt:P31 ?t; wdt:P856 ?w. {LIVE} }}"
def by_label(country, rx): return f"SELECT DISTINCT ?m ?w ?t WHERE {{ ?m wdt:P17 wd:{country}; wdt:P856 ?w; wdt:P31 ?t. ?t rdfs:label ?l. FILTER(LANG(?l)='en' && REGEX(LCASE(?l),'{rx}')) {LIVE} }}"
Q["GB"] = f"SELECT DISTINCT ?m ?w ?t WHERE {{ ?m wdt:P17 wd:Q145; wdt:P856 ?w; wdt:P31 ?t. FILTER(REGEX(STR(?w),'[.]gov[.](uk|wales|scot)')) {LIVE} }}"
Q["IE"] = by_label("Q27", "council|local authority|local government")
Q["LV"] = by_label("Q211", "municipality|state city|republican city")
Q["CH"] = f"SELECT DISTINCT ?m ?w ?t WHERE {{ VALUES ?t {{wd:Q70208}} ?m wdt:P31 ?t; wdt:P856 ?w. {LIVE} }}"
Q["EE"] = by_label("Q191", "municipality|rural municipality|urban municipality")
Q["LT"] = by_label("Q37", "municipality")
# Netherlands: statements that ended (merged municipalities) are left out
Q["NL"] = f"SELECT DISTINCT ?m ?w ?t WHERE {{ VALUES ?t {{wd:Q2039348}} ?m p:P31 ?s; wdt:P856 ?w. ?s ps:P31 ?t. FILTER NOT EXISTS {{?s pq:P582 ?e}} {LIVE} }}"
def ask(s):
    u = "https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(s)
    return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "municipality-dns-research/1.0"}), timeout=65).read())["results"]["bindings"]
def get(k):
    for a in range(3):
        try:
            r = [(x["m"]["value"].rsplit("/", 1)[1], x["w"]["value"], x["t"]["value"].rsplit("/", 1)[1]) for x in ask(Q[k])]
            json.dump(r, open(D / f"{k}.json", "w")); return k, len({x[0] for x in r})
        except Exception as e: err = str(e)[:80]; time.sleep(3)
    return k, "FAILED", err
def labels():
    t = sorted({x[2] for k in Q if (D / f"{k}.json").exists() for x in json.load(open(D / f"{k}.json"))}); o = {}
    for i in range(0, len(t), 250):
        for x in ask("SELECT ?t ?l WHERE { VALUES ?t {" + " ".join("wd:" + q for q in t[i:i+250]) + "} ?t rdfs:label ?l. FILTER(LANG(?l)='en') }"): o[x["t"]["value"].rsplit("/", 1)[1]] = x["l"]["value"]
    json.dump(o, open(D / "types.json", "w")); return len(t), len(o)
if __name__ == "__main__":
    with cf.ThreadPoolExecutor(4) as p:
        for r in p.map(get, sys.argv[1:] or Q): print(*r, flush=True)
    print("types", *labels())
