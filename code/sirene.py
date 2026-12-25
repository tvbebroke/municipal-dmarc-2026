"""Step 1b. Trade (NAF code) and size of each building firm, read from the national register as it streams."""
import csv, io, sys, pathlib
D = pathlib.Path(__file__).parent / "data"
want = {r["siren"] for r in csv.DictReader(open(D / "rge.csv"))}
r = csv.reader(io.TextIOWrapper(sys.stdin.buffer, "utf-8", newline=""))
h = next(r); ix = [h.index(c) for c in ("siren", "activitePrincipaleUniteLegale", "trancheEffectifsUniteLegale", "categorieEntreprise", "etatAdministratifUniteLegale")]
n = k = 0
with open(D / "sirene.csv", "w", newline="") as o:
    w = csv.writer(o); w.writerow("siren naf size cat state".split())
    for row in r:
        n += 1
        if row[ix[0]] in want: w.writerow([row[i] for i in ix]); k += 1
print("read", n, "matched", k, "of", len(want))
