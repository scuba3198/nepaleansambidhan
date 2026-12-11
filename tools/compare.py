"""Compare the glyph reading with the Tesseract reading, page by page, word by word (after tools/norm.py).
Writes scratch/hunks.json (ne-2081) or scratch/hunks_SRC.json: every place the two disagree, with the glyph words, the Tesseract words,
and the Tesseract box (300 dpi pixels) to crop from the page image. Usage: python tools/compare.py [SRC]
The Ministry PDFs have no header line; their page number "(N)" is the last line, bottom centre."""
import csv, json, difflib, pathlib, sys, re
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from norm import norm
from sources import SRC, ROOT, ocr_dir, reading_dir
import fitz
KEY = sys.argv[1] if len(sys.argv) > 1 else "ne-2081"
MIN = KEY != "ne-2081"
HEADER_Y = 240   # px at 300 dpi: the www.lawcommission.gov.np header and the page number sit above this
def glyph_words(pn):
    ls = (reading_dir(KEY, "glyph") / f"p{pn:03d}.txt").read_text(encoding="utf8").split("\n")
    ls = [l for l in ls if l.strip()]
    if MIN:
        if ls and re.fullmatch(r"\s*\(\s*[०-९0-9]+\s*\)\s*", ls[-1]): ls = ls[:-1]
        elif ls and re.fullmatch(r"\s*\(\s*[०-९0-9]+\s*\)\s*", ls[0]): ls = ls[1:]
    else:
        if ls and ls[0].startswith("www."): ls = ls[1:]
        if ls and re.fullmatch(r"[०-९\s]+", ls[0]): ls = ls[1:]
    return [(w, i) for i, l in enumerate(ls) for w in norm(l).split() if w]
def tess_words(pn):
    rows = list(csv.reader(open(ocr_dir(KEY) / f"p{pn:03d}.tsv", encoding="utf8"), delimiter="\t", quoting=csv.QUOTE_NONE))
    out = []
    for r in rows[1:]:
        if r[0] != "5" or len(r) < 12 or not r[11].strip(): continue
        x, y, w, h = map(int, r[6:10])
        if MIN:
            if y >= 2815 and 1100 <= x <= 1400 and len(r[11].strip()) <= 8: continue   # printed page number "(N)", bottom centre (132 of 183 Tesseract-only words on base were this box, read as "(छ?" and the like)
        else:
            if y < HEADER_Y: continue
            if y > 3230 and abs(x - 1230) < 120: continue   # the printed page number (bottom centre); the glyph reading drops it too
        for t in norm(r[11]).split():
            out.append((t, (x, y, w, h), (r[2], r[3], r[4]), float(r[10])))
    return out
def hunks(pn):
    g = glyph_words(pn); t = tess_words(pn)
    sm = difflib.SequenceMatcher(None, [w for w, _ in g], [w for w, *_ in t], autojunk=False)
    res = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal": continue
        if j2 > j1: boxes = [t[j][1] for j in range(j1, j2)]
        else:   # glyph has words Tesseract lacks: use the neighbours
            boxes = [t[j][1] for j in (j1 - 1, j1) if 0 <= j < len(t)]
        res.append({"page": pn, "op": op, "g": [w for w, _ in g[i1:i2]], "t": [w for w, *_ in t[j1:j2]],
                    "gctx": [w for w, _ in g[max(0, i1 - 3):i1]] + ["|"] + [w for w, _ in g[i2:i2 + 3]],
                    "boxes": boxes, "tconf": [t[j][3] for j in range(j1, j2)], "gi": [i1, i2]})
    return res, len(g), len(t)
if __name__ == "__main__":
    allh = []; tot = [0, 0]
    npages = len(fitz.open(str(SRC[KEY]["file"])))
    for pn in range(1, npages + 1):
        h, a, b = hunks(pn); allh += h; tot[0] += a; tot[1] += b
    json.dump(allh, open(ROOT / ("scratch/hunks_%s.json" % KEY if MIN else "scratch/hunks.json"), "w"), ensure_ascii=False)
    print("glyph words", tot[0], "tesseract words", tot[1], "hunks", len(allh), "glyph words in hunks", sum(len(h["g"]) for h in allh))
