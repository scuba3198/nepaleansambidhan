"""Pointer only: which Gazette page image (sources/wayback/22517/pNNN.jpg) holds an article heading or a schedule.
Tesseract (nep) output here is never evidence of what the Gazette says; it only says where to look. Cached in scratch/gz/ocr.
Usage: python tools/gazette_find.py            writes data/gazette_pointers.json
"""
import json, os, pathlib, re, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
TESS = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
CACHE = ROOT / "scratch/gz/ocr"; CACHE.mkdir(parents=True, exist_ok=True)
DIG = str.maketrans("०१२३४५६७८९", "0123456789")

def img(issue, p): return ROOT / f"sources/wayback/{issue}/p{p:03d}.jpg"

def ocr_tsv(issue, p, psm=6):
    c = CACHE / f"{issue}-p{p:03d}-{psm}.tsv"
    if not c.exists():
        env = dict(os.environ, TESSDATA_PREFIX=str(ROOT / "tools-cache/tessdata"))
        r = subprocess.run([TESS, str(img(issue, p)), "stdout", "-l", "nep", "--psm", str(psm), "-c", "tessedit_create_tsv=1", "tsv"], capture_output=True, env=env)
        c.write_bytes(r.stdout)
    rows = []
    for ln in c.read_text(encoding="utf8", errors="replace").splitlines()[1:]:
        f = ln.split("\t")
        if len(f) == 12 and f[11].strip():
            rows.append(dict(block=int(f[2]), par=int(f[3]), line=int(f[4]), x=int(f[6]), y=int(f[7]), w=int(f[8]), h=int(f[9]), text=f[11]))
    return rows

def lines(issue, p):
    d = {}
    for r in ocr_tsv(issue, p): d.setdefault((r["block"], r["par"], r["line"]), []).append(r)
    out = []
    for k, ws in d.items():
        out.append(dict(text=" ".join(w["text"] for w in ws), y=min(w["y"] for w in ws), y1=max(w["y"] + w["h"] for w in ws), x=min(w["x"] for w in ws), words=ws))
    return sorted(out, key=lambda l: l["y"])

def arts(issue, p):
    s = set()
    for l in lines(issue, p):
        m = re.match(r"^\s*([0-9०-९]{1,3})\s*[.।]", l["text"])
        if m: s.add(int(m.group(1).translate(DIG)))
    return s

def find_article(n, lo, hi, issue="22517"):
    """Page whose OCR shows heading n, by bisection over pages lo..hi, probing neighbours when a page shows no heading."""
    seen = {}
    while lo <= hi:
        mid = (lo + hi) // 2
        a = None
        for q in (mid, mid + 1, mid - 1, mid + 2, mid - 2):
            if lo <= q <= hi:
                seen[q] = arts(issue, q)
                if seen[q]: a = q; break
        if a is None: return None, seen
        s = seen[a]
        if n in s: return a, seen
        if max(s) < n: lo = a + 1
        elif min(s) > n: hi = a - 1
        else: return None, seen
    return None, seen

if __name__ == "__main__":
    out = {}
    for n in (42, 84, 242, 286, 297):
        p, seen = find_article(n, 1, 194)
        out[str(n)] = dict(page=p, probed={str(k): sorted(v) for k, v in seen.items()})
        print(n, p, sorted(seen), flush=True)
    json.dump(out, open(ROOT / "scratch/gz/art_pages.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
