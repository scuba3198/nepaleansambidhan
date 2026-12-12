"""Build the static site into _site/ (not committed). Everything the page needs is copied or derived from committed data; nothing is fetched.
  _site/index.html, app.js, engine.js, hero.js, style.css the page (no inline script, no external address)
  _site/index.json                                     small: unit order, titles, parts, open findings, tests, sources (loaded first)
  _site/text.json                                      the 2081 text of every unit (what bills are written against)
  _site/history.json                                   the edits of every unit (base 2072 to 2081)
  _site/map.json                                       small: what the home page draws (text length per unit, amended units, units that differ between printings, "धारा N" references)
  _site/fonts/                                        Noto Sans Devanagari subset (SIL OFL), woff2
  _site/review/                                        docs/gazette-review and docs/review-2081-vs-ministry.html, with the crops (linked, never preloaded)
Usage: python tools/build_site.py [--out _site]"""
import hashlib, json, pathlib, re, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sources import ROOT
from units import units

def load(p): return json.load(open(ROOT / p, encoding="utf8"))

def tests():
    """The tests of Tests/Rights.lean, read from the Lean file so there is one source."""
    src = (ROOT / "Nepaleansambidhan/Tests/Rights.lean").read_text(encoding="utf8")
    out = []
    for m in re.finditer(r'/-- (.*?) -/\s*\ntest (\w+) : (\w+)\.speaks now law!"([^"]*)"', src):
        doc, name, ident, quote = m.groups()
        unit = "preamble" if ident == "preamble" else ("art:" if ident[0] == "a" else "sch:") + ident[1:]
        out.append({"name": name, "doc": doc.strip(), "unit": unit, "quote": quote})
    return out

def groups():
    """Open findings by group, in the order Findings.lean lists them (first finding of a group gives the why)."""
    fs = load("data/findings.json")["findings"]
    gs = []
    for f in fs:
        if not any(g["group"] == f["group"] for g in gs):
            gs.append({"group": f["group"], "ids": f["group_ids"], "unit": f["unit"], "why": f["why"], "lo": f["group_lo"], "hi": f["group_hi"]})
    return fs, gs

def build_data():
    doc = load("data/edits.json")
    text = units("ne-2081")[0]
    canon = load("data/texts/ne-2081.canon.json")
    order = list(doc["units"].keys())
    assert order == ["preamble"] + [f"art:{i}" for i in range(1, 309)] + [f"sch:{i}" for i in range(1, 10)], "unit order changed"
    assert all(u in text for u in order)
    note = re.compile(r" ?(?:पहिलो|दोस्रो) संशोधनद्वारा (?:संशोधित|थप|खारेज)(?: ।)?")
    meta = {"preamble": {"title": "प्रस्तावना", "h": 0}}
    for n, a in canon["articles"].items():
        h = note.sub("", a["heading"])
        assert text[f"art:{n}"].startswith(h)
        meta[f"art:{n}"] = {"title": h, "h": len(h), "part": a["part"], "page": a["page"]}
    for s in canon["schedules"]:
        h = note.sub("", s["title"])
        assert text[f"sch:{s['number']}"].startswith(h)
        meta[f"sch:{s['number']}"] = {"title": h, "h": len(h), "page": s["page"]}
    parts = [{"n": p["number"], "title": p["title"], "page": p["page"]} for p in canon["parts"]]
    fs, gs = groups()
    manifest = load("data/MANIFEST.json")
    index = {
        "edition": 20810500, "order": order, "meta": meta, "parts": parts,
        "findings": [{k: f[k] for k in ("id", "group", "unit", "ministry", "law_commission_2081", "why", "status")} for f in fs],
        "groups": gs, "tests": tests(),
        "days": doc["days"],
        "sources": [{k: s[k] for k in ("id", "title", "label", "address", "sha256", "bytes") if k in s} for s in manifest["sources"]],
    }
    hist = {u: [{k: e[k] for k in ("src", "kind", "day", "old", "new")} for e in v["edits"]] for u, v in doc["units"].items() if v["edits"]}
    return index, {u: text[u] for u in order}, hist

def hero_map(index, text, hist):
    """What the home page draws, derived from data already built here: nothing is typed in. Lengths are characters of the 2081 text, in index["order"]."""
    digits = str.maketrans("०१२३४५६७८९", "0123456789")
    refs = {}
    for u in index["order"]:
        for m in re.finditer(r"धारा\s*([०-९]+)", text[u]):
            n = int(m.group(1).translate(digits))
            t = f"art:{n}"
            if t != u and t in text: refs[(u, t)] = refs.get((u, t), 0) + 1
    srcs = lambda u: {e["src"] for e in hist.get(u, [])}
    return {"len": [len(text[u]) for u in index["order"]],
            "amd": [u for u in index["order"] if any(x.startswith("amd") for x in srcs(u))],
            "print": [u for u in index["order"] if any(x.startswith("print") for x in srcs(u))],
            "refs": [[a, b, n] for (a, b), n in refs.items()]}

def main():
    out = ROOT / (sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "_site")
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    index, text, hist = build_data()
    from bill_corpus import cases
    index["corpus_bills"] = len(cases())
    dump = lambda p, o: (out / p).write_text(json.dumps(o, ensure_ascii=False, separators=(",", ":")), encoding="utf8", newline="\n")
    dump("index.json", index); dump("text.json", text); dump("history.json", hist); dump("map.json", hero_map(index, text, hist))
    for f in ("index.html", "app.js", "engine.js", "hero.js", "style.css", "favicon.svg"): shutil.copy(ROOT / "site" / f, out / f)
    shutil.copytree(ROOT / "site/fonts", out / "fonts")
    rv = out / "review"
    shutil.copytree(ROOT / "docs/gazette-review", rv)
    shutil.copy(ROOT / "docs/review-2081-vs-ministry.html", rv / "ministry-vs-2081.html")
    sizes = {p.name: p.stat().st_size for p in out.iterdir() if p.is_file()}
    print(json.dumps(sizes, ensure_ascii=False))

if __name__ == "__main__":
    main()
