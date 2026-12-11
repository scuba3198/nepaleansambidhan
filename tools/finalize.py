"""Close out phase 1 reading. Usage: python tools/finalize.py   (needs scratch/hunks.json with ids, data/verdicts/*.json)
Verdicts are kept in data/verdicts. Gate: every hunk has a verdict and none says the glyph reading is wrong (t or b). Then it writes
  data/disagreements.json         every glyph/Tesseract disagreement with how the page image settled it
  data/rare_glyph_review.json     the glyphs used fewer than 20 times, checked against page crops
  data/readings/tesseract/*.txt   the second reading, line by line, as Tesseract gave it
and prints the sha256 of the glyph reading set (the text that is parsed)."""
import csv, glob, hashlib, json, pathlib, re, sys, unicodedata
ROOT = pathlib.Path(__file__).resolve().parent.parent
MATRA = set("ंँःािीुूृेैोौ़्")

def auto_class(g, t):
    g, t = " ".join(g), " ".join(t)
    if not g: return "tesseract-only text (glyph reading has nothing here)"
    if not t: return "glyph-only text (Tesseract returned nothing)"
    strip = lambda s: "".join(c for c in s if c not in MATRA)
    if strip(g) == strip(t): return "vowel sign or diacritic differs"
    flat = lambda s: re.sub(r"[\s\-.,;:|।]", "", s)
    if flat(g) == flat(t): return "spacing or punctuation differs"
    if not re.search(r"[^\d\s\W]", g.replace("०", "").replace("१", ""), re.U) or re.fullmatch(r"[०-९\s().,]*", g): return "number or punctuation"
    return "different letters"

def main():
    hunks = json.load(open(ROOT / "scratch/hunks.json", encoding="utf8"))
    verdicts = {}
    for f in sorted(glob.glob(str(ROOT / "data/verdicts/*.json"))):
        verdicts.update(json.load(open(f, encoding="utf8")))
    missing = [h["id"] for h in hunks if h["id"] not in verdicts]
    wrong = [h["id"] for h in hunks if verdicts.get(h["id"], {}).get("verdict") in ("t", "b")]
    extra = set(verdicts) - {h["id"] for h in hunks}
    if missing or wrong or extra:
        print("OPEN", {"missing": missing[:10], "glyph wrong": wrong[:10], "stale verdicts": sorted(extra)[:10]}); sys.exit(1)
    meaning = {"g": "glyph reading matches the page image", "s": "page image shows an odd printed form; glyph reading kept as printed"}
    rows, by_v, by_c = [], {}, {}
    for h in hunks:
        v = verdicts[h["id"]]; c = auto_class(h["g"], h["t"])
        by_v[v["verdict"]] = by_v.get(v["verdict"], 0) + 1; by_c[c] = by_c.get(c, 0) + 1
        rows.append({"id": h["id"], "page": h["page"], "glyph": " ".join(h["g"]), "tesseract": " ".join(h["t"]),
                     "context": " ".join(h["gctx"]), "auto_class": c, "verdict": v["verdict"],
                     "resolution": meaning[v["verdict"]], "note": v.get("note", ""), "crop_sha256": h["crop_sha256"]})
    (ROOT / "data").mkdir(exist_ok=True)
    out = {"how": "Glyph reading vs Tesseract 5.4 (nep, 300 dpi, psm 6), word diff after tools/norm.py. Every row was settled by looking at the page image crop (scratch crops, hash given). Page-image crops are rebuilt by tools/sheets.py.",
           "hunks": len(rows), "by_verdict": by_v, "by_auto_class": by_c, "open": 0, "rows": rows}
    (ROOT / "data/disagreements.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf8")
    # rare glyphs
    rare = {}; crops = 0; sheets = set()
    for l in (ROOT / "scratch/rare/index.txt").read_text(encoding="utf8").splitlines():
        m = re.match(r"(sheet\d+) row\d+ font(\d+) gid(\d+) \(n=(\d+)\) p(\d+):", l)
        if not m: continue
        crops += 1; sheets.add(m.group(1)); rare.setdefault((int(m.group(2)), int(m.group(3)), int(m.group(4))), []).append(int(m.group(5)))
    glyphs = [{"font_xref": f, "gid": g, "uses": n, "pages_checked": sorted(set(p))} for (f, g, n), p in sorted(rare.items())]
    (ROOT / "data/rare_glyph_review.json").write_text(json.dumps({
        "rule": "every glyph used fewer than 20 times, each checked on up to 4 line crops from page images",
        "glyphs": len(glyphs), "line_crops": crops, "contact_sheets": len(sheets),
        "result": "all labels matched the page image except Preeti gid 113, a half-form ra drawn between a cluster and ya (not a reph); fixed in tools/glyph_decode.py. Kalimati gid 226 (exactly 20 uses, so outside this rule) had the same fault and was found by the Tesseract comparison.",
        "list": glyphs}, ensure_ascii=False, indent=1), encoding="utf8")
    # tesseract reading
    td = ROOT / "data/readings/tesseract"; td.mkdir(parents=True, exist_ok=True)
    for f in sorted(glob.glob(str(ROOT / "scratch/ocr/p*.tsv"))):
        lines = {}
        for r in list(csv.reader(open(f, encoding="utf8"), delimiter="\t", quoting=csv.QUOTE_NONE))[1:]:
            if r[0] == "5" and len(r) >= 12 and r[11].strip(): lines.setdefault((r[2], r[3], r[4]), []).append(r[11])
        (td / (pathlib.Path(f).stem + ".txt")).write_text("\n".join(" ".join(v) for v in lines.values()) + "\n", encoding="utf8")
    h = hashlib.sha256()
    for f in sorted(glob.glob(str(ROOT / "data/readings/glyph/p*.txt"))): h.update(pathlib.Path(f).read_bytes())
    print("hunks", len(rows), by_v, "open 0"); print("rare glyphs", len(glyphs), "crops", crops, "sheets", len(sheets))
    print("glyph reading sha256", h.hexdigest())
main()
