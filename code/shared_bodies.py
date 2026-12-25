"""Town halls whose DMARC reports go to one of five shared public IT bodies. Writes out/organismes.json (totals only)."""
import collections, contextlib, io, json
with contextlib.redirect_stdout(io.StringIO()): import shared, analyse
BODIES = {"alpi40.fr": ("Agence landaise pour l'informatique (Alpi)", "Landes, Tarn-et-Garonne"), "smica.fr": ("SMICA", "Aveyron"), "girondenumerique.fr": ("Gironde Numérique", "Gironde"),
  "mail16.fr": ("ATD 16", "Charente"), "gersnumerique.fr": ("Gers Numérique", "Gers")}
c = collections.defaultdict(list)
for r in analyse.mai:
    t = shared.rua(r["d"])
    if t in BODIES: c[t].append(r["v"])
L = [dict(name=n, area=a, n=len(c[k]), block=c[k].count("block")) for k, (n, a) in BODIES.items()]
o = {"list": L, "five": {"n": sum(x["n"] for x in L), "block": sum(x["block"] for x in L)}}
json.dump(o, open("out/organismes.json", "w"), ensure_ascii=False, indent=1); print(o["five"])
