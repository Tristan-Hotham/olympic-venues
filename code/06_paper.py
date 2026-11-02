"""Build the paper: fill code/paper_template.tex from data/results.json, add tables, compile with xelatex.
Output: release/paper/<NAME>.pdf and .tex (figures f_*.png sit beside them). The DOI stays as the 10.5281/zenodo.23878614 placeholder."""
import subprocess
from common import *

R = jload(f"{DATA}/results.json")
OUT = os.path.join(ROOT, "release", "paper"); NAME = "Hotham_After_the_Games"
tex = lambda s: str(s).replace("\\", "").replace("&", "\\&").replace("%", "\\%").replace("_", "\\_").replace("#", "\\#").replace("$", "\\$")

# statements made in words in the paper only
assert R["spread"]["summer_most_compact"][1]["key"] == "1904 Summer"
assert R["spread"]["summer_with_far_keys"] == ["1956 Summer", "1984 Summer", "2000 Summer", "2008 Summer", "2016 Summer", "2024 Summer"]
assert 40 <= R["fate_eras"][0]["gone_pct_known"] < 50                     # "nearly half"
assert R["fates"]["summer"]["gone_pct_known"] > R["fates"]["winter"]["gone_pct_known"]


def tfmt(v, f):
    if f == "int": return f"{int(round(float(v))):,}"
    if f == "pc": return f"{round(float(v))}\\%"
    if f == "pc1": return f"{float(v):.1f}\\%"
    if f == "f1": return f"{float(v):.1f}"
    if f == "f2": return f"{float(v):.2f}"
    return tex(str(v))


rows = "".join(f"{tex(c['region'])} & {c['summer']} & {c['winter']} & {c['youth']} & {c['planned']}\\\\\n" for c in R["continents"]["rows"])
TC = ("\\begin{table}[tbp]\\centering\\small\\caption{Olympic Games by host continent (held to " + R["source"]["today"] + "; and awarded, not yet held).}\\label{tab:cont}"
      "\\begin{tabular}{lrrrr}\\toprule Continent & Summer & Winter & Youth & Not yet held\\\\\\midrule\n" + rows + "\\bottomrule\\end{tabular}\\end{table}")
rows = "".join(f"{e['era']} & {e['n']} & {e['known']} ({e['known_pct']:.0f}\\%) & {e['in_use']} & {e['converted']} & {e['closed']} & {e['demolished']} & {e['temporary']} & {e['gone_pct_known']:.0f}\\%\\\\\n" for e in R["fate_eras"])
TE = ("\\begin{table}[tbp]\\centering\\small\\setlength{\\tabcolsep}{4pt}\\caption{Fates of built venues of past Games by the era of the first Games they served. Gone: demolished, closed or temporary, as a share of those with a stated fate.}\\label{tab:era}"
      "\\begin{tabular}{lrrrrrrrr}\\toprule Era & Venues & Fate stated & In use & Converted & Closed & Demolished & Temporary & Gone\\\\\\midrule\n" + rows + "\\bottomrule\\end{tabular}\\end{table}")
gname = lambda g: g["city"].replace("Milan and Cortina d'Ampezzo", "Milan Cortina")
rows = ""
for g in R["games"]:
    f = g["fates"]; gone = f["demolished"] + f["closed"] + f["temporary"]
    s = {"Summer": "S", "Winter": "W", "Youth Summer": "YS", "Youth Winter": "YW"}[g["season"]]
    med = "" if g["median_km"] is None else f"{g['median_km']:.1f}"
    mx = "" if g["max_km"] is None else f"{g['max_km']:,.0f}"
    rows += f"{g['year']} & {s} & {tex(gname(g))}{'' if g['held'] else '*'} & {g['n']} & {g['built']} & {med} & {mx} & {g['reused']} & {g['known']} & {gone}\\\\\n"
TG = ("{\\small\\setlength{\\tabcolsep}{4pt}\\begin{longtable}{rllrrrrrrr}\\caption{Every Games: venues, buildings, median and maximum distance from the middle (km), venues also used by another Games, buildings with a stated fate and those gone. S Summer, W Winter, Y Youth; * not yet held.}\\label{tab:games}\\\\"
      "\\toprule Year & & Host & Venues & Built & Median & Max & Reused & Fate & Gone\\\\\\midrule\\endfirsthead\\toprule Year & & Host & Venues & Built & Median & Max & Reused & Fate & Gone\\\\\\midrule\\endhead\n" + rows + "\\bottomrule\\end{longtable}}")
t = open(os.path.join(ROOT, "code", "paper_template.tex"), encoding="utf-8").read()
for k in ("page", "repo"):
    t = t.replace("\\url{{{meta.%s}}}" % k, "\\url{%s}" % R["meta"][k])
t = re.sub(r"\{\{(?!TABLE_|meta\.doi)([^}|]+)(\|(\w+))?\}\}", lambda m: tfmt(get(R, m.group(1)), m.group(3) or "raw"), t)
for k, v in (("CONT", TC), ("ERA", TE), ("GAMES", TG)):
    t = t.replace("{{TABLE_%s}}" % k, v)
t = t.replace("\\href{https://doi.org/{{meta.doi}}}{https://doi.org/{{meta.doi}}}", "https://doi.org/\\{\\{DOI\\}\\}")
t = t.replace("\\url{https://doi.org/{{meta.doi}}}", "https://doi.org/\\{\\{DOI\\}\\}")
assert "{{" not in t and "--" not in t and "\u2014" not in t and "\u2013" not in t, re.findall(r"\{\{[^}]*\}\}", t)[:4]
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, NAME + ".tex"), "w", encoding="utf-8").write(t)
for _ in range(3):
    r = subprocess.run(["xelatex", "-interaction=nonstopmode", NAME + ".tex"], cwd=OUT, capture_output=True, text=True)
log = open(os.path.join(OUT, NAME + ".log"), encoding="utf-8", errors="ignore").read()
print([l for l in log.splitlines() if "Missing character" in l or "undefined" in l.lower() or "Overfull" in l][:12])
for ext in (".aux", ".log", ".out", ".bbl", ".blg"):
    q = os.path.join(OUT, NAME + ext)
    if os.path.exists(q): os.remove(q)
txt = subprocess.run(["pdftotext", os.path.join(OUT, NAME + ".pdf"), "-"], capture_output=True, text=True).stdout
pages = subprocess.run(["pdfinfo", os.path.join(OUT, NAME + ".pdf")], capture_output=True, text=True).stdout
print("paper", r.returncode, len(txt.split()), "words;", [l for l in pages.splitlines() if l.startswith("Pages")], "dashes:", txt.count("\u2014") + txt.count("\u2013") + txt.count("--"))
