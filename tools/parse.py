"""Split the settled reading into preamble, Parts, Articles, clauses and Schedules. Writes data/constitution.json and prints the checks.
Input is data/readings/final/pNNN.txt (falls back to the glyph reading when that does not exist yet).
Heading rule from PLAN.md: an article starts at a line  N[.] heading  where N is exactly the next number (1 to 308 in order)."""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sources import ROOT, reading_dir
MARK = "◈\U0001F56E\U0001F4C1✱♦"
DIG = "०१२३४५६७८९"
def num(s): return int("".join(str(DIG.index(c)) for c in s))
PAGENO = re.compile(r"\(\s*[0-9०-९]+\s*\)")
def load(readings, key="ne-2081"):
    L = []; d = reading_dir(key, readings); n = len(list(d.glob("p*.txt")))
    for pn in range(1, n + 1):
        f = d / f"p{pn:03d}.txt"
        ls = [l.rstrip() for l in f.read_text(encoding="utf8").split("\n") if l.strip()]
        if key == "ne-2081":
            if ls and ls[0].startswith("www."): ls = ls[1:]
            if ls and re.fullmatch(r"[०-९]+", ls[0].strip()): ls = ls[1:]
        else:   # Ministry files: the page number "(N)" is a line of its own, and the decoder leaves stray blanks
            ls = [l for l in ls if not PAGENO.fullmatch(l.strip())]
        L += [(pn, l) for l in ls]
    return L
def parse(readings="glyph", key="ne-2081"):
    L = load(readings, key)
    part_re = re.compile(rf"^[{MARK}\s]*भाग\s*[–—-]\s*([०-९]+)\s*$")
    sch_re = re.compile(rf"^[{MARK}\s]*अनुसूची\s*[–—-]\s*([०-९]+)\s*$")
    art_re = re.compile(rf"^[{MARK}\s]*([०-९]+)\s*\.?\s*(.*)$")
    foot_re = re.compile(rf"^[{MARK}]\s*(पहिलो|दोस्रो)\s+संशोधन")
    clause_re = re.compile(rf"^[{MARK}\s]*\(([०-९]+)\)")
    wrap_re = re.compile(r"(उपधारा|उपधारा\s*\([०-९]+\)\s*(र|वा|,))$")   # a line ending like this runs on: a "(n)" after it is a reference
    sub_re = re.compile(rf"^[{MARK}\s]*\(([क-ज्ञ]+)\)")
    out = {"front": [], "preamble": [], "parts": [], "schedules": []}
    cur = None; open_head = False; nxt_art = 1; nxt_sch = 1; mode = "front"; part = None; sch = None; expect_title = None
    for pn, l in L:
        s = l.strip()
        if mode == "front":
            if s == "प्रस्तावना": mode = "preamble"; continue
            out["front"].append({"page": pn, "text": s}); continue
        m = part_re.match(s)
        if m and mode in ("preamble", "parts") and num(m.group(1)) == len(out["parts"]) + 1:
            part = {"number": num(m.group(1)), "page": pn, "title": None, "articles": []}
            out["parts"].append(part); mode = "parts"; expect_title = part; cur = None; continue
        m = sch_re.match(s)
        if m and nxt_art == 309 and num(m.group(1)) == nxt_sch:
            sch = {"number": nxt_sch, "page": pn, "title": None, "lines": []}
            out["schedules"].append(sch); nxt_sch += 1; mode = "schedule"; expect_title = sch; cur = None; continue
        if expect_title is not None and expect_title["title"] is None:
            expect_title["title"] = s; expect_title = None; continue
        if mode == "preamble": out["preamble"].append({"page": pn, "text": s}); continue
        if mode == "schedule": sch["lines"].append({"page": pn, "text": s}); continue
        if foot_re.match(s):
            (cur["footnotes"] if cur else out["preamble"]).append({"page": pn, "text": s}); continue
        m = art_re.match(s)
        if m and num(m.group(1)) == nxt_art and part is not None:
            rest = m.group(2)
            k = re.search("[ः:]", rest)
            head = rest[:k.start()].strip() if k else rest.strip()
            first = rest[k.end():].strip() if k else ""
            cur = {"number": nxt_art, "page": pn, "heading": head, "lines": [], "footnotes": []}
            open_head = not k                       # heading may wrap: its colon can be on the next line
            if first: cur["lines"].append({"page": pn, "text": first})
            part["articles"].append(cur); nxt_art += 1; continue
        if cur is None: out.setdefault("orphans", []).append({"page": pn, "text": s}); continue
        if open_head and not cur["lines"]:
            k = re.search("[\u0903:]", s)
            if k and not s.startswith("(") and not s.startswith(MARK[0]):
                cur["heading"] += " " + s[:k.start()].strip(); open_head = False
                if s[k.end():].strip(): cur["lines"].append({"page": pn, "text": s[k.end():].strip()})
                continue
        open_head = False
        cur["lines"].append({"page": pn, "text": s})
    for p in out["parts"]:
        for a in p["articles"]:
            prev = ""
            for ln in a["lines"]:
                c = None if wrap_re.search(prev) else clause_re.match(ln["text"]); prev = ln["text"]
                b = sub_re.match(ln["text"])
                ln["clause"] = num(c.group(1)) if c else None; ln["sub"] = b.group(1) if b else None
    return out, nxt_art - 1, nxt_sch - 1
if __name__ == "__main__":
    readings = sys.argv[1] if len(sys.argv) > 1 else "glyph"
    key = sys.argv[2] if len(sys.argv) > 2 else "ne-2081"
    d, na, ns = parse(readings, key)
    out = ROOT / "data/constitution.json" if key == "ne-2081" else ROOT / "data/texts" / f"{key}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf8")
    arts = [a for p in d["parts"] for a in p["articles"]]
    print("parts", len(d["parts"]), "articles", len(arts), "schedules", len(d["schedules"]), "orphans", len(d.get("orphans", [])))
    print("article numbers in order:", [a["number"] for a in arts] == list(range(1, len(arts) + 1)))
    print("empty headings:", [a["number"] for a in arts if not a["heading"]][:20])
