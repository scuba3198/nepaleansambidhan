"""Settle glyph-vs-Tesseract disagreements for one Ministry PDF (or an amendment). Phase 2 version of sheets.py, verdict.py and finalize.py.
  python tools/review.py SRC prepare            hunks -> ids, reuse check, crops and contact sheets for the ones that need a look
  python tools/review.py SRC verdict NN DEFAULT [ROW:V:NOTE ...]     record one sheet (V = g glyph reading matches the page image,
                                                 s odd printed form kept as printed, t Tesseract right (decoder wrong), b both wrong)
  python tools/review.py SRC finalize           gate, then write data/readings/SRC/disagreements.json and the Tesseract reading

Reuse rule. A hunk where both readings gave words, and whose (glyph words, Tesseract words) are identical to a hunk already settled by
looking at a page image (phase 1 in data/disagreements.json, or an earlier source here), takes that verdict and says which hunk it came from.
The glyph reading is a function of the glyph ids, so the same drawn word gets the same reading; Tesseract's miss on it is the same miss.
Hunks where one side has no words (a word present on one side only) are never reused: they are always looked at."""
import csv, glob, hashlib, json, pathlib, re, sys
from PIL import Image, ImageDraw
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sources import ROOT, img_dir, ocr_dir, reading_dir
KEY = sys.argv[1]; CMD = sys.argv[2]
SC = ROOT / "scratch" / f"review_{KEY}"; VD = ROOT / "data/verdicts" / KEY
HUNKS = ROOT / f"scratch/hunks_{KEY}.json"
sys.path.insert(0, str(ROOT / "tools"))

def settled():
    """(glyph words, tesseract words) -> (verdict, id of the hunk it came from, note)"""
    tab = {}
    p1 = json.load(open(ROOT / "data/disagreements.json", encoding="utf8"))
    for r in p1["rows"]:
        if r["glyph"] and r["tesseract"]: tab.setdefault((r["glyph"], r["tesseract"]), (r["verdict"], "ne-2081:" + r["id"], r["note"]))
    for f in sorted(glob.glob(str(ROOT / "data/readings/*/disagreements.json"))):
        src = pathlib.Path(f).parent.name
        if src == KEY: continue
        for r in json.load(open(f, encoding="utf8"))["rows"]:
            if r["glyph"] and r["tesseract"] and r["settled_by"] == "page image":
                tab.setdefault((r["glyph"], r["tesseract"]), (r["verdict"], f"{src}:{r['id']}", r["note"]))
    return tab

def prepare():
    H = json.load(open(HUNKS, encoding="utf8")); tab = settled(); cnt = {}
    SC.mkdir(parents=True, exist_ok=True); (SC / "crops").mkdir(exist_ok=True); VD.mkdir(parents=True, exist_ok=True)
    look = []; reused = 0; rep = {}
    for h in H:
        cnt[h["page"]] = cnt.get(h["page"], 0) + 1; h["id"] = f"{h['page']:03d}-{cnt[h['page']]:02d}"
        k = (" ".join(h["g"]), " ".join(h["t"])); h["dup_of"] = None
        if h["g"] and h["t"] and k in tab: h["reuse"] = tab[k]; reused += 1
        elif h["g"] and h["t"] and k in rep: h["reuse"] = ("dup", rep[k]); h["dup_of"] = rep[k]; reused += 1   # same words again inside this source
        else:
            h["reuse"] = None; look.append(h)
            if h["g"] and h["t"]: rep[k] = h["id"]
    cache = {}
    for h in look:
        pn = h["page"]
        if pn not in cache: cache.clear(); cache[pn] = Image.open(img_dir(KEY) / f"p{pn:03d}.png").convert("RGB")
        im = cache[pn]; W, Hh = im.size; bx = h["boxes"]
        if not bx: h["crop_sha256"] = None; continue
        x0 = max(0, min(b[0] for b in bx) - 150); x1 = min(W, max(b[0] + b[2] for b in bx) + 150)
        y0 = max(0, min(b[1] for b in bx) - 18); y1 = min(Hh, max(b[1] + b[3] for b in bx) + 18)
        c = im.crop((x0, y0, x1, y1))
        if c.width > 760: c = c.resize((760, max(1, round(c.height * 760 / c.width))))
        p = SC / "crops" / f"{h['id']}.png"; c.save(p); h["crop_sha256"] = hashlib.sha256(p.read_bytes()).hexdigest(); h["_c"] = str(p)
    json.dump([{k: v for k, v in h.items() if k != "_c"} for h in H], open(SC / "hunks.json", "w"), ensure_ascii=False)
    crops = [(h, Image.open(h["_c"])) for h in look if h.get("_c")]
    for old in glob.glob(str(SC / "sheet*.png")) + glob.glob(str(SC / "sheet*.txt")): pathlib.Path(old).unlink()
    PER = 32; n = 0
    for i in range(0, len(crops), PER):
        chunk = crops[i:i + PER]; rows = (len(chunk) + 1) // 2
        ch = [max(chunk[r * 2][1].height, chunk[r * 2 + 1][1].height if r * 2 + 1 < len(chunk) else 0) + 6 for r in range(rows)]
        S = Image.new("RGB", (1600, sum(ch)), "white"); d = ImageDraw.Draw(S); y = 0
        for r in range(rows):
            for col in range(2):
                j = r * 2 + col
                if j >= len(chunk): break
                S.paste(chunk[j][1], (col * 800 + 36, y)); d.text((col * 800 + 2, y + 4), f"{j+1}", fill=(200, 0, 0))
            y += ch[r]
        S.save(SC / f"sheet{n:02d}.png")
        with open(SC / f"sheet{n:02d}.txt", "w", encoding="utf8") as f:
            for j, (h, c) in enumerate(chunk): f.write(f"{j+1}\t{h['id']}\tG: {' '.join(h['g'])}\tT: {' '.join(h['t'])}\n")
        n += 1
    nobox = [h["id"] for h in look if not h.get("_c")]
    print(f"{KEY}: {len(H)} hunks, {reused} settled by reuse, {len(look)} to look at ({len(crops)} crops, {n} sheets), {len(nobox)} without a box {nobox[:5]}")

def verdict():
    n, default = sys.argv[3], sys.argv[4]; ex = {}
    for a in sys.argv[5:]:
        r, v, *note = a.split(":", 2); ex[int(r)] = [v, (note[0] if note else "")]
    rows = [l.split("\t") for l in (SC / f"sheet{n}.txt").read_text(encoding="utf8").split("\n") if l.strip()]
    out = {}
    for r in rows:
        v = ex.get(int(r[0]), [default, ""]); out[r[1]] = {"verdict": v[0], "note": v[1]}
    VD.mkdir(parents=True, exist_ok=True)
    (VD / f"{n}.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf8")
    print(n, len(out), "rows;", sum(1 for v in out.values() if v["verdict"] != default), "exceptions")

def auto_class(g, t):
    MATRA = set("ंँःािीुूृेैोौ़्")
    if not g: return "Tesseract-only text (glyph reading has nothing here)"
    if not t: return "glyph-only text (Tesseract returned nothing)"
    strip = lambda s: "".join(c for c in s if c not in MATRA)
    if strip(g) == strip(t): return "vowel sign or diacritic differs"
    flat = lambda s: re.sub(r"[\s\-.,;:|।]", "", s)
    if flat(g) == flat(t): return "spacing or punctuation differs"
    return "different letters"

def finalize():
    H = json.load(open(SC / "hunks.json", encoding="utf8")); V = {}
    for f in sorted(glob.glob(str(VD / "*.json"))): V.update(json.load(open(f, encoding="utf8")))
    look = [h for h in H if not h["reuse"]]
    for h in H:   # a repeat inside this source takes the verdict of the first one, which was looked at
        if h.get("dup_of") and h["dup_of"] in V: h["reuse"] = [V[h["dup_of"]]["verdict"], f"{KEY}:{h['dup_of']}", V[h["dup_of"]]["note"]]
    missing = [h["id"] for h in look if h["id"] not in V]; extra = sorted(set(V) - {h["id"] for h in look})
    bad = [h["id"] for h in look if V.get(h["id"], {}).get("verdict") in ("t", "b")]
    if missing or extra or bad:
        print("OPEN", {"missing": len(missing), "first": missing[:8], "stale": extra[:8], "glyph wrong": bad[:8]}); sys.exit(1)
    rows = []; by = {}
    for h in H:
        if h["reuse"]: v, frm, note = h["reuse"]; how = "reused"; extra_ = f"same glyph and Tesseract words as {frm}"
        else: v = V[h["id"]]["verdict"]; note = V[h["id"]]["note"]; how = "page image"; extra_ = ""
        by[(how, v)] = by.get((how, v), 0) + 1
        rows.append({"id": h["id"], "page": h["page"], "glyph": " ".join(h["g"]), "tesseract": " ".join(h["t"]), "context": " ".join(h["gctx"]),
                     "auto_class": auto_class(" ".join(h["g"]), " ".join(h["t"])), "verdict": v, "settled_by": "page image" if how == "page image" else "reuse",
                     "reused_from": extra_, "note": note, "crop_sha256": h.get("crop_sha256")})
    out = {"how": "Glyph reading vs Tesseract 5.4 (nep, 300 dpi, psm 6), word diff after tools/norm.py. verdict g = glyph reading matches the page image, s = odd printed form kept as printed. "
           "settled_by 'page image' = looked at the crop (hash given); 'reuse' = identical glyph and Tesseract words to a hunk settled that way earlier (see tools/review.py).",
           "hunks": len(rows), "by": {f"{a}/{b}": n for (a, b), n in sorted(by.items())}, "open": 0, "rows": rows}
    d = ROOT / "data/readings" / KEY; d.mkdir(parents=True, exist_ok=True)
    (d / "disagreements.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf8")
    td = d / "tesseract"; td.mkdir(exist_ok=True)
    for f in sorted(glob.glob(str(ocr_dir(KEY) / "p*.tsv"))):
        lines = {}
        for r in list(csv.reader(open(f, encoding="utf8"), delimiter="\t", quoting=csv.QUOTE_NONE))[1:]:
            if r[0] == "5" and len(r) >= 12 and r[11].strip(): lines.setdefault((r[2], r[3], r[4]), []).append(r[11])
        (td / (pathlib.Path(f).stem + ".txt")).write_text("\n".join(" ".join(v) for v in lines.values()) + "\n", encoding="utf8")
    h = hashlib.sha256()
    for f in sorted(glob.glob(str(reading_dir(KEY, "glyph") / "p*.txt"))): h.update(pathlib.Path(f).read_bytes())
    print(KEY, "hunks", len(rows), dict(by), "open 0"); print("glyph reading sha256", h.hexdigest())

{"prepare": prepare, "verdict": verdict, "finalize": finalize}[CMD]()
