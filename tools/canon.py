"""Canonical text per article, built from a parsed reading (tools/parse.py), the same way for every source.
An article's text is its printed lines joined by single spaces. Note-marker symbols (tools/norm.py MARKERS) are removed from the text and
reported separately as `marked`. Nothing else is changed: dash types, spacing before the danda, the dotted circle all stay as printed.
Usage: python tools/canon.py KEY      writes data/texts/KEY.canon.json"""
import json, pathlib, re, sys, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import parse
from sources import ROOT
MARKS = "◈\U0001F56E\U0001F4C1✱♦"
def clean(s):
    s = unicodedata.normalize("NFC", s)
    s = "".join(c for c in s if c not in MARKS)
    return re.sub(r"\s+", " ", s).strip()
def marks_in(lines):
    return sorted({c for l in lines for c in l if c in MARKS})
def build(key):
    d, na, ns = parse.parse("glyph", key)
    arts = {}
    for p in d["parts"]:
        for a in p["articles"]:
            ls = [l["text"] for l in a["lines"]]
            arts[a["number"]] = {"part": p["number"], "heading": clean(a["heading"]), "text": clean(" ".join(ls)),
                                 "marks": marks_in([a["heading"]] + ls), "notes": [clean(f["text"]) for f in a["footnotes"]], "page": a["page"]}
    return {
        "source": key, "articles": arts,
        "parts": [{"number": p["number"], "title": clean(p["title"] or ""), "page": p["page"]} for p in d["parts"]],
        "front": [clean(x["text"]) for x in d["front"]],
        "preamble": clean(" ".join(x["text"] for x in d["preamble"])),
        "preamble_marks": marks_in([x["text"] for x in d["preamble"]]),
        "schedules": [{"number": s["number"], "title": clean(s["title"] or ""), "text": clean(" ".join(x["text"] for x in s["lines"])),
                       "marks": marks_in([x["text"] for x in s["lines"]]), "page": s["page"]} for s in d["schedules"]],
        "orphans": [clean(o["text"]) for o in d.get("orphans", [])],
        "counts": {"articles": na, "schedules": ns, "parts": len(d["parts"])},
    }
if __name__ == "__main__":
    key = sys.argv[1]; out = build(key)
    p = ROOT / "data/texts"; p.mkdir(exist_ok=True)
    (p / f"{key}.canon.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf8")
    print(key, out["counts"], "orphans", len(out["orphans"]))
