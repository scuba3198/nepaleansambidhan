"""First reading: decode every page from glyph ids. Writes data/readings/glyph/pNNN.txt (one decoded line per row, raw, not normalised).
Usage: python tools/glyph_read.py   (reads sources/constitution-ne-2081.pdf, stops with an error on any unlabelled glyph)"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import glyph_runs, glyph_decode as D
ROOT = pathlib.Path(__file__).resolve().parent.parent
out = ROOT / "data" / "readings" / "glyph"; out.mkdir(parents=True, exist_ok=True)
cache = ROOT / "scratch" / "runs_all.json"
runs = {}
for pn in range(1, len(glyph_runs.d) + 1): runs[str(pn)] = glyph_runs.page_runs(pn)
cache.parent.mkdir(exist_ok=True); json.dump(runs, open(cache, "w"))
for pn, rs in runs.items():
    lines = [D.strip_marks(l).rstrip() for l in D.decode_page(int(pn), rs) if l.strip()]
    (out / f"p{int(pn):03d}.txt").write_text("\n".join(lines) + "\n", encoding="utf8", newline="\n")
print("pages", len(runs))
