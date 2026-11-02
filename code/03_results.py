"""Every number used anywhere (data/results.json), the reusable data tables (data/*.csv) and the page data
(data/site.json).

Definitions (see 01_clean.py for the member rules and fate patterns):
  * venue: a Wikidata item in at least one "Venues of the ..." category that is not excluded (lists, villages, media
    centres, events); kinds: built venue, open air site, town/district/campus;
  * a Games' venue count: its non-excluded members; Youth Games are kept separate throughout;
  * held: closing ceremony on or before 2 November 2026 (Youth Games: up to 2024);
  * centre of a Games: the median latitude and median longitude of its located venues (linear features such as rivers
    and roads, mapped at an arbitrary point of their article, left out). The same rule for every Games, so that small
    resorts missing from Natural Earth are treated like big cities; the host city's Natural Earth point (matched by
    name and present-day country) is shown on the map;
  * spread: great circle distance from the centre to each venue with coordinates (all kinds); median and maximum;
  * reuse: a venue listed in the categories of two or more Games;
  * fates: built venues that served at least one held Games; shares are of all such venues, and of those whose fate the
    sources state ("known"); era = the year of the first Games the venue served."""
import io
import numpy as np, pandas as pd
from common import *

VN = pd.read_pickle(f"{WORK}/venues.pkl")
G = pd.read_pickle(f"{WORK}/games.pkl")
PL = pd.read_pickle(f"{WORK}/places.pkl")
CM = jload(f"{DATA}/countries.json")
CHK = jload(f"{WORK}/checks.json")
WP = jload(f"{RAW}/wiki_pages.json")
pc = lambda a, b: round(100 * a / b, 2) if b else None
R = {}

V = VN[VN.kind != "excluded"].copy().reset_index(drop=True)
GK = G[G.has_cat].copy()
GK["order"] = range(len(GK))
GK = GK.sort_values(["year", "season"]).reset_index(drop=True)
HELD = set(GK[GK.held].key)
MAIN = lambda k: not k.split(" ", 1)[1].startswith("Youth")
V["any_held"] = V.games.map(lambda gs: any(g in HELD for g in gs))
V["first_year"] = V.games.map(lambda gs: min(int(g[:4]) for g in gs))
V["first_held_year"] = V.games.map(lambda gs: min([int(g[:4]) for g in gs if g in HELD] or [0]))
V["main_games"] = V.games.map(lambda gs: [g for g in gs if MAIN(g)])

# ---------------- centres ----------------
NE_COUNTRY = {"United States": "United States of America", "Soviet Union": "Russia", "West Germany": "Germany", "Yugoslavia": "Bosnia and Herzegovina"}
NE_NAME = {"Montreal": "Montréal", "Antwerp": "Antwerpen", "Milan and Cortina d'Ampezzo": "Milan"}
LINEAR = re.compile(r"road|street|avenue|boulevard|highway|thoroughfare|river|canal|channel|motorway", re.I)
V["linear"] = V.types.map(lambda ts: any(LINEAR.search(t) for t in ts))


def centres():
    """Centre of each Games = median latitude and median longitude of its located venues (linear features left out).
    Also the host city's Natural Earth point, where there is one, for the map."""
    cent, host = {}, {}
    for g in GK.itertuples():
        nm = NE_NAME.get(g.city, g.city); ct = NE_COUNTRY.get(g.country, g.country)
        m = PL[((PL.name == nm) | (PL.ascii == nm)) & (PL.country == ct)].sort_values("pop", ascending=False)
        vv = V[V.games.map(lambda gs: g.key in gs) & V.lat.notna() & ~V.linear]
        cent[g.key] = (float(vv.lat.median()), float(vv.lon.median()), "median of venue coordinates")
        if len(m): host[g.key] = (float(m.iloc[0].lat), float(m.iloc[0].lon), m.iloc[0]["name"])
    return cent, host


cent, HOST = centres()
# No Winter Games has held events on another continent; a Winter category member more than 2,000 km from the centre
# is taken to be a category error and that link is dropped (two cases, both in Seefeld, Austria, listed under Sapporo
# 1972: the village and its Toni-Seelos-Olympiaschanze ski jump, which served Innsbruck 1964 and 1976).
DROP = []
for i, v in V.iterrows():
    keep = []
    for g in v.games:
        c = cent[g]
        if g.endswith("Winter") and v.lat == v.lat and v.lat is not None and float(km(c[0], c[1], v.lat, v.lon)) > 2000:
            DROP.append([v["name"], g, round(float(km(c[0], c[1], v.lat, v.lon)))])
        else:
            keep.append(g)
    V.at[i, "games"] = keep
V["n_games"] = V.games.map(len)
assert [d[:2] for d in DROP] == [["Seefeld in Tirol", "1972 Winter"], ["Toni-Seelos-Olympiaschanze", "1972 Winter"]] and min(d[2] for d in DROP) > 8000, DROP
V["first_year"] = V.games.map(lambda gs: min(int(g[:4]) for g in gs))
V["first_held_year"] = V.games.map(lambda gs: min([int(g[:4]) for g in gs if g in HELD] or [0]))
V["main_games"] = V.games.map(lambda gs: [g for g in gs if MAIN(g)])
cent, HOST = centres()
R["centres"] = {k: {"lat": round(a, 4), "lon": round(b, 4), "src": s} for k, (a, b, s) in cent.items()}
n_ne = len(HOST)

# ---------------- venue x Games ----------------
rows = []
for v in V.itertuples():
    for g in v.games:
        c = cent[g]
        d = float(km(c[0], c[1], v.lat, v.lon)) if v.lat == v.lat and v.lat is not None else None
        rows.append({"qid": v.qid, "name": v.name, "games": g, "kind": v.kind, "lat": v.lat, "lon": v.lon, "linear": bool(v.linear), "km": None if v.linear else d})
VG = pd.DataFrame(rows)
VG["km"] = pd.to_numeric(VG.km)

# ---------------- per Games ----------------
gl = []
for g in GK.itertuples():
    a = VG[VG.games == g.key]; d = a.km.dropna()
    b = V[V.games.map(lambda gs: g.key in gs)]
    far = a.loc[a.km.idxmax()] if len(d) else None
    bf = b[b.kind == "built"]
    fates = {k: int((bf.fate == k).sum()) for k in FATE_KEYS}
    near = d[d <= np.percentile(d, 75) * 3] if len(d) else d
    gl.append({"key": g.key, "year": int(g.year), "season": g.season, "city": g.city, "country": g.country, "region": g.region, "open": g.open, "close": g.close,
               "held": bool(g.held), "note": g.note, "n": len(a), "built": int((a.kind == "built").sum()), "open_sites": int((a.kind == "open").sum()),
               "areas": int((a.kind == "area").sum()), "located": int(len(d)), "median_km": round(float(d.median()), 1) if len(d) else None,
               "max_km": round(float(d.max()), 1) if len(d) else None, "far_name": far["name"] if far is not None else "", "within_10": int((d <= 10).sum()),
               "within_10_pct": pc((d <= 10).sum(), len(d)), "within_50_pct": pc((d <= 50).sum(), len(d)), "over_100": int((d > 100).sum()),
               "clat": round(cent[g.key][0], 4), "clon": round(cent[g.key][1], 4), "hlat": round(HOST[g.key][0], 4) if g.key in HOST else None,
               "hlon": round(HOST[g.key][1], 4) if g.key in HOST else None, "fates": fates,
               "known": int(sum(v for k, v in fates.items() if k not in ("unknown",))), "reused": int((b.n_games >= 2).sum())})
R["games"] = gl
GD = {g["key"]: g for g in gl}
GT = pd.DataFrame(gl)
mainT = GT[~GT.season.str.startswith("Youth")]
heldM = mainT[mainT.held]
S, W = heldM[heldM.season == "Summer"], heldM[heldM.season == "Winter"]

R["source"] = {"categories": CHK["categories"], "member_rows": CHK["member_rows"], "titles": CHK["titles"], "items": CHK["venue_items_before_rules"],
               "venues": len(V), "excluded": int((VN.kind == "excluded").sum()), "built": int((V.kind == "built").sum()), "open": int((V.kind == "open").sum()),
               "area": int((V.kind == "area").sum()), "located": int(V.lat.notna().sum()), "unlocated": int(V.lat.isna().sum()),
               "located_pct": pc(V.lat.notna().sum(), len(V)), "with_extract": int(V.has_extract.sum()), "with_extract_pct": pc(V.has_extract.sum(), len(V)),
               "games": len(GK), "games_main": int((~GK.season.str.startswith("Youth")).sum()), "games_youth": int(GK.season.str.startswith("Youth").sum()),
               "held_main": len(heldM), "held_summer": len(S), "held_winter": len(W), "held_youth": int(GT[GT.season.str.startswith("Youth") & GT.held].shape[0]),
               "planned": [g["key"] for g in gl if not g["held"]], "first_year": int(GK.year.min()), "today": TODAY, "wd_items": CHK["wikidata_items"],
               "excl_rules": {k: int(v) for k, v in VN[VN.kind == "excluded"].kind_rule.value_counts().items()},
               "hosts_ne": n_ne, "hosts_not_ne": len(cent) - n_ne, "dropped_links": DROP, "linear": int(V.linear.sum()),
               "revid_hosts": WP["List of Olympic Games host cities"]["revid"], "revid_games": WP["Olympic Games"]["revid"], "revid_venues": WP["List of Olympic venues"]["revid"]}
R["source"]["venue_games_rows"] = len(VG)
assert R["source"]["games"] == 66 and R["source"]["held_main"] == 55

# ---------------- coverage check: Wikipedia's own count of venues per Games ----------------
LT = pd.read_html(io.StringIO(WP["List of Olympic venues"]["html"]))
cmp_ = []
for t, season in ((LT[5], "Summer"), (LT[9], "Winter")):
    for r in t.itertuples(index=False):
        y = int(str(r[0])[:4]); k = f"{y} {season}"
        if k in GD and r[1] == r[1]:
            cmp_.append({"key": k, "list": int(r[1]), "cat": GD[k]["n"], "cat_built_open": GD[k]["built"] + GD[k]["open_sites"]})
CMP = pd.DataFrame(cmp_)
R["coverage"] = {"n": len(CMP), "list_total": int(CMP.list.sum()), "cat_total": int(CMP.cat.sum()), "cat_bo_total": int(CMP.cat_built_open.sum()),
                 "corr": round(float(CMP.list.corr(CMP.cat)), 2), "rows": cmp_}

# ---------------- venues per Games over time ----------------
R["counts"] = {"summer_first": GD["1896 Summer"]["n"], "summer_max_key": S.loc[S.n.idxmax(), "key"], "summer_max": int(S.n.max()),
               "winter_first": GD["1924 Winter"]["n"], "winter_max_key": W.loc[W.n.idxmax(), "key"], "winter_max": int(W.n.max()),
               "summer_median": float(S.n.median()), "winter_median": float(W.n.median()),
               "summer_pre1940": round(float(S[S.year < 1940].n.mean()), 1), "summer_post1990": round(float(S[S.year >= 1990].n.mean()), 1),
               "winter_pre1940": round(float(W[W.year < 1940].n.mean()), 1), "winter_post1990": round(float(W[W.year >= 1990].n.mean()), 1),
               "la28": GD["2028 Summer"]["n"], "bris32": GD["2032 Summer"]["n"], "paris24": GD["2024 Summer"]["n"], "london12": GD["2012 Summer"]["n"],
               "built_summer_post1990": round(float(S[S.year >= 1990].built.mean()), 1), "built_summer_pre1940": round(float(S[S.year < 1940].built.mean()), 1)}

# ---------------- spread ----------------
def srow(g): return {"key": g["key"], "median_km": g["median_km"], "max_km": g["max_km"], "far": g["far_name"], "city": g["city"]}


R["spread"] = {"summer_median_of_medians": round(float(S.median_km.median()), 1), "winter_median_of_medians": round(float(W.median_km.median()), 1),
               "summer_most_compact": [srow(GD[k]) for k in S.sort_values("median_km").key.head(5)],
               "summer_most_spread": [srow(GD[k]) for k in S.sort_values("median_km", ascending=False).key.head(5)],
               "winter_most_compact": [srow(GD[k]) for k in W.sort_values("median_km").key.head(5)],
               "winter_most_spread": [srow(GD[k]) for k in W.sort_values("median_km", ascending=False).key.head(5)],
               "farthest": [srow(GD[k]) for k in heldM.sort_values("max_km", ascending=False).key.head(8)],
               "winter_over_summer_x": round(float(W.median_km.median()) / float(S.median_km.median()), 1),
               "summer_with_far": int((S.max_km > 1000).sum()), "summer_with_far_keys": [k for k in S[S.max_km > 1000].key],
               "summer_pre1990_mm": round(float(S[S.year < 1990].median_km.median()), 1), "summer_post1990_mm": round(float(S[S.year >= 1990].median_km.median()), 1),
               "winter_pre1990_mm": round(float(W[W.year < 1990].median_km.median()), 1), "winter_post1990_mm": round(float(W[W.year >= 1990].median_km.median()), 1)}
for k in ("1896 Summer", "1956 Summer", "2008 Summer", "2016 Summer", "2020 Summer", "2024 Summer", "2012 Summer", "2026 Winter", "1928 Winter", "1992 Winter",
          "2006 Winter", "2022 Winter", "2018 Winter", "1980 Winter", "1932 Winter", "2028 Summer", "2032 Summer", "2030 Winter", "1948 Winter", "1984 Summer"):
    R["spread"][k.replace(" ", "_")] = srow(GD[k]) | {"over_100": GD[k]["over_100"], "within_10_pct": GD[k]["within_10_pct"], "n": GD[k]["located"]}

# ---------------- reuse ----------------
ru = V[V.n_games >= 2].copy()
ru["n_main"] = ru.main_games.map(len)
ru["summer"] = ru.games.map(lambda gs: sum(g.endswith(" Summer") for g in gs)); ru["winter"] = ru.games.map(lambda gs: sum(g.endswith(" Winter") and "Youth" not in g for g in gs))
ru["youth"] = ru.games.map(lambda gs: sum("Youth" in g for g in gs))
ru = ru.sort_values(["n_games", "first_year"], ascending=[False, True])
R["reuse"] = {"n2": len(ru), "n2_pct": pc(len(ru), len(V)), "n3": int((V.n_games >= 3).sum()), "n4": int((V.n_games >= 4).sum()),
              "max": int(V.n_games.max()), "main2": int((ru.n_main >= 2).sum()),
              "summer_and_winter": int(((ru.summer >= 1) & (ru.winter >= 1)).sum()),
              "summer_and_winter_list": [r.name for r in ru[(ru.summer >= 1) & (ru.winter >= 1)].itertuples()],
              "with_youth": int((ru.youth >= 1).sum()), "youth_and_main": int(((ru.youth >= 1) & (ru.n_main >= 1)).sum()),
              "top": [{"name": r.name, "n": int(r.n_games), "games": r.games, "kind": r.kind, "fate": r.fate} for r in ru.head(30).itertuples()]}
R["reuse"]["top_built"] = [t for t in R["reuse"]["top"] if t["kind"] == "built"][:15]
R["reuse"]["top_built_n"] = len(R["reuse"]["top_built"])
COL = V[V.name == "Los Angeles Memorial Coliseum"].iloc[0]
R["reuse"]["coliseum"] = COL.games
for nm in ("Panathenaic Stadium", "Olympiastadion (Berlin)", "Stockholm Olympic Stadium"):
    if (V.name == nm).any(): R["reuse"][norm(nm).replace(" ", "_")] = V[V.name == nm].iloc[0].games
assert COL.games == ["1932 Summer", "1984 Summer", "2028 Summer"]
# Games with the most reused venues (share of their venues used by another Games too)
R["reuse"]["games_share"] = sorted([{"key": g["key"], "reused": g["reused"], "n": g["n"], "pct": pc(g["reused"], g["n"])} for g in gl if g["n"] >= 8],
                                   key=lambda r: -r["pct"])[:10]

# ---------------- fates ----------------
B = V[(V.kind == "built") & V.any_held].copy()
known = B[~B.fate.isin(["unknown", "planned"])]
f = {k: int((B.fate == k).sum()) for k in FATE_KEYS}
R["fates"] = {"n": len(B), "counts": f, "pct": {k: pc(v, len(B)) for k, v in f.items()}, "known": len(known), "known_pct": pc(len(known), len(B)),
              "pct_known": {k: pc(f[k], len(known)) for k in FATE_KEYS if k not in ("unknown", "planned")},
              "src": {k: int(v) for k, v in B.fate_src.replace("", "none").value_counts().items()},
              "gone": f["demolished"] + f["closed"] + f["temporary"], "gone_pct_known": pc(f["demolished"] + f["closed"] + f["temporary"], len(known)),
              "with_extract": int(B.has_extract.sum()), "with_extract_pct": pc(B.has_extract.sum(), len(B))}
era = []
for a, b, lab in ERAS:
    e = B[(B.first_held_year >= a) & (B.first_held_year <= (b if b < 2024 else 2026))]
    ek = e[~e.fate.isin(["unknown", "planned"])]
    row = {"era": lab, "n": len(e), "known": len(ek), "known_pct": pc(len(ek), len(e))}
    for k in FATE_KEYS:
        row[k] = int((e.fate == k).sum()); row[k + "_pct_known"] = pc((ek.fate == k).sum(), len(ek))
    row["gone_pct_known"] = pc(ek.fate.isin(["demolished", "closed", "temporary"]).sum(), len(ek))
    era.append(row)
R["fate_eras"] = era
for s_ in ("Summer", "Winter", "Youth"):
    e = B[B.games.map(lambda gs: any((s_ in g) if s_ == "Youth" else (g.endswith(" " + s_) and "Youth" not in g) for g in gs))]
    ek = e[~e.fate.isin(["unknown", "planned"])]
    R["fates"][s_.lower()] = {"n": len(e), "known": len(ek), "in_use_pct_known": pc((ek.fate == "in_use").sum(), len(ek)),
                              "demolished": int((e.fate == "demolished").sum()), "gone_pct_known": pc(ek.fate.isin(["demolished", "closed", "temporary"]).sum(), len(ek))}
DEM = B[B.fate == "demolished"].copy()
DEM["dyear"] = DEM.evidence.str.extract(r"\b(1[89]\d\d|20\d\d)\b")[0].astype(float)
DEM["last"] = DEM.games.map(lambda gs: max(int(g[:4]) for g in gs if g in HELD))
DEM["gap"] = DEM.dyear - DEM["last"]
dg = DEM.dropna(subset=["dyear"])
R["demolished"] = {"n": len(DEM), "with_year": len(dg), "median_gap": float(dg.gap.median()), "within_1": int((dg.gap <= 1).sum()),
                   "since2000": int((dg.dyear >= 2000).sum()),
                   "list": [{"name": r.name, "year": int(r.dyear) if r.dyear == r.dyear else None, "games": r.games, "evidence": r.evidence}
                            for r in DEM.sort_values(["dyear", "name"]).itertuples()]}
TMP = B[B.fate == "temporary"]
R["temporary"] = {"n": len(TMP), "list": [{"name": r.name, "games": r.games, "evidence": r.evidence} for r in TMP.itertuples()]}
R["fates"]["examples"] = {k: [{"name": r.name, "games": r.games, "evidence": r.evidence} for r in B[B.fate == k].sort_values("first_year").head(12).itertuples()]
                          for k in ("closed", "converted", "temporary")}
# Games-level, held main Games with at least 8 built venues and at least half of them with a known fate
gf = []
for g in gl:
    if g["held"] and not g["season"].startswith("Youth") and g["built"] >= 8 and g["known"] >= g["built"] / 2:
        gone = g["fates"]["demolished"] + g["fates"]["closed"] + g["fates"]["temporary"]
        gf.append({"key": g["key"], "built": g["built"], "known": g["known"], "gone": gone, "gone_pct_known": pc(gone, g["known"]), "in_use": g["fates"]["in_use"]})
R["fate_games"] = sorted(gf, key=lambda r: -r["gone_pct_known"])

# ---------------- host continents ----------------
cont = []
for reg in ["Europe", "North America", "Asia", "Oceania", "South America", "Africa"]:
    cont.append({"region": reg, "summer": int(((S.region == reg)).sum()), "winter": int(((W.region == reg)).sum()),
                 "youth": int(((GT.season.str.startswith("Youth")) & GT.held & (GT.region == reg)).sum()),
                 "planned": int(((~GT.held) & (GT.region == reg)).sum())})
R["continents"] = {"rows": cont, "europe_pct": pc(sum(c["summer"] + c["winter"] for c in cont if c["region"] == "Europe"), len(heldM)),
                   "europe_summer": cont[0]["summer"], "europe_winter": cont[0]["winter"], "na_summer": cont[1]["summer"], "na_winter": cont[1]["winter"],
                   "asia_summer": cont[2]["summer"], "asia_winter": cont[2]["winter"], "oce_summer": cont[3]["summer"], "sa_summer": cont[4]["summer"],
                   "africa_main": cont[5]["summer"] + cont[5]["winter"], "southern_winter": int(((W.region.isin(["Oceania", "South America", "Africa"]))).sum()),
                   "countries": int(heldM.country.replace(NE_COUNTRY).nunique()), "us_games": int((heldM.country == "United States").sum()),
                   "cities_repeat": sorted({g for g in heldM.city if (heldM.city == g).sum() >= 2})}
assert R["continents"]["africa_main"] == 0

# ---------------- headline examples ----------------
def vrow(nm):
    r = V[V.name == nm].iloc[0]
    return {"name": nm, "games": r.games, "fate": r.fate, "evidence": r.evidence, "capacity": r.capacity, "kind": r.kind}


R["ex"] = {norm(n).replace(" ", "_"): vrow(n) for n in ("Los Angeles Memorial Coliseum", "Panathenaic Stadium", "White City Stadium", "Wembley Stadium (1923)",
                                                         "Basketball Arena (London)", "Grand Palais Éphémère", "Herndon Stadium", "Cesana Pariol",
                                                         "Sarajevo Olympic Bobsleigh and Luge Track", "Carioca Arena 2", "Igman Olympic Jumps",
                                                         "Pyeongchang Olympic Stadium", "Olympic Stadium (Grenoble)", "National Stadium (Tokyo)",
                                                         "Centennial Olympic Stadium", "Copacabana Stadium", "Hellinikon Fencing Hall", "Teahupoʻo",
                                                         "Stockholm Olympic Stadium") if (V.name == n).any()}
R["meta"] = {"page": PAGE, "repo": REPO, "doi": DOI, "blog": BLOG, "slug": SLUG}

# ---------------- clean data out ----------------
gname = lambda k: f"{GD[k]['city']} {k}"
out = V.copy()
out["games_list"] = out.games.map(lambda gs: "; ".join(gs))
out["fate_label"] = out.fate.map(lambda f: FATE_NAME.get(f, "not assessed (not a building)") if f else "not assessed (not a building)")
out["sports_named"] = out.sports.map(lambda s: "; ".join(s))
from urllib.parse import quote
WURL = lambda t: "https://en.wikipedia.org/wiki/" + quote(t.replace(" ", "_"), safe="(),_'!:")   # percent-encoded, so en dashes in titles survive the house dash rule
out["wikipedia_url"] = out.name.map(WURL)
out["wikidata_types"] = out.types.map(lambda s: "; ".join(s))
out[["qid", "name", "wikipedia_url", "kind", "kind_rule", "lat", "lon", "games_list", "n_games", "capacity", "opened", "closed_wd", "demolished_wd", "fate", "fate_label",
     "fate_src", "evidence", "sports_named", "wikidata_types"]].rename(columns={"qid": "wikidata", "n_games": "games_count", "closed_wd": "wikidata_closed",
     "demolished_wd": "wikidata_demolished", "opened": "wikidata_opened", "fate_src": "fate_source", "evidence": "fate_evidence"}) \
    .sort_values(["games_list", "name"]).to_csv(f"{DATA}/venues.csv", index=False)
VG.assign(km=VG.km.round(1)).rename(columns={"qid": "wikidata", "km": "km_from_centre"}).to_csv(f"{DATA}/venue_games.csv", index=False)
GT.assign(**{f"fate_{k}": GT.fates.map(lambda d, k=k: d[k]) for k in FATE_KEYS}).drop(columns=["fates"]).rename(columns={"clat": "centre_lat", "clon": "centre_lon"}) \
    .to_csv(f"{DATA}/games.csv", index=False)
pd.DataFrame(era).to_csv(f"{DATA}/fates_by_era.csv", index=False)
ru.assign(games_list=ru.games.map(lambda gs: "; ".join(gs)))[["qid", "name", "kind", "n_games", "n_main", "summer", "winter", "youth", "games_list", "fate"]] \
    .rename(columns={"qid": "wikidata", "n_games": "games_count", "n_main": "main_games"}).to_csv(f"{DATA}/reused_venues.csv", index=False)
pd.DataFrame(cont).to_csv(f"{DATA}/host_continents.csv", index=False)
VN[VN.kind == "excluded"][["qid", "name", "kind_rule", "games"]].assign(games=lambda d: d.games.map(lambda gs: "; ".join(gs))) \
    .rename(columns={"qid": "wikidata", "kind_rule": "rule"}).to_csv(f"{DATA}/excluded_members.csv", index=False)

# ---------------- page data ----------------
GI = {g["key"]: i for i, g in enumerate(gl)}
KI = {"built": 0, "open": 1, "area": 2}
FI = {k: i for i, k in enumerate(FATE_KEYS)}
vrows = []
for v in V.sort_values("first_year").itertuples():
    vrows.append([v.name, None if v.lat != v.lat or v.lat is None else round(float(v.lat), 5), None if v.lon != v.lon or v.lon is None else round(float(v.lon), 5),
                  KI[v.kind], FI[v.fate] if v.fate else -1, [GI[g] for g in v.games], int(v.capacity) if v.capacity == v.capacity and v.capacity else None,
                  v.opened, v.sports, v.evidence, v.fate_src, quote(v.name.replace(" ", "_"), safe="(),_'!:")])
dist = {}
for r in VG.itertuples():
    if r.km == r.km: dist[f"{r.qid}|{r.games}"] = r.km
site = {"fates": FATES, "kinds": ["Built venue", "Open air site", "Town, district or campus"], "seasons": SEASON_COL,
        "games": [[g["key"], g["year"], g["season"], g["city"], g["country"], g["region"], g["open"], g["close"], g["held"], g["n"], g["built"], g["located"],
                   g["median_km"], g["max_km"], g["far_name"], g["clat"], g["clon"], [g["fates"][k] for k in FATE_KEYS], g["note"], g["reused"], g["hlat"], g["hlon"]] for g in gl],
        "cols": ["name", "lat", "lon", "kind", "fate", "games", "capacity", "opened", "sports", "evidence", "src", "wiki"], "venues": vrows}
jsave(site, f"{DATA}/site.json")
jsave(R, f"{DATA}/results.json", indent=1)
print("results ok", {k: os.path.getsize(f"{DATA}/{k}") // 1024 for k in ("site.json", "results.json", "venues.csv")})
print(R["source"]); print(R["coverage"]["corr"], R["coverage"]["list_total"], R["coverage"]["cat_total"]); print(R["counts"]); print({k: v for k, v in R["spread"].items() if not isinstance(v, dict)})
print(R["reuse"]["n2"], R["reuse"]["max"], R["reuse"]["summer_and_winter_list"], [(t["name"], t["n"]) for t in R["reuse"]["top"][:15]])
print(R["fates"]); print(R["fate_eras"]); print(R["continents"]); print(R["demolished"]["median_gap"], R["demolished"]["within_1"], R["temporary"]["n"])
print(R["fate_games"][:8])
