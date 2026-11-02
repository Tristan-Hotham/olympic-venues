"""Geography: a light world outline file for the page and figures (Natural Earth 1:50m countries, simplified), country
names, label positions and continents, city names for map labels, and the host city points used as the centre of each
Games (Natural Earth populated places, matched by name and present-day country)."""
from shapely.geometry import shape, mapping
import pandas as pd
from common import *

iso_of = lambda p: p["ISO_A3_EH"] if p.get("ISO_A3_EH") not in ("-99", None) else p["ADM0_A3"]
FIX = {"CNM": "CYP", "ESB": "CYP", "WSB": "CYP", "PSX": "PSE", "SAH": "ESH", "KAS": "IND", "SOL": "SOM"}


def rnd(c, k=2):
    if isinstance(c, (list, tuple)) and c and isinstance(c[0], (int, float)):
        return [round(c[0], k), round(c[1], k)]
    return [rnd(x, k) for x in c]


W50 = jload(f"{GEO}/ne_50m_admin_0_countries.geojson")
feats, meta = [], {}
for f in W50["features"]:
    p = f["properties"]; iso = FIX.get(iso_of(p), iso_of(p))
    gs = shape(f["geometry"]).simplify(0.03, preserve_topology=True)
    if gs.is_empty:
        continue
    gm = mapping(gs)
    feats.append({"type": "Feature", "properties": {"iso": iso}, "geometry": {"type": gm["type"], "coordinates": rnd(gm["coordinates"])}})
    if iso not in meta:
        nm = (p.get("NAME_EN") or p["NAME"]).replace("People's Republic of China", "China").replace("United States of America", "United States")
        meta[iso] = {"name": nm, "lx": round(p["LABEL_X"], 2), "ly": round(p["LABEL_Y"], 2), "pop": float(p.get("POP_EST") or 0), "continent": p["CONTINENT"],
                     "admin": p["ADMIN"]}
meta.get("CYP", {}).update(name="Cyprus")
jsave({"type": "FeatureCollection", "features": feats}, f"{DATA}/world.json")
jsave(meta, f"{DATA}/countries.json")

P = jload(f"{GEO}/ne_10m_populated_places_simple.geojson")
cities, places = [], []
for f in P["features"]:
    p = f["properties"]; pop = p.get("pop_max") or 0
    places.append({"name": p["name"], "alt": p.get("namealt") or "", "ascii": p.get("nameascii") or "", "country": p["adm0name"], "lat": p["latitude"], "lon": p["longitude"], "pop": int(pop)})
    if pop >= 250000 or p.get("adm0cap") == 1:
        cities.append({"name": re.sub(r"\s+", " ", p["name"]), "lat": round(p["latitude"], 3), "lon": round(p["longitude"], 3), "pop": int(pop)})
cities.sort(key=lambda c: -c["pop"])
jsave(cities, f"{DATA}/cities.json")
pd.DataFrame(places).to_pickle(f"{WORK}/places.pkl")
print("countries", len(meta), "cities", len(cities), "world", os.path.getsize(f"{DATA}/world.json") // 1024, "KB")
