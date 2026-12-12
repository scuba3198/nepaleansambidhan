"""Build the static site into _site/ (not committed). Everything the page needs is copied or derived from committed data; nothing is fetched.
  _site/index.html, app.js, engine.js, hero.js, style.css the page (no inline script, no external address)
  _site/index.json                                     small: unit order, titles, parts, open findings, tests, sources (loaded first)
  _site/text.json                                      the 2081 text of every unit (what bills are written against)
  _site/history.json                                   the edits of every unit (base 2072 to 2081)
  _site/map.json                                       what the home page draws (each unit's text as dated runs, cross-references, amended units, units that differ between printings)
  _site/fonts/                                        Noto Sans Devanagari subset (SIL OFL), woff2
  _site/review/                                        docs/gazette-review and docs/review-2081-vs-ministry.html, with the crops (linked, never preloaded)
Usage: python tools/build_site.py [--out _site]"""
import hashlib, json, pathlib, re, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
ADOPTED = 20720603  # BS day the Constitution came into force (3 Ashwin 2072)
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

def runs(base, edits, today, days, finds):
    """One unit as runs of text with their history: [characters, source, born, died, open]. source: 0 adopted, 1 or 2 amendment,
    3 wording that differs between printings. born/died are indexes into days (len(days): still there). open: inside an open finding."""
    end = len(days); rs = [[base.encode("utf8"), 0, 0, end, 0]]
    def cut(pos):
        """Split so that a run boundary falls at byte pos of the live text; return the index of the run that starts there."""
        at = 0
        for i, r in enumerate(rs):
            if r[3] != end: continue
            if at == pos: return i
            if pos < at + len(r[0]):
                rs[i:i + 1] = [[r[0][:pos - at], *r[1:]], [r[0][pos - at:], *r[1:]]]
                return i + 1
            at += len(r[0])
        assert at == pos, f"byte {pos} is past the text"
        return len(rs)
    for e in edits:
        day = days.index(e["day"]); old = e["old"].encode("utf8"); new = e["new"].encode("utf8")
        j = cut(e["pos"] + len(old)); i = cut(e["pos"])
        j = cut(e["pos"] + len(old))
        assert b"".join(r[0] for r in rs[i:j] if r[3] == end) == old, f"edit at byte {e['pos']} does not match"
        for r in rs[i:j]:
            if r[3] == end: r[3] = day
        if new: rs.insert(j, [new, int(e["src"][3]) if e["src"].startswith("amd") else 3, day, end, 0])
    for lo, hi in finds:
        j = cut(hi); i = cut(lo); j = cut(hi)
        for r in rs[i:j]:
            if r[3] == end: r[4] = 1
    live = b"".join(r[0] for r in rs if r[3] == end)
    assert live == today.encode("utf8"), "the runs do not rebuild the 2081 text"
    assert b"".join(r[0] for r in rs if r[2] == 0) == base.encode("utf8"), "the runs do not rebuild the adopted text"
    return [[len(r[0].decode("utf8")), *r[1:]] for r in rs if r[0]]

def hero_map(index, text, hist):
    """What the home page draws, derived from data already built here: nothing is typed in."""
    srcs = lambda u: {e["src"] for e in hist.get(u, [])}
    order = index["order"]
    base = units("base")[0]; edits = load("data/edits.json")["units"]; gs = groups()[1]
    days = [ADOPTED] + sorted(set(load("data/edits.json")["days"].values()))
    ids = {u: i for i, u in enumerate(order)}
    refs = set()
    for u in order:
        for m in re.finditer(r"धारा ([०-९]+)", text[u]):
            v = f"art:{int(m[1])}"
            if v in ids and v != u: refs.add((ids[u], ids[v]))
    return {"days": days,
            "runs": [runs(base[u], edits[u]["edits"], text[u], days, [(g["lo"], g["hi"]) for g in gs if g["unit"] == u]) for u in order],
            "refs": sorted(refs),
            "amd": [u for u in order if any(x.startswith("amd") for x in srcs(u))],
            "print": [u for u in order if any(x.startswith("print") for x in srcs(u))]}

NOTICE = ("<p><strong>This is not an official text and not legal advice.</strong> The differences shown here are unverified: they rest on "
          "Ministry of Law copies and agent-read Wayback scans, not on Gazettes checked by a person.</p>")

def add_notice(rv):
    """The review pages are opened on their own, so each one carries the notice itself."""
    for p in rv.glob("*.html"):
        s, n = re.subn(r"<h1[ >]", lambda m: NOTICE + m[0], p.read_text(encoding="utf8"), count=1)
        assert n == 1, f"no heading to put the notice above in {p.name}"
        p.write_text(s, encoding="utf8", newline="\n")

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
    add_notice(rv)
    sizes = {p.name: p.stat().st_size for p in out.iterdir() if p.is_file()}
    print(json.dumps(sizes, ensure_ascii=False))

if __name__ == "__main__":
    main()
