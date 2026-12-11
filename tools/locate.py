"""Find each `unexplained` edit on the page of both printings and cut a crop of the printed line from each page image.
The edit goes from the second consolidated copy (consol2) to the 2081 Law Commission text (ne-2081). For every unexplained edit this writes
  scratch/cls/items.json   id, unit, old, new, context before and after, and for each side (consol2, ne-2081) the page, the line y, the crop file
  scratch/cls/ID-a.png     the line(s) of the consol2 page, ID-b.png the line(s) of the ne-2081 page (300 dpi, full line width)
Locating is done by words around the edit, searched in the decoded lines of each page. A side that cannot be found is recorded as `page: null`.
Usage: python tools/locate.py        (needs scratch/img for both sources and scratch/runs_KEY.json from tools/glyph_read.py)"""
import json, os, pathlib, re, sys, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).parent))
os.environ.setdefault("SRC", "consol2")
from PIL import Image
from sources import ROOT, img_dir
from units import units
from textops import splice
import canon

DPI = 300 / 72

def norm(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s)).strip()

def page_lines(key):
    """{page: [(text, y)]} the decoded lines of every page, each with the y of its first run (points from the top)."""
    import importlib, glyph_decode as D
    runs = json.load(open(ROOT / "scratch" / f"runs_{key}.json"))
    out = {}
    for pn, rs in runs.items():
        lines, cur, y, ys, y0 = [], [], None, [], None
        # same grouping as glyph_decode.decode_page
        groups = []; cur = []; y = None
        for r in rs:
            if y is not None and abs(r["y"] - y) > 4: groups.append(cur); cur = []
            y = r["y"]; cur.append(r)
        groups.append(cur)
        dec = D.decode_page(int(pn), rs)
        assert len(dec) == len(groups), (key, pn)
        out[int(pn)] = [(canon.clean(D.strip_marks(t)), g[0]["y"] if g else None) for t, g in zip(dec, groups) if t.strip()]
    return out

def edits_with_context(uid, ed_list, base_text, ctx=40):
    """Yield (edit, before_text, after_text) for each unexplained edit, replaying the unit's edits from the base text."""
    t = base_text.encode("utf8")
    for e in ed_list:
        o, n = e["old"].encode("utf8"), e["new"].encode("utf8")
        nt = splice(t, e["pos"], o, n)
        if e["kind"] == "unexplained":
            yield e, t, nt
        t = nt

def words_around(t: bytes, pos, ln, nwords=3):
    s = t.decode("utf8"); cp = len(t[:pos].decode("utf8")); cl = len(t[pos:pos + ln].decode("utf8"))
    before = s[:cp].split(); after = s[cp + cl:].split()
    return " ".join(before[-nwords:]), " ".join(after[:nwords])

def find_page(pages, hint, probe_list):
    """The page (and its line index range) where one of the probes occurs; the page nearest the hint wins."""
    best = None
    for pn in sorted(pages, key=lambda p: abs(p - hint)):
        if hint and abs(pn - hint) > 12: break
        lines = pages[pn]; flat = ""; spans = []
        for i, (t, y) in enumerate(lines):
            if flat: flat += " "
            spans.append((len(flat), len(flat) + len(t), i)); flat += t
        for p in probe_list:
            if not p: continue
            m = re.search(r"(?<!\S)" + re.escape(p) + r"(?!\S)", flat)   # whole words only: 'र चरम' must not match inside 'तर चरम'
            k = m.start() if m else -1
            if k >= 0:
                idx = [i for a, b, i in spans if b > k and a < k + len(p)]
                return pn, idx, p
    return None, [], None

def crop(key, pn, lines_idx, pages, out):
    ys = [pages[pn][i][1] for i in lines_idx if pages[pn][i][1] is not None]
    if not ys: return False
    im = Image.open(img_dir(key) / f"p{pn:03d}.png").convert("RGB")
    H = 842.0; y0 = int((H - max(ys)) * DPI) - 50; y1 = int((H - min(ys)) * DPI) + 25
    im.crop((0, max(0, y0), im.width, min(im.height, y1))).save(out)
    return True

def main():
    base = units("base")[0]
    ed = json.load(open(ROOT / "data/edits.json", encoding="utf8"))["units"]
    cA = canon.json.load(open(ROOT / "data/texts/consol2.canon.json", encoding="utf8"))
    cB = canon.json.load(open(ROOT / "data/texts/ne-2081.canon.json", encoding="utf8"))
    def unit_page(c, uid):
        if uid == "preamble": return 1
        k, n = uid.split(":")
        if k == "art": return c["articles"][n]["page"]
        return int(next(s["page"] for s in c["schedules"] if str(s["number"]) == n))
    pa, pb = page_lines("consol2"), page_lines("ne-2081")
    outd = ROOT / "scratch/cls"; outd.mkdir(exist_ok=True, parents=True)
    items = []; n = 0
    for uid, v in ed.items():
        if not any(e["kind"] == "unexplained" for e in v["edits"]): continue
        for e, t, nt in edits_with_context(uid, v["edits"], base[uid]):
            n += 1; iid = f"{n:03d}"
            bef, aft = words_around(t, e["pos"], len(e["old"].encode()))
            bef2, aft2 = words_around(nt, e["pos"], len(e["new"].encode()))
            oldw, neww = e["old"].strip(), e["new"].strip()
            it = {"id": iid, "unit": uid, "old": e["old"], "new": e["new"], "before": bef, "after": aft}
            for side, pages, c, probes in (
                ("a", pa, cA, [norm(f"{bef} {oldw} {aft}"), norm(f"{bef} {oldw}"), norm(f"{oldw} {aft}"), norm(f"{bef} {aft}")]),
                ("b", pb, cB, [norm(f"{bef2} {neww} {aft2}"), norm(f"{bef2} {neww}"), norm(f"{neww} {aft2}"), norm(f"{bef2} {aft2}")])):
                pn, idx, probe = find_page(pages, unit_page(c, uid), probes)
                ok = pn and crop("consol2" if side == "a" else "ne-2081", pn, idx, pages, outd / f"{iid}-{side}.png")
                it[side] = {"page": pn, "lines": idx, "probe": probe, "crop": f"{iid}-{side}.png" if ok else None}
            items.append(it)
    (outd / "items.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf8")
    miss = [i["id"] for i in items if not (i["a"]["crop"] and i["b"]["crop"])]
    print(len(items), "items; not located on both sides:", miss)

if __name__ == "__main__":
    main()
