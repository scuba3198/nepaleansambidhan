"""Units of text, the same way for every source. A unit is the preamble, an article (heading, then body) or a schedule.
Built from data/texts/KEY.canon.json (tools/canon.py). The only thing taken out of a unit's text is an amendment note
("पहिलो संशोधनद्वारा संशोधित ।"): the consolidated copies print it as a footnote, and a page break puts it inside the article.
Each removal is returned in `notes_removed` with its source, so the report can list it.
Usage: python tools/units.py KEY   prints the unit count and notes removed."""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sources import ROOT
NOTE = re.compile(r" ?(?:पहिलो|दोस्रो) संशोधनद्वारा (?:संशोधित|थप|खारेज)(?: ।)?")
SEP = " "   # heading and body are joined by one space

def load(key):
    return json.load(open(ROOT / "data/texts" / f"{key}.canon.json", encoding="utf8"))

def strip_notes(text):
    out, removed = NOTE.sub("", text), [m.group(0).strip() for m in NOTE.finditer(text)]
    return out, removed

def units(key):
    d = load(key); u = {}; removed = {}
    def add(uid, text):
        t, r = strip_notes(text)
        u[uid] = t
        if r: removed[uid] = r
    add("preamble", d["preamble"])
    for n, a in d["articles"].items():
        add(f"art:{n}", (a["heading"] + SEP + a["text"]).strip())
    for s in d["schedules"]:
        add(f"sch:{s['number']}", (s["title"] + SEP + s["text"]).strip())
    return u, removed

if __name__ == "__main__":
    u, r = units(sys.argv[1]); print(len(u), "units; notes removed from text:", r)
