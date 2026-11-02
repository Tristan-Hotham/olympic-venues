"""Read the Wikipedia venue categories, Wikidata facts and the host city table; build one row per venue (Wikidata item)
with the Games it served, its kind, coordinates, capacity and fate, and one row per Games with its host.

Games. From the main table of "List of Olympic Games host cities" (Summer and Winter editions with opening and closing
ceremony dates; cancelled editions dropped) and the Youth Olympic Games line of its navigation box (host and year only).
A Games counts as held if its closing ceremony is on or before the data snapshot (2 November 2026); the Youth Games
have no dates in the sources, so those up to 2024 count as held and Dakar 2026 does not.

Members. Every article in a category "Venues of the YYYY Summer/Winter/Youth Olympics". Redirects are followed to their
target, and articles are merged by Wikidata item, so a venue used by several Games is one row.

Kinds (documented rules, applied in this order):
  excluded  (not a venue)
            E1 the category's own list article, Games articles, Wikimedia lists and disambiguation pages;
            E2 accommodation and hospitality: Olympic villages (Wikidata type Olympic Village or university dormitory, or
               "Village" in the title with "Olympic"), the federal prison at Ray Brook, built as the 1980 athletes'
               village, and national supporters' houses;
            E3 media and transport: media centres; railway stations named "... Station";
            E4 events rather than places: articles whose every Wikidata type is an event (exhibition, world's fair,
               recurring sporting event, tournament, agricultural show) unless the title names a course, venue or
               ground; ships (cargo ship, passenger vessel).
  built     a building or built sports facility: any Wikidata type naming one (stadium, arena, hall, rink, pool,
            velodrome, track, range, ski jump, golf course, racecourse, club...), checked before the next two;
  area      a town, district, neighbourhood, municipality or university campus (Wikidata types for settlements and
            administrative areas; educational institutions);
  open      an open air site: park, garden, lake, river, bay, sea, mountain, ski area, road, street, square, beach,
            military ground;
            then generic venue types (venue, building, structure, facility, landmark) count as built; members with no
            Wikidata type are classed from words in their title, and otherwise as built.
Fates (built venues only; see code below for the exact patterns): Wikidata first, then the English Wikipedia intro."""
import csv, io, html as _html
import numpy as np, pandas as pd
from common import *

V = jload(f"{RAW}/wiki_wd_venues.json")
WP = jload(f"{RAW}/wiki_pages.json")
INFO, MEM = V["info"], V["members"]
chk = {"categories": len(V["cats"]), "member_rows": sum(len(v) for v in MEM.values()), "titles": len(set(t for v in MEM.values() for t in v)),
       "info_redirects": sum("redirect" in v for v in INFO.values())}
assert chk["categories"] == 66

# ---------------- Games ----------------
H = WP["List of Olympic Games host cities"]
T = pd.read_html(io.StringIO(H["html"]))[0]
T.columns = ["x", "year", "summer", "winter", "city", "country", "region", "open", "close", "ref"]
clean = lambda s: re.sub(r"\[[a-z]\]", "", str(s)).strip()
games = []
SPECIAL = {(1956, "Summer"): ("Melbourne", "Australia", "Oceania", "Equestrian events were held in Stockholm"),
           (2026, "Winter"): ("Milan and Cortina d'Ampezzo", "Italy", "Europe", ""),
           (2030, "Winter"): ("French Alps", "France", "Europe", "Speed skating planned for Heerenveen, Netherlands")}
for r in T.itertuples():
    season = "Summer" if isinstance(r.summer, str) else "Winter"
    if "Cancelled" in str(r.open):
        continue
    y = int(r.year); city, country, region = clean(r.city), clean(r.country), clean(r.region); note = ""
    if (y, season) in SPECIAL:
        city, country, region, note = SPECIAL[(y, season)]
    dates = re.findall(r"\d{1,2} [A-Z][a-z]+ \d{4}", clean(r.open)), re.findall(r"\d{1,2} [A-Z][a-z]+ \d{4}", clean(r.close))
    o, c = pd.Timestamp(dates[0][0]), pd.Timestamp(dates[1][0])
    games.append({"key": f"{y} {season}", "year": y, "season": season, "city": city, "country": country, "region": region, "open": o.strftime("%Y-%m-%d"),
                  "close": c.strftime("%Y-%m-%d"), "held": bool(c <= pd.Timestamp(TODAY)), "note": note, "numeral": clean(r.summer if season == "Summer" else r.winter)})
assert len(games) == 59 and games[0]["key"] == "1896 Summer"
txt = _html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", H["html"])))
yl = re.search(r"Youth Olympic Games Summer (.*?) Winter (.*?) \^", txt)
for season, part in (("Youth Summer", yl.group(1)), ("Youth Winter", yl.group(2))):
    for y, city in re.findall(r"(\d{4}) ([A-Z][^\d]*?)(?= \d{4}|$)", part.strip()):
        if city.strip() in ("TBD",):
            continue
        games.append({"key": f"{y} {season}", "year": int(y), "season": season, "city": city.strip(), "country": "", "region": "", "open": "", "close": "",
                      "held": int(y) <= 2024, "note": "", "numeral": ""})
YC = {"Singapore": ("Singapore", "Asia"), "Nanjing": ("China", "Asia"), "Buenos Aires": ("Argentina", "South America"), "Dakar": ("Senegal", "Africa"),
      "Innsbruck": ("Austria", "Europe"), "Lillehammer": ("Norway", "Europe"), "Lausanne": ("Switzerland", "Europe"), "Gangwon": ("South Korea", "Asia"),
      "Dolomites and Valtellina": ("Italy", "Europe")}
for g in games:
    if g["season"].startswith("Youth"):
        g["country"], g["region"] = YC[g["city"]]           # country of the host city or region (the sources give the city only)
G = pd.DataFrame(games)

# categories -> Games keys
CAT = {}
for c in MEM:
    m = re.fullmatch(r"Venues of the (\d{4}) (Summer|Winter) (Youth )?Olympics", c)
    season = ("Youth " if m.group(3) else "") + m.group(2)
    k = f"{m.group(1)} {season}"
    assert k in set(G.key), k
    CAT[c] = k
G["has_cat"] = G.key.isin(set(CAT.values()))
chk["games_in_table"] = len(G); chk["games_with_category"] = int(G.has_cat.sum())

# ---------------- Wikidata ----------------
rows = [r for r in csv.reader(io.StringIO(V["wikidata_tsv"]), delimiter="\t") if len(r) == 9 and not r[0].startswith("?")]
qid = lambda u: u.rsplit("/", 1)[-1].rstrip(">")
lab = lambda s: s.rsplit("@", 1)[0].strip('"') if s else ""
WD = {}
for v, op, cl, de, cap, st, stl, ty, tyl in rows:
    q = qid(v); w = WD.setdefault(q, {"open": set(), "close": set(), "demol": set(), "cap": set(), "state": set(), "types": set()})
    for k, x in (("open", op), ("close", cl), ("demol", de)):
        if x: w[k].add(x[:10])
    if cap: w["cap"].add(float(cap))
    if stl: w["state"].add(lab(stl))
    if tyl: w["types"].add(lab(tyl))
chk["wikidata_items"] = len(WD)

# ---------------- members -> venues ----------------
def resolve(t):
    seen = set()
    while "redirect" in INFO.get(t, {}) and t not in seen:
        seen.add(t); t = INFO[t]["redirect"]
    return t


ven = {}
for c, titles in MEM.items():
    for t0 in titles:
        t = resolve(t0); i = INFO.get(t)
        if i is None or "wd" not in i:
            # a redirect to an article outside the inputs: the category's own list page redirecting to the Games article
            assert re.match(r"\d{4} (Summer|Winter) (Youth )?Olympics$", t), (t0, t)
            continue
        q = i["wd"]
        v = ven.setdefault(q, {"qid": q, "title": t, "titles_seen": set(), "games": set(), "info": i})
        v["titles_seen"].add(t0); v["games"].add(CAT[c])
chk["venue_items_before_rules"] = len(ven)

# ---------------- kinds ----------------
EVENT_T = r"^(exhibition|world's fair|colonial exhibition|trade fair|agricultural show|recurring sporting event|recurring event|tournament|championship|sports competition|auto race|fair)$"
BUILT_T = (r"stadium|arena|\bhall\b|rink|velodrome|\bgym|swimming|\bpool|track|\brange\b|ski jump|bobsleigh|luge|toboggan|golf|horse racing|race track|racecourse|"
           r"sports complex|sports venue|tennis|baseball|cricket|rugby|football venue|football playing|ball game|basketball|hockey pitch|pitch|sports field|sports club|"
           r"yacht club|country club|golf club|gentlemen's club|club$|convention center|exhibition park|fair ground|whitewater|rowing|equestrian|fronton|budōkan|kyūdōjō|"
           r"bowling|sambadrome|lido|leisure center|National Training Center|swimming center|Palace of Sports|cycling track|sports school|sports institute|"
           r"skiing stadium|ski stadium|winter sports venue|ice hockey|speed skating|athletics track|music venue|concert hall|opera house|theatre|movie theater|"
           r"performing arts|arts center|cultural center|museum|palace|château|castle|fortress\b|\bfort\b|tower|pavilion|amphitheatre|thermae|basilica|Rathaus|"
           r"barracks|cinema|studio|observatory|zoo|marina|wharf|pier|bridge|triumphal arch|office building|public building|historic building|building complex|university building")
AREA_T = (r"city|town|village|commune|comune|municipalit|borough|district|neighbo|suburb|quarter|settlement|locality|area of London|ward|precinct|frazione|"
          r"Ortschaft|Ortsteil|arrondissement|department of|county|unitary authority|census-designated|capital|territorial demarcation|lieu-dit|spa town|"
          r"resort town|seaside resort|Lutherstadt|unparished|urban area|cadastral|former administrative|university|college|educational institution|academy|"
          r"secondary school|higher education|delegated commune|associated commune|populated place|major regional center|planned community")
OPEN_T = (r"park|garden|lake|lagoon|river|\bbay\b|cove|strait|estuary|channel|canal|reservoir|\bdam\b|beach|coast|island|mountain|\bhill|volcan|plateau|"
          r"promontory|forest|nature|protected area|ski resort|ski area|slope|piste|road|street|avenue|boulevard|thoroughfare|highway|square|zócalo|pedestrian|"
          r"surf spot|harbor|\bport\b|seaport|military|camp\b|airbase|garrison|reclaimed land|viewpoint|alpine group|highest point|crater|urban wild|"
          r"free flight|place-of-arms|real property|backlot|submerged|inlet|inland sea|breakwater|Ilag|natural heritage|tourist destination|grave field|archaeological")
GENERIC_T = r"venue|building|structure|facility|landmark|monument|heritage|historic site|organization|business|company|tourist attraction|ensemble|olympic park|facility"
TITLE_BUILT = r"\b(Stadium|Arena|Hall|Rink|Velodrome|Pool|Gymnasium|Dome|Centre|Center|Range|Field|Club)\b"
TITLE_OPEN = r"\b(Park|Lake|Lagoon|River|Bay|Harbour|Harbor|Beach|Course|Road|Street|Avenue|Way|Mountain|Forest|Reservoir|Basin|Canal|Fjord|Sea|Island|Hill)\b"


def kind_of(v):
    t, i = v["title"], v["info"]; ty = WD.get(v["qid"], {}).get("types", set()); ex = i.get("ex", "")
    seen = " ".join(sorted(v["titles_seen"]))
    if re.match(r"^(Venues of|List of)|^\d{4} (Summer|Winter) (Youth )?Olympics$", t) or any(re.search(r"Wikimedia", x) for x in ty):
        return "excluded", "E1 list, Games or disambiguation page"
    if any(x in ("Olympic Village", "university dormitory") for x in ty) or re.search(r"Olympic.*Village|Village.*Olymp|Youth Olympic Village", t) \
            or "United States federal prison" in ty:
        return "excluded", "E2 athletes' accommodation"
    if re.search(r"Heineken House|Holland House", t):
        return "excluded", "E2 athletes' accommodation"
    if re.search(r"Media Centre|Broadcast", seen) or ("railway station" in ty and re.search(r"Station$", t)):
        return "excluded", "E3 media centre or railway station"
    if ty & {"cargo ship", "passenger vessel"}:
        return "excluded", "E4 ship"
    if ty and all(re.search(EVENT_T, x) for x in ty) and not re.search(r"Course|Venue|Ground|Arena|Stadium|Centre|Center|Hall|Park|Field|Range", t):
        return "excluded", "E4 event, not a place"
    tl = sorted(ty)
    if any(re.search(BUILT_T, x, re.I) for x in tl): return "built", "type"
    if any(re.search(AREA_T, x, re.I) for x in tl): return "area", "type"
    if any(re.search(OPEN_T, x, re.I) for x in tl): return "open", "type"
    if any(re.search(GENERIC_T, x, re.I) for x in tl): return "built", "generic type"
    if re.search(TITLE_BUILT, t): return "built", "title"
    if re.search(TITLE_OPEN, t): return "open", "title"
    return "built", "default (no Wikidata type)"


for v in ven.values():
    v["kind"], v["kind_rule"] = kind_of(v)

# ---------------- fates ----------------
# Built venues only. Order: Wikidata (dates and types), then the English Wikipedia intro, read sentence by sentence.
# Wikidata dates earlier than the last Games a venue served cannot describe its end (e.g. a railway station's
# dissolution date on a building later used as an arena), so they are ignored.
# In the intro, demolition, closure and conversion count only when the sentence's subject is the venue itself: "It",
# "The stadium/arena/hall...", or the article's own name, at most three words before the verb. This skips sentences
# about a predecessor, a neighbour or a part ("the bobsleigh start was demolished").
SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")
NOUN = (r"venue|stadium|arena|hall|building|ground|track|rink|velodrome|complex|facility|pool|centre|center|range|site|course|structure|gymnasium|gym|field|"
        r"theatre|theater|dome|oval|run|park|club|pavilion|auditorium|palace|forum|coliseum|bowl|hippodrome|racecourse|circuit|amphitheatre|shooting stand")
ADV = r"(?:\s+(?:later|subsequently|eventually|finally|completely|fully|then|largely|since|also|officially|permanently|soon|quickly|entirely))?"
VERB_DEM = r"(?:demolished|torn down|razed|pulled down|knocked down|destroyed by (?:a )?fire|destroyed in (?:a )?fire)"
VERB_CON = r"(?:converted|transformed|turned|redeveloped|repurposed|refitted)\s+(?:in)?to"


def subj(name):
    base = re.escape(re.sub(r"\s*\(.*?\)\s*", " ", name).strip())
    return rf"(?:\bIt|\bit|\b[Tt]he (?:\w+\s+){{0,2}}(?:{NOUN})s?|{base})"


def pats(name):
    S = subj(name)
    aux = r"\s+(?:was|were|has|have|had|is being)" + ADV + r"(?:\s+been)?" + ADV
    return {
        "dem": re.compile(S + r"(?:\s+\S+){0,3}?" + aux + r"\s+" + VERB_DEM + r"\b"),
        "dem2": re.compile(r"\b(?:[Dd]emolition of (?:the|this) (?:" + NOUN + r")|until (?:its|the) demolition|before its demolition)\b"),
        "tmp": re.compile(r"\b(?:temporary (?:[\w-]+\s+){0,3}?(?:" + NOUN + r"|stands|structure|firing range|facility)|" + S + r"(?:\s+\S+){0,3}?\s+(?:was|were)" + ADV + r"\s+(?:dismantled|disassembled|removed)\b)", re.I),
        "clo": re.compile(r"(?:" + S + r"(?:\s+\S+){0,3}?\s+(?:was|were|has been|had been)" + ADV + r"\s+closed(?:\s+down)?\b(?!\s+for\b)|"
                          r"\b(?:is|was|lies|remains|stands|became) (?:now )?(?:an? )?(?:abandoned|derelict|disused|defunct)\b|\b(?:has|had) been abandoned\b|"
                          r"\bwas abandoned\b|\bfell into (?:disrepair|disuse)\b|\bis a former\b|\bno longer (?:used|in use|exists|operational)\b|\bclosed its doors\b|"
                          r"\bceased (?:operations|operating|to operate)\b|\b(?:lies|left|stands|remained) (?:unused|empty|idle)\b)"),
        "con": re.compile(S + r"(?:\s+\S+){0,3}?\s+(?:was|were|has|have|had)" + ADV + r"(?:\s+been)?" + ADV + r"\s+" + VERB_CON + r"\b|"
                          + S + r"\s+now (?:houses|serves as|operates as|is used as)\b"),
    }


P_USE = re.compile(r"\b(?:is (?:currently |still |now |mainly |mostly |primarily |regularly )?(?:used|home)|home (?:ground|stadium|venue|arena|field|ice|course|of)|"
                   r"is the home|(?:is|are) (?:currently )?(?:in use|open|operated)|hosts\b)")
P_REBUILT = re.compile(r"\b(?:demolished and rebuilt|demolished in \d{4} and construction of a new|demolished and replaced by a new|rebuilt on the same site|reopened)\b")
NOT_HERE = re.compile(r"\b(?:replacement of|replaced the|which (?:was|were)|predecessor|previous|former steel|the latter|when needed|during the|pitch|surface|turf|"
                      r"for the (?:Games|Olympics|riding|event)|bobsleigh start|ski jump(?!ing hill)|old stand|(?:main|upper|lower|north|south|east|west|old|new) stands?|grandstand|roof|partially|partly|part of|"
                      r"original|construction of a new)\b", re.I)
ANCIENT = re.compile(r"ancient|archaeolog|Roman|basilica|thermae|castle|palace|château|monument", re.I)


def sentences(ex):
    return [s.strip() for s in SENT.split(re.sub(r"\s+", " ", ex)) if s.strip()]


def first_hit(ss, pat):
    for s in ss:
        if pat.search(s) and not NOT_HERE.search(s):
            return s
    return None


def fate_of(v, last_year):
    """Return (fate, source, evidence). Wikidata first, then the intro; 'unknown' if neither says clearly."""
    w = WD.get(v["qid"], {}); ty = w.get("types", set()); st = w.get("state", set())
    dem = sorted(d for d in w.get("demol", ()) if int(d[:4]) >= last_year)
    clo = sorted(d for d in w.get("close", ()) if int(d[:4]) >= last_year)
    if ty & {"temporary sports venue", "temporary structure"}:
        return "temporary", "wikidata", "Wikidata: instance of " + " and ".join(sorted(ty & {"temporary sports venue", "temporary structure"}))
    op = sorted(w.get("open", ()))
    if dem and op and int(dem[0][:4]) - last_year <= 1 and last_year - int(op[0][:4]) <= 2:
        # opened for the Games and gone within a year of them: a temporary venue
        return "temporary", "wikidata", f"Wikidata: opened {op[0][:4]}, demolished or dissolved {dem[0][:4]} (P1619, P576)"
    if dem:
        return "demolished", "wikidata", f"Wikidata: dissolved, abolished or demolished date {dem[0][:4]} (P576)"
    if "destroyed building or structure" in ty:
        return "demolished", "wikidata", "Wikidata: instance of destroyed building or structure"
    if st & {"permanently closed", "decommissioned"}:
        return "closed", "wikidata", "Wikidata: state of use " + ", ".join(sorted(st & {"permanently closed", "decommissioned"})) + " (P5817)"
    if clo:
        return "closed", "wikidata", f"Wikidata: closing date {clo[0][:4]} (P3999)"
    if "defunct sports venue" in ty:
        return "closed", "wikidata", "Wikidata: instance of defunct sports venue"
    if ty & {"building or structure under construction", "stadium under construction"} and not v["any_held"]:
        return "planned", "wikidata", "Wikidata: instance of " + " and ".join(sorted(ty & {"building or structure under construction", "stadium under construction"}))
    if st & {"in use", "open to the public", "structure under reconstruction"}:
        return "in_use", "wikidata", "Wikidata: state of use " + ", ".join(sorted(st & {"in use", "open to the public", "structure under reconstruction"})) + " (P5817)"
    ex = v["info"].get("ex", "")
    if not ex:
        return "unknown", "", ""
    ss = sentences(ex); P = pats(v["title"]); first = ss[0]
    if not v["any_held"] and re.search(r"^[^.]{0,300}?\b(?:is|are) (?:a |an )?(?:proposed|planned|under construction)\b|\bis (?:currently )?(?:being built|under construction)\b", first):
        return "planned", "wikipedia", first
    present = re.search(r"^[^.]{0,300}?\b(?:is|are) (?:a|an|the|one|located|situated|currently|now)\b", first) and not re.search(r"\b(?:is|are) a former\b", first)
    s = first_hit(ss, P["tmp"])
    if s: return "temporary", "wikipedia", s
    s = first_hit(ss, P["dem"]) or first_hit(ss, P["dem2"])
    if s:
        if P_REBUILT.search(s): return "in_use", "wikipedia", s
        return "demolished", "wikipedia", s
    old = any(ANCIENT.search(x) for x in ty) or ANCIENT.search(first)
    s = None if old else first_hit(ss, P["clo"])
    if s:
        r = first_hit(ss, P_REBUILT)
        if r and present: return "in_use", "wikipedia", r
        return "closed", "wikipedia", s
    s = first_hit(ss, P["con"])
    if s: return "converted", "wikipedia", s
    past = re.search(r"^[^.]{0,300}?\b(?:was|were) (?:a|an|the|one)\b", first) and not present
    if past and not old:
        return "closed", "wikipedia", first          # the article describes the venue in the past tense
    if present:
        s = first_hit(ss, P_USE)
        return "in_use", "wikipedia", s or first     # described in the present tense as a venue that exists
    return "unknown", "", ""


LASTY = {}
HELD = set(G[G.held].key)
for v in ven.values():
    v["any_held"] = bool(v["games"] & HELD)
    LASTY[v["qid"]] = max(int(k[:4]) for k in v["games"])
for v in ven.values():
    if v["kind"] == "built":
        v["fate"], v["fate_src"], v["evidence"] = fate_of(v, LASTY[v["qid"]])
    else:
        v["fate"], v["fate_src"], v["evidence"] = ("", "", "")
# Wikidata and the intro disagreeing (kept as Wikidata says; listed for the method section)
CONFLICT = []
for v in ven.values():
    if v["kind"] == "built" and v["fate_src"] == "wikidata" and v["info"].get("ex"):
        alt = fate_of({**v, "qid": "none"}, LASTY[v["qid"]])
        if alt[0] not in ("unknown", v["fate"]):
            CONFLICT.append([v["title"], v["fate"], v["evidence"], alt[0], alt[2]])

# ---------------- sports named in Olympic sentences of the intro ----------------
SPORTS = ["archery", "athletics", "track and field", "badminton", "baseball", "softball", "basketball", "beach volleyball", "boxing", "canoe slalom", "canoeing",
          "canoe sprint", "kayaking", "track cycling", "road cycling", "mountain biking", "BMX", "cycling", "diving", "equestrian", "dressage", "show jumping", "eventing",
          "fencing", "football", "golf", "artistic gymnastics", "rhythmic gymnastics", "trampoline", "gymnastics", "handball", "field hockey", "ice hockey", "judo",
          "karate", "modern pentathlon", "rowing", "rugby sevens", "rugby", "sailing", "yachting", "shooting", "skateboarding", "sport climbing", "surfing",
          "synchronised swimming", "synchronized swimming", "artistic swimming", "marathon swimming", "swimming", "table tennis", "taekwondo", "tennis", "triathlon",
          "volleyball", "water polo", "weightlifting", "wrestling", "breaking", "marathon", "race walk", "polo", "lacrosse", "cricket", "flag football", "squash",
          "alpine skiing", "biathlon", "bobsleigh", "bobsled", "cross-country skiing", "curling", "figure skating", "freestyle skiing", "luge", "Nordic combined",
          "short track", "skeleton", "ski jumping", "snowboarding", "speed skating", "ski mountaineering", "opening and closing ceremonies", "opening ceremony",
          "closing ceremony"]
SPORT_RE = [(s, re.compile(r"\b" + re.escape(s) + r"\b", re.I)) for s in SPORTS]
SUBSUMED = {"cycling": ("track cycling", "road cycling"), "swimming": ("synchronised swimming", "synchronized swimming", "artistic swimming", "marathon swimming"),
            "gymnastics": ("artistic gymnastics", "rhythmic gymnastics"), "rugby": ("rugby sevens",), "canoeing": ("canoe slalom", "canoe sprint"),
            "opening ceremony": ("opening and closing ceremonies",), "closing ceremony": ("opening and closing ceremonies",)}


def sports_of(ex):
    found = []
    for s in sentences(ex):
        if not re.search(r"Olympi|Games", s):
            continue
        for nm, rx in SPORT_RE:
            if rx.search(s) and nm not in found:
                found.append(nm)
    found = [f for f in found if not any(x in found for x in SUBSUMED.get(f, ()))]
    if "polo" in found and "water polo" in found: found.remove("polo")
    if "football" in found and re.search(r"flag football", ex, re.I) and "flag football" in found: found.remove("football")
    fix = {"bobsled": "bobsleigh", "synchronized swimming": "synchronised swimming", "track and field": "athletics", "opening and closing ceremonies": "ceremonies",
           "opening ceremony": "ceremonies", "closing ceremony": "ceremonies", "yachting": "sailing"}
    out = []
    for f in found:
        f = fix.get(f, f)
        if f not in out: out.append(f)
    return out


recs = []
for v in ven.values():
    i = v["info"]; w = WD.get(v["qid"], {})
    c = i.get("c") or {}
    gs = sorted(v["games"], key=lambda k: (int(k[:4]), k))
    recs.append({"qid": v["qid"], "name": v["title"], "titles": sorted(v["titles_seen"]), "games": gs, "n_games": len(gs), "kind": v["kind"], "kind_rule": v["kind_rule"],
                 "lat": c.get("lat"), "lon": c.get("lon"), "types": sorted(w.get("types", [])), "capacity": max(w["cap"]) if w.get("cap") else None,
                 "opened": min(w["open"])[:4] if w.get("open") else "", "closed_wd": min(w["close"])[:4] if w.get("close") else "",
                 "demolished_wd": min(w["demol"])[:4] if w.get("demol") else "", "state_wd": sorted(w.get("state", [])),
                 "fate": v["fate"], "fate_src": v["fate_src"], "evidence": v["evidence"], "has_extract": bool(i.get("ex")),
                 "sports": sports_of(i.get("ex", "")) if v["kind"] != "excluded" else [], "extract": i.get("ex", "")})
VN = pd.DataFrame(recs)
chk["kinds"] = VN.kind.value_counts().to_dict(); chk["kind_rules"] = VN.groupby(["kind", "kind_rule"]).size().astype(int).reset_index().values.tolist()
chk["conflicts"] = CONFLICT; chk["fates"] = VN[VN.kind == "built"].fate.value_counts().to_dict(); chk["fate_src"] = VN[VN.kind == "built"].fate_src.value_counts().to_dict()
VN.to_pickle(f"{WORK}/venues.pkl"); G.to_pickle(f"{WORK}/games.pkl")
jsave(chk, f"{WORK}/checks.json", indent=1)
# review dump (not published)
with open(f"{WORK}/review.txt", "w", encoding="utf-8") as f:
    for r in VN.sort_values(["kind", "fate", "name"]).itertuples():
        f.write(f"{r.kind}|{r.kind_rule}|{r.fate}|{r.fate_src}|{r.name}|{';'.join(r.types)}|{r.games[0]}|{r.evidence[:260]}\n")
print(chk)
