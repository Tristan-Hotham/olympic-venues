"""Shared paths, groupings and helpers for the olympic-venues project.

Raw inputs (read by steps 01 to 03 only; steps 04 onward and the release use data/ alone):
  raw/wiki_wd_venues.json
      cats     the 66 English Wikipedia categories "Venues of the YYYY Summer/Winter/Youth Olympics" (size, pages, subcats)
      members  category -> article titles in it (pages only)
      info     title -> {c: coordinates from the article, wd: Wikidata id, ex: plain text intro extract, first 1,500
               characters} or {redirect: target title}
      wikidata_tsv  QLever result: for each Wikidata id, opening date (P1619), closing date (P3999), dissolved, abolished
               or demolished date (P576), capacity (P1083), state of use (P5817) and instance of (P31) with labels;
               one row per type
      English Wikipedia text is CC BY-SA 4.0; Wikidata is CC0.
  raw/wiki_pages.json
      parsed HTML with revision ids of "List of Olympic Games host cities", "Olympic Games" and "List of Olympic venues"
  /home/claude/newdata/raw/geo/ne_50m_admin_0_countries.geojson, ne_10m_populated_places_simple.geojson
      Natural Earth, public domain
"""
import json, gzip, os, re, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.environ.get("OV_RAW", os.path.join(ROOT, "raw"))
GEO = os.environ.get("OV_GEO", "/home/claude/newdata/raw/geo")
FONTS = os.environ.get("OV_FONTS", "/home/claude/ref/fonts")
DATA = os.path.join(ROOT, "data")
WORK = os.path.join(os.environ.get("OVTMP", "/dev/shm/olympicvenues"), "work")   # intermediates live in memory, not in the repo
for d in (DATA, WORK):
    os.makedirs(d, exist_ok=True)

SLUG = "olympic-venues"
PAGE = f"https://maps.tristanhotham.com/{SLUG}/"
REPO = f"https://github.com/Tristan-Hotham/{SLUG}"
DOI = "10.5281/zenodo.23878614"                # filled in by the publisher
BLOG = "https://blog.tristanhotham.com/2026/10/31/olympic-venues/"          # filled in by the publisher
AI = ("I wrote the text, with drafting and editing assistance from Claude (Anthropic), which also helped "
      "prepare the analysis code. I reviewed and checked all text and results.")
TODAY = "2026-11-02"           # the data snapshot: Games whose closing ceremony is after this date count as not yet held

# Fate classes, in legend order, with colours (page, figures, collage)
FATES = [("in_use", "Still in use", "#2E8B57"),
         ("converted", "Converted to another use", "#3D7DCA"),
         ("closed", "Closed, disused or gone", "#D98A1E"),
         ("demolished", "Demolished", "#C8322B"),
         ("temporary", "Temporary, removed after the Games", "#8E4DB0"),
         ("planned", "Planned or being built", "#2BA6A0"),
         ("unknown", "Not clear from the sources", "#A9A39A")]
FATE_NAME = {k: n for k, n, _ in FATES}
FATE_COL = {k: c for k, _, c in FATES}
FATE_KEYS = [k for k, _, _ in FATES]

# Kinds of category member (see 01_clean.py for the rules)
KINDS = [("built", "Built venue"), ("open", "Open air site (park, lake, road, mountain...)"), ("area", "Town, district or campus"),
         ("excluded", "Not a venue")]

SEASON_COL = {"Summer": "#C8322B", "Winter": "#2F5FA7", "Youth Summer": "#E0A11B", "Youth Winter": "#2E9A8C"}
ERAS = [(1896, 1936, "1896 to 1936"), (1948, 1988, "1948 to 1988"), (1992, 2026, "1992 to 2026")]


def jload(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def dash(v):
    """Remove em and en dashes and double hyphens from text (house style)."""
    if isinstance(v, str):
        v = re.sub(r"(\d)\s*[–—]\s*(\d)", r"\1 to \2", v)
        v = v.replace(" — ", ", ").replace("—", ", ").replace(" – ", ", ").replace("–", "-")
        while "--" in v:
            v = v.replace("--", "-")
        return v
    if isinstance(v, list):
        return [dash(x) for x in v]
    if isinstance(v, dict):
        return {k: dash(x) for k, x in v.items()}
    return v


def jsave(obj, path, indent=None):
    if os.path.abspath(path).startswith(DATA):
        obj = dash(obj)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent, separators=None if indent else (",", ":"))


def norm(s):
    s = unicodedata.normalize("NFKD", str(s))
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).lower()
    return re.sub(r"[\W_]+", " ", s).strip()


def get(R, path):
    v = R
    for k in path.split("."):
        v = v[int(k)] if isinstance(v, list) else v[k]
    return v


def fmt(v, f=None):
    if f is None or f == "raw": return str(v)
    if f == "int": return f"{round(float(v)):,}"
    if f == "pc": return f"{round(float(v))}%"
    if f == "pc1": return f"{float(v):.1f}%"
    if f == "f1": return f"{float(v):.1f}"
    if f == "f2": return f"{float(v):.2f}"
    if f == "k": return f"{float(v) / 1000:.1f}"
    raise ValueError(f)


def km(lat1, lon1, lat2, lon2):
    """Great circle distance in km (haversine, R = 6,371 km)."""
    import numpy as np
    p1, p2, l1, l2 = map(np.radians, (lat1, lat2, lon1, lon2))
    return 6371.0 * 2 * np.arcsin(np.sqrt(np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin((l2 - l1) / 2) ** 2))
